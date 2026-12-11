"""Driver-independent TIA RFQ draft repository contract and errors."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from .models import RFQDraft


class RFQRepositoryError(RuntimeError):
    """Base persistence error for RFQ drafts."""


class RFQAlreadyExists(RFQRepositoryError):
    """RFQ identifier already exists."""


class RFQNotFound(RFQRepositoryError):
    """RFQ is not visible in the requested Business scope."""


class RFQConcurrencyConflict(RFQRepositoryError):
    """Optimistic RFQ version update lost a race."""


@runtime_checkable
class RFQRepository(Protocol):
    """Caller-transaction-owned RFQ draft persistence contract."""

    def create(self, item: RFQDraft) -> RFQDraft: ...
    def get_for_business(self, rfq_id: str, *, business_id: str) -> RFQDraft: ...
    def save(self, item: RFQDraft, *, expected_version: int) -> RFQDraft: ...
    def list_for_request(
        self, request_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[RFQDraft, ...]: ...
    def list_for_business(
        self, business_id: str, *, limit: int = 100,
    ) -> tuple[RFQDraft, ...]: ...
