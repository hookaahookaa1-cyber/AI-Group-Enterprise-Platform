"""Immutable, non-binding trade match assessment packets."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from group_foundation.models import Scope
from tia.products.models import ProductServiceMatchBasis


class TradeMatchSide(StrEnum):
    SUPPLIER = "supplier"
    BUYER = "buyer"


class TradeMatchState(StrEnum):
    POTENTIAL_MATCH = "potential_match"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    REJECTED = "rejected"


@dataclass(frozen=True, slots=True)
class TradeMatchPacket:
    """A potential-fit assessment, never a qualification or transaction decision."""

    request_id: str
    signal_id: str
    scope: Scope
    product_service_id: str
    side: TradeMatchSide
    counterparty_id: str
    counterparty_name: str
    state: TradeMatchState
    product_match_basis: ProductServiceMatchBasis
    matched_product_text: str
    capability_assertion_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    rationale: tuple[str, ...]
    gaps: tuple[str, ...]
    warnings: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in (
            "request_id", "signal_id", "product_service_id", "counterparty_id",
            "counterparty_name", "matched_product_text",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id.strip():
            raise ValueError("an exact Group and Business scope is required")
        if not isinstance(self.side, TradeMatchSide):
            raise ValueError("side must be a TradeMatchSide")
        if not isinstance(self.state, TradeMatchState):
            raise ValueError("state must be a TradeMatchState")
        if not isinstance(self.product_match_basis, ProductServiceMatchBasis):
            raise ValueError("product_match_basis must be a ProductServiceMatchBasis")
        for name in ("capability_assertion_ids", "evidence_ids", "rationale", "gaps", "warnings"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                raise ValueError(f"{name} must be a tuple of non-empty strings")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} must not contain duplicates")
