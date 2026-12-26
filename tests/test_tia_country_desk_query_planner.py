"""Tests for deterministic country-desk research query planning."""

import unittest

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
            CountryRole("EG", "Egypt", "destination", (("ar", "مصر"), ("en", "Egypt"))),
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
                language="ar",
                product_terms=("تفاح طازج",),
                supplier_terms=("مُصدّر", "منتج", "محطة تعبئة"),
                source_category_terms=(
                    ("official_export_portal", ("بوابة التصدير الرسمية",)),
                    ("business_registry", ("السجل التجاري",)),
                    ("agriculture_authority", ("وزارة الزراعة",)),
                    ("chamber_or_association", ("غرفة التجارة",)),
                    ("producer_packer_exporter", ("منتج", "محطة تعبئة", "مُصدّر")),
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
        self.assertEqual({q.language for q in plan.queries}, {"pl", "ar", "en"})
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
        arabic_egypt = next(q for q in plan.queries if q.language == "ar" and q.country_code == "EG")
        self.assertIn("مصر", arabic_egypt.query_text)
        self.assertIn("تفاح طازج", arabic_egypt.query_text)
        self.assertFalse(any(q.language == "pl" and q.country_code == "EG" for q in plan.queries))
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
        self.assertEqual(len(plan.queries), 1)
        self.assertTrue(all(q.source_category == "business_registry" for q in plan.queries))
        self.assertTrue(all(q.language == "pl" and q.country_code == "PL" for q in plan.queries))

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


if __name__ == "__main__":
    unittest.main()
