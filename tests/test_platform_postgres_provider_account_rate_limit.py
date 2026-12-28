"""PostgreSQL conformance for shared provider-account request-rate limits."""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import threading
import unittest

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.provider_account_rate_limit import (
    PostgreSQLProviderAccountRateLimiter,
    ProviderAccountRateLimit,
    ProviderAccountRateLimitError,
    ProviderAccountRateLimitNotConfigured,
    ProviderAccountRateReservationConflict,
)

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN") or os.environ.get("TIA_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable AI_GROUP_POSTGRES_DSN")
class PostgreSQLProviderAccountRateLimiterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DSN)
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS provider_account_rate_reservations CASCADE")
            cur.execute("DROP TABLE IF EXISTS provider_account_rate_limits CASCADE")
            cur.execute(Path("db/migrations/platform/0002_create_provider_account_rate_limits.sql").read_text())
        cls.connection.commit()

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS provider_account_rate_reservations CASCADE")
            cur.execute("DROP TABLE IF EXISTS provider_account_rate_limits CASCADE")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("TRUNCATE provider_account_rate_reservations,provider_account_rate_limits CASCADE")
        self.connection.commit()
        self.now = datetime(2026, 12, 28, 12, 0, 10, tzinfo=timezone.utc)
        self.limiter = PostgreSQLProviderAccountRateLimiter(self.connection)
        self.limiter.add_limit(ProviderAccountRateLimit(
            account_ref="opaque-you-account", provider_id="you.com",
            service_id="you.web_search", requests_per_minute=2,
            requests_per_day=3,
        ))

    def reserve(self, key, rid, *, at=None, limiter=None):
        return (limiter or self.limiter).reserve(
            account_ref="opaque-you-account", provider_id="you.com",
            service_id="you.web_search", idempotency_key=key,
            reservation_id=rid, occurred_at=at or self.now,
        )

    def test_limits_are_shared_across_businesses_and_connections(self):
        first = self.reserve("business-a-attempt", "rate-a")
        second = self.reserve("business-b-attempt", "rate-b")
        self.assertEqual(first.status, "RESERVED")
        self.assertEqual(second.status, "RESERVED")
        with self.assertRaises(ProviderAccountRateLimitError):
            self.reserve("business-c-attempt", "rate-c")

    def test_minute_and_day_windows_reset_independently(self):
        self.reserve("minute-1", "rate-1")
        self.reserve("minute-2", "rate-2")
        with self.assertRaisesRegex(ProviderAccountRateLimitError, "per-minute"):
            self.reserve("minute-3", "rate-3")
        after_minute = self.now + timedelta(minutes=1)
        self.reserve("minute-4", "rate-4", at=after_minute)
        with self.assertRaisesRegex(ProviderAccountRateLimitError, "per-day"):
            self.reserve("day-overflow", "rate-5", at=after_minute)
        next_day = self.now + timedelta(days=1)
        self.reserve("day-reset", "rate-6", at=next_day)

    def test_only_proven_pre_invocation_reservation_can_be_released(self):
        reserved = self.reserve("release-me", "rate-release")
        released = self.limiter.release_before_invocation(reserved.reservation_id)
        self.assertEqual(released.status, "RELEASED")
        self.limiter.release_before_invocation(reserved.reservation_id)
        self.reserve("replacement", "rate-replacement")
        self.reserve("replacement-2", "rate-replacement-2")

    def test_invoked_attempt_cannot_refund_rate_capacity(self):
        reserved = self.reserve("invoked", "rate-invoked")
        invoked = self.limiter.mark_invoked(reserved.reservation_id, occurred_at=self.now)
        self.assertEqual(invoked.status, "INVOKED")
        with self.assertRaises(ProviderAccountRateReservationConflict):
            self.limiter.release_before_invocation(reserved.reservation_id)
        self.reserve("second-capacity", "rate-second-capacity")
        with self.assertRaises(ProviderAccountRateLimitError):
            self.reserve("over-limit", "rate-over")

    def test_attempt_identity_is_idempotently_protected(self):
        self.reserve("same-attempt", "rate-same")
        with self.assertRaises(ProviderAccountRateReservationConflict):
            self.reserve("same-attempt", "rate-same-duplicate")

    def test_missing_or_disabled_configuration_fails_closed(self):
        with self.assertRaises(ProviderAccountRateLimitNotConfigured):
            self.limiter.reserve(
                account_ref="missing", provider_id="you.com", service_id="you.web_search",
                idempotency_key="missing", reservation_id="missing",
                occurred_at=self.now,
            )
        with self.connection.cursor() as cur:
            cur.execute(
                """UPDATE provider_account_rate_limits SET active=FALSE
                WHERE account_ref='opaque-you-account' AND provider_id='you.com'
                AND service_id='you.web_search'"""
            )
        self.connection.commit()
        with self.assertRaisesRegex(ProviderAccountRateLimitError, "disabled"):
            self.reserve("disabled", "rate-disabled")

    def test_concurrent_connections_share_one_atomic_minute_budget(self):
        with self.connection.cursor() as cur:
            cur.execute(
                """UPDATE provider_account_rate_limits SET requests_per_minute=1,
                requests_per_day=10 WHERE account_ref='opaque-you-account'"""
            )
        self.connection.commit()
        barrier = threading.Barrier(2)

        def attempt(suffix):
            connection = psycopg.connect(DSN)
            try:
                limiter = PostgreSQLProviderAccountRateLimiter(connection)
                barrier.wait()
                try:
                    return limiter.reserve(
                        account_ref="opaque-you-account", provider_id="you.com",
                        service_id="you.web_search", idempotency_key=f"parallel-{suffix}",
                        reservation_id=f"parallel-rsv-{suffix}", occurred_at=self.now,
                    )
                except ProviderAccountRateLimitError:
                    return None
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = tuple(pool.map(attempt, ("a", "b")))
        self.assertEqual(sum(item is not None for item in outcomes), 1)


if __name__ == "__main__":
    unittest.main()
