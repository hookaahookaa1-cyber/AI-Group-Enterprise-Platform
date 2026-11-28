"""Immutable financial control records; no payment or settlement data path exists."""

from __future__ import annotations

from dataclasses import dataclass, field
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError
from decimal import Decimal
from enum import StrEnum

from group_foundation.models import Scope


class FinanceRecordType(StrEnum):
    BUDGET_REQUEST = "budget_request"
    COMMITMENT_REQUEST = "commitment_request"
    COST_RECORD = "cost_record"


class FinanceStatus(StrEnum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    RECORDED = "recorded"


@dataclass(frozen=True, slots=True)
class FinanceTransitionRecord:
    record_id: str
    from_status: FinanceStatus
    to_status: FinanceStatus
    actor_id: str
    occurred_at: str
    reason: str = ""
    approval_request_id: str | None = None


@dataclass(frozen=True, slots=True)
class FinanceControlRecord:
    record_id: str
    scope: Scope
    record_type: FinanceRecordType
    description: str
    amount: Decimal
    currency: str
    created_by: str
    category: str
    status: FinanceStatus = FinanceStatus.DRAFT
    vendor_ref: str | None = None
    period_start: str | None = None
    period_end: str | None = None
    approval_request_id: str | None = None
    evidence_refs: tuple[str, ...] = field(default_factory=tuple)
    created_at: str = ""
    version: int = 1
    history: tuple[FinanceTransitionRecord, ...] = field(default_factory=tuple)
    cost_center_ref: str | None = None
    jurisdiction_context: ActivityJurisdictionContext = field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self) -> None:
        if not isinstance(self.jurisdiction_context, ActivityJurisdictionContext):
            raise ValueError("Finance activity jurisdiction context is required")
        for name in ("record_id", "description", "created_by", "category", "currency"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip():
            raise ValueError("A valid Group scope is required")
        if not isinstance(self.amount, Decimal) or not self.amount.is_finite() or self.amount <= Decimal("0"):
            raise ValueError("amount must be a finite positive Decimal; floats are not accepted")
        if len(self.currency) != 3 or not self.currency.isalpha() or self.currency.upper() != self.currency:
            raise ValueError("currency must be a three-letter uppercase code")
        if self.version < 1:
            raise ValueError("Finance record version must be positive")
        if not isinstance(self.evidence_refs, tuple) or any(not isinstance(ref, str) or not ref.strip() for ref in self.evidence_refs):
            raise ValueError("Evidence references must be non-empty strings")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("Evidence references must be unique")
        if self.cost_center_ref is not None and (not isinstance(self.cost_center_ref, str) or not self.cost_center_ref.strip()):
            raise ValueError("cost_center_ref must be non-empty text when provided")
        if self.record_type == FinanceRecordType.COST_RECORD and self.status not in {FinanceStatus.DRAFT, FinanceStatus.RECORDED}:
            raise ValueError("Cost records cannot enter approval or commitment states")
