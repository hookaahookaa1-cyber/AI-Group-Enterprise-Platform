"""Tests for deterministic country-desk research query planning."""

import unittest

from group_foundation.models import Scope
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest, TradeRequestStatus

from tia.discovery.query_planner import (
    CountryDeskResearchIntent,
    CountryRole,
    LocalizedQueryTerms,
    build_country_desk_query_plan,
)


def polish_apples_intent():
    return CountryDeskResearchIntent(
        request_id="REQ-PL-APPLES-EG-001",
        request_version=3,
        product_name="fresh apples",
        country_roles=(
            CountryRole("PL", "Poland", "origin", (("pl", "Polska"), ("en", "Poland"))),
            CountryRole("EG", "Egypt", "destination", (("pl", "Egipt"), ("en", "Egypt"))),
        ),
        localized_terms=(
            LocalizedQueryTerms(
                language="pl",
                product_terms=("jabłka świeże", "jabłka deserowe"),
                supplier_terms=("eksporter", "producent", "grupa producencka"),
                source_category_terms=(
                    ("official_export_portal", ("eksport rolno-spożywczy", "portal eksportowy")),
                    ("business_registry", ("rejestr przedsiębiorców",)),
                    ("agriculture_authority", ("inspekcja jakości handlowej",)),
                    ("chamber_or_association", ("izba gospodarcza", "stowarzyszenie sadowników")),
                    ("producer_packer_exporter", ("sortownia owoców", "pakowalnia jabłek")),
                ),
            ),
            LocalizedQueryTerms(
                language="en",
                product_terms=("dessert apples",),
                supplier_terms=("apple exporter", "apple packhouse"),
                source_category_terms=(
                    ("official_export_portal", ("official agricultural export portal",)),
                    ("business_registry", ("company register",)),
                    ("agriculture_authority", ("agriculture authority",)),
                    ("chamber_or_association", ("fruit growers association",)),
                    ("producer_packer_exporter", ("apple producer packer exporter",)),
                ),
            ),
        ),
        specification_terms=("fresh market", "export packing"),
        max_queries=20,
    )


class CountryDeskQueryPlannerTests(unittest.TestCase):
    def test_builds_polish_and_english_queries_for_each_country_role_and_source_class(self):
        plan = build_country_desk_query_plan(polish_apples_intent())
        self.assertEqual(plan.request_id, "REQ-PL-APPLES-EG-001")
        self.assertEqual(plan.request_version, 3)
        self.assertEqual(len(plan.queries), 20)
        self.assertEqual({q.language for q in plan.queries}, {"pl", "en"})
        self.assertEqual({q.country_code for q in plan.queries}, {"PL", "EG"})
        self.assertEqual({q.country_role for q in plan.queries}, {"origin", "destination"})
        self.assertEqual(
            {q.source_category for q in plan.queries},
            {
                "official_export_portal", "business_registry", "agriculture_authority",
                "chamber_or_association", "producer_packer_exporter",
            },
        )
        polish = next(q for q in plan.queries if q.language == "pl" and q.country_code == "PL")
        self.assertIn("jabłka świeże", polish.query_text)
        self.assertIn("Polska", polish.query_text)
        english = next(q for q in plan.queries if q.language == "en" and q.country_code == "PL")
        self.assertIn("Poland", english.query_text)
        polish_egypt = next(q for q in plan.queries if q.language == "pl" and q.country_code == "EG")
        self.assertIn("Egipt", polish_egypt.query_text)
        self.assertIn("rejestr przedsiębiorców", next(
            q for q in plan.queries if q.source_category == "business_registry" and q.language == "pl"
        ).query_text)

    def test_plan_is_deterministic_and_digest_changes_with_request_version(self):
        intent = polish_apples_intent()
        first = build_country_desk_query_plan(intent)
        second = build_country_desk_query_plan(intent)
        self.assertEqual(first, second)
        changed = build_country_desk_query_plan(
            CountryDeskResearchIntent(
                request_id=intent.request_id,
                request_version=4,
                product_name=intent.product_name,
                country_roles=intent.country_roles,
                localized_terms=intent.localized_terms,
                specification_terms=intent.specification_terms,
                max_queries=intent.max_queries,
            )
        )
        self.assertNotEqual(first.content_digest, changed.content_digest)

    def test_query_ids_are_unique(self):
        plan = build_country_desk_query_plan(polish_apples_intent())
        self.assertEqual(len({q.query_id for q in plan.queries}), len(plan.queries))

    def test_does_not_invent_translations_or_missing_source_category_terms(self):
        intent = polish_apples_intent()
        reduced = CountryDeskResearchIntent(
            request_id=intent.request_id,
            request_version=intent.request_version,
            product_name=intent.product_name,
            country_roles=intent.country_roles,
            localized_terms=(
                LocalizedQueryTerms(
                    language="pl",
                    product_terms=("jabłka",),
                    supplier_terms=("eksporter",),
                    source_category_terms=(("business_registry", ("rejestr firm",)),),
                ),
            ),
            source_categories=("business_registry", "official_export_portal"),
        )
        plan = build_country_desk_query_plan(reduced)
        self.assertEqual(len(plan.queries), 2)
        self.assertTrue(all(q.source_category == "business_registry" for q in plan.queries))
        self.assertTrue(all(q.language == "pl" for q in plan.queries))

    def test_rejects_query_explosion_instead_of_silently_truncating(self):
        intent = polish_apples_intent()
        bounded = CountryDeskResearchIntent(
            request_id=intent.request_id,
            request_version=intent.request_version,
            product_name=intent.product_name,
            country_roles=intent.country_roles,
            localized_terms=intent.localized_terms,
            specification_terms=intent.specification_terms,
            max_queries=10,
        )
        with self.assertRaisesRegex(ValueError, "exceeds max_queries"):
            build_country_desk_query_plan(bounded)

    def test_rejects_duplicate_languages_and_country_roles(self):
        intent = polish_apples_intent()
        with self.assertRaisesRegex(ValueError, "language"):
            CountryDeskResearchIntent(
                request_id="REQ-1", request_version=1, product_name="apples",
                country_roles=intent.country_roles,
                localized_terms=(intent.localized_terms[0], intent.localized_terms[0]),
            )
        with self.assertRaisesRegex(ValueError, "country role"):
            CountryDeskResearchIntent(
                request_id="REQ-1", request_version=1, product_name="apples",
                country_roles=(intent.country_roles[0], intent.country_roles[0]),
                localized_terms=(intent.localized_terms[0],),
            )

    def test_rejects_unknown_country_role_and_bad_language_tag(self):
        with self.assertRaisesRegex(ValueError, "country role"):
            CountryRole("PL", "Polska", "exporter")
        with self.assertRaisesRegex(ValueError, "language"):
            LocalizedQueryTerms(
                language="Polish", product_terms=("jabłka",), supplier_terms=("eksporter",),
                source_category_terms=(("business_registry", ("rejestr",)),),
            )


from tia.discovery.exploratory_query_planner import (
    ExploratoryCountryDeskIntent,
    ExploratoryCountryHint,
    ExploratoryLocalizedTerms,
    build_exploratory_country_desk_plan,
    exploratory_intent_from_trade_request,
)


class ExploratoryCountryDeskQueryPlannerTests(unittest.TestCase):
    def test_preserves_unresolved_user_country_and_builds_generic_category_query(self):
        intent = ExploratoryCountryDeskIntent(
            request_id="REQ-RAW-COUNTRY", request_version=1,
            product_text="Fresh apples",
            country_hints=(ExploratoryCountryHint(original_text="مصر"),),
            source_categories=("business_registry",),
            specification_terms=("premium export grade",),
        )
        plan = build_exploratory_country_desk_plan(intent)
        self.assertEqual(len(plan.queries), 1)
        query = plan.queries[0]
        self.assertEqual(query.country_text, "مصر")
        self.assertIsNone(query.country_code_hint)
        self.assertIsNone(query.country_role_hint)
        self.assertIsNone(query.language)
        self.assertEqual(query.exploratory_disposition, "UNKNOWN_EXPLORATORY")
        self.assertIn("COUNTRY_IDENTITY_UNRESOLVED", query.reason_codes)
        self.assertIn("ROLE_AMBIGUOUS", query.reason_codes)
        self.assertIn("LANGUAGE_UNRESOLVED", query.reason_codes)
        self.assertIn("SOURCE_TERM_GENERIC_FALLBACK", query.reason_codes)
        self.assertIn("business registry", query.query_text)
        self.assertIn("premium export grade", query.query_text)
        self.assertEqual(query.source_terms, ())

    def test_user_supplied_raw_country_and_language_pack_remain_exploratory(self):
        intent = ExploratoryCountryDeskIntent(
            request_id="REQ-USER-INPUT", request_version=2,
            product_text="industrial pumps",
            country_hints=(ExploratoryCountryHint(
                original_text="Poland", role_hint="supplier_market",
                evidence_state="USER_PROVIDED", producer="trade-request",
            ),),
            source_categories=("business_registry",),
            localized_terms=(ExploratoryLocalizedTerms(
                language="pl", product_terms=("pompy przemysłowe",),
                supplier_terms=("producent",),
                source_category_terms=(("business_registry", ("rejestr przedsiębiorców",)),),
                evidence_state="USER_PROVIDED", producer="user-approved-terms",
            ),),
        )
        query = build_exploratory_country_desk_plan(intent).queries[0]
        self.assertEqual(query.exploratory_disposition, "USER_SUPPLIED_EXPLORATORY")
        self.assertEqual(query.language, "pl")
        self.assertIn("pompy przemysłowe", query.query_text)
        self.assertIn("rejestr przedsiębiorców", query.query_text)
        self.assertIn("COUNTRY_IDENTITY_UNRESOLVED", query.reason_codes)

    def test_ai_inferred_terms_and_country_never_become_verified(self):
        intent = ExploratoryCountryDeskIntent(
            request_id="REQ-AI-HYPOTHESIS", request_version=1,
            product_text="fresh apples",
            country_hints=(ExploratoryCountryHint(
                original_text="Polska", role_hint="production",
                evidence_state="AI_INFERRED", producer="agent:language-country-proposal",
                confidence=0.72,
            ),),
            source_categories=("producer_packer_exporter",),
            localized_terms=(ExploratoryLocalizedTerms(
                language="pl", product_terms=("jabłka świeże",),
                supplier_terms=("sadownik", "pakowalnia"),
                evidence_state="AI_INFERRED", producer="model:proposal-v1",
                confidence=0.81,
            ),),
        )
        query = build_exploratory_country_desk_plan(intent).queries[0]
        self.assertEqual(query.exploratory_disposition, "AI_INFERRED_EXPLORATORY")
        self.assertIn("COUNTRY_AI_INFERRED", query.reason_codes)
        self.assertIn("TERMS_AI_INFERRED", query.reason_codes)
        self.assertEqual(query.country_evidence_state, "AI_INFERRED")
        self.assertEqual(query.terms_evidence_state, "AI_INFERRED")

    def test_empty_country_frontier_is_reported_without_fabricating_queries(self):
        plan = build_exploratory_country_desk_plan(ExploratoryCountryDeskIntent(
            request_id="REQ-NO-COUNTRY", request_version=1,
            product_text="Fresh apples", country_hints=(),
            source_categories=("business_registry",),
        ))
        self.assertEqual(plan.queries, ())
        self.assertEqual(plan.uncovered_reasons, ("COUNTRY_FRONTIER_EMPTY",))

    def test_exploratory_plan_is_deterministic_and_request_version_bound(self):
        intent = ExploratoryCountryDeskIntent(
            request_id="REQ-DIGEST", request_version=1,
            product_text="Fresh apples",
            country_hints=(ExploratoryCountryHint(original_text="Egypt"),),
            source_categories=("business_registry",),
        )
        first = build_exploratory_country_desk_plan(intent)
        self.assertEqual(first, build_exploratory_country_desk_plan(intent))
        changed = build_exploratory_country_desk_plan(ExploratoryCountryDeskIntent(
            request_id="REQ-DIGEST", request_version=2,
            product_text="Fresh apples",
            country_hints=intent.country_hints,
            source_categories=intent.source_categories,
        ))
        self.assertNotEqual(first.content_digest, changed.content_digest)

    def test_exploratory_query_budget_is_enforced(self):
        with self.assertRaisesRegex(ValueError, "exceeds max_queries"):
            build_exploratory_country_desk_plan(ExploratoryCountryDeskIntent(
                request_id="REQ-BOUNDED", request_version=1,
                product_text="Fresh apples",
                country_hints=(
                    ExploratoryCountryHint(original_text="Egypt"),
                    ExploratoryCountryHint(original_text="Poland"),
                ),
                source_categories=("business_registry", "producer_packer_exporter"),
                max_queries=3,
            ))


    def test_raw_trade_request_builds_exploratory_frontier_without_reference_snapshot(self):
        request = TradeRequest(
            request_id="REQ-RAW-TRADE-INPUT",
            scope=Scope("group-1", company_id="company-1", business_id="business-1"),
            title="Find industrial pumps",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements(
                product_name="industrial water pumps",
                grade_or_intended_use="industrial duty",
                other_requirements=("corrosion resistant",),
            ),
            target_countries=("Egypt",),
            supplier_countries=("Poland",),
            origin_countries=("Germany",),
            buyer_country="UAE",
            destination_country="Egypt",
            transit_countries=("Turkey",),
            status=TradeRequestStatus.IN_DISCOVERY,
            version=7,
            created_by="owner",
            created_at="2026-12-26T00:00:00Z",
        )
        intent = exploratory_intent_from_trade_request(
            request, source_categories=("business_registry",),
        )
        self.assertEqual(intent.product_text, "industrial water pumps")
        self.assertIn("grade or intended use: industrial duty", intent.specification_terms)
        self.assertIn("corrosion resistant", intent.specification_terms)
        self.assertEqual(
            {(item.original_text, item.role_hint) for item in intent.country_hints},
            {
                ("Germany", "origin"),
                ("Poland", "supplier_market"),
                ("UAE", "buyer_market"),
                ("Egypt", "destination"),
                ("Turkey", "transit"),
                ("Egypt", None),
            },
        )
        plan = build_exploratory_country_desk_plan(intent)
        self.assertEqual(len(plan.queries), 6)
        self.assertTrue(all(item.product_terms[0] == "industrial water pumps" for item in plan.queries))
        ambiguous = next(item for item in plan.queries if item.country_text == "Egypt" and item.country_role_hint is None)
        self.assertIn("ROLE_AMBIGUOUS", ambiguous.reason_codes)
        self.assertEqual(ambiguous.country_evidence_state, "USER_PROVIDED")



if __name__ == "__main__":
    unittest.main()
