"""Explicit-input landed-cost and margin analysis using Decimal arithmetic.

No FX rate, freight, duty, insurance, tax or Incoterm inclusion is inferred.
The analyst must supply all rates and required cost components.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from tia.offers.models import Offer


def _positive_decimal(value: Decimal, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, Decimal):
        raise ValueError(f"{name} must be a Decimal")
    if not value.is_finite() or value <= 0:
        raise ValueError(f"{name} must be positive and finite")


def _currency(value: str, name: str) -> None:
    if not isinstance(value, str) or len(value) != 3 or not value.isalpha() or value != value.upper():
        raise ValueError(f"{name} must be a three-letter uppercase code")


@dataclass(frozen=True, slots=True)
class CostComponent:
    key: str
    amount_per_tonne: Decimal
    currency: str
    fx_rate_to_base: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not self.key.strip():
            raise ValueError("cost component key is required")
        if isinstance(self.amount_per_tonne, bool) or not isinstance(self.amount_per_tonne, Decimal):
            raise ValueError("amount_per_tonne must be a Decimal")
        if not self.amount_per_tonne.is_finite() or self.amount_per_tonne < 0:
            raise ValueError("amount_per_tonne must be finite and non-negative")
        _currency(self.currency, "component currency")
        _positive_decimal(self.fx_rate_to_base, "component fx_rate_to_base")


@dataclass(frozen=True, slots=True)
class LandedCostScenario:
    offer: Offer
    base_currency: str
    offer_fx_rate_to_base: Decimal
    required_component_keys: tuple[str, ...]
    cost_components: tuple[CostComponent, ...]
    analyst_id: str
    analyzed_at: str
    selling_price_per_tonne: Decimal | None = None
    selling_price_currency: str | None = None
    selling_price_fx_rate_to_base: Decimal | None = None
    assumptions: tuple[str, ...] = ()
    excluded_costs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.offer, Offer):
            raise ValueError("offer must be an Offer")
        _currency(self.base_currency, "base_currency")
        _positive_decimal(self.offer_fx_rate_to_base, "offer_fx_rate_to_base")
        if not isinstance(self.analyst_id, str) or not self.analyst_id.strip():
            raise ValueError("analyst_id is required")
        if not isinstance(self.analyzed_at, str) or not self.analyzed_at.strip():
            raise ValueError("analyzed_at is required")
        if len(set(self.required_component_keys)) != len(self.required_component_keys):
            raise ValueError("required_component_keys must be unique")
        if any(not isinstance(key, str) or not key.strip() for key in self.required_component_keys):
            raise ValueError("required component keys must be non-empty")
        if any(not isinstance(item, CostComponent) for item in self.cost_components):
            raise ValueError("cost_components must contain CostComponent records")
        keys = [item.key for item in self.cost_components]
        if len(set(keys)) != len(keys):
            raise ValueError("cost component keys must be unique")
        if self.selling_price_per_tonne is not None:
            _positive_decimal(self.selling_price_per_tonne, "selling_price_per_tonne")
            if self.selling_price_currency is None or self.selling_price_fx_rate_to_base is None:
                raise ValueError("Selling price currency and FX rate are required together")
            _currency(self.selling_price_currency, "selling_price_currency")
            _positive_decimal(self.selling_price_fx_rate_to_base, "selling_price_fx_rate_to_base")
        elif self.selling_price_currency is not None or self.selling_price_fx_rate_to_base is not None:
            raise ValueError("Selling price currency/FX cannot be supplied without selling price")
        if any(not isinstance(item, str) or not item.strip() for item in self.assumptions + self.excluded_costs):
            raise ValueError("assumptions and excluded_costs entries must be non-empty")


class LandedCostStatus(str, Enum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"


@dataclass(frozen=True, slots=True)
class LandedCostResult:
    offer_id: str
    base_currency: str
    status: LandedCostStatus
    base_price_per_tonne: Decimal
    additional_costs_per_tonne: Decimal
    total_landed_cost_per_tonne: Decimal | None
    missing_components: tuple[str, ...]
    gross_margin_per_tonne: Decimal | None
    gross_margin_percent: Decimal | None
    assumptions: tuple[str, ...]
    excluded_costs: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class OfferComparison:
    base_currency: str
    results: tuple[LandedCostResult, ...]
    ranked_offer_ids: tuple[str, ...]
    ranking_complete: bool


class LandedCostCalculator:
    @staticmethod
    def calculate(scenario: LandedCostScenario) -> LandedCostResult:
        if not isinstance(scenario, LandedCostScenario):
            raise TypeError("scenario must be a LandedCostScenario")
        base_price = scenario.offer.price_per_tonne * scenario.offer_fx_rate_to_base
        components = {item.key: item for item in scenario.cost_components}
        missing = tuple(sorted(set(scenario.required_component_keys) - set(components)))
        additional = sum(
            (item.amount_per_tonne * item.fx_rate_to_base for item in scenario.cost_components),
            start=Decimal("0"),
        )
        if missing:
            return LandedCostResult(
                offer_id=scenario.offer.offer_id,
                base_currency=scenario.base_currency,
                status=LandedCostStatus.INCOMPLETE,
                base_price_per_tonne=base_price,
                additional_costs_per_tonne=additional,
                total_landed_cost_per_tonne=None,
                missing_components=missing,
                gross_margin_per_tonne=None,
                gross_margin_percent=None,
                assumptions=scenario.assumptions,
                excluded_costs=scenario.excluded_costs,
            )
        total = base_price + additional
        margin = None
        margin_pct = None
        if scenario.selling_price_per_tonne is not None:
            selling_base = scenario.selling_price_per_tonne * scenario.selling_price_fx_rate_to_base
            margin = selling_base - total
            margin_pct = (margin / selling_base) * Decimal("100")
        return LandedCostResult(
            offer_id=scenario.offer.offer_id,
            base_currency=scenario.base_currency,
            status=LandedCostStatus.COMPLETE,
            base_price_per_tonne=base_price,
            additional_costs_per_tonne=additional,
            total_landed_cost_per_tonne=total,
            missing_components=(),
            gross_margin_per_tonne=margin,
            gross_margin_percent=margin_pct,
            assumptions=scenario.assumptions,
            excluded_costs=scenario.excluded_costs,
        )

    @classmethod
    def compare(cls, scenarios: tuple[LandedCostScenario, ...]) -> OfferComparison:
        if not scenarios:
            raise ValueError("At least one offer scenario is required")
        if any(not isinstance(item, LandedCostScenario) for item in scenarios):
            raise TypeError("scenarios must contain LandedCostScenario records")
        base_currencies = {item.base_currency for item in scenarios}
        if len(base_currencies) != 1:
            raise ValueError("All offer scenarios must use the same base currency")
        offer_ids = [item.offer.offer_id for item in scenarios]
        if len(set(offer_ids)) != len(offer_ids):
            raise ValueError("Offer IDs in a comparison must be unique")
        results = tuple(cls.calculate(item) for item in scenarios)
        complete = all(item.status == LandedCostStatus.COMPLETE for item in results)
        ranked = ()
        if complete:
            ranked = tuple(
                item.offer_id for item in sorted(
                    results,
                    key=lambda result: (result.total_landed_cost_per_tonne, result.offer_id),
                )
            )
        return OfferComparison(
            base_currency=next(iter(base_currencies)),
            results=results,
            ranked_offer_ids=ranked,
            ranking_complete=complete,
        )
