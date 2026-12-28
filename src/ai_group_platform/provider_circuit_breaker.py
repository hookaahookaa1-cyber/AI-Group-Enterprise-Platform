"""Durable, account-scoped adaptive circuit breaker for Group provider calls.

The breaker is a pre-invocation safety gate. It never performs health probes.
Only the governed invocation wrapper may record a definitive provider failure;
authorization, disclosure, usage-budget, accounting and ambiguous outcomes must
not be reported as provider-health failures.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import StrEnum
from threading import RLock
from typing import Protocol


class ProviderCircuitState(StrEnum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


class ProviderCircuitOpen(RuntimeError):
    """Provider circuit is open or its single half-open recovery lease is held."""


@dataclass(frozen=True, slots=True)
class ProviderCircuitPolicy:
    failure_threshold: int = 5
    failure_window: timedelta = timedelta(minutes=2)
    open_duration: timedelta = timedelta(minutes=1)
    half_open_lease: timedelta = timedelta(seconds=30)

    def __post_init__(self) -> None:
        if isinstance(self.failure_threshold, bool) or not isinstance(self.failure_threshold, int) or self.failure_threshold < 1:
            raise ValueError("failure_threshold must be a positive integer")
        for name in ("failure_window", "open_duration", "half_open_lease"):
            value = getattr(self, name)
            if not isinstance(value, timedelta) or value.total_seconds() <= 0:
                raise ValueError(f"{name} must be a positive timedelta")


@dataclass(frozen=True, slots=True)
class ProviderCircuitSnapshot:
    account_ref: str
    provider_id: str
    service_id: str
    state: ProviderCircuitState
    failure_count: int
    window_started_at: datetime | None
    open_until: datetime | None
    half_open_lease_until: datetime | None
    updated_at: datetime


class ProviderCircuitStore(Protocol):
    def try_acquire(self, *, account_ref: str, provider_id: str, service_id: str,
                    now: datetime, policy: ProviderCircuitPolicy) -> bool: ...
    def record_success(self, *, account_ref: str, provider_id: str, service_id: str,
                       now: datetime) -> ProviderCircuitSnapshot: ...
    def record_failure(self, *, account_ref: str, provider_id: str, service_id: str,
                       now: datetime, policy: ProviderCircuitPolicy) -> ProviderCircuitSnapshot: ...
    def get(self, *, account_ref: str, provider_id: str, service_id: str) -> ProviderCircuitSnapshot | None: ...


def _instant(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("circuit timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def _scope(account_ref: str, provider_id: str, service_id: str) -> tuple[str, str, str]:
    for name, value in (("account_ref", account_ref), ("provider_id", provider_id), ("service_id", service_id)):
        if not isinstance(value, str) or not value.strip() or len(value) > 256:
            raise ValueError(f"{name} must be non-empty text <=256 characters")
    return account_ref, provider_id, service_id


class InMemoryProviderCircuitStore:
    """Thread-safe reference implementation for deterministic tests and local runs."""

    def __init__(self) -> None:
        self._rows: dict[tuple[str, str, str], ProviderCircuitSnapshot] = {}
        self._lock = RLock()

    def try_acquire(self, *, account_ref, provider_id, service_id, now, policy) -> bool:
        key = _scope(account_ref, provider_id, service_id)
        now = _instant(now)
        with self._lock:
            row = self._rows.get(key)
            if row is None or row.state == ProviderCircuitState.CLOSED:
                return True
            if row.state == ProviderCircuitState.OPEN:
                if row.open_until is None or now < row.open_until:
                    return False
                row = ProviderCircuitSnapshot(*key, ProviderCircuitState.HALF_OPEN,
                    row.failure_count, row.window_started_at, row.open_until,
                    now + policy.half_open_lease, now)
                self._rows[key] = row
                return True
            if row.half_open_lease_until is not None and now >= row.half_open_lease_until:
                self._rows[key] = ProviderCircuitSnapshot(*key, ProviderCircuitState.HALF_OPEN,
                    row.failure_count, row.window_started_at, row.open_until,
                    now + policy.half_open_lease, now)
                return True
            return False

    def record_success(self, *, account_ref, provider_id, service_id, now):
        key = _scope(account_ref, provider_id, service_id)
        now = _instant(now)
        with self._lock:
            row = ProviderCircuitSnapshot(*key, ProviderCircuitState.CLOSED, 0, None, None, None, now)
            self._rows[key] = row
            return row

    def record_failure(self, *, account_ref, provider_id, service_id, now, policy):
        key = _scope(account_ref, provider_id, service_id)
        now = _instant(now)
        with self._lock:
            old = self._rows.get(key)
            if old and old.state == ProviderCircuitState.HALF_OPEN:
                count, started = policy.failure_threshold, old.window_started_at or now
            elif old and old.window_started_at and now - old.window_started_at <= policy.failure_window:
                count, started = old.failure_count + 1, old.window_started_at
            else:
                count, started = 1, now
            state = ProviderCircuitState.OPEN if count >= policy.failure_threshold else ProviderCircuitState.CLOSED
            row = ProviderCircuitSnapshot(*key, state, count, started,
                now + policy.open_duration if state == ProviderCircuitState.OPEN else None,
                None, now)
            self._rows[key] = row
            return row

    def get(self, *, account_ref, provider_id, service_id):
        key = _scope(account_ref, provider_id, service_id)
        with self._lock:
            return self._rows.get(key)


class PostgreSQLProviderCircuitStore:
    """PostgreSQL implementation using row locks for cross-worker atomic transitions."""

    def __init__(self, connection) -> None:
        if not callable(getattr(connection, "cursor", None)) or not callable(getattr(connection, "transaction", None)):
            raise TypeError("caller-managed PostgreSQL connection is required")
        self._connection = connection

    @staticmethod
    def _snapshot(row) -> ProviderCircuitSnapshot:
        return ProviderCircuitSnapshot(
            row[0], row[1], row[2], ProviderCircuitState(row[3]), int(row[4]),
            row[5], row[6], row[7], row[8],
        )

    def _locked(self, cur, key):
        cur.execute(
            """INSERT INTO provider_search_circuit_states
            (account_ref,provider_id,service_id,state,failure_count,updated_at)
            VALUES (%s,%s,%s,'CLOSED',0,%s) ON CONFLICT DO NOTHING""",
            (*key, datetime.now(timezone.utc)),
        )
        cur.execute(
            """SELECT account_ref,provider_id,service_id,state,failure_count,
            window_started_at,open_until,half_open_lease_until,updated_at
            FROM provider_search_circuit_states
            WHERE account_ref=%s AND provider_id=%s AND service_id=%s FOR UPDATE""",
            key,
        )
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("provider circuit state row could not be locked")
        return self._snapshot(row)

    def try_acquire(self, *, account_ref, provider_id, service_id, now, policy):
        key = _scope(account_ref, provider_id, service_id)
        now = _instant(now)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                row = self._locked(cur, key)
                if row.state == ProviderCircuitState.CLOSED:
                    return True
                if row.state == ProviderCircuitState.OPEN:
                    if row.open_until is None or now < row.open_until:
                        return False
                    cur.execute(
                        """UPDATE provider_search_circuit_states SET state='HALF_OPEN',
                        half_open_lease_until=%s,updated_at=%s
                        WHERE account_ref=%s AND provider_id=%s AND service_id=%s""",
                        (now + policy.half_open_lease, now, *key),
                    )
                    return True
                if row.half_open_lease_until is not None and now >= row.half_open_lease_until:
                    cur.execute(
                        """UPDATE provider_search_circuit_states SET half_open_lease_until=%s,updated_at=%s
                        WHERE account_ref=%s AND provider_id=%s AND service_id=%s""",
                        (now + policy.half_open_lease, now, *key),
                    )
                    return True
                return False

    def record_success(self, *, account_ref, provider_id, service_id, now):
        key = _scope(account_ref, provider_id, service_id)
        now = _instant(now)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                self._locked(cur, key)
                cur.execute(
                    """UPDATE provider_search_circuit_states SET state='CLOSED',failure_count=0,
                    window_started_at=NULL,open_until=NULL,half_open_lease_until=NULL,updated_at=%s
                    WHERE account_ref=%s AND provider_id=%s AND service_id=%s""",
                    (now, *key),
                )
                cur.execute(
                    """SELECT account_ref,provider_id,service_id,state,failure_count,
                    window_started_at,open_until,half_open_lease_until,updated_at
                    FROM provider_search_circuit_states WHERE account_ref=%s AND provider_id=%s AND service_id=%s""",
                    key,
                )
                return self._snapshot(cur.fetchone())

    def record_failure(self, *, account_ref, provider_id, service_id, now, policy):
        key = _scope(account_ref, provider_id, service_id)
        now = _instant(now)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                old = self._locked(cur, key)
                if old.state == ProviderCircuitState.HALF_OPEN:
                    count, started = policy.failure_threshold, old.window_started_at or now
                elif old.window_started_at and now - old.window_started_at <= policy.failure_window:
                    count, started = old.failure_count + 1, old.window_started_at
                else:
                    count, started = 1, now
                state = ProviderCircuitState.OPEN if count >= policy.failure_threshold else ProviderCircuitState.CLOSED
                cur.execute(
                    """UPDATE provider_search_circuit_states SET state=%s,failure_count=%s,
                    window_started_at=%s,open_until=%s,half_open_lease_until=NULL,updated_at=%s
                    WHERE account_ref=%s AND provider_id=%s AND service_id=%s""",
                    (state.value, count, started,
                     now + policy.open_duration if state == ProviderCircuitState.OPEN else None,
                     now, *key),
                )
                cur.execute(
                    """SELECT account_ref,provider_id,service_id,state,failure_count,
                    window_started_at,open_until,half_open_lease_until,updated_at
                    FROM provider_search_circuit_states WHERE account_ref=%s AND provider_id=%s AND service_id=%s""",
                    key,
                )
                return self._snapshot(cur.fetchone())

    def get(self, *, account_ref, provider_id, service_id):
        key = _scope(account_ref, provider_id, service_id)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT account_ref,provider_id,service_id,state,failure_count,
                    window_started_at,open_until,half_open_lease_until,updated_at
                    FROM provider_search_circuit_states WHERE account_ref=%s AND provider_id=%s AND service_id=%s""",
                    key,
                )
                row = cur.fetchone()
        return self._snapshot(row) if row else None
