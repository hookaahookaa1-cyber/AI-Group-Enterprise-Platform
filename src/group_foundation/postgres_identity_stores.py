"""PostgreSQL Foundation identity binding and session stores.

Schema changes are applied/verified through the shared checksummed migration
runner. CRUD methods never commit or roll back: the Foundation Application
Service/Unit-of-Work owns session + audit atomicity.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any

from .trusted_identity import (
    ExternalIdentityBinding, IdentitySession, IdentityBindingStore, IdentitySessionStore,
)


def _identity_binding_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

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
                """SELECT COUNT(*)=6
                    AND SUM(CASE WHEN column_name='issuer' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='subject' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='principal_id' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='employee_id' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='active' AND data_type='boolean' AND is_nullable='NO' AND column_default='true' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='created_at' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                   FROM information_schema.columns
                   WHERE table_schema=current_schema() AND table_name='external_identity_bindings'""",
                """SELECT COUNT(*)=3
                    AND COUNT(*) FILTER (WHERE contype='p' AND pg_get_constraintdef(oid)='PRIMARY KEY (issuer, subject)')=1
                    AND COUNT(*) FILTER (WHERE contype='u' AND pg_get_constraintdef(oid)='UNIQUE (principal_id)')=1
                    AND COUNT(*) FILTER (WHERE contype='u' AND pg_get_constraintdef(oid)='UNIQUE (employee_id)')=1
                   FROM pg_constraint
                   WHERE conrelid=to_regclass('external_identity_bindings')""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM pg_constraint
                    WHERE conrelid=to_regclass('external_identity_bindings') AND contype='f'
                )""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM external_identity_bindings
                    WHERE issuer IS NULL OR btrim(issuer)=''
                       OR subject IS NULL OR btrim(subject)=''
                       OR principal_id IS NULL OR btrim(principal_id)=''
                       OR employee_id IS NULL OR btrim(employee_id)=''
                       OR created_at IS NULL OR btrim(created_at)=''
                )""",
            ),
        ),
    )


def _identity_session_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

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
                """SELECT COUNT(*)=10
                    AND SUM(CASE WHEN column_name='session_id' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='principal_id' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='employee_id' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='issuer' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='subject' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='authenticated_at' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='expires_at' AND data_type='bigint' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='revoked_at' AND data_type='text' AND is_nullable='YES' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='revocation_reason' AND data_type='text' AND is_nullable='NO'
                                      AND column_default=quote_literal('') || '::text' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='csrf_token_digest' AND data_type='text' AND is_nullable='NO'
                                      AND column_default=quote_literal('') || '::text' THEN 1 ELSE 0 END)=1
                   FROM information_schema.columns
                   WHERE table_schema=current_schema() AND table_name='identity_sessions'""",
                """SELECT COUNT(*)=1
                    AND COUNT(*) FILTER (WHERE contype='p' AND pg_get_constraintdef(oid)='PRIMARY KEY (session_id)')=1
                   FROM pg_constraint
                   WHERE conrelid=to_regclass('identity_sessions')""",
                """SELECT COUNT(*)=1
                     AND (SELECT COUNT(*) FROM pg_index WHERE indrelid=to_regclass('identity_sessions'))=2
                   FROM pg_index i
                   JOIN pg_class idx ON idx.oid=i.indexrelid
                   JOIN pg_class tbl ON tbl.oid=i.indrelid
                   WHERE tbl.oid=to_regclass('identity_sessions')
                     AND idx.relname='idx_identity_sessions_principal'
                     AND i.indisunique=FALSE AND i.indpred IS NULL
                     AND i.indnkeyatts=2
                     AND (SELECT array_agg(a.attname ORDER BY k.ordinality)
                          FROM unnest(i.indkey) WITH ORDINALITY AS k(attnum,ordinality)
                          JOIN pg_attribute a ON a.attrelid=tbl.oid AND a.attnum=k.attnum
                          WHERE k.ordinality<=i.indnkeyatts)=ARRAY['principal_id','expires_at']::name[]""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM pg_constraint
                    WHERE conrelid=to_regclass('identity_sessions') AND contype='f'
                )""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM pg_trigger
                    WHERE tgrelid=to_regclass('identity_sessions') AND NOT tgisinternal
                )""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM identity_sessions
                    WHERE session_id IS NULL OR btrim(session_id)=''
                       OR principal_id IS NULL OR btrim(principal_id)=''
                       OR employee_id IS NULL OR btrim(employee_id)=''
                       OR issuer IS NULL OR btrim(issuer)=''
                       OR subject IS NULL OR btrim(subject)=''
                       OR authenticated_at IS NULL OR btrim(authenticated_at)=''
                       OR expires_at<=0
                       OR (revoked_at IS NOT NULL AND btrim(revoked_at)='')
                       OR revocation_reason IS NULL OR csrf_token_digest IS NULL
                )""",
            ),
        ),
    )


def _apply_or_verify(connection: Any, component: str, migrations) -> None:
    from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner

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
        # psycopg starts an implicit transaction for SELECT. AuthenticationBoundary
        # calls this lookup before FoundationApplication opens the session+audit
        # transaction; close an adapter-owned read transaction when standalone,
        # but participate without taking ownership inside an existing caller UoW.
        if self.connection.info.transaction_status == 0:
            with self.connection.transaction():
                row = self.connection.execute(
                    """SELECT issuer,subject,principal_id,employee_id,active
                    FROM external_identity_bindings WHERE issuer=%s AND subject=%s""",
                    (issuer, subject),
                ).fetchone()
        else:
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

    @contextmanager
    def _read_transaction(self):
        """Own a standalone session read, but join any caller-owned Foundation UoW."""
        if self.connection.info.transaction_status == 0:
            with self.connection.transaction():
                yield
        else:
            yield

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
        with self._read_transaction():
            row = self.connection.execute(
                """SELECT session_id,principal_id,employee_id,issuer,subject,authenticated_at,
                          expires_at,revoked_at,revocation_reason,csrf_token_digest
                FROM identity_sessions WHERE session_id=%s""",
                (session_id,),
            ).fetchone()
        return IdentitySession(*tuple(row)) if row is not None else None

    def list_for_employee(self, employee_id: str) -> tuple[IdentitySession, ...]:
        with self._read_transaction():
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
