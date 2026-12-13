"""Tests for the bounded, non-selecting TIA/D03 coverage evidence projection."""
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest
from tia.research_integration.contracts import (
    ResearchCoverageAssertionReference,
    ResearchReadOutcome,
    ResearchReadPage,
    ResearchSourceMetadata,
)
from tia.research_integration.coverage_assessment import TIAResearchCoverageEvidenceReader
from tia.research_integration.planner import (
    ResearchCoverageState,
    TIAResearchCoveragePlanBuilder,
)


def request(**overrides):
    values = dict(
        request_id="REQ-BATCH-D",
        scope=Scope("GRP-1", company_id="COMP-1", business_id="BUS-TIA"),
        title="Crude Fish Oil sourcing",
        buyer_mode=BuyerMode.BALANCED,
        product=ProductRequirements(product_name="Crude Fish Oil"),
        target_countries=("China",),
        supplier_countries=("Peru", "Morocco"),
        annual_quantity_tonnes=Decimal("1000"),
        created_by="employee:owner",
        version=4,
    )
    values.update(overrides)
    return TradeRequest(**values)


def source(scope, source_id="SRC-1", version=3):
    return ResearchSourceMetadata(
        source_id=source_id,
        source_version=version,
        status="approved",
        scope=scope,
        trust_tier="tier_1",
        permitted_use="public research",
        coverage={},
        metadata_version=f"research-source-v{version}",
    )


def assertion(scope, source_id="SRC-1", source_version=3, assertion_id="COV-1", **overrides):
    values = dict(
        assertion_id=assertion_id,
        source_id=source_id,
        source_version=source_version,
        assertion_version=1,
        scope=scope,
        dimension="geography",
        coverage_disposition="supported",
        claim_label="Descriptive country coverage claim",
        evidence_refs=("EVD-1",),
        freshness_state="fresh",
        status="approved",
        version=1,
        canonical_ref=None,
        taxonomy_id=None,
        taxonomy_version=None,
        coverage_period_start=None,
        coverage_period_end=None,
        limitations="Human review required",
    )
    values.update(overrides)
    return ResearchCoverageAssertionReference(**values)


def page(scope, items=(), *, outcome=ResearchReadOutcome.COMPLETE,
         fingerprint="fingerprint-1", snapshot="snapshot-1",
         ordering="record_id ASC", terminal=True, cursor=None):
    return ResearchReadPage(
        outcome=outcome,
        scope=scope,
        query_fingerprint=fingerprint,
        snapshot_ref=snapshot,
        ordering=ordering,
        terminal_page=terminal,
        next_cursor=cursor,
        items=tuple(items),
    )


class FakeD03Adapter:
    def __init__(self, scope, source_pages=None, coverage_pages=None):
        self.scope = scope
        self.source_pages = source_pages or [page(scope)]
        self.coverage_pages = coverage_pages or {}
        self.source_calls = []
        self.coverage_calls = []
        self.fail_sources = False
        self.fail_coverage = False

    @staticmethod
    def _page_at(pages, cursor):
        index = 0 if cursor is None else int(cursor)
        return pages[index]

    def list_approved_sources(self, context, **kwargs):
        self.source_calls.append((context, kwargs))
        if self.fail_sources:
            raise RuntimeError("synthetic D03 source outage")
        return self._page_at(self.source_pages, kwargs["cursor"])

    def list_approved_source_coverage(self, context, **kwargs):
        self.coverage_calls.append((context, kwargs))
        if self.fail_coverage:
            raise RuntimeError("synthetic D03 coverage outage")
        key = tuple(kwargs["source_refs"])
        pages = self.coverage_pages.get(key, [page(self.scope)])
        return self._page_at(pages, kwargs["cursor"])


class TIAResearchCoverageEvidenceReaderTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-TIA")
        self.context = object()
        self.plan = TIAResearchCoveragePlanBuilder().build(request())
        self.correlation_id = "corr-batch-d-1"

    def assess(self, adapter, plan=None):
        return TIAResearchCoverageEvidenceReader(adapter).assess(
            plan or self.plan,
            self.context,
            correlation_id=self.correlation_id,
        )

    def test_reads_and_preserves_descriptive_assertions_without_matching_or_selection(self):
        src = source(self.scope)
        claim = assertion(self.scope)
        refs = (("SRC-1", 3),)
        adapter = FakeD03Adapter(
            self.scope,
            source_pages=[page(self.scope, (src,), fingerprint="source-query")],
            coverage_pages={refs: [page(self.scope, (claim,), fingerprint="coverage-query")]},
        )

        result = self.assess(adapter)

        self.assertTrue(result.read_complete)
        self.assertEqual(result.outcome, ResearchCoverageState.UNKNOWN)
        self.assertEqual(result.selected_source_ids, ())
        self.assertTrue(all(item.coverage_state is ResearchCoverageState.UNKNOWN for item in result.requirements))
        self.assertTrue(all(item.source_ids == () for item in result.requirements))
        self.assertEqual(result.sources, (src,))
        self.assertEqual(result.source_coverage[0].assertions, (claim,))
        self.assertIn("TAXONOMY_AUTHORITY_NOT_APPROVED", result.gap_codes)
        self.assertIn("FRESHNESS_PROFILE_NOT_APPROVED", result.gap_codes)
        self.assertIn("AUTOMATED_SOURCE_MATCHING_DISABLED", result.gap_codes)
        self.assertEqual(adapter.source_calls[0][1]["scope"], self.scope)
        self.assertEqual(adapter.coverage_calls[0][1]["source_refs"], refs)
        self.assertEqual(adapter.coverage_calls[0][1]["purpose"], "TIA read-only descriptive coverage evidence projection")

    def test_collects_multiple_pages_only_when_snapshot_fingerprint_and_ordering_are_stable(self):
        src = source(self.scope)
        claim_one = assertion(self.scope, assertion_id="COV-1")
        claim_two = assertion(
            self.scope, assertion_id="COV-2", dimension="product",
            claim_label="Descriptive product claim",
        )
        refs = (("SRC-1", 3),)
        adapter = FakeD03Adapter(
            self.scope,
            source_pages=[
                page(self.scope, (), outcome=ResearchReadOutcome.INCOMPLETE,
                     fingerprint="source-query", snapshot="source-snapshot",
                     ordering="source_id ASC", terminal=False, cursor="1"),
                page(self.scope, (src,), fingerprint="source-query",
                     snapshot="source-snapshot", ordering="source_id ASC"),
            ],
            coverage_pages={
                refs: [
                    page(self.scope, (claim_one,), outcome=ResearchReadOutcome.INCOMPLETE,
                         fingerprint="coverage-query", snapshot="coverage-snapshot",
                         ordering="assertion_id ASC", terminal=False, cursor="1"),
                    page(self.scope, (claim_two,), fingerprint="coverage-query",
                         snapshot="coverage-snapshot", ordering="assertion_id ASC"),
                ],
            },
        )

        result = self.assess(adapter)

        self.assertTrue(result.read_complete)
        self.assertEqual(
            {item.assertion_id for item in result.source_coverage[0].assertions},
            {"COV-1", "COV-2"},
        )
        self.assertEqual(len(adapter.source_calls), 2)
        self.assertEqual(len(adapter.coverage_calls), 2)

    def test_discards_coverage_if_page_identity_changes(self):
        src = source(self.scope)
        claim = assertion(self.scope)
        refs = (("SRC-1", 3),)
        adapter = FakeD03Adapter(
            self.scope,
            source_pages=[page(self.scope, (src,))],
            coverage_pages={
                refs: [
                    page(self.scope, (claim,), outcome=ResearchReadOutcome.INCOMPLETE,
                         fingerprint="coverage-query-a", snapshot="snapshot-a",
                         terminal=False, cursor="1"),
                    page(self.scope, (claim,), fingerprint="coverage-query-b",
                         snapshot="snapshot-a"),
                ],
            },
        )

        result = self.assess(adapter)

        self.assertFalse(result.read_complete)
        self.assertEqual(result.sources, (src,))
        self.assertEqual(result.source_coverage, ())
        self.assertIn("D03_APPROVED_COVERAGE_READ_NOT_COMPLETE", result.gap_codes)

    def test_rejects_source_scope_mismatch_without_exposing_records(self):
        other = Scope("GRP-2", company_id="COMP-2", business_id="BUS-2")
        adapter = FakeD03Adapter(
            self.scope,
            source_pages=[page(self.scope, (source(other),))],
        )

        result = self.assess(adapter)

        self.assertFalse(result.read_complete)
        self.assertEqual(result.sources, ())
        self.assertEqual(result.source_coverage, ())
        self.assertIn("D03_COVERAGE_READ_UNAVAILABLE_OR_INCONSISTENT", result.gap_codes)

    def test_rejects_assertion_bound_to_another_source_version(self):
        src = source(self.scope, version=3)
        bad_claim = assertion(self.scope, source_version=4)
        refs = (("SRC-1", 3),)
        adapter = FakeD03Adapter(
            self.scope,
            source_pages=[page(self.scope, (src,))],
            coverage_pages={refs: [page(self.scope, (bad_claim,))]},
        )

        result = self.assess(adapter)

        self.assertFalse(result.read_complete)
        self.assertEqual(result.source_coverage, ())
        self.assertIn("D03_COVERAGE_READ_UNAVAILABLE_OR_INCONSISTENT", result.gap_codes)

    def test_denied_source_read_returns_no_usable_records(self):
        adapter = FakeD03Adapter(
            self.scope,
            source_pages=[page(
                self.scope, outcome=ResearchReadOutcome.DENIED,
                fingerprint="denied-query",
            )],
        )

        result = self.assess(adapter)

        self.assertFalse(result.read_complete)
        self.assertEqual(result.sources, ())
        self.assertEqual(result.source_coverage, ())

    def test_no_geography_skips_d03_reads_and_preserves_blocking_gap(self):
        plan = TIAResearchCoveragePlanBuilder().build(request(
            target_countries=(), supplier_countries=(), origin_countries=(),
            buyer_country=None, destination_country=None, transit_countries=(),
        ))
        adapter = FakeD03Adapter(self.scope)

        result = self.assess(adapter, plan)

        self.assertFalse(result.read_complete)
        self.assertEqual(result.sources, ())
        self.assertEqual(adapter.source_calls, [])
        self.assertIn("NO_EXPLICIT_RESEARCH_GEOGRAPHY", result.gap_codes)

    def test_complete_empty_coverage_read_remains_unknown(self):
        src = source(self.scope)
        refs = (("SRC-1", 3),)
        adapter = FakeD03Adapter(
            self.scope,
            source_pages=[page(self.scope, (src,))],
            coverage_pages={refs: [page(self.scope, ())]},
        )

        result = self.assess(adapter)

        self.assertTrue(result.read_complete)
        self.assertEqual(result.source_coverage[0].assertions, ())
        self.assertIn("NO_APPROVED_COVERAGE_ASSERTIONS", result.gap_codes)
        self.assertEqual(result.selected_source_ids, ())

    def test_chunks_more_than_one_hundred_exact_source_versions(self):
        sources = tuple(source(self.scope, f"SRC-{index:03d}") for index in range(101))
        adapter = FakeD03Adapter(
            self.scope,
            source_pages=[
                page(self.scope, sources[:100], outcome=ResearchReadOutcome.INCOMPLETE,
                     fingerprint="source-query", snapshot="source-snapshot",
                     ordering="source_id ASC", terminal=False, cursor="1"),
                page(self.scope, sources[100:], fingerprint="source-query",
                     snapshot="source-snapshot", ordering="source_id ASC"),
            ],
        )

        result = self.assess(adapter)

        self.assertTrue(result.read_complete)
        self.assertEqual(len(result.sources), 101)
        self.assertEqual([len(call[1]["source_refs"]) for call in adapter.coverage_calls], [100, 1])
        self.assertEqual(len(result.source_coverage), 101)
        self.assertEqual(result.selected_source_ids, ())

    def test_adapter_exception_fails_closed_without_partial_data(self):
        adapter = FakeD03Adapter(self.scope, source_pages=[page(self.scope, (source(self.scope),))])
        adapter.fail_coverage = True

        result = self.assess(adapter)

        self.assertFalse(result.read_complete)
        self.assertEqual(result.sources, ())
        self.assertEqual(result.source_coverage, ())
        self.assertIn("D03_COVERAGE_READ_UNAVAILABLE_OR_INCONSISTENT", result.gap_codes)


if __name__ == "__main__":
    unittest.main()
