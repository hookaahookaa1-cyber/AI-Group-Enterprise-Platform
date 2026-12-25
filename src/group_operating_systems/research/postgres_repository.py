"""Caller-managed PostgreSQL persistence for D03 research records.

This adapter preserves the D03 SQLite reference repository contract. It never
opens, commits, rolls back, or closes the supplied connection. RLS is enabled
without policies: non-owner runtime roles remain default-denied until the
separate Foundation authorization/RLS acceptance is completed.
"""
from __future__ import annotations

from typing import Any

from ai_group_platform.schema_migrations import SchemaMigration
from group_foundation.models import Scope
from .repository import (
    SQLiteResearchRepository,
    ResearchRecordConflict,
    ResearchRecordNotFound,
    ResearchRepositoryError,
)
from .retrieval_policy import SourceRetrievalAuthorizationGrant


class PostgreSQLResearchRepository(SQLiteResearchRepository):
    """PostgreSQL implementation with caller-owned transaction semantics."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        """Expose exact connection identity for composition checks."""
        return self._connection

    @staticmethod
    def _is_unique_violation(exc: Exception) -> bool:
        return getattr(exc, "sqlstate", None) == "23505"

    def create(self, record_type, record):
        if record_type not in self._MODELS or not isinstance(record, self._MODELS[record_type]):
            raise TypeError("Research record type/model mismatch")
        if record.version != 1:
            raise ValueError("New research records start at version 1")
        initial = {
            "source": "draft", "project": "draft", "evidence": "captured",
            "finding": "draft", "report": "draft", "coverage_assertion": "draft",
            "model_processing_transfer_approval": "approved",
            "model_processing_transfer_revocation": "completed",
        }[record_type]
        if record.status.value != initial:
            raise ValueError("Research record must start in its initial state")
        if record_type == "coverage_assertion":
            self._validate_coverage_assertion_links(record)
        key = getattr(record, self._KEYS[record_type])
        project_id = getattr(record, "project_id", None)
        try:
            with self._connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO group_research_records
                    (record_type, record_id, group_id, company_id, business_id,
                     project_id, status, version, record_json)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                    (record_type, key, record.scope.group_id, record.scope.company_id,
                     record.scope.business_id, project_id, record.status.value,
                     record.version, self._serialize(record)),
                )
        except Exception as exc:
            if self._is_unique_violation(exc):
                raise ResearchRecordConflict(key) from exc
            raise
        return record

    def get(self, record_type, record_id):
        if record_type not in self._MODELS:
            raise ValueError("Unknown research record type")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM group_research_records
                   WHERE record_type = %s AND record_id = %s""",
                (record_type, record_id),
            )
            row = cur.fetchone()
        if row is None:
            raise ResearchRecordNotFound(record_id)
        return self._deserialize(record_type, row[0])

    def save(self, record_type, record, *, expected_version):
        if record_type in self._APPEND_ONLY:
            raise ResearchRecordConflict("Model-processing transfer approvals and revocations are append-only")
        if record_type not in self._MODELS or not isinstance(record, self._MODELS[record_type]):
            raise TypeError("Research record type/model mismatch")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        key = getattr(record, self._KEYS[record_type])
        prior = self.get(record_type, key)
        immutable = self._IMMUTABLE[record_type]
        if record_type == "project":
            immutable = tuple(name for name in immutable if name != "jurisdiction_context")
            try:
                from group_operating_systems.jurisdiction import (
                    JurisdictionContextError, validate_context_transition,
                )
                validate_context_transition(prior.jurisdiction_context, record.jurisdiction_context)
            except JurisdictionContextError as exc:
                raise ResearchRecordConflict(
                    "Research activity jurisdiction transition is invalid"
                ) from exc
        if any(getattr(prior, name) != getattr(record, name) for name in immutable):
            raise ResearchRecordConflict(
                "Research source, scope, claim and original content are immutable"
            )
        if record_type == "coverage_assertion":
            self._validate_coverage_assertion_links(record)
        if record.version != expected_version + 1:
            raise ValueError("Version must increment exactly once")
        with self._connection.cursor() as cur:
            cur.execute(
                """UPDATE group_research_records
                   SET status = %s, version = %s, record_json = %s
                   WHERE record_type = %s AND record_id = %s AND version = %s""",
                (record.status.value, record.version, self._serialize(record),
                 record_type, key, expected_version),
            )
            changed = cur.rowcount
        if changed != 1:
            raise ResearchRecordConflict(key)
        return record

    def create_retrieval_grant(self, grant):
        if not isinstance(grant, SourceRetrievalAuthorizationGrant):
            raise TypeError("D03 source retrieval authorization grant required")
        try:
            with self._connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO group_research_retrieval_grants
                    (grant_id, source_id, source_version, group_id, company_id,
                     business_id, revoked, record_json)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                    (grant.grant_id, grant.source_id, grant.source_version,
                     grant.scope.group_id, grant.scope.company_id, grant.scope.business_id,
                     grant.revoked, self._serialize_retrieval_grant(grant)),
                )
        except Exception as exc:
            if self._is_unique_violation(exc):
                raise ResearchRecordConflict(grant.grant_id) from exc
            raise
        return grant

    def get_retrieval_grant(self, grant_id, *, scope):
        if not isinstance(scope, Scope):
            raise TypeError("Foundation scope required")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM group_research_retrieval_grants
                   WHERE grant_id = %s AND group_id = %s
                     AND company_id IS NOT DISTINCT FROM %s
                     AND business_id IS NOT DISTINCT FROM %s""",
                (grant_id, scope.group_id, scope.company_id, scope.business_id),
            )
            row = cur.fetchone()
        return None if row is None else self._deserialize_retrieval_grant(row[0])

    def revoke_retrieval_grant(self, grant_id, *, scope):
        grant = self.get_retrieval_grant(grant_id, scope=scope)
        if grant is None:
            raise ResearchRecordNotFound(grant_id)
        if grant.revoked:
            return grant
        from dataclasses import replace
        revoked = replace(grant, revoked=True)
        with self._connection.cursor() as cur:
            cur.execute(
                """UPDATE group_research_retrieval_grants
                   SET revoked = TRUE, record_json = %s
                   WHERE grant_id = %s AND group_id = %s
                     AND company_id IS NOT DISTINCT FROM %s
                     AND business_id IS NOT DISTINCT FROM %s AND revoked = FALSE""",
                (self._serialize_retrieval_grant(revoked), grant_id, scope.group_id,
                 scope.company_id, scope.business_id),
            )
            changed = cur.rowcount
        if changed != 1:
            raise ResearchRecordConflict(grant_id)
        return revoked

    def list_for_scope(self, record_type, scope: Scope, *, limit=250):
        if record_type not in self._MODELS:
            raise ValueError("Unknown research record type")
        if not isinstance(scope, Scope):
            raise TypeError("Foundation scope required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM group_research_records
                   WHERE record_type = %s AND group_id = %s
                     AND company_id IS NOT DISTINCT FROM %s
                     AND business_id IS NOT DISTINCT FROM %s
                   ORDER BY record_id LIMIT %s""",
                (record_type, scope.group_id, scope.company_id, scope.business_id, limit),
            )
            rows = cur.fetchall()
        return tuple(self._deserialize(record_type, row[0]) for row in rows)

    def list_for_project(self, record_type, project_id, scope: Scope, *, limit=250):
        if record_type not in {"evidence", "finding", "report"}:
            raise ValueError("Record type is not project-linked")
        if not isinstance(scope, Scope):
            raise TypeError("Foundation scope required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM group_research_records
                   WHERE record_type = %s AND project_id = %s AND group_id = %s
                     AND company_id IS NOT DISTINCT FROM %s
                     AND business_id IS NOT DISTINCT FROM %s
                   ORDER BY record_id LIMIT %s""",
                (record_type, project_id, scope.group_id, scope.company_id,
                 scope.business_id, limit),
            )
            rows = cur.fetchall()
        return tuple(self._deserialize(record_type, row[0]) for row in rows)


RESEARCH_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_d03_research_records",
        statements=(
            """CREATE TABLE group_research_records (
                record_type TEXT NOT NULL,
                record_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NULL,
                project_id TEXT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL CHECK (version >= 1),
                record_json TEXT NOT NULL,
                PRIMARY KEY (record_type, record_id)
            )""",
            """CREATE INDEX group_research_records_scope_idx
                ON group_research_records
                (record_type, group_id, company_id, business_id, record_id)""",
            """CREATE INDEX group_research_records_project_idx
                ON group_research_records
                (record_type, project_id, group_id, company_id, business_id, record_id)
                WHERE project_id IS NOT NULL""",
            """CREATE TABLE group_research_retrieval_grants (
                grant_id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL,
                source_version INTEGER NOT NULL CHECK (source_version >= 1),
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NULL,
                revoked BOOLEAN NOT NULL DEFAULT FALSE,
                record_json TEXT NOT NULL
            )""",
            """CREATE INDEX group_research_retrieval_grants_source_scope_idx
                ON group_research_retrieval_grants
                (source_id, source_version, group_id, company_id, business_id)""",
            "ALTER TABLE group_research_records ENABLE ROW LEVEL SECURITY",
            "ALTER TABLE group_research_retrieval_grants ENABLE ROW LEVEL SECURITY",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 9 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'group_research_records'""",
            """SELECT COUNT(*) = 8 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'group_research_retrieval_grants'""",
            """SELECT COALESCE((SELECT relrowsecurity FROM pg_class
                WHERE oid = to_regclass(current_schema() || '.group_research_records')), FALSE)""",
            """SELECT COALESCE((SELECT relrowsecurity FROM pg_class
                WHERE oid = to_regclass(current_schema() || '.group_research_retrieval_grants')), FALSE)""",
        ),
    ),
)


def apply_research_postgres_migrations(connection: Any):
    """Apply D03 research schema migrations on the caller-owned idle connection."""
    from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
    return PostgresSchemaMigrationRunner(connection).apply(
        "group-operating-systems.research", RESEARCH_POSTGRES_MIGRATIONS,
    )


def verify_research_postgres_migrations(connection: Any):
    """Verify D03 research schema migrations without changing database state."""
    from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
    return PostgresSchemaMigrationRunner(connection).verify(
        "group-operating-systems.research", RESEARCH_POSTGRES_MIGRATIONS,
    )
