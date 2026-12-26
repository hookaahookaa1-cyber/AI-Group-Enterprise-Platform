"""Tests for TIA-to-Group SearchRequest composition."""
import unittest

from group_operating_systems.research.search_provider import SearchRequest
from tia.discovery.query_planner import (
    CountryDeskResearchIntent, CountryRole, LocalizedQueryTerms,
    build_country_desk_query_plan,
)
from tia.discovery.search_request import (
    build_group_search_request, build_group_exploratory_search_request,
)
from tia.discovery.exploratory_query_planner import (
    build_exploratory_country_desk_plan, exploratory_intent_from_trade_request,
)
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest, TradeRequestStatus
from group_foundation.models import Scope


def plan():
    intent = CountryDeskResearchIntent(
        request_id="REQ-SEARCH-1",
        request_version=3,
        product_name="fresh apples",
        country_roles=(CountryRole("PL", "Poland", "origin"),),
        localized_terms=(LocalizedQueryTerms(
            language="pl",
            product_terms=("jabłka świeże",),
            supplier_terms=("eksporter",),
            source_category_terms=(("official_export_portal", ("portal eksportowy",)),),
        ),),
        source_categories=("official_export_portal",),
        max_queries=5,
    )
    return build_country_desk_query_plan(intent)


class TiaGroupSearchRequestTests(unittest.TestCase):
    def test_maps_exact_tia_plan_identity_and_query_semantics(self):
        tia_plan = plan()
        request = build_group_search_request(
            tia_plan, per_query_result_limit=7, total_result_limit=20,
        )
        self.assertIsInstance(request, SearchRequest)
        self.assertEqual(request.request_id, tia_plan.request_id)
        self.assertEqual(request.request_version, tia_plan.request_version)
        self.assertEqual(request.plan_digest, tia_plan.content_digest)
        self.assertEqual(len(request.queries), len(tia_plan.queries))
        query = request.queries[0]
        source = tia_plan.queries[0]
        self.assertEqual(
            (query.query_id, query.query_text, query.language, query.country_code,
             query.country_role, query.source_category, query.max_results),
            (source.query_id, source.query_text, source.language, source.country_code,
             source.country_role, source.source_category, 7),
        )
        self.assertEqual(request.total_result_limit, 20)

    def test_maps_unresolved_exploratory_metadata_without_fabricating_canonical_values(self):
        request = TradeRequest(
            request_id="REQ-RAW-SEARCH",
            scope=Scope("g", company_id="c", business_id="b"),
            title="Find industrial pumps",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements(product_name="industrial water pumps"),
            target_countries=("Egypt",),
            status=TradeRequestStatus.IN_DISCOVERY,
            version=2,
            created_by="owner",
            created_at="2026-12-26T00:00:00Z",
        )
        exploratory = build_exploratory_country_desk_plan(
            exploratory_intent_from_trade_request(request),
        )
        group_request = build_group_exploratory_search_request(exploratory)
        self.assertEqual(group_request.request_id, request.request_id)
        self.assertEqual(group_request.request_version, request.version)
        self.assertGreater(len(group_request.queries), 0)
        query = group_request.queries[0]
        self.assertIsNone(query.country_code)
        self.assertIsNone(query.country_role)
        self.assertIsNone(query.language)
        self.assertEqual(query.country_text, "Egypt")
        self.assertEqual(query.country_evidence_state, "USER_PROVIDED")
        self.assertEqual(query.language_evidence_state, "UNKNOWN")
        self.assertEqual(query.country_producer, "TradeRequest")
        self.assertEqual(query.language_producer, "planner-fallback")
        self.assertIsNone(query.country_confidence)
        self.assertEqual(query.country_source_refs, ())
        self.assertEqual(query.language_source_refs, ())
        self.assertIn("ROLE_AMBIGUOUS", query.reason_codes)

    def test_preserves_all_queries_without_silent_truncation(self):
        tia_plan = plan()
        request = build_group_search_request(tia_plan, total_result_limit=1)
        self.assertEqual(len(request.queries), len(tia_plan.queries))

    def test_rejects_invalid_per_query_limit(self):
        with self.assertRaisesRegex(ValueError, "per_query_result_limit"):
            build_group_search_request(plan(), per_query_result_limit=0)

    def test_rejects_invalid_total_result_limit(self):
        with self.assertRaisesRegex(ValueError, "total_result_limit"):
            build_group_search_request(plan(), total_result_limit=501)

    def test_rejects_non_tia_plan(self):
        with self.assertRaisesRegex(TypeError, "CountryDeskQueryPlan"):
            build_group_search_request(object())


if __name__ == "__main__":
    unittest.main()
