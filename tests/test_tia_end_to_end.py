"""Integrated TIA request-to-discovery-to-evidence-to-verification scenario."""
from tia.website_intelligence.postgres_retrieval_limiter import InMemoryRetrievalReservationLimiter


import sqlite3
import time
import unittest
from types import SimpleNamespace
from dataclasses import replace
from decimal import Decimal

from group_foundation.application import FoundationApplication
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group,
    IdentityStatus, JobRole, PermissionDefinition, PermissionStatus,
    PrincipalIdentity, RolePermissionGrant, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository, ScopedPermissionGrant
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims
from tia.application import TIAApplication
from tia.research_integration.source_retrieval_contracts import ApprovedSourceRetrievalMetadata
from tia.companies import CounterpartyProfile, CounterpartyRole, SQLiteCounterpartyRepository
from tia.discovery import CandidateSeed, DiscoveryIngestionService, SQLiteDiscoveryRepository
from tia.evidence import EvidencePolarity, SQLiteTIAEvidenceRepository
from tia.requests import (
    BuyerMode, ProductRequirements, SQLiteTradeRequestRepository,
    TradeRequest, TradeRequestLifecycle, TradeRequestStatus,
)
from tia.verification import (
    CounterpartyVerificationService, SQLiteVerificationRepository, VerificationOutcome,
)
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, RetrievalAuthorizationDisposition, SourceRetrievalAuthorizationGrant,
)
from tests.test_tia_website_intelligence import authorized_retrieval
from tia.website_intelligence import (
    ExtractedWebsiteFact, PinnedWebsiteHTTPFetcher, WebsiteInspectionContent,
    UnsafeWebsiteURLError, WebsiteInspectionError, WebsiteInspectionService,
)


class StubVerifier:
    def __init__(self, claims):
        self.claims = claims

    def verify(self, credential):
        return self.claims


class FakeDiscoveryAdapter:
    def discover(self, request):
        return (
            CandidateSeed(
                legal_name="Pacific Marine Oils S.A.",
                country="Peru",
                roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.MANUFACTURER),
                source_url="https://directory.example.org/pacific-marine",
                source_name="Public supplier directory",
                discovered_at="2026-11-27T09:20:00Z",
                website_url="https://supplier.example",
            ),
        )


class FakeWebsiteAdapter:
    def inspect_document(self, document):
        self.document = document
        return WebsiteInspectionContent(
            page_title="Pacific Marine Oils — Company",
            inspected_at="2026-11-27T09:30:00Z",
            facts=(
                ExtractedWebsiteFact(
                    claim_key="export_activity",
                    observation="The company website states that it exports marine oil products.",
                    polarity=EvidencePolarity.SUPPORTS,
                    context="Company capabilities page",
                ),
            ),
        )


class TIAEndToEndCommercialFlowTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        foundation_repo = InMemoryRegistryRepository()
        foundation_repo.add_group(Group("GRP-001", "AI Group"))
        foundation_repo.add_company(Company("CO-001", "GRP-001", "TIA Company"))
        foundation_repo.add_business(Business("BUS-TIA", "GRP-001", "CO-001", "TIA"))
        foundation_repo.add_employee(Employee("EMP-001", "TIA Operator"))
        foundation_repo.add_role(JobRole("ROLE-001", "TIA Operator", None))
        foundation_repo.add_identity(PrincipalIdentity(
            "PRINCIPAL-001", "EMP-001", status=IdentityStatus.ACTIVE,
        ))
        foundation_repo.add_assignment(Assignment(
            "ASG-001", "EMP-001", "ROLE-001",
            Scope("GRP-001", "CO-001", "BUS-TIA"),
            AssignmentStatus.ASSIGNED,
        ))
        permissions = (
            "tia.request.create", "tia.request.read", "tia.discovery.run",
            "tia.counterparty.create", "tia.counterparty.read",
            "tia.website.inspect", "tia.verification.record",
        )
        for permission in permissions:
            foundation_repo.add_permission_definition(PermissionDefinition(
                permission, "TIA commercial workflow permission",
                False, PermissionStatus.ACTIVE, "OWNER",
            ))
            foundation_repo.add_role_permission(RolePermissionGrant(
                f"MAP-{permission}", "ROLE-001", permission,
                Scope("GRP-001", "CO-001", "BUS-TIA"), "OWNER",
            ))
            foundation_repo.add_scoped_grant(ScopedPermissionGrant(
                f"GRANT-{permission}", "EMP-001", permission,
                Scope("GRP-001", "CO-001", "BUS-TIA"), "OWNER",
            ))
        now = int(time.time())
        foundation = FoundationApplication(
            foundation_repo,
            credential_verifier=StubVerifier(VerifiedIdentityClaims(
                "https://issuer.example", "subject-001", "tia-api",
                now - 60, now + 3600, now - 30,
            )),
            expected_issuer="https://issuer.example",
            expected_audience="tia-api",
        )
        foundation.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-001", "PRINCIPAL-001", "EMP-001",
        ))
        self.context = foundation.authenticate("opaque-test-credential")

        self.request_repo = SQLiteTradeRequestRepository(self.connection)
        self.counterparty_repo = SQLiteCounterpartyRepository(self.connection)
        self.evidence_repo = SQLiteTIAEvidenceRepository(self.connection)
        self.discovery_repo = SQLiteDiscoveryRepository(self.connection)
        self.verification_repo = SQLiteVerificationRepository(self.connection)
        self.foundation_repo = foundation_repo
        website_fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: ("93.184.216.34",),
            automated_retrieval_enabled=True,
            activated_source_ids={"SRC-TEST", "SRC-E2E-001"},
            retrieval_limiter=InMemoryRetrievalReservationLimiter(),
        )
        website_fetcher._request_once = lambda url, ip, *, deadline: (
            200, {"content-type": "text/html"}, b"<html>supplier</html>",
        )
        scope = Scope("GRP-001", "CO-001", "BUS-TIA")
        grant = SourceRetrievalAuthorizationGrant(
            grant_id="GRANT-E2E-001", source_id="SRC-E2E-001", source_version=1,
            scope=scope, origin="https://supplier.example", path_prefix="/",
            purpose="tia.website.inspect", permitted_use="public research",
            terms_verification=PolicyVerification.VERIFIED,
            license_verification=PolicyVerification.VERIFIED,
            access_verification=PolicyVerification.VERIFIED,
            robots_verification=PolicyVerification.VERIFIED,
            terms_ref="terms-v1", license_ref="license-v1",
            access_policy_ref="access-v1", robots_policy_ref="robots-v1",
            policy_verification_ref="policy-verification://synthetic",
            approval_ref="approval-grant-e2e", approved_by="EMP-001",
            approved_at="2026-11-01T00:00:00Z", effective_at="2026-11-01T00:00:00Z",
            expires_at="2027-01-01T00:00:00Z",
        )
        def read_approved_source(_context, **kwargs):
            return SimpleNamespace(
                outcome=SimpleNamespace(value="complete"),
                items=(ApprovedSourceRetrievalMetadata(
                    source_id=kwargs["source_id"],
                    source_version=kwargs["expected_source_version"],
                    scope=kwargs["scope"],
                    source_locator="https://supplier.example/",
                    retrieval_mode="automated_http_v1",
                    rate_limit_per_minute=10,
                    permitted_use="public research",
                    terms_ref="terms-v1", license_ref="license-v1",
                    access_policy_ref="access-v1", robots_policy_ref="robots-v1",
                    trust_tier="tier_1", reviewed_by="EMP-001",
                    reviewed_at="2026-11-01T00:00:00Z",
                    owner_approval_ref="approval-grant-e2e",
                ),),
            )

        self.d03_read_port = SimpleNamespace(
            read_approved_source=read_approved_source,
            read_source_retrieval_grant=lambda _context, **_kwargs: grant,
        )
        self.app = TIAApplication(
            foundation,
            trade_requests=self.request_repo,
            counterparties=self.counterparty_repo,
            evidence=self.evidence_repo,
            discovery=DiscoveryIngestionService(self.discovery_repo),
            verification=CounterpartyVerificationService(
                self.evidence_repo, self.verification_repo,
            ),
            website_inspection=WebsiteInspectionService(
                self.evidence_repo, fetcher=website_fetcher,
            ),
            research_read_port=self.d03_read_port,
        )

    def tearDown(self):
        self.connection.close()

    def test_request_to_sourced_candidate_to_evidence_backed_verification(self):
        request = TradeRequest(
            request_id="REQ-E2E-001",
            scope=Scope("GRP-001", "CO-001", "BUS-TIA"),
            title="Find crude fish oil suppliers",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements(
                "Crude Fish Oil", "Food-grade raw material",
                epa_dha_min_pct=Decimal("25"),
            ),
            target_countries=("Peru", "Morocco", "Mauritania"),
            annual_quantity_tonnes=Decimal("30000"),
            created_by="caller-value-is-overridden",
            created_at="2026-11-27T09:00:00Z",
        )
        created = self.app.create_trade_request_as(self.context, request)
        ready = TradeRequestLifecycle.transition(
            created, target=TradeRequestStatus.READY_FOR_DISCOVERY,
            actor_id="EMP-001", occurred_at="2026-11-27T09:05:00Z",
        )
        discovering = TradeRequestLifecycle.transition(
            ready, target=TradeRequestStatus.IN_DISCOVERY,
            actor_id="EMP-001", occurred_at="2026-11-27T09:06:00Z",
        )
        self.request_repo.save(ready, expected_version=1)
        self.request_repo.save(discovering, expected_version=2)

        result = self.app.run_discovery_as(
            self.context, request_id=created.request_id,
            business_id="BUS-TIA", adapter=FakeDiscoveryAdapter(),
        )
        self.assertEqual((result.accepted_count, result.duplicate_count), (1, 0))
        candidates = self.discovery_repo.list_for_request(
            created.request_id, business_id="BUS-TIA",
        )
        self.assertEqual(len(candidates), 1)
        candidate = candidates[0]

        counterparty = CounterpartyProfile(
            counterparty_id="CP-E2E-001",
            scope=Scope("GRP-001", "CO-001", "BUS-TIA"),
            legal_name=candidate.legal_name,
            country=candidate.country,
            roles=candidate.roles,
            source_refs=(candidate.source_url,),
            website_url=candidate.website_url,
        )
        self.app.create_counterparty_as(self.context, counterparty)

        unsafe_counterparty = replace(
            counterparty, counterparty_id="CP-E2E-UNSAFE-001",
            legal_name="SSRF Test Counterparty", country="Canada",
            normalized_name="ssrf test counterparty",
            website_url="http://127.0.0.1/admin",
        )
        self.app.create_counterparty_as(self.context, unsafe_counterparty)
        unsafe_parser = FakeWebsiteAdapter()
        with self.assertRaisesRegex(WebsiteInspectionError, "origin/path"):
            self.app.website_inspection.inspect(
                unsafe_counterparty, unsafe_parser, authorization_context=self.context,
                retrieval_authorizer=lambda target, _context: authorized_retrieval(
                    replace(target, website_url=target.website_url.replace("http://", "https://", 1))
                ),
            )
        self.assertFalse(hasattr(unsafe_parser, "document"))

        class URLBrowser:
            def __init__(self):
                self.calls = []

            def inspect(self, url):
                self.calls.append(url)
                raise AssertionError("URL-bearing browser adapter must not execute")

        browser = URLBrowser()
        with self.assertRaisesRegex(WebsiteInspectionError, "URL-fetching adapters are unsupported"):
            self.app.website_inspection.inspect(
                counterparty, browser, authorization_context=self.context,
                retrieval_authorizer=lambda target, _context: authorized_retrieval(target),
            )
        self.assertEqual(browser.calls, [])

        evidence = self.app.inspect_counterparty_website_as(
            self.context,
            counterparty_id=counterparty.counterparty_id,
            business_id="BUS-TIA",
            adapter=FakeWebsiteAdapter(),
            grant_id="GRANT-E2E-001", source_id="SRC-E2E-001", source_version=1,
        )
        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0].polarity, EvidencePolarity.SUPPORTS)

        check = self.app.record_verification_as(
            self.context,
            counterparty_id=counterparty.counterparty_id,
            business_id="BUS-TIA",
            criterion_key="export_activity",
            outcome=VerificationOutcome.CONFIRMED,
            evidence_ids=(evidence[0].evidence_id,),
            rationale="A sourced company website statement was reviewed for this criterion.",
            reviewed_at="2026-11-27T09:35:00Z",
        )
        self.assertEqual(check.outcome, VerificationOutcome.CONFIRMED)
        self.assertEqual(check.evidence_ids, (evidence[0].evidence_id,))
        self.assertEqual(
            self.verification_repo.list_for_counterparty(
                counterparty.counterparty_id, business_id="BUS-TIA",
            ),
            (check,),
        )
        actions = {event.action for event in self.foundation_repo.audit_events}
        self.assertTrue({
            "tia.request.create", "tia.discovery.run", "tia.counterparty.create",
            "tia.website.inspect", "tia.verification.record",
        }.issubset(actions))


if __name__ == "__main__":
    unittest.main()
