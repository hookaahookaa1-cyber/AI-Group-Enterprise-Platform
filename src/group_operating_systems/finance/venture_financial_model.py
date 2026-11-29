"""Deterministic, evidence-labelled venture financial scenarios (no tax or payment execution)."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP
from enum import StrEnum

from group_foundation.models import Scope


class FinancialScenarioName(StrEnum):
    CONSERVATIVE = "conservative"
    BASE = "base"
    UPSIDE = "upside"


@dataclass(frozen=True, slots=True)
class FinancialPeriodInput:
    period_index: int
    units_sold: int
    price_per_unit: Decimal
    variable_cost_per_unit: Decimal
    fixed_operating_cost: Decimal
    acquisition_cost: Decimal = Decimal("0")
    capex: Decimal = Decimal("0")
    working_capital_change: Decimal = Decimal("0")

    def __post_init__(self) -> None:
        if isinstance(self.period_index, bool) or not isinstance(self.period_index, int) or self.period_index < 1:
            raise ValueError("period_index must be a positive integer")
        if isinstance(self.units_sold, bool) or not isinstance(self.units_sold, int) or self.units_sold < 0:
            raise ValueError("units_sold must be a non-negative integer")
        for name in ("price_per_unit", "variable_cost_per_unit", "fixed_operating_cost",
                     "acquisition_cost", "capex"):
            value = getattr(self, name)
            if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
                raise ValueError(f"{name} must be a finite non-negative Decimal")
        if (not isinstance(self.working_capital_change, Decimal)
                or not self.working_capital_change.is_finite()):
            raise ValueError("working_capital_change must be a finite Decimal")


@dataclass(frozen=True, slots=True)
class FinancialScenarioInput:
    name: FinancialScenarioName
    currency: str
    startup_cost: Decimal
    periods: tuple[FinancialPeriodInput, ...]
    assumptions: tuple[str, ...]
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", FinancialScenarioName(self.name))
        if (not isinstance(self.currency, str) or len(self.currency) != 3
                or not self.currency.isalpha() or self.currency.upper() != self.currency):
            raise ValueError("currency must be a three-letter uppercase code")
        if not isinstance(self.startup_cost, Decimal) or not self.startup_cost.is_finite() or self.startup_cost < 0:
            raise ValueError("startup_cost must be a finite non-negative Decimal")
        if not isinstance(self.periods, tuple) or not self.periods:
            raise ValueError("A financial scenario requires at least one period")
        if any(not isinstance(item, FinancialPeriodInput) for item in self.periods):
            raise ValueError("periods must contain FinancialPeriodInput records")
        if tuple(item.period_index for item in self.periods) != tuple(range(1, len(self.periods) + 1)):
            raise ValueError("period indices must be unique and sequential from 1")
        if not isinstance(self.assumptions, tuple) or not self.assumptions:
            raise ValueError("Each scenario requires explicit assumptions")
        if any(not isinstance(item, str) or not item.strip() for item in self.assumptions):
            raise ValueError("Scenario assumptions must be non-empty text")
        if len(set(self.assumptions)) != len(self.assumptions):
            raise ValueError("Scenario assumptions must be unique")
        if not isinstance(self.evidence_refs, tuple):
            raise ValueError("evidence_refs must be a tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence_refs):
            raise ValueError("Evidence references must be non-empty text")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("Evidence references must be unique")


@dataclass(frozen=True, slots=True)
class SensitivityCase:
    name: str
    price_change_pct: Decimal = Decimal("0")
    volume_change_pct: Decimal = Decimal("0")
    variable_cost_change_pct: Decimal = Decimal("0")
    fixed_cost_change_pct: Decimal = Decimal("0")

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Sensitivity case name is required")
        for field_name in ("price_change_pct", "volume_change_pct",
                           "variable_cost_change_pct", "fixed_cost_change_pct"):
            value = getattr(self, field_name)
            if not isinstance(value, Decimal) or not value.is_finite() or value < Decimal("-1") or value > Decimal("1"):
                raise ValueError(f"{field_name} must be between -1 and 1")
        if all(getattr(self, field_name) == 0 for field_name in (
            "price_change_pct", "volume_change_pct",
            "variable_cost_change_pct", "fixed_cost_change_pct",
        )):
            raise ValueError("A sensitivity case must change at least one input")


@dataclass(frozen=True, slots=True)
class VentureFinancialModel:
    model_id: str
    scope: Scope
    business_case_ref: str
    currency: str
    scenarios: tuple[FinancialScenarioInput, ...]
    sensitivity_cases: tuple[SensitivityCase, ...]
    created_by: str
    created_at: str

    def __post_init__(self) -> None:
        for name in ("model_id", "business_case_ref", "created_by", "created_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("A Foundation scope is required")
        if (not isinstance(self.currency, str) or len(self.currency) != 3
                or not self.currency.isalpha() or self.currency.upper() != self.currency):
            raise ValueError("currency must be a three-letter uppercase code")
        if not isinstance(self.scenarios, tuple) or len(self.scenarios) != 3:
            raise ValueError("Exactly conservative, base and upside scenarios are required")
        if any(not isinstance(item, FinancialScenarioInput) for item in self.scenarios):
            raise ValueError("scenarios must contain FinancialScenarioInput records")
        names = tuple(item.name for item in self.scenarios)
        if set(names) != set(FinancialScenarioName) or len(set(names)) != 3:
            raise ValueError("Scenario names must be exactly conservative, base and upside")
        if any(item.currency != self.currency for item in self.scenarios):
            raise ValueError("All scenarios must use the model currency; no FX is inferred")
        period_counts = {len(item.periods) for item in self.scenarios}
        if len(period_counts) != 1:
            raise ValueError("All scenarios must cover the same number of periods")
        if not isinstance(self.sensitivity_cases, tuple):
            raise ValueError("sensitivity_cases must be a tuple")
        if any(not isinstance(item, SensitivityCase) for item in self.sensitivity_cases):
            raise ValueError("sensitivity_cases must contain SensitivityCase records")
        if len({item.name for item in self.sensitivity_cases}) != len(self.sensitivity_cases):
            raise ValueError("Sensitivity case names must be unique")


@dataclass(frozen=True, slots=True)
class FinancialPeriodProjection:
    period_index: int
    revenue: Decimal
    variable_cost: Decimal
    contribution: Decimal
    contribution_margin_pct: Decimal | None
    contribution_per_unit: Decimal | None
    customer_acquisition_cost_per_unit: Decimal | None
    fixed_operating_cost: Decimal
    acquisition_cost: Decimal
    capex: Decimal
    working_capital_change: Decimal
    operating_cash_flow: Decimal
    cumulative_cash_flow: Decimal
    operating_break_even_units: int | None


@dataclass(frozen=True, slots=True)
class FinancialScenarioProjection:
    name: FinancialScenarioName
    currency: str
    startup_cost: Decimal
    total_revenue: Decimal
    total_variable_cost: Decimal
    total_contribution: Decimal
    total_operating_cash_flow: Decimal
    total_project_cash_flow: Decimal
    funding_need: Decimal
    payback_period: int | None
    roi_ratio: Decimal | None
    periods: tuple[FinancialPeriodProjection, ...]
    assumptions: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    evidence_gap: bool


@dataclass(frozen=True, slots=True)
class SensitivityProjection:
    name: str
    base_project_cash_flow: Decimal
    sensitivity_project_cash_flow: Decimal
    change_in_project_cash_flow: Decimal


@dataclass(frozen=True, slots=True)
class VentureFinancialModelProjection:
    model_id: str
    business_case_ref: str
    scope: Scope
    currency: str
    scenarios: tuple[FinancialScenarioProjection, ...]
    sensitivities: tuple[SensitivityProjection, ...]
    limitations: tuple[str, ...]


def _ceil_units(amount: Decimal, contribution_per_unit: Decimal) -> int | None:
    if contribution_per_unit <= 0:
        return None
    return int((amount / contribution_per_unit).to_integral_value(rounding=ROUND_CEILING))


def _project_scenario(scenario: FinancialScenarioInput) -> FinancialScenarioProjection:
    cumulative = -scenario.startup_cost
    funding_need = max(Decimal("0"), -cumulative)
    total_revenue = Decimal("0")
    total_variable_cost = Decimal("0")
    total_contribution = Decimal("0")
    total_operating_cash_flow = Decimal("0")
    payback_period = None
    results = []
    for item in scenario.periods:
        revenue = item.price_per_unit * item.units_sold
        variable_cost = item.variable_cost_per_unit * item.units_sold
        contribution = revenue - variable_cost
        margin_pct = contribution / revenue if revenue else None
        contribution_per_unit = item.price_per_unit - item.variable_cost_per_unit
        cac_per_unit = item.acquisition_cost / item.units_sold if item.units_sold else None
        operating_cash_flow = (
            contribution - item.fixed_operating_cost - item.acquisition_cost
            - item.capex - item.working_capital_change
        )
        cumulative += operating_cash_flow
        funding_need = max(funding_need, -cumulative)
        if payback_period is None and cumulative >= 0:
            payback_period = item.period_index
        total_revenue += revenue
        total_variable_cost += variable_cost
        total_contribution += contribution
        total_operating_cash_flow += operating_cash_flow
        results.append(FinancialPeriodProjection(
            period_index=item.period_index,
            revenue=revenue,
            variable_cost=variable_cost,
            contribution=contribution,
            contribution_margin_pct=margin_pct,
            contribution_per_unit=contribution_per_unit if item.units_sold else None,
            customer_acquisition_cost_per_unit=cac_per_unit,
            fixed_operating_cost=item.fixed_operating_cost,
            acquisition_cost=item.acquisition_cost,
            capex=item.capex,
            working_capital_change=item.working_capital_change,
            operating_cash_flow=operating_cash_flow,
            cumulative_cash_flow=cumulative,
            operating_break_even_units=_ceil_units(
                item.fixed_operating_cost + item.acquisition_cost, contribution_per_unit,
            ),
        ))
    total_project_cash_flow = total_operating_cash_flow - scenario.startup_cost
    roi_ratio = total_project_cash_flow / scenario.startup_cost if scenario.startup_cost else None
    return FinancialScenarioProjection(
        name=scenario.name, currency=scenario.currency, startup_cost=scenario.startup_cost,
        total_revenue=total_revenue, total_variable_cost=total_variable_cost,
        total_contribution=total_contribution, total_operating_cash_flow=total_operating_cash_flow,
        total_project_cash_flow=total_project_cash_flow, funding_need=funding_need,
        payback_period=payback_period, roi_ratio=roi_ratio, periods=tuple(results),
        assumptions=scenario.assumptions, evidence_refs=scenario.evidence_refs,
        evidence_gap=not bool(scenario.evidence_refs),
    )


def _adjust(value: Decimal, change_pct: Decimal) -> Decimal:
    return value * (Decimal("1") + change_pct)


def _sensitivity_scenario(base: FinancialScenarioInput, case: SensitivityCase) -> FinancialScenarioInput:
    periods = tuple(FinancialPeriodInput(
        period_index=item.period_index,
        units_sold=max(0, int(_adjust(Decimal(item.units_sold), case.volume_change_pct).to_integral_value(rounding=ROUND_HALF_UP))),
        price_per_unit=_adjust(item.price_per_unit, case.price_change_pct),
        variable_cost_per_unit=_adjust(item.variable_cost_per_unit, case.variable_cost_change_pct),
        fixed_operating_cost=_adjust(item.fixed_operating_cost, case.fixed_cost_change_pct),
        acquisition_cost=item.acquisition_cost,
        capex=item.capex,
        working_capital_change=item.working_capital_change,
    ) for item in base.periods)
    return FinancialScenarioInput(
        name=FinancialScenarioName.BASE, currency=base.currency,
        startup_cost=base.startup_cost, periods=periods,
        assumptions=base.assumptions + (f"Sensitivity: {case.name}",),
        evidence_refs=base.evidence_refs,
    )


def calculate_venture_financial_model(model: VentureFinancialModel) -> VentureFinancialModelProjection:
    """Calculate explicit user-supplied scenarios; never infer FX, tax, financing or discount rates."""
    if not isinstance(model, VentureFinancialModel):
        raise TypeError("model must be a VentureFinancialModel")
    ordered = sorted(model.scenarios, key=lambda item: list(FinancialScenarioName).index(item.name))
    projections = tuple(_project_scenario(item) for item in ordered)
    base = next(item for item in model.scenarios if item.name == FinancialScenarioName.BASE)
    base_projection = _project_scenario(base)
    sensitivities = []
    for case in model.sensitivity_cases:
        adjusted = _project_scenario(_sensitivity_scenario(base, case))
        sensitivities.append(SensitivityProjection(
            name=case.name,
            base_project_cash_flow=base_projection.total_project_cash_flow,
            sensitivity_project_cash_flow=adjusted.total_project_cash_flow,
            change_in_project_cash_flow=(
                adjusted.total_project_cash_flow - base_projection.total_project_cash_flow
            ),
        ))
    return VentureFinancialModelProjection(
        model_id=model.model_id, business_case_ref=model.business_case_ref,
        scope=model.scope, currency=model.currency, scenarios=projections,
        sensitivities=tuple(sensitivities),
        limitations=(
            "All inputs are supplied assumptions or referenced evidence; no market data is fetched.",
            "No tax, VAT, customs, financing, interest, FX conversion, inflation or discount rate is inferred.",
            "Funding need is the maximum cumulative cash deficit over the supplied periods.",
            "Operating break-even units exclude startup cost, capex and working-capital movements.",
            "ROI is undiscounted project net cash flow divided by startup cost; it is not an investment recommendation.",
        ),
    )
