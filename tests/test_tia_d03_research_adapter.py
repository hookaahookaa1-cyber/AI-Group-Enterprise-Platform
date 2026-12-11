"""Tests for the TIA adapter over D03's authorized Application Service."""
import unittest
from types import SimpleNamespace

from group_foundation.models import Scope
from group_operating_systems.research.models import (
    ResearchReadOutcome as D03ReadOutcome, ResearchReadPage as D03ReadPage,
    ResearchStatus, ResearchTrustTier, ResearchEvidenceStatus,
)
from tia.research_integration.d03_adapter import (
    D03ResearchAdapterError, D03ResearchApplicationServiceAdapter,
)
from tia.research_integration.contracts import (
    ResearchReadOutcome, D03EvidenceStatus, ResearchSourceMetadata,
    ResearchProjectReference, ResearchEvidenceReference,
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

    def test_active_project_reference_preserves_exact_version(self):
        page = self.adapter.read_active_project(
            self.context, scope=self.scope, purpose="TIA project link",
            correlation_id="corr-2", project_id="PROJ-1",
        )
        self.assertIsInstance(page.items[0], ResearchProjectReference)
        self.assertEqual(page.items[0].project_version, 2)
        self.assertEqual(page.items[0].scope, self.scope)

    def test_evidence_reference_preserves_capture_status_and_integrity(self):
        page = self.adapter.list_project_evidence(
            self.context, scope=self.scope, purpose="TIA evidence lineage",
            correlation_id="corr-3", project_id="PROJ-1",
        )
        self.assertIsInstance(page.items[0], ResearchEvidenceReference)
        self.assertEqual(page.items[0].status, D03EvidenceStatus.CAPTURED)
        self.assertEqual(page.items[0].content_hash, "a" * 64)
        self.assertEqual(page.items[0].document_ref, "object://d03/evidence/1")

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
