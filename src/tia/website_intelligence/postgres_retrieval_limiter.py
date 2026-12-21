"""Shared, PostgreSQL-backed D03 retrieval rate/concurrency reservations.

The limiter is deliberately opt-in and uses a caller-supplied connection factory:
each reservation transition owns a short independent PostgreSQL transaction.
It never shares a live transaction with the outbound HTTP request.
"""
from __future__ import annotations

from collections import defaultdict, deque
from threading import Lock
from time import monotonic
from typing import Callable, Protocol
from uuid import uuid4

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from ai_group_platform.schema_migrations import SchemaMigration, SchemaMigrationResult


class RetrievalLimitExceeded(RuntimeError):
    """A source has exhausted its shared request-rate or concurrency budget."""


class RetrievalReservationLimiter(Protocol):
    def reserve(
        self, source_id: str, *, max_concurrency: int, max_requests_per_minute: int,
    ) -> str:
        """Atomically reserve one source request and return its opaque reservation ID."""

    def release(self, source_id: str, reservation_id: str) -> None:
        """Release concurrency while preserving the request in the rolling rate window."""


class InMemoryRetrievalReservationLimiter:
    """Deterministic process-local limiter for unit tests only; never use in production."""

    def __init__(self, *, clock: Callable[[], float] = monotonic) -> None:
        self._clock = clock
        self._lock = Lock()
        self._requests: dict[str, deque[tuple[float, str, float]]] = defaultdict(deque)

    def reserve(
        self, source_id: str, *, max_concurrency: int, max_requests_per_minute: int,
    ) -> str:
        if (
            not isinstance(source_id, str) or not source_id or len(source_id) > 256
            or isinstance(max_concurrency, bool) or not isinstance(max_concurrency, int)
            or max_concurrency != 1
            or isinstance(max_requests_per_minute, bool)
            or not isinstance(max_requests_per_minute, int)
            or not 1 <= max_requests_per_minute <= 10
        ):
            raise ValueError("invalid D03 source retrieval limits")
        now = self._clock()
        with self._lock:
            records = self._requests[source_id]
            while records and now - records[0][0] >= 60:
                records.popleft()
            active = sum(1 for _, _, lease_until in records if lease_until > now)
            if len(records) >= max_requests_per_minute:
                raise RetrievalLimitExceeded("D03 per-source request rate limit exceeded")
            if active >= max_concurrency:
                raise RetrievalLimitExceeded("D03 per-source concurrency limit exceeded")
            reservation_id = uuid4().hex
            records.append((now, reservation_id, now + 30))
            return reservation_id

    def release(self, source_id: str, reservation_id: str) -> None:
        now = self._clock()
        with self._lock:
            for index, (requested_at, current_id, _lease_until) in enumerate(
                self._requests.get(source_id, ()),
            ):
                if current_id == reservation_id:
                    self._requests[source_id][index] = (requested_at, current_id, now)
                    return
            raise RetrievalLimitExceeded("D03 retrieval reservation could not be released")


TIA_WEBSITE_RETRIEVAL_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_shared_website_retrieval_reservations",
        statements=(
            """
            CREATE TABLE tia_website_retrieval_reservations (
                reservation_id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL,
                requested_at TIMESTAMPTZ NOT NULL,
                lease_expires_at TIMESTAMPTZ NOT NULL,
                CONSTRAINT tia_website_retrieval_reservation_source_nonempty
                    CHECK (length(source_id) BETWEEN 1 AND 256),
                CONSTRAINT tia_website_retrieval_reservation_lease_order
                    CHECK (lease_expires_at >= requested_at)
            )
            """,
            """
            CREATE INDEX tia_website_retrieval_reservations_source_window_idx
                ON tia_website_retrieval_reservations (source_id, requested_at)
            """,
            "ALTER TABLE tia_website_retrieval_reservations ENABLE ROW LEVEL SECURITY",
        ),
        verification_queries=(
            """
            SELECT COALESCE((
                SELECT relrowsecurity FROM pg_class
                 WHERE oid = to_regclass(current_schema() || '.tia_website_retrieval_reservations')
            ), FALSE)
            """,
            """
            SELECT EXISTS (
                SELECT 1 FROM pg_indexes
                 WHERE schemaname = current_schema()
                   AND indexname = 'tia_website_retrieval_reservations_source_window_idx'
            )
            """,
        ),
    ),
)


def apply_tia_website_retrieval_postgres_migrations(connection) -> SchemaMigrationResult:
    """Explicitly apply the isolated runtime migration; not part of business migrations."""
    return PostgresSchemaMigrationRunner(connection).apply(
        "tia.website-retrieval-runtime", TIA_WEBSITE_RETRIEVAL_POSTGRES_MIGRATIONS,
    )


def verify_tia_website_retrieval_postgres_migrations(connection) -> SchemaMigrationResult:
    """Read-only verification of the isolated runtime migration."""
    return PostgresSchemaMigrationRunner(connection).verify(
        "tia.website-retrieval-runtime", TIA_WEBSITE_RETRIEVAL_POSTGRES_MIGRATIONS,
    )


class PostgreSQLSharedRetrievalReservationLimiter:
    """Cross-process source limiter using short, independent PostgreSQL transactions.

    connection_factory must return a new idle psycopg connection per operation.
    The caller owns credentials, pool lifecycle, schema preparation and activation.
    """

    def __init__(
        self, connection_factory: Callable[[], object], *, reservation_lease_seconds: int = 30,
    ) -> None:
        if not callable(connection_factory):
            raise TypeError("connection_factory must be callable")
        if (
            isinstance(reservation_lease_seconds, bool)
            or not isinstance(reservation_lease_seconds, int)
            or not 11 <= reservation_lease_seconds <= 60
        ):
            raise ValueError("reservation lease must be between 11 and 60 seconds")
        self._connection_factory = connection_factory
        self._lease_seconds = reservation_lease_seconds

    def reserve(
        self, source_id: str, *, max_concurrency: int, max_requests_per_minute: int,
    ) -> str:
        if (
            not isinstance(source_id, str) or not source_id or len(source_id) > 256
            or isinstance(max_concurrency, bool) or max_concurrency != 1
            or isinstance(max_requests_per_minute, bool)
            or not isinstance(max_requests_per_minute, int)
            or not 1 <= max_requests_per_minute <= 10
        ):
            raise ValueError("invalid D03 source retrieval limits")
        reservation_id = uuid4().hex
        try:
            with self._connection_factory() as connection:
                with connection.transaction():
                    with connection.cursor() as cur:
                        cur.execute(
                            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                            (f"tia:d03-retrieval:{source_id}",),
                        )
                        cur.execute(
                            """
                            DELETE FROM tia_website_retrieval_reservations
                             WHERE source_id=%s
                               AND requested_at < clock_timestamp() - INTERVAL '60 seconds'
                            """,
                            (source_id,),
                        )
                        cur.execute(
                            """
                            SELECT COUNT(*),
                                   COUNT(*) FILTER (WHERE lease_expires_at > clock_timestamp())
                              FROM tia_website_retrieval_reservations
                             WHERE source_id=%s
                               AND requested_at >= clock_timestamp() - INTERVAL '60 seconds'
                            """,
                            (source_id,),
                        )
                        rate_count, active_count = cur.fetchone()
                        if rate_count >= max_requests_per_minute:
                            raise RetrievalLimitExceeded(
                                "D03 per-source request rate limit exceeded"
                            )
                        if active_count >= max_concurrency:
                            raise RetrievalLimitExceeded(
                                "D03 per-source concurrency limit exceeded"
                            )
                        cur.execute(
                            """
                            INSERT INTO tia_website_retrieval_reservations
                                (reservation_id,source_id,requested_at,lease_expires_at)
                            VALUES (%s,%s,clock_timestamp(),
                                    clock_timestamp() + (%s * INTERVAL '1 second'))
                            """,
                            (reservation_id, source_id, self._lease_seconds),
                        )
        except RetrievalLimitExceeded:
            raise
        except Exception as exc:
            raise RetrievalLimitExceeded(
                "shared D03 retrieval limiter is unavailable; request denied"
            ) from exc
        return reservation_id

    def release(self, source_id: str, reservation_id: str) -> None:
        try:
            with self._connection_factory() as connection:
                with connection.transaction():
                    with connection.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE tia_website_retrieval_reservations
                               SET lease_expires_at=clock_timestamp()
                             WHERE source_id=%s AND reservation_id=%s
                            """,
                            (source_id, reservation_id),
                        )
                        if cur.rowcount != 1:
                            raise RetrievalLimitExceeded(
                                "D03 retrieval reservation could not be released"
                            )
        except RetrievalLimitExceeded:
            raise
        except Exception as exc:
            raise RetrievalLimitExceeded(
                "shared D03 retrieval reservation release failed"
            ) from exc
