"""Concrete D03-backed TIA Research Desk input provider tests."""
import unittest
from types import SimpleNamespace

from group_foundation.models import Scope
from tia.discovery.country_map import ExplicitCountryConstraint
from tia.discovery.query_planner import LocalizedQueryTerms
from tia.discovery.research_desk_inputs import (
    D03BackedTIAResearchDeskInputsProvider, TIAResearchDeskReferenceData,
    build_d03_backed_research_desk_service,
)
from tia.research_integration.contracts import (
    ResearchEvidenceReference, ResearchFindingReference, ResearchProjectReference,
    ResearchReadOutcome, ResearchReadPage, ResearchSourceReference,
)
from tests.test_tia_country_evidence_projection import NOW, SCOPE, records
from tests.test_tia_research_desk_orchestrator import request


class ReferenceDataProvider:
    def __init__(self):
        self.calls = []

    def load(self, request, *, now):
        self.calls.append((request, now))
        return TIAResearchDeskReferenceData(
            product_key="fresh-apples",
            explicit_constraints=(
                ExplicitCountryConstraint("EG", "Egypt", "destination", "Buyer specified"),
            ),
            exploratory_signals=(),
            localized_terms=(
                LocalizedQueryTerms(
                    language="en", product_terms=("fresh apples",),
                    supplier_terms=("producer", "exporter"),
                    source_category_terms=(("business_registry", ("business registry",)),),
                ),
            ),
            commodity_categories=("fresh_fruit",),
            source_categories=("business_registry",),
            localized_country_names=(),
        )


class FakeD03Reader:
    def __init__(self, source, evidence, finding, *, findings_pages=None, project_outcome=ResearchReadOutcome.COMPLETE):
        self.source = source
        self.evidence = evidence
        self.finding = finding
        self.findings_pages = findings_pages
        self.project_outcome = project_outcome
        self.calls = []

    def _page(self, items, *, outcome=ResearchReadOutcome.COMPLETE, cursor=None, terminal=True):
        return ResearchReadPage(
            outcome=outcome, scope=SCOPE, query_fingerprint="fp-1",
            snapshot_ref="snapshot-1", ordering="record_id ASC",
            terminal_page=terminal, next_cursor=cursor, items=tuple(items),
        )

    def read_active_project(self, context, **kwargs):
        self.calls.append(("project", context, kwargs))
        return self._page((
            ResearchProjectReference(
                project_id=kwargs["project_id"], project_version=2,
                status="active", scope=SCOPE,
            ),
        ), outcome=self.project_outcome)

    def list_project_findings(self, context, **kwargs):
        self.calls.append(("findings", context, kwargs))
        if self.findings_pages is not None:
            return self.findings_pages[kwargs.get("cursor")]
        return self._page((self.finding,))

    def list_project_evidence(self, context, **kwargs):
        self.calls.append(("evidence", context, kwargs))
        return self._page((self.evidence,))

    def read_research_source(self, context, **kwargs):
        self.calls.append(("source", context, kwargs))
        return self._page((self.source,))


class ProjectLinks:
    def __init__(self, links):
        self.links = links
        self.calls = []

    def list_for_request(self, *, request_id, scope):
        self.calls.append((request_id, scope))
        return self.links


def project_link(*, request_version=4, project_version=2, scope=SCOPE):
    return SimpleNamespace(
        link_id="link-1", request_id="REQ-RESEARCH-DESK",
        request_version=request_version, project_id="project-1",
        project_version=project_version, scope=scope,
    )


class D03BackedResearchDeskInputsTests(unittest.TestCase):
    def build(self, *, links=None, reader=None):
        source, evidence, finding, _ = records()
        reference = ReferenceDataProvider()
        project_links = ProjectLinks((project_link(),) if links is None else links)
        d03 = reader or FakeD03Reader(source, evidence, finding)
        provider = D03BackedTIAResearchDeskInputsProvider(
            reference_data=reference, project_links=project_links, d03_reader=d03,
        )
        return provider, reference, project_links, d03, source, evidence, finding

    def test_composes_only_exact_active_project_reviewed_claim_and_verified_evidence(self):
        provider, reference, links, d03, source, evidence, finding = self.build()
        context = object()
        current_request = request()
        inputs = provider.load(
            current_request, now=NOW, trusted_context=context, correlation_id="corr-d03-desk-1",
        )
        self.assertEqual(inputs.product_key, "fresh-apples")
        self.assertEqual(len(inputs.country_market_evidence), 1)
        bundle = inputs.country_market_evidence[0]
        self.assertEqual(bundle.source.source_id, source.source_id)
        self.assertEqual(bundle.evidence.evidence_id, evidence.evidence_id)
        self.assertEqual(bundle.finding.finding_id, finding.finding_id)
        self.assertEqual(inputs.input_issues, ())
        self.assertIs(reference.calls[0][0], current_request)
        self.assertEqual(links.calls[0][0], "REQ-RESEARCH-DESK")
        self.assertTrue(all(call[1] is context for call in d03.calls))
        self.assertEqual([call[0] for call in d03.calls], [
            "project", "findings", "evidence", "source",
        ])

    def test_stale_tia_project_link_is_reported_without_d03_reads(self):
        provider, _, _, d03, *_ = self.build(links=(project_link(request_version=3),))
        inputs = provider.load(
            request(), now=NOW, trusted_context=object(), correlation_id="corr-d03-desk-2",
        )
        self.assertEqual(inputs.country_market_evidence, ())
        self.assertEqual(inputs.input_issues[0].code, "STALE_TIA_PROJECT_LINK")
        self.assertEqual(d03.calls, [])

    def test_wrong_active_project_version_is_not_used(self):
        provider, _, _, d03, *_ = self.build(links=(project_link(project_version=3),))
        inputs = provider.load(
            request(), now=NOW, trusted_context=object(), correlation_id="corr-d03-desk-3",
        )
        self.assertEqual(inputs.country_market_evidence, ())
        self.assertEqual(inputs.input_issues[0].code, "D03_PROJECT_NOT_EXACT_ACTIVE_VERSION")
        self.assertEqual([call[0] for call in d03.calls], ["project"])

    def test_incomplete_findings_read_preserves_available_valid_claim_and_reports_gap(self):
        provider, reference, links, d03, source, evidence, finding = self.build()
        d03.findings_pages = {
            None: ResearchReadPage(
                outcome=ResearchReadOutcome.INCOMPLETE, scope=SCOPE,
                query_fingerprint="fp-1", snapshot_ref="snapshot-1",
                ordering="record_id ASC", terminal_page=False,
                next_cursor=None, items=(finding,),
            ),
        }
        inputs = provider.load(
            request(), now=NOW, trusted_context=object(), correlation_id="corr-d03-desk-4",
        )
        self.assertEqual(len(inputs.country_market_evidence), 1)
        self.assertEqual(inputs.input_issues[0].code, "D03_FINDINGS_READ_INCOMPLETE")

    def test_pinned_finding_pages_are_combined_before_claim_projection(self):
        provider, reference, links, d03, source, evidence, finding = self.build()
        d03.findings_pages = {
            None: ResearchReadPage(
                outcome=ResearchReadOutcome.INCOMPLETE, scope=SCOPE,
                query_fingerprint="fp-1", snapshot_ref="snapshot-1",
                ordering="record_id ASC", terminal_page=False,
                next_cursor="cursor-2", items=(finding,),
            ),
            "cursor-2": ResearchReadPage(
                outcome=ResearchReadOutcome.COMPLETE, scope=SCOPE,
                query_fingerprint="fp-1", snapshot_ref="snapshot-1",
                ordering="record_id ASC", terminal_page=True,
                next_cursor=None, items=(),
            ),
        }
        inputs = provider.load(
            request(), now=NOW, trusted_context=object(), correlation_id="corr-d03-desk-5",
        )
        self.assertEqual(len(inputs.country_market_evidence), 1)
        self.assertEqual(inputs.input_issues, ())
        finding_calls = [call for call in d03.calls if call[0] == "findings"]
        self.assertEqual([call[2]["cursor"] for call in finding_calls], [None, "cursor-2"])

    def test_claim_for_different_product_is_not_promoted(self):
        provider, reference, links, d03, source, evidence, finding = self.build()
        reference.load = lambda request, *, now: TIAResearchDeskReferenceData(
            product_key="industrial-pumps", explicit_constraints=(),
            exploratory_signals=(), localized_terms=(
                LocalizedQueryTerms(language="en", product_terms=("pump",), supplier_terms=("maker",),
                    source_category_terms=(("business_registry", ("registry",)),)),
            ), commodity_categories=("industrial_equipment",),
            source_categories=("business_registry",), localized_country_names=(),
        )
        inputs = provider.load(
            request(), now=NOW, trusted_context=object(), correlation_id="corr-d03-desk-6",
        )
        self.assertEqual(inputs.country_market_evidence, ())
        self.assertEqual(inputs.input_issues[0].code, "COUNTRY_MARKET_CLAIM_PROJECTION_REJECTED")


    def test_canonical_service_composition_runs_planning_over_exact_d03_inputs(self):
        provider, reference, links, d03, *_ = self.build()
        service = build_d03_backed_research_desk_service(
            reference_data=reference,
            project_links=links,
            d03_reader=d03,
        )
        context = object()
        plan = service.plan(
            request(), now=NOW, trusted_context=context,
            correlation_id="corr-d03-desk-composed",
        )
        self.assertEqual(plan.product_key, "fresh-apples")
        self.assertEqual(plan.disposition, "READY")
        self.assertGreater(plan.query_count, 0)
        self.assertTrue(any(call[0] == "project" for call in d03.calls))
        self.assertTrue(all(call[1] is context for call in d03.calls))


if __name__ == "__main__":
    unittest.main()
