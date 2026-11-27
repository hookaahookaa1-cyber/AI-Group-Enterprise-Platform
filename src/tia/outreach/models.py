"""Immutable, reviewable request-for-quotation draft records."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from group_foundation.models import Scope


class RFQStatus(str, Enum):
    DRAFT = "draft"
    READY_FOR_APPROVAL = "ready_for_approval"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class RFQDraft:
    rfq_id: str
    request_id: str
    counterparty_id: str
    scope: Scope
    subject: str
    body: str
    requested_quantity_tonnes: Decimal
    requested_delivery_terms: str
    destination_port: str
    requested_documents: tuple[str, ...]
    open_questions: tuple[str, ...]
    created_by: str
    created_at: str
    reply_by: str | None = None
    updated_at: str = ""
    version: int = 1
    status: RFQStatus = RFQStatus.DRAFT
    approval_request_id: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "rfq_id", "request_id", "counterparty_id", "subject",
            "body", "requested_delivery_terms", "destination_port",
            "created_by", "created_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id:
            raise ValueError("An exact Group and Business scope is required")
        if isinstance(self.requested_quantity_tonnes, bool) or not isinstance(self.requested_quantity_tonnes, Decimal):
            raise ValueError("requested_quantity_tonnes must be a Decimal")
        if not self.requested_quantity_tonnes.is_finite() or self.requested_quantity_tonnes <= 0:
            raise ValueError("requested_quantity_tonnes must be positive and finite")
        if len(self.body) > 30_000 or len(self.subject) > 500:
            raise ValueError("RFQ subject/body exceeds the supported size")
        if any(not isinstance(item, str) or not item.strip() for item in self.requested_documents):
            raise ValueError("requested_documents entries must be non-empty")
        if any(not isinstance(item, str) or not item.strip() for item in self.open_questions):
            raise ValueError("open_questions entries must be non-empty")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
        if not isinstance(self.status, RFQStatus):
            raise ValueError("status must be an RFQStatus")
        if self.approval_request_id is not None and not self.approval_request_id.strip():
            raise ValueError("approval_request_id cannot be blank")
