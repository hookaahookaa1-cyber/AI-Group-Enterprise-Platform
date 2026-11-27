"""Tests for transparent landed-cost and margin calculations."""

import unittest
from decimal import Decimal

from group_foundation.models import Scope
from tia.offers import Offer
from tia.analysis import (
    CostComponent, LandedCostCalculator, LandedCostScenario, LandedCostStatus,
)


def offer(offer_id="OFF-001", price=Decimal("1250"), currency="USD"):
    return Offer(
        offer_id=offer_id,
        request_id="REQ-001",
        counterparty_id="CP-001",
        scope=Scope("GRP-001", "CO-001", "BUS-TIA"),
        source_reference=f"SOURCE-{offer_id}",
        quoted_at="2026-11-27T10:20:00Z",
        price_per_tonne=price,
        currency=currency,
        quantity_min_tonnes=Decimal("500"),
        quantity_max_tonnes=Decimal("1000"),
        incoterm_code="CIF",
        delivery_port="Shanghai",
        quality_specs=(),
        source_evidence_ids=(),
        created_by="EMP-001",
        created_at="2026-11-27T10:21:00Z",
    )


def scenario(
    offer_record=None,
    *,
    fx=Decimal("1"),
    components=(),
    required=("freight", "insurance", "duty"),
    selling=Decimal("1600"),
    selling_fx=Decimal("1"),
    base="USD",
):
    return LandedCostScenario(
        offer=offer_record or offer(),
        base_currency=base,
        offer_fx_rate_to_base=fx,
        required_component_keys=required,
        cost_components=tuple(components),
        analyst_id="EMP-001",
        analyzed_at="2026-11-27T10:30:00Z",
        selling_price_per_tonne=selling,
        selling_price_currency=base if selling is not None else None,
        selling_price_fx_rate_to_base=selling_fx if selling is not None else None,
        assumptions=("FX rates are user-supplied reference rates.",),
        excluded_costs=("No additional costs beyond listed components were included.",),
    )


class LandedCostTests(unittest.TestCase):
    def test_complete_cost_and_gross_margin_use_decimal_arithmetic(self):
        item = scenario(components=(
            CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
            CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
            CostComponent("duty", Decimal("50"), "USD", Decimal("1")),
        ))
        result = LandedCostCalculator.calculate(item)
        self.assertEqual(result.status, LandedCostStatus.COMPLETE)
        self.assertEqual(result.base_price_per_tonne, Decimal("1250"))
        self.assertEqual(result.additional_costs_per_tonne, Decimal("170"))
        self.assertEqual(result.total_landed_cost_per_tonne, Decimal("1420"))
        self.assertEqual(result.gross_margin_per_tonne, Decimal("180"))
        self.assertEqual(result.gross_margin_percent, Decimal("11.25"))

    def test_missing_required_cost_component_blocks_total_and_margin(self):
        item = scenario(components=(
            CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
            CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
        ))
        result = LandedCostCalculator.calculate(item)
        self.assertEqual(result.status, LandedCostStatus.INCOMPLETE)
        self.assertIsNone(result.total_landed_cost_per_tonne)
        self.assertIsNone(result.gross_margin_per_tonne)
        self.assertEqual(result.missing_components, ("duty",))

    def test_currency_conversion_requires_explicit_fx_rates(self):
        item = scenario(
            offer_record=offer(price=Decimal("1000"), currency="EUR"),
            fx=Decimal("1.1"),
            components=(
                CostComponent("freight", Decimal("100"), "EUR", Decimal("1.1")),
                CostComponent("insurance", Decimal("0"), "USD", Decimal("1")),
                CostComponent("duty", Decimal("0"), "USD", Decimal("1")),
            ),
        )
        result = LandedCostCalculator.calculate(item)
        self.assertEqual(result.base_price_per_tonne, Decimal("1100.0"))
        self.assertEqual(result.total_landed_cost_per_tonne, Decimal("1210.0"))

    def test_comparison_ranks_only_when_every_scenario_is_complete(self):
        first = scenario(offer_record=offer("OFF-001", Decimal("1200")), components=(
            CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
            CostComponent("insurance", Decimal("10"), "USD", Decimal("1")),
            CostComponent("duty", Decimal("20"), "USD", Decimal("1")),
        ))
        second = scenario(offer_record=offer("OFF-002", Decimal("1300")), components=(
            CostComponent("freight", Decimal("50"), "USD", Decimal("1")),
            CostComponent("insurance", Decimal("10"), "USD", Decimal("1")),
            CostComponent("duty", Decimal("20"), "USD", Decimal("1")),
        ))
        comparison = LandedCostCalculator.compare((first, second))
        self.assertTrue(comparison.ranking_complete)
        self.assertEqual(comparison.ranked_offer_ids, ("OFF-001", "OFF-002"))

        incomplete = scenario(offer_record=offer("OFF-003"), components=(
            CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
        ))
        comparison = LandedCostCalculator.compare((first, incomplete))
        self.assertFalse(comparison.ranking_complete)
        self.assertEqual(comparison.ranked_offer_ids, ())

    def test_incoterm_does_not_implicitly_remove_cost_components(self):
        item = scenario(components=(
            CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
            CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
        ))
        result = LandedCostCalculator.calculate(item)
        self.assertEqual(result.missing_components, ("duty",))
        self.assertIsNone(result.total_landed_cost_per_tonne)

    def test_invalid_fx_and_negative_costs_are_rejected(self):
        with self.assertRaises(ValueError):
            scenario(fx=Decimal("0"))
        with self.assertRaises(ValueError):
            CostComponent("freight", Decimal("-1"), "USD", Decimal("1"))

    def test_analysis_requires_one_base_currency_and_unique_offers(self):
        first = scenario()
        with self.assertRaises(ValueError):
            LandedCostCalculator.compare((first, scenario(base="EUR")))
        with self.assertRaises(ValueError):
            LandedCostCalculator.compare((first, first))


if __name__ == "__main__":
    unittest.main()
