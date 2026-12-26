"""Tests for mapping fetch candidates into D03 CAPTURED evidence records."""
import unittest

from group_foundation.models import Scope
from group_operating_systems.research.models import ResearchEvidenceStatus
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, SourceRetrievalAuthorizationGrant,
)
from tia.discovery.source_fetch_validation import EvidenceCaptureCandidate
from tia.discovery.d03_evidence_capture import (
    D03EvidenceCaptureMappingError, build_d03_research_evidence_capture_record,
    capture_d03_research_evidence_candidate,
)


def candidate():
    return EvidenceCaptureCandidate(
        plan_id="plan-1", lead_id="lead-1", request_id="request-1",
        project_id="project-1", project_version=2, source_id="source-1",
        source_version=3,
        scope=Scope("group-1", company_id="company-1", business_id="business-1"),
        grant_id="grant-1", policy_verification_ref="policy-1", purpose="public supplier research",
        source_url="https://registry.example/companies/123",
        retrieved_at="2026-12-26T12:00:00+00:00",
        content_type="text/html", content_length=11,
        content_hash="sha256:" + "a" * 64, extraction_method="bounded_http_html_v1",
        redirect_count=0,
    )



def grant(**changes):
    values = dict(
        grant_id="grant-1", source_id="source-1", source_version=3,
        scope=candidate().scope, origin="https://registry.example",
        path_prefix="/companies/123", purpose="public supplier research",
        permitted_use="public supplier research",
        terms_verification=PolicyVerification.VERIFIED,
        license_verification=PolicyVerification.VERIFIED,
        access_verification=PolicyVerification.VERIFIED,
        robots_verification=PolicyVerification.VERIFIED,
        terms_ref="terms-1", license_ref="license-1",
        access_policy_ref="access-1", robots_policy_ref="robots-1",
        approval_ref="owner-approval-1", approved_by="owner",
        approved_at="2026-12-01T00:00:00Z",
        effective_at="2026-12-01T00:00:00Z",
        expires_at="2027-01-01T00:00:00Z",
        policy_verification_ref="policy-1",
    )
    values.update(changes)
    return SourceRetrievalAuthorizationGrant(**values)


def build(**changes):
    values = dict(
        candidate=candidate(), evidence_id="evidence-1",
        publisher="Official registry", title="Company record",
        published_at="2026-12-20",
        document_ref="object://d03/evidence/1", prepared_by="employee-1",
    )
    values.update(changes)
    return build_d03_research_evidence_capture_record(**values)


class D03EvidenceCaptureMappingTests(unittest.TestCase):
    def test_maps_exact_candidate_to_captured_d03_record(self):
        record = build()
        self.assertEqual(record.evidence_id, "evidence-1")
        self.assertEqual(record.project_id, "project-1")
        self.assertEqual(record.source_id, "source-1")
        self.assertEqual(record.source_version, "3")
        self.assertEqual(record.scope, candidate().scope)
        self.assertEqual(record.content_hash, "a" * 64)
        self.assertEqual(record.status, ResearchEvidenceStatus.CAPTURED)
        self.assertIsNone(record.verified_by)

    def test_requires_storage_reference_but_does_not_claim_storage_verified(self):
        record = build()
        self.assertEqual(record.document_ref, "object://d03/evidence/1")
        # Storage existence/integrity remains a D03 capture-service responsibility.


    def test_capture_adapter_calls_only_canonical_d03_service(self):
        class CaptureService:
            def __init__(self, retrieval_grant):
                self.calls = []
                self.retrieval_grant = retrieval_grant

            def clock(self):
                return "2026-12-26T12:30:00Z"

            def read_source_retrieval_grant(self, context, grant_id, **kwargs):
                self.read_call = (context, grant_id, kwargs)
                return self.retrieval_grant

            def capture_evidence(self, context, record, *, correlation_id):
                self.calls.append((context, record, correlation_id))
                return record

        service = CaptureService(grant())
        context = object()
        result = capture_d03_research_evidence_candidate(
            service, context, candidate(),
            evidence_id="evidence-2", publisher="Official registry",
            title="Company record", published_at="2026-12-20",
            document_ref="foundation-evidence://business/123",
            prepared_by="employee-1", correlation_id="corr-1",
        )
        self.assertEqual(result.status, ResearchEvidenceStatus.CAPTURED)
        self.assertEqual(len(service.calls), 1)
        self.assertEqual(service.read_call[1], "grant-1")
        self.assertEqual(service.read_call[2]["source_id"], "source-1")
        self.assertEqual(service.read_call[2]["source_version"], 3)
        self.assertEqual(service.read_call[2]["scope"], candidate().scope)
        self.assertEqual(service.read_call[2]["purpose"], "public supplier research")
        self.assertEqual(service.read_call[2]["correlation_id"], "corr-1")
        self.assertIs(service.calls[0][0], context)
        self.assertEqual(service.calls[0][1].content_hash, "a" * 64)
        self.assertEqual(service.calls[0][2], "corr-1")

    def test_d03_capture_denial_is_not_swallowed(self):
        class DenyingService:
            def clock(self):
                return "2026-12-26T12:30:00Z"

            def read_source_retrieval_grant(self, context, grant_id, **kwargs):
                return grant()

            def capture_evidence(self, context, record, *, correlation_id):
                raise PermissionError("D03 permission denied")

        with self.assertRaisesRegex(PermissionError, "permission denied"):
            capture_d03_research_evidence_candidate(
                DenyingService(), object(), candidate(),
                evidence_id="evidence-3", publisher="Official registry",
                title="Company record", published_at="2026-12-20",
                document_ref="foundation-evidence://business/123",
                prepared_by="employee-1", correlation_id="corr-2",
            )



    def test_capture_rejects_policy_receipt_changed_since_acquisition(self):
        class CaptureService:
            def clock(self):
                return "2026-12-26T12:30:00Z"

            def read_source_retrieval_grant(self, context, grant_id, **kwargs):
                return grant(policy_verification_ref="policy-rotated")

            def capture_evidence(self, context, record, *, correlation_id):
                self.fail("capture must not run when policy receipt changed")

        with self.assertRaisesRegex(D03EvidenceCaptureMappingError, "policy receipt differs"):
            capture_d03_research_evidence_candidate(
                CaptureService(), object(), candidate(),
                evidence_id="evidence-policy", publisher="Official registry",
                title="Company record", published_at="2026-12-20",
                document_ref="foundation-evidence://business/123",
                prepared_by="employee-1", correlation_id="corr-policy",
            )

    def test_capture_rejects_expired_or_revoked_d03_grants(self):
        class CaptureService:
            def __init__(self, retrieval_grant):
                self.retrieval_grant = retrieval_grant

            def clock(self):
                return "2026-12-26T12:30:00Z"

            def read_source_retrieval_grant(self, context, grant_id, **kwargs):
                return self.retrieval_grant

            def capture_evidence(self, context, record, *, correlation_id):
                return record

        for stale_grant in (
            grant(expires_at="2026-12-26T12:00:00Z"),
            grant(revoked=True),
        ):
            with self.subTest(grant=stale_grant), self.assertRaises(D03EvidenceCaptureMappingError):
                capture_d03_research_evidence_candidate(
                    CaptureService(stale_grant), object(), candidate(),
                    evidence_id="evidence-stale", publisher="Official registry",
                    title="Company record", published_at="2026-12-20",
                    document_ref="foundation-evidence://business/123",
                    prepared_by="employee-1", correlation_id="corr-stale",
                )

    def test_missing_identity_metadata_is_rejected(self):
        for field in ("evidence_id", "publisher", "title", "document_ref", "prepared_by"):
            with self.subTest(field=field), self.assertRaises(D03EvidenceCaptureMappingError):
                build(**{field: " "})

    def test_published_at_must_be_date_or_timezone_aware_timestamp(self):
        with self.assertRaisesRegex(D03EvidenceCaptureMappingError, "published_at"):
            build(published_at="2026-12-20T12:00:00")

    def test_invalid_hash_and_missing_policy_provenance_are_rejected(self):
        from dataclasses import replace
        with self.assertRaisesRegex(D03EvidenceCaptureMappingError, "hexadecimal"):
            build(candidate=replace(candidate(), content_hash="z" * 64))
        with self.assertRaisesRegex(D03EvidenceCaptureMappingError, "policy and grant"):
            build(candidate=replace(candidate(), policy_verification_ref=""))

    def test_verified_or_persisted_candidate_cannot_be_remapped(self):
        from dataclasses import replace
        with self.assertRaisesRegex(D03EvidenceCaptureMappingError, "unpersisted"):
            build(candidate=replace(candidate(), evidence_verified=True))


if __name__ == "__main__":
    unittest.main()
