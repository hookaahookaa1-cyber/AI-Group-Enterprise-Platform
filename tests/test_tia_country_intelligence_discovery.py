"""Tests for D03 catalogue-driven TIA country intelligence planning."""
import unittest
from dataclasses import dataclass

from group_foundation.models import Scope
from group_operating_systems.research.models import (
    ResearchSource, ResearchSourceType, ResearchTrustTier, ResearchStatus,
)
from tia.discovery.country_intelligence import (
    CountryIntelligenceDiscoveryIntent, ResearchSourceCatalogueProfilePort,
    build_country_intelligence_discovery_plan,
    build_country_intelligence_query_handoff,
)
from tia.discovery.query_planner import CountryDeskResearchIntent, CountryRole, LocalizedQueryTerms


SCOPE = Scope(group_id="g1", company_id="c1", business_id="b1")
NOW = "2026-12-26T12:00:00Z"


def source(*, source_id="s1", version=2, status=ResearchStatus.REVIEWED, scope=SCOPE):
    return ResearchSource(
        source_id=source_id, scope=scope, name="Official agriculture registry",
        source_type=ResearchSourceType.OFFICIAL_REGISTRY,
        trust_tier=ResearchTrustTier.TIER_1,
        source_locator=f"https://{source_id}.example", permitted_use="research",
        terms_ref="terms", license_ref="license", access_policy_ref="access",
        robots_policy_ref="robots", retrieval_mode="manual", rate_limit_per_minute=10,
        created_by="owner", created_at="2026-12-01T00:00:00Z",
        status=status, reviewed_by="reviewer",
        reviewed_at="2026-12-02T00:00:00Z", version=version,
    )


@dataclass(frozen=True)
class CatalogueProfileFixture:
    source_id: str
    source_version: int
    scope: Scope
    canonical_domain: str
    jurisdictions: tuple[str, ...]
    languages: tuple[str, ...]
    commodity_categories: tuple[str, ...]
    source_categories: tuple[str, ...]
    profile_version: int
    review_due_at: str

    def validate_source_binding(self, source_record):
        if (
            source_record.source_id != self.source_id
            or source_record.version != self.source_version
            or source_record.scope != self.scope
            or source_record.source_locator != f"https://{self.canonical_domain}"
        ):
            raise ValueError("catalogue profile does not bind the exact current D03 source version, scope and domain")

    def matches(self, *, jurisdiction, language, commodity_category, source_category):
        return (
            jurisdiction in self.jurisdictions
            and language in self.languages
            and commodity_category in self.commodity_categories
            and source_category in self.source_categories
        )


def profile(*, source_id="s1", source_version=2, jurisdictions=("pl", "eg"),
            languages=("en", "pl"), commodities=("fresh-fruit",),
            categories=("official_export_portal",), due="2027-01-26T00:00:00Z",
            version=1):
    return CatalogueProfileFixture(
        source_id=source_id, source_version=source_version, scope=SCOPE,
        canonical_domain=f"{source_id}.example",
        jurisdictions=jurisdictions, languages=languages,
        commodity_categories=commodities, source_categories=categories,
        profile_version=version, review_due_at=due,
    )

def intent(*, roles=None, categories=("official_export_portal",), languages=("en",), scope=SCOPE, max_targets=500):
    return CountryIntelligenceDiscoveryIntent(
        request_id="REQ-1", request_version=1, product_key="fresh-apples",
        scope=scope, commodity_categories=("fresh-fruit",),
        source_categories=categories, languages=languages,
        selected_country_roles=roles or (CountryRole("PL", "Poland", "production"),),
        max_source_targets=max_targets,
    )


class CountryIntelligenceDiscoveryTests(unittest.TestCase):
    def test_adaptive_country_role_taxonomy_is_accepted_by_query_planner(self):
        roles = (
            "origin", "production", "processing", "export_market",
            "supplier_market", "buyer_market", "destination", "transit",
            "logistics_hub",
        )
        for role in roles:
            with self.subTest(role=role):
                self.assertEqual(CountryRole("PL", "Poland", role).role, role)

    def test_matches_exact_country_role_language_commodity_and_source_category(self):
        plan = build_country_intelligence_discovery_plan(
            intent(), profiles=(profile(),), sources=(source(),), now=NOW,
        )
        self.assertEqual(len(plan.targets), 1)
        target = plan.targets[0]
        self.assertEqual((target.country_code, target.country_role), ("PL", "production"))
        self.assertEqual(target.source_id, "s1")
        self.assertEqual(plan.coverage_denominator, 1)
        self.assertEqual((plan.covered_cells, plan.uncovered_cells), (1, 0))

    def test_unmapped_catalogue_jurisdiction_is_only_an_exploratory_lead(self):
        plan = build_country_intelligence_discovery_plan(
            intent(), profiles=(profile(),), sources=(source(),), now=NOW,
        )
        self.assertEqual(len(plan.unmapped_country_leads), 1)
        lead = plan.unmapped_country_leads[0]
        self.assertEqual(lead.country_code, "EG")
        self.assertEqual(lead.disposition, "exploratory_country_lead")
        self.assertFalse(hasattr(lead, "country_role"))

    def test_stale_profile_remains_uncovered_and_is_not_selected(self):
        plan = build_country_intelligence_discovery_plan(
            intent(), profiles=(profile(due="2026-12-26T11:59:59Z"),),
            sources=(source(),), now=NOW,
        )
        self.assertEqual(plan.targets, ())
        self.assertEqual(plan.covered_cells, 0)
        self.assertEqual(plan.uncovered_cells, 1)

    def test_non_reviewed_source_is_not_selected(self):
        plan = build_country_intelligence_discovery_plan(
            intent(), profiles=(profile(),), sources=(source(status=ResearchStatus.DRAFT),), now=NOW,
        )
        self.assertEqual(plan.targets, ())
        self.assertEqual(plan.uncovered_cells, 1)

    def test_rejects_profile_bound_to_wrong_source_version(self):
        with self.assertRaisesRegex(ValueError, "exact current D03 source version"):
            build_country_intelligence_discovery_plan(
                intent(), profiles=(profile(source_version=1),),
                sources=(source(version=2),), now=NOW,
            )

    def test_rejects_cross_scope_catalogue_source(self):
        other = Scope(group_id="other")
        with self.assertRaisesRegex(ValueError, "outside the exact request Foundation scope"):
            build_country_intelligence_discovery_plan(
                intent(scope=other), profiles=(profile(),), sources=(source(),), now=NOW,
            )

    def test_catalogue_language_cells_are_scoped_to_each_country_official_languages(self):
        roles = (
            CountryRole("PL", "Poland", "origin", (("pl", "Polska"), ("en", "Poland"))),
            CountryRole("EG", "Egypt", "destination", (("ar", "مصر"), ("en", "Egypt"))),
        )
        plan = build_country_intelligence_discovery_plan(
            intent(
                roles=roles, languages=("en", "pl", "ar"),
            ),
            profiles=(profile(languages=("en", "pl", "ar")),),
            sources=(source(),), now=NOW,
        )
        cells = {(item.country_code, item.language) for item in plan.coverage}
        self.assertEqual(cells, {
            ("PL", "en"), ("PL", "pl"), ("EG", "en"), ("EG", "ar"),
        })
        self.assertEqual(len(plan.targets), 4)

    def test_reports_missing_language_or_category_as_uncovered(self):
        plan = build_country_intelligence_discovery_plan(
            intent(
                roles=(CountryRole("DE", "Germany", "production", (("de", "Deutschland"),)),),
                languages=("de",),
            ),
            profiles=(profile(),), sources=(source(),), now=NOW,
        )
        self.assertEqual(plan.targets, ())
        self.assertEqual(plan.coverage[0].disposition, "no_eligible_catalogue_source")

    def test_target_budget_fails_closed_without_silent_truncation(self):
        with self.assertRaisesRegex(ValueError, "no silent truncation"):
            build_country_intelligence_discovery_plan(
                intent(roles=(
                    CountryRole("PL", "Poland", "production"),
                    CountryRole("PL", "Poland", "processing"),
                ), max_targets=1),
                profiles=(profile(),), sources=(source(),), now=NOW,
                # Both country roles match the same catalogue source.
            )

    def test_handoff_builds_queries_for_explicit_frontier_and_reports_catalogue_coverage(self):
        discovery = build_country_intelligence_discovery_plan(
            intent(), profiles=(profile(),), sources=(source(),), now=NOW,
        )
        research = CountryDeskResearchIntent(
            request_id="REQ-1", request_version=1, product_name="apples",
            country_roles=(CountryRole("PL", "Poland", "production"),),
            localized_terms=(LocalizedQueryTerms(
                language="en", product_terms=("fresh apples",),
                supplier_terms=("exporter",),
                source_category_terms=(("official_export_portal", ("official export portal",)),),
            ),),
            source_categories=("official_export_portal",),
            max_queries=10,
        )
        handoff = build_country_intelligence_query_handoff(
            discovery, research_intent=research,
        )
        self.assertEqual(handoff.source_target_count, 1)
        self.assertEqual(handoff.unique_query_cell_count, 1)
        self.assertEqual(handoff.catalogue_covered_query_cell_count, 1)
        self.assertEqual(len(handoff.query_plan.queries), 1)
        query = handoff.query_plan.queries[0]
        self.assertEqual((query.country_code, query.country_role, query.language),
                         ("PL", "production", "en"))
        self.assertIn("official export portal", query.query_text)

    def test_handoff_keeps_search_discovery_running_without_any_catalogue_source(self):
        discovery = build_country_intelligence_discovery_plan(
            intent(), profiles=(), sources=(), now=NOW,
        )
        research = CountryDeskResearchIntent(
            request_id="REQ-1", request_version=1, product_name="apples",
            country_roles=(CountryRole("PL", "Poland", "production"),),
            localized_terms=(LocalizedQueryTerms(
                language="en", product_terms=("fresh apples",),
                supplier_terms=("exporter",),
                source_category_terms=(("official_export_portal", ("official export portal",)),),
            ),),
            source_categories=("official_export_portal",),
            max_queries=10,
        )
        self.assertEqual(discovery.targets, ())
        self.assertEqual(discovery.uncovered_cells, 1)
        handoff = build_country_intelligence_query_handoff(
            discovery, research_intent=research,
        )
        self.assertEqual(handoff.source_target_count, 0)
        self.assertEqual(handoff.catalogue_covered_query_cell_count, 0)
        self.assertEqual(handoff.unique_query_cell_count, 1)
        self.assertEqual(len(handoff.query_plan.queries), 1)
        self.assertIn("fresh apples", handoff.query_plan.queries[0].query_text)

    def test_handoff_fails_closed_when_localized_category_terms_are_missing(self):
        discovery = build_country_intelligence_discovery_plan(
            intent(), profiles=(profile(),), sources=(source(),), now=NOW,
        )
        research = CountryDeskResearchIntent(
            request_id="REQ-1", request_version=1, product_name="apples",
            country_roles=(CountryRole("PL", "Poland", "production"),),
            localized_terms=(LocalizedQueryTerms(
                language="en", product_terms=("fresh apples",),
                supplier_terms=("exporter",), source_category_terms=(),
            ),),
            source_categories=("official_export_portal",),
            max_queries=10,
        )
        with self.assertRaisesRegex(ValueError, "localized source-category terms are missing"):
            build_country_intelligence_query_handoff(
                discovery, research_intent=research,
            )

    def test_digest_is_deterministic(self):
        first = build_country_intelligence_discovery_plan(
            intent(), profiles=(profile(),), sources=(source(),), now=NOW,
        )
        second = build_country_intelligence_discovery_plan(
            intent(), profiles=(profile(),), sources=(source(),), now=NOW,
        )
        self.assertEqual(first.content_digest, second.content_digest)


if __name__ == "__main__":
    unittest.main()
