"""Real D03 application-service integration for TIA evidence capture."""
import hashlib
import unittest

from dataclasses import replace
from decimal import Decimal

from group_foundation.models import Scope
from group_operating_systems.research.models import (
    ResearchEvidenceStatus, ResearchProject, ResearchSource, ResearchSourceType,
    ResearchTrustTier, ResearchStatus,
)
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, SourceRetrievalAuthorizationGrant,
)
from group_operating_systems.research.service import ResearchServiceError
from tia.discovery.source_evidence_acquisition import (
    EvidenceAcquisitionDisposition, SourceEvidenceAcquisitionPlan,
)
from tia.discovery.source_fetch_validation import (
    SourceFetchObservation, validate_source_fetch_observation,
)
from tia.discovery.d03_evidence_capture import (
    D03EvidenceCaptureMappingError, capture_d03_research_evidence_candidate,
)

from test_research_intelligence_workflows import (
    ResearchIntelligenceAcceptanceTests, _actor, _Approval, _Qualified,
)


class _AutomatedSourcePolicy:
    """Synthetic test verifier; exercises D03 receipt binding, not real policy authority."""

    def verify_source_policy(
        self, locator, *, source_id, source_version, scope, permitted_use,
        retrieval_mode, purpose, terms_ref, license_ref, access_policy_ref,
        robots_policy_ref, now,
    ):
        from group_operating_systems.research.retrieval_policy import (
            PolicyVerification, SourcePolicyVerificationReceipt,
        )
        status = PolicyVerification.VERIFIED
        return SourcePolicyVerificationReceipt(
            verification_ref="policy-verification:" + source_id,
            verifier_id="synthetic-integration-policy-verifier",
            source_id=source_id, source_version=source_version, scope=scope,
            source_locator=locator, permitted_use=permitted_use,
            retrieval_mode=retrieval_mode, purpose=purpose,
            terms_ref=terms_ref, license_ref=license_ref,
            access_policy_ref=access_policy_ref, robots_policy_ref=robots_policy_ref,
            terms_verification=status, license_verification=status,
            access_verification=status, robots_verification=status,
            terms_evidence_ref="evidence://terms",
            license_evidence_ref="evidence://license",
            access_evidence_ref="evidence://access",
            robots_evidence_ref="evidence://robots",
            verified_at=now, expires_at="2027-01-20T10:00:00Z",
        )


class _AutomatedCaptureVerifier:
    def verify_capture(self, url, *, source, project, published_at, retrieved_at,
                       content_hash, extraction_method):
        return (
            url.startswith(source.source_locator.rstrip("/") + "/")
            and project.status is ResearchStatus.ACTIVE
            and len(content_hash) == 64
            and extraction_method == "bounded_http_html_v1"
        )


class TIAEvidenceCaptureD03IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = ResearchIntelligenceAcceptanceTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)
        self.service = self.fixture.service
        self.scope = self.fixture.scope
        self.service.source_policy_verifier = _AutomatedSourcePolicy()
        self.service.evidence_capture_verifier = _AutomatedCaptureVerifier()
        self.service.retrieval_grant_permission_refs = {
            "create": "permission:retrieval_grant.create",
            "read": "permission:retrieval_grant.read",
            "revoke": "permission:retrieval_grant.revoke",
        }
        self.service.qualified_reviewer = _Qualified()
        self.service.approval_verifier = _Approval()

        source = ResearchSource(
            source_id="SRC-TIA-CAPTURE", scope=self.scope,
            name="Official automated registry",
            source_type=ResearchSourceType.OFFICIAL_REGISTRY,
            trust_tier=ResearchTrustTier.TIER_1,
            source_locator="https://registry.example.invalid/companies",
            permitted_use="Public company research",
            terms_ref="terms://registry-v1", license_ref="license://public-v1",
            access_policy_ref="access://public", robots_policy_ref="robots://allow",
            retrieval_mode="automated_http_v1", rate_limit_per_minute=10,
            created_by="EMP-RESEARCHER", created_at="2026-11-28T09:00:00Z",
        )
        project = ResearchProject(
            project_id="PROJ-TIA-CAPTURE", scope=self.scope,
            title="TIA source evidence capture integration",
            research_question="Does the exact approved source support this record?",
            decision_context="Evidence capture adapter acceptance",
            market="Fresh produce", geography="Egypt",
            period_start="2026-01-01", period_end="2026-12-31",
            methodology="Bounded authorized HTTP evidence capture",
            source_ids=(source.source_id,), created_by="EMP-RESEARCHER",
            created_at="2026-11-28T09:20:00Z",
        )
        self.service.create_source_draft(
            _actor("EMP-RESEARCHER", "p-research"), source,
            correlation_id="tia-capture-source-create",
        )
        self.service.review_source(
            _actor("EMP-REVIEWER", "p-reviewer"), source.source_id,
            correlation_id="tia-capture-source-review",
        )
        self.service.approve_source(
            _actor("EMP-OWNER", "p-owner"), source.source_id,
            approval_ref="APR-OWNER-" + source.source_id,
            correlation_id="tia-capture-source-approve",
        )
        self.service.create_project(
            _actor("EMP-RESEARCHER", "p-research"), project,
            correlation_id="tia-capture-project-create",
        )
        self.service.activate_project(
            _actor("EMP-OWNER", "p-owner"), project.project_id,
            approval_ref="APR-OWNER-" + project.project_id,
            correlation_id="tia-capture-project-activate",
        )
        source = self.service.repository.get("source", source.source_id)
        project = self.service.repository.get("project", project.project_id)
        grant = SourceRetrievalAuthorizationGrant(
            grant_id="GRANT-TIA-CAPTURE", source_id=source.source_id,
            source_version=source.version, scope=self.scope,
            origin="https://registry.example.invalid", path_prefix="/companies",
            purpose="TIA supplier verification",
            permitted_use=source.permitted_use,
            terms_verification=PolicyVerification.VERIFIED,
            license_verification=PolicyVerification.VERIFIED,
            access_verification=PolicyVerification.VERIFIED,
            robots_verification=PolicyVerification.VERIFIED,
            terms_ref=source.terms_ref, license_ref=source.license_ref,
            access_policy_ref=source.access_policy_ref,
            robots_policy_ref=source.robots_policy_ref,
            approval_ref="APR-OWNER-GRANT-TIA-CAPTURE",
            approved_by="EMP-REVIEWER",
            approved_at="2026-11-28T09:30:00Z",
            effective_at="2026-11-28T09:30:00Z",
            expires_at="2027-01-20T09:00:00Z",
        )
        self.grant = self.service.create_source_retrieval_grant(
            _actor("EMP-REVIEWER", "p-reviewer"), grant,
            correlation_id="tia-capture-grant-create",
        )
        self.plan = SourceEvidenceAcquisitionPlan(
            plan_id="tia-source-acquisition-test-1", lead_id="lead-1",
            request_id="request-1", request_version=1, plan_digest="digest-1",
            project_id=project.project_id, project_version=project.version,
            source_id=source.source_id, source_version=source.version,
            grant_id=self.grant.grant_id,
            policy_verification_ref=self.grant.policy_verification_ref,
            scope=self.scope,
            target_url="https://registry.example.invalid/companies/123",
            purpose="TIA supplier verification", max_response_bytes=100_000,
            disposition=EvidenceAcquisitionDisposition.READY_FOR_SEPARATELY_AUTHORIZED_FETCH,
            reason_code="EXACT_SOURCE_PROJECT_GRANT_AND_TARGET_BOUND",
        )
        self.body = b"<html><title>Registry company record</title></html>"
        self.candidate = validate_source_fetch_observation(
            self.plan,
            SourceFetchObservation(
                requested_url=self.plan.target_url, final_url=self.plan.target_url,
                redirect_urls=(), http_status=200, content_type="text/html",
                declared_content_length=len(self.body), body=self.body,
                retrieved_at="2026-11-28T12:00:00Z",
                extraction_method="bounded_http_html_v1",
            ),
        )

    def test_real_d03_service_persists_only_captured_evidence_and_audits(self):
        result = capture_d03_research_evidence_candidate(
            self.service, _actor("EMP-RESEARCHER", "p-research"),
            self.candidate, evidence_id="EVD-TIA-CAPTURE",
            publisher="Official registry", title="Registry company record",
            published_at="2026-11-27",
            document_ref="object://verified/evidence/tia-capture",
            prepared_by="EMP-RESEARCHER",
            correlation_id="tia-capture-success",
        )
        persisted = self.service.repository.get("evidence", result.evidence_id)
        self.assertEqual(result, persisted)
        self.assertEqual(result.status, ResearchEvidenceStatus.CAPTURED)
        self.assertIsNone(result.verified_by)
        self.assertEqual(result.content_hash, hashlib.sha256(self.body).hexdigest())
        actions = [event.get("action") for event in self.fixture.audit.events]
        self.assertIn("research.source.retrieval_grant.read", actions)
        self.assertIn("evidence.captured", actions)
        self.assertEqual(self.fixture.audit.events[-1]["correlation_id"], "tia-capture-success")

    def test_real_d03_service_rejects_revoked_grant_before_capture(self):
        self.service.revoke_source_retrieval_grant(
            _actor("EMP-REVIEWER", "p-reviewer"), self.grant.grant_id,
            scope=self.scope, correlation_id="tia-capture-revoke",
        )
        with self.assertRaises(D03EvidenceCaptureMappingError):
            capture_d03_research_evidence_candidate(
                self.service, _actor("EMP-RESEARCHER", "p-research"),
                self.candidate, evidence_id="EVD-TIA-REVOKED",
                publisher="Official registry", title="Registry company record",
                published_at="2026-11-27",
                document_ref="object://verified/evidence/tia-revoked",
                prepared_by="EMP-RESEARCHER",
                correlation_id="tia-capture-revoked",
            )
        with self.assertRaises(Exception):
            self.service.repository.get("evidence", "EVD-TIA-REVOKED")

    def test_real_d03_service_rejects_preparer_identity_mismatch(self):
        with self.assertRaises(ResearchServiceError):
            capture_d03_research_evidence_candidate(
                self.service, _actor("EMP-RESEARCHER", "p-research"),
                self.candidate, evidence_id="EVD-TIA-WRONG-ACTOR",
                publisher="Official registry", title="Registry company record",
                published_at="2026-11-27",
                document_ref="object://verified/evidence/tia-wrong-actor",
                prepared_by="EMP-OTHER",
                correlation_id="tia-capture-wrong-actor",
            )
        with self.assertRaises(Exception):
            self.service.repository.get("evidence", "EVD-TIA-WRONG-ACTOR")


if __name__ == "__main__":
    unittest.main()
