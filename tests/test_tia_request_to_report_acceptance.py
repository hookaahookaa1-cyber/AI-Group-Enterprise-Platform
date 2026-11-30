"""Full TIA request-to-report operational acceptance scenario using fake adapters."""

import sqlite3
import time
import unittest
from decimal import Decimal

from group_foundation.application import FoundationApplication
from group_foundation.models import (
    ApprovalAuthorityRule, Assignment, AssignmentStatus, AuthorityRuleStatus,
    Business, Company, Employee, Group, IdentityStatus, JobRole,
    PermissionDefinition, PermissionStatus, PrincipalIdentity,
    RolePermissionGrant, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository, ScopedPermissionGrant
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims
from tia.analysis import (
    CommercialAnalysisService, CostComponent, LandedCostScenario,
    RiskDisposition, RiskFlag, RiskReviewService, RiskSeverity,
    SQLiteCommercialAnalysisRepository, SQLiteRiskReviewRepository,
)
from tia.application import TIAApplication
from tia.companies import CounterpartyProfile, CounterpartyRole, SQLiteCounterpartyRepository
from tia.discovery import CandidateSeed, DiscoveryIngestionService, SQLiteDiscoveryRepository
from tia.evidence import EvidencePolarity, SQLiteTIAEvidenceRepository
from tia.offers import Offer, OfferIntakeService, OfferQualitySpec, SQLiteOfferRepository
from tia.outreach import RFQDraft, RFQStatus, SQLiteRFQRepository
from tia.reporting import SQLiteTIAReportRepository, TIAReportService
from tia.requests import (
    BuyerMode, ProductRequirements, SQLiteTradeRequestRepository,
    TradeRequest, TradeRequestLifecycle, TradeRequestStatus,
)
from tia.verification import (
    CounterpartyVerificationService, SQLiteVerificationRepository, VerificationOutcome,
)
from tia.website_intelligence import (
    ExtractedWebsiteFact, PinnedWebsiteHTTPFetcher, WebsiteInspectionContent,
    WebsiteInspectionService,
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
                discovered_at="2026-11-27T13:05:00Z",
                website_url="https://supplier.example",
            ),
        )


class FakeWebsiteAdapter:
    def inspect_document(self, document):
        self.document = document
        return WebsiteInspectionContent(
            page_title="Pacific Marine Oils — Company",
            inspected_at="2026-11-27T13:10:00Z",
            facts=(
                ExtractedWebsiteFact(
                    claim_key="export_activity",
                    observation="The company website states that it exports marine oil products.",
                    polarity=EvidencePolarity.SUPPORTS,
                    context="Company capabilities page",
                ),
            ),
        )


class TIARequestToReportAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.scope = Scope("GRP-001", "CO-001", "BUS-TIA")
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
            "ASG-001", "EMP-001", "ROLE-001", self.scope, AssignmentStatus.ASSIGNED,
        ))

        permissions = (
            "tia.request.create", "tia.discovery.run", "tia.counterparty.create",
            "tia.website.inspect", "tia.verification.record", "tia.rfq.create",
            "tia.rfq.submit", "tia.offer.receive", "tia.analysis.run",
            "tia.risk.review", "tia.report.generate",
        )
        for permission in permissions:
            foundation_repo.add_permission_definition(PermissionDefinition(
                permission, "TIA request-to-report acceptance permission",
                False, PermissionStatus.ACTIVE, "OWNER",
            ))
            foundation_repo.add_role_permission(RolePermissionGrant(
                f"MAP-{permission}", "ROLE-001", permission, self.scope, "OWNER",
            ))
            foundation_repo.add_scoped_grant(ScopedPermissionGrant(
                f"GRANT-{permission}", "EMP-001", permission, self.scope, "OWNER",
            ))
        foundation_repo.add_permission_definition(PermissionDefinition(
            "tia.rfq.dispatch", "Owner-reserved authority to dispatch RFQs",
            True, PermissionStatus.ACTIVE, "OWNER",
        ))
        foundation_repo.add_authority_rule(ApprovalAuthorityRule(
            "AR-RFQ-001", "tia.rfq.dispatch", "business:BUS-TIA",
            "OWNER_ONLY", True, AuthorityRuleStatus.ACTIVE, "OWNER",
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
        self.foundation_repo = foundation_repo

        self.requests = SQLiteTradeRequestRepository(self.connection)
        self.discovery = SQLiteDiscoveryRepository(self.connection)
        self.counterparties = SQLiteCounterpartyRepository(self.connection)
        self.evidence = SQLiteTIAEvidenceRepository(self.connection)
        self.verifications = SQLiteVerificationRepository(self.connection)
        self.rfqs = SQLiteRFQRepository(self.connection)
        self.offers = SQLiteOfferRepository(self.connection)
        self.analyses = SQLiteCommercialAnalysisRepository(self.connection)
        self.risks = SQLiteRiskReviewRepository(self.connection)
        self.reports = SQLiteTIAReportRepository(self.connection)

        reporting = TIAReportService(
            requests=self.requests,
            discovery=self.discovery,
            counterparties=self.counterparties,
            evidence=self.evidence,
            verifications=self.verifications,
            offers=self.offers,
            analyses=self.analyses,
            risk_reviews=self.risks,
            rfqs=self.rfqs,
            reports=self.reports,
        )
        website_fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: ("93.184.216.34",),
        )
        website_fetcher._request_once = lambda url, ip, *, deadline: (
            200, {"content-type": "text/html"}, b"<html>supplier</html>",
        )
        self.app = TIAApplication(
            foundation,
            trade_requests=self.requests,
            discovery=DiscoveryIngestionService(self.discovery),
            counterparties=self.counterparties,
            evidence=self.evidence,
            website_inspection=WebsiteInspectionService(
                self.evidence, fetcher=website_fetcher,
            ),
            verification=CounterpartyVerificationService(self.evidence, self.verifications),
            rfqs=self.rfqs,
            offer_intake=OfferIntakeService(
                requests=self.requests,
                counterparties=self.counterparties,
                evidence=self.evidence,
                offers=self.offers,
            ),
            offers=self.offers,
            commercial_analysis=CommercialAnalysisService(
                offers=self.offers, analyses=self.analyses,
            ),
            risk_reviews=RiskReviewService(
                offers=self.offers, evidence=self.evidence, reviews=self.risks,
            ),
            reporting=reporting,
        )

    def tearDown(self):
        self.connection.close()

    def test_request_discovery_verification_rfq_offer_analysis_risk_and_report(self):
        request = self.app.create_trade_request_as(self.context, TradeRequest(
            request_id="REQ-OP-ACCEPT-001",
            scope=self.scope,
            title="Crude Fish Oil — Food-Grade Raw Material",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements(
                "Crude Fish Oil", "Food-grade raw material",
                epa_dha_min_pct=Decimal("25"),
                ffa_max_pct=Decimal("10"),
            ),
            target_countries=("Peru", "Morocco", "Mauritania"),
            annual_quantity_tonnes=Decimal("30000"),
            trial_lot_min_tonnes=Decimal("500"),
            trial_lot_max_tonnes=Decimal("1000"),
            destination_ports=("Shenzhen", "Shanghai"),
            open_questions=("Confirm buyer's TOTOX requirement.",),
            created_by="UNTRUSTED-CALLER",
            created_at="2026-11-27T13:00:00Z",
        ))
        ready = TradeRequestLifecycle.transition(
            request, target=TradeRequestStatus.READY_FOR_DISCOVERY,
            actor_id="EMP-001", occurred_at="2026-11-27T13:02:00Z",
        )
        self.requests.save(ready, expected_version=request.version)
        discovering = TradeRequestLifecycle.transition(
            ready, target=TradeRequestStatus.IN_DISCOVERY,
            actor_id="EMP-001", occurred_at="2026-11-27T13:03:00Z",
        )
        self.requests.save(discovering, expected_version=ready.version)

        discovery_result = self.app.run_discovery_as(
            self.context, request_id=request.request_id,
            business_id="BUS-TIA", adapter=FakeDiscoveryAdapter(),
        )
        self.assertEqual((discovery_result.accepted_count, discovery_result.duplicate_count), (1, 0))
        candidate = self.discovery.list_for_request(
            request.request_id, business_id="BUS-TIA",
        )[0]

        counterparty = self.app.create_counterparty_as(self.context, CounterpartyProfile(
            counterparty_id="CP-OP-ACCEPT-001",
            scope=self.scope,
            legal_name=candidate.legal_name,
            country=candidate.country,
            roles=candidate.roles,
            source_refs=(candidate.source_url,),
            website_url=candidate.website_url,
        ))
        evidence_items = self.app.inspect_counterparty_website_as(
            self.context, counterparty_id=counterparty.counterparty_id,
            business_id="BUS-TIA", adapter=FakeWebsiteAdapter(),
        )
        self.assertEqual(len(evidence_items), 1)
        evidence = evidence_items[0]
        check = self.app.record_verification_as(
            self.context,
            counterparty_id=counterparty.counterparty_id,
            business_id="BUS-TIA",
            criterion_key="export_activity",
            outcome=VerificationOutcome.CONFIRMED,
            evidence_ids=(evidence.evidence_id,),
            rationale="The supplier website statement was reviewed; independent corroboration is still required.",
            reviewed_at="2026-11-27T13:12:00Z",
        )

        rfq = self.app.create_rfq_as(self.context, RFQDraft(
            rfq_id="RFQ-OP-ACCEPT-001",
            request_id=request.request_id,
            counterparty_id=counterparty.counterparty_id,
            scope=self.scope,
            subject="Request for Quotation — Crude Fish Oil",
            body="Please provide a formal quote, available quantity, lead time and supporting documents.",
            requested_quantity_tonnes=Decimal("1000"),
            requested_delivery_terms="CIF",
            destination_port="Shanghai",
            requested_documents=("COA", "Certificate of Origin", "Packing List"),
            open_questions=("Confirm TOTOX with buyer before final specification.",),
            created_by="UNTRUSTED-CALLER",
            created_at="2026-11-27T13:15:00Z",
        ))
        submitted_rfq = self.app.submit_rfq_for_approval_as(
            self.context, rfq_id=rfq.rfq_id, business_id="BUS-TIA",
            occurred_at="2026-11-27T13:17:00Z",
        )
        self.assertEqual(submitted_rfq.status, RFQStatus.READY_FOR_APPROVAL)
        approval = self.foundation_repo.approval_requests[submitted_rfq.approval_request_id]
        self.assertEqual(approval.status.value, "submitted")

        offer = self.app.receive_offer_as(self.context, Offer(
            offer_id="OFF-OP-ACCEPT-001",
            request_id=request.request_id,
            counterparty_id=counterparty.counterparty_id,
            scope=self.scope,
            source_reference="INBOUND-EMAIL-001",
            quoted_at="2026-11-27T13:20:00Z",
            price_per_tonne=Decimal("1250"),
            currency="USD",
            quantity_min_tonnes=Decimal("500"),
            quantity_max_tonnes=Decimal("1000"),
            incoterm_code="CIF",
            delivery_port="Shanghai",
            quality_specs=(
                OfferQualitySpec("EPA+DHA", "25", "%"),
                OfferQualitySpec("FFA", "10", "%"),
            ),
            source_evidence_ids=(evidence.evidence_id,),
            created_by="UNTRUSTED-CALLER",
            created_at="2026-11-27T13:21:00Z",
            original_price_text="USD 1,250 per tonne CIF Shanghai",
            open_questions=("Confirm offer validity and payment terms.",),
        ))
        analysis = self.app.analyze_offers_as(
            self.context,
            scenarios=(LandedCostScenario(
                offer=offer,
                base_currency="USD",
                offer_fx_rate_to_base=Decimal("1"),
                required_component_keys=("freight", "insurance"),
                cost_components=(
                    CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                    CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
                ),
                analyst_id="UNTRUSTED-CALLER",
                analyzed_at="2026-11-27T13:30:00Z",
                selling_price_per_tonne=Decimal("1600"),
                selling_price_currency="USD",
                selling_price_fx_rate_to_base=Decimal("1"),
                assumptions=("Analyst-supplied FX rate.",),
                excluded_costs=("Customs and inland delivery excluded pending data.",),
            ),),
            analyzed_at="2026-11-27T13:30:00Z",
        )
        self.assertEqual(analysis.analyst_id, "EMP-001")
        self.assertEqual(analysis.results[0].total_landed_cost_per_tonne, Decimal("1370"))
        self.assertEqual(analysis.results[0].gross_margin_per_tonne, Decimal("230"))

        risk = self.app.record_offer_risk_review_as(
            self.context,
            offer_id=offer.offer_id,
            business_id="BUS-TIA",
            disposition=RiskDisposition.HOLD_FOR_CLARIFICATION,
            rationale="Independent corroboration of export activity is still required.",
            flags=(RiskFlag(
                risk_key="export_activity",
                severity=RiskSeverity.MEDIUM,
                rationale="A website statement is not independent corroboration.",
                evidence_ids=(evidence.evidence_id,),
                mitigation="Request shipment or official registry evidence.",
            ),),
            reviewed_at="2026-11-27T13:35:00Z",
        )

        report = self.app.generate_report_as(
            self.context,
            request_id=request.request_id,
            business_id="BUS-TIA",
            generated_at="2026-11-27T13:40:00Z",
        )
        persisted = self.reports.get_for_business(report.report_id, business_id="BUS-TIA")
        self.assertEqual(persisted, report)
        self.assertEqual(report.generated_by, "EMP-001")
        self.assertEqual(report.scope, self.scope)
        self.assertEqual(report.discovery_candidate_ids, (candidate.candidate_id,))
        self.assertEqual(report.counterparty_ids, (counterparty.counterparty_id,))
        self.assertEqual(report.verification_check_ids, (check.check_id,))
        self.assertEqual(report.rfq_ids, (rfq.rfq_id,))
        self.assertEqual(report.offer_ids, (offer.offer_id,))
        self.assertEqual(report.analysis_ids, (analysis.analysis_id,))
        self.assertEqual(report.risk_review_ids, (risk.review_id,))
        self.assertEqual(report.evidence_ids, (evidence.evidence_id,))
        self.assertIn("Confirm buyer's TOTOX requirement.", report.open_items)
        self.assertIn("Confirm offer validity and payment terms.", report.open_items)
        self.assertIn("OFF-OP-ACCEPT-001: Request shipment or official registry evidence.", report.open_items)
        self.assertIn("No offer is accepted", report.markdown)
        self.assertIn("1. Trade Request", report.markdown)
        self.assertIn("10. Open Items & Limitations", report.markdown)

        actions = {event.action for event in self.foundation_repo.audit_events}
        self.assertTrue({
            "tia.request.create", "tia.discovery.run", "tia.counterparty.create",
            "tia.website.inspect", "tia.verification.record", "tia.rfq.create",
            "tia.rfq.submit_for_approval", "tia.offer.receive", "tia.analysis.run",
            "tia.risk.review", "tia.report.generate",
        }.issubset(actions))


if __name__ == "__main__":
    unittest.main()
