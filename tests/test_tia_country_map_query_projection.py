"""Adaptive country map to country-desk planner projection tests."""
import unittest

from tia.discovery.country_map import (
    AdaptiveCountryMapIntent, CountryLocalizedName, CountryMarketSignal,
    build_adaptive_country_research_map, build_country_desk_roles,
)


def signal(code, name, role, state="SOURCE_VERIFIED"):
    return CountryMarketSignal(
        product_key="product-1", country_code=code, country_name=name,
        role=role, evidence_state=state, rationale="Reviewed evidence-backed role",
        evidence_ref=f"evidence-{code}-{role}", source_id=f"source-{code}",
        source_version=1, observed_at="2026-12-20T00:00:00Z",
        expires_at="2027-01-20T00:00:00Z",
    )


class CountryMapQueryProjectionTests(unittest.TestCase):
    def test_only_selected_map_entries_become_query_planner_roles(self):
        country_map = build_adaptive_country_research_map(AdaptiveCountryMapIntent(
            request_id="REQ-1", request_version=1, product_key="product-1",
            signals=(
                signal("PL", "Poland", "production"),
                signal("IT", "Italy", "production"),
                signal("RS", "Serbia", "production", state="AI_INFERRED"),
            ),
            max_candidates_per_role=1, max_total_selected=1,
        ))
        roles = build_country_desk_roles(country_map)
        self.assertEqual(len(roles), 1)
        self.assertEqual((roles[0].country_code, roles[0].role), ("IT", "production"))

    def test_explicit_localized_names_are_preserved_without_translation(self):
        country_map = build_adaptive_country_research_map(AdaptiveCountryMapIntent(
            request_id="REQ-2", request_version=1, product_key="product-1",
            signals=(signal("PL", "Poland", "production"),),
        ))
        roles = build_country_desk_roles(
            country_map,
            localized_names=(CountryLocalizedName("PL", "pl", "Polska"),),
        )
        self.assertEqual(roles[0].name_for("pl"), "Polska")
        self.assertEqual(roles[0].name_for("de"), "Poland")

    def test_duplicate_localized_names_are_rejected(self):
        country_map = build_adaptive_country_research_map(AdaptiveCountryMapIntent(
            request_id="REQ-3", request_version=1, product_key="product-1",
            signals=(signal("PL", "Poland", "production"),),
        ))
        with self.assertRaisesRegex(ValueError, "unique per country and language"):
            build_country_desk_roles(
                country_map,
                localized_names=(
                    CountryLocalizedName("PL", "pl", "Polska"),
                    CountryLocalizedName("PL", "pl", "Polska"),
                ),
            )


if __name__ == "__main__":
    unittest.main()
