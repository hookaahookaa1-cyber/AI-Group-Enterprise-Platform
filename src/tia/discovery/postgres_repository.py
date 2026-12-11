"""Caller-managed PostgreSQL adapter for TIA Discovery candidates (psycopg 3)."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

from ai_group_platform.schema_migrations import SchemaMigration

from .codec import dump_discovery_candidate, load_discovery_candidate
from .models import (
    DiscoveryCandidate, DiscoveryCandidateStatus, normalize_country_identity,
)
from .repository import DiscoveryRepositoryError


DISCOVERY_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_discovery_candidates",
        statements=(
            """
            CREATE TABLE tia_discovery_candidates (
                candidate_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                normalized_name TEXT NOT NULL,
                country TEXT NOT NULL,
                normalized_country TEXT NOT NULL,
                record_json TEXT NOT NULL,
                CONSTRAINT tia_discovery_candidate_identity_key
                    UNIQUE (business_id, request_id, normalized_name, normalized_country)
            )
            """,
            """
            CREATE INDEX ix_tia_discovery_candidate_request_order
                ON tia_discovery_candidates
                    (business_id, request_id, normalized_name, normalized_country, candidate_id)
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*) = 8
              AND COUNT(*) FILTER (WHERE column_name='candidate_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='group_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='business_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='request_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='normalized_name' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='country' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='normalized_country' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='record_json' AND data_type='text' AND is_nullable='NO') = 1
              FROM information_schema.columns
             WHERE table_schema = current_schema()
               AND table_name = 'tia_discovery_candidates'
            """,
            """
            SELECT COUNT(*) = 1
              FROM pg_constraint c
              JOIN pg_class t ON t.oid = c.conrelid
              JOIN pg_namespace n ON n.oid = t.relnamespace
             WHERE n.nspname = current_schema()
               AND t.relname = 'tia_discovery_candidates'
               AND c.contype = 'u'
               AND pg_get_constraintdef(c.oid) LIKE 'UNIQUE (business_id, request_id, normalized_name, normalized_country)%'
            """,
            """
            SELECT COUNT(*) = 1
              FROM pg_indexes
             WHERE schemaname = current_schema()
               AND tablename = 'tia_discovery_candidates'
               AND indexname = 'ix_tia_discovery_candidate_request_order'
               AND indexdef LIKE '%(business_id, request_id, normalized_name, normalized_country, candidate_id)%'
            """,
        ),
    ),
)


class PostgreSQLDiscoveryRepository:
    """PostgreSQL implementation; never opens, commits, or rolls back a transaction."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        """Expose exact connection identity for transaction composition checks."""
        return self._connection

    def add(self, item: DiscoveryCandidate) -> bool:
        if not isinstance(item, DiscoveryCandidate):
            raise TypeError("item must be a DiscoveryCandidate")
        try:
            with self._connection.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO tia_discovery_candidates
                        (candidate_id, group_id, business_id, request_id,
                         normalized_name, country, normalized_country, record_json)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (business_id, request_id, normalized_name, normalized_country)
                    DO NOTHING
                    RETURNING candidate_id
                    """,
                    (
                        item.candidate_id, item.scope.group_id, item.scope.business_id,
                        item.request_id, item.normalized_name, item.country,
                        normalize_country_identity(item.country),
                        dump_discovery_candidate(item),
                    ),
                )
                inserted = cur.fetchone()
            return inserted is not None
        except Exception as exc:
            if getattr(exc, "sqlstate", None) == "23505":
                raise DiscoveryRepositoryError("Candidate identifier already exists") from exc
            raise

    def get_for_request(
        self, candidate_id: str, *, request_id: str, business_id: str,
    ) -> DiscoveryCandidate:
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_discovery_candidates
                 WHERE candidate_id = %s AND request_id = %s AND business_id = %s
                """,
                (candidate_id, request_id, business_id),
            )
            row = cur.fetchone()
        if row is None:
            from .repository import DiscoveryCandidateNotFound
            raise DiscoveryCandidateNotFound(candidate_id)
        return load_discovery_candidate(row[0])

    def set_status(
        self, candidate: DiscoveryCandidate, *,
        expected_status: DiscoveryCandidateStatus,
        target_status: DiscoveryCandidateStatus,
    ) -> DiscoveryCandidate:
        if not isinstance(candidate, DiscoveryCandidate):
            raise TypeError("candidate must be a DiscoveryCandidate")
        if not isinstance(expected_status, DiscoveryCandidateStatus) or not isinstance(target_status, DiscoveryCandidateStatus):
            raise TypeError("candidate statuses must be DiscoveryCandidateStatus values")
        if candidate.status != expected_status:
            raise DiscoveryRepositoryError("Candidate status does not match the expected status")
        updated = replace(candidate, status=target_status)
        with self._connection.cursor() as cur:
            cur.execute(
                """
                UPDATE tia_discovery_candidates
                   SET record_json = %s
                 WHERE candidate_id = %s AND request_id = %s AND business_id = %s
                   AND record_json::jsonb ->> 'status' = %s
                """,
                (
                    dump_discovery_candidate(updated), candidate.candidate_id,
                    candidate.request_id, candidate.scope.business_id,
                    expected_status.value,
                ),
            )
            changed = cur.rowcount
        if changed != 1:
            raise DiscoveryRepositoryError("Candidate status changed concurrently")
        return updated

    def list_for_request(
        self, request_id: str, *, business_id: str, limit: int = 200,
    ) -> tuple[DiscoveryCandidate, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_discovery_candidates
                 WHERE request_id = %s AND business_id = %s
                 ORDER BY normalized_name, normalized_country, candidate_id
                 LIMIT %s
                """,
                (request_id, business_id, limit),
            )
            rows = cur.fetchall()
        return tuple(load_discovery_candidate(row[0]) for row in rows)
