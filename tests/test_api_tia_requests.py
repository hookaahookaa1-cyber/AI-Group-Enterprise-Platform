"""HTTP acceptance tests for authenticated TIA trade-request routes."""
from tia.website_intelligence.postgres_retrieval_limiter import InMemoryRetrievalReservationLimiter

from contextlib import contextmanager
import sqlite3
from dataclasses import replace
from decimal import Decimal
import unittest
from types import SimpleNamespace

from fastapi.testclient import TestClient

from ai_group_api.app import create_app
from ai_group_api.google_auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME
from group_foundation.models import ApprovalRequestStatus, Scope
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, SourceRetrievalAuthorizationGrant,
)
from tia.application import (
    TIAApplication, TIAResearchAttemptAlreadyClaimed, TIAResearchIntegrationError,
    _tia_idempotent_request_id, _validate_tia_request_idempotency_key,
)
from tia.discovery.research_run_coverage import (
    TIAResearchProviderAttempt, TIAResearchRunCoverage, idempotency_digest,
)
from tia.analysis.repository import SQLiteCommercialAnalysisRepository
from tia.analysis.service import CommercialAnalysisService
from tia.analysis.risk import RiskReviewService
from tia.analysis.risk_repository import SQLiteRiskReviewRepository
from tia.analysis.operational_repository import SQLiteOperationalAssessmentRepository
from tia.analysis.operational_service import OperationalAssessmentService
from tia.companies.sqlite_repository import SQLiteCounterpartyRepository
from tia.evidence.sqlite_repository import SQLiteTIAEvidenceRepository
from tia.offers.intake import OfferIntakeService
from tia.offers.sqlite_repository import SQLiteOfferRepository
from tia.provenance.sqlite_repository import (
    SQLiteOfferFactEvidenceLinkRepository, SQLiteAnalysisInputEvidenceLinkRepository,
)
from tia.outreach.sqlite_repository import SQLiteRFQRepository
from tia.requests.sqlite_repository import SQLiteTradeRequestRepository
from tia.discovery.models import CandidateSeed, DiscoveryCandidate
from tia.discovery.ingestion import DiscoveryIngestionService
from tia.discovery.sqlite_repository import SQLiteDiscoveryRepository
from tia.companies.models import CounterpartyRole
from tia.website_intelligence.inspection import WebsiteInspectionService
from tia.website_intelligence.pinned_http import PinnedWebsiteHTTPFetcher
from tia.reporting.service import TIAReportService
from tia.reporting.sqlite_repository import SQLiteTIAReportRepository
from tia.verification.sqlite_repository import SQLiteVerificationRepository
from tia.verification.service import CounterpartyVerificationService
from tia.research_integration.contracts import (
    ResearchReadOutcome, ResearchReadPage, ResearchSourceMetadata,
    ResearchCoverageAssertionReference,
)


class _Principal:
    employee_id = "EMP-TIA-OWNER"


class _Context:
    principal = _Principal()
    session_id = "s" * 32


class _Business:
    group_id = "GRP-TIA"
    company_id = "CO-TIA"
    business_id = "BUS-TIA"


class _Businesses:
    def get(self, business_id):
        return _Business() if business_id == "BUS-TIA" else None


class _FoundationRepository:
    def __init__(self, connection):
        self.connection = connection
        self.businesses = _Businesses()
        self.audit_events = []
        self.approval_requests = {}

    def get_business(self, business_id):
        return self.businesses.get(business_id)

    def get_approval_request(self, request_id):
        return self.approval_requests.get(request_id)

    @contextmanager
    def transaction(self):
        try:
            yield
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def append_audit(self, event):
        self.audit_events.append(event)


class _Foundation:
    def __init__(self, connection):
        self.repository = _FoundationRepository(connection)
        self.authorization_checks = []

    def resume_session(self, session_id):
        if session_id != "s" * 32:
            raise ValueError("invalid session")
        return _Context()

    def verify_csrf_token(self, session_id, token):
        return session_id == "s" * 32 and token == "c" * 43

    def create_approval_request_as(self, context, *, request_id, action, business_id):
        item = SimpleNamespace(
            request_id=request_id,
            action=action,
            scope_key=f"business:{business_id}",
            requester_id=context.principal.employee_id,
            preparer_id=context.principal.employee_id,
            status=ApprovalRequestStatus.DRAFT,
        )
        self.repository.approval_requests[request_id] = item
        return item

    def submit_approval_request_as(self, context, request_id):
        item = self.repository.approval_requests[request_id]
        item.status = ApprovalRequestStatus.SUBMITTED
        return item

    def check_scope_access_as(self, context, *, permission, scope):
        if self.repository.connection.in_transaction:
            raise RuntimeError("standalone authorization requires an idle repository connection")
        self.authorization_checks.append((permission, self.repository.connection.in_transaction))
        if context.principal.employee_id != "EMP-TIA-OWNER" or not isinstance(scope, Scope):
            raise PermissionError("denied")
        if scope.business_id != "BUS-TIA" or permission not in {
            "tia.request.create", "tia.request.read", "tia.request.transition",
            "tia.discovery.run",
            "tia.counterparty.create", "tia.counterparty.read", "tia.evidence.add",
            "tia.website.inspect", "tia.verification.record",
            "tia.rfq.create", "tia.rfq.read", "tia.rfq.submit",
            "tia.offer.receive", "tia.offer.read", "tia.analysis.run",
            "tia.analysis.read", "tia.risk.review", "tia.report.generate",
        }:
            raise PermissionError("denied")


from tia.research_integration.source_retrieval_contracts import ApprovedSourceRetrievalMetadata


class _D03ResearchReadPort:
    def __init__(self):
        self.calls = []

    @staticmethod
    def _page(scope, items):
        return ResearchReadPage(
            ResearchReadOutcome.COMPLETE, scope, "query-v1",
            "snapshot-v1", "source_id ASC", True, None, tuple(items),
        )

    def list_approved_sources(self, context, *, scope, purpose, correlation_id, cursor=None, page_size=100):
        self.calls.append(("sources", scope, purpose))
        return self._page(scope, (ResearchSourceMetadata(
            "SRC-API-1", 4, "approved", scope, "tier_1",
            "public research", {}, "source-v4",
        ),))

    def read_approved_source(
        self, context, *, scope, source_id, expected_source_version, purpose, correlation_id,
    ):
        self.calls.append(("approved_source_policy", source_id, expected_source_version, scope, purpose))
        if (source_id, expected_source_version) != ("SRC-API-1", 4):
            return self._page(scope, ())
        return self._page(scope, (ApprovedSourceRetrievalMetadata(
            source_id=source_id,
            source_version=expected_source_version,
            scope=scope,
            source_locator="https://supplier.example/",
            retrieval_mode="automated_http_v1",
            rate_limit_per_minute=10,
            permitted_use="public research",
            terms_ref="terms-v1", license_ref="license-v1",
            access_policy_ref="access-v1", robots_policy_ref="robots-v1",
            trust_tier="tier_1", reviewed_by="EMP-TIA-OWNER",
            reviewed_at="2026-12-01T00:00:00Z",
            owner_approval_ref="approval-source-1",
        ),))

    def read_source_retrieval_grant(
        self, context, *, grant_id, source_id, source_version, scope, purpose, correlation_id,
    ):
        self.calls.append(("retrieval_grant", grant_id, source_id, source_version, scope, purpose))
        if (grant_id, source_id, source_version) != ("GRANT-WEB-1", "SRC-API-1", 4):
            return None
        return SourceRetrievalAuthorizationGrant(
            grant_id="GRANT-WEB-1", source_id="SRC-API-1", source_version=4,
            scope=scope, origin="https://supplier.example", path_prefix="/",
            purpose="tia.website.inspect", permitted_use="public research",
            terms_verification=PolicyVerification.VERIFIED,
            license_verification=PolicyVerification.VERIFIED,
            access_verification=PolicyVerification.VERIFIED,
            robots_verification=PolicyVerification.VERIFIED,
            policy_verification_ref="policy-verification://synthetic",
            terms_ref="terms-v1", license_ref="license-v1",
            access_policy_ref="access-v1", robots_policy_ref="robots-v1",
            approval_ref="approval-grant-1", approved_by="EMP-TIA-OWNER",
            approved_at="2026-12-01T00:00:00Z", effective_at="2026-12-01T00:00:00Z",
            expires_at="2099-12-31T23:59:59Z",
        )

    def list_approved_source_coverage(
        self, context, *, scope, source_refs, purpose, correlation_id,
        cursor=None, page_size=100,
    ):
        self.calls.append(("coverage", scope, source_refs, purpose))
        return self._page(scope, (ResearchCoverageAssertionReference(
            assertion_id="COV-API-1", source_id="SRC-API-1",
            source_version=4, assertion_version=2, scope=scope,
            dimension="geography", coverage_disposition="supported",
            claim_label="Official exporter register in Peru",
            evidence_refs=("D03-EVIDENCE-1",), freshness_state="fresh",
            status="approved", version=2,
        ),))


class TIARequestApiTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", check_same_thread=False)
        self.foundation = _Foundation(self.connection)
        self.repository = SQLiteTradeRequestRepository(self.connection)
        self.counterparties = SQLiteCounterpartyRepository(self.connection)
        self.evidence = SQLiteTIAEvidenceRepository(self.connection)
        self.rfqs = SQLiteRFQRepository(self.connection)
        self.offers = SQLiteOfferRepository(self.connection)
        self.offer_fact_evidence_links = SQLiteOfferFactEvidenceLinkRepository(self.connection)
        self.analysis_input_evidence_links = SQLiteAnalysisInputEvidenceLinkRepository(self.connection)
        self.analyses = SQLiteCommercialAnalysisRepository(self.connection)
        self.commercial_analysis = CommercialAnalysisService(
            offers=self.offers, analyses=self.analyses,
        )
        self.discovery_repository = SQLiteDiscoveryRepository(self.connection)
        self.verifications = SQLiteVerificationRepository(self.connection)
        self.risk_reviews = SQLiteRiskReviewRepository(self.connection)
        self.reports = SQLiteTIAReportRepository(self.connection)
        self.operational_assessments = SQLiteOperationalAssessmentRepository(self.connection)
        self.operational_assessment_service = OperationalAssessmentService(
            requests=self.repository, assessments=self.operational_assessments,
        )
        self.risk_review_service = RiskReviewService(
            offers=self.offers, evidence=self.evidence, reviews=self.risk_reviews,
        )
        self.reporting_service = TIAReportService(
            requests=self.repository,
            discovery=self.discovery_repository,
            counterparties=self.counterparties,
            evidence=self.evidence,
            verifications=self.verifications,
            offers=self.offers,
            analyses=self.analyses,
            risk_reviews=self.risk_reviews,
            rfqs=self.rfqs,
            reports=self.reports,
            operational_assessments=self.operational_assessments,
        )
        self.offer_intake = OfferIntakeService(
            requests=self.repository,
            counterparties=self.counterparties,
            evidence=self.evidence,
            offers=self.offers,
        )
        self.website_fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: ("93.184.216.34",),
            automated_retrieval_enabled=True,
            activated_source_ids={"SRC-API-1"},
            retrieval_limiter=InMemoryRetrievalReservationLimiter(),
        )
        self.website_fetcher._request_once = lambda url, ip, *, deadline: (
            200,
            {"content-type": "text/html"},
            b"<html><head><title>Andes Marine Oils</title><meta name='description' content='Marine oil processing and export'></head><body><h1>Fish oil products</h1><a href='mailto:export@andes.example'>Contact export</a></body></html>",
        )
        self.d03_read_port = _D03ResearchReadPort()
        self.tia = TIAApplication(
            self.foundation,
            trade_requests=self.repository,
            counterparties=self.counterparties,
            evidence=self.evidence,
            rfqs=self.rfqs,
            offer_intake=self.offer_intake,
            offers=self.offers,
            offer_fact_evidence_links=self.offer_fact_evidence_links,
            analysis_input_evidence_links=self.analysis_input_evidence_links,
            commercial_analysis=self.commercial_analysis,
            risk_reviews=self.risk_review_service,
            reporting=self.reporting_service,
            operational_assessment=self.operational_assessment_service,
            discovery=DiscoveryIngestionService(self.discovery_repository),
            verification=CounterpartyVerificationService(self.evidence, self.verifications),
            website_inspection=WebsiteInspectionService(
                self.evidence, fetcher=self.website_fetcher,
            ),
            research_read_port=self.d03_read_port,
        )
        self.app = create_app(
            foundation_application=self.foundation,
            tia_application=self.tia,
        )
        self.client = TestClient(self.app)
        self.client.cookies.set(SESSION_COOKIE_NAME, "s" * 32)
        self.client.cookies.set(CSRF_COOKIE_NAME, "c" * 43)
        self.headers = {"x-csrf-token": "c" * 43}

    def tearDown(self):
        self.client.close()
        self.connection.close()

    def test_tia_request_idempotency_key_uses_visible_ascii_only(self):
        with self.assertRaises(ValueError):
            _validate_tia_request_idempotency_key("clé")
        with self.assertRaises(ValueError):
            _validate_tia_request_idempotency_key("key with spaces")

    def test_tia_request_idempotency_identity_is_actor_and_exact_scope_bound(self):
        key = "same-key"
        scope = Scope("GRP-TIA", company_id="CO-TIA", business_id="BUS-TIA")
        other_business = Scope(
            "GRP-TIA", company_id="CO-TIA", business_id="BUS-OTHER",
        )
        self.assertNotEqual(
            _tia_idempotent_request_id("EMP-001", scope, key),
            _tia_idempotent_request_id("EMP-001", other_business, key),
        )
        self.assertNotEqual(
            _tia_idempotent_request_id("EMP-001", scope, key),
            _tia_idempotent_request_id("EMP-002", scope, key),
        )

    def test_create_trade_request_idempotency_key_replays_after_lost_http_ack(self):
        payload = {
            "scope": {
                "group_id": "GRP-TIA", "company_id": "CO-TIA",
                "business_id": "BUS-TIA",
            },
            "title": "Idempotent crude fish oil request",
            "product": {"product_name": "Crude Fish Oil"},
        }
        key = "a" * 256
        headers = {**self.headers, "Idempotency-Key": key}

        first = self.client.post(
            "/api/v1/tia/requests", headers=headers, json=payload,
        )
        self.assertEqual(first.status_code, 201, first.text)
        self.assertFalse(first.json()["idempotent_replay"])
        request_id = first.json()["request_id"]
        self.assertRegex(request_id, r"^REQ-[0-9A-F]{32}$")

        # Simulate the HTTP acknowledgement being lost after the committed response.
        replay = self.client.post(
            "/api/v1/tia/requests", headers=headers, json=payload,
        )
        self.assertEqual(replay.status_code, 200, replay.text)
        self.assertEqual(
            {"request_id": request_id, "idempotent_replay": True},
            replay.json(),
        )
        records = self.repository.list_for_business("BUS-TIA")
        self.assertEqual(1, len(records))
        self.assertEqual(request_id, records[0].request_id)
        create_events = tuple(
            event for event in self.foundation.repository.audit_events
            if event.action == "tia.request.create"
            and event.resource_type == "trade_request"
            and event.resource_id == request_id
        )
        self.assertEqual(1, len(create_events))
        stored_json = self.connection.execute(
            "SELECT record_json FROM tia_trade_requests WHERE request_id = ?",
            (request_id,),
        ).fetchone()[0]
        self.assertNotIn(key, stored_json)

    def test_create_trade_request_same_key_with_changed_payload_conflicts(self):
        headers = {**self.headers, "Idempotency-Key": "tia-create-conflict-001"}
        base_payload = {
            "scope": {
                "group_id": "GRP-TIA", "company_id": "CO-TIA",
                "business_id": "BUS-TIA",
            },
            "title": "Original request",
            "product": {"product_name": "Crude Fish Oil"},
        }
        first = self.client.post(
            "/api/v1/tia/requests", headers=headers, json=base_payload,
        )
        self.assertEqual(first.status_code, 201, first.text)
        changed_payload = {**base_payload, "title": "Changed request"}

        conflict = self.client.post(
            "/api/v1/tia/requests", headers=headers, json=changed_payload,
        )
        self.assertEqual(conflict.status_code, 409, conflict.text)
        self.assertEqual("tia_request_idempotency_conflict", conflict.json()["detail"])
        self.assertEqual(1, len(self.repository.list_for_business("BUS-TIA")))
        create_events = tuple(
            event for event in self.foundation.repository.audit_events
            if event.action == "tia.request.create"
            and event.resource_type == "trade_request"
        )
        self.assertEqual(1, len(create_events))

    def test_create_trade_request_rejects_invalid_idempotency_key(self):
        headers = {**self.headers, "Idempotency-Key": "not a valid key"}
        response = self.client.post(
            "/api/v1/tia/requests",
            headers=headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Invalid idempotency key",
                "product": {"product_name": "Crude Fish Oil"},
            },
        )
        self.assertEqual(422, response.status_code, response.text)
        too_long = self.client.post(
            "/api/v1/tia/requests",
            headers={**self.headers, "Idempotency-Key": "a" * 257},
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Oversized idempotency key",
                "product": {"product_name": "Crude Fish Oil"},
            },
        )
        self.assertEqual(422, too_long.status_code, too_long.text)
        self.assertEqual((), self.repository.list_for_business("BUS-TIA"))
        self.assertEqual((), tuple(self.foundation.repository.audit_events))

    def test_product_requirements_endpoint_is_progressive_and_read_only(self):
        scenarios = (
            ("Crude Fish Oil", "product_matching",
             ["grade_or_intended_use", "epa_dha_min_pct", "ffa_max_pct", "totox_max"]),
            ("Thermal Coal", "product_matching",
             ["grade_or_intended_use", "gross_calorific_value", "sulfur_max_pct", "ash_max_pct", "moisture_max_pct"]),
            ("Polish Apples", "product_matching",
             ["variety", "grade_or_intended_use", "packaging", "harvest_season"]),
        )
        for product_name, stage, expected_missing in scenarios:
            with self.subTest(product=product_name):
                created = self.client.post(
                    "/api/v1/tia/requests", headers=self.headers,
                    json={
                        "scope": {"group_id": "GRP-TIA", "company_id": "CO-TIA", "business_id": "BUS-TIA"},
                        "title": f"Progressive intake: {product_name}",
                        "product": {"product_name": product_name},
                    },
                )
                self.assertEqual(created.status_code, 201, created.text)
                request_id = created.json()["request_id"]

                initial = self.client.get(
                    f"/api/v1/tia/requests/{request_id}/product-requirements",
                    params={"business_id": "BUS-TIA"},
                )
                self.assertEqual(initial.status_code, 200, initial.text)
                self.assertTrue(initial.json()["is_ready_for_stage"])
                self.assertEqual(initial.json()["missing_fields"], [])

                matching = self.client.get(
                    f"/api/v1/tia/requests/{request_id}/product-requirements",
                    params={"business_id": "BUS-TIA", "stage": stage},
                )
                self.assertEqual(matching.status_code, 200, matching.text)
                payload = matching.json()
                self.assertEqual(payload["product_family"], {
                    "Crude Fish Oil": "crude_fish_oil",
                    "Thermal Coal": "coal",
                    "Polish Apples": "apples",
                }[product_name])
                self.assertEqual(payload["request_version"], 1)
                self.assertEqual(payload["missing_fields"], expected_missing)
                self.assertEqual(len(payload["clarification_questions"]), len(expected_missing))
                self.assertFalse(payload["is_ready_for_stage"])
                self.assertEqual(
                    self.repository.get_for_business(request_id, business_id="BUS-TIA").version,
                    1,
                )

        actions = [event.action for event in self.foundation.repository.audit_events]
        self.assertIn("tia.request.read", actions)
        self.assertNotIn("tia.request.requirements.update", actions)

    def test_research_coverage_endpoint_returns_descriptive_unknown_evidence(self):
        created = self.client.post(
            "/api/v1/tia/requests", headers=self.headers,
            json={
                "scope": {"group_id": "GRP-TIA", "company_id": "CO-TIA", "business_id": "BUS-TIA"},
                "title": "Peru crude fish oil supplier search",
                "trade_type": "cross_trade",
                "product": {"product_name": "Crude Fish Oil"},
                "supplier_countries": ["Peru"],
                "buyer_country": "China",
                "destination_country": "China",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        request_id = created.json()["request_id"]

        response = self.client.get(
            f"/api/v1/tia/requests/{request_id}/research-coverage",
            params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["request_id"], request_id)
        self.assertEqual(payload["request_version"], 1)
        self.assertEqual(payload["scope"], {
            "group_id": "GRP-TIA", "company_id": "CO-TIA", "business_id": "BUS-TIA",
        })
        self.assertEqual(payload["outcome"], "unknown")
        self.assertTrue(payload["read_complete"])
        self.assertEqual(payload["selected_source_ids"], [])
        self.assertEqual(
            [item["country"] for item in payload["requirements"]],
            ["Peru", "China", "China"],
        )
        self.assertEqual(
            [call[0] for call in self.d03_read_port.calls],
            ["sources", "coverage"],
        )
        self.assertEqual(
            self.d03_read_port.calls[1][2],
            (("SRC-API-1", 4),),
        )
        self.assertEqual(
            payload["source_coverage"][0]["assertions"][0]["claim_label"],
            "Official exporter register in Peru",
        )
        self.assertIn("TAXONOMY_AUTHORITY_NOT_APPROVED", payload["gap_codes"])
        self.assertIn("FRESHNESS_PROFILE_NOT_APPROVED", payload["gap_codes"])

    def test_research_coverage_endpoint_fails_closed_when_d03_is_unavailable(self):
        created = self.client.post(
            "/api/v1/tia/requests", headers=self.headers,
            json={
                "scope": {"group_id": "GRP-TIA", "company_id": "CO-TIA", "business_id": "BUS-TIA"},
                "title": "Research coverage unavailable",
                "trade_type": "export",
                "product": {"product_name": "Egyptian Coal"},
                "supplier_countries": ["Egypt"],
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        self.tia.research_read_port = None
        response = self.client.get(
            f"/api/v1/tia/requests/{created.json()['request_id']}/research-coverage",
            params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], "tia_research_integration_unavailable")
        self.assertEqual(self.d03_read_port.calls, [])

    def test_operational_readiness_does_not_block_the_three_pilot_intake_archetypes(self):
        scenarios = (
            {
                "title": "Crude fish oil cross trade", "trade_type": "cross_trade",
                "product": {"product_name": "Crude Fish Oil", "grade_or_intended_use": "Food-grade raw material"},
                "supplier_countries": ["Peru", "Morocco", "Mauritania"],
                "buyer_country": "China", "destination_country": "China",
                "destination_ports": ["Shenzhen", "Shanghai"],
                "selected_operational_modules": ["shipping_feasibility", "landed_cost", "customs_trade"],
            },
            {
                "title": "Egyptian coal export discovery", "trade_type": "export",
                "product": {"product_name": "Egyptian Coal"},
                "selected_operational_modules": ["shipping_feasibility", "customs_trade"],
            },
            {
                "title": "Polish apples import discovery", "trade_type": "import",
                "product": {"product_name": "Apples"},
                "supplier_countries": ["Poland"], "buyer_country": "Egypt",
                "destination_country": "Egypt",
                "selected_operational_modules": ["shipping_feasibility", "customs_trade", "licensing_compliance"],
            },
        )
        for scenario in scenarios:
            with self.subTest(title=scenario["title"]):
                created = self.client.post(
                    "/api/v1/tia/requests", headers=self.headers,
                    json={
                        "scope": {"group_id": "GRP-TIA", "company_id": "CO-TIA", "business_id": "BUS-TIA"},
                        **scenario,
                    },
                )
                self.assertEqual(created.status_code, 201, created.text)
                request_id = created.json()["request_id"]
                assessed = self.client.post(
                    f"/api/v1/tia/requests/{request_id}/operational-assessments",
                    params={"business_id": "BUS-TIA"}, headers=self.headers,
                    json={"inputs": []},
                )
                self.assertEqual(assessed.status_code, 200, assessed.text)
                statuses = {item["module"]: item["status"] for item in assessed.json()["results"]}
                self.assertTrue(all(
                    statuses[module] == "incomplete"
                    for module in scenario["selected_operational_modules"]
                ))
                stored = self.repository.get_for_business(request_id, business_id="BUS-TIA")
                self.assertEqual(stored.title, scenario["title"])
                self.assertEqual(stored.status.value, "draft")

    def test_operational_assessment_api_is_authenticated_persisted_and_included_in_report(self):
        created = self.client.post(
            "/api/v1/tia/requests", headers=self.headers,
            json={
                "scope": {"group_id": "GRP-TIA", "company_id": "CO-TIA", "business_id": "BUS-TIA"},
                "title": "Crude fish oil operational qualification",
                "trade_type": "cross_trade",
                "product": {"product_name": "Crude Fish Oil"},
                "selected_operational_modules": ["shipping_feasibility", "tax"],
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        request_id = created.json()["request_id"]
        payload = {"inputs": [
            {
                "key": "origin_port", "value": "Callao",
                "source_reference": "SRC-PORT-01",
                "origin": "source_stated", "verification_state": "unverified",
                "source_evidence_ids": ["EVD-PORT-01"],
                "source_published_at": "2026-12-10T09:00:00Z",
                "observed_at": "2026-12-10T09:30:00Z",
                "collected_at": "2026-12-10T09:35:00Z",
                "confidence_note": "Issuer source; not independently corroborated.",
            },
            {"key": "destination_port", "value": "Shenzhen"},
            {"key": "cargo_description", "value": "Crude fish oil"},
            {"key": "cargo_quantity", "value": "500 MT", "source_reference": "SRC-QTY-01"},
            {"key": "ready_date", "value": "2027-01-15"},
            {"key": "transport_mode", "value": "ocean"},
        ]}
        endpoint = f"/api/v1/tia/requests/{request_id}/operational-assessments"
        missing_csrf = self.client.post(endpoint, params={"business_id": "BUS-TIA"}, json=payload)
        self.assertEqual(missing_csrf.status_code, 403, missing_csrf.text)
        assessed = self.client.post(
            endpoint, params={"business_id": "BUS-TIA"}, headers=self.headers, json=payload,
        )
        self.assertEqual(assessed.status_code, 200, assessed.text)
        body = assessed.json()
        self.assertEqual(body["version"], 1)
        origin_input = next(item for item in body["inputs"] if item["key"] == "origin_port")
        self.assertEqual(origin_input["origin"], "source_stated")
        self.assertEqual(origin_input["verification_state"], "unverified")
        self.assertEqual(origin_input["source_evidence_ids"], ["EVD-PORT-01"])
        self.assertEqual(origin_input["confidence_note"], "Issuer source; not independently corroborated.")
        self.assertFalse(body["reused"])
        by_module = {item["module"]: item for item in body["results"]}
        self.assertEqual(by_module["shipping_feasibility"]["status"], "ready_for_analyst")
        self.assertEqual(by_module["tax"]["status"], "incomplete")
        self.assertIn("tax_base", by_module["tax"]["missing_inputs"])
        self.assertEqual(
            self.operational_assessments.latest_for_request(request_id, business_id="BUS-TIA").version,
            1,
        )
        reused = self.client.post(
            endpoint, params={"business_id": "BUS-TIA"}, headers=self.headers, json=payload,
        )
        self.assertEqual(reused.status_code, 200, reused.text)
        self.assertTrue(reused.json()["reused"])
        self.assertEqual(reused.json()["assessment_id"], body["assessment_id"])
        denied = self.client.post(
            endpoint, params={"business_id": "BUS-OTHER"}, headers=self.headers, json=payload,
        )
        self.assertEqual(denied.status_code, 403, denied.text)
        report = self.client.post(
            "/api/v1/tia/reports", params={"business_id": "BUS-TIA"},
            headers=self.headers, json={"request_id": request_id},
        )
        self.assertEqual(report.status_code, 201, report.text)
        self.assertIn("Operational Analysis Readiness & History", report.json()["markdown"])
        self.assertIn("shipping_feasibility: ready_for_analyst", report.json()["markdown"])
        self.assertIn("tax: incomplete", report.json()["markdown"])
        self.assertIn("SRC-PORT-01", report.json()["markdown"])
        self.assertIn("origin: source_stated; verification: unverified", report.json()["markdown"])
        self.assertIn("evidence refs: EVD-PORT-01", report.json()["markdown"])
        self.assertIn("confidence note: Issuer source", report.json()["markdown"])
        operational_events = {
            event.action: event
            for event in self.foundation.repository.audit_events
            if event.action in {
                "tia.operational_analysis.run",
                "tia.operational_analysis.reuse",
            }
        }
        self.assertEqual(
            set(operational_events),
            {"tia.operational_analysis.run", "tia.operational_analysis.reuse"},
        )
        for event in operational_events.values():
            self.assertEqual(event.actor_id, "EMP-TIA-OWNER")
            self.assertEqual(event.resource_type, "operational_assessment")
            self.assertEqual(event.resource_id, body["assessment_id"])
            self.assertEqual(event.scope_key, "business:BUS-TIA")
            self.assertEqual(event.outcome, "completed")


    def test_operational_assessment_api_versions_changed_inputs_and_reports_full_history(self):
        created = self.client.post(
            "/api/v1/tia/requests", headers=self.headers,
            json={
                "scope": {"group_id": "GRP-TIA", "company_id": "CO-TIA", "business_id": "BUS-TIA"},
                "title": "Fish oil shipping assessment history",
                "trade_type": "cross_trade",
                "product": {"product_name": "Crude Fish Oil"},
                "selected_operational_modules": ["shipping_feasibility", "tax"],
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        request_id = created.json()["request_id"]
        endpoint = f"/api/v1/tia/requests/{request_id}/operational-assessments"
        first_payload = {"inputs": [
            {"key": "origin_port", "value": "Callao"},
            {"key": "destination_port", "value": "Shenzhen"},
            {"key": "cargo_description", "value": "Crude fish oil"},
            {"key": "cargo_quantity", "value": "500 MT", "source_reference": "SRC-QTY-V1"},
            {"key": "ready_date", "value": "2027-01-15"},
            {"key": "transport_mode", "value": "ocean"},
        ]}
        first = self.client.post(
            endpoint, params={"business_id": "BUS-TIA"},
            headers=self.headers, json=first_payload,
        )
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(first.json()["version"], 1)
        self.assertFalse(first.json()["reused"])

        second_payload = {"inputs": [
            *first_payload["inputs"][:3],
            {"key": "cargo_quantity", "value": "750 MT", "source_reference": "SRC-QTY-V2"},
            *first_payload["inputs"][4:],
        ]}
        second = self.client.post(
            endpoint, params={"business_id": "BUS-TIA"},
            headers=self.headers, json=second_payload,
        )
        self.assertEqual(second.status_code, 200, second.text)
        second_body = second.json()
        self.assertEqual(second_body["version"], 2)
        self.assertFalse(second_body["reused"])
        self.assertEqual(second_body["changed_modules"], ["shipping_feasibility"])

        # Change provenance only: the cargo quantity value is unchanged, but
        # the new source/evidence appraisal must create a new version for the
        # module that consumes this input and preserve the earlier snapshots.
        third_payload = {"inputs": [
            *second_payload["inputs"][:3],
            {
                "key": "cargo_quantity", "value": "750 MT",
                "source_reference": "SRC-QTY-V3",
                "origin": "source_stated", "verification_state": "unverified",
                "source_evidence_ids": ["EVD-QTY-03"],
                "source_published_at": "2026-12-11T08:00:00Z",
                "observed_at": "2026-12-11T08:30:00Z",
                "collected_at": "2026-12-11T08:35:00Z",
                "confidence_note": "Supplier declaration; independent corroboration remains open.",
            },
            *second_payload["inputs"][4:],
        ]}
        third = self.client.post(
            endpoint, params={"business_id": "BUS-TIA"},
            headers=self.headers, json=third_payload,
        )
        self.assertEqual(third.status_code, 200, third.text)
        third_body = third.json()
        self.assertEqual(third_body["version"], 3)
        self.assertFalse(third_body["reused"])
        self.assertEqual(third_body["changed_modules"], ["shipping_feasibility"])
        cargo_input = next(item for item in third_body["inputs"] if item["key"] == "cargo_quantity")
        self.assertEqual(cargo_input["value"], "750 MT")
        self.assertEqual(cargo_input["origin"], "source_stated")
        self.assertEqual(cargo_input["source_evidence_ids"], ["EVD-QTY-03"])

        # Complete only the tax module's missing input contract. The shipping
        # module (including its provenance snapshot) must remain unchanged.
        fourth_payload = {"inputs": [
            *third_payload["inputs"],
            {"key": "transaction_structure", "value": "cross-border sale"},
            {"key": "legal_entities", "value": "buyer and supplier"},
            {"key": "relevant_jurisdictions", "value": "Peru; China"},
            {"key": "title_transfer", "value": "at destination"},
            {"key": "tax_base", "value": "1250"},
            {"key": "tax_base_currency", "value": "USD"},
            {"key": "official_tax_evidence_ref", "value": "EVD-TAX-01"},
            {"key": "qualified_tax_review_ref", "value": "REVIEW-TAX-01"},
        ]}
        fourth = self.client.post(
            endpoint, params={"business_id": "BUS-TIA"},
            headers=self.headers, json=fourth_payload,
        )
        self.assertEqual(fourth.status_code, 200, fourth.text)
        fourth_body = fourth.json()
        self.assertEqual(fourth_body["version"], 4)
        self.assertFalse(fourth_body["reused"])
        self.assertEqual(fourth_body["changed_modules"], ["tax"])
        fourth_statuses = {item["module"]: item["status"] for item in fourth_body["results"]}
        self.assertEqual(fourth_statuses["shipping_feasibility"], "ready_for_analyst")
        self.assertEqual(fourth_statuses["tax"], "review_required")

        history = self.operational_assessments.list_for_request(
            request_id, business_id="BUS-TIA",
        )
        self.assertEqual([item.version for item in history], [4, 3, 2, 1])
        self.assertEqual(history[0].assessment_id, fourth_body["assessment_id"])
        self.assertEqual(history[1].assessment_id, third_body["assessment_id"])
        self.assertEqual(history[2].assessment_id, second_body["assessment_id"])
        self.assertEqual(history[3].assessment_id, first.json()["assessment_id"])
        self.assertEqual(
            next(item.value for item in history[0].inputs if item.key == "cargo_quantity"),
            "750 MT",
        )
        self.assertEqual(
            next(item.value for item in history[1].inputs if item.key == "cargo_quantity"),
            "750 MT",
        )
        self.assertEqual(
            next(item.value for item in history[2].inputs if item.key == "cargo_quantity"),
            "750 MT",
        )
        self.assertEqual(
            next(item.value for item in history[3].inputs if item.key == "cargo_quantity"),
            "500 MT",
        )

        report = self.client.post(
            "/api/v1/tia/reports", params={"business_id": "BUS-TIA"},
            headers=self.headers, json={"request_id": request_id},
        )
        self.assertEqual(report.status_code, 201, report.text)
        markdown = report.json()["markdown"]
        self.assertIn(
            f"Assessment {first.json()['assessment_id']} v1",
            markdown,
        )
        self.assertIn(
            f"Assessment {second_body['assessment_id']} v2",
            markdown,
        )
        self.assertIn(
            f"Assessment {third_body['assessment_id']} v3",
            markdown,
        )
        self.assertIn(
            f"Assessment {fourth_body['assessment_id']} v4",
            markdown,
        )
        self.assertIn("tax: review_required", markdown)
        self.assertNotIn("Operational module tax is incomplete", markdown)
        self.assertIn("SRC-QTY-V1", markdown)
        self.assertIn("SRC-QTY-V2", markdown)
        self.assertIn("SRC-QTY-V3", markdown)
        self.assertIn("evidence refs: EVD-QTY-03", markdown)
        self.assertIn("confidence note: Supplier declaration", markdown)

        run_events = [
            event for event in self.foundation.repository.audit_events
            if event.action == "tia.operational_analysis.run"
        ]
        self.assertEqual(len(run_events), 4)
        self.assertEqual(
            {event.resource_id for event in run_events},
            {first.json()["assessment_id"], second_body["assessment_id"], third_body["assessment_id"], fourth_body["assessment_id"]},
        )
        self.assertTrue(all(
            event.resource_type == "operational_assessment"
            and event.scope_key == "business:BUS-TIA"
            and event.outcome == "completed"
            for event in run_events
        ))

    def test_progressive_export_intake_accepts_unknown_market_volume_and_grade(self):
        created = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Egyptian coal market discovery",
                "trade_type": "export",
                "product": {"product_name": "Egyptian Coal"},
                "selected_operational_modules": [
                    "shipping_feasibility", "customs_trade", "tax"
                ],
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        payload = created.json()
        self.assertEqual(payload["trade_type"], "export")
        self.assertEqual(payload["selected_operational_modules"], [
            "shipping_feasibility", "customs_trade", "tax"
        ])
        self.assertEqual(payload["target_countries"], [])
        self.assertIsNone(payload["annual_quantity_tonnes"])
        self.assertIsNone(payload["product"]["grade_or_intended_use"])

        apples = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Polish apples supplier discovery",
                "trade_type": "import",
                "supplier_countries": ["Poland"],
                "buyer_country": "Egypt",
                "destination_country": "Egypt",
                "product": {"product_name": "Apples"},
            },
        )
        self.assertEqual(apples.status_code, 201, apples.text)
        apples_payload = apples.json()
        self.assertEqual(apples_payload["trade_type"], "import")
        self.assertEqual(apples_payload["supplier_countries"], ["Poland"])
        self.assertEqual(apples_payload["buyer_country"], "Egypt")
        self.assertEqual(apples_payload["destination_country"], "Egypt")
        self.assertIsNone(apples_payload["product"]["grade_or_intended_use"])

        request_id = payload["request_id"]
        for expected, target in [
            (1, "ready_for_discovery"), (2, "in_discovery"),
        ]:
            response = self.client.patch(
                f"/api/v1/tia/requests/{request_id}",
                params={"business_id": "BUS-TIA"},
                headers=self.headers,
                json={"expected_version": expected, "target_status": target},
            )
            self.assertEqual(response.status_code, 200, response.text)

    def test_routes_are_opt_in_and_require_the_same_foundation(self):
        paths = {route.path for route in create_app().routes}
        self.assertNotIn("/api/v1/tia/requests", paths)
        self.assertNotIn("/api/v1/tia/counterparties", paths)
        self.assertNotIn("/api/v1/tia/evidence", paths)
        self.assertNotIn("/api/v1/tia/rfqs", paths)
        self.assertNotIn("/api/v1/tia/offers", paths)
        self.assertNotIn("/api/v1/tia/analyses", paths)
        self.assertNotIn("/api/v1/tia/reports", paths)
        self.assertNotIn("/api/v1/tia/offers/{offer_id}/risk-reviews", paths)
        self.assertNotIn("/api/v1/tia/requests/{request_id}/operational-assessments", paths)
        with self.assertRaises(ValueError):
            create_app(tia_application=self.tia)
        configured = create_app(
            foundation_application=self.foundation, tia_application=self.tia,
        )
        configured_paths = {route.path for route in configured.routes}
        self.assertIn(
            "/api/v1/tia/requests/{request_id}/operational-assessments",
            configured_paths,
        )

    def test_list_discovery_candidates_is_business_scoped_and_source_linked(self):
        created = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Fish oil supplier discovery",
                "product": {
                    "product_name": "Crude Fish Oil",
                    "grade_or_intended_use": "Food-grade raw material",
                },
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        request_id = created.json()["request_id"]
        trade_request = self.repository.get_for_business(
            request_id, business_id="BUS-TIA",
        )
        candidate = DiscoveryCandidate(
            candidate_id="DCR-API-001",
            request_id=request_id,
            scope=trade_request.scope,
            legal_name="Andes Marine Oils SAC",
            normalized_name="andes marine oils sac",
            country="Peru",
            roles=(CounterpartyRole.MANUFACTURER, CounterpartyRole.EXPORTER),
            source_url="https://supplier.example/about",
            source_name="Supplier public website",
            discovered_at="2026-12-09T12:00:00Z",
            website_url="https://supplier.example",
        )
        self.discovery_repository.add(candidate)
        self.connection.commit()

        listed = self.client.get(
            f"/api/v1/tia/requests/{request_id}/discovery-candidates",
            params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(listed.json()["count"], 1)
        item = listed.json()["items"][0]
        self.assertEqual(item["candidate_id"], "DCR-API-001")
        self.assertEqual(item["legal_name"], "Andes Marine Oils SAC")
        self.assertEqual(item["roles"], ["manufacturer", "exporter"])
        self.assertEqual(item["source_url"], "https://supplier.example/about")
        self.assertEqual(item["status"], "discovered")

        denied = self.client.get(
            f"/api/v1/tia/requests/{request_id}/discovery-candidates",
            params={"business_id": "BUS-OTHER"},
        )
        self.assertEqual(denied.status_code, 403, denied.text)

    def test_manual_discovery_candidate_ingestion_uses_scoped_ingestion_service(self):
        created = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Fish oil supplier discovery",
                "product": {
                    "product_name": "Crude Fish Oil",
                    "grade_or_intended_use": "Food-grade raw material",
                },
                "target_countries": ["Peru", "Morocco", "Mauritania"],
                "annual_quantity_tonnes": "30000",
                "trial_lot_min_tonnes": "500",
                "trial_lot_max_tonnes": "1000",
                "destination_ports": ["Shenzhen", "Shanghai"],
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        request_id = created.json()["request_id"]
        ready = self.client.patch(
            f"/api/v1/tia/requests/{request_id}",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={"expected_version": 1, "target_status": "ready_for_discovery"},
        )
        self.assertEqual(ready.status_code, 200, ready.text)
        started = self.client.patch(
            f"/api/v1/tia/requests/{request_id}",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={"expected_version": 2, "target_status": "in_discovery"},
        )
        self.assertEqual(started.status_code, 200, started.text)

        seed = {
            "legal_name": "Andes Marine Oils SAC",
            "country": "Peru",
            "roles": ["manufacturer", "exporter"],
            "source_url": "https://supplier.example/about",
            "source_name": "Supplier public website",
            "discovered_at": "2026-12-09T12:00:00Z",
            "website_url": "https://supplier.example",
        }
        ingested = self.client.post(
            f"/api/v1/tia/requests/{request_id}/discovery-candidates",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={"candidates": [seed, seed]},
        )
        self.assertEqual(ingested.status_code, 200, ingested.text)
        self.assertEqual(ingested.json()["accepted_count"], 1)
        self.assertEqual(ingested.json()["duplicate_count"], 1)

        listed = self.client.get(
            f"/api/v1/tia/requests/{request_id}/discovery-candidates",
            params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(listed.json()["count"], 1)
        candidate = listed.json()["items"][0]
        self.assertEqual(candidate["legal_name"], seed["legal_name"])
        self.assertEqual(candidate["source_url"], seed["source_url"])
        self.assertEqual(candidate["status"], "discovered")
        actions = {event.action for event in self.foundation.repository.audit_events}
        self.assertIn("tia.discovery.run", actions)

    def test_discovery_batch_rolls_back_when_adapter_fails_after_a_valid_candidate(self):
        created = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Fish oil supplier discovery",
                "product": {
                    "product_name": "Crude Fish Oil",
                    "grade_or_intended_use": "Food-grade raw material",
                },
                "target_countries": ["Peru"],
                "annual_quantity_tonnes": "30000",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        request_id = created.json()["request_id"]
        for expected, target in [
            (1, "ready_for_discovery"), (2, "in_discovery"),
        ]:
            response = self.client.patch(
                f"/api/v1/tia/requests/{request_id}",
                params={"business_id": "BUS-TIA"},
                headers=self.headers,
                json={"expected_version": expected, "target_status": target},
            )
            self.assertEqual(response.status_code, 200, response.text)

        valid_seed = CandidateSeed(
            legal_name="Andes Marine Oils SAC",
            country="Peru",
            roles=(CounterpartyRole.MANUFACTURER, CounterpartyRole.EXPORTER),
            source_url="https://supplier.example/about",
            source_name="Supplier public website",
            discovered_at="2026-12-09T12:00:00Z",
            website_url="https://supplier.example",
        )

        class _FailingBatch:
            def discover(self, _request):
                yield valid_seed
                yield object()

        context = self.foundation.resume_session("s" * 32)
        with self.assertRaisesRegex(ValueError, "CandidateSeed"):
            self.tia.run_discovery_as(
                context,
                request_id=request_id,
                business_id="BUS-TIA",
                adapter=_FailingBatch(),
            )

        self.assertEqual(
            self.discovery_repository.list_for_request(
                request_id, business_id="BUS-TIA",
            ),
            (),
        )
        self.assertNotIn(
            "tia.discovery.run",
            {event.action for event in self.foundation.repository.audit_events},
        )

    def test_manual_discovery_api_rejects_invalid_source_metadata_before_write(self):
        created = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Fish oil supplier discovery",
                "product": {
                    "product_name": "Crude Fish Oil",
                    "grade_or_intended_use": "Food-grade raw material",
                },
                "target_countries": ["Peru"],
                "annual_quantity_tonnes": "30000",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        request_id = created.json()["request_id"]
        for expected, target in [
            (1, "ready_for_discovery"), (2, "in_discovery"),
        ]:
            response = self.client.patch(
                f"/api/v1/tia/requests/{request_id}",
                params={"business_id": "BUS-TIA"},
                headers=self.headers,
                json={"expected_version": expected, "target_status": target},
            )
            self.assertEqual(response.status_code, 200, response.text)

        valid = {
            "legal_name": "Andes Marine Oils SAC",
            "country": "Peru",
            "roles": ["manufacturer", "exporter"],
            "source_url": "https://supplier.example/about",
            "source_name": "Supplier public website",
            "discovered_at": "2026-12-09T12:00:00Z",
            "website_url": "https://supplier.example",
        }
        invalid_seeds = []
        credentialed_source = dict(valid, source_url="https://user:secret@supplier.example/about")
        invalid_seeds.append(credentialed_source)
        malformed_website = dict(valid, website_url="https://")
        invalid_seeds.append(malformed_website)
        timezone_naive = dict(valid, discovered_at="2026-12-09T12:00:00")
        invalid_seeds.append(timezone_naive)

        for seed in invalid_seeds:
            with self.subTest(seed=seed):
                response = self.client.post(
                    f"/api/v1/tia/requests/{request_id}/discovery-candidates",
                    params={"business_id": "BUS-TIA"},
                    headers=self.headers,
                    json={"candidates": [seed]},
                )
                self.assertEqual(response.status_code, 422, response.text)

        self.assertEqual(
            self.discovery_repository.list_for_request(
                request_id, business_id="BUS-TIA",
            ),
            (),
        )
        self.assertNotIn(
            "tia.discovery.run",
            {event.action for event in self.foundation.repository.audit_events},
        )

    def test_discovery_candidate_acceptance_promotes_counterparty_idempotently(self):
        created = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Fish oil supplier discovery",
                "product": {
                    "product_name": "Crude Fish Oil",
                    "grade_or_intended_use": "Food-grade raw material",
                },
                "target_countries": ["Peru"],
                "annual_quantity_tonnes": "30000",
                "trial_lot_min_tonnes": "500",
                "trial_lot_max_tonnes": "1000",
                "destination_ports": ["Shenzhen"],
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        request_id = created.json()["request_id"]
        for expected, target in [
            (1, "ready_for_discovery"), (2, "in_discovery"),
        ]:
            response = self.client.patch(
                f"/api/v1/tia/requests/{request_id}",
                params={"business_id": "BUS-TIA"},
                headers=self.headers,
                json={"expected_version": expected, "target_status": target},
            )
            self.assertEqual(response.status_code, 200, response.text)
        trade_request = self.repository.get_for_business(
            request_id, business_id="BUS-TIA",
        )
        candidate = DiscoveryCandidate(
            candidate_id="DCR-PROMOTE-001",
            request_id=request_id,
            scope=trade_request.scope,
            legal_name="Andes Marine Oils SAC",
            normalized_name="andes marine oils sac",
            country="Peru",
            roles=(CounterpartyRole.MANUFACTURER, CounterpartyRole.EXPORTER),
            source_url="https://supplier.example/about",
            source_name="Supplier public website",
            discovered_at="2026-12-09T12:00:00Z",
            website_url="https://supplier.example",
        )
        self.discovery_repository.add(candidate)
        self.connection.commit()
        path = f"/api/v1/tia/requests/{request_id}/discovery-candidates/{candidate.candidate_id}/decision"
        accepted = self.client.post(
            path, params={"business_id": "BUS-TIA"},
            headers=self.headers, json={"decision": "accept"},
        )
        self.assertEqual(accepted.status_code, 200, accepted.text)
        self.assertEqual(accepted.json()["status"], "accepted")
        counterparty_id = accepted.json()["counterparty_id"]
        self.assertEqual(counterparty_id, "CP-PROMOTE-001")
        counterparty = self.counterparties.get(
            counterparty_id, business_id="BUS-TIA",
        )
        self.assertEqual(counterparty.legal_name, candidate.legal_name)
        self.assertEqual(counterparty.source_refs, (candidate.source_url,))
        self.assertEqual(counterparty.website_url, candidate.website_url)
        self.assertEqual(counterparty.roles, candidate.roles)
        original_get = self.counterparties.get
        self.counterparties.get = lambda counterparty_id, *, business_id: replace(
            counterparty, scope=Scope("GRP-OTHER", "CO-TIA", "BUS-TIA"),
        )
        try:
            with self.assertRaisesRegex(
                TIAResearchIntegrationError,
                "authoritative Foundation Business scope",
            ):
                self.tia.decide_discovery_candidate_as(
                    self.foundation.resume_session("s" * 32),
                    request_id=request_id,
                    candidate_id=candidate.candidate_id,
                    business_id="BUS-TIA",
                    decision="accept",
                )
        finally:
            self.counterparties.get = original_get
        self.assertIn(("tia.counterparty.create", False), self.foundation.authorization_checks)
        self.assertTrue(all(not in_transaction for _, in_transaction in self.foundation.authorization_checks))
        inspection_context = self.foundation.resume_session("s" * 32)
        disposition = self.tia.evaluate_d03_source_retrieval_authorization_as(
            inspection_context, request_id=request_id, business_id="BUS-TIA",
            grant_id="GRANT-WEB-1", source_id="SRC-API-1", source_version=4,
            purpose="tia.website.inspect", correlation_id="api-test-auth-check",
            request_url=counterparty.website_url,
            now="2026-12-21T21:00:00Z",
        )
        self.assertEqual(disposition.value, "authorized")
        inspected = self.client.post(
            f"/api/v1/tia/counterparties/{counterparty_id}/website-inspection",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={"grant_id": "GRANT-WEB-1", "source_id": "SRC-API-1", "source_version": 4},
        )
        self.assertEqual(inspected.status_code, 201, inspected.text)
        self.assertGreaterEqual(inspected.json()["count"], 2)
        observations = inspected.json()["evidence"]
        self.assertTrue(all(item["subject_id"] == counterparty_id for item in observations))
        self.assertTrue(all(item["source_url"] == "https://supplier.example/" for item in observations))
        self.assertTrue(any(item["claim_key"] == "website_description" for item in observations))
        self.assertTrue(any(item["claim_key"] == "website_heading" for item in observations))
        repeated = self.client.post(
            path, params={"business_id": "BUS-TIA"},
            headers=self.headers, json={"decision": "accept"},
        )
        self.assertEqual(repeated.status_code, 200, repeated.text)
        self.assertEqual(repeated.json(), accepted.json())
        self.assertEqual(len(self.counterparties.list_for_business("BUS-TIA")), 1)

        rejected_candidate = DiscoveryCandidate(
            candidate_id="DCR-REJECT-001",
            request_id=request_id,
            scope=trade_request.scope,
            legal_name="Unqualified Marine Trading",
            normalized_name="unqualified marine trading",
            country="Peru",
            roles=(CounterpartyRole.EXPORTER,),
            source_url="https://unqualified.example/profile",
            source_name="Public company profile",
            discovered_at="2026-12-09T12:05:00Z",
        )
        self.discovery_repository.add(rejected_candidate)
        self.connection.commit()
        rejected = self.client.post(
            f"/api/v1/tia/requests/{request_id}/discovery-candidates/{rejected_candidate.candidate_id}/decision",
            params={"business_id": "BUS-TIA"},
            headers=self.headers, json={"decision": "reject"},
        )
        self.assertEqual(rejected.status_code, 200, rejected.text)
        self.assertEqual(rejected.json()["status"], "rejected")
        self.assertIsNone(rejected.json()["counterparty_id"])
        self.assertEqual(len(self.counterparties.list_for_business("BUS-TIA")), 1)

    def test_create_list_and_get_trade_request(self):
        response = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Crude Fish Oil — Food Grade",
                "buyer_mode": "buyer_first",
                "product": {
                    "product_name": "Crude Fish Oil",
                    "grade_or_intended_use": "Food-grade raw material",
                    "epa_dha_min_pct": "25", "ffa_max_pct": "10",
                    "volatile_moisture_max_pct": "0.2",
                    "insoluble_impurities_max_pct": "0.2",
                },
                "target_countries": ["Peru", "Morocco", "Mauritania"],
                "annual_quantity_tonnes": "30000",
                "trial_lot_min_tonnes": "500",
                "trial_lot_max_tonnes": "1000",
                "destination_ports": ["Shenzhen", "Shanghai"],
                "open_questions": ["Confirm buyer's TOTOX requirement."],
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        created = response.json()
        self.assertTrue(created["request_id"].startswith("REQ-"))
        self.assertEqual(created["created_by"], "EMP-TIA-OWNER")
        self.assertEqual(created["status"], "draft")
        self.assertEqual(created["product"]["epa_dha_min_pct"], "25")
        self.assertNotIn("30 meq/kg", str(created).lower())

        listed = self.client.get(
            "/api/v1/tia/requests", params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(listed.json()["count"], 1)
        self.assertEqual(listed.json()["items"][0]["request_id"], created["request_id"])

        fetched = self.client.get(
            f"/api/v1/tia/requests/{created['request_id']}",
            params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json(), created)

        transitioned = self.client.patch(
            f"/api/v1/tia/requests/{created['request_id']}",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={"expected_version": 1, "target_status": "ready_for_discovery"},
        )
        self.assertEqual(transitioned.status_code, 200, transitioned.text)
        self.assertEqual(transitioned.json()["status"], "ready_for_discovery")
        self.assertEqual(transitioned.json()["version"], 2)

        stale = self.client.patch(
            f"/api/v1/tia/requests/{created['request_id']}",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={"expected_version": 1, "target_status": "in_discovery"},
        )
        self.assertEqual(stale.status_code, 409, stale.text)
        actions = {event.action for event in self.foundation.repository.audit_events}
        self.assertTrue({
            "tia.request.create", "tia.request.list", "tia.request.read",
            "tia.request.transition",
        }.issubset(actions))


    def test_counterparty_verification_is_evidence_bound_and_retrievable(self):
        party = self.client.post("/api/v1/tia/counterparties", headers=self.headers, json={
            "scope": {"group_id": "GRP-TIA", "company_id": "CO-TIA", "business_id": "BUS-TIA"},
            "legal_name": "Andes Marine Oils SAC", "country": "Peru",
            "roles": ["manufacturer", "exporter"], "source_refs": ["https://supplier.example/about"],
        })
        self.assertEqual(party.status_code, 201, party.text)
        counterparty_id = party.json()["counterparty_id"]
        evidence = self.client.post("/api/v1/tia/evidence", headers=self.headers, json={
            "scope": {"group_id": "GRP-TIA", "company_id": "CO-TIA", "business_id": "BUS-TIA"},
            "subject_type": "counterparty", "subject_id": counterparty_id,
            "claim_key": "manufacturer_identity", "source_url": "https://supplier.example/about",
            "source_name": "Supplier website", "collected_at": "2026-12-09T10:00:00Z",
            "observation": "Website states that the company operates a fish oil processing plant.",
            "polarity": "supports",
        })
        self.assertEqual(evidence.status_code, 201, evidence.text)
        evidence_id = evidence.json()["evidence_id"]
        path = f"/api/v1/tia/counterparties/{counterparty_id}/verifications"
        recorded = self.client.post(path, params={"business_id": "BUS-TIA"}, headers=self.headers, json={
            "criterion_key": "manufacturer_identity", "outcome": "confirmed",
            "evidence_ids": [evidence_id],
            "rationale": "A supporting website statement was reviewed; independent factory evidence remains outstanding.",
        })
        self.assertEqual(recorded.status_code, 201, recorded.text)
        check = recorded.json()
        self.assertEqual(check["outcome"], "confirmed")
        self.assertEqual(check["evidence_ids"], [evidence_id])
        self.assertEqual(check["reviewed_by"], "EMP-TIA-OWNER")
        listed = self.client.get(path, params={"business_id": "BUS-TIA"})
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(listed.json()["count"], 1)
        self.assertEqual(listed.json()["items"][0], check)
        invalid = self.client.post(path, params={"business_id": "BUS-TIA"}, headers=self.headers, json={
            "criterion_key": "manufacturer_identity", "outcome": "confirmed",
            "evidence_ids": ["EVD-NOT-FOUND"], "rationale": "No matching source.",
        })
        self.assertEqual(invalid.status_code, 422, invalid.text)
        unverified = self.client.post(path, params={"business_id": "BUS-TIA"}, headers=self.headers, json={
            "criterion_key": "production_capacity", "outcome": "unverified",
            "rationale": "No current production records or independent capacity evidence have been received.",
        })
        self.assertEqual(unverified.status_code, 201, unverified.text)
        self.assertEqual(unverified.json()["outcome"], "unverified")
        self.assertEqual(unverified.json()["evidence_ids"], [])
        unsupported = self.client.post(path, params={"business_id": "BUS-TIA"}, headers=self.headers, json={
            "criterion_key": "production_capacity", "outcome": "confirmed",
            "rationale": "No evidence was supplied.",
        })
        self.assertEqual(unsupported.status_code, 422, unsupported.text)

    def test_counterparty_and_source_evidence_intake(self):
        created = self.client.post(
            "/api/v1/tia/counterparties",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "legal_name": "Pacific Marine Oils Ltd.",
                "country": "Peru",
                "roles": ["manufacturer", "exporter"],
                "source_refs": ["https://example.com/about", "https://example.com/products"],
                "website_url": "https://example.com",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        counterparty = created.json()
        self.assertTrue(counterparty["counterparty_id"].startswith("CP-"))
        self.assertEqual(counterparty["normalized_name"], "pacific marine oils ltd.")
        self.assertEqual(counterparty["roles"], ["manufacturer", "exporter"])
        self.assertEqual(counterparty["status"], "discovered")

        fetched = self.client.get(
            f"/api/v1/tia/counterparties/{counterparty['counterparty_id']}",
            params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json(), counterparty)

        evidence = self.client.post(
            "/api/v1/tia/evidence",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "subject_type": "counterparty",
                "subject_id": counterparty["counterparty_id"],
                "claim_key": "manufacturer_identity",
                "source_url": "https://example.com/about",
                "source_name": "Company About page",
                "collected_at": "2026-12-09T10:00:00Z",
                "observation": "The company website describes an oil processing facility.",
                "polarity": "supports",
            },
        )
        self.assertEqual(evidence.status_code, 201, evidence.text)
        item = evidence.json()
        self.assertTrue(item["evidence_id"].startswith("EVD-"))
        self.assertEqual(item["subject_id"], counterparty["counterparty_id"])
        self.assertEqual(item["claim_key"], "manufacturer_identity")
        self.assertEqual(item["polarity"], "supports")
        evidence_list = self.client.get(
            f"/api/v1/tia/counterparties/{counterparty['counterparty_id']}/evidence",
            params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(evidence_list.status_code, 200, evidence_list.text)
        self.assertEqual(evidence_list.json()["count"], 1)
        self.assertEqual(evidence_list.json()["items"][0], item)

        actions = {event.action for event in self.foundation.repository.audit_events}
        self.assertTrue({
            "tia.counterparty.create", "tia.counterparty.read", "tia.evidence.add",
        }.issubset(actions))

    def test_evidence_intake_rejects_wrong_business_scope_before_write(self):
        response = self.client.post(
            "/api/v1/tia/evidence",
            headers=self.headers,
            json={
                "scope": {"group_id": "GRP-TIA", "business_id": "BUS-OTHER"},
                "subject_type": "trade_request",
                "subject_id": "REQ-MISSING",
                "claim_key": "buyer_requirement",
                "source_url": "https://example.com/request",
                "source_name": "Buyer request",
                "collected_at": "2026-12-09T10:00:00Z",
                "observation": "Requested food-grade material.",
            },
        )
        self.assertEqual(response.status_code, 403, response.text)
        count = self.connection.execute(
            "SELECT COUNT(*) FROM tia_source_evidence"
        ).fetchone()[0]
        self.assertEqual(count, 0)


    def test_rfq_approval_handoff_and_evidence_linked_offer_intake(self):
        request_response = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Food-grade Crude Fish Oil",
                "product": {
                    "product_name": "Crude Fish Oil",
                    "grade_or_intended_use": "Food-grade raw material",
                    "epa_dha_min_pct": "25",
                    "ffa_max_pct": "10",
                    "volatile_moisture_max_pct": "0.2",
                    "insoluble_impurities_max_pct": "0.2",
                },
                "target_countries": ["Peru", "Morocco", "Mauritania"],
                "annual_quantity_tonnes": "30000",
                "trial_lot_min_tonnes": "500",
                "trial_lot_max_tonnes": "1000",
                "destination_ports": ["Shenzhen", "Shanghai"],
                "open_questions": ["Confirm buyer's TOTOX requirement."],
            },
        )
        self.assertEqual(request_response.status_code, 201, request_response.text)
        request_id = request_response.json()["request_id"]

        party_response = self.client.post(
            "/api/v1/tia/counterparties",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "legal_name": "Andes Marine Oils SAC",
                "country": "Peru",
                "roles": ["manufacturer", "exporter"],
                "source_refs": ["https://supplier.example/about"],
                "website_url": "https://supplier.example",
            },
        )
        self.assertEqual(party_response.status_code, 201, party_response.text)
        counterparty_id = party_response.json()["counterparty_id"]

        evidence_response = self.client.post(
            "/api/v1/tia/evidence",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "subject_type": "counterparty",
                "subject_id": counterparty_id,
                "claim_key": "manufacturer_identity",
                "source_url": "https://supplier.example/about",
                "source_name": "Supplier About page",
                "collected_at": "2026-12-09T10:00:00Z",
                "observation": "The website describes the supplier's processing operation.",
                "polarity": "supports",
            },
        )
        self.assertEqual(evidence_response.status_code, 201, evidence_response.text)
        evidence_id = evidence_response.json()["evidence_id"]

        rfq_response = self.client.post(
            "/api/v1/tia/rfqs",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "request_id": request_id,
                "counterparty_id": counterparty_id,
                "subject": "RFQ — Food-grade Crude Fish Oil",
                "body": "Please quote your available food-grade crude fish oil supply.",
                "requested_quantity_tonnes": "500",
                "requested_delivery_terms": "FOB",
                "destination_port": "Callao",
                "requested_documents": ["Certificate of Analysis", "Certificate of Origin"],
                "open_questions": ["Confirm TOTOX limit and test method."],
            },
        )
        self.assertEqual(rfq_response.status_code, 201, rfq_response.text)
        rfq = rfq_response.json()
        self.assertEqual(rfq["created_by"], "EMP-TIA-OWNER")
        self.assertEqual(rfq["status"], "draft")
        self.assertEqual(rfq["requested_quantity_tonnes"], "500")

        fetched_rfq = self.client.get(
            f"/api/v1/tia/rfqs/{rfq['rfq_id']}",
            params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(fetched_rfq.status_code, 200, fetched_rfq.text)
        self.assertEqual(fetched_rfq.json(), rfq)

        submitted = self.client.post(
            f"/api/v1/tia/rfqs/{rfq['rfq_id']}/submit-for-approval",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
        )
        self.assertEqual(submitted.status_code, 200, submitted.text)
        self.assertEqual(submitted.json()["status"], "ready_for_approval")
        self.assertTrue(submitted.json()["approval_request_id"])
        self.assertEqual(
            self.foundation.repository.approval_requests[submitted.json()["approval_request_id"]].status,
            ApprovalRequestStatus.SUBMITTED,
        )

        offer_response = self.client.post(
            "/api/v1/tia/offers",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "request_id": request_id,
                "counterparty_id": counterparty_id,
                "source_reference": "supplier-email:message-001",
                "quoted_at": "2026-12-09T10:30:00Z",
                "price_per_tonne": "1250.00",
                "currency": "USD",
                "quantity_min_tonnes": "500",
                "quantity_max_tonnes": "1000",
                "incoterm_code": "FOB",
                "delivery_port": "Callao",
                "quality_specs": [
                    {"key": "EPA+DHA", "value": "25", "unit": "%"},
                    {"key": "FFA", "value": "8", "unit": "%"},
                ],
                "source_evidence_ids": [evidence_id],
                "original_price_text": "USD 1,250 per metric tonne FOB Callao",
                "payment_terms": "30% deposit, balance against shipping documents",
                "lead_time_days": 21,
                "open_questions": ["Confirm independent laboratory report."],
            },
        )
        self.assertEqual(offer_response.status_code, 201, offer_response.text)
        offer = offer_response.json()
        self.assertEqual(offer["created_by"], "EMP-TIA-OWNER")
        self.assertEqual(offer["status"], "received")
        self.assertEqual(offer["source_evidence_ids"], [evidence_id])
        self.assertEqual(offer["price_per_tonne"], "1250.00")

        listed = self.client.get(
            "/api/v1/tia/offers",
            params={"request_id": request_id, "business_id": "BUS-TIA"},
        )
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(listed.json()["count"], 1)
        self.assertEqual(listed.json()["items"][0]["offer_id"], offer["offer_id"])

        freight_evidence_response = self.client.post(
            "/api/v1/tia/evidence",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "subject_type": "counterparty",
                "subject_id": counterparty_id,
                "claim_key": "freight_quote",
                "source_url": "https://carrier.example/quote-001",
                "source_name": "Synthetic carrier quotation",
                "collected_at": "2026-12-09T10:31:00Z",
                "observation": "Synthetic carrier quote states USD 100 per tonne freight.",
                "polarity": "supports",
            },
        )
        self.assertEqual(freight_evidence_response.status_code, 201, freight_evidence_response.text)
        freight_evidence_id = freight_evidence_response.json()["evidence_id"]
        freight_mapping_response = self.client.post(
            f"/api/v1/tia/offers/{offer['offer_id']}/analysis-input-evidence-links",
            headers=self.headers,
            json={
                "request_id": request_id,
                "business_id": "BUS-TIA",
                "offer_version": offer["version"],
                "input_key": "freight",
                "input_kind": "freight",
                "input_value_snapshot": "100",
                "evidence_id": freight_evidence_id,
                "source_locator": "https://carrier.example/quote-001",
                "extraction_method": "owner_reviewed_carrier_quote_mapping",
                "unit": "per_tonne",
                "currency": "USD",
                "base_currency": "USD",
                "state": "mapping_reviewed",
            },
        )
        self.assertEqual(freight_mapping_response.status_code, 201, freight_mapping_response.text)
        self.assertEqual(freight_mapping_response.json()["state"], "mapping_reviewed")
        self.assertEqual(freight_mapping_response.json()["linked_by"], "EMP-TIA-OWNER")
        mapping_read_response = self.client.get(
            f"/api/v1/tia/offers/{offer['offer_id']}/evidence-mappings",
            params={"request_id": request_id, "business_id": "BUS-TIA"},
            headers=self.headers,
        )
        self.assertEqual(mapping_read_response.status_code, 200, mapping_read_response.text)
        self.assertEqual(offer["version"], mapping_read_response.json()["offer_version"])
        self.assertEqual(1, len(mapping_read_response.json()["input_links"]))

        analysis_response = self.client.post(
            "/api/v1/tia/analyses",
            params={"request_id": request_id, "business_id": "BUS-TIA"},
            headers=self.headers,
            json={
                "scenarios": [{
                    "offer_id": offer["offer_id"],
                    "base_currency": "USD",
                    "offer_fx_rate_to_base": "1",
                    "required_component_keys": ["freight", "insurance"],
                    "cost_components": [
                        {
                            "key": "freight", "amount_per_tonne": "100",
                            "currency": "USD", "fx_rate_to_base": "1",
                        },
                        {
                            "key": "insurance", "amount_per_tonne": "20",
                            "currency": "USD", "fx_rate_to_base": "1",
                        },
                    ],
                    "selling_price_per_tonne": "1500",
                    "selling_price_currency": "USD",
                    "selling_price_fx_rate_to_base": "1",
                    "assumptions": ["Freight quote is valid for the trial lot."],
                    "excluded_costs": ["Import duties not yet confirmed."],
                }],
                "input_provenance": [
                    {
                        "provenance_id": "API-PROV-FREIGHT-001",
                        "offer_id": offer["offer_id"],
                        "input_key": "freight",
                        "input_kind": "freight",
                        "value_state": "source_stated",
                        "value_text": "100",
                        "unit": "per_tonne",
                        "currency": "USD",
                        "base_currency": "USD",
                        "source_reference": "supplier-email:message-001",
                        "source_evidence_ids": [freight_evidence_id],
                        "source_observed_at": "2026-12-09T10:30:00Z",
                        "collected_at": "2026-12-09T10:31:00Z",
                    },
                    {
                        "provenance_id": "API-PROV-INSURANCE-001",
                        "offer_id": offer["offer_id"],
                        "input_key": "insurance",
                        "input_kind": "insurance",
                        "value_state": "assumption",
                        "value_text": "20",
                        "unit": "per_tonne",
                        "currency": "USD",
                        "base_currency": "USD",
                        "assumption_rationale": "Synthetic analyst estimate pending insurer quote.",
                    },
                    {
                        "provenance_id": "API-PROV-FX-001",
                        "offer_id": offer["offer_id"],
                        "input_key": "offer_fx_rate_to_base",
                        "input_kind": "fx_rate",
                        "value_state": "assumption",
                        "value_text": "1",
                        "currency": "USD",
                        "base_currency": "USD",
                        "assumption_rationale": "Synthetic USD-to-USD identity conversion.",
                    },
                ],
            },
        )
        self.assertEqual(analysis_response.status_code, 201, analysis_response.text)
        analysis = analysis_response.json()
        analysis_read = self.client.get(
            f"/api/v1/tia/analyses/{analysis['analysis_id']}",
            params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(analysis_read.status_code, 200, analysis_read.text)
        self.assertEqual(analysis_read.json(), analysis)
        cross_business_read = self.client.get(
            f"/api/v1/tia/analyses/{analysis['analysis_id']}",
            params={"business_id": "BUS-OTHER"},
        )
        self.assertIn(cross_business_read.status_code, (403, 404))
        self.assertNotIn(analysis["analysis_id"], cross_business_read.text)
        self.assertEqual(analysis["request_id"], request_id)
        self.assertTrue(analysis["ranking_complete"])
        self.assertEqual(len(analysis["input_provenance"]), 3)
        freight_provenance = next(
            item for item in analysis["input_provenance"]
            if item["input_key"] == "freight"
        )
        self.assertEqual(
            [freight_mapping_response.json()["link_id"]],
            freight_provenance["source_mapping_refs"],
        )
        self.assertEqual(
            {entry["value_state"] for entry in analysis["input_provenance"]},
            {"source_stated", "assumption"},
        )
        self.assertTrue(all(entry["analysis_id"] == analysis["analysis_id"] for entry in analysis["input_provenance"]))
        self.assertTrue(all(entry["recorded_by"] == "EMP-TIA-OWNER" for entry in analysis["input_provenance"]))
        self.assertTrue(all(entry["recorded_at"] == analysis["analyzed_at"] for entry in analysis["input_provenance"]))
        self.assertEqual(
            next(entry for entry in analysis["input_provenance"] if entry["input_key"] == "freight")["source_evidence_ids"],
            [freight_evidence_id],
        )
        restored_analysis = self.analyses.get_for_business(
            analysis["analysis_id"], business_id="BUS-TIA",
        )
        self.assertEqual(len(restored_analysis.input_provenance), 3)
        self.assertEqual(
            {entry.provenance_id for entry in restored_analysis.input_provenance},
            {"API-PROV-FREIGHT-001", "API-PROV-INSURANCE-001", "API-PROV-FX-001"},
        )
        restored_freight = next(
            entry for entry in restored_analysis.input_provenance
            if entry.input_key == "freight"
        )
        self.assertEqual(restored_freight.source_evidence_ids, (freight_evidence_id,))
        self.assertEqual(restored_freight.value_state.value, "source_stated")
        self.assertEqual(analysis["ranked_offer_ids"], [offer["offer_id"]])
        result = analysis["results"][0]
        self.assertEqual(result["status"], "complete")
        self.assertEqual(Decimal(result["total_landed_cost_per_tonne"]), Decimal("1370"))
        self.assertEqual(Decimal(result["gross_margin_per_tonne"]), Decimal("130"))
        self.assertGreater(Decimal(result["gross_margin_percent"]), Decimal("8.6"))

        risk_response = self.client.post(
            f"/api/v1/tia/offers/{offer['offer_id']}/risk-reviews",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={
                "disposition": "hold_for_clarification",
                "rationale": "The supplier's identity claim is documented but still needs independent verification.",
                "flags": [{
                    "risk_key": "manufacturer_identity",
                    "severity": "medium",
                    "rationale": "Website description alone does not establish production capacity.",
                    "evidence_ids": [evidence_id],
                    "mitigation": "Obtain a live factory audit and current production records.",
                }],
            },
        )
        self.assertEqual(risk_response.status_code, 201, risk_response.text)
        risk_review = risk_response.json()
        self.assertEqual(risk_review["reviewer_id"], "EMP-TIA-OWNER")
        self.assertEqual(risk_review["disposition"], "hold_for_clarification")
        self.assertEqual(risk_review["flags"][0]["evidence_ids"], [evidence_id])

        report_response = self.client.post(
            "/api/v1/tia/reports",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={
                "request_id": request_id,
                "additional_open_items": ["Confirm Chinese import eligibility and HS code."],
            },
        )
        self.assertEqual(report_response.status_code, 201, report_response.text)
        report = report_response.json()
        self.assertEqual(report["generated_by"], "EMP-TIA-OWNER")
        self.assertEqual(report["offer_ids"], [offer["offer_id"]])
        self.assertEqual(report["analysis_ids"], [analysis["analysis_id"]])
        self.assertEqual(report["risk_review_ids"], [risk_review["review_id"]])
        self.assertEqual(report["evidence_ids"], [evidence_id])
        self.assertIn("Confirm buyer's TOTOX requirement.", report["open_items"])
        self.assertIn("Please confirm the buyer's maximum TOTOX requirement, if applicable.", report["open_items"])
        self.assertTrue(any("origin countries are acceptable" in item for item in report["open_items"]))
        self.assertIn("Confirm Chinese import eligibility and HS code.", report["open_items"])
        self.assertIn("1A. Progressive Product Requirements", report["markdown"])
        self.assertIn("totox_max", report["markdown"])
        self.assertIn("origin_countries", report["markdown"])
        self.assertIn(f"{offer['offer_id']}: Obtain a live factory audit and current production records.", report["open_items"])
        self.assertIn("not a legal or regulatory certification", report["markdown"])

        actions = {event.action for event in self.foundation.repository.audit_events}
        self.assertTrue({
            "tia.rfq.create", "tia.rfq.submit_for_approval",
            "tia.offer.receive", "tia.offer.read", "tia.analysis.run",
            "tia.analysis.read", "tia.risk.review", "tia.report.generate",
        }.issubset(actions))

    def test_initial_discovery_allows_progressive_request_without_commercial_qualification(self):
        response = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {"group_id": "GRP-TIA", "business_id": "BUS-TIA"},
                "title": "Initial fish oil discovery",
                "product": {"product_name": "Fish Oil"},
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        request_id = response.json()["request_id"]
        transition = self.client.patch(
            f"/api/v1/tia/requests/{request_id}",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={"expected_version": 1, "target_status": "ready_for_discovery"},
        )
        self.assertEqual(transition.status_code, 200, transition.text)
        self.assertEqual(transition.json()["status"], "ready_for_discovery")

    def test_mutations_require_csrf_and_reads_require_a_session(self):
        denied_post = self.client.post(
            "/api/v1/tia/requests",
            json={
                "scope": {"group_id": "GRP-TIA", "business_id": "BUS-TIA"},
                "title": "Request",
                "product": {"product_name": "Fish Oil", "grade_or_intended_use": "Food"},
            },
        )
        self.assertEqual(denied_post.status_code, 403)
        self.client.cookies.delete(SESSION_COOKIE_NAME)
        denied_get = self.client.get(
            "/api/v1/tia/requests", params={"business_id": "BUS-TIA"},
        )
        self.assertEqual(denied_get.status_code, 401)

    def test_authenticated_research_desk_plan_endpoint_returns_request_bound_plan(self):
        created = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {
                    "group_id": "GRP-TIA", "company_id": "CO-TIA",
                    "business_id": "BUS-TIA",
                },
                "title": "Source fresh apples",
                "buyer_mode": "buyer_first",
                "product": {
                    "product_name": "Fresh apples",
                    "grade_or_intended_use": "Premium export grade",
                },
                "target_countries": ["Egypt"],
                "origin_countries": ["Poland"],
                "destination_country": "Egypt",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        request_id = created.json()["request_id"]
        ready = self.client.patch(
            f"/api/v1/tia/requests/{request_id}",
            params={"business_id": "BUS-TIA"}, headers=self.headers,
            json={"expected_version": 1, "target_status": "ready_for_discovery"},
        )
        self.assertEqual(ready.status_code, 200, ready.text)
        active = self.client.patch(
            f"/api/v1/tia/requests/{request_id}",
            params={"business_id": "BUS-TIA"}, headers=self.headers,
            json={"expected_version": 2, "target_status": "in_discovery"},
        )
        self.assertEqual(active.status_code, 200, active.text)

        def plan(supplied_request, *, now, trusted_context, correlation_id):
            return SimpleNamespace(
                request_id=supplied_request.request_id,
                request_version=supplied_request.version,
                product_key="fresh-apples",
                reference_snapshot_id="TIA-REF-TEST",
                reference_snapshot_version=3,
                disposition="NO_SELECTED_COUNTRY_ROLES",
                disposition_reason="No selected country role in this fixture.",
                query_count=0,
                source_target_count=0,
                coverage_denominator=0,
                uncovered_cells=0,
                specification_terms=("grade or intended use: Premium export grade",),
                input_issues=(),
                adaptive_country_map=SimpleNamespace(
                    map_version="tia-adaptive-country-map-v1",
                    selected_count=0, exploratory_count=0, deferred_count=0,
                    content_digest="map-digest", candidates=(),
                ),
                discovery_plan=None,
                query_handoff=None,
            )

        self.tia.research_desk_service = SimpleNamespace(plan=plan)
        response = self.client.post(
            f"/api/v1/tia/requests/{request_id}/research-desk/plan",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["request_id"], request_id)
        self.assertEqual(payload["request_version"], 3)
        self.assertEqual(payload["product_key"], "fresh-apples")
        self.assertEqual(
            payload["reference_snapshot"],
            {"snapshot_id": "TIA-REF-TEST", "version": 3},
        )
        self.assertEqual(payload["adaptive_country_map"]["map_version"],
                         "tia-adaptive-country-map-v1")
        self.assertIsNone(payload["query_handoff"])
        self.assertIn(
            "tia.discovery.run",
            {event.action for event in self.foundation.repository.audit_events},
        )

    def test_research_desk_plan_endpoint_fails_closed_when_reference_service_is_unconfigured(self):
        response = self.client.post(
            "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/plan",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], "tia_research_integration_unavailable")

    def test_research_desk_run_endpoint_requires_idempotency_and_fails_closed_when_unconfigured(self):
        missing_key = self.client.post(
            "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/run",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
        )
        self.assertEqual(missing_key.status_code, 422)

        unavailable = self.client.post(
            "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/run",
            params={"business_id": "BUS-TIA"},
            headers={**self.headers, "Idempotency-Key": "research-run-1"},
        )
        self.assertEqual(unavailable.status_code, 503)
        self.assertEqual(
            unavailable.json()["detail"],
            "tia_research_integration_unavailable",
        )

    def test_research_desk_disclosure_endpoint_requires_csrf_and_idempotency_and_fails_closed(self):
        missing_key = self.client.post(
            "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/disclosure",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
        )
        self.assertEqual(missing_key.status_code, 422)

        missing_csrf = self.client.post(
            "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/disclosure",
            params={"business_id": "BUS-TIA"},
            headers={"Idempotency-Key": "disclosure-api-1"},
        )
        self.assertEqual(missing_csrf.status_code, 403)

        unavailable = self.client.post(
            "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/disclosure",
            params={"business_id": "BUS-TIA"},
            headers={**self.headers, "Idempotency-Key": "disclosure-api-1"},
        )
        self.assertEqual(unavailable.status_code, 503)
        self.assertEqual(
            unavailable.json()["detail"],
            "tia_research_integration_unavailable",
        )

    def test_research_desk_subset_disclosure_requires_exact_body_csrf_and_fallback_runtime(self):
        missing_key = self.client.post(
            "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/subset-disclosure",
            params={"business_id": "BUS-TIA"},
            headers=self.headers,
            json={"query_ids": ["query-1"]},
        )
        self.assertEqual(missing_key.status_code, 422)

        missing_csrf = self.client.post(
            "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/subset-disclosure",
            params={"business_id": "BUS-TIA"},
            headers={"Idempotency-Key": "subset-disclosure-api-1"},
            json={"query_ids": ["query-1"]},
        )
        self.assertEqual(missing_csrf.status_code, 403)

        unavailable = self.client.post(
            "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/subset-disclosure",
            params={"business_id": "BUS-TIA"},
            headers={**self.headers, "Idempotency-Key": "subset-disclosure-api-1"},
            json={"query_ids": ["query-1"]},
        )
        self.assertEqual(unavailable.status_code, 503)
        self.assertEqual(
            unavailable.json()["detail"],
            "tia_research_integration_unavailable",
        )

    def test_research_desk_retry_endpoints_require_csrf_idempotency_and_persisted_coverage(self):
        retry_path = "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/retry"
        disclosure_path = "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/retry-disclosure"
        payload = {"prior_run_id": "TRUN-NOT-IMPORTANT"}
        for path in (retry_path, disclosure_path):
            missing_key = self.client.post(
                path, params={"business_id": "BUS-TIA"}, headers=self.headers, json=payload,
            )
            self.assertEqual(missing_key.status_code, 422)
            missing_csrf = self.client.post(
                path, params={"business_id": "BUS-TIA"},
                headers={"Idempotency-Key": "retry-api-1"}, json=payload,
            )
            self.assertEqual(missing_csrf.status_code, 403)
            unavailable = self.client.post(
                path, params={"business_id": "BUS-TIA"},
                headers={**self.headers, "Idempotency-Key": "retry-api-1"}, json=payload,
            )
            self.assertEqual(unavailable.status_code, 503)
            self.assertEqual(unavailable.json()["detail"], "tia_research_integration_unavailable")

    def test_research_desk_retry_duplicate_claim_returns_typed_conflict(self):
        async def already_claimed(context, **kwargs):
            raise TIAResearchAttemptAlreadyClaimed("TRUN-ALREADY-CLAIMED")

        self.tia.run_research_desk_retry_as = already_claimed
        response = self.client.post(
            "/api/v1/tia/requests/REQ-RETRY/research-desk/retry",
            params={"business_id": "BUS-TIA"},
            headers={**self.headers, "Idempotency-Key": "retry-duplicate-claim"},
            json={"prior_run_id": "TRUN-PRIOR"},
        )
        self.assertEqual(response.status_code, 409, response.text)
        self.assertEqual(response.json()["detail"], {
            "code": "tia_research_attempt_already_claimed",
            "run_id": "TRUN-ALREADY-CLAIMED",
            "next_action": "read_research_run_history_or_retry_for_durable_replay",
        })

    def test_research_run_history_excludes_not_started_cells_from_retry_eligibility(self):
        scope = Scope("GRP-TIA", company_id="CO-TIA", business_id="BUS-TIA")
        attempt = TIAResearchProviderAttempt(
            provider_id="youcom.web", provider_version="v1", service_id="web_search",
            usage_reservation_id="usage-1",
            attempted_query_ids=("q1", "q2"), completed_query_ids=("q1",),
            incomplete_query_ids=("q2",), not_started_query_ids=("q3",),
            retryable_query_ids=("q2",),
        )
        record = TIAResearchRunCoverage(
            run_id="TRUN-HISTORY-RETRY", scope=scope, request_id="REQ-HISTORY",
            request_version=1, plan_digest="plan-digest", payload_digest="payload-digest",
            idempotency_key_sha256=idempotency_digest("history-retry"),
            planned_query_ids=("q1", "q2", "q3"),
            attempted_query_ids=("q1", "q2"), completed_query_ids=("q1",),
            incomplete_query_ids=("q2",), not_started_query_ids=("q3",),
            provider_attempts=(attempt,), run_status="PARTIAL",
            created_at="2026-12-29T12:00:00Z", retryable_query_ids=("q2",),
        )
        self.tia.research_run_coverage_repository = object()
        self.tia.list_research_run_coverage_as = lambda context, **kwargs: (record,)
        response = self.client.get(
            "/api/v1/tia/requests/REQ-HISTORY/research-desk/runs",
            params={"business_id": "BUS-TIA", "limit": 25},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        item = response.json()["items"][0]
        self.assertEqual(item["eligible_retry_query_ids"], ["q2"])
        self.assertNotIn("q3", item["eligible_retry_query_ids"])

    def test_research_desk_attempt_history_is_authenticated_and_fails_closed_without_repository(self):
        response = self.client.get(
            "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/attempts",
            params={"business_id": "BUS-TIA", "limit": 200},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], "tia_research_integration_unavailable")

    def test_research_desk_run_history_is_authenticated_and_fails_closed_without_repository(self):
        response = self.client.get(
            "/api/v1/tia/requests/REQ-NOT-IMPORTANT/research-desk/runs",
            params={"business_id": "BUS-TIA", "limit": 25},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], "tia_research_integration_unavailable")

    def test_wrong_business_scope_is_denied(self):
        response = self.client.post(
            "/api/v1/tia/requests",
            headers=self.headers,
            json={
                "scope": {"group_id": "GRP-TIA", "business_id": "BUS-OTHER"},
                "title": "Cross-business request",
                "product": {"product_name": "Fish Oil", "grade_or_intended_use": "Food"},
            },
        )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
