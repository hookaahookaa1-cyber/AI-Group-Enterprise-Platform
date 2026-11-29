"""Deterministic acceptance tests for D06 venture financial scenarios.

Inputs are explicit synthetic assumptions; no market, tax or FX source is consulted.
"""
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from group_operating_systems.finance.venture_financial_model import (
    FinancialPeriodInput, FinancialScenarioInput, FinancialScenarioName,
    SensitivityCase, VentureFinancialModel, calculate_venture_financial_model,
)


class VentureFinancialModelTests(unittest.TestCase):
    def period(self, index, units, price, variable, fixed, acquisition="0", capex="0", working="0"):
        return FinancialPeriodInput(
            period_index=index, units_sold=units,
            price_per_unit=Decimal(price), variable_cost_per_unit=Decimal(variable),
            fixed_operating_cost=Decimal(fixed), acquisition_cost=Decimal(acquisition),
            capex=Decimal(capex), working_capital_change=Decimal(working),
        )

    def scenario(self, name, volume, *, startup="100", price="10", variable="4", fixed="20",
                 evidence=("evidence:finance-001",)):
        return FinancialScenarioInput(
            name=FinancialScenarioName(name), currency="USD",
            startup_cost=Decimal(startup),
            periods=(
                self.period(1, volume, price, variable, fixed, acquisition="10", capex="5", working="3"),
                self.period(2, volume + 2, price, variable, fixed, acquisition="10", capex="0", working="-2"),
            ),
            assumptions=(f"{name} volume estimate",), evidence_refs=evidence,
        )

    def model(self, sensitivities=()):
        return VentureFinancialModel(
            model_id="VFM-001",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-HOLDING"),
            business_case_ref="CASE-001", currency="USD",
            scenarios=(
                self.scenario("conservative", 5),
                self.scenario("base", 10),
                self.scenario("upside", 15),
            ),
            sensitivity_cases=tuple(sensitivities),
            created_by="EMP-FINANCE", created_at="2026-11-29T12:00:00Z",
        )

    def test_three_scenarios_cash_flow_break_even_funding_and_roi(self):
        result = calculate_venture_financial_model(self.model())
        self.assertEqual([item.name for item in result.scenarios], [
            FinancialScenarioName.CONSERVATIVE,
            FinancialScenarioName.BASE,
            FinancialScenarioName.UPSIDE,
        ])
        base = result.scenarios[1]
        self.assertEqual(base.periods[0].revenue, Decimal("100"))
        self.assertEqual(base.periods[0].variable_cost, Decimal("40"))
        self.assertEqual(base.periods[0].contribution, Decimal("60"))
        self.assertEqual(base.periods[0].operating_cash_flow, Decimal("22"))
        self.assertEqual(base.periods[0].cumulative_cash_flow, Decimal("-78"))
        self.assertEqual(base.periods[0].operating_break_even_units, 5)
        self.assertEqual(base.funding_need, Decimal("100"))
        self.assertIsNone(base.payback_period)
        self.assertEqual(base.total_project_cash_flow, Decimal("-34"))
        self.assertEqual(base.roi_ratio, Decimal("-0.34"))

    def test_evidence_gap_is_explicit_and_assumptions_are_preserved(self):
        model = self.model()
        scenarios = list(model.scenarios)
        scenarios[1] = self.scenario("base", 10, evidence=())
        model = VentureFinancialModel(
            model_id=model.model_id, scope=model.scope, business_case_ref=model.business_case_ref,
            currency=model.currency, scenarios=tuple(scenarios),
            sensitivity_cases=model.sensitivity_cases, created_by=model.created_by,
            created_at=model.created_at,
        )
        result = calculate_venture_financial_model(model)
        base = next(item for item in result.scenarios if item.name == FinancialScenarioName.BASE)
        self.assertTrue(base.evidence_gap)
        self.assertEqual(base.assumptions, ("base volume estimate",))

    def test_sensitivity_shows_cash_flow_delta_from_base(self):
        result = calculate_venture_financial_model(self.model((
            SensitivityCase("price_down_10pct", price_change_pct=Decimal("-0.10")),
            SensitivityCase("volume_up_10pct", volume_change_pct=Decimal("0.10")),
            SensitivityCase("variable_cost_up_10pct", variable_cost_change_pct=Decimal("0.10")),
        )))
        self.assertEqual(len(result.sensitivities), 3)
        self.assertLess(result.sensitivities[0].change_in_project_cash_flow, Decimal("0"))
        self.assertGreater(result.sensitivities[1].change_in_project_cash_flow, Decimal("0"))
        self.assertLess(result.sensitivities[2].change_in_project_cash_flow, Decimal("0"))

    def test_unprofitable_unit_economics_have_no_operating_break_even(self):
        model = self.model()
        scenarios = tuple(
            self.scenario(item.name.value, 10, price="3", variable="4")
            for item in model.scenarios
        )
        model = VentureFinancialModel(
            model_id=model.model_id, scope=model.scope, business_case_ref=model.business_case_ref,
            currency=model.currency, scenarios=scenarios, sensitivity_cases=(),
            created_by=model.created_by, created_at=model.created_at,
        )
        result = calculate_venture_financial_model(model)
        self.assertIsNone(result.scenarios[1].periods[0].operating_break_even_units)

    def test_rejects_incomplete_scenario_set_and_currency_mismatch(self):
        model = self.model()
        with self.assertRaisesRegex(ValueError, "Exactly conservative"):
            VentureFinancialModel(
                model_id=model.model_id, scope=model.scope, business_case_ref=model.business_case_ref,
                currency=model.currency, scenarios=model.scenarios[:2],
                sensitivity_cases=(), created_by=model.created_by, created_at=model.created_at,
            )
        mismatched = self.scenario("base", 10)
        mismatched = FinancialScenarioInput(
            name=mismatched.name, currency="EUR", startup_cost=mismatched.startup_cost,
            periods=mismatched.periods, assumptions=mismatched.assumptions,
            evidence_refs=mismatched.evidence_refs,
        )
        with self.assertRaisesRegex(ValueError, "All scenarios"):
            VentureFinancialModel(
                model_id=model.model_id, scope=model.scope, business_case_ref=model.business_case_ref,
                currency="USD", scenarios=(model.scenarios[0], mismatched, model.scenarios[2]),
                sensitivity_cases=(), created_by=model.created_by, created_at=model.created_at,
            )

    def test_rejects_invalid_period_and_unsupported_sensitivity_range(self):
        with self.assertRaisesRegex(ValueError, "positive integer"):
            self.period(0, 1, "10", "4", "20")
        with self.assertRaisesRegex(ValueError, "between -1 and 1"):
            SensitivityCase("bad", price_change_pct=Decimal("1.1"))

    def test_rejects_float_inputs_and_missing_assumptions(self):
        with self.assertRaisesRegex(ValueError, "finite non-negative Decimal"):
            FinancialPeriodInput(1, 1, 10.0, Decimal("4"), Decimal("2"))
        with self.assertRaisesRegex(ValueError, "explicit assumptions"):
            FinancialScenarioInput(
                FinancialScenarioName.BASE, "USD", Decimal("10"),
                (self.period(1, 1, "10", "4", "2"),), (),
            )


if __name__ == "__main__":
    unittest.main()
