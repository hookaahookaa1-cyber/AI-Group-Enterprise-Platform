"""Governed ISO country, CLDR language and product reference data tests."""
import unittest
from dataclasses import replace

from tia.discovery.research_desk_inputs import build_tia_research_desk_inputs_provider
from tia.discovery.research_desk_reference_data import (
    BabelCountryReferenceRegistry, BabelTIAResearchDeskReferenceDataProvider,
    ProductReferenceBundle,
)
from tia.products.models import (
    ProductServiceAlias, ProductServiceAliasMatchState,
    ProductServiceClassification, ProductServiceClassificationState,
    ProductServiceIdentity, ProductServiceKind,
)
from tests.test_tia_country_evidence_projection import NOW, SCOPE
from tests.test_tia_research_desk_orchestrator import request


class ProductReferenceProvider:
    def __init__(self, bundle):
        self.bundle = bundle
        self.calls = []

    def resolve(self, request, *, now):
        self.calls.append((request, now))
        return self.bundle


class GovernedCountryProductReferenceDataTests(unittest.TestCase):
    def test_country_registry_resolves_exact_iso_names_and_codes_and_rejects_ambiguous_names(self):
        registry = BabelCountryReferenceRegistry()
        self.assertEqual(registry.resolve_country("Poland").country_code, "PL")
        self.assertEqual(registry.resolve_country("PL").country_code, "PL")
        self.assertEqual(registry.resolve_country("Egypt").country_code, "EG")
        self.assertIsNone(registry.resolve_country("Congo"))
        self.assertIsNone(registry.resolve_country("not-a-country"))

    def test_country_registry_uses_cldr_official_languages_and_localized_country_names(self):
        registry = BabelCountryReferenceRegistry()
        self.assertIn("pl", registry.languages_for_country("PL"))
        self.assertIn("ar", registry.languages_for_country("EG"))
        self.assertEqual(registry.localized_country_name("PL", "pl"), "Polska")
        self.assertEqual(registry.localized_country_name("EG", "ar"), "مصر")

    def test_reference_provider_builds_explicit_roles_and_local_language_packs_without_guessing_target_role(self):
        supplied_request = replace(
            request(),
            origin_countries=("Poland",),
            destination_country="Egypt",
            target_countries=("Egypt",),
        )
        provider = BabelTIAResearchDeskReferenceDataProvider()
        reference = provider.load(supplied_request, now=NOW)
        roles = {(item.country_code, item.role) for item in reference.explicit_constraints}
        self.assertEqual(roles, {("PL", "origin"), ("EG", "destination")})
        languages = {item.language for item in reference.localized_terms}
        self.assertTrue({"en", "pl", "ar"}.issubset(languages))
        country_names = {(item.country_code, item.language, item.localized_name) for item in reference.localized_country_names}
        self.assertIn(("PL", "pl", "Polska"), country_names)
        self.assertIn(("EG", "ar", "مصر"), country_names)
        self.assertIn("AMBIGUOUS_TARGET_COUNTRIES_NOT_ROLE_ASSIGNED", {i.code for i in reference.input_issues})
        self.assertIn("PRODUCT_IDENTITY_REQUEST_SCOPED", {i.code for i in reference.input_issues})
        self.assertIn("PRODUCT_TAXONOMY_UNCLASSIFIED", {i.code for i in reference.input_issues})
        self.assertIn("LOCAL_PRODUCT_ALIAS_MISSING", {i.code for i in reference.input_issues})

    def test_unknown_country_is_not_guessed_and_other_explicit_roles_are_preserved(self):
        supplied_request = replace(
            request(), origin_countries=("Atlantis", "Poland"),
            destination_country="Egypt",
        )
        reference = BabelTIAResearchDeskReferenceDataProvider().load(supplied_request, now=NOW)
        roles = {(item.country_code, item.role) for item in reference.explicit_constraints}
        self.assertEqual(roles, {("PL", "origin"), ("EG", "destination")})
        self.assertIn("COUNTRY_REFERENCE_UNRESOLVED", {i.code for i in reference.input_issues})

    def test_reference_only_composition_keeps_explicit_search_inputs_and_reports_missing_d03(self):
        reference_data = BabelTIAResearchDeskReferenceDataProvider()
        inputs_provider = build_tia_research_desk_inputs_provider(
            reference_data=reference_data,
            project_links=None,
            d03_reader=None,
        )
        supplied_request = replace(
            request(), origin_countries=("Poland",), destination_country="Egypt",
        )
        inputs = inputs_provider.load(
            supplied_request, now=NOW, trusted_context=object(),
            correlation_id="corr-reference-only-1",
        )
        self.assertEqual({(item.country_code, item.role) for item in inputs.explicit_constraints}, {
            ("PL", "origin"), ("EG", "destination"),
        })
        self.assertEqual(inputs.country_market_evidence, ())
        self.assertIn("D03_RESEARCH_READ_NOT_COMPOSED", {i.code for i in inputs.input_issues})

    def test_unsupported_local_trade_vocabulary_is_reported_without_suppressing_english(self):
        supplied_request = replace(request(), origin_countries=("Bangladesh",))
        reference = BabelTIAResearchDeskReferenceDataProvider().load(supplied_request, now=NOW)
        self.assertEqual(reference.localized_terms[0].language, "en")
        self.assertIn(
            "LOCAL_TRADE_VOCABULARY_UNAVAILABLE",
            {issue.code for issue in reference.input_issues},
        )

    def test_request_scoped_product_fingerprint_changes_with_exact_specification(self):
        provider = BabelTIAResearchDeskReferenceDataProvider()
        original = request()
        changed = replace(
            original,
            product=replace(
                original.product,
                other_requirements=original.product.other_requirements + ("firmness minimum 6 kg/cm2",),
            ),
        )
        first = provider.load(original, now=NOW)
        second = provider.load(changed, now=NOW)
        self.assertTrue(first.product_key.startswith("request-product:v1:"))
        self.assertNotEqual(first.product_key, second.product_key)

    def test_confirmed_product_aliases_and_accepted_taxonomy_are_used_exactly(self):
        identity = ProductServiceIdentity(
            product_service_id="PRODUCT-APPLE-001", scope=SCOPE,
            kind=ProductServiceKind.COMMODITY, canonical_name="Fresh apples",
            source_refs=("D03:product-identity-finding",), created_by="EMP-OWNER",
            created_at=NOW,
        )
        aliases = (
            ProductServiceAlias(
                alias_id="ALIAS-PL-1", product_service_id=identity.product_service_id,
                scope=SCOPE, observed_text="jabłka", source_ref="D03:alias-finding-pl",
                evidence_refs=("EVD-PL-1",), observed_at=NOW,
                match_state=ProductServiceAliasMatchState.CONFIRMED, language="pl",
                reviewed_by="EMP-REVIEWER", reviewed_at=NOW,
            ),
            ProductServiceAlias(
                alias_id="ALIAS-AR-1", product_service_id=identity.product_service_id,
                scope=SCOPE, observed_text="تفاح", source_ref="D03:alias-finding-ar",
                evidence_refs=("EVD-AR-1",), observed_at=NOW,
                match_state=ProductServiceAliasMatchState.CONFIRMED, language="ar",
                reviewed_by="EMP-REVIEWER", reviewed_at=NOW,
            ),
        )
        classification = ProductServiceClassification(
            assertion_id="CLASS-APPLE-1", product_service_id=identity.product_service_id,
            scope=SCOPE, state=ProductServiceClassificationState.ACCEPTED,
            taxonomy_id="tia-commodity", taxonomy_version="1",
            code="fresh_fruit", label="Fresh fruit",
            source_ref="D03:classification-finding", evidence_refs=("EVD-CLASS-1",),
            assessed_by="EMP-REVIEWER", assessed_at=NOW,
        )
        product_provider = ProductReferenceProvider(
            ProductReferenceBundle(identity, aliases, (classification,)),
        )
        supplied_request = replace(
            request(), origin_countries=("Poland",), destination_country="Egypt",
        )
        reference = BabelTIAResearchDeskReferenceDataProvider(
            product_references=product_provider,
        ).load(supplied_request, now=NOW)
        self.assertEqual(reference.product_key, f"{identity.product_service_id}@v{identity.version}")
        self.assertEqual(reference.commodity_categories, ("tia-commodity@1:fresh_fruit",))
        terms = {item.language: item for item in reference.localized_terms}
        self.assertEqual(terms["pl"].product_terms, ("jabłka",))
        self.assertEqual(terms["ar"].product_terms, ("تفاح",))
        self.assertIn("Fresh apples", terms["en"].product_terms)
        self.assertNotIn("PRODUCT_IDENTITY_REQUEST_SCOPED", {i.code for i in reference.input_issues})
        self.assertNotIn("PRODUCT_TAXONOMY_UNCLASSIFIED", {i.code for i in reference.input_issues})

    def test_unreviewed_product_alias_is_not_used_as_a_localized_product_term(self):
        identity = ProductServiceIdentity(
            product_service_id="PRODUCT-APPLE-002", scope=SCOPE,
            kind=ProductServiceKind.COMMODITY, canonical_name="Fresh apples",
            source_refs=("D03:product-identity-finding",), created_by="EMP-OWNER",
            created_at=NOW,
        )
        alias = ProductServiceAlias(
            alias_id="ALIAS-PL-2", product_service_id=identity.product_service_id,
            scope=SCOPE, observed_text="jabłka", source_ref="D03:alias-finding-pl",
            evidence_refs=("EVD-PL-2",), observed_at=NOW,
            match_state=ProductServiceAliasMatchState.UNREVIEWED, language="pl",
        )
        provider = BabelTIAResearchDeskReferenceDataProvider(
            product_references=ProductReferenceProvider(ProductReferenceBundle(identity, (alias,), ())),
        )
        supplied_request = replace(request(), origin_countries=("Poland",))
        reference = provider.load(supplied_request, now=NOW)
        polish = next(item for item in reference.localized_terms if item.language == "pl")
        self.assertEqual(polish.product_terms, (supplied_request.product.product_name,))
        self.assertIn("LOCAL_PRODUCT_ALIAS_MISSING", {i.code for i in reference.input_issues})


if __name__ == "__main__":
    unittest.main()
