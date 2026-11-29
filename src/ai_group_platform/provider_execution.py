"""Usage-guarded execution boundary for provider adapters.

Adapters must reserve before calling an external provider and settle only from
explicit usage metering. Ambiguous failures retain the reservation; this avoids
under-counting a request that may have reached the provider before timing out.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Awaitable, Callable, Generic, Protocol, TypeVar

from .usage import (
    ProviderUsagePolicy,
    UsageControlError,
    UsageReservation,
)

T = TypeVar("T")


class ProviderUsageGuard(Protocol):
    """Persistence-neutral port for atomic provider usage controls."""

    def get_policy(self, policy_id: str, *, business_id: str) -> ProviderUsagePolicy:
        ...

    def reserve(
        self, *, policy_id: str, business_id: str, idempotency_key: str,
        units: int, reserved_cost: Decimal, currency: str,
        occurred_at: datetime, reservation_id: str, reject_existing: bool = False,
    ) -> UsageReservation:
        ...

    def settle(
        self, reservation_id: str, *, business_id: str, actual_units: int,
        actual_cost: Decimal, settled_at: datetime,
    ) -> UsageReservation:
        ...


class ProviderOperationFailed(UsageControlError):
    def __init__(self, reservation_id: str) -> None:
        self.reservation_id = reservation_id
        super().__init__(
            f"provider operation failed or has an unknown outcome; reservation retained: {reservation_id}"
        )


class ProviderAccountingFailed(UsageControlError):
    def __init__(self, reservation_id: str) -> None:
        self.reservation_id = reservation_id
        super().__init__(
            f"provider usage could not be safely metered; reservation retained: {reservation_id}"
        )


@dataclass(frozen=True, slots=True)
class ProviderExecutionReceipt(Generic[T]):
    result: T
    reservation: UsageReservation
    settlement: UsageReservation


class GovernedProviderExecutor:
    """Execute one provider operation only after a matching usage reservation."""

    def __init__(self, usage_guard: ProviderUsageGuard) -> None:
        required = ("get_policy", "reserve", "settle")
        if any(not callable(getattr(usage_guard, name, None)) for name in required):
            raise TypeError("usage_guard must implement the ProviderUsageGuard port")
        self._usage_guard = usage_guard

    def execute(
        self, *, policy_id: str, business_id: str, provider_id: str, service_id: str,
        idempotency_key: str, units: int, reserved_cost: Decimal, currency: str,
        occurred_at: datetime, reservation_id: str,
        operation: Callable[[], T],
        usage_meter: Callable[[T], tuple[int, Decimal]],
        settled_at: datetime | None = None,
    ) -> ProviderExecutionReceipt[T]:
        if not callable(operation) or not callable(usage_meter):
            raise TypeError("operation and usage_meter must be callable")
        policy: ProviderUsagePolicy = self._usage_guard.get_policy(
            policy_id, business_id=business_id,
        )
        if policy.provider_id != provider_id or policy.service_id != service_id:
            raise UsageControlError("provider execution does not match the reserved policy")

        reservation = self._usage_guard.reserve(
            policy_id=policy_id, business_id=business_id,
            idempotency_key=idempotency_key, units=units,
            reserved_cost=reserved_cost, currency=currency,
            occurred_at=occurred_at, reservation_id=reservation_id,
            reject_existing=True,
        )
        try:
            result = operation()
        except Exception as exc:
            # A timeout or transport error does not prove the provider did no work.
            # Keep the reservation committed until an operator reconciles the outcome.
            raise ProviderOperationFailed(reservation.reservation_id) from exc

        try:
            actual_units, actual_cost = usage_meter(result)
            settlement = self._usage_guard.settle(
                reservation.reservation_id, business_id=business_id,
                actual_units=actual_units, actual_cost=actual_cost,
                settled_at=settled_at or datetime.now(timezone.utc),
            )
        except Exception as exc:
            # Metering/settlement uncertainty must not silently release reserved quota.
            raise ProviderAccountingFailed(reservation.reservation_id) from exc
        return ProviderExecutionReceipt(result, reservation, settlement)

    async def execute_async(
        self, *, policy_id: str, business_id: str, provider_id: str, service_id: str,
        idempotency_key: str, units: int, reserved_cost: Decimal, currency: str,
        occurred_at: datetime, reservation_id: str,
        operation: Callable[[], Awaitable[T]],
        usage_meter: Callable[[T], tuple[int, Decimal]],
        settled_at: datetime | None = None,
    ) -> ProviderExecutionReceipt[T]:
        """Reserve before awaiting an async provider call; retain on ambiguity."""
        if not callable(operation) or not callable(usage_meter):
            raise TypeError("operation and usage_meter must be callable")
        policy: ProviderUsagePolicy = self._usage_guard.get_policy(
            policy_id, business_id=business_id,
        )
        if policy.provider_id != provider_id or policy.service_id != service_id:
            raise UsageControlError("provider execution does not match the reserved policy")

        reservation = self._usage_guard.reserve(
            policy_id=policy_id, business_id=business_id,
            idempotency_key=idempotency_key, units=units,
            reserved_cost=reserved_cost, currency=currency,
            occurred_at=occurred_at, reservation_id=reservation_id,
            reject_existing=True,
        )
        try:
            result = await operation()
        except Exception as exc:
            # Cancellation and timeout can occur after the remote provider has
            # accepted work. Keep the reservation for explicit reconciliation.
            raise ProviderOperationFailed(reservation.reservation_id) from exc

        try:
            actual_units, actual_cost = usage_meter(result)
            settlement = self._usage_guard.settle(
                reservation.reservation_id, business_id=business_id,
                actual_units=actual_units, actual_cost=actual_cost,
                settled_at=settled_at or datetime.now(timezone.utc),
            )
        except Exception as exc:
            raise ProviderAccountingFailed(reservation.reservation_id) from exc
        return ProviderExecutionReceipt(result, reservation, settlement)
