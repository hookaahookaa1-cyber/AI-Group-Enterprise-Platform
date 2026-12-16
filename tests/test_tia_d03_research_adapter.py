"""Tests for the TIA adapter over D03's authorized Application Service."""
import unittest
from types import SimpleNamespace

from group_foundation.models import Scope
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
        )
        return self._page((source,))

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
