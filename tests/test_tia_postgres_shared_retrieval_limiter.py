"""Cross-connection PostgreSQL tests for shared D03 website retrieval budgets."""
from __future__ import annotations

import os
import unittest
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")

try:
    import psycopg
    from psycopg import sql
except ImportError:  # pragma: no cover
    psycopg = None
    sql = None

from tia.website_intelligence.postgres_retrieval_limiter import (
    PostgreSQLSharedRetrievalReservationLimiter,
    RetrievalLimitExceeded,
    apply_tia_website_retrieval_postgres_migrations,
    verify_tia_website_retrieval_postgres_migrations,
)


@unittest.skipUnless(DSN and psycopg, "requires disposable PostgreSQL 17 and AI_GROUP_POSTGRES_DSN")
class PostgreSQLSharedRetrievalLimiterTests(unittest.TestCase):
    def setUp(self):
        self.schema = "tia_retrieval_limit_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(self.schema)))
        self.connection = self._connect()
        apply_tia_website_retrieval_postgres_migrations(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(self.schema)))

    def _connect(self):
        connection = psycopg.connect(DSN)
        connection.execute(
            sql.SQL("SET search_path TO {}").format(sql.Identifier(self.schema))
        )
        connection.commit()
        return connection

    def _limiter(self):
        return PostgreSQLSharedRetrievalReservationLimiter(self._connect)

    def test_migration_is_idempotent_and_verified(self):
        result = verify_tia_website_retrieval_postgres_migrations(self.connection)
        self.assertEqual(result.current_version, 1)
        self.assertEqual(result.applied_versions, ())
        second = apply_tia_website_retrieval_postgres_migrations(self.connection)
        self.assertEqual(second.applied_versions, ())

    def test_rate_and_concurrency_are_shared_across_independent_connections(self):
        limiter_a = self._limiter()
        limiter_b = self._limiter()
        first = limiter_a.reserve(
            "SRC-SHARED-TEST", max_concurrency=1, max_requests_per_minute=2,
        )
        with self.assertRaisesRegex(RetrievalLimitExceeded, "concurrency limit"):
            limiter_b.reserve(
                "SRC-SHARED-TEST", max_concurrency=1, max_requests_per_minute=2,
            )
        limiter_a.release("SRC-SHARED-TEST", first)

        second = limiter_b.reserve(
            "SRC-SHARED-TEST", max_concurrency=1, max_requests_per_minute=2,
        )
        limiter_b.release("SRC-SHARED-TEST", second)
        with self.assertRaisesRegex(RetrievalLimitExceeded, "rate limit"):
            limiter_a.reserve(
                "SRC-SHARED-TEST", max_concurrency=1, max_requests_per_minute=2,
            )

        with self.connection.cursor() as cur:
            cur.execute(
                """
                UPDATE tia_website_retrieval_reservations
                   SET requested_at=clock_timestamp() - INTERVAL '61 seconds',
                       lease_expires_at=clock_timestamp() - INTERVAL '61 seconds'
                 WHERE source_id=%s
                """,
                ("SRC-SHARED-TEST",),
            )
        self.connection.commit()
        third = limiter_a.reserve(
            "SRC-SHARED-TEST", max_concurrency=1, max_requests_per_minute=2,
        )
        limiter_a.release("SRC-SHARED-TEST", third)
