"""PostgreSQL Foundation identity binding and session stores.

Schema changes are applied/verified through the shared checksummed migration
runner. CRUD methods never commit or roll back: the Foundation Application
Service/Unit-of-Work owns session + audit atomicity.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from ai_group_platform.schema_migrations import SchemaMigration
from .trusted_identity import (
    ExternalIdentityBinding, IdentitySession, IdentityBindingStore, IdentitySessionStore,
)


def _identity_binding_migrations() -> tuple[SchemaMigration, ...]:
    return (
        SchemaMigration(
            version=1,
            name="baseline_external_identity_bindings",
            statements=(
                """CREATE TABLE IF NOT EXISTS external_identity_bindings (
                    issuer TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    principal_id TEXT NOT NULL UNIQUE,
                    employee_id TEXT NOT NULL UNIQUE,
                    active BOOLEAN NOT NULL DEFAULT TRUE,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (issuer,subject)
                )""",
            ),
            verification_queries=(
                """SELECT COUNT(*)=6 FROM information_schema.columns
                   WHERE table_schema=current_schema() AND table_name='external_identity_bindings'""",
                """SELECT to_regclass('external_identity_bindings_pkey') IS NOT NULL
                   AND to_regclass('external_identity_bindings_principal_id_key') IS NOT NULL
                   AND to_regclass('external_identity_bindings_employee_id_key') IS NOT NULL""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM information_schema.table_constraints
                    WHERE table_schema=current_schema() AND table_name='external_identity_bindings'
                      AND constraint_type='FOREIGN KEY'
                )""",
            ),
        ),
    )


def _identity_session_migrations() -> tuple[SchemaMigration, ...]:
    return (
        SchemaMigration(
            version=1,
            name="baseline_identity_sessions_with_csrf_digest",
            conditional_statements=(
                (
                    """SELECT to_regclass('identity_sessions') IS NOT NULL
                       AND NOT EXISTS (
                         SELECT 1 FROM information_schema.columns
                         WHERE table_schema=current_schema() AND table_name='identity_sessions'
                           AND column_name='csrf_token_digest'
                       )""",
                    "ALTER TABLE identity_sessions ADD COLUMN csrf_token_digest TEXT NOT NULL DEFAULT ''",
                ),
            ),
            statements=(
                """CREATE TABLE IF NOT EXISTS identity_sessions (
                    session_id TEXT PRIMARY KEY,
                    principal_id TEXT NOT NULL,
                    employee_id TEXT NOT NULL,
                    issuer TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    authenticated_at TEXT NOT NULL,
                    expires_at BIGINT NOT NULL,
                    revoked_at TEXT,
                    revocation_reason TEXT NOT NULL DEFAULT '',
                    csrf_token_digest TEXT NOT NULL DEFAULT ''
                )""",
                """CREATE INDEX IF NOT EXISTS idx_identity_sessions_principal
                   ON identity_sessions(principal_id,expires_at)""",
            ),
            verification_queries=(
                """SELECT COUNT(*)=10 FROM information_schema.columns
                   WHERE table_schema=current_schema() AND table_name='identity_sessions'""",
                """SELECT to_regclass('idx_identity_sessions_principal') IS NOT NULL""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM information_schema.table_constraints
                    WHERE table_schema=current_schema() AND table_name='identity_sessions'
                      AND constraint_type='FOREIGN KEY'
                )""",
            ),
        ),
    )


def _apply_or_verify(connection: Any, component: str, migrations: tuple[SchemaMigration, ...]) -> None:
    runner = PostgresSchemaMigrationRunner(connection)
    if connection.info.transaction_status == 0:
        runner.apply(component, migrations)
    else:
        runner.verify(component, migrations)


class PostgreSQLIdentityBindingStore(IdentityBindingStore):
    """PostgreSQL counterpart of SQLiteIdentityBindingStore."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "execute", None)) or not hasattr(connection, "info"):
            raise TypeError("a caller-managed psycopg connection is required")
        self.connection = connection
        _apply_or_verify(connection, "group_foundation.identity_bindings", _identity_binding_migrations())

    def add(self, binding: ExternalIdentityBinding) -> None:
        if not isinstance(binding, ExternalIdentityBinding):
            raise ValueError("An external identity binding record is required")
        if not all(isinstance(value, str) and value.strip() for value in (
            binding.issuer, binding.subject, binding.principal_id, binding.employee_id,
        )) or not isinstance(binding.active, bool):
            raise ValueError("Binding identifiers must be non-empty text and active must be boolean")
        try:
            self.connection.execute(
                """INSERT INTO external_identity_bindings
                (issuer,subject,principal_id,employee_id,active,created_at)
                VALUES (%s,%s,%s,%s,%s,%s)""",
                (binding.issuer, binding.subject, binding.principal_id, binding.employee_id,
                 binding.active, datetime.now(timezone.utc).isoformat()),
            )
        except Exception as exc:
            if getattr(exc, "sqlstate", None) == "23505":
                raise ValueError("External subject, principal or employee is already bound") from exc
            raise

    def set_active(self, issuer: str, subject: str, active: bool) -> None:
        if not isinstance(active, bool):
            raise ValueError("External identity active state must be boolean")
        cursor = self.connection.execute(
            "UPDATE external_identity_bindings SET active=%s WHERE issuer=%s AND subject=%s",
            (active, issuer, subject),
        )
        if cursor.rowcount != 1:
            raise KeyError("External identity binding not found")

    def get(self, issuer: str, subject: str) -> ExternalIdentityBinding | None:
        row = self.connection.execute(
            """SELECT issuer,subject,principal_id,employee_id,active
            FROM external_identity_bindings WHERE issuer=%s AND subject=%s""",
            (issuer, subject),
        ).fetchone()
        if row is None:
            return None
        return ExternalIdentityBinding(row[0], row[1], row[2], row[3], bool(row[4]))


class PostgreSQLIdentitySessionStore(IdentitySessionStore):
    """PostgreSQL counterpart of SQLiteIdentitySessionStore; no CRUD commit ownership."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "execute", None)) or not hasattr(connection, "info"):
            raise TypeError("a caller-managed psycopg connection is required")
        self.connection = connection
        _apply_or_verify(connection, "group_foundation.identity_sessions", _identity_session_migrations())

    def create(self, session: IdentitySession) -> None:
        if not isinstance(session, IdentitySession):
            raise ValueError("An IdentitySession record is required")
        self.connection.execute(
            """INSERT INTO identity_sessions
            (session_id,principal_id,employee_id,issuer,subject,authenticated_at,
             expires_at,revoked_at,revocation_reason,csrf_token_digest)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (session.session_id, session.principal_id, session.employee_id, session.issuer,
             session.subject, session.authenticated_at, session.expires_at, session.revoked_at,
             session.revocation_reason, session.csrf_token_digest),
        )

    def get(self, session_id: str) -> IdentitySession | None:
        row = self.connection.execute(
            """SELECT session_id,principal_id,employee_id,issuer,subject,authenticated_at,
                      expires_at,revoked_at,revocation_reason,csrf_token_digest
            FROM identity_sessions WHERE session_id=%s""",
            (session_id,),
        ).fetchone()
        return IdentitySession(*tuple(row)) if row is not None else None

    def list_for_employee(self, employee_id: str) -> tuple[IdentitySession, ...]:
        rows = self.connection.execute(
            """SELECT session_id,principal_id,employee_id,issuer,subject,authenticated_at,
                      expires_at,revoked_at,revocation_reason,csrf_token_digest
            FROM identity_sessions WHERE employee_id=%s ORDER BY authenticated_at,session_id""",
            (employee_id,),
        ).fetchall()
        return tuple(IdentitySession(*tuple(row)) for row in rows)

    def revoke(self, session_id: str, *, reason: str = "") -> IdentitySession:
        now = datetime.now(timezone.utc).isoformat()
        cursor = self.connection.execute(
            """UPDATE identity_sessions
            SET revoked_at=COALESCE(revoked_at,%s),
                revocation_reason=CASE WHEN revoked_at IS NULL THEN %s ELSE revocation_reason END
            WHERE session_id=%s""",
            (now, reason, session_id),
        )
        if cursor.rowcount != 1:
            raise KeyError("Session not found")
        result = self.get(session_id)
        assert result is not None
        return result
