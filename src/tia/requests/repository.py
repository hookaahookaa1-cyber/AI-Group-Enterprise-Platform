"""Driver-independent Trade Request repository contract and domain errors."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from .models import TradeRequest


class TradeRequestRepositoryError(RuntimeError):
    """Base persistence error exposed to TIA application services."""


class TradeRequestAlreadyExists(TradeRequestRepositoryError):
    """A request with this immutable identifier already exists."""


class TradeRequestNotFound(TradeRequestRepositoryError):
    """No request is visible in the requested scope."""


class TradeRequestConcurrencyConflict(TradeRequestRepositoryError):
    """An optimistic compare-and-set update did not match the stored version."""


@runtime_checkable
class TradeRequestRepository(Protocol):
    """Persistence contract; implementations must use caller-owned transactions."""

    def create(self, request: TradeRequest) -> TradeRequest: ...
    def get(self, request_id: str) -> TradeRequest: ...
    def get_for_business(self, request_id: str, *, business_id: str) -> TradeRequest: ...
    def save(self, request: TradeRequest, *, expected_version: int) -> TradeRequest: ...
    def list_for_business(self, business_id: str, *, limit: int = 100) -> tuple[TradeRequest, ...]: ...
