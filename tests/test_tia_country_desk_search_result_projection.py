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

    def test_projects_unresolved_exploratory_query_provenance_without_canonicalizing_hints(self):
        req = SearchRequest(
            request_id="REQ-EXPLORATORY-1",
            request_version=1,
            plan_digest="tia-exploratory-country-desk-plan-v1:sha256:abc123",
            queries=(SearchQuery(
                query_id="query-raw-eg",
                query_text="industrial water pumps Egypt business registry",
                language=None,
                country_code=None,
                country_role=None,
                source_category="business_registry",
                country_text="Egypt",
                country_code_hint="EG",
                country_role_hint=None,
                country_evidence_state="USER_PROVIDED",
                language_evidence_state="UNKNOWN",
                query_disposition="USER_SUPPLIED_EXPLORATORY",
                reason_codes=("ROLE_AMBIGUOUS", "LANGUAGE_UNRESOLVED"),
                country_producer="TradeRequest",
                language_producer="TIA_REFERENCE_SNAPSHOT",
                country_source_refs=("trade-request:REQ-EXPLORATORY-1",),
                language_source_refs=("snapshot:reference-1",),
            ),),
        )
        result = SearchResponse(
            provider_id="test-search", provider_version="1.0",
            request_id=req.request_id, request_version=req.request_version,
            plan_digest=req.plan_digest, completed_at="2026-12-26T12:10:00Z",
            results=(SearchLead(
                query_id="query-raw-eg", rank=1,
                url="https://example.com/pumps", title="Pump manufacturers",
                snippet="Public listing; not verified.", observed_at="2026-12-26T12:09:00Z",
            ),),
            attempted_query_ids=("query-raw-eg",),
            completed_query_ids=("query-raw-eg",),
        )
        projected = project_country_desk_search_response(req, result)
        lead = projected.leads[0]
        self.assertIsNone(lead.country_code)
        self.assertIsNone(lead.country_role)
        self.assertIsNone(lead.language)
        self.assertEqual(lead.country_text, "Egypt")
        self.assertEqual(lead.country_code_hint, "EG")
        self.assertEqual(lead.country_evidence_state, "USER_PROVIDED")
        self.assertEqual(lead.language_evidence_state, "UNKNOWN")
        self.assertEqual(lead.query_disposition, "USER_SUPPLIED_EXPLORATORY")
        self.assertIn("ROLE_AMBIGUOUS", lead.reason_codes)
        self.assertEqual(lead.country_producer, "TradeRequest")
        self.assertEqual(lead.language_producer, "TIA_REFERENCE_SNAPSHOT")
        self.assertEqual(lead.country_source_refs, ("trade-request:REQ-EXPLORATORY-1",))
        self.assertEqual(lead.language_source_refs, ("snapshot:reference-1",))
        self.assertEqual(lead.evidence_status, "LEAD_ONLY")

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
