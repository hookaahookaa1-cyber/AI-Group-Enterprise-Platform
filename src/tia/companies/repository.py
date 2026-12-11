"""Driver-independent TIA Counterparty repository contract and domain errors."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from .models import CounterpartyProfile


class CounterpartyRepositoryError(RuntimeError):
    """Base persistence error exposed to TIA application services."""


class CounterpartyAlreadyExists(CounterpartyRepositoryError):
    """Counterparty ID or exact Business/name/country identity already exists."""


class CounterpartyNotFound(CounterpartyRepositoryError):
    """No counterparty is visible in the requested Business scope."""


@runtime_checkable
class CounterpartyRepository(Protocol):
    """Caller-transaction-owned persistence contract."""

    def create(self, item: CounterpartyProfile) -> CounterpartyProfile: ...
    def get(self, counterparty_id: str, *, business_id: str) -> CounterpartyProfile: ...
    def list_for_business(
        self, business_id: str, *, limit: int = 100,
    ) -> tuple[CounterpartyProfile, ...]: ...
