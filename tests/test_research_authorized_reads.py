"""Authorized D03 source, project and evidence read contract tests."""
import base64
import hashlib
import hmac
import json
import sqlite3
import unittest
from decimal import Decimal
from contextlib import nullcontext
from dataclasses import replace

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.research.models import (
    ResearchSource, ResearchProject, ResearchEvidence, ResearchFinding, ResearchStatus,
    ResearchFindingStatus,
    ResearchSourceType, ResearchTrustTier, ResearchEvidenceStatus,
    ResearchReadOutcome, ResearchCoverageAssertion, ResearchCoverageDimension,
    ResearchCoverageDisposition, ResearchCoverageFreshness,
)
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, SourcePolicyVerificationReceipt,
)
from group_operating_systems.research.repository import SQLiteResearchRepository
from group_operating_systems.research.service import (
    ResearchIntelligenceApplicationService, ResearchServiceError,
)
from group_operating_systems.research.coverage_audit import ResearchCoverageAuditSink
from group_foundation.repository import (
    AuditAppendReceipt, AuditAppendStatus, audit_event_content_sha256,
)
from group_operating_systems.research.repository import ResearchRecordConflict, ResearchRecordNotFound


def actor(employee="EMP-READER"):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="P-" + employee, employee_id=employee,
            issuer="https://synthetic.invalid", subject=employee,
        ),
        authenticated_at="2026-12-11T10:00:00Z",
        authentication_method="synthetic_test",
        expires_at=1795860000,
        session_id="session:" + employee,
    )



class CoverageAuditFake:
    def __init__(self, confirmed=True):
        self.confirmed = confirmed
        self.calls = []

    def record_coverage_read(self, **kwargs):
        self.calls.append(kwargs)
        return self.confirmed


class FoundationAppendFake:
    def __init__(self, *, status=AuditAppendStatus.COMMITTED, wrong_fingerprint=False):
        self.status = status
        self.wrong_fingerprint = wrong_fingerprint
        self.events = []

    def append_audit_once(self, event):
        self.events.append(event)
        fingerprint = audit_event_content_sha256(event)
        if self.wrong_fingerprint:
            fingerprint = "0" * 64
        return AuditAppendReceipt(
            self.status, event.event_id, fingerprint, "TEST_RECEIPT",
        )


class TestCursorSigner:
    def __init__(self):
        self.secret = b"test-only-research-cursor-secret"

    def encode(self, payload):
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        signature = hmac.new(self.secret, raw, hashlib.sha256).digest()
        body = base64.urlsafe_b64encode(raw).decode().rstrip("=")
        mac = base64.urlsafe_b64encode(signature).decode().rstrip("=")
        return body + "." + mac

    def decode(self, token):
        body, mac = token.split(".", 1)
        raw = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
        signature = base64.urlsafe_b64decode(mac + "=" * (-len(mac) % 4))
        expected = hmac.new(self.secret, raw, hashlib.sha256).digest()
        if not hmac.compare_digest(signature, expected):
            raise ValueError("cursor signature mismatch")
        return json.loads(raw.decode())


class AuthorizedResearchReadTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.repo = SQLiteResearchRepository(self.db)
        self.scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")
        self.audit = type("Audit", (), {
            "__init__": lambda obj: setattr(obj, "events", []),
            "record_research_event": lambda obj, **event: obj.events.append(event),
            "record_research_read": lambda obj, **event: obj.events.append(event),
        })()
        self.coverage_audit = CoverageAuditFake()
        class ContextVerifier:
            def verify(self, context): return context
        class Authorizer:
            def require_scope(inner, employee, permission, scope):
                if employee == "EMP-DENIED":
                    raise PermissionError("denied")
                if permission != "permission:research.read":
                    raise PermissionError("wrong permission")
        keys = (
            "source.create", "source.review", "source.approve", "project.create",
            "project.activate", "evidence.capture", "evidence.verify", "finding.create",
            "finding.review", "report.create", "report.review", "report.approve",
            "research.read",
        )
        self.service = ResearchIntelligenceApplicationService(
            context_verifier=ContextVerifier(), authorizer=Authorizer(),
            source_policy_verifier=None, evidence_capture_verifier=None,
            document_storage_verifier=None, qualified_reviewer=None,
            finding_verifier=None, report_verifier=None, approval_verifier=None,
            repository=self.repo, audit_sink=self.audit,
            transaction_context=nullcontext,
            permission_refs={key: "permission:" + key for key in keys},
            clock=lambda: "2026-12-11T10:00:00Z",
            read_cursor_signer=TestCursorSigner(),
            coverage_audit_sink=self.coverage_audit,
        )

    def tearDown(self):
        self.db.close()

    def add_approved_source(self, source_id):
        draft = ResearchSource(
            source_id, self.scope, "Approved source " + source_id,
            ResearchSourceType.OFFICIAL_REGISTRY, ResearchTrustTier.TIER_1,
            "https://registry.example.invalid/" + source_id, "Public research",
            "terms://v1", "license://v1", "access://public", "robots://allow",
            "manual", 30, "EMP-CREATOR", "2026-12-01T00:00:00Z",
        )
        self.repo.create("source", draft)
        reviewed = replace(
            draft, status=ResearchStatus.REVIEWED, reviewed_by="EMP-REVIEWER",
            reviewed_at="2026-12-02T00:00:00Z", version=2,
        )
        self.repo.save("source", reviewed, expected_version=1)
        approved = replace(
            reviewed, status=ResearchStatus.APPROVED,
            owner_approval_ref="APR-" + source_id, version=3,
        )
        self.repo.save("source", approved, expected_version=2)
        return approved

    def add_active_project(self):
        project = ResearchProject(
            "PROJ-1", self.scope, "Research project", "Question?",
            "Decision support", "Industrial inputs", "Peru",
            "2026-01-01", "2026-12-11", "Primary source research",
            ("SRC-1",), "EMP-CREATOR", "2026-12-01T00:00:00Z",
        )
        self.repo.create("project", project)
        active = replace(
            project, status=ResearchStatus.ACTIVE, approval_ref="APR-PROJ-1", version=2,
        )
        self.repo.save("project", active, expected_version=1)
        return active

    def add_project_finding(self, finding_id, *, status=ResearchFindingStatus.DRAFT):
        draft = ResearchFinding(
            finding_id=finding_id,
            project_id="PROJ-1",
            scope=self.scope,
            claim='{"schema":"tia.country-market-role.v1"}',
            claim_type="country_market_role",
            evidence_refs=("EVD-1",),
            confidence=Decimal("0.90"),
            confidence_rationale="Structured source-backed country role.",
            limitations="Does not establish current supplier availability.",
            prepared_by="EMP-ANALYST",
            created_at="2026-12-03T00:00:00Z",
        )
        self.repo.create("finding", draft)
        if status == ResearchFindingStatus.DRAFT:
            return draft
        updated = replace(
            draft,
            status=status,
            reviewed_by="EMP-REVIEWER" if status == ResearchFindingStatus.REVIEWED else None,
            reviewed_at="2026-12-04T00:00:00Z" if status == ResearchFindingStatus.REVIEWED else None,
            version=2,
        )
        self.repo.save("finding", updated, expected_version=1)
        return updated

    def test_list_project_findings_exposes_only_reviewed_findings_from_active_project(self):
        self.add_active_project()
        reviewed = self.add_project_finding("FND-REVIEWED", status=ResearchFindingStatus.REVIEWED)
        self.add_project_finding("FND-DRAFT")
        self.add_project_finding("FND-REJECTED", status=ResearchFindingStatus.REJECTED)
        page = self.service.list_project_findings(
            actor(), project_id="PROJ-1", scope=self.scope,
            purpose="TIA adaptive country-role planning",
            correlation_id="corr-findings-1",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.COMPLETE)
        self.assertEqual(tuple(item.finding_id for item in page.items), (reviewed.finding_id,))
        self.assertEqual(self.audit.events[-1]["record_type"], "finding_collection")
        self.assertEqual(self.audit.events[-1]["purpose"], "TIA adaptive country-role planning")

    def test_list_project_findings_does_not_claim_complete_at_repository_snapshot_cap(self):
        self.add_active_project()
        for index in range(500):
            self.add_project_finding(
                f"FND-{index:04d}",
                status=ResearchFindingStatus.REVIEWED if index == 0 else ResearchFindingStatus.DRAFT,
            )
        page = self.service.list_project_findings(
            actor(), project_id="PROJ-1", scope=self.scope,
            purpose="finding snapshot cap", correlation_id="corr-findings-cap",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.INCOMPLETE)
        self.assertEqual(page.items, ())
        self.assertFalse(page.terminal_page)

    def test_list_project_findings_is_denied_without_research_read_permission(self):
        self.add_active_project()
        self.add_project_finding("FND-REVIEWED", status=ResearchFindingStatus.REVIEWED)
        page = self.service.list_project_findings(
            actor("EMP-DENIED"), project_id="PROJ-1", scope=self.scope,
            purpose="denied finding read", correlation_id="corr-findings-2",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.DENIED)
        self.assertEqual(page.items, ())

    def test_list_project_findings_requires_exact_active_project_scope(self):
        self.add_active_project()
        other = Scope("GRP-OTHER", company_id="COMP-OTHER", business_id="BUS-OTHER")
        page = self.service.list_project_findings(
            actor(), project_id="PROJ-1", scope=other,
            purpose="wrong scope", correlation_id="corr-findings-3",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.NOT_FOUND)
        self.assertEqual(page.items, ())

    def test_read_research_source_exposes_reviewed_or_approved_source_identity_only(self):
        draft = ResearchSource(
            "SRC-REVIEWED", self.scope, "Reviewed company source",
            ResearchSourceType.COMPANY_PRIMARY, ResearchTrustTier.TIER_2,
            "https://company.example.invalid/profile", "Supplier confirmation research",
            "terms://v1", "license://v1", "access://public", "robots://allow",
            "manual", 10, "EMP-CREATOR", "2026-12-01T00:00:00Z",
        )
        self.repo.create("source", draft)
        reviewed = replace(
            draft, status=ResearchStatus.REVIEWED,
            reviewed_by="EMP-REVIEWER", reviewed_at="2026-12-02T00:00:00Z",
            version=2,
        )
        self.repo.save("source", reviewed, expected_version=1)
        page = self.service.read_research_source(
            actor(), "SRC-REVIEWED", scope=self.scope,
            purpose="TIA supplier-confirmed country claim", correlation_id="corr-source-read-1",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.COMPLETE)
        self.assertEqual(page.items[0].status, ResearchStatus.REVIEWED)
        self.assertEqual(self.audit.events[-1]["record_type"], "source_read")

        hidden = self.service.read_research_source(
            actor(), "SRC-DRAFT", scope=self.scope,
            purpose="draft source must remain hidden", correlation_id="corr-source-read-2",
        )
        self.assertEqual(hidden.outcome, ResearchReadOutcome.NOT_FOUND)
        self.assertEqual(hidden.items, ())

    def test_read_approved_source_is_exact_scope_and_audited_with_purpose(self):
        self.add_approved_source("SRC-1")
        page = self.service.read_approved_source(
            actor(), "SRC-1", scope=self.scope, purpose="TIA source selection",
            correlation_id="corr-1",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.COMPLETE)
        self.assertEqual(page.items[0].source_id, "SRC-1")
        self.assertEqual(self.audit.events[-1]["purpose"], "TIA source selection")
        self.assertEqual(self.audit.events[-1]["record_type"], "source_read")

    def test_exact_source_policy_verification_returns_fresh_typed_receipt(self):
        self.add_approved_source("SRC-POLICY-1")

        class SourcePolicyVerifier:
            def verify_source_policy(inner, source_locator, **kwargs):
                return SourcePolicyVerificationReceipt(
                    verification_ref="policy-receipt://SRC-POLICY-1/v3",
                    verifier_id="test-source-policy-verifier",
                    source_id=kwargs["source_id"],
                    source_version=kwargs["source_version"],
                    scope=kwargs["scope"],
                    source_locator=source_locator,
                    permitted_use=kwargs["permitted_use"],
                    retrieval_mode=kwargs["retrieval_mode"],
                    purpose=kwargs["purpose"],
                    terms_ref=kwargs["terms_ref"],
                    license_ref=kwargs["license_ref"],
                    access_policy_ref=kwargs["access_policy_ref"],
                    robots_policy_ref=kwargs["robots_policy_ref"],
                    terms_verification=PolicyVerification.VERIFIED,
                    license_verification=PolicyVerification.VERIFIED,
                    access_verification=PolicyVerification.VERIFIED,
                    robots_verification=PolicyVerification.VERIFIED,
                    terms_evidence_ref="terms-evidence-1",
                    license_evidence_ref="license-evidence-1",
                    access_evidence_ref="access-evidence-1",
                    robots_evidence_ref="robots-evidence-1",
                    verified_at=kwargs["now"],
                    expires_at="2027-01-10T10:00:00Z",
                )

        service = ResearchIntelligenceApplicationService(
            context_verifier=self.service.context_verifier,
            authorizer=self.service.authorizer,
            source_policy_verifier=SourcePolicyVerifier(),
            evidence_capture_verifier=None,
            document_storage_verifier=None,
            qualified_reviewer=None,
            finding_verifier=None,
            report_verifier=None,
            approval_verifier=None,
            repository=self.repo,
            audit_sink=self.audit,
            transaction_context=nullcontext,
            permission_refs=self.service.permission_refs,
            clock=lambda: "2026-12-11T10:00:00Z",
            read_cursor_signer=TestCursorSigner(),
        )
        receipt = service.verify_source_policy_for_use(
            actor(), "SRC-POLICY-1", expected_source_version=3,
            scope=self.scope, purpose="tia.intake.payload_mapping.write",
            correlation_id="corr-policy-1",
        )
        self.assertEqual(receipt.source_id, "SRC-POLICY-1")
        self.assertEqual(receipt.source_version, 3)
        self.assertEqual(receipt.purpose, "tia.intake.payload_mapping.write")
        self.assertEqual(receipt.terms_verification, PolicyVerification.VERIFIED)
        self.assertEqual(self.audit.events[-1]["record_type"], "source_read")

    def test_source_policy_verification_fails_closed_without_verifier_or_on_version_drift(self):
        self.add_approved_source("SRC-POLICY-2")
        with self.assertRaisesRegex(ResearchServiceError, "source policy verifier is required"):
            self.service.verify_source_policy_for_use(
                actor(), "SRC-POLICY-2", expected_source_version=3,
                scope=self.scope, purpose="tia.intake.payload_mapping.write",
                correlation_id="corr-policy-missing",
            )

        class SourcePolicyVerifier:
            def verify_source_policy(inner, source_locator, **kwargs):
                return SourcePolicyVerificationReceipt(
                    verification_ref="policy-receipt://wrong-version",
                    verifier_id="test-source-policy-verifier",
                    source_id=kwargs["source_id"],
                    source_version=kwargs["source_version"] + 1,
                    scope=kwargs["scope"],
                    source_locator=source_locator,
                    permitted_use=kwargs["permitted_use"],
                    retrieval_mode=kwargs["retrieval_mode"],
                    purpose=kwargs["purpose"],
                    terms_ref=kwargs["terms_ref"],
                    license_ref=kwargs["license_ref"],
                    access_policy_ref=kwargs["access_policy_ref"],
                    robots_policy_ref=kwargs["robots_policy_ref"],
                    terms_verification=PolicyVerification.VERIFIED,
                    license_verification=PolicyVerification.VERIFIED,
                    access_verification=PolicyVerification.VERIFIED,
                    robots_verification=PolicyVerification.VERIFIED,
                    terms_evidence_ref="terms-evidence-1",
                    license_evidence_ref="license-evidence-1",
                    access_evidence_ref="access-evidence-1",
                    robots_evidence_ref="robots-evidence-1",
                    verified_at=kwargs["now"],
                    expires_at="2027-01-10T10:00:00Z",
                )

        service = ResearchIntelligenceApplicationService(
            context_verifier=self.service.context_verifier,
            authorizer=self.service.authorizer,
            source_policy_verifier=SourcePolicyVerifier(),
            evidence_capture_verifier=None,
            document_storage_verifier=None,
            qualified_reviewer=None,
            finding_verifier=None,
            report_verifier=None,
            approval_verifier=None,
            repository=self.repo,
            audit_sink=self.audit,
            transaction_context=nullcontext,
            permission_refs=self.service.permission_refs,
            clock=lambda: "2026-12-11T10:00:00Z",
            read_cursor_signer=TestCursorSigner(),
        )
        with self.assertRaisesRegex(ResearchServiceError, "unverified, stale, incomplete or mismatched"):
            service.verify_source_policy_for_use(
                actor(), "SRC-POLICY-2", expected_source_version=3,
                scope=self.scope, purpose="tia.intake.payload_mapping.write",
                correlation_id="corr-policy-drift",
            )

    def test_wrong_scope_and_unapproved_source_are_not_found(self):
        self.add_approved_source("SRC-1")
        other = Scope("GRP-1", company_id="COMP-2", business_id="BUS-2")
        wrong_scope = self.service.read_approved_source(
            actor(), "SRC-1", scope=other, purpose="scope test", correlation_id="corr-2",
        )
        self.assertEqual(wrong_scope.outcome, ResearchReadOutcome.NOT_FOUND)
        draft = ResearchSource(
            "SRC-DRAFT", self.scope, "Draft source", ResearchSourceType.NEWS,
            ResearchTrustTier.TIER_3, "https://news.example.invalid", "Lead only",
            "terms://v1", "license://v1", "access://public", "robots://allow",
            "manual", 10, "EMP-CREATOR", "2026-12-01T00:00:00Z",
        )
        self.repo.create("source", draft)
        hidden = self.service.read_approved_source(
            actor(), "SRC-DRAFT", scope=self.scope, purpose="status test", correlation_id="corr-3",
        )
        self.assertEqual(hidden.outcome, ResearchReadOutcome.NOT_FOUND)

    def test_denied_scope_returns_denied_without_records(self):
        self.add_approved_source("SRC-1")
        page = self.service.read_approved_source(
            actor("EMP-DENIED"), "SRC-1", scope=self.scope,
            purpose="denial test", correlation_id="corr-4",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.DENIED)
        self.assertEqual(page.items, ())
        self.assertEqual(self.audit.events[-1]["status"], "denied")

    def test_source_listing_uses_pinned_keyset_pages_and_preserves_approved_only(self):
        for source_id in ("SRC-1", "SRC-2", "SRC-3"):
            self.add_approved_source(source_id)
        draft = ResearchSource(
            "SRC-Z-DRAFT", self.scope, "Draft source", ResearchSourceType.NEWS,
            ResearchTrustTier.TIER_3, "https://news.example.invalid", "Lead only",
            "terms://v1", "license://v1", "access://public", "robots://allow",
            "manual", 10, "EMP-CREATOR", "2026-12-01T00:00:00Z",
        )
        self.repo.create("source", draft)
        first = self.service.list_approved_sources(
            actor(), scope=self.scope, purpose="TIA approved-source enumeration",
            page_size=2, correlation_id="corr-5",
        )
        self.assertEqual(first.outcome, ResearchReadOutcome.INCOMPLETE)
        self.assertEqual([x.source_id for x in first.items], ["SRC-1", "SRC-2"])
        self.assertTrue(first.next_cursor)
        second = self.service.list_approved_sources(
            actor(), scope=self.scope, purpose="TIA approved-source enumeration",
            page_size=2, cursor=first.next_cursor, correlation_id="corr-6",
        )
        self.assertEqual(second.outcome, ResearchReadOutcome.COMPLETE)
        self.assertEqual([x.source_id for x in second.items], ["SRC-3"])
        self.assertIsNone(second.next_cursor)

    def test_cursor_is_invalidated_when_snapshot_changes(self):
        for source_id in ("SRC-1", "SRC-2", "SRC-3"):
            self.add_approved_source(source_id)
        first = self.service.list_approved_sources(
            actor(), scope=self.scope, purpose="snapshot test", page_size=1,
            correlation_id="corr-7",
        )
        self.add_approved_source("SRC-4")
        second = self.service.list_approved_sources(
            actor(), scope=self.scope, purpose="snapshot test", page_size=1,
            cursor=first.next_cursor, correlation_id="corr-8",
        )
        self.assertEqual(second.outcome, ResearchReadOutcome.INCOMPLETE)
        self.assertEqual(second.items, ())
        self.assertIsNone(second.next_cursor)


    def test_cursor_signature_is_verified_before_page_continuation(self):
        for source_id in ("SRC-1", "SRC-2", "SRC-3"):
            self.add_approved_source(source_id)
        first = self.service.list_approved_sources(
            actor(), scope=self.scope, purpose="cursor signature test", page_size=1,
            correlation_id="corr-sign-1",
        )
        token = first.next_cursor
        tampered = token[:-1] + ("A" if token[-1] != "A" else "B")
        with self.assertRaisesRegex(ResearchServiceError, "signature"):
            self.service.list_approved_sources(
                actor(), scope=self.scope, purpose="cursor signature test", page_size=1,
                cursor=tampered, correlation_id="corr-sign-2",
            )


    def test_pagination_without_cursor_signer_never_claims_complete(self):
        self.service.read_cursor_signer = None
        for source_id in ("SRC-1", "SRC-2"):
            self.add_approved_source(source_id)
        page = self.service.list_approved_sources(
            actor(), scope=self.scope, purpose="unsigned cursor test", page_size=1,
            correlation_id="corr-unsigned",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.INCOMPLETE)
        self.assertEqual(len(page.items), 1)
        self.assertIsNone(page.next_cursor)

    def test_active_project_and_project_evidence_reads_are_scoped(self):
        self.add_approved_source("SRC-1")
        self.add_active_project()
        evidence = ResearchEvidence(
            "EVD-1", "PROJ-1", "SRC-1", self.scope,
            "https://registry.example.invalid/entity/1", "Official registry",
            "Company record", "2026-11-01", "2026-12-01T00:00:00Z",
            "object://evidence/1", "a" * 64, "registry-v1",
            "manual_capture", "EMP-CREATOR",
        )
        self.repo.create("evidence", evidence)
        project_page = self.service.read_active_project(
            actor(), "PROJ-1", scope=self.scope, purpose="TIA project linkage",
            correlation_id="corr-9",
        )
        self.assertEqual(project_page.outcome, ResearchReadOutcome.COMPLETE)
        evidence_page = self.service.list_project_evidence(
            actor(), project_id="PROJ-1", scope=self.scope,
            purpose="TIA evidence references", correlation_id="corr-10",
        )
        self.assertEqual(evidence_page.outcome, ResearchReadOutcome.COMPLETE)
        self.assertEqual(evidence_page.items[0].status, ResearchEvidenceStatus.CAPTURED)

    def add_verified_coverage_evidence(self, source_id, evidence_id):
        evidence = ResearchEvidence(
            evidence_id, "PROJ-COVERAGE", source_id, self.scope,
            "https://registry.example.invalid/" + source_id,
            "Official registry", "Coverage evidence", "2026-12-01",
            "2026-12-11T10:00:00Z", "object://d03/" + evidence_id,
            "a" * 64, "registry-v1", "manual", "EMP-CREATOR",
        )
        self.repo.create("evidence", evidence)
        verified = replace(
            evidence, status=ResearchEvidenceStatus.VERIFIED,
            verified_by="EMP-REVIEWER", verified_at="2026-12-12T10:00:00Z",
            version=2,
        )
        self.repo.save("evidence", verified, expected_version=1)
        return verified

    def add_approved_coverage_assertion(
        self, source_id="SRC-COV", assertion_id="COV-1",
        dimension=ResearchCoverageDimension.GEOGRAPHY,
        coverage_disposition=ResearchCoverageDisposition.SUPPORTED,
        freshness_state=ResearchCoverageFreshness.FRESH,
        evidence_id="EVD-COV-1",
    ):
        try:
            source = self.repo.get("source", source_id)
        except ResearchRecordNotFound:
            source = self.add_approved_source(source_id)
        self.add_verified_coverage_evidence(source_id, evidence_id)
        draft = ResearchCoverageAssertion(
            assertion_id=assertion_id, source_id=source_id,
            source_version=source.version, assertion_version=1,
            scope=self.scope, dimension=dimension,
            coverage_disposition=coverage_disposition,
            claim_label="Verified geography coverage",
            evidence_refs=(evidence_id,), freshness_state=freshness_state,
            created_by="EMP-CREATOR", created_at="2026-12-11T10:00:00Z",
            canonical_ref="geo:PE", taxonomy_id="geo", taxonomy_version="1",
        )
        self.repo.create("coverage_assertion", draft)
        reviewed = replace(
            draft, status=ResearchStatus.REVIEWED,
            reviewed_by="EMP-REVIEWER", reviewed_at="2026-12-12T10:00:00Z",
            version=2,
        )
        self.repo.save("coverage_assertion", reviewed, expected_version=1)
        approved = replace(reviewed, status=ResearchStatus.APPROVED, version=3)
        self.repo.save("coverage_assertion", approved, expected_version=2)
        return source, approved

    def test_approved_source_coverage_read_is_exact_version_and_typed_audited(self):
        source, assertion = self.add_approved_coverage_assertion()
        page = self.service.list_approved_source_coverage(
            actor(), scope=self.scope, source_refs=((source.source_id, source.version),),
            purpose="TIA coverage evaluation", correlation_id="corr-coverage-1",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.COMPLETE)
        self.assertEqual(page.items, (assertion,))
        self.assertEqual(len(self.coverage_audit.calls), 1)
        self.assertEqual(self.coverage_audit.calls[0]["outcome"], ResearchReadOutcome.COMPLETE)
        self.assertEqual(self.coverage_audit.calls[0]["scope"], self.scope)
        self.assertEqual(len(self.coverage_audit.calls[0]["query_fingerprint"]), 64)
        self.assertNotIn("purpose", self.coverage_audit.calls[0])

    def test_coverage_read_preserves_denial_and_returns_no_items(self):
        source, _ = self.add_approved_coverage_assertion()
        page = self.service.list_approved_source_coverage(
            actor("EMP-DENIED"), scope=self.scope,
            source_refs=((source.source_id, source.version),),
            purpose="denied coverage read", correlation_id="corr-coverage-2",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.DENIED)
        self.assertEqual(page.items, ())
        self.assertEqual(self.coverage_audit.calls[-1]["outcome"], ResearchReadOutcome.DENIED)

    def test_unconfirmed_coverage_audit_suppresses_complete_page(self):
        source, _ = self.add_approved_coverage_assertion()
        self.coverage_audit.confirmed = False
        page = self.service.list_approved_source_coverage(
            actor(), scope=self.scope,
            source_refs=((source.source_id, source.version),),
            purpose="coverage audit outage", correlation_id="corr-coverage-3",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.UNKNOWN)
        self.assertEqual(page.items, ())

    def test_absent_coverage_assertion_is_complete_empty_not_no_match(self):
        source = self.add_approved_source("SRC-EMPTY")
        page = self.service.list_approved_source_coverage(
            actor(), scope=self.scope,
            source_refs=((source.source_id, source.version),),
            purpose="empty coverage", correlation_id="corr-coverage-4",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.COMPLETE)
        self.assertEqual(page.items, ())

    def test_coverage_read_rejects_stale_source_version(self):
        source, _ = self.add_approved_coverage_assertion()
        page = self.service.list_approved_source_coverage(
            actor(), scope=self.scope,
            source_refs=((source.source_id, source.version + 1),),
            purpose="stale source version", correlation_id="corr-coverage-5",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.NOT_FOUND)
        self.assertEqual(page.items, ())

    def test_coverage_assertion_requires_verified_same_source_evidence(self):
        source = self.add_approved_source("SRC-BAD-EVIDENCE")
        captured = ResearchEvidence(
            "EVD-CAPTURED", "PROJ-COVERAGE", source.source_id, self.scope,
            "https://registry.example.invalid/source", "Registry", "Captured only",
            "2026-12-01", "2026-12-11T10:00:00Z", "object://d03/captured",
            "b" * 64, "registry-v1", "manual", "EMP-CREATOR",
        )
        self.repo.create("evidence", captured)
        assertion = ResearchCoverageAssertion(
            assertion_id="COV-CAPTURED", source_id=source.source_id,
            source_version=source.version, assertion_version=1, scope=self.scope,
            dimension=ResearchCoverageDimension.PRODUCT,
            coverage_disposition=ResearchCoverageDisposition.SUPPORTED,
            claim_label="Captured evidence is not verified",
            evidence_refs=("EVD-CAPTURED",),
            freshness_state=ResearchCoverageFreshness.FRESH,
            created_by="EMP-CREATOR", created_at="2026-12-11T10:00:00Z",
        )
        with self.assertRaises(ResearchRecordConflict):
            self.repo.create("coverage_assertion", assertion)

    def test_coverage_assertion_does_not_require_an_independent_reviewer(self):
        assertion = ResearchCoverageAssertion(
            assertion_id="COV-SELF", source_id="SRC-1", source_version=1,
            assertion_version=1, scope=self.scope,
            dimension=ResearchCoverageDimension.PRODUCT,
            coverage_disposition=ResearchCoverageDisposition.SUPPORTED,
            claim_label="Functionally assessed", evidence_refs=("EVD-1",),
            freshness_state=ResearchCoverageFreshness.FRESH,
            created_by="EMP-1", created_at="2026-12-11T10:00:00Z",
            status=ResearchStatus.APPROVED, reviewed_by="EMP-1",
            reviewed_at="2026-12-12T10:00:00Z",
        )
        self.assertEqual("EMP-1", assertion.reviewed_by)

    def test_typed_coverage_audit_sink_requires_exact_committed_receipt(self):
        foundation = FoundationAppendFake()
        sink = ResearchCoverageAuditSink(
            foundation, clock=lambda: "2026-12-13T10:00:00Z",
        )
        confirmed = sink.record_coverage_read(
            trusted=actor(), scope=self.scope, query_fingerprint="a" * 64,
            outcome=ResearchReadOutcome.COMPLETE, correlation_id="corr-typed-1",
        )
        self.assertTrue(confirmed)
        event = foundation.events[0]
        self.assertEqual(event.action, "research.source.coverage.read")
        self.assertEqual(event.resource_type, "research_source_coverage_collection")
        self.assertEqual(event.resource_id, "a" * 64)
        self.assertEqual(event.scope_key, "business:BUS-1")
        self.assertEqual(event.reason, "")

        uncommitted = ResearchCoverageAuditSink(
            FoundationAppendFake(status=AuditAppendStatus.UNKNOWN),
            clock=lambda: "2026-12-13T10:00:00Z",
        )
        self.assertFalse(uncommitted.record_coverage_read(
            trusted=actor(), scope=self.scope, query_fingerprint="b" * 64,
            outcome=ResearchReadOutcome.COMPLETE, correlation_id="corr-typed-2",
        ))

        mismatched = ResearchCoverageAuditSink(
            FoundationAppendFake(wrong_fingerprint=True),
            clock=lambda: "2026-12-13T10:00:00Z",
        )
        self.assertFalse(mismatched.record_coverage_read(
            trusted=actor(), scope=self.scope, query_fingerprint="c" * 64,
            outcome=ResearchReadOutcome.COMPLETE, correlation_id="corr-typed-3",
        ))
        invalid_fingerprint_repo = FoundationAppendFake()
        invalid_fingerprint_sink = ResearchCoverageAuditSink(
            invalid_fingerprint_repo, clock=lambda: "2026-12-13T10:00:00Z",
        )
        self.assertFalse(invalid_fingerprint_sink.record_coverage_read(
            trusted=actor(), scope=self.scope, query_fingerprint="not-a-fingerprint",
            outcome=ResearchReadOutcome.COMPLETE, correlation_id="corr-typed-4",
        ))
        self.assertEqual(invalid_fingerprint_repo.events, [])

    def test_coverage_read_uses_pinned_keyset_cursor(self):
        source, first = self.add_approved_coverage_assertion()
        _, second = self.add_approved_coverage_assertion(
            source_id=source.source_id, assertion_id="COV-2",
            dimension=ResearchCoverageDimension.PRODUCT, evidence_id="EVD-COV-2",
        )
        page_one = self.service.list_approved_source_coverage(
            actor(), scope=self.scope,
            source_refs=((source.source_id, source.version),),
            purpose="coverage page one", correlation_id="corr-coverage-page-1",
            page_size=1,
        )
        self.assertEqual(page_one.outcome, ResearchReadOutcome.INCOMPLETE)
        self.assertEqual(page_one.items, (first,))
        self.assertTrue(page_one.next_cursor)
        page_two = self.service.list_approved_source_coverage(
            actor(), scope=self.scope,
            source_refs=((source.source_id, source.version),),
            purpose="coverage page two", correlation_id="corr-coverage-page-2",
            page_size=1, cursor=page_one.next_cursor,
        )
        self.assertEqual(page_two.outcome, ResearchReadOutcome.COMPLETE)
        self.assertEqual(page_two.items, (second,))

    def test_invalid_coverage_cursor_is_audited_as_incomplete_without_items(self):
        source, _ = self.add_approved_coverage_assertion()
        page = self.service.list_approved_source_coverage(
            actor(), scope=self.scope,
            source_refs=((source.source_id, source.version),),
            purpose="invalid coverage cursor", correlation_id="corr-coverage-cursor",
            cursor="tampered",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.INCOMPLETE)
        self.assertEqual(page.items, ())
        self.assertEqual(self.coverage_audit.calls[-1]["outcome"], ResearchReadOutcome.INCOMPLETE)

    def test_missing_typed_coverage_sink_suppresses_complete_items(self):
        source, _ = self.add_approved_coverage_assertion()
        self.service.coverage_audit_sink = None
        page = self.service.list_approved_source_coverage(
            actor(), scope=self.scope,
            source_refs=((source.source_id, source.version),),
            purpose="missing typed audit sink", correlation_id="corr-coverage-no-sink",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.UNKNOWN)
        self.assertEqual(page.items, ())

    def test_read_purpose_is_mandatory(self):
        with self.assertRaisesRegex(ValueError, "purpose"):
            self.service.read_approved_source(
                actor(), "missing", scope=self.scope, purpose=" ",
                correlation_id="corr-11",
            )


if __name__ == "__main__":
    unittest.main()
