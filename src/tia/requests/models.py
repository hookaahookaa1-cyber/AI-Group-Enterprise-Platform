"""Immutable, business-scoped TIA trade request records."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum

from group_foundation.models import Scope


class BuyerMode(str, Enum):
    BUYER_FIRST = "buyer_first"
    SELLER_FIRST = "seller_first"
    BALANCED = "balanced"


class TradeType(str, Enum):
    IMPORT = "import"
    EXPORT = "export"
    CROSS_TRADE = "cross_trade"
    UNSPECIFIED = "unspecified"


class OperationalModule(str, Enum):
    SHIPPING_FEASIBILITY = "shipping_feasibility"
    LANDED_COST = "landed_cost"
    PROFITABILITY = "profitability"
    LICENSING_COMPLIANCE = "licensing_compliance"
    CUSTOMS_TRADE = "customs_trade"
    FREIGHT_INSURANCE = "freight_insurance"
    TAX = "tax"


class RequestStage(str, Enum):
    INITIAL_DISCOVERY = "initial_discovery"
    PRODUCT_MATCHING = "product_matching"
    COMMERCIAL_QUALIFICATION = "commercial_qualification"
    OPERATIONAL_ANALYSIS = "operational_analysis"


class TradeRequestStatus(str, Enum):
    DRAFT = "draft"
    INCOMPLETE = "incomplete"
    READY_FOR_DISCOVERY = "ready_for_discovery"
    IN_DISCOVERY = "in_discovery"
    ON_HOLD = "on_hold"
    CLOSED = "closed"


@dataclass(frozen=True, slots=True)
class ProductRequirements:
    product_name: str
    grade_or_intended_use: str | None = None
    epa_dha_min_pct: Decimal | None = None
    ffa_max_pct: Decimal | None = None
    volatile_moisture_max_pct: Decimal | None = None
    insoluble_impurities_max_pct: Decimal | None = None
    other_requirements: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.product_name, str) or not self.product_name.strip():
            raise ValueError("product_name is required")
        if self.grade_or_intended_use is not None and (
            not isinstance(self.grade_or_intended_use, str) or not self.grade_or_intended_use.strip()
        ):
            raise ValueError("grade_or_intended_use must be non-empty text when provided")
        for name in (
            "epa_dha_min_pct", "ffa_max_pct",
            "volatile_moisture_max_pct", "insoluble_impurities_max_pct",
        ):
            value = getattr(self, name)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, Decimal)
                or not value.is_finite() or value < 0 or value > 100
            ):
                raise ValueError(f"{name} must be a finite Decimal between 0 and 100")
        if any(not isinstance(item, str) or not item.strip() for item in self.other_requirements):
            raise ValueError("other_requirements entries must be non-empty text")


@dataclass(frozen=True, slots=True)
class RequestCompleteness:
    missing_fields: tuple[str, ...] = ()
    open_questions: tuple[str, ...] = ()

    @property
    def is_searchable(self) -> bool:
        return not self.missing_fields


@dataclass(frozen=True, slots=True)
class TradeRequest:
    request_id: str
    scope: Scope
    title: str
    buyer_mode: BuyerMode
    product: ProductRequirements
    target_countries: tuple[str, ...]
    annual_quantity_tonnes: Decimal | None = None
    trial_lot_min_tonnes: Decimal | None = None
    trial_lot_max_tonnes: Decimal | None = None
    destination_ports: tuple[str, ...] = ()
    open_questions: tuple[str, ...] = ()
    status: TradeRequestStatus = TradeRequestStatus.DRAFT
    version: int = 1
    created_by: str = ""
    created_at: str = ""
    updated_at: str = ""
    completeness: RequestCompleteness = field(default_factory=RequestCompleteness)
    trade_type: TradeType = TradeType.UNSPECIFIED
    supplier_countries: tuple[str, ...] = ()
    origin_countries: tuple[str, ...] = ()
    buyer_country: str | None = None
    destination_country: str | None = None
    transit_countries: tuple[str, ...] = ()
    selected_operational_modules: tuple[OperationalModule, ...] = ()

    def __post_init__(self) -> None:
        for name in ("request_id", "title", "created_by"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id:
            raise ValueError("A Group and exact Business scope are required")
        if not isinstance(self.buyer_mode, BuyerMode):
            raise ValueError("buyer_mode must be a BuyerMode")
        if not isinstance(self.trade_type, TradeType):
            raise ValueError("trade_type must be a TradeType")
        for name in ("supplier_countries", "origin_countries", "transit_countries"):
            values = getattr(self, name)
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise ValueError(f"{name} entries must be non-empty text")
        for name in ("buyer_country", "destination_country"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} must be non-empty text when provided")
        if any(not isinstance(item, OperationalModule) for item in self.selected_operational_modules):
            raise ValueError("selected_operational_modules must contain OperationalModule values")
        if len(set(self.selected_operational_modules)) != len(self.selected_operational_modules):
            raise ValueError("selected_operational_modules must not contain duplicates")
        if not isinstance(self.product, ProductRequirements):
            raise ValueError("product requirements are required")
        if any(not isinstance(country, str) or not country.strip() for country in self.target_countries):
            raise ValueError("target_countries entries must be non-empty")
        if any(not isinstance(port, str) or not port.strip() for port in self.destination_ports):
            raise ValueError("destination_ports entries must be non-empty")
        if any(not isinstance(question, str) or not question.strip() for question in self.open_questions):
            raise ValueError("open_questions entries must be non-empty")
        for name in ("annual_quantity_tonnes", "trial_lot_min_tonnes", "trial_lot_max_tonnes"):
            value = getattr(self, name)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, Decimal)
                or not value.is_finite() or value <= 0
            ):
                raise ValueError(f"{name} must be a positive finite Decimal")
        if (self.trial_lot_min_tonnes is not None and self.trial_lot_max_tonnes is not None
                and self.trial_lot_min_tonnes > self.trial_lot_max_tonnes):
            raise ValueError("trial lot minimum cannot exceed its maximum")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
        if not isinstance(self.status, TradeRequestStatus):
            raise ValueError("status must be a TradeRequestStatus")
