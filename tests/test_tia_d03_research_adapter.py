"""Tests for the TIA adapter over D03's authorized Application Service."""
import unittest
from types import SimpleNamespace

from group_foundation.models import Scope
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, SourcePolicyVerificationReceipt, SourceRetrievalAuthorizationGrant,
)
from group_operating_systems.research.models import (
    ResearchReadOutcome as D03ReadOutcome, ResearchReadPage as D03ReadPage,
    ResearchStatus, ResearchTrustTier, ResearchEvidenceStatus,
    ResearchCoverageDimension, ResearchCoverageDisposition, ResearchCoverageFreshness,
)
from tia.research_integration.d03_adapter import (
    D03ResearchAdapterError, D03ResearchApplicationServiceAdapter,
)
from tia.research_integration.contracts import (
    ResearchReadOutcome, D03EvidenceStatus, ResearchSourceMetadata,
    ResearchProjectReference, ResearchEvidenceReference, ResearchCoverageAssertionReference,
)
from tia.research_integration.source_retrieval_contracts import ApprovedSourceRetrievalMetadata


class FakeD03ApplicationService:
    def __init__(self, scope):
        self.scope = scope
        self.calls = []

    def _page(self, items, *, outcome=D03ReadOutcome.COMPLETE):
        return D03ReadPage(
            outcome, self.scope, "query-fingerprint", "snapshot-1",
            "record_id ASC", True, None, tuple(items),
        )

    def list_approved_sources(self, context, **kwargs):
        self.calls.append(("sources", context, kwargs))
        source = SimpleNamespace(
            source_id="SRC-1", version=3, status=ResearchStatus.APPROVED,
            scope=self.scope, trust_tier=ResearchTrustTier.TIER_1,
            permitted_use="public research",
            source_locator="https://registry.example/public",
            retrieval_mode="manual",
            rate_limit_per_minute=10,
            terms_ref="terms://registry/v1",
            license_ref="license://registry/v1",
            access_policy_ref="access://registry/v1",
            robots_policy_ref="robots://registry/v1",
            reviewed_by="reviewer-1",
            reviewed_at="2026-12-10T10:00:00Z",
owner_approval_ref="approval-1",
        )
        return self._page((source,))

    def read_approved_source(self, context, source_id, **kwargs):
        self.calls.append(("source-detail", context, source_id, kwargs))
        source = SimpleNamespace(
            source_id=source_id, version=3, status=ResearchStatus.APPROVED,
            scope=self.scope, trust_tier=ResearchTrustTier.TIER_1,
            permitted_use="public research",
            source_locator="https://registry.example/public",
            retrieval_mode="manual", rate_limit_per_minute=10,
            terms_ref="terms://registry/v1", license_ref="license://registry/v1",
            access_policy_ref="access://registry/v1", robots_policy_ref="robots://registry/v1",
            reviewed_by="reviewer-1", reviewed_at="2026-12-10T10:00:00Z",
            owner_approval_ref="approval-1",
        )
        return self._page((source,))


    def verify_source_policy_for_use(self, context, source_id, **kwargs):
        self.calls.append(("source-policy", context, source_id, kwargs))
        return SourcePolicyVerificationReceipt(
            verification_ref="policy-verification://SRC-1/v3",
            verifier_id="source-policy-verifier-1",
            source_id=source_id,
            source_version=3,
            scope=kwargs["scope"],
            source_locator="https://registry.example/public",
            permitted_use="public research",
            retrieval_mode="manual",
            purpose=kwargs["purpose"],
            terms_ref="terms://registry/v1",
            license_ref="license://registry/v1",
            access_policy_ref="access://registry/v1",
            robots_policy_ref="robots://registry/v1",
            terms_verification=PolicyVerification.VERIFIED,
            license_verification=PolicyVerification.VERIFIED,
            access_verification=PolicyVerification.VERIFIED,
            robots_verification=PolicyVerification.VERIFIED,
            terms_evidence_refs=("terms-evidence-1",),
            license_evidence_refs=("license-evidence-1",),
            access_evidence_refs=("access-evidence-1",),
            robots_evidence_refs=("robots-evidence-1",),
            verified_at="2026-12-20T10:00:00Z",
            expires_at="2027-01-10T10:00:00Z",
        )

    def read_source_retrieval_grant(self, context, grant_id, **kwargs):
        self.calls.append(("retrieval-grant", context, grant_id, kwargs))
        return SourceRetrievalAuthorizationGrant(
            grant_id=grant_id, source_id=kwargs["source_id"],
            source_version=kwargs["source_version"], scope=kwargs["scope"],
            origin="https://registry.example", path_prefix="/public",
            purpose="TIA supplier verification", permitted_use="public research",
            terms_verification=PolicyVerification.VERIFIED,
            license_verification=PolicyVerification.VERIFIED,
            access_verification=PolicyVerification.VERIFIED,
            robots_verification=PolicyVerification.VERIFIED,
            policy_verification_ref="policy-verification://synthetic",
            terms_ref="terms://registry/v1", license_ref="license://registry/v1",
            access_policy_ref="access://registry/v1", robots_policy_ref="robots://registry/v1",
            approval_ref="approval-grant", approved_by="owner-1",
            approved_at="2026-12-10T10:00:00Z",
            effective_at="2026-12-10T10:00:00Z",
            expires_at="2027-01-10T10:00:00Z",
        )

    def list_approved_source_coverage(self, context, **kwargs):
        self.calls.append(("coverage", context, kwargs))
        assertion = SimpleNamespace(
            assertion_id="COV-1", source_id="SRC-1", source_version=3,
            assertion_version=1, scope=self.scope,
            dimension=ResearchCoverageDimension.GEOGRAPHY,
            coverage_disposition=ResearchCoverageDisposition.SUPPORTED,
            claim_label="Verified geography coverage", evidence_refs=("EVD-1",),
            freshness_state=ResearchCoverageFreshness.UNKNOWN,
            status=ResearchStatus.APPROVED, version=3,
            canonical_ref=None, taxonomy_id=None, taxonomy_version=None,
            coverage_period_start=None, coverage_period_end=None, limitations="",
        )
        return self._page((assertion,))

    def read_active_project(self, context, project_id, **kwargs):
        self.calls.append(("project", context, project_id, kwargs))
        project = SimpleNamespace(
            project_id=project_id, version=2, status=ResearchStatus.ACTIVE,
            scope=self.scope,
        )
        return self._page((project,))

    def list_project_evidence(self, context, **kwargs):
        self.calls.append(("evidence", context, kwargs))
        evidence = SimpleNamespace(
            evidence_id="EVD-1", project_id="PROJ-1", source_id="SRC-1",
            version=1, status=ResearchEvidenceStatus.CAPTURED, scope=self.scope,
            source_url="https://registry.example/source", document_ref="object://d03/evidence/1",
            content_hash="a" * 64, source_version="registry-v1", publisher="Registry",
            title="Company record", published_at="2026-12-01",
            retrieved_at="2026-12-11T10:00:00Z",
        )
        return self._page((evidence,))


class D03ResearchAdapterTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")
        self.service = FakeD03ApplicationService(self.scope)
        self.adapter = D03ResearchApplicationServiceAdapter(self.service)
        self.context = object()

    def test_approved_sources_are_mapped_without_inventing_coverage(self):
        page = self.adapter.list_approved_sources(
            self.context, scope=self.scope, purpose="TIA source selection",
            correlation_id="corr-1", page_size=25,
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.COMPLETE)
        self.assertIsInstance(page.items[0], ResearchSourceMetadata)
        self.assertEqual(page.items[0].source_id, "SRC-1")
        self.assertEqual(page.items[0].coverage, {})
        self.assertEqual(page.items[0].status, "approved")
        self.assertEqual(self.service.calls[-1][2]["purpose"], "TIA source selection")

    def test_exact_approved_source_read_preserves_retrieval_policy_without_authorizing_fetch(self):
        page = self.adapter.read_approved_source(
            self.context, scope=self.scope, source_id="SRC-1", expected_source_version=3,
            purpose="TIA exact source policy evaluation", correlation_id="corr-source-1",
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.COMPLETE)
        source = page.items[0]
        self.assertIsInstance(source, ApprovedSourceRetrievalMetadata)
        self.assertEqual(source.source_id, "SRC-1")
        self.assertEqual(source.source_version, 3)
        self.assertEqual(source.source_locator, "https://registry.example/public")
        self.assertEqual(source.retrieval_mode, "manual")
        self.assertEqual(source.rate_limit_per_minute, 10)
        self.assertEqual(source.terms_ref, "terms://registry/v1")
        self.assertEqual(source.owner_approval_ref, "approval-1")
        self.assertEqual(self.service.calls[-1][0], "source-detail")
        self.assertEqual(self.service.calls[-1][2], "SRC-1")

    def test_exact_source_read_rejects_a_different_source_identity(self):
        class WrongSourceService(FakeD03ApplicationService):
            def read_approved_source(inner, context, source_id, **kwargs):
                page = super(WrongSourceService, inner).read_approved_source(context, source_id, **kwargs)
                source = SimpleNamespace(**vars(page.items[0]))
                source.source_id = "SRC-OTHER"
                return inner._page((source,))
        adapter = D03ResearchApplicationServiceAdapter(WrongSourceService(self.scope))
        with self.assertRaisesRegex(D03ResearchAdapterError, "requested source"):
            adapter.read_approved_source(
                self.context, scope=self.scope, source_id="SRC-1", expected_source_version=3,
                purpose="source identity binding test", correlation_id="corr-source-binding",
            )

    def test_exact_source_read_rejects_complete_empty_result(self):
        class EmptySourceService(FakeD03ApplicationService):
            def read_approved_source(inner, context, source_id, **kwargs):
                return inner._page(())
        adapter = D03ResearchApplicationServiceAdapter(EmptySourceService(self.scope))
        with self.assertRaisesRegex(D03ResearchAdapterError, "exactly one source record"):
            adapter.read_approved_source(
                self.context, scope=self.scope, source_id="SRC-1",
                expected_source_version=3, purpose="empty exact source test",
                correlation_id="corr-source-empty",
            )

    def test_exact_source_read_rejects_a_changed_source_version(self):
        class ChangedVersionService(FakeD03ApplicationService):
            def read_approved_source(inner, context, source_id, **kwargs):
                page = super(ChangedVersionService, inner).read_approved_source(context, source_id, **kwargs)
                source = SimpleNamespace(**vars(page.items[0]))
                source.version = 4
                return inner._page((source,))
        adapter = D03ResearchApplicationServiceAdapter(ChangedVersionService(self.scope))
        with self.assertRaisesRegex(D03ResearchAdapterError, "version does not match"):
            adapter.read_approved_source(
                self.context, scope=self.scope, source_id="SRC-1",
                expected_source_version=3, purpose="source version pin test",
                correlation_id="corr-source-version",
            )

    def test_exact_source_read_rejects_missing_policy_metadata(self):
        class MissingPolicyService(FakeD03ApplicationService):
            def read_approved_source(inner, context, source_id, **kwargs):
                page = super(MissingPolicyService, inner).read_approved_source(context, source_id, **kwargs)
                source = SimpleNamespace(**vars(page.items[0]))
                del source.robots_policy_ref
                return inner._page((source,))
        adapter = D03ResearchApplicationServiceAdapter(MissingPolicyService(self.scope))
        with self.assertRaisesRegex(D03ResearchAdapterError, "missing required retrieval-policy"):
            adapter.read_approved_source(
                self.context, scope=self.scope, source_id="SRC-1", expected_source_version=3,
                purpose="source policy completeness test", correlation_id="corr-source-policy",
            )


    def test_exact_source_policy_verification_returns_typed_receipt_for_exact_source_use(self):
        receipt = self.adapter.verify_source_policy_for_use(
            self.context,
            scope=self.scope,
            source_id="SRC-1",
            expected_source_version=3,
            purpose="tia.intake.payload_mapping.write",
            correlation_id="corr-policy-1",
        )
        self.assertEqual(receipt.source_id, "SRC-1")
        self.assertEqual(receipt.source_version, 3)
        self.assertEqual(receipt.scope, self.scope)
        self.assertEqual(receipt.purpose, "tia.intake.payload_mapping.write")
        self.assertEqual(receipt.terms_verification, "verified")
        self.assertEqual(receipt.robots_evidence_ref, "robots-evidence-1")
        self.assertEqual(self.service.calls[-1][0], "source-policy")

    def test_source_policy_adapter_rejects_receipt_for_different_source_version(self):
        class WrongPolicyService(FakeD03ApplicationService):
            def verify_source_policy_for_use(inner, context, source_id, **kwargs):
                receipt = super(WrongPolicyService, inner).verify_source_policy_for_use(
                    context, source_id, **kwargs,
                )
                from dataclasses import replace
                return replace(receipt, source_version=4)
        adapter = D03ResearchApplicationServiceAdapter(WrongPolicyService(self.scope))
        with self.assertRaisesRegex(D03ResearchAdapterError, "exact requested source use"):
            adapter.verify_source_policy_for_use(
                self.context,
                scope=self.scope,
                source_id="SRC-1",
                expected_source_version=3,
                purpose="tia.intake.payload_mapping.write",
                correlation_id="corr-policy-version-drift",
            )

    def test_exact_persisted_retrieval_grant_is_read_through_d03(self):
        grant = self.adapter.read_source_retrieval_grant(
            self.context, grant_id="GRANT-1", source_id="SRC-1",
            source_version=3, scope=self.scope,
            purpose="TIA supplier verification", correlation_id="corr-grant-1",
        )
        self.assertIsInstance(grant, SourceRetrievalAuthorizationGrant)
        self.assertEqual(grant.grant_id, "GRANT-1")
        self.assertEqual(grant.source_id, "SRC-1")
        self.assertEqual(grant.scope, self.scope)
        self.assertEqual(self.service.calls[-1][0], "retrieval-grant")

    def test_retrieval_grant_adapter_rejects_scope_or_identity_drift(self):
        class WrongGrantService(FakeD03ApplicationService):
            def read_source_retrieval_grant(inner, context, grant_id, **kwargs):
                grant = super(WrongGrantService, inner).read_source_retrieval_grant(
                    context, grant_id, **kwargs,
                )
                from dataclasses import replace
                return replace(grant, source_id="SRC-OTHER")
        adapter = D03ResearchApplicationServiceAdapter(WrongGrantService(self.scope))
        with self.assertRaisesRegex(D03ResearchAdapterError, "exact requested identity"):
            adapter.read_source_retrieval_grant(
                self.context, grant_id="GRANT-1", source_id="SRC-1",
                source_version=3, scope=self.scope, purpose="grant drift",
                correlation_id="corr-grant-drift",
            )

    def test_approved_source_coverage_is_mapped_as_typed_read_reference(self):
        page = self.adapter.list_approved_source_coverage(
            self.context, scope=self.scope, source_refs=(("SRC-1", 3),),
            purpose="TIA coverage evaluation", correlation_id="corr-coverage",
            page_size=25,
        )
        self.assertEqual(page.outcome, ResearchReadOutcome.COMPLETE)
        self.assertIsInstance(page.items[0], ResearchCoverageAssertionReference)
        self.assertEqual(page.items[0].assertion_id, "COV-1")
        self.assertEqual(page.items[0].source_version, 3)
        self.assertEqual(page.items[0].coverage_disposition, "supported")
        self.assertEqual(page.items[0].scope, self.scope)
        self.assertEqual(self.service.calls[-1][0], "coverage")
        self.assertEqual(self.service.calls[-1][2]["source_refs"], (("SRC-1", 3),))

    def test_active_project_reference_preserves_exact_version(self):
        page = self.adapter.read_active_project(
            self.context, scope=self.scope, purpose="TIA project link",
            correlation_id="corr-2", project_id="PROJ-1",
        )
        self.assertIsInstance(page.items[0], ResearchProjectReference)
        self.assertEqual(page.items[0].project_version, 2)
        self.assertEqual(page.items[0].scope, self.scope)

    def test_adapter_rejects_a_different_active_project(self):
        class WrongProjectService(FakeD03ApplicationService):
            def read_active_project(inner, context, project_id, **kwargs):
                page = super(WrongProjectService, inner).read_active_project(
                    context, project_id, **kwargs
                )
                project = SimpleNamespace(**vars(page.items[0]))
                project.project_id = "PROJ-OTHER"
                return inner._page((project,))

        adapter = D03ResearchApplicationServiceAdapter(WrongProjectService(self.scope))
        with self.assertRaisesRegex(D03ResearchAdapterError, "requested project"):
            adapter.read_active_project(
                self.context, scope=self.scope, purpose="project binding test",
                correlation_id="corr-project-binding", project_id="PROJ-1",
            )

    def test_evidence_reference_preserves_capture_status_and_integrity(self):
        page = self.adapter.list_project_evidence(
            self.context, scope=self.scope, purpose="TIA evidence lineage",
            correlation_id="corr-3", project_id="PROJ-1",
        )
        self.assertIsInstance(page.items[0], ResearchEvidenceReference)
        self.assertEqual(page.items[0].status, D03EvidenceStatus.CAPTURED)
        self.assertEqual(page.items[0].content_hash, "a" * 64)
        self.assertEqual(page.items[0].document_ref, "object://d03/evidence/1")

    def test_adapter_rejects_coverage_for_unrequested_source_version(self):
        class WrongSourceCoverageService(FakeD03ApplicationService):
            def list_approved_source_coverage(inner, context, **kwargs):
                page = super(WrongSourceCoverageService, inner).list_approved_source_coverage(context, **kwargs)
                assertion = SimpleNamespace(**vars(page.items[0]))
                assertion.source_id = "SRC-OTHER"
                return inner._page((assertion,))
        with self.assertRaisesRegex(D03ResearchAdapterError, "requested source version"):
            D03ResearchApplicationServiceAdapter(WrongSourceCoverageService(self.scope)).list_approved_source_coverage(
                self.context, scope=self.scope, source_refs=(("SRC-1", 3),),
                purpose="coverage binding test", correlation_id="corr-coverage-binding",
            )

    def test_adapter_rejects_evidence_from_another_project(self):
        class WrongProjectEvidenceService(FakeD03ApplicationService):
            def list_project_evidence(inner, context, **kwargs):
                page = super(WrongProjectEvidenceService, inner).list_project_evidence(context, **kwargs)
                evidence = SimpleNamespace(**vars(page.items[0]))
                evidence.project_id = "PROJ-OTHER"
                return inner._page((evidence,))
        with self.assertRaisesRegex(D03ResearchAdapterError, "requested project"):
            D03ResearchApplicationServiceAdapter(WrongProjectEvidenceService(self.scope)).list_project_evidence(
                self.context, scope=self.scope, purpose="evidence binding test",
                correlation_id="corr-evidence-binding", project_id="PROJ-1",
            )

    def test_adapter_rejects_wrong_scope_from_d03(self):
        other = Scope("GRP-2", company_id="COMP-2", business_id="BUS-2")
        class WrongScopeService(FakeD03ApplicationService):
            def list_approved_sources(inner, context, **kwargs):
                page = inner._page(())
                return D03ReadPage(
                    page.outcome, other, page.query_fingerprint, page.snapshot_ref,
                    page.ordering, page.terminal_page, page.next_cursor, page.items,
                )
        with self.assertRaises(D03ResearchAdapterError):
            D03ResearchApplicationServiceAdapter(WrongScopeService(self.scope)).list_approved_sources(
                self.context, scope=self.scope, purpose="scope test", correlation_id="corr-4",
            )

    def test_adapter_requires_application_service_not_repository(self):
        with self.assertRaises(TypeError):
            D03ResearchApplicationServiceAdapter(object())


if __name__ == "__main__":
    unittest.main()
