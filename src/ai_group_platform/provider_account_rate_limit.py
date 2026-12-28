"""PostgreSQL shared provider-account minute/day request-rate limiter.

Limits are explicit deployment configuration, shared across all workers using
the same database/account reference. The account reference is opaque metadata,
never a credential. Reservations are conservative: once marked INVOKED they
are never refunded, including unknown outcomes.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any


class ProviderAccountRateLimitError(RuntimeError):
    """A configured provider-account rate limit prevents another request."""


class ProviderAccountRateLimitExceeded(ProviderAccountRateLimitError):
    """The configured minute/day request budget is definitively exhausted."""


class ProviderAccountRateLimitNotConfigured(RuntimeError):
    """No trusted account-level rate configuration exists."""


class ProviderAccountRateReservationConflict(RuntimeError):
    """The same attempt identity was already reserved or invoked."""


@dataclass(frozen=True, slots=True)
class ProviderAccountRateLimit:
    account_ref: str
    provider_id: str
    service_id: str
    requests_per_minute: int
    requests_per_day: int
    active: bool = True

    def __post_init__(self) -> None:
        for name in ("account_ref", "provider_id", "service_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError(f"{name} must be non-empty text <=256 characters")
        for name in ("requests_per_minute", "requests_per_day"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if not isinstance(self.active, bool):
            raise ValueError("active must be boolean")


@dataclass(frozen=True, slots=True)
class ProviderAccountRateReservation:
    reservation_id: str
    account_ref: str
    provider_id: str
    service_id: str
    idempotency_key: str
    minute_window_start: datetime
    day_window_start: datetime
    status: str
    created_at: datetime


def _aware(value: datetime, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def _minute_bucket(value: datetime) -> datetime:
    instant = _aware(value, "occurred_at")
    return instant.replace(second=0, microsecond=0)


def _day_bucket(value: datetime) -> datetime:
    instant = _aware(value, "occurred_at")
    return instant.replace(hour=0, minute=0, second=0, microsecond=0)


class PostgreSQLProviderAccountRateLimiter:
    """Atomic account-level fixed-window limiter shared across DB connections."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)) or not callable(getattr(connection, "transaction", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _limit(row) -> ProviderAccountRateLimit:
        return ProviderAccountRateLimit(
            account_ref=row[0], provider_id=row[1], service_id=row[2],
            requests_per_minute=row[3], requests_per_day=row[4], active=row[5],
        )

    @staticmethod
    def _reservation(row) -> ProviderAccountRateReservation:
        return ProviderAccountRateReservation(
            reservation_id=row[0], account_ref=row[1], provider_id=row[2],
            service_id=row[3], idempotency_key=row[4],
            minute_window_start=row[5], day_window_start=row[6],
            status=row[7], created_at=row[8],
        )

    def add_limit(self, limit: ProviderAccountRateLimit) -> ProviderAccountRateLimit:
        if not isinstance(limit, ProviderAccountRateLimit):
            raise TypeError("limit must be ProviderAccountRateLimit")
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO provider_account_rate_limits
                    (account_ref,provider_id,service_id,requests_per_minute,requests_per_day,active)
                    VALUES (%s,%s,%s,%s,%s,%s)""",
                    (limit.account_ref, limit.provider_id, limit.service_id,
                     limit.requests_per_minute, limit.requests_per_day, limit.active),
                )
        return limit

    def get_limit(self, *, account_ref: str, provider_id: str, service_id: str) -> ProviderAccountRateLimit:
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT account_ref,provider_id,service_id,requests_per_minute,
                    requests_per_day,active FROM provider_account_rate_limits
                    WHERE account_ref=%s AND provider_id=%s AND service_id=%s""",
                    (account_ref, provider_id, service_id),
                )
                row = cur.fetchone()
        if row is None:
            raise ProviderAccountRateLimitNotConfigured("provider account rate limit is not configured")
        return self._limit(row)

    def reserve(
        self, *, account_ref: str, provider_id: str, service_id: str,
        idempotency_key: str, reservation_id: str, occurred_at: datetime,
    ) -> ProviderAccountRateReservation:
        for name, value in (("account_ref", account_ref), ("provider_id", provider_id),
                            ("service_id", service_id), ("idempotency_key", idempotency_key),
                            ("reservation_id", reservation_id)):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError(f"{name} must be non-empty text <=256 characters")
        instant = _aware(occurred_at, "occurred_at")
        minute = _minute_bucket(instant)
        day = _day_bucket(instant)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT account_ref,provider_id,service_id,requests_per_minute,
                    requests_per_day,active,minute_window_start,minute_count,
                    day_window_start,day_count
                    FROM provider_account_rate_limits
                    WHERE account_ref=%s AND provider_id=%s AND service_id=%s
                    FOR UPDATE""",
                    (account_ref, provider_id, service_id),
                )
                row = cur.fetchone()
                if row is None:
                    raise ProviderAccountRateLimitNotConfigured("provider account rate limit is not configured")
                limit = self._limit(row[:6])
                if not limit.active:
                    raise ProviderAccountRateLimitError("provider account rate limit is administratively disabled")
                cur.execute(
                    """SELECT reservation_id FROM provider_account_rate_reservations
                    WHERE account_ref=%s AND provider_id=%s AND service_id=%s AND idempotency_key=%s""",
                    (account_ref, provider_id, service_id, idempotency_key),
                )
                if cur.fetchone() is not None:
                    raise ProviderAccountRateReservationConflict("attempt already has an account-rate reservation")
                minute_start = row[6] if row[6] == minute else minute
                minute_count = int(row[7]) if row[6] == minute else 0
                day_start = row[8] if row[8] == day else day
                day_count = int(row[9]) if row[8] == day else 0
                if minute_count >= limit.requests_per_minute:
                    raise ProviderAccountRateLimitExceeded("provider account requests-per-minute limit is exhausted")
                if day_count >= limit.requests_per_day:
                    raise ProviderAccountRateLimitExceeded("provider account requests-per-day limit is exhausted")
                cur.execute(
                    """UPDATE provider_account_rate_limits
                    SET minute_window_start=%s,minute_count=%s,
                        day_window_start=%s,day_count=%s
                    WHERE account_ref=%s AND provider_id=%s AND service_id=%s""",
                    (minute_start, minute_count + 1, day_start, day_count + 1,
                     account_ref, provider_id, service_id),
                )
                cur.execute(
                    """INSERT INTO provider_account_rate_reservations
                    (reservation_id,account_ref,provider_id,service_id,idempotency_key,
                     minute_window_start,day_window_start,status,created_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,'RESERVED',%s)
                    RETURNING reservation_id,account_ref,provider_id,service_id,idempotency_key,
                              minute_window_start,day_window_start,status,created_at""",
                    (reservation_id, account_ref, provider_id, service_id, idempotency_key,
                     minute, day, instant),
                )
                return self._reservation(cur.fetchone())

    def mark_invoked(self, reservation_id: str, *, occurred_at: datetime) -> ProviderAccountRateReservation:
        instant = _aware(occurred_at, "occurred_at")
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT reservation_id,account_ref,provider_id,service_id,idempotency_key,
                    minute_window_start,day_window_start,status,created_at
                    FROM provider_account_rate_reservations WHERE reservation_id=%s FOR UPDATE""",
                    (reservation_id,),
                )
                row = cur.fetchone()
                if row is None:
                    raise ProviderAccountRateReservationConflict("account-rate reservation does not exist")
                item = self._reservation(row)
                if item.status == "INVOKED":
                    return item
                if item.status != "RESERVED":
                    raise ProviderAccountRateReservationConflict("released account-rate reservation cannot be invoked")
                cur.execute(
                    "UPDATE provider_account_rate_reservations SET status='INVOKED' WHERE reservation_id=%s",
                    (reservation_id,),
                )
                return ProviderAccountRateReservation(
                    item.reservation_id, item.account_ref, item.provider_id, item.service_id,
                    item.idempotency_key, item.minute_window_start, item.day_window_start,
                    "INVOKED", item.created_at,
                )

    def release_before_invocation(self, reservation_id: str) -> ProviderAccountRateReservation:
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT reservation_id,account_ref,provider_id,service_id,idempotency_key,
                    minute_window_start,day_window_start,status,created_at
                    FROM provider_account_rate_reservations WHERE reservation_id=%s FOR UPDATE""",
                    (reservation_id,),
                )
                row = cur.fetchone()
                if row is None:
                    raise ProviderAccountRateReservationConflict("account-rate reservation does not exist")
                item = self._reservation(row)
                if item.status == "RELEASED":
                    return item
                if item.status != "RESERVED":
                    raise ProviderAccountRateReservationConflict("invoked or uncertain attempts cannot refund account quota")
                cur.execute(
                    """SELECT minute_window_start,minute_count,day_window_start,day_count
                    FROM provider_account_rate_limits
                    WHERE account_ref=%s AND provider_id=%s AND service_id=%s FOR UPDATE""",
                    (item.account_ref, item.provider_id, item.service_id),
                )
                counters = cur.fetchone()
                if counters is None:
                    raise ProviderAccountRateLimitNotConfigured("provider account rate limit disappeared")
                minute_count = max(0, int(counters[1]) - 1) if counters[0] == item.minute_window_start else counters[1]
                day_count = max(0, int(counters[3]) - 1) if counters[2] == item.day_window_start else counters[3]
                cur.execute(
                    """UPDATE provider_account_rate_limits SET minute_count=%s,day_count=%s
                    WHERE account_ref=%s AND provider_id=%s AND service_id=%s""",
                    (minute_count, day_count, item.account_ref, item.provider_id, item.service_id),
                )
                cur.execute(
                    "UPDATE provider_account_rate_reservations SET status='RELEASED' WHERE reservation_id=%s",
                    (reservation_id,),
                )
                return ProviderAccountRateReservation(
                    item.reservation_id, item.account_ref, item.provider_id, item.service_id,
                    item.idempotency_key, item.minute_window_start, item.day_window_start,
                    "RELEASED", item.created_at,
                )
