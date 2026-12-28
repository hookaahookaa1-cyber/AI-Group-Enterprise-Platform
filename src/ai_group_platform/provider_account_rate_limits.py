"""PostgreSQL-backed, provider-account-wide request-window admission.

The account reference is an opaque deployment identifier, never a credential.
Each admitted outbound request is counted conservatively before network I/O.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from .usage import UsageControlError, UsageQuotaExceeded, _aware


class ProviderAccountRateLimitExceeded(UsageQuotaExceeded):
    """The shared provider-account minute or daily request window is exhausted."""


class ProviderAccountAttemptAlreadyRecorded(UsageControlError):
    """An attempt ID was already admitted; it must not be sent a second time."""


class ProviderAccountNotConfigured(UsageControlError):
    """No explicit provider-account limit configuration exists."""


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
            if not isinstance(value, str) or not value.strip() or len(value) > 128:
                raise ValueError(f"{name} must be non-empty text <=128 characters")
        for name in ("requests_per_minute", "requests_per_day"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if self.requests_per_minute > self.requests_per_day:
            raise ValueError("minute limit cannot exceed daily limit")
        if not isinstance(self.active, bool):
            raise ValueError("active must be boolean")


class PostgreSQLProviderAccountRateLimiter:
    """Atomically reserve minute/day request capacity across all app workers."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)) or not callable(getattr(connection, "transaction", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    def add_account(self, limit: ProviderAccountRateLimit) -> ProviderAccountRateLimit:
        if not isinstance(limit, ProviderAccountRateLimit):
            raise TypeError("limit must be a ProviderAccountRateLimit")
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

    def acquire_batch(
        self, *, account_ref: str, provider_id: str, service_id: str,
        idempotency_key: str, units: int, occurred_at: datetime,
    ) -> None:
        for name, value in (("account_ref", account_ref), ("provider_id", provider_id),
                            ("service_id", service_id), ("idempotency_key", idempotency_key)):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError(f"{name} must be non-empty text <=256 characters")
        if isinstance(units, bool) or not isinstance(units, int) or not 1 <= units <= 100:
            raise ValueError("units must be between 1 and 100")
        instant = _aware(occurred_at, "occurred_at").astimezone(timezone.utc)
        minute_start = instant.replace(second=0, microsecond=0)
        day_start = instant.replace(hour=0, minute=0, second=0, microsecond=0)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT provider_id,service_id,requests_per_minute,requests_per_day,active
                       FROM provider_account_rate_limits WHERE account_ref=%s FOR SHARE""",
                    (account_ref,),
                )
                row = cur.fetchone()
                if row is None:
                    raise ProviderAccountNotConfigured(account_ref)
                configured_provider, configured_service, minute_limit, day_limit, active = row
                if configured_provider != provider_id or configured_service != service_id:
                    raise UsageControlError("provider account rate-limit identity mismatch")
                if active is not True:
                    raise ProviderAccountNotConfigured("provider account rate limit is inactive")
                cur.execute(
                    """INSERT INTO provider_account_rate_limit_attempts
                       (account_ref,idempotency_key,provider_id,service_id,units,occurred_at)
                       VALUES (%s,%s,%s,%s,%s,%s)
                       ON CONFLICT (account_ref,idempotency_key) DO NOTHING""",
                    (account_ref, idempotency_key, provider_id, service_id, units, instant),
                )
                if cur.rowcount != 1:
                    raise ProviderAccountAttemptAlreadyRecorded(idempotency_key)
                for kind, start, limit in (
                    ("minute", minute_start, minute_limit),
                    ("day", day_start, day_limit),
                ):
                    cur.execute(
                        """INSERT INTO provider_account_rate_limit_windows
                           (account_ref,window_kind,window_start,request_count)
                           VALUES (%s,%s,%s,%s)
                           ON CONFLICT (account_ref,window_kind,window_start)
                           DO UPDATE SET request_count =
                               provider_account_rate_limit_windows.request_count + EXCLUDED.request_count
                           WHERE provider_account_rate_limit_windows.request_count + EXCLUDED.request_count <= %s
                           RETURNING request_count""",
                        (account_ref, kind, start, units, limit),
                    )
                    if cur.fetchone() is None:
                        raise ProviderAccountRateLimitExceeded(
                            f"shared provider account {kind} request window is exhausted"
                        )

    def snapshot(self, *, account_ref: str, occurred_at: datetime) -> dict[str, int | str]:
        instant = _aware(occurred_at, "occurred_at").astimezone(timezone.utc)
        minute_start = instant.replace(second=0, microsecond=0)
        day_start = instant.replace(hour=0, minute=0, second=0, microsecond=0)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT l.requests_per_minute,l.requests_per_day,
                       COALESCE(m.request_count,0),COALESCE(d.request_count,0)
                       FROM provider_account_rate_limits l
                       LEFT JOIN provider_account_rate_limit_windows m
                         ON m.account_ref=l.account_ref AND m.window_kind='minute' AND m.window_start=%s
                       LEFT JOIN provider_account_rate_limit_windows d
                         ON d.account_ref=l.account_ref AND d.window_kind='day' AND d.window_start=%s
                       WHERE l.account_ref=%s""",
                    (minute_start, day_start, account_ref),
                )
                row = cur.fetchone()
        if row is None:
            raise ProviderAccountNotConfigured(account_ref)
        return {
            "requests_per_minute": int(row[0]), "requests_per_day": int(row[1]),
            "minute_reserved": int(row[2]), "day_reserved": int(row[3]),
        }
