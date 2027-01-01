"""Usage-guarded execution boundary for synchronous and asynchronous providers.

Provider calls reserve Business-scoped quota before invocation and settle only
from explicit metering. Ambiguous failures and accounting uncertainty retain
reservations for reconciliation.
"""
from __future__ import annotations

import asyncio
import inspect
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Awaitable, Callable, Generic, Mapping, Protocol, TypeVar

from .usage import (
    ProviderUsagePolicy, UsageControlError, UsageReservation, UsageSettlementExceeded,
)

T = TypeVar("T")


class ProviderUsageGuard(Protocol):
    def get_policy(self, policy_id: str, *, business_id: str) -> ProviderUsagePolicy: ...
    def reserve(
        self, *, policy_id: str, business_id: str, idempotency_key: str,
        units: int, reserved_cost: Decimal, currency: str,
        occurred_at: datetime, reservation_id: str, reject_existing: bool = False,
        audit_event: Mapping[str, str] | None = None,
    ) -> UsageReservation: ...
    def settle(
        self, reservation_id: str, *, business_id: str, actual_units: int,
        actual_cost: Decimal, settled_at: datetime, cost_basis: str = "UNKNOWN",
        audit_event: Mapping[str, str] | None = None,
    ) -> UsageReservation: ...
    def release_before_invocation(self, reservation_id: str, *, business_id: str,
                                  audit_event: Mapping[str, str]) -> UsageReservation: ...


class ProviderOperationFailed(UsageControlError):
    def __init__(self, reservation_id: str) -> None:
        self.reservation_id = reservation_id
        super().__init__(
            f"provider operation failed or has an unknown outcome; reservation retained: {reservation_id}"
        )


class ProviderInvocationNotStarted(UsageControlError):
    """The provider adapter was not entered; exact reservation was released."""
    def __init__(self, reservation_id: str) -> None:
        self.reservation_id = reservation_id
        super().__init__(f"provider operation was not started; reservation released: {reservation_id}")


class ProviderAccountingFailed(UsageControlError):
    def __init__(
        self, reservation_id: str, *, receipt: ProviderUsageReceipt | None = None,
        result: object | None = None, reservation: UsageReservation | None = None,
    ) -> None:
        self.reservation_id = reservation_id
        self.receipt = receipt
        # Present only after provider operation returned. These references let a
        # caller reconcile a lost settlement acknowledgement without replaying it.
        self.result = result
        self.reservation = reservation
        super().__init__(
            f"provider usage could not be safely metered; reservation retained: {reservation_id}"
        )


@dataclass(frozen=True, slots=True)
class ProviderUsageReceipt:
    provider_id: str
    service_id: str
    attempt_id: str
    provider_request_id: str
    units: int
    actual_cost: Decimal
    currency: str
    provider_receipt_ref: str
    cost_basis: str = "PROVIDER_REPORTED"

    def __post_init__(self) -> None:
        for name in ("provider_id", "service_id", "attempt_id", "provider_request_id", "currency", "provider_receipt_ref"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required in a provider usage receipt")
        if len(self.currency) != 3 or self.currency.upper() != self.currency:
            raise ValueError("receipt currency must be a three-letter uppercase code")
        if self.cost_basis not in {"PROVIDER_REPORTED", "PROVIDER_ESTIMATE", "FIXED_RATE_ESTIMATE", "ZERO_COST", "UNKNOWN"}:
            raise ValueError("unsupported provider usage cost basis")
        if isinstance(self.units, bool) or not isinstance(self.units, int) or self.units < 0:
            raise ValueError("receipt units must be a non-negative integer")
        if isinstance(self.actual_cost, bool):
            raise ValueError("receipt actual_cost must be a finite non-negative Decimal")
        cost = self.actual_cost if isinstance(self.actual_cost, Decimal) else Decimal(str(self.actual_cost))
        if not cost.is_finite() or cost < 0:
            raise ValueError("receipt actual_cost must be a finite non-negative Decimal")
        object.__setattr__(self, "actual_cost", cost)


@dataclass(frozen=True, slots=True)
class ProviderExecutionReceipt(Generic[T]):
    result: T
    reservation: UsageReservation
    settlement: UsageReservation
    usage_receipt: ProviderUsageReceipt | None = None


class GovernedProviderExecutor:
    """Execute provider operations only after matching Business-scoped reservations."""

    @property
    def usage_guard(self) -> ProviderUsageGuard:
        """Expose the exact injected guard for deployment composition verification."""
        return self._usage_guard

    def __init__(self, usage_guard: ProviderUsageGuard) -> None:
        required = ("get_policy", "reserve", "settle")
        if any(not callable(getattr(usage_guard, name, None)) for name in required):
            raise TypeError("usage_guard must implement the ProviderUsageGuard port")
        self._usage_guard = usage_guard

    def _reserve(
        self, *, policy_id: str, business_id: str, provider_id: str, service_id: str,
        idempotency_key: str, units: int, reserved_cost: Decimal, currency: str,
        occurred_at: datetime, reservation_id: str,
        audit_event: Mapping[str, str] | None = None,
    ) -> UsageReservation:
        policy = self._usage_guard.get_policy(policy_id, business_id=business_id)
        if policy.provider_id != provider_id or policy.service_id != service_id:
            raise UsageControlError("provider execution does not match the reserved policy")
        return self._usage_guard.reserve(
            policy_id=policy_id, business_id=business_id,
            idempotency_key=idempotency_key, units=units,
            reserved_cost=reserved_cost, currency=currency,
            occurred_at=occurred_at, reservation_id=reservation_id,
            reject_existing=True, audit_event=audit_event,
        )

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
        reservation = self._reserve(
            policy_id=policy_id, business_id=business_id, provider_id=provider_id,
            service_id=service_id, idempotency_key=idempotency_key, units=units,
            reserved_cost=reserved_cost, currency=currency, occurred_at=occurred_at,
            reservation_id=reservation_id,
        )
        try:
            result = operation()
        except Exception as exc:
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

    async def execute_async(
        self, *, policy_id: str, business_id: str, provider_id: str, service_id: str,
        idempotency_key: str, units: int, reserved_cost: Decimal, currency: str,
        occurred_at: datetime, reservation_id: str,
        operation: Callable[[], Awaitable[T]],
        usage_receipt: Callable[[T], ProviderUsageReceipt | Awaitable[ProviderUsageReceipt]],
        pre_invocation_guard: Callable[[], None] | None = None,
        usage_event: Callable[[str, UsageReservation, ProviderUsageReceipt | None], None | Awaitable[None]] | None = None,
        reservation_audit_event: Callable[[str], Mapping[str, str]] | None = None,
        settlement_audit_event: Callable[[UsageReservation, ProviderUsageReceipt], Mapping[str, str]] | None = None,
        pre_invocation_release_audit_event: Callable[[UsageReservation], Mapping[str, str]] | None = None,
        settled_at: datetime | None = None,
    ) -> ProviderExecutionReceipt[T]:
        """Reserve, await provider, validate its typed receipt, then settle.

        Any cancellation after reservation is treated as ambiguous and leaves the
        reservation committed. Receipt identity must match the exact attempt.
        """
        if not callable(operation) or not callable(usage_receipt):
            raise TypeError("operation and usage_receipt must be callable")
        if pre_invocation_guard is not None and not callable(pre_invocation_guard):
            raise TypeError("pre_invocation_guard must be callable when configured")
        reservation = self._reserve(
            policy_id=policy_id, business_id=business_id, provider_id=provider_id,
            service_id=service_id, idempotency_key=idempotency_key, units=units,
            reserved_cost=reserved_cost, currency=currency, occurred_at=occurred_at,
            reservation_id=reservation_id,
            audit_event=(reservation_audit_event(reservation_id) if reservation_audit_event is not None else None),
        )
        async def emit_usage_event(outcome: str, item: UsageReservation, receipt: ProviderUsageReceipt | None = None) -> None:
            if usage_event is None:
                return
            emitted = usage_event(outcome, item, receipt)
            if inspect.isawaitable(emitted):
                await emitted

        try:
            await emit_usage_event("usage_reserved", reservation)
        except (Exception, asyncio.CancelledError) as exc:
            # The provider operation has not been entered yet. Even cancellation
            # during the pre-invocation audit gate is safe to release atomically.
            release = getattr(self._usage_guard, "release_before_invocation", None)
            if not callable(release) or pre_invocation_release_audit_event is None:
                raise ProviderAccountingFailed(reservation.reservation_id) from exc
            try:
                release(reservation.reservation_id, business_id=business_id,
                        audit_event=pre_invocation_release_audit_event(reservation))
            except Exception as release_error:
                raise ProviderAccountingFailed(reservation.reservation_id) from release_error
            raise ProviderInvocationNotStarted(reservation.reservation_id) from exc

        if pre_invocation_guard is not None:
            try:
                guard_result = pre_invocation_guard()
                if inspect.isawaitable(guard_result):
                    await guard_result
            except Exception as exc:
                # A pre-invocation guard failed before adapter I/O. Release the
                # Business usage reservation; the guard owns its own conservative
                # account-rate reservation semantics.
                release = getattr(self._usage_guard, "release_before_invocation", None)
                if not callable(release) or pre_invocation_release_audit_event is None:
                    raise ProviderAccountingFailed(reservation.reservation_id) from exc
                try:
                    release(
                        reservation.reservation_id, business_id=business_id,
                        audit_event=pre_invocation_release_audit_event(reservation),
                    )
                except Exception as release_error:
                    raise ProviderAccountingFailed(reservation.reservation_id) from release_error
                raise ProviderInvocationNotStarted(reservation.reservation_id) from exc

        try:
            pending = operation()
            if not inspect.isawaitable(pending):
                raise TypeError("async provider operation must return an awaitable")
            result = await pending
        except asyncio.CancelledError as exc:
            try:
                await emit_usage_event("usage_reconciliation_required", reservation)
            except Exception:
                pass
            raise ProviderOperationFailed(reservation.reservation_id) from exc
        except Exception as exc:
            try:
                await emit_usage_event("usage_reconciliation_required", reservation)
            except Exception:
                pass
            raise ProviderOperationFailed(reservation.reservation_id) from exc

        receipt: ProviderUsageReceipt | None = None
        try:
            extracted = usage_receipt(result)
            receipt = await extracted if inspect.isawaitable(extracted) else extracted
            if not isinstance(receipt, ProviderUsageReceipt):
                raise TypeError("provider must return a typed ProviderUsageReceipt")
            if (
                receipt.provider_id != provider_id
                or receipt.service_id != service_id
                or receipt.attempt_id != idempotency_key
                or receipt.currency != currency
            ):
                raise UsageControlError("provider usage receipt identity does not match the reserved attempt")
            audit_event = (
                settlement_audit_event(reservation, receipt)
                if settlement_audit_event is not None else None
            )
            settlement = self._usage_guard.settle(
                reservation.reservation_id, business_id=business_id,
                actual_units=receipt.units, actual_cost=receipt.actual_cost,
                settled_at=settled_at or datetime.now(timezone.utc), cost_basis=receipt.cost_basis,
                audit_event=audit_event,
            )
            if settlement_audit_event is not None:
                # The immutable settlement event is already committed in the
                # same transaction as usage state. A downstream notifier is
                # best-effort; the outbox relay owns eventual Foundation delivery.
                try:
                    await emit_usage_event("usage_settled", settlement, receipt)
                except Exception:
                    pass
            else:
                await emit_usage_event("usage_settled", settlement, receipt)
        except asyncio.CancelledError as exc:
            try:
                await emit_usage_event("usage_reconciliation_required", reservation, receipt)
            except Exception:
                pass
            raise ProviderAccountingFailed(
                reservation.reservation_id, receipt=receipt, result=result, reservation=reservation,
            ) from exc
        except UsageSettlementExceeded as exc:
            try:
                await emit_usage_event("usage_reconciliation_required", reservation, receipt)
            except Exception:
                pass
            raise ProviderAccountingFailed(
                reservation.reservation_id, receipt=receipt, result=result, reservation=reservation,
            ) from exc
        except Exception as exc:
            try:
                await emit_usage_event("usage_reconciliation_required", reservation, receipt)
            except Exception:
                pass
            raise ProviderAccountingFailed(
                reservation.reservation_id, receipt=receipt, result=result, reservation=reservation,
            ) from exc
        return ProviderExecutionReceipt(result, reservation, settlement, receipt)
