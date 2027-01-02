"""TIAApplication composition tests for the D03 research read adapter."""
import sqlite3
from datetime import datetime, timezone
from dataclasses import replace
import unittest
from contextlib import nullcontext
from types import SimpleNamespace

from group_foundation.models import Business, Scope
from group_foundation.repository import AuditEvent, AuditEventLookupStatus
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, SourceRetrievalAuthorizationGrant,
)
from tia.application import TIAApplication, TIAAuthorizationError, TIAResearchIntegrationError
from tia.companies import SQLiteCounterpartyRepository
from tia.discovery import DiscoveryIngestionService, SQLiteDiscoveryRepository
from tia.evidence import (
    EvidenceClassification, EvidenceItem, EvidencePolarity, SQLiteTIAEvidenceRepository,
)
from tia.companies import CounterpartyProfile, CounterpartyRole
from tia.requests import BuyerMode, ProductRequirements, SQLiteTradeRequestRepository, TradeRequest
from tia.verification import CounterpartyVerificationService, SQLiteVerificationRepository
from tia.website_intelligence import WebsiteInspectionService
from tia.provenance.d03_receipt_binding import TIAEvidenceD03ReceiptBinding
from tia.provenance.sqlite_d03_receipt_binding_repository import SQLiteTIAEvidenceD03ReceiptBindingRepository
from tia.research_integration.contracts import (
    ResearchReadOutcome, ResearchReadPage, ResearchSourceMetadata,
    ResearchProjectReference, ResearchEvidenceReference, D03EvidenceStatus,
    ResearchCoverageAssertionReference,
)
from tia.research_integration.link_repository import (
    ResearchProjectLink, SQLiteResearchProjectLinkRepository,
)
from tia.research_integration.link_repository_port import ResearchProjectLinkConflict
from group_operating_systems.research.retrieval_policy import RetrievalAuthorizationDisposition
from tia.research_integration.source_retrieval_contracts import ApprovedSourceRetrievalMetadata
from tia.research_integration.d03_adapter import (
    D03ResearchAdapterError, D03ResearchApplicationServiceAdapter,
)


class FakeD03ReadPort:
    def __init__(self, scope, project_version=2):
        self.scope = scope
        self.project_version = project_version
        self.project_status = "active"
        self.calls = []
        self.after_project_read = None
        self.evidence_page = None
        self.evidence_pages = {}

    def _page(self, items):
        return ResearchReadPage(
            ResearchReadOutcome.COMPLETE, self.scope, "query-v1",
            "snapshot-v1", "record_id ASC", True, None, tuple(items),
        )

    def list_approved_sources(self, context, **kwargs):
        self.calls.append(("sources", kwargs))
        return self._page((ResearchSourceMetadata(
            "SRC-1", 3, "approved", self.scope, "tier_1",
            "public research", {}, "source-v3",
        ),))

    def list_approved_source_coverage(self, context, **kwargs):
        self.calls.append(("coverage", kwargs))
        return self._page((ResearchCoverageAssertionReference(
            assertion_id="COV-1", source_id="SRC-1", source_version=3,
            assertion_version=1, scope=self.scope, dimension="geography",
            coverage_disposition="supported", claim_label="Peru exporter registry coverage",
            evidence_refs=("EVD-REF-1",), freshness_state="fresh",
            status="approved", version=1,
        ),))


    def read_approved_source(
        self, context, *, scope, source_id, expected_source_version, purpose, correlation_id,
    ):
        self.calls.append(("approved-source-policy", {
            "scope": scope, "source_id": source_id,
            "expected_source_version": expected_source_version,
            "purpose": purpose, "correlation_id": correlation_id,
        }))
        return self._page((ApprovedSourceRetrievalMetadata(
            source_id=source_id,
            source_version=expected_source_version,
            scope=scope,
            source_locator="https://registry.example/entity",
            retrieval_mode="automated_http_v1",
            rate_limit_per_minute=10,
            permitted_use="public research",
            terms_ref="terms://v1",
            license_ref="license://v1",
            access_policy_ref="access://v1",
            robots_policy_ref="robots://v1",
            trust_tier="tier_1",
            reviewed_by="EMP-1",
            reviewed_at="2026-12-11T10:00:00Z",
owner_approval_ref="approval-1",
        ),))

    def read_source_retrieval_grant(self, context, *, grant_id, source_id,
                                    source_version, scope, purpose, correlation_id):
        self.calls.append(("retrieval-grant", {
            "grant_id": grant_id, "source_id": source_id,
            "source_version": source_version, "scope": scope,
            "purpose": purpose, "correlation_id": correlation_id,
        }))
        return SourceRetrievalAuthorizationGrant(
            grant_id=grant_id, source_id=source_id, source_version=source_version,
            scope=scope, origin="https://registry.example",
            path_prefix="/entity", purpose=purpose,
            permitted_use="public research",
            terms_verification=PolicyVerification.VERIFIED,
            license_verification=PolicyVerification.VERIFIED,
            access_verification=PolicyVerification.VERIFIED,
            robots_verification=PolicyVerification.VERIFIED,
            policy_verification_ref="policy-verification://synthetic",
            terms_ref="terms://v1", license_ref="license://v1",
            access_policy_ref="access://v1", robots_policy_ref="robots://v1",
            approval_ref="approval-1", approved_by="EMP-1",
            approved_at="2026-12-11T10:00:00Z",
            effective_at="2026-12-11T10:00:00Z",
            expires_at="2027-01-11T10:00:00Z",
        )

    def read_active_project(self, context, **kwargs):
        self.calls.append(("project", kwargs))
        if self.after_project_read is not None:
            self.after_project_read()
        if self.project_status != "active":
            return ResearchReadPage(
                ResearchReadOutcome.NOT_FOUND, self.scope, "query-v1",
                None, None, False, None, (),
            )
        return self._page((ResearchProjectReference(
            kwargs["project_id"], self.project_version, self.project_status, self.scope,
        ),))

    def list_project_evidence(self, context, **kwargs):
        self.calls.append(("evidence", kwargs))
        cursor = kwargs.get("cursor")
        if cursor in self.evidence_pages:
            return self.evidence_pages[cursor]
        if self.evidence_page is not None:
            return self.evidence_page
        return self._page((ResearchEvidenceReference(
            "EVD-1", kwargs["project_id"], "SRC-1", 1,
            D03EvidenceStatus.CAPTURED, self.scope,
            "https://registry.example/entity/1", "object://d03/evidence/1",
            "a" * 64, "registry-v1", "Official registry",
            "Company record", "2026-12-01", "2026-12-11T10:00:00Z",
        ),))


class FakeFoundation:
    def __init__(self, business, connection=None):
        self.audit_events = []
        self.fail_audit = False
        self.repository = SimpleNamespace(
            businesses=SimpleNamespace(get=lambda business_id: business),
            get_business=lambda business_id: business if business_id == business.business_id else None,
            connection=connection,
            transaction=(lambda: connection) if connection is not None else nullcontext,
            append_audit=self._append_audit,
            list_audit_events=self._list_audit_events,
            lookup_audit_event=self._lookup_audit_event,
        )

    def _append_audit(self, event):
        if self.fail_audit:
            raise RuntimeError("audit append failed")
        if any(existing.event_id == event.event_id for existing in self.audit_events):
            raise RuntimeError("duplicate audit event")
        self.audit_events.append(event)

    def _list_audit_events(self, *, correlation_id=None, resource_type=None, resource_id=None):
        return tuple(
            event for event in self.audit_events
            if (correlation_id is None or event.correlation_id == correlation_id)
            and (resource_type is None or event.resource_type == resource_type)
            and (resource_id is None or event.resource_id == resource_id)
        )

    def _lookup_audit_event(self, expected):
        matches = [event for event in self.audit_events if event.event_id == expected.event_id]
        if not matches:
            return SimpleNamespace(status=AuditEventLookupStatus.NOT_FOUND_COMPLETE, event=None)
        if len(matches) != 1 or matches[0] != expected:
            return SimpleNamespace(status=AuditEventLookupStatus.FOUND_CONFLICT, event=matches[0])
        return SimpleNamespace(status=AuditEventLookupStatus.FOUND_EXACT, event=matches[0])

    def _require_owner_context(self, context):
        if getattr(context.principal, "principal_id", None) != "OWNER":
            raise PermissionError("Owner required")
        return context.principal.employee_id

    def check_scope_access_as(self, context, *, permission, scope):
        if permission not in {"tia.request.read", "tia.counterparty.read"} or scope.business_id != "BUS-1":
            raise PermissionError("TIA scope denied")


class D03ResearchAdapterEnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")

    def test_rejects_non_contract_page_with_adapter_error(self):
        with self.assertRaises(D03ResearchAdapterError):
            D03ResearchApplicationServiceAdapter._map_page(
                SimpleNamespace(scope=self.scope),
                scope=self.scope,
                mapper=lambda item: item,
            )

    def test_wraps_malformed_page_shape_as_adapter_error(self):
        page = SimpleNamespace(
            scope=self.scope,
            outcome=ResearchReadOutcome.COMPLETE,
            items=None,
        )
        with self.assertRaises(D03ResearchAdapterError):
            D03ResearchApplicationServiceAdapter._map_page(
                page, scope=self.scope, mapper=lambda item: item,
            )

    def test_rejects_mutable_page_items(self):
        page = SimpleNamespace(
            scope=self.scope,
            outcome=ResearchReadOutcome.COMPLETE,
            query_fingerprint="query-v1",
            snapshot_ref="snapshot-v1",
            ordering="record_id ASC",
            terminal_page=True,
            next_cursor=None,
            items=[],
        )
        with self.assertRaises(D03ResearchAdapterError):
            D03ResearchApplicationServiceAdapter._map_page(
                page, scope=self.scope, mapper=lambda item: item,
            )

    def test_rejects_record_scope_drift_inside_matching_page(self):
        other_scope = Scope("GRP-OTHER", company_id="COMP-OTHER", business_id="BUS-OTHER")
        page = SimpleNamespace(
            scope=self.scope,
            outcome=ResearchReadOutcome.COMPLETE,
            query_fingerprint="query-v1",
            snapshot_ref="snapshot-v1",
            ordering="record_id ASC",
            terminal_page=True,
            next_cursor=None,
            items=(SimpleNamespace(scope=other_scope),),
        )
        with self.assertRaisesRegex(D03ResearchAdapterError, "record scope"):
            D03ResearchApplicationServiceAdapter._map_page(
                page, scope=self.scope, mapper=lambda item: item,
            )

    def test_preserves_explicit_exact_scope_mismatch_error(self):
        other_scope = Scope("GRP-OTHER", company_id="COMP-OTHER", business_id="BUS-OTHER")
        page = ResearchReadPage(
            ResearchReadOutcome.COMPLETE, other_scope, "query-v1",
            "snapshot-v1", "record_id ASC", True, None, (),
        )
        with self.assertRaisesRegex(D03ResearchAdapterError, "exact scope"):
            D03ResearchApplicationServiceAdapter._map_page(
                page, scope=self.scope, mapper=lambda item: item,
            )


class TIAResearchApplicationIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")
        self.business = Business("BUS-1", "GRP-1", "COMP-1", "TIA")
        self.requests = SQLiteTradeRequestRepository(self.connection)
        self.counterparties = SQLiteCounterpartyRepository(self.connection)
        self.evidence = SQLiteTIAEvidenceRepository(self.connection)
        self.discovery = DiscoveryIngestionService(SQLiteDiscoveryRepository(self.connection))
        self.verification = CounterpartyVerificationService(
            self.evidence, SQLiteVerificationRepository(self.connection),
        )
        self.links = SQLiteResearchProjectLinkRepository(self.connection)
        self.d03_receipt_bindings = SQLiteTIAEvidenceD03ReceiptBindingRepository(self.connection)
        self.d03 = FakeD03ReadPort(self.scope)
        self.foundation = FakeFoundation(self.business, self.connection)
        self.tia = TIAApplication(
            self.foundation,
            trade_requests=self.requests,
            counterparties=self.counterparties,
            evidence=self.evidence,
            discovery=self.discovery,
            verification=self.verification,
            website_inspection=WebsiteInspectionService(self.evidence),
            research_read_port=self.d03,
            research_project_links=self.links,
            d03_receipt_bindings=self.d03_receipt_bindings,
        )
        self.context = SimpleNamespace(principal=SimpleNamespace(principal_id="OWNER", employee_id="EMP-1"))
        self.request = TradeRequest(
            request_id="REQ-1", scope=self.scope, title="Find suppliers",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil"),
            target_countries=("Peru",), created_by="EMP-1",
            created_at="2026-12-11T10:00:00Z",
        )
        self.requests.create(self.request)

    def tearDown(self):
        self.connection.close()


    def _add_claim_evidence(self):
        party = CounterpartyProfile(
            counterparty_id="CP-CLAIM-1", scope=self.scope,
            legal_name="Peru Export Company", country="Peru",
            roles=(CounterpartyRole.SUPPLIER,),
            source_refs=("https://supplier.example/profile",),
        )
        self.counterparties.create(party)
        evidence = EvidenceItem(
            evidence_id="EVD-CLAIM-1", scope=self.scope,
            subject_type="counterparty", subject_id=party.counterparty_id,
            claim_key="export_capability",
            source_url="https://supplier.example/exports",
            source_name="Supplier export page",
            collected_at="2026-12-29T10:00:00Z",
            observation="The public company page describes export operations.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        self.evidence.add_evidence(evidence)
        self.connection.commit()
        return party, evidence

    def test_owner_claim_assessment_is_exact_scope_attributed_and_idempotent(self):
        party, evidence = self._add_claim_evidence()
        first = self.tia.assess_claim_as_owner(
            self.context, scope=self.scope, subject_type="counterparty",
            subject_id=party.counterparty_id, claim_key="export_capability",
            classification=EvidenceClassification.UNVERIFIED,
            evidence_ids=(evidence.evidence_id,),
            rationale="Owner recorded the source statement; capability remains unverified.",
            idempotency_key="assessment-001",
        )
        second = self.tia.assess_claim_as_owner(
            self.context, scope=self.scope, subject_type="counterparty",
            subject_id=party.counterparty_id, claim_key="export_capability",
            classification=EvidenceClassification.UNVERIFIED,
            evidence_ids=(evidence.evidence_id,),
            rationale="Owner recorded the source statement; capability remains unverified.",
            idempotency_key="assessment-001",
        )
        self.assertEqual(first.assessment_id, second.assessment_id)
        self.assertEqual(first.assessed_at, second.assessed_at)
        self.assertEqual(first.assessed_by, "EMP-1")
        self.assertEqual(
            [event.action for event in self.foundation.audit_events],
            ["tia.evidence.assess"],
        )

    def test_claim_assessment_rejects_evidence_from_another_claim_or_scope(self):
        party, evidence = self._add_claim_evidence()
        wrong_scope = Scope("GRP-1", company_id="COMP-OTHER", business_id="BUS-1")
        with self.assertRaises(TIAAuthorizationError):
            self.tia.assess_claim_as_owner(
                self.context, scope=wrong_scope, subject_type="counterparty",
                subject_id=party.counterparty_id, claim_key="export_capability",
                classification=EvidenceClassification.CONFIRMED,
                evidence_ids=(evidence.evidence_id,), rationale="Not valid.",
                idempotency_key="assessment-wrong-scope",
            )
        with self.assertRaisesRegex(ValueError, "exact scope, subject and claim"):
            self.tia.assess_claim_as_owner(
                self.context, scope=self.scope, subject_type="counterparty",
                subject_id=party.counterparty_id, claim_key="other_claim",
                classification=EvidenceClassification.CONFIRMED,
                evidence_ids=(evidence.evidence_id,), rationale="Not valid.",
                idempotency_key="assessment-wrong-claim",
            )
        self.assertEqual(self.foundation.audit_events, [])

    def test_counterparty_claim_assessment_history_is_exact_scope_and_audited(self):
        party, evidence = self._add_claim_evidence()
        self.tia.assess_claim_as_owner(
            self.context, scope=self.scope, subject_type="counterparty",
            subject_id=party.counterparty_id, claim_key="export_capability",
            classification=EvidenceClassification.UNVERIFIED,
            evidence_ids=(evidence.evidence_id,), rationale="Still unverified.",
            idempotency_key="assessment-history-1",
        )
        records = self.tia.list_counterparty_claim_assessments_as(
            self.context, counterparty_id=party.counterparty_id,
            business_id="BUS-1",
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].assessment_id, "ASM-" + __import__("hashlib").sha256(
            b"EMP-1|BUS-1|assessment-history-1"
        ).hexdigest()[:32].upper())
        self.assertEqual(self.foundation.audit_events[-1].action, "tia.evidence.list")
        self.assertEqual(self.foundation.audit_events[-1].resource_type, "evidence_collection")

    def test_claim_assessment_requires_owner_and_rolls_back_on_audit_failure(self):
        party, evidence = self._add_claim_evidence()
        non_owner = SimpleNamespace(principal=SimpleNamespace(principal_id="EMPLOYEE", employee_id="EMP-2"))
        with self.assertRaises(PermissionError):
            self.tia.assess_claim_as_owner(
                non_owner, scope=self.scope, subject_type="counterparty",
                subject_id=party.counterparty_id, claim_key="export_capability",
                classification=EvidenceClassification.UNVERIFIED,
                evidence_ids=(evidence.evidence_id,), rationale="Owner only.",
                idempotency_key="assessment-not-owner",
            )
        self.foundation.fail_audit = True
        with self.assertRaisesRegex(RuntimeError, "audit append failed"):
            self.tia.assess_claim_as_owner(
                self.context, scope=self.scope, subject_type="counterparty",
                subject_id=party.counterparty_id, claim_key="export_capability",
                classification=EvidenceClassification.UNVERIFIED,
                evidence_ids=(evidence.evidence_id,), rationale="Audit must commit atomically.",
                idempotency_key="assessment-audit-failure",
            )
        self.assertEqual(
            self.evidence.list_assessments(
                business_id="BUS-1", subject_type="counterparty",
                subject_id=party.counterparty_id, claim_key="export_capability",
            ), (),
        )

    def test_retrieval_authorization_reads_persisted_grant_and_evaluates_exact_url(self):
        direct_grant = self.d03.read_source_retrieval_grant(
            self.context, grant_id="GRANT-1", source_id="SRC-1",
            source_version=3, scope=self.scope,
            purpose="TIA supplier verification", correlation_id="debug-policy-receipt",
        )
        self.assertEqual(direct_grant.policy_verification_ref, "policy-verification://synthetic")
        self.assertEqual(direct_grant.contract_version, 2)
        self.assertEqual(direct_grant.terms_verification, PolicyVerification.VERIFIED)
        disposition = self.tia.evaluate_d03_source_retrieval_authorization_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            grant_id="GRANT-1", source_id="SRC-1", source_version=3,
            purpose="TIA supplier verification", correlation_id="grant-eval-1",
            request_url="https://registry.example/entity/123",
            now="2026-12-20T10:00:00Z",
        )
        self.assertEqual(disposition, RetrievalAuthorizationDisposition.AUTHORIZED)
        self.assertEqual(self.d03.calls[-1][0], "retrieval-grant")
        self.assertEqual(self.d03.calls[-1][1]["scope"], self.scope)

    def test_retrieval_authorization_denies_url_outside_granted_path(self):
        disposition = self.tia.evaluate_d03_source_retrieval_authorization_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            grant_id="GRANT-1", source_id="SRC-1", source_version=3,
            purpose="TIA supplier verification", correlation_id="grant-eval-2",
            request_url="https://registry.example/private/admin",
            now="2026-12-20T10:00:00Z",
        )
        self.assertEqual(disposition, RetrievalAuthorizationDisposition.DENIED)

    def test_retrieval_authorization_denies_when_d03_has_no_matching_grant(self):
        self.d03.read_source_retrieval_grant = lambda *args, **kwargs: None
        disposition = self.tia.evaluate_d03_source_retrieval_authorization_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            grant_id="GRANT-MISSING", source_id="SRC-1", source_version=3,
            purpose="TIA supplier verification", correlation_id="grant-eval-3",
            request_url="https://registry.example/entity/123",
            now="2026-12-20T10:00:00Z",
        )
        self.assertEqual(disposition, RetrievalAuthorizationDisposition.DENIED)

    def test_source_reads_use_the_exact_request_scope_and_d03_port(self):
        page = self.tia.list_d03_approved_sources_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            purpose="TIA supplier source discovery", correlation_id="corr-1",
        )
        self.assertEqual(page.items[0].source_id, "SRC-1")
        self.assertEqual(self.d03.calls[0][0], "sources")
        self.assertEqual(self.d03.calls[0][1]["scope"], self.scope)
        self.assertEqual(self.d03.calls[0][1]["purpose"], "TIA supplier source discovery")

    def test_coverage_assessment_is_exposed_through_authorized_tia_facade(self):
        assessment = self.tia.assess_d03_research_coverage_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            correlation_id="coverage-corr-1",
        )
        self.assertEqual([call[0] for call in self.d03.calls], ["sources", "coverage"])
        self.assertEqual(self.d03.calls[0][1]["scope"], self.scope)
        self.assertEqual(self.d03.calls[1][1]["scope"], self.scope)
        self.assertEqual(self.d03.calls[1][1]["source_refs"], (("SRC-1", 3),))
        self.assertEqual(
            self.d03.calls[1][1]["purpose"],
            "TIA read-only descriptive coverage evidence projection",
        )
        self.assertEqual(assessment.request_id, "REQ-1")
        self.assertEqual(assessment.request_version, 1)
        self.assertEqual(assessment.requirements[0].country, "Peru")
        self.assertEqual(assessment.requirements[0].query.products, ("Crude Fish Oil",))
        self.assertTrue(assessment.read_complete)
        self.assertEqual(assessment.outcome.value, "unknown")
        self.assertEqual(assessment.selected_source_ids, ())
        self.assertEqual(len(assessment.source_coverage), 1)
        self.assertEqual(
            assessment.source_coverage[0].assertions[0].claim_label,
            "Peru exporter registry coverage",
        )
        self.assertIn("TAXONOMY_AUTHORITY_NOT_APPROVED", assessment.gap_codes)
        self.assertIn("FRESHNESS_PROFILE_NOT_APPROVED", assessment.gap_codes)

    def test_coverage_assessment_rejects_request_scope_drift_before_d03_read(self):
        wrong_scope_request = TradeRequest(
            request_id="REQ-WRONG-SCOPE",
            scope=Scope("GRP-OTHER", company_id="COMP-OTHER", business_id="BUS-1"),
            title="Mismatched scope",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil"),
            target_countries=("Peru",), created_by="EMP-1",
            created_at="2026-12-11T10:00:00Z",
        )
        self.requests.create(wrong_scope_request)
        with self.assertRaises(TIAResearchIntegrationError):
            self.tia.assess_d03_research_coverage_as(
                self.context, request_id="REQ-WRONG-SCOPE", business_id="BUS-1",
                correlation_id="coverage-corr-wrong-scope",
            )
        self.assertEqual(self.d03.calls, [])

    def test_coverage_assessment_requires_the_d03_read_port(self):
        self.tia.research_read_port = None
        with self.assertRaises(TIAResearchIntegrationError):
            self.tia.assess_d03_research_coverage_as(
                self.context, request_id="REQ-1", business_id="BUS-1",
                correlation_id="coverage-corr-2",
            )

    def test_owner_links_only_an_exact_active_d03_project_version(self):
        outcome = self.tia.link_d03_project_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            project_id="PROJ-1", correlation_id="owner-link-1",
        )
        self.assertTrue(outcome.created)
        self.assertEqual(outcome.project_link.request_id, "REQ-1")
        self.assertEqual(outcome.project_link.request_version, 1)
        self.assertEqual(outcome.project_link.project_id, "PROJ-1")
        self.assertEqual(outcome.project_link.project_version, 2)
        self.assertEqual(outcome.project_link.created_by, "EMP-1")
        self.assertEqual(self.foundation.audit_events[-1].action, "tia.research.project.link")
        self.assertEqual(self.foundation.audit_events[-1].resource_type, "tia_d03_research_project_link")
        self.assertEqual(self.foundation.audit_events[-1].scope_key, "business:BUS-1")
        self.assertEqual(self.foundation.audit_events[-1].actor_id, "EMP-1")

        replay = self.tia.link_d03_project_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            project_id="PROJ-1", correlation_id="owner-link-replay",
        )
        self.assertFalse(replay.created)
        self.assertEqual(replay.project_link.link_id, outcome.project_link.link_id)
        self.assertEqual(len(self.foundation.audit_events), 1)
        self.assertEqual(len(self.d03.calls), 1)

    def test_project_link_rejects_trade_request_scope_drift_before_d03_read(self):
        wrong_scope_request = TradeRequest(
            request_id="REQ-WRONG-SCOPE", scope=Scope("GRP-OTHER", company_id="COMP-OTHER", business_id="BUS-1"),
            title="Wrong scope", buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil"),
            target_countries=("Peru",), created_by="EMP-1",
            created_at="2026-12-11T10:00:00Z",
        )
        self.requests.create(wrong_scope_request)
        with self.assertRaises(TIAResearchIntegrationError):
            self.tia.link_d03_project_as(
                self.context, request_id="REQ-WRONG-SCOPE", business_id="BUS-1",
                project_id="PROJ-1", correlation_id="wrong-scope-link",
            )
        self.assertEqual(self.d03.calls, [])

    def test_d03_project_link_requires_foundation_transaction_connection(self):
        self.foundation.repository.connection = None
        with self.assertRaisesRegex(TIAResearchIntegrationError, "shared transaction connection"):
            self.tia.link_d03_project_as(
                self.context, request_id="REQ-1", business_id="BUS-1",
                project_id="PROJ-1", correlation_id="missing-foundation-connection",
            )
        self.assertEqual(self.d03.calls, [])

    def test_d03_project_link_rejects_split_foundation_transaction(self):
        other_connection = sqlite3.connect(":memory:")
        try:
            self.tia.research_project_links = SQLiteResearchProjectLinkRepository(other_connection)
            with self.assertRaisesRegex(TIAResearchIntegrationError, "exact database transaction"):
                self.tia.link_d03_project_as(
                    self.context, request_id="REQ-1", business_id="BUS-1",
                    project_id="PROJ-1", correlation_id="split-transaction",
                )
            self.assertEqual(self.d03.calls, [])
            self.assertEqual(self.links.list_for_request(request_id="REQ-1", scope=self.scope), ())
        finally:
            other_connection.close()

    def test_non_owner_cannot_create_a_d03_project_link(self):
        non_owner = SimpleNamespace(principal=SimpleNamespace(
            principal_id="EMPLOYEE-1", employee_id="EMP-1",
        ))
        with self.assertRaises(PermissionError):
            self.tia.link_d03_project_as(
                non_owner, request_id="REQ-1", business_id="BUS-1",
                project_id="PROJ-1", correlation_id="non-owner-link",
            )
        self.assertEqual(self.d03.calls, [])
        self.assertEqual(self.links.list_for_request(request_id="REQ-1", scope=self.scope), ())

    def test_request_version_drift_during_d03_read_prevents_project_link(self):
        def advance_request_version():
            self.requests.save(replace(self.request, version=2), expected_version=1)
            self.connection.commit()
        self.d03.after_project_read = advance_request_version
        with self.assertRaisesRegex(TIAResearchIntegrationError, "version changed"):
            self.tia.link_d03_project_as(
                self.context, request_id="REQ-1", business_id="BUS-1",
                project_id="PROJ-1", correlation_id="request-version-race",
            )
        self.assertEqual(self.links.list_for_request(request_id="REQ-1", scope=self.scope), ())
        self.assertEqual(self.foundation.audit_events, [])

    def test_capability_evidence_preview_links_only_exact_source_url_and_stays_unassessed(self):
        from tia.capabilities.models import CapabilityFamily

        party, _ = self._add_claim_evidence()
        evidence = EvidenceItem(
            evidence_id="EVD-D03-MATCH", scope=self.scope,
            subject_type="counterparty", subject_id=party.counterparty_id,
            claim_key="export_capability",
            source_url="https://registry.example/entity/1",
            source_name="Official registry",
            collected_at="2026-12-29T10:00:00Z",
            observation="The official registry lists this company as an exporter.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        self.evidence.add_evidence(evidence)
        self.links.create(ResearchProjectLink(
            "LINK-CLAIM-1", "REQ-1", 1, "PROJ-1", 2,
            self.scope, "EMP-1", "2026-12-29T10:00:00Z",
        ))
        self.connection.commit()

        result = self.tia.preview_capability_evidence_provenance_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            counterparty_id=party.counterparty_id, evidence_id=evidence.evidence_id,
            family=CapabilityFamily.EXPORT_IMPORT_DISTRIBUTION,
            activity="exports crude fish oil",
            correlation_id="capability-provenance-1",
        )
        self.assertEqual(result.link_status, "LINKED")
        self.assertEqual(result.page_outcome, "complete")
        self.assertIsNotNone(result.provenance_link)
        self.assertTrue(result.provenance_link.has_exact_source_evidence)
        self.assertEqual(
            result.provenance_link.source_links[0].d03_evidence[0].evidence_id,
            "EVD-1",
        )
        self.assertEqual(result.assertion.assessment_state.value, "unassessed")
        self.assertEqual(
            result.provenance_link.warnings,
            (
                "d03_evidence_status_is_not_tia_claim_or_supplier_verification",
                "exact_source_url_link_is_provenance_only",
                "linked_d03_evidence_includes_captured_unverified_record",
                "source_url_match_does_not_establish_claim_support_or_current_capability",
            ),
        )

    def test_capability_evidence_preview_collects_complete_bounded_d03_pages(self):
        from tia.capabilities.models import CapabilityFamily

        party, _ = self._add_claim_evidence()
        evidence = EvidenceItem(
            evidence_id="EVD-D03-PAGED", scope=self.scope,
            subject_type="counterparty", subject_id=party.counterparty_id,
            claim_key="export_capability",
            source_url="https://registry.example/entity/1",
            source_name="Official registry",
            collected_at="2026-12-29T10:00:00Z",
            observation="The official registry lists this company as an exporter.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        self.evidence.add_evidence(evidence)
        self.links.create(ResearchProjectLink(
            "LINK-CLAIM-PAGED", "REQ-1", 1, "PROJ-1", 2,
            self.scope, "EMP-1", "2026-12-29T10:00:00Z",
        ))
        first_record = ResearchEvidenceReference(
            "D03-OTHER", "PROJ-1", "SRC-1", 1, D03EvidenceStatus.CAPTURED,
            self.scope, "https://registry.example/other", "object://private/other",
            "b" * 64, "source-v1", "Official registry", "Other record",
            "2026-12-01", "2026-12-29T10:00:00Z",
        )
        second_record = ResearchEvidenceReference(
            "D03-MATCH", "PROJ-1", "SRC-1", 1, D03EvidenceStatus.VERIFIED,
            self.scope, "https://registry.example/entity/1", "object://private/match",
            "c" * 64, "source-v1", "Official registry", "Exporter registration",
            "2026-12-02", "2026-12-29T10:01:00Z",
        )
        self.d03.evidence_pages[None] = ResearchReadPage(
            ResearchReadOutcome.INCOMPLETE, self.scope, "query-v1",
            "snapshot-v1", "evidence_id ASC", False, "cursor-2", (first_record,),
        )
        self.d03.evidence_pages["cursor-2"] = ResearchReadPage(
            ResearchReadOutcome.COMPLETE, self.scope, "query-v1",
            "snapshot-v1", "evidence_id ASC", True, None, (second_record,),
        )
        self.connection.commit()

        result = self.tia.preview_capability_evidence_provenance_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            counterparty_id=party.counterparty_id, evidence_id=evidence.evidence_id,
            family=CapabilityFamily.EXPORT_IMPORT_DISTRIBUTION,
            activity="exports crude fish oil",
            correlation_id="capability-provenance-paged",
        )
        self.assertTrue(result.provenance_link.has_exact_source_evidence)
        self.assertEqual(
            result.provenance_link.source_links[0].d03_evidence[0].evidence_id,
            "D03-MATCH",
        )
        evidence_calls = [kwargs for name, kwargs in self.d03.calls if name == "evidence"]
        self.assertEqual([call.get("cursor") for call in evidence_calls], [None, "cursor-2"])

    def test_capability_evidence_preview_refuses_incomplete_d03_page(self):
        from tia.capabilities.models import CapabilityFamily

        party, evidence = self._add_claim_evidence()
        self.links.create(ResearchProjectLink(
            "LINK-CLAIM-2", "REQ-1", 1, "PROJ-1", 2,
            self.scope, "EMP-1", "2026-12-29T10:00:00Z",
        ))
        self.connection.commit()
        self.d03.evidence_page = ResearchReadPage(
            ResearchReadOutcome.INCOMPLETE, self.scope, "query-v1",
            None, None, False, "next-page", (),
        )
        self.d03.evidence_pages["next-page"] = ResearchReadPage(
            ResearchReadOutcome.INCOMPLETE, self.scope, "query-v1",
            "snapshot-v1", "evidence_id ASC", False, None, (),
        )
        result = self.tia.preview_capability_evidence_provenance_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            counterparty_id=party.counterparty_id, evidence_id=evidence.evidence_id,
            family=CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
            activity="supplies crude fish oil",
            correlation_id="capability-provenance-incomplete",
        )
        self.assertIsNone(result.provenance_link)
        self.assertEqual(result.page_outcome, "incomplete")
        self.assertEqual(result.gaps, ("d03_evidence_page_not_complete_terminal_or_exhaustive",))

    def _receipt_binding(self, evidence, *, binding_id, request_version, link_id, project_id, project_version, verified_at):
        return TIAEvidenceD03ReceiptBinding(
            binding_id=binding_id,
            scope=self.scope,
            tia_evidence_id=evidence.evidence_id,
            d03_evidence_id=f"D03-{binding_id}",
            d03_evidence_version=3,
            d03_evidence_status=D03EvidenceStatus.VERIFIED,
            d03_project_id=project_id,
            d03_source_id="D03-SRC-1",
            d03_source_record_version=4,
            d03_source_version_label="registry-v4",
            source_url=evidence.source_url,
            document_ref=f"object://d03/{binding_id}",
            content_hash="a" * 64,
            size_bytes=4096,
            storage_verifier_id="D03-STORAGE-VERIFIER",
            verification_ref=f"verification:{binding_id}",
            policy_verification_ref=f"policy:{binding_id}",
            transfer_authorization_ref=f"transfer:{binding_id}",
            purpose="TIA commercial analysis D03 evidence receipt verification",
            destination_class="TIA_INTERNAL_ANALYSIS",
            verified_at=datetime.fromisoformat(verified_at).replace(tzinfo=timezone.utc),
            d03_project_version=project_version,
            tia_request_id="REQ-1",
            tia_request_version=request_version,
            tia_project_link_id=link_id,
        )

    def test_owner_d03_receipt_binding_history_preserves_current_and_historical_typed_receipts(self):
        party, evidence = self._add_claim_evidence()
        self.links.create(ResearchProjectLink(
            "LINK-V1", "REQ-1", 1, "PROJ-1", 2,
            self.scope, "EMP-1", "2026-12-28T10:00:00Z",
        ))
        self.links.create(ResearchProjectLink(
            "LINK-V2", "REQ-1", 2, "PROJ-2", 3,
            self.scope, "EMP-1", "2026-12-29T10:00:00Z",
        ))
        historical = self._receipt_binding(
            evidence, binding_id="BIND-V1", request_version=1,
            link_id="LINK-V1", project_id="PROJ-1", project_version=2,
            verified_at="2026-12-28T10:00:00",
        )
        current = self._receipt_binding(
            evidence, binding_id="BIND-V2", request_version=2,
            link_id="LINK-V2", project_id="PROJ-2", project_version=3,
            verified_at="2026-12-29T10:00:00",
        )
        self.d03_receipt_bindings.add(historical)
        self.d03_receipt_bindings.add(current)
        self.requests.save(replace(self.request, version=2), expected_version=1)
        self.connection.commit()

        result = self.tia.list_counterparty_d03_receipt_bindings_as_owner(
            self.context, request_id="REQ-1", counterparty_id=party.counterparty_id,
            business_id="BUS-1", limit=50,
        )
        self.assertEqual(result.current_request_version, 2)
        self.assertTrue(result.history_complete)
        self.assertFalse(result.truncated)
        self.assertEqual([item.binding.binding_id for item in result.items], ["BIND-V2", "BIND-V1"])
        self.assertEqual([item.request_link_status for item in result.items], ["CURRENT", "HISTORICAL"])
        self.assertEqual(result.items[0].binding.document_ref, "object://d03/BIND-V2")
        self.assertEqual(result.items[0].binding.content_hash, "a" * 64)
        self.assertEqual(result.items[0].binding.transfer_authorization_ref, "transfer:BIND-V2")
        self.assertEqual(self.foundation.audit_events[-1].action, "tia.evidence.d03_receipt_binding.list")
        self.assertEqual(self.foundation.audit_events[-1].resource_type, "tia_d03_receipt_binding_collection")
        self.assertEqual(self.foundation.audit_events[-1].scope_key, "business:BUS-1")

    def test_non_owner_cannot_read_d03_receipt_binding_history_before_repository_access(self):
        party, _ = self._add_claim_evidence()
        original = self.requests.get_for_business
        self.requests.get_for_business = lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("request lookup must not run"))
        try:
            employee_context = SimpleNamespace(principal=SimpleNamespace(principal_id="EMPLOYEE", employee_id="EMP-2"))
            with self.assertRaisesRegex(PermissionError, "Owner required"):
                self.tia.list_counterparty_d03_receipt_bindings_as_owner(
                    employee_context, request_id="REQ-1", counterparty_id=party.counterparty_id,
                    business_id="BUS-1",
                )
        finally:
            self.requests.get_for_business = original

    def test_d03_receipt_binding_history_rejects_split_audit_transaction(self):
        party, _ = self._add_claim_evidence()
        other = sqlite3.connect(":memory:")
        try:
            self.tia.d03_receipt_bindings = SQLiteTIAEvidenceD03ReceiptBindingRepository(other)
            with self.assertRaisesRegex(TIAAuthorizationError, "exact database connection"):
                self.tia.list_counterparty_d03_receipt_bindings_as_owner(
                    self.context, request_id="REQ-1", counterparty_id=party.counterparty_id,
                    business_id="BUS-1",
                )
            self.assertEqual(self.foundation.audit_events, [])
        finally:
            other.close()

    def test_d03_receipt_binding_history_withholds_result_when_audit_append_fails(self):
        party, evidence = self._add_claim_evidence()
        self.links.create(ResearchProjectLink(
            "LINK-AUDIT", "REQ-1", 1, "PROJ-1", 2,
            self.scope, "EMP-1", "2026-12-29T10:00:00Z",
        ))
        self.d03_receipt_bindings.add(self._receipt_binding(
            evidence, binding_id="BIND-AUDIT", request_version=1,
            link_id="LINK-AUDIT", project_id="PROJ-1", project_version=2,
            verified_at="2026-12-29T10:00:00",
        ))
        self.connection.commit()
        self.foundation.fail_audit = True
        with self.assertRaisesRegex(RuntimeError, "audit append failed"):
            self.tia.list_counterparty_d03_receipt_bindings_as_owner(
                self.context, request_id="REQ-1", counterparty_id=party.counterparty_id,
                business_id="BUS-1",
            )
        self.assertEqual(self.foundation.audit_events, [])

    def test_inactive_d03_project_cannot_be_linked(self):
        self.d03.project_status = "inactive"
        with self.assertRaises(TIAResearchIntegrationError):
            self.tia.link_d03_project_as(
                self.context, request_id="REQ-1", business_id="BUS-1",
                project_id="PROJ-1", correlation_id="inactive-project",
            )
        self.assertEqual(self.links.list_for_request(request_id="REQ-1", scope=self.scope), ())
        self.assertEqual(self.foundation.audit_events, [])

    def test_d03_project_link_audit_failure_rolls_back_the_link(self):
        self.foundation.fail_audit = True
        with self.assertRaisesRegex(RuntimeError, "audit append failed"):
            self.tia.link_d03_project_as(
                self.context, request_id="REQ-1", business_id="BUS-1",
                project_id="PROJ-1", correlation_id="audit-failure",
            )
        self.assertEqual(self.links.list_for_request(request_id="REQ-1", scope=self.scope), ())
        self.assertEqual(self.foundation.audit_events, [])

    def test_d03_project_link_exact_replay_reuses_one_deterministic_audit_event(self):
        first = self.tia.link_d03_project_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            project_id="PROJ-1", correlation_id="first-link",
        )
        second = self.tia.link_d03_project_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            project_id="PROJ-1", correlation_id="replayed-link",
        )
        self.assertTrue(first.created)
        self.assertFalse(second.created)
        self.assertEqual(first.project_link.link_id, second.project_link.link_id)
        self.assertEqual(len(self.links.list_for_request(request_id="REQ-1", scope=self.scope)), 1)
        self.assertEqual(len(self.foundation.audit_events), 1)
        event = self.foundation.audit_events[0]
        self.assertEqual(event.event_id, "tia-d03-project-link:" + __import__("hashlib").sha256(
            first.project_link.link_id.encode("utf-8")
        ).hexdigest())
        self.assertEqual(event.actor_id, first.project_link.created_by)
        self.assertEqual(event.occurred_at, first.project_link.created_at)

    def test_d03_project_link_replay_repairs_missing_audit_without_duplicate_link(self):
        link = ResearchProjectLink(
            "LINK-HISTORIC", "REQ-1", 1, "PROJ-1", 2, self.scope,
            "EMP-1", "2026-12-11T10:01:00Z",
        )
        self.links.create(link)
        self.connection.commit()
        outcome = self.tia.link_d03_project_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            project_id="PROJ-1", correlation_id="historic-link-repair",
        )
        self.assertFalse(outcome.created)
        self.assertEqual(outcome.project_link, link)
        self.assertEqual(len(self.links.list_for_request(request_id="REQ-1", scope=self.scope)), 1)
        self.assertEqual(len(self.foundation.audit_events), 1)
        self.assertEqual(self.foundation.audit_events[0].resource_id, link.link_id)

    def test_d03_project_link_replay_accepts_one_exact_legacy_audit_event(self):
        link = ResearchProjectLink(
            "LINK-LEGACY", "REQ-1", 1, "PROJ-1", 2, self.scope,
            "EMP-1", "2026-12-11T10:01:00Z",
        )
        self.links.create(link)
        self.connection.commit()
        self.foundation.audit_events.append(AuditEvent(
            event_id="tia-audit:legacy-random-id",
            actor_id=link.created_by,
            action="tia.research.project.link",
            resource_type="tia_d03_research_project_link",
            resource_id=link.link_id,
            scope_key="business:BUS-1",
            outcome="completed",
        ))
        outcome = self.tia.link_d03_project_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            project_id="PROJ-1", correlation_id="legacy-link-replay",
        )
        self.assertFalse(outcome.created)
        self.assertEqual(len(self.foundation.audit_events), 1)

    def test_d03_project_link_replay_holds_conflicting_legacy_audit(self):
        link = ResearchProjectLink(
            "LINK-CONFLICT", "REQ-1", 1, "PROJ-1", 2, self.scope,
            "EMP-1", "2026-12-11T10:01:00Z",
        )
        self.links.create(link)
        self.connection.commit()
        self.foundation.audit_events.append(AuditEvent(
            event_id="tia-audit:legacy-conflict",
            actor_id="EMP-OTHER",
            action="tia.research.project.link",
            resource_type="tia_d03_research_project_link",
            resource_id=link.link_id,
            scope_key="business:BUS-1",
            outcome="completed",
        ))
        with self.assertRaises(TIAResearchIntegrationError):
            self.tia.link_d03_project_as(
                self.context, request_id="REQ-1", business_id="BUS-1",
                project_id="PROJ-1", correlation_id="conflicting-legacy-link",
            )
        self.assertEqual(len(self.foundation.audit_events), 1)

    def test_d03_project_version_cannot_be_linked_to_another_request(self):
        other_request = TradeRequest(
            request_id="REQ-2", scope=self.scope, title="Other request",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil"),
            target_countries=("Peru",), created_by="EMP-1",
            created_at="2026-12-11T10:00:00Z",
        )
        self.requests.create(other_request)
        existing = ResearchProjectLink(
            "LINK-OTHER", "REQ-2", 1, "PROJ-1", 2, self.scope,
            "EMP-1", "2026-12-11T10:01:00Z",
        )
        self.links.create(existing)
        self.connection.commit()
        with self.assertRaises(ResearchProjectLinkConflict):
            self.tia.link_d03_project_as(
                self.context, request_id="REQ-1", business_id="BUS-1",
                project_id="PROJ-1", correlation_id="project-already-linked",
            )
        self.assertEqual(self.links.get_for_request(
            request_id="REQ-1", request_version=1, scope=self.scope,
        ), None)
        self.assertEqual(self.foundation.audit_events, [])

    def test_request_version_cannot_be_rebound_to_another_d03_project(self):
        self.tia.link_d03_project_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            project_id="PROJ-1", correlation_id="first-link",
        )
        with self.assertRaises(ResearchProjectLinkConflict):
            self.tia.link_d03_project_as(
                self.context, request_id="REQ-1", business_id="BUS-1",
                project_id="PROJ-2", correlation_id="conflicting-link",
            )
        self.assertEqual(len(self.links.list_for_request(request_id="REQ-1", scope=self.scope)), 1)

    def test_current_project_evidence_read_resolves_exact_request_version_link(self):
        self.links.create(ResearchProjectLink(
            "LINK-CURRENT", "REQ-1", 1, "PROJ-1", 2, self.scope,
            "EMP-1", "2026-12-11T10:01:00Z",
        ))
        result = self.tia.list_current_d03_project_evidence_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            purpose="TIA claim evidence", correlation_id="current-evidence-1",
        )
        self.assertEqual(result.link_status, "LINKED")
        self.assertEqual(result.project_link.project_id, "PROJ-1")
        self.assertEqual(result.project_link.project_version, 2)
        self.assertEqual(result.page.items[0].evidence_id, "EVD-1")
        self.assertEqual([call[0] for call in self.d03.calls], ["project", "evidence"])

    def test_current_project_evidence_read_rejects_foundation_business_scope_drift(self):
        wrong_scope = TradeRequest(
            request_id="REQ-WRONG-BUSINESS-SCOPE",
            scope=Scope("GRP-OTHER", company_id="COMP-OTHER", business_id="BUS-1"),
            title="Wrong scope",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil"),
            target_countries=("Peru",), created_by="EMP-1",
            created_at="2026-12-11T10:00:00Z",
        )
        self.requests.create(wrong_scope)
        with self.assertRaises(TIAResearchIntegrationError):
            self.tia.list_current_d03_project_evidence_as(
                self.context, request_id="REQ-WRONG-BUSINESS-SCOPE",
                business_id="BUS-1", purpose="TIA claim evidence",
                correlation_id="current-evidence-wrong-scope",
            )
        self.assertEqual(self.d03.calls, [])

    def test_current_project_evidence_read_returns_not_linked_without_d03_reads(self):
        result = self.tia.list_current_d03_project_evidence_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            purpose="TIA claim evidence", correlation_id="current-evidence-2",
        )
        self.assertEqual(result.link_status, "NOT_LINKED")
        self.assertIsNone(result.project_link)
        self.assertIsNone(result.page)
        self.assertEqual(self.d03.calls, [])

    def test_current_project_evidence_read_rejects_stale_request_version_link(self):
        self.links.create(ResearchProjectLink(
            "LINK-STALE", "REQ-1", 1, "PROJ-1", 2, self.scope,
            "EMP-1", "2026-12-11T10:01:00Z",
        ))
        self.requests.save(replace(self.request, version=2), expected_version=1)
        result = self.tia.list_current_d03_project_evidence_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            purpose="TIA claim evidence", correlation_id="current-evidence-3",
        )
        self.assertEqual(result.request_version, 2)
        self.assertEqual(result.link_status, "STALE_LINK")
        self.assertIsNone(result.page)
        self.assertEqual(self.d03.calls, [])

    def test_project_evidence_read_requires_the_current_immutable_link(self):
        self.links.create(ResearchProjectLink(
            "LINK-1", "REQ-1", 1, "PROJ-1", 2, self.scope,
            "EMP-1", "2026-12-11T10:01:00Z",
        ))
        page = self.tia.list_d03_project_evidence_as(
            self.context, request_id="REQ-1", business_id="BUS-1",
            project_id="PROJ-1", purpose="TIA claim evidence",
            correlation_id="corr-2",
        )
        self.assertEqual(page.items[0].evidence_id, "EVD-1")
        self.assertEqual([call[0] for call in self.d03.calls], ["project", "evidence"])

    def test_evidence_read_rejects_unlinked_project_before_d03_evidence_query(self):
        with self.assertRaises(TIAResearchIntegrationError):
            self.tia.list_d03_project_evidence_as(
                self.context, request_id="REQ-1", business_id="BUS-1",
                project_id="PROJ-1", purpose="TIA claim evidence",
                correlation_id="corr-3",
            )
        self.assertEqual(self.d03.calls, [])

    def test_evidence_read_rejects_project_version_mismatch(self):
        self.links.create(ResearchProjectLink(
            "LINK-1", "REQ-1", 1, "PROJ-1", 1, self.scope,
            "EMP-1", "2026-12-11T10:01:00Z",
        ))
        with self.assertRaises(TIAResearchIntegrationError):
            self.tia.list_d03_project_evidence_as(
                self.context, request_id="REQ-1", business_id="BUS-1",
                project_id="PROJ-1", purpose="TIA claim evidence",
                correlation_id="corr-4",
            )
        self.assertEqual([call[0] for call in self.d03.calls], ["project"])


if __name__ == "__main__":
    unittest.main()
