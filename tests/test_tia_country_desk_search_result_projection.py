"""Tests for lead-only TIA projection of Group Research search responses."""
import unittest

from group_operating_systems.research.search_provider import (
    SearchLead, SearchProviderFailure, SearchQuery, SearchRequest, SearchResponse,
)
from tia.discovery.search_results import project_country_desk_search_response


def request():
    return SearchRequest(
        request_id="REQ-LEADS-1",
        request_version=2,
        plan_digest="tia-country-desk-query-plan-v1:sha256:abc123",
        queries=(SearchQuery(
            query_id="query-1", query_text="fresh apples Polish exporter",
            language="pl", country_code="PL", country_role="production",
            source_category="producer_packer_exporter", max_results=5,
        ),),
        total_result_limit=5,
    )


def response(*, request_id="REQ-LEADS-1", plan_digest="tia-country-desk-query-plan-v1:sha256:abc123"):
    return SearchResponse(
        provider_id="test-search", provider_version="1.0",
        request_id=request_id, request_version=2, plan_digest=plan_digest,
        completed_at="2026-12-26T12:10:00Z",
        results=(SearchLead(
            query_id="query-1", rank=1,
            url="https://example.pl/exporters/apples",
            title="Apple exporters",
            snippet="Public company listing; supplier status not verified.",
            observed_at="2026-12-26T12:09:00Z",
            provider_result_ref="result-1",
        ),),
        attempted_query_ids=("query-1",),
        completed_query_ids=("query-1",),
    )


class CountryDeskSearchResultTests(unittest.TestCase):
    def test_projects_search_result_with_exact_query_provenance(self):
        projected = project_country_desk_search_response(request(), response())
        self.assertEqual(projected.request_id, "REQ-LEADS-1")
        self.assertEqual(projected.provider_id, "test-search")
        self.assertEqual(len(projected.leads), 1)
        lead = projected.leads[0]
        self.assertEqual(
            (lead.language, lead.country_code, lead.country_role, lead.source_category),
            ("pl", "PL", "production", "producer_packer_exporter"),
        )
        self.assertEqual(lead.evidence_status, "LEAD_ONLY")
        self.assertTrue(lead.lead_id)
        self.assertEqual(projected.failures, ())
        self.assertEqual(projected.attempted_query_ids, ("query-1",))
        self.assertEqual(projected.completed_query_ids, ("query-1",))
        self.assertEqual(projected.not_started_query_ids, ())

    def test_rejects_response_for_different_request_identity(self):
        with self.assertRaisesRegex(ValueError, "exact request version and plan digest"):
            project_country_desk_search_response(
                request(), response(request_id="OTHER-REQUEST"),
            )

    def test_rejects_response_for_different_plan_digest(self):
        with self.assertRaisesRegex(ValueError, "exact request version and plan digest"):
            project_country_desk_search_response(
                request(), response(plan_digest="different-plan"),
            )

    def test_preserves_partial_query_failures(self):
        req = request()
        partial = SearchResponse(
            provider_id="test-search", provider_version="1.0",
            request_id=req.request_id, request_version=req.request_version,
            plan_digest=req.plan_digest, completed_at="2026-12-26T12:10:00Z",
            results=(), failures=(
                SearchProviderFailure(
                    query_id="query-1", category="rate_limited", retryable=True,
                ),
            ),
            attempted_query_ids=("query-1",),
            partial=True,
        )
        projected = project_country_desk_search_response(req, partial)
        self.assertTrue(projected.partial)
        self.assertEqual(projected.failures[0].category, "rate_limited")
        self.assertEqual(projected.leads, ())


if __name__ == "__main__":
    unittest.main()
