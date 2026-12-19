"""Acceptance tests for progressive product-family requirements."""
from dataclasses import replace
from decimal import Decimal
import sqlite3
import unittest

from tia.requests.models import OperationalModule, ProductRequirements, RequestStage, TradeType
from tia.requests.sqlite_repository import SQLiteTradeRequestRepository
from tia.requests.progressive_requirements import (
    apply_requirement_updates,
    assess_product_requirements,
    identify_product_family,
)
from tests.test_tia_trade_requests import sample_request


class ProgressiveProductRequirementTests(unittest.TestCase):
    def test_initial_discovery_never_waits_for_product_family_details(self):
        for name in ("Crude Fish Oil", "Thermal Coal", "Polish Apples"):
            request = sample_request(product=ProductRequirements(name))
            result = assess_product_requirements(request, stage=RequestStage.INITIAL_DISCOVERY)
            self.assertTrue(result.is_ready_for_stage)
            self.assertEqual(result.missing_fields, ())
            self.assertEqual(result.clarification_questions, ())

    def test_fish_oil_matching_requests_quality_inputs_without_blocking_discovery(self):
        request = sample_request(product=ProductRequirements("Crude Fish Oil"))
        result = assess_product_requirements(request, stage=RequestStage.PRODUCT_MATCHING)
        self.assertEqual(result.product_family, "crude_fish_oil")
        self.assertEqual(
            result.missing_fields,
            ("grade_or_intended_use", "epa_dha_min_pct", "ffa_max_pct", "totox_max"),
        )
        self.assertEqual(len(result.clarification_questions), 4)

    def test_coal_matching_and_qualification_have_separate_requirements(self):
        request = sample_request(
            product=ProductRequirements("Thermal Coal"),
            destination_country=None,
        )
        matching = assess_product_requirements(request, stage=RequestStage.PRODUCT_MATCHING)
        qualification = assess_product_requirements(request, stage=RequestStage.COMMERCIAL_QUALIFICATION)
        self.assertEqual(
            matching.missing_fields,
            ("grade_or_intended_use", "gross_calorific_value", "sulfur_max_pct", "ash_max_pct", "moisture_max_pct"),
        )
        self.assertEqual(qualification.missing_fields, ("destination_country",))

    def test_apples_require_variety_grade_packaging_and_season_only_at_matching(self):
        request = sample_request(product=ProductRequirements("Polish Apples"))
        result = assess_product_requirements(request, stage=RequestStage.PRODUCT_MATCHING)
        self.assertEqual(
            result.missing_fields,
            ("variety", "grade_or_intended_use", "packaging", "harvest_season"),
        )

    def test_unknown_product_family_does_not_receive_invented_profile(self):
        request = sample_request(product=ProductRequirements("Industrial Mineral X"))
        result = assess_product_requirements(request, stage=RequestStage.PRODUCT_MATCHING)
        self.assertEqual(result.product_family, "general")
        self.assertTrue(result.is_ready_for_stage)

    def test_requirement_update_creates_next_immutable_version(self):
        request = sample_request(product=ProductRequirements("Polish Apples"))
        updated = apply_requirement_updates(
            request,
            expected_version=1,
            changes={"variety": "Gala", "packaging": "18 kg cartons"},
            occurred_at="2026-12-15T22:00:00Z",
        )
        self.assertEqual(request.version, 1)
        self.assertEqual(updated.version, 2)
        self.assertEqual(updated.updated_at, "2026-12-15T22:00:00Z")
        self.assertIn("tia.requirement.variety=Gala", updated.product.other_requirements)
        self.assertIn("tia.requirement.packaging=18 kg cartons", updated.product.other_requirements)
        matching = assess_product_requirements(updated, stage=RequestStage.PRODUCT_MATCHING)
        self.assertEqual(matching.missing_fields, ("grade_or_intended_use", "harvest_season"))

    def test_stale_or_unsupported_requirement_changes_fail_closed(self):
        request = sample_request(product=ProductRequirements("Polish Apples"))
        with self.assertRaisesRegex(ValueError, "stale"):
            apply_requirement_updates(
                request, expected_version=2, changes={"variety": "Gala"},
                occurred_at="2026-12-15T22:00:00Z",
            )
        with self.assertRaisesRegex(ValueError, "unsupported"):
            apply_requirement_updates(
                request, expected_version=1, changes={"epa_dha_min_pct": "25"},
                occurred_at="2026-12-15T22:00:00Z",
            )

    def test_expected_version_rejects_non_integer_values(self):
        request = sample_request(product=ProductRequirements("Polish Apples"))
        for invalid_version in (1.0, True, "1"):
            with self.subTest(expected_version=invalid_version):
                with self.assertRaisesRegex(ValueError, "expected_version must be an integer"):
                    apply_requirement_updates(
                        request, expected_version=invalid_version,
                        changes={"variety": "Gala"},
                        occurred_at="2026-12-18T22:00:00Z",
                    )

    def test_changing_an_existing_requirement_requires_reason_or_evidence_reference(self):
        request = sample_request(product=ProductRequirements(
            "Polish Apples", other_requirements=("tia.requirement.variety=Gala",),
        ))
        with self.assertRaisesRegex(ValueError, "requires change_reason or evidence_reference"):
            apply_requirement_updates(
                request, expected_version=1, changes={"variety": "Fuji"},
                occurred_at="2026-12-15T22:00:00Z",
            )

        with_reason = apply_requirement_updates(
            request, expected_version=1, changes={"variety": "Fuji"},
            occurred_at="2026-12-15T22:00:00Z",
            change_reason="Buyer revised the required variety.",
        )
        self.assertIn("tia.requirement.variety=Fuji", with_reason.product.other_requirements)
        self.assertEqual(request.product.other_requirements, ("tia.requirement.variety=Gala",))

        with_evidence = apply_requirement_updates(
            request, expected_version=1, changes={"variety": "Fuji"},
            occurred_at="2026-12-15T22:00:00Z",
            evidence_reference="evidence://buyer-specification/revision-2",
        )
        self.assertEqual(with_evidence.version, 2)

        with self.assertRaisesRegex(ValueError, "evidence_reference must be non-empty"):
            apply_requirement_updates(
                request, expected_version=1, changes={"variety": "Fuji"},
                occurred_at="2026-12-15T22:00:00Z",
                change_reason="Buyer revised the specification.",
                evidence_reference="   ",
            )

    def test_existing_base_product_field_revision_also_requires_rationale(self):
        request = sample_request(product=ProductRequirements(
            "Crude Fish Oil", grade_or_intended_use="Food-grade",
        ))
        with self.assertRaisesRegex(ValueError, "requires change_reason or evidence_reference"):
            apply_requirement_updates(
                request, expected_version=1,
                changes={"grade_or_intended_use": "Feed-grade"},
                occurred_at="2026-12-15T22:00:00Z",
            )


    def test_geography_requirements_cannot_be_written_as_product_attributes(self):
        request = sample_request(
            product=ProductRequirements("Thermal Coal"),
            origin_countries=(),
            destination_country=None,
        )
        for key, value in (
            ("destination_country", "Egypt"),
            ("origin_countries", "Poland"),
        ):
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError, "unsupported requirement key"):
                    apply_requirement_updates(
                        request,
                        expected_version=1,
                        changes={key: value},
                        occurred_at="2026-12-18T12:00:00Z",
                    )

        self.assertIsNone(request.destination_country)
        self.assertEqual(request.origin_countries, ())
        self.assertFalse(any(
            item.startswith("tia.requirement.destination_country=")
            or item.startswith("tia.requirement.origin_countries=")
            for item in request.product.other_requirements
        ))

    def test_legacy_geography_shadow_attributes_do_not_satisfy_request_geography(self):
        coal = sample_request(
            product=ProductRequirements(
                "Thermal Coal",
                other_requirements=("tia.requirement.destination_country=Egypt",),
            ),
            destination_country=None,
        )
        apples = sample_request(
            product=ProductRequirements(
                "Polish Apples",
                other_requirements=("tia.requirement.destination_country=Egypt",),
            ),
            destination_country=None,
        )
        fish_oil = sample_request(
            product=ProductRequirements(
                "Crude Fish Oil",
                other_requirements=("tia.requirement.origin_countries=Poland",),
            ),
            origin_countries=(),
        )

        self.assertEqual(
            assess_product_requirements(
                coal, stage=RequestStage.COMMERCIAL_QUALIFICATION,
            ).missing_fields,
            ("destination_country",),
        )
        self.assertEqual(
            assess_product_requirements(
                apples, stage=RequestStage.COMMERCIAL_QUALIFICATION,
            ).missing_fields,
            ("destination_country",),
        )
        self.assertEqual(
            assess_product_requirements(
                fish_oil, stage=RequestStage.COMMERCIAL_QUALIFICATION,
            ).missing_fields,
            ("origin_countries",),
        )

    def test_typed_product_requirement_updates_write_canonical_fields(self):
        request = sample_request(
            product=ProductRequirements(
                "Crude Fish Oil",
                grade_or_intended_use="Feed-grade",
                epa_dha_min_pct=Decimal("20"),
                ffa_max_pct=Decimal("12"),
            ),
        )
        updated = apply_requirement_updates(
            request,
            expected_version=1,
            changes={
                "grade_or_intended_use": "Food-grade",
                "epa_dha_min_pct": "25.5",
                "ffa_max_pct": "8.0",
            },
            occurred_at="2026-12-18T15:00:00Z",
            change_reason="Buyer issued a revised specification.",
        )
        self.assertEqual(updated.product.grade_or_intended_use, "Food-grade")
        self.assertEqual(updated.product.epa_dha_min_pct, Decimal("25.5"))
        self.assertEqual(updated.product.ffa_max_pct, Decimal("8.0"))
        self.assertFalse(any(
            item.startswith((
                "tia.requirement.grade_or_intended_use=",
                "tia.requirement.epa_dha_min_pct=",
                "tia.requirement.ffa_max_pct=",
            ))
            for item in updated.product.other_requirements
        ))
        self.assertEqual(
            assess_product_requirements(updated, stage=RequestStage.PRODUCT_MATCHING).missing_fields,
            ("totox_max",),
        )
        self.assertEqual(request.product.grade_or_intended_use, "Feed-grade")
        self.assertEqual(request.product.epa_dha_min_pct, Decimal("20"))

    def test_legacy_typed_product_shadows_do_not_override_canonical_fields(self):
        request = sample_request(
            product=ProductRequirements(
                "Crude Fish Oil",
                other_requirements=(
                    "tia.requirement.grade_or_intended_use=Food-grade",
                    "tia.requirement.epa_dha_min_pct=25",
                    "tia.requirement.ffa_max_pct=8",
                ),
            ),
        )
        result = assess_product_requirements(request, stage=RequestStage.PRODUCT_MATCHING)
        self.assertEqual(
            result.missing_fields,
            ("grade_or_intended_use", "epa_dha_min_pct", "ffa_max_pct", "totox_max"),
        )

    def test_invalid_typed_percentage_update_fails_closed(self):
        request = sample_request(product=ProductRequirements("Crude Fish Oil"))
        with self.assertRaisesRegex(ValueError, "valid decimal percentage"):
            apply_requirement_updates(
                request,
                expected_version=1,
                changes={"epa_dha_min_pct": "not-a-number"},
                occurred_at="2026-12-18T15:00:00Z",
            )

    def test_typed_updates_survive_repository_round_trip_without_mutating_request_configuration(self):
        connection = sqlite3.connect(":memory:")
        try:
            repository = SQLiteTradeRequestRepository(connection)
            request = sample_request(
                product=ProductRequirements("Crude Fish Oil"),
                trade_type=TradeType.CROSS_TRADE,
                supplier_countries=("Peru", "Morocco", "Mauritania"),
                origin_countries=("Peru",),
                buyer_country="China",
                destination_country="China",
                transit_countries=(),
                selected_operational_modules=(
                    OperationalModule.SHIPPING_FEASIBILITY,
                    OperationalModule.LANDED_COST,
                ),
            )
            repository.create(request)

            updated = apply_requirement_updates(
                request,
                expected_version=1,
                changes={
                    "grade_or_intended_use": "Food-grade",
                    "epa_dha_min_pct": "25.5",
                    "ffa_max_pct": "8.0",
                },
                occurred_at="2026-12-18T21:00:00Z",
                change_reason="Buyer issued a revised specification.",
            )
            repository.save(updated, expected_version=1)
            loaded = repository.get(request.request_id)

            self.assertEqual(loaded, updated)
            self.assertEqual(loaded.product.grade_or_intended_use, "Food-grade")
            self.assertEqual(loaded.product.epa_dha_min_pct, Decimal("25.5"))
            self.assertEqual(loaded.product.ffa_max_pct, Decimal("8.0"))
            self.assertEqual(loaded.trade_type, TradeType.CROSS_TRADE)
            self.assertEqual(loaded.supplier_countries, ("Peru", "Morocco", "Mauritania"))
            self.assertEqual(loaded.origin_countries, ("Peru",))
            self.assertEqual(loaded.buyer_country, "China")
            self.assertEqual(loaded.destination_country, "China")
            self.assertEqual(loaded.transit_countries, ())
            self.assertEqual(
                loaded.selected_operational_modules,
                (OperationalModule.SHIPPING_FEASIBILITY, OperationalModule.LANDED_COST),
            )
            self.assertEqual(
                assess_product_requirements(
                    loaded, stage=RequestStage.PRODUCT_MATCHING,
                ).missing_fields,
                ("totox_max",),
            )
            self.assertEqual(request.product.grade_or_intended_use, None)
            self.assertEqual(request.version, 1)
        finally:
            connection.close()

    def test_existing_product_specifications_remain_authoritative(self):
        request = sample_request(
            product=ProductRequirements(
                "Crude Fish Oil", grade_or_intended_use="Food-grade",
                epa_dha_min_pct=Decimal("25"), ffa_max_pct=Decimal("10"),
            ),
        )
        result = assess_product_requirements(request, stage=RequestStage.PRODUCT_MATCHING)
        self.assertEqual(result.missing_fields, ("totox_max",))


if __name__ == "__main__":
    unittest.main()
