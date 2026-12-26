"""Tests for exact-match, versioned TIA Research Desk reference snapshots."""
import unittest
from dataclasses import replace

from group_foundation.models import Scope
from tia.discovery.query_planner import LocalizedQueryTerms
from tia.discovery.research_desk import TIAResearchDeskService
from tia.discovery.research_desk_inputs import D03BackedTIAResearchDeskInputsProvider
from tia.discovery.reference_data import (
    SnapshotTIAResearchDeskReferenceDataProvider,
    TIAProductResearchReference, TIAReferenceCountry,
    TIAResearchReferenceResolutionError, TIAResearchReferenceSnapshot,
)
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest, TradeRequestStatus
from tests.test_tia_research_desk_orchestrator import request as research_request


NOW = "2026-12-26T20:00:00Z"
SCOPE = Scope("GRP-TIA", company_id="COMP-TRADE", business_id="BUS-TIA")


def request(**overrides):
    values = dict(
        request_id="REQ-REF-1",
        scope=SCOPE,
        title="Import apples",
        buyer_mode=BuyerMode.BUYER_FIRST,
        product=ProductRequirements(product_name=" Fresh   Apples "),
        target_countries=("Egypt",),
        status=TradeRequestStatus.IN_DISCOVERY,
        version=3,
        created_by="EMP-OWNER",
        created_at="2026-12-20T10:00:00Z",
        origin_countries=("PL",),
        supplier_countries=("Poland",),
        buyer_country="EG",
        destination_country="Egypt",
        transit_countries=("DE",),
    )
    values.update(overrides)
    return TradeRequest(**values)


def snapshot(**overrides):
    countries = (
        TIAReferenceCountry(
            country_code="PL", canonical_name="Poland",
            official_languages=("pl", "en"),
            localized_names=(("pl", "Polska"),),
        ),
        TIAReferenceCountry(
            country_code="EG", canonical_name="Egypt",
            official_languages=("ar", "en"),
            localized_names=(("ar", "مصر"),),
        ),
        TIAReferenceCountry(
            country_code="DE", canonical_name="Germany",
            official_languages=("de",),
            localized_names=(("de", "Deutschland"),),
        ),
    )
    product = TIAProductResearchReference(
        product_key="fresh-apples",
        exact_names=("Fresh apples", "Apples fresh"),
        commodity_categories=("fresh_fruit",),
        localized_terms=(
            LocalizedQueryTerms(
                language="pl",
                product_terms=("jabłka",),
                supplier_terms=("producent", "eksporter"),
                source_category_terms=(
                    ("business_registry", ("rejestr firm",)),
                    ("producer_packer_exporter", ("eksporter owoców",)),
                ),
            ),
            LocalizedQueryTerms(
                language="en",
                product_terms=("fresh apples",),
                supplier_terms=("producer", "exporter"),
                source_category_terms=(
                    ("business_registry", ("business register",)),
                    ("producer_packer_exporter", ("fruit exporter",)),
                ),
            ),
        ),
    )
    values = dict(
        snapshot_id="TIA-REF-2026-12",
        version=2,
        status="approved",
        countries=countries,
        products=(product,),
        source_refs=("official-country-register:v2026", "owner-product-lexicon:v2"),
        approved_by="EMP-OWNER",
        approval_ref="owner-approval:TIA-REF-2026-12",
        approved_at="2026-12-20T00:00:00Z",
        review_due_at="2027-01-20T00:00:00Z",
    )
    values.update(overrides)
    return TIAResearchReferenceSnapshot(**values)


class SnapshotTIAResearchDeskReferenceDataProviderTests(unittest.TestCase):
    def test_resolves_exact_product_and_typed_country_roles(self):
        data = SnapshotTIAResearchDeskReferenceDataProvider(snapshot()).load(
            request(), now=NOW,
        )
        self.assertEqual(data.product_key, "fresh-apples")
        self.assertEqual(data.reference_snapshot_id, "TIA-REF-2026-12")
        self.assertEqual(data.reference_snapshot_version, 2)
        self.assertEqual(
            {(item.country_code, item.role) for item in data.explicit_constraints},
            {("PL", "origin"), ("PL", "supplier_market"), ("EG", "buyer_market"),
             ("EG", "destination"), ("DE", "transit")},
        )
        self.assertEqual(data.commodity_categories, ("fresh_fruit",))
        self.assertEqual(
            data.source_categories,
            ("business_registry", "producer_packer_exporter"),
        )
        self.assertEqual(
            {(item.country_code, item.language) for item in data.localized_country_names},
            {("PL", "pl"), ("EG", "ar"), ("DE", "de")},
        )

    def test_ambiguous_target_countries_are_not_assigned_a_role(self):
        data = SnapshotTIAResearchDeskReferenceDataProvider(snapshot()).load(
            request(target_countries=("Egypt", "Poland")), now=NOW,
        )
        self.assertFalse(any(item.role == "destination" and item.country_code == "PL"
                             for item in data.explicit_constraints))
        self.assertEqual(
            sum(issue.code == "TIA_TARGET_COUNTRY_ROLE_AMBIGUOUS" for issue in data.input_issues),
            1,
        )

    def test_unresolved_explicit_country_is_preserved_as_issue_not_guessed(self):
        data = SnapshotTIAResearchDeskReferenceDataProvider(snapshot()).load(
            request(origin_countries=("Polska???",)), now=NOW,
        )
        self.assertFalse(any(item.role == "origin" for item in data.explicit_constraints))
        unresolved = [issue for issue in data.input_issues
                      if issue.code == "TIA_COUNTRY_REFERENCE_UNRESOLVED"]
        self.assertEqual(len(unresolved), 1)
        self.assertIn("Polska???", unresolved[0].detail)

    def test_missing_country_language_terms_are_visible_without_suppressing_other_languages(self):
        data = SnapshotTIAResearchDeskReferenceDataProvider(snapshot()).load(
            request(destination_country="Egypt"), now=NOW,
        )
        self.assertTrue(any(issue.code == "TIA_COUNTRY_LANGUAGE_TERMS_MISSING"
                            and "ar" in issue.detail for issue in data.input_issues))
        self.assertIn("pl", {item.language for item in data.localized_terms})
        self.assertIn("en", {item.language for item in data.localized_terms})

    def test_product_matching_is_exact_after_unicode_and_whitespace_normalization(self):
        data = SnapshotTIAResearchDeskReferenceDataProvider(snapshot()).load(
            request(product=ProductRequirements(product_name="apples fresh")), now=NOW,
        )
        self.assertEqual(data.product_key, "fresh-apples")
        with self.assertRaisesRegex(TIAResearchReferenceResolutionError, "exact alias"):
            SnapshotTIAResearchDeskReferenceDataProvider(snapshot()).load(
                request(product=ProductRequirements(product_name="green apples")), now=NOW,
            )

    def test_expired_or_unapproved_snapshot_is_rejected(self):
        expired = snapshot(review_due_at="2026-12-26T19:59:59Z")
        with self.assertRaisesRegex(TIAResearchReferenceResolutionError, "expired"):
            SnapshotTIAResearchDeskReferenceDataProvider(expired).load(request(), now=NOW)
        with self.assertRaisesRegex(ValueError, "only an approved"):
            snapshot(status="draft")

    def test_snapshot_provenance_and_reference_issues_survive_d03_inputs_and_plan(self):
        reference_provider = SnapshotTIAResearchDeskReferenceDataProvider(snapshot())

        class ProjectLinks:
            def list_for_request(self, *, request_id, scope):
                return ()

        reader = type("Reader", (), {
            "read_active_project": lambda *args, **kwargs: None,
            "list_project_findings": lambda *args, **kwargs: None,
            "list_project_evidence": lambda *args, **kwargs: None,
            "read_research_source": lambda *args, **kwargs: None,
        })()
        inputs_provider = D03BackedTIAResearchDeskInputsProvider(
            reference_data=reference_provider,
            project_links=ProjectLinks(),
            d03_reader=reader,
        )
        current_request = replace(
            research_request(), destination_country="Egypt", origin_countries=("Poland",),
        )
        service = TIAResearchDeskService(inputs_provider)
        plan = service.plan(
            current_request, now=NOW, trusted_context=object(),
            correlation_id="corr-reference-snapshot-1",
        )
        self.assertEqual(plan.reference_snapshot_id, "TIA-REF-2026-12")
        self.assertEqual(plan.reference_snapshot_version, 2)
        self.assertTrue(any(issue.code == "TIA_TARGET_COUNTRY_ROLE_AMBIGUOUS"
                            for issue in plan.input_issues))
        self.assertEqual(plan.disposition, "READY")
        self.assertGreater(plan.query_count, 0)

    def test_ambiguous_country_aliases_are_rejected_at_snapshot_construction(self):
        duplicate = TIAReferenceCountry(
            country_code="CZ", canonical_name="Poland",
            official_languages=("cs",),
        )
        with self.assertRaisesRegex(ValueError, "unambiguously"):
            snapshot(countries=(*snapshot().countries, duplicate))

    def test_missing_source_category_terms_fail_closed_instead_of_empty_query_plan(self):
        product = replace(
            snapshot().products[0],
            localized_terms=(
                LocalizedQueryTerms(
                    language="pl", product_terms=("jabłka",),
                    supplier_terms=("producent",), source_category_terms=(),
                ),
            ),
        )
        provider = SnapshotTIAResearchDeskReferenceDataProvider(
            snapshot(products=(product,)),
        )
        with self.assertRaisesRegex(TIAResearchReferenceResolutionError, "source-category"):
            provider.load(request(), now=NOW)


if __name__ == "__main__":
    unittest.main()
