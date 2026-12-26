"""Tests for adaptive evidence-led country research mapping."""
import unittest

from tia.discovery.country_map import (
    AdaptiveCountryMapIntent,
    CountryMarketSignal,
    ExplicitCountryConstraint,
    build_adaptive_country_research_map,
)
from tia.discovery.query_planner import CountryRole


def verified(country_code, country_name, role, product_key="fresh-apples", state="SOURCE_VERIFIED"):
    return CountryMarketSignal(
        product_key=product_key,
        country_code=country_code,
        country_name=country_name,
        role=role,
        evidence_state=state,
        rationale="Current official product-market evidence",
        evidence_ref=f"evidence:{country_code}:{role}",
        source_id=f"source:{country_code}",
        source_version=2,
        observed_at="2026-12-20T00:00:00Z",
        expires_at="2027-01-20T00:00:00Z",
    )


class AdaptiveCountryMapTests(unittest.TestCase):
    def test_selects_product_relevant_countries_and_keeps_distinct_roles(self):
        intent = AdaptiveCountryMapIntent(
            request_id="REQ-1", request_version=1, product_key="fresh-apples",
            signals=(
                verified("PL", "Poland", "production"),
                verified("PL", "Poland", "export_market"),
                verified("IT", "Italy", "production"),
                verified("TR", "Türkiye", "supplier_market"),
                verified("CL", "Chile", "production", product_key="copper-cathodes"),
            ),
        )
        result = build_adaptive_country_research_map(intent)
        self.assertEqual(result.selected_count, 4)
        self.assertEqual(
            {(item.country_code, item.role) for item in result.candidates},
            {("PL", "production"), ("PL", "export_market"),
             ("IT", "production"), ("TR", "supplier_market")},
        )
        self.assertEqual(
            {(item.country_code, item.role) for item in result.candidates if item.disposition == "selected"},
            {("PL", "production"), ("PL", "export_market"),
             ("IT", "production"), ("TR", "supplier_market")},
        )

    def test_explicit_constraints_survive_without_market_evidence(self):
        intent = AdaptiveCountryMapIntent(
            request_id="REQ-2", request_version=1, product_key="industrial-pumps",
            signals=(),
            explicit_constraints=(
                ExplicitCountryConstraint("EG", "Egypt", "destination", "Owner specified destination"),
            ),
        )
        result = build_adaptive_country_research_map(intent)
        self.assertEqual(result.selected_count, 1)
        item = result.candidates[0]
        self.assertTrue(item.explicit_constraint)
        self.assertEqual(item.disposition, "selected")
        self.assertEqual(item.evidence_states, ("USER_PROVIDED",))

    def test_ai_inferred_candidates_remain_exploratory(self):
        signal = CountryMarketSignal(
            product_key="fresh-apples", country_code="RS", country_name="Serbia",
            role="production", evidence_state="AI_INFERRED",
            rationale="Model-generated hypothesis; not independently verified",
        )
        result = build_adaptive_country_research_map(AdaptiveCountryMapIntent(
            request_id="REQ-3", request_version=1, product_key="fresh-apples",
            signals=(signal,),
        ))
        self.assertEqual(result.selected_count, 0)
        self.assertEqual(result.exploratory_count, 1)
        self.assertEqual(result.candidates[0].disposition, "exploratory")

    def test_unknown_signals_are_deferred(self):
        signal = CountryMarketSignal(
            product_key="fresh-apples", country_code="XX", country_name="Unknown",
            role="export_market", evidence_state="UNKNOWN",
            rationale="No authoritative country-market evidence",
        )
        result = build_adaptive_country_research_map(AdaptiveCountryMapIntent(
            request_id="REQ-4", request_version=1, product_key="fresh-apples",
            signals=(signal,),
        ))
        self.assertEqual(result.deferred_count, 1)
        self.assertEqual(result.candidates[0].disposition, "deferred")

    def test_research_budget_defers_extra_verified_candidates_without_dropping_them(self):
        signals = (
            verified("PL", "Poland", "production"),
            verified("IT", "Italy", "production"),
            verified("TR", "Türkiye", "production"),
        )
        result = build_adaptive_country_research_map(AdaptiveCountryMapIntent(
            request_id="REQ-5", request_version=1, product_key="fresh-apples",
            signals=signals, max_candidates_per_role=2, max_total_selected=2,
        ))
        self.assertEqual(len(result.candidates), 3)
        self.assertEqual(result.selected_count, 2)
        self.assertEqual(result.deferred_count, 1)
        self.assertTrue(any(item.disposition_reason.endswith("declared research budget") for item in result.candidates))

    def test_supplier_confirmed_evidence_has_priority_over_source_verified(self):
        signals = (
            verified("PL", "Poland", "production", state="SOURCE_VERIFIED"),
            verified("IT", "Italy", "production", state="SUPPLIER_CONFIRMED"),
        )
        result = build_adaptive_country_research_map(AdaptiveCountryMapIntent(
            request_id="REQ-6", request_version=1, product_key="fresh-apples",
            signals=signals, max_candidates_per_role=1, max_total_selected=1,
        ))
        selected = [item for item in result.candidates if item.disposition == "selected"]
        self.assertEqual([(item.country_code, item.role) for item in selected], [("IT", "production")])

    def test_ignores_signals_for_other_products_and_rejects_name_conflicts(self):
        intent = AdaptiveCountryMapIntent(
            request_id="REQ-7", request_version=1, product_key="fresh-apples",
            signals=(
                verified("PL", "Poland", "production"),
                verified("PL", "Republic of Poland", "production"),
            ),
        )
        with self.assertRaisesRegex(ValueError, "conflicting country names"):
            build_adaptive_country_research_map(intent)

    def test_ignores_signals_for_other_products(self):
        signals = (
            verified("PL", "Poland", "production", product_key="fresh-apples"),
            verified("CL", "Chile", "production", product_key="copper-cathodes"),
        )
        result = build_adaptive_country_research_map(AdaptiveCountryMapIntent(
            request_id="REQ-7A", request_version=1, product_key="fresh-apples",
            signals=signals,
        ))
        self.assertEqual([(item.country_code, item.role) for item in result.candidates],
                         [("PL", "production")])

    def test_map_digest_is_deterministic_and_request_bound(self):
        signals = (
            verified("PL", "Poland", "production"),
            verified("IT", "Italy", "production"),
        )
        first = build_adaptive_country_research_map(AdaptiveCountryMapIntent(
            request_id="REQ-8", request_version=1, product_key="fresh-apples", signals=signals,
        ))
        second = build_adaptive_country_research_map(AdaptiveCountryMapIntent(
            request_id="REQ-8", request_version=1, product_key="fresh-apples", signals=tuple(reversed(signals)),
        ))
        self.assertEqual(first.content_digest, second.content_digest)
        changed = build_adaptive_country_research_map(AdaptiveCountryMapIntent(
            request_id="REQ-8", request_version=2, product_key="fresh-apples", signals=signals,
        ))
        self.assertNotEqual(first.content_digest, changed.content_digest)

    def test_verified_signals_require_exact_provenance(self):
        with self.assertRaisesRegex(ValueError, "require exact evidence"):
            CountryMarketSignal(
                product_key="fresh-apples", country_code="PL", country_name="Poland",
                role="production", evidence_state="SOURCE_VERIFIED",
                rationale="A claim without evidence is not enough",
            )

    def test_query_planner_accepts_distinct_adaptive_roles(self):
        role = CountryRole("PL", "Poland", "production")
        self.assertEqual(role.role, "production")


if __name__ == "__main__":
    unittest.main()
