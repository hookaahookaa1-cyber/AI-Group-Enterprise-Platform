"""PostgreSQL adapter for the provider-neutral schema migration contract.

This adapter is optional and uses psycopg 3. It owns one PostgreSQL transaction
per apply batch, serializes migration runners safely, and never closes
the caller-managed connection. It is not a production migration orchestrator.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Callable, Sequence

from .schema_migrations import (
    SchemaMigration,
    SchemaMigrationChecksumMismatch,
    SchemaMigrationError,
    SchemaMigrationExecutionError,
    SchemaMigrationHistoryAhead,
    SchemaMigrationNotApplied,
    SchemaMigrationPlanInvalid,
    SchemaMigrationPreconditionError,
    SchemaMigrationResult,
    SchemaMigrationRunnerPort,
    SchemaMigrationTransactionError,
    SchemaMigrationVerificationError,
)


class SchemaMigrationOutcomeUnknown(SchemaMigrationError):
    """The PostgreSQL COMMIT acknowledgement was not observed reliably."""


class PostgresSchemaMigrationRunner:
    """PostgreSQL 17 migration runner; psycopg connection remains caller-owned."""

    _HISTORY_TABLE = "ai_group_schema_migrations"

    def __init__(self, connection) -> None:
        try:
            from psycopg.pq import TransactionStatus
        except ImportError as exc:  # pragma: no cover - exercised without optional extra
            raise RuntimeError(
                "PostgreSQL migrations require the optional psycopg dependency"
            ) from exc
        if not callable(getattr(connection, "execute", None)):
            raise TypeError("a caller-managed psycopg connection is required")
        if not callable(getattr(connection, "transaction", None)):
            raise TypeError("connection must expose psycopg transaction()")
        if not hasattr(connection, "info") or not hasattr(connection.info, "transaction_status"):
            raise TypeError("connection must expose psycopg transaction status")
        self._connection = connection
        self._idle_status = TransactionStatus.IDLE
        self._unknown_status = TransactionStatus.UNKNOWN

    @property
    def connection(self):
        """Expose connection identity for composition checks; never close it."""
        return self._connection

    @staticmethod
    def _validate_plan(migrations: Sequence[SchemaMigration]) -> tuple[SchemaMigration, ...]:
        if isinstance(migrations, (str, bytes)):
            raise TypeError("migrations must be a sequence of SchemaMigration values")
        try:
            plan = tuple(migrations)
        except TypeError as exc:
            raise TypeError("migrations must be iterable") from exc
        if not plan:
            raise SchemaMigrationPlanInvalid("at least one migration is required")
        if any(not isinstance(item, SchemaMigration) for item in plan):
            raise TypeError("every migration must be a SchemaMigration")
        if tuple(item.version for item in plan) != tuple(range(1, len(plan) + 1)):
            raise SchemaMigrationPlanInvalid(
                "migration versions must be unique, ordered and contiguous from 1"
            )
        names = tuple(item.name for item in plan)
        if len(set(names)) != len(names):
            raise SchemaMigrationPlanInvalid(
                "migration names must be unique within a component"
            )
        return plan

    @staticmethod
    def _timestamp(value: datetime | None) -> datetime:
        instant = value or datetime.now(timezone.utc)
        if (
            not isinstance(instant, datetime)
            or instant.tzinfo is None
            or instant.utcoffset() is None
        ):
            raise ValueError("migration timestamp must be timezone-aware")
        return instant.astimezone(timezone.utc)

    def _require_idle_connection(self) -> None:
        if self._connection.info.transaction_status != self._idle_status:
            raise SchemaMigrationTransactionError(
                "schema migrations cannot apply inside a caller-owned transaction"
            )

    @staticmethod
    def _row_values(row) -> tuple:
        """Read row values independently of the caller's psycopg row factory."""
        if isinstance(row, Mapping):
            return tuple(row.values())
        return tuple(row)

    def _history_table_exists(self) -> bool:
        row = self._connection.execute(
            "SELECT to_regclass('ai_group_schema_migrations') IS NOT NULL"
        ).fetchone()
        values = self._row_values(row) if row is not None else ()
        return bool(values and values[0])

    def _history(self, component: str) -> dict[int, tuple[str, str]]:
        rows = self._connection.execute(
            """
            SELECT version, name, checksum
              FROM ai_group_schema_migrations
             WHERE component = %s
             ORDER BY version
            """,
            (component,),
        ).fetchall()
        history = {
            int(values[0]): (values[1], values[2])
            for values in (self._row_values(row) for row in rows)
        }
        if tuple(sorted(history)) != tuple(range(1, len(history) + 1)):
            raise SchemaMigrationPlanInvalid(
                "stored migration history is not contiguous from version 1"
            )
        return history

    @staticmethod
    def _check_history(
        component: str,
        plan: tuple[SchemaMigration, ...],
        history: dict[int, tuple[str, str]],
    ) -> None:
        plan_by_version = {item.version: item for item in plan}
        for version, (stored_name, stored_checksum) in history.items():
            migration = plan_by_version.get(version)
            if migration is None:
                raise SchemaMigrationHistoryAhead(
                    f"database component {component!r} has unknown migration version {version}"
                )
            if stored_name != migration.name or stored_checksum != migration.checksum:
                raise SchemaMigrationChecksumMismatch(
                    f"applied migration {component!r} v{version} differs from the immutable plan"
                )

    def _verify_migration(self, component: str, migration: SchemaMigration) -> None:
        for query in migration.verification_queries:
            try:
                rows = self._connection.execute(query).fetchall()
            except Exception as exc:
                raise SchemaMigrationVerificationError(
                    f"migration {component!r} v{migration.version} verification query failed"
                ) from exc
            values = self._row_values(rows[0]) if len(rows) == 1 else ()
            if len(values) != 1 or values[0] not in (1, True):
                raise SchemaMigrationVerificationError(
                    f"migration {component!r} v{migration.version} ({migration.name}) verification failed"
                )

    def _verify_plan(
        self,
        component: str,
        plan: tuple[SchemaMigration, ...],
        preflight: Callable[[object], None] | None,
    ) -> SchemaMigrationResult:
        if not self._history_table_exists():
            raise SchemaMigrationNotApplied(
                f"component {component!r} has no migration history; apply outside a caller transaction"
            )
        history = self._history(component)
        self._check_history(component, plan, history)
        if len(history) != len(plan):
            raise SchemaMigrationNotApplied(
                f"component {component!r} has unapplied migration versions"
            )
        if preflight is not None:
            preflight(self._connection)
        for migration in plan:
            self._verify_migration(component, migration)
        return SchemaMigrationResult(
            component=component, applied_versions=(), current_version=len(plan),
        )

    def verify(
        self,
        component: str,
        migrations: Sequence[SchemaMigration],
        *,
        preflight: Callable[[object], None] | None = None,
    ) -> SchemaMigrationResult:
        """Read-only verification; joins caller transactions without committing them."""
        if not isinstance(component, str) or not component.strip():
            raise ValueError("migration component is required")
        if preflight is not None and not callable(preflight):
            raise TypeError("preflight must be a read-only callable accepting the connection")
        component = component.strip()
        plan = self._validate_plan(migrations)
        requires_preflight = any(item.preflight_name is not None for item in plan)
        if requires_preflight and preflight is None:
            raise SchemaMigrationPreconditionError(
                "migration plan requires its declared read-only preflight"
            )
        if preflight is not None and not requires_preflight:
            raise ValueError(
                "preflight callback requires a declared preflight_name in the migration plan"
            )
        if self._connection.info.transaction_status == self._idle_status:
            # psycopg starts an implicit transaction for SELECT on a non-autocommit
            # connection. Own and close that read-only transaction when idle, but
            # never commit or roll back a transaction opened by the caller.
            with self._connection.transaction():
                return self._verify_plan(component, plan, preflight)
        return self._verify_plan(component, plan, preflight)

    def apply(
        self,
        component: str,
        migrations: Sequence[SchemaMigration],
        *,
        now: datetime | None = None,
        preflight: Callable[[object], None] | None = None,
    ) -> SchemaMigrationResult:
        if not isinstance(component, str) or not component.strip():
            raise ValueError("migration component is required")
        if preflight is not None and not callable(preflight):
            raise TypeError("preflight must be a read-only callable accepting the connection")
        component = component.strip()
        plan = self._validate_plan(migrations)
        requires_preflight = any(item.preflight_name is not None for item in plan)
        if requires_preflight and preflight is None:
            raise SchemaMigrationPreconditionError(
                "migration plan requires its declared read-only preflight"
            )
        if preflight is not None and not requires_preflight:
            raise ValueError(
                "preflight callback requires a declared preflight_name in the migration plan"
            )
        applied_at = self._timestamp(now)
        self._require_idle_connection()
        body_completed = False
        newly_applied: list[int] = []
        current_version = 0
        try:
            with self._connection.transaction():
                # Serialize bootstrap DDL across independent connections.
                # The transaction-scoped global lock prevents concurrent first-use
                # CREATE TABLE IF NOT EXISTS races; component lock follows below.
                self._connection.execute(
                    "SELECT pg_advisory_xact_lock(hashtextextended('ai_group_schema_migrations:bootstrap', 0))"
                )
                self._connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS ai_group_schema_migrations (
                        component TEXT NOT NULL,
                        version INTEGER NOT NULL CHECK (version >= 1),
                        name TEXT NOT NULL,
                        checksum CHAR(64) NOT NULL,
                        applied_at TIMESTAMPTZ NOT NULL,
                        PRIMARY KEY (component, version),
                        UNIQUE (component, name)
                    )
                    """
                )
                # Transaction-scoped lock serializes independent runners for
                # this component without creating a second durable lock store.
                self._connection.execute(
                    "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                    (component,),
                )
                history = self._history(component)
                self._check_history(component, plan, history)
                if preflight is not None:
                    preflight(self._connection)
                current_version = max(history, default=0)
                for migration in plan:
                    if migration.version <= current_version:
                        self._verify_migration(component, migration)
                        continue
                    if migration.version != current_version + 1:
                        raise SchemaMigrationPlanInvalid(
                            f"migration plan has a gap after version {current_version}"
                        )
                    try:
                        for condition_query, statement in migration.conditional_statements:
                            rows = self._connection.execute(condition_query).fetchall()
                            values = self._row_values(rows[0]) if len(rows) == 1 else ()
                            if len(values) != 1 or values[0] not in (0, 1, False, True):
                                raise SchemaMigrationPreconditionError(
                                    f"migration {component!r} v{migration.version} condition must return scalar 0 or 1"
                                )
                            if values[0] in (1, True):
                                self._connection.execute(statement)
                        for query in migration.precondition_queries:
                            rows = self._connection.execute(query).fetchall()
                            values = self._row_values(rows[0]) if len(rows) == 1 else ()
                            if len(values) != 1 or values[0] not in (1, True):
                                raise SchemaMigrationPreconditionError(
                                    f"migration {component!r} v{migration.version} ({migration.name}) precondition failed"
                                )
                        for statement in migration.statements:
                            self._connection.execute(statement)
                    except SchemaMigrationError:
                        raise
                    except Exception as exc:
                        raise SchemaMigrationExecutionError(
                            f"migration {component!r} v{migration.version} ({migration.name}) failed"
                        ) from exc
                    self._verify_migration(component, migration)
                    self._connection.execute(
                        """
                        INSERT INTO ai_group_schema_migrations
                            (component, version, name, checksum, applied_at)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (
                            component, migration.version, migration.name,
                            migration.checksum, applied_at,
                        ),
                    )
                    newly_applied.append(migration.version)
                    current_version = migration.version
                body_completed = True
        except SchemaMigrationError:
            raise
        except BaseException as exc:
            status = getattr(self._connection.info, "transaction_status", None)
            if body_completed or status == self._unknown_status or getattr(self._connection, "closed", False):
                raise SchemaMigrationOutcomeUnknown(
                    f"migration apply outcome for component {component!r} is unknown; reconcile migration history before retry"
                ) from exc
            raise SchemaMigrationExecutionError(
                f"migration apply for component {component!r} failed and was rolled back"
            ) from exc
        return SchemaMigrationResult(
            component=component,
            applied_versions=tuple(newly_applied),
            current_version=current_version,
        )
