"""Normalized supplier offer records preserving source references and open gaps."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from group_foundation.models import Scope


class OfferStatus(str, Enum):
    RECEIVED = "received"
    INCOMPLETE = "incomplete"
    UNDER_REVIEW = "under_review"
    NORMALIZED = "normalized"
    REJECTED = "rejected"
    ARCHIVED = "archived"


@dataclass(frozen=True, slots=True)
class OfferQualitySpec:
    key: str
    value: str
    unit: str

    def __post_init__(self) -> None:
        for name in ("key", "value", "unit"):
            item = getattr(self, name)
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"{name} is required")


@dataclass(frozen=True, slots=True)
class Offer:
    offer_id: str
    request_id: str
    counterparty_id: str
    scope: Scope
    source_reference: str
    quoted_at: str
    price_per_tonne: Decimal
    currency: str
    quantity_min_tonnes: Decimal
    quantity_max_tonnes: Decimal
    incoterm_code: str
    delivery_port: str
    quality_specs: tuple[OfferQualitySpec, ...]
    source_evidence_ids: tuple[str, ...]
    created_by: str
    created_at: str
    original_price_text: str = ""
    incoterm_version: str = "Incoterms 2020"
    valid_until: str | None = None
    payment_terms: str = ""
    lead_time_days: int | None = None
    open_questions: tuple[str, ...] = ()
    updated_at: str = ""
    version: int = 1
    status: OfferStatus = OfferStatus.RECEIVED

    def __post_init__(self) -> None:
        for name in (
            "offer_id", "request_id", "counterparty_id", "source_reference",
            "quoted_at", "incoterm_code", "delivery_port", "created_by", "created_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id:
            raise ValueError("An exact Group and Business scope is required")
        if not isinstance(self.currency, str) or len(self.currency) != 3 or not self.currency.isalpha() or self.currency != self.currency.upper():
            raise ValueError("currency must be a three-letter uppercase code")
        for name in ("price_per_tonne", "quantity_min_tonnes", "quantity_max_tonnes"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, Decimal) or not value.is_finite() or value <= 0:
                raise ValueError(f"{name} must be a positive finite Decimal")
        if self.quantity_min_tonnes > self.quantity_max_tonnes:
            raise ValueError("quantity minimum cannot exceed maximum")
        if any(not isinstance(item, OfferQualitySpec) for item in self.quality_specs):
            raise ValueError("quality_specs must contain OfferQualitySpec records")
        if any(not isinstance(item, str) or not item.strip() for item in self.source_evidence_ids):
            raise ValueError("source_evidence_ids entries must be non-empty")
        if len(set(self.source_evidence_ids)) != len(self.source_evidence_ids):
            raise ValueError("source_evidence_ids must be unique")
        if any(not isinstance(item, str) or not item.strip() for item in self.open_questions):
            raise ValueError("open_questions entries must be non-empty")
        if self.lead_time_days is not None and (
            isinstance(self.lead_time_days, bool)
            or not isinstance(self.lead_time_days, int)
            or self.lead_time_days < 0
        ):
            raise ValueError("lead_time_days must be a non-negative integer")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
        if not isinstance(self.status, OfferStatus):
            raise ValueError("status must be an OfferStatus")
