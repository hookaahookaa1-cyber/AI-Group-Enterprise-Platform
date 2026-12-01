"""Provider-neutral schema migration contract and SQLite reference runner.

Migrations are immutable, ordered SQL statement bundles. The runner records a
content checksum for every applied version and owns one transaction per apply
batch. It never commits or rolls back a caller-owned transaction.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import re
import sqlite3
from typing import Callable, Protocol, Sequence, runtime_checkable


class SchemaMigrationError(RuntimeError):
    """Base error for schema migration contract violations."""


class SchemaMigrationPlanInvalid(SchemaMigrationError):
    """The supplied migration plan is malformed or non-contiguous."""


class SchemaMigrationHistoryAhead(SchemaMigrationError):
    """The database has a migration version absent from the supplied code plan."""


class SchemaMigrationNotApplied(SchemaMigrationError):
    """The database has not applied the complete migration plan."""


class SchemaMigrationChecksumMismatch(SchemaMigrationError):
    """An already-applied migration no longer matches its immutable checksum."""


class SchemaMigrationTransactionError(SchemaMigrationError):
    """Migration execution attempted inside a caller-owned transaction."""


class SchemaMigrationExecutionError(SchemaMigrationError):
    """A migration statement failed; the complete apply batch was rolled back."""


class SchemaMigrationVerificationError(SchemaMigrationError):
    """A post-migration schema/data assertion did not return scalar true."""


class SchemaMigrationPreconditionError(SchemaMigrationError):
    """A migration precondition failed before its data/schema statements ran."""


@dataclass(frozen=True, slots=True)
class SchemaMigration:
    """One immutable migration version expressed as single SQL statements."""

    version: int
    name: str
    statements: tuple[str, ...]
    verification_queries: tuple[str, ...] = ()
    conditional_statements: tuple[tuple[str, str], ...] = ()
    precondition_queries: tuple[str, ...] = ()
    preflight_name: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("migration version must be a positive integer")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("migration name is required")
        object.__setattr__(self, "name", self.name.strip())
        if self.preflight_name is not None:
            if not isinstance(self.preflight_name, str) or not self.preflight_name.strip():
                raise ValueError("preflight_name must be a non-empty string when supplied")
            object.__setattr__(self, "preflight_name", self.preflight_name.strip())
        if not isinstance(self.statements, tuple) or not self.statements:
            raise ValueError("migration statements must be a non-empty tuple")
        if any(not isinstance(statement, str) or not statement.strip() for statement in self.statements):
            raise ValueError("migration statements must contain non-empty SQL text")
        forbidden = {"BEGIN", "COMMIT", "END", "ROLLBACK", "SAVEPOINT", "RELEASE", "ATTACH", "DETACH", "VACUUM", "PRAGMA"}
        for statement in self.statements:
            uncommented = re.sub(r"/\*.*?\*/", " ", statement, flags=re.DOTALL)
            uncommented = re.sub(r"--[^\r\n]*", " ", uncommented)
            uncommented = re.sub(r"^\s*;+", " ", uncommented)
            match = re.match(r"\s*([A-Za-z]+)", uncommented)
            if match and match.group(1).upper() in forbidden:
                raise ValueError("migration statements cannot control transactions or attach databases")
        if not isinstance(self.verification_queries, tuple):
            raise ValueError("verification_queries must be a tuple of scalar SELECT statements")
        if not isinstance(self.precondition_queries, tuple):
            raise ValueError("precondition_queries must be a tuple of scalar SELECT statements")
        if not isinstance(self.conditional_statements, tuple):
            raise ValueError("conditional_statements must be a tuple of (SELECT, SQL) pairs")

        def validate_select(query: str, label: str) -> None:
            if not isinstance(query, str) or not query.strip():
                raise ValueError(f"{label} must contain non-empty SQL text")
            uncommented = re.sub(r"/\*.*?\*/", " ", query, flags=re.DOTALL)
            uncommented = re.sub(r"--[^\r\n]*", " ", uncommented)
            match = re.match(r"\s*([A-Za-z]+)", uncommented)
            if match is None or match.group(1).upper() != "SELECT":
                raise ValueError(f"{label} must be read-only SELECT statements")

        for query in self.verification_queries:
            validate_select(query, "verification queries")
        for query in self.precondition_queries:
            validate_select(query, "precondition queries")
        for item in self.conditional_statements:
            if not isinstance(item, tuple) or len(item) != 2:
                raise ValueError("conditional_statements must contain (SELECT, SQL) pairs")
            condition_query, statement = item
            validate_select(condition_query, "conditional statement conditions")
            if not isinstance(statement, str) or not statement.strip():
                raise ValueError("conditional statements must contain non-empty SQL text")
            uncommented = re.sub(r"/\*.*?\*/", " ", statement, flags=re.DOTALL)
            uncommented = re.sub(r"--[^\r\n]*", " ", uncommented)
            uncommented = re.sub(r"^\s*;+"," ",uncommented)
            match = re.match(r"\s*([A-Za-z]+)", uncommented)
            if match and match.group(1).upper() in forbidden:
                raise ValueError("conditional statements cannot control transactions or attach databases")

    @property
    def checksum(self) -> str:
        payload_data = {
            "version": self.version,
            "name": self.name,
            "statements": self.statements,
            "verification_queries": self.verification_queries,
            "conditional_statements": self.conditional_statements,
            "precondition_queries": self.precondition_queries,
        }
        # Preserve checksums for historical plans that predate the optional
        # domain-preflight contract.
        if self.preflight_name is not None:
            payload_data["preflight_name"] = self.preflight_name
        payload = json.dumps(
            payload_data,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class SchemaMigrationResult:
    component: str
    applied_versions: tuple[int, ...]
    current_version: int


@runtime_checkable
class SchemaMigrationRunnerPort(Protocol):
    """Provider-neutral migration lifecycle boundary."""

    def apply(
        self,
        component: str,
        migrations: Sequence[SchemaMigration],
        *,
        now: datetime | None = None,
        preflight: Callable[[sqlite3.Connection], None] | None = None,
    ) -> SchemaMigrationResult:
        """Verify history and atomically apply every unapplied migration."""
        ...

    def verify(
        self,
        component: str,
        migrations: Sequence[SchemaMigration],
    ) -> SchemaMigrationResult:
        """Read-only verification for callers already inside a transaction."""
        ...


class SQLiteSchemaMigrationRunner:
    """SQLite reference runner with checksummed, per-component migration history."""

    _HISTORY_TABLE = "ai_group_schema_migrations"

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a caller-managed sqlite3.Connection is required")
        self._connection = connection

    @property
    def connection(self) -> sqlite3.Connection:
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
        versions = tuple(item.version for item in plan)
        if versions != tuple(range(1, len(plan) + 1)):
            raise SchemaMigrationPlanInvalid("migration versions must be unique, ordered and contiguous from 1")
        names = tuple(item.name for item in plan)
        if len(set(names)) != len(names):
            raise SchemaMigrationPlanInvalid("migration names must be unique within a component")
        return plan

    @staticmethod
    def _timestamp(value: datetime | None) -> str:
        instant = value or datetime.now(timezone.utc)
        if not isinstance(instant, datetime) or instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("migration timestamp must be timezone-aware")
        return instant.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")

    def _verify_migration(self, component: str, migration: SchemaMigration) -> None:
        for query in migration.verification_queries:
            try:
                rows = self._connection.execute(query).fetchall()
            except sqlite3.Error as exc:
                raise SchemaMigrationVerificationError(
                    f"migration {component!r} v{migration.version} verification query failed"
                ) from exc
            if len(rows) != 1 or len(rows[0]) != 1 or rows[0][0] not in (1, True):
                raise SchemaMigrationVerificationError(
                    f"migration {component!r} v{migration.version} ({migration.name}) verification failed"
                )

    def verify(
        self,
        component: str,
        migrations: Sequence[SchemaMigration],
        *,
        preflight: Callable[[sqlite3.Connection], None] | None = None,
    ) -> SchemaMigrationResult:
        """Verify a fully-applied plan without owning a transaction.

        An optional read-only preflight validates domain invariants that cannot
        be expressed safely as SQLite scalar verification queries.
        """
        if not isinstance(component, str) or not component.strip():
            raise ValueError("migration component is required")
        if preflight is not None and not callable(preflight):
            raise TypeError("preflight must be a read-only callable accepting the SQLite connection")
        component = component.strip()
        plan = self._validate_plan(migrations)
        requires_preflight = any(item.preflight_name is not None for item in plan)
        if requires_preflight and preflight is None:
            raise SchemaMigrationPreconditionError("migration plan requires its declared read-only preflight")
        if preflight is not None and not requires_preflight:
            raise ValueError("preflight callback requires a declared preflight_name in the migration plan")
        table = self._connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (self._HISTORY_TABLE,),
        ).fetchone()
        if table is None:
            raise SchemaMigrationNotApplied(
                f"component {component!r} has no migration history; apply migrations outside a caller transaction"
            )
        history = self._connection.execute(
            f"""
            SELECT version, name, checksum
            FROM {self._HISTORY_TABLE}
            WHERE component=?
            ORDER BY version
            """,
            (component,),
        ).fetchall()
        by_version = {row[0]: (row[1], row[2]) for row in history}
        if tuple(sorted(by_version)) != tuple(range(1, len(by_version) + 1)):
            raise SchemaMigrationPlanInvalid(
                "stored migration history is not contiguous from version 1"
            )
        plan_by_version = {item.version: item for item in plan}
        for version, (stored_name, stored_checksum) in by_version.items():
            migration = plan_by_version.get(version)
            if migration is None:
                raise SchemaMigrationHistoryAhead(
                    f"database component {component!r} has unknown migration version {version}"
                )
            if stored_name != migration.name or stored_checksum != migration.checksum:
                raise SchemaMigrationChecksumMismatch(
                    f"applied migration {component!r} v{version} differs from the current immutable plan"
                )
        if len(by_version) != len(plan):
            raise SchemaMigrationNotApplied(
                f"component {component!r} has unapplied migration versions"
            )
        if preflight is not None:
            preflight(self._connection)
        for migration in plan:
            self._verify_migration(component, migration)
        return SchemaMigrationResult(
            component=component,
            applied_versions=(),
            current_version=len(plan),
        )

    def apply(
        self,
        component: str,
        migrations: Sequence[SchemaMigration],
        *,
        now: datetime | None = None,
        preflight: Callable[[sqlite3.Connection], None] | None = None,
    ) -> SchemaMigrationResult:
        if not isinstance(component, str) or not component.strip():
            raise ValueError("migration component is required")
        if preflight is not None and not callable(preflight):
            raise TypeError("preflight must be a read-only callable accepting the SQLite connection")
        component = component.strip()
        plan = self._validate_plan(migrations)
        requires_preflight = any(item.preflight_name is not None for item in plan)
        if requires_preflight and preflight is None:
            raise SchemaMigrationPreconditionError("migration plan requires its declared read-only preflight")
        if preflight is not None and not requires_preflight:
            raise ValueError("preflight callback requires a declared preflight_name in the migration plan")
        applied_at = self._timestamp(now)
        if self._connection.in_transaction:
            raise SchemaMigrationTransactionError(
                "schema migrations cannot run inside a caller-owned transaction"
            )

        self._connection.execute("BEGIN IMMEDIATE")
        try:
            self._connection.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self._HISTORY_TABLE} (
                    component TEXT NOT NULL,
                    version INTEGER NOT NULL CHECK(version >= 1),
                    name TEXT NOT NULL,
                    checksum TEXT NOT NULL,
                    applied_at TEXT NOT NULL,
                    PRIMARY KEY (component, version),
                    UNIQUE (component, name)
                )
                """
            )
            history = self._connection.execute(
                f"""
                SELECT version, name, checksum
                FROM {self._HISTORY_TABLE}
                WHERE component=?
                ORDER BY version
                """,
                (component,),
            ).fetchall()
            by_version = {row[0]: (row[1], row[2]) for row in history}
            if tuple(sorted(by_version)) != tuple(range(1, len(by_version) + 1)):
                raise SchemaMigrationPlanInvalid(
                    "stored migration history is not contiguous from version 1"
                )

            plan_by_version = {item.version: item for item in plan}
            for version, (stored_name, stored_checksum) in by_version.items():
                migration = plan_by_version.get(version)
                if migration is None:
                    raise SchemaMigrationHistoryAhead(
                        f"database component {component!r} has unknown migration version {version}"
                    )
                if stored_name != migration.name or stored_checksum != migration.checksum:
                    raise SchemaMigrationChecksumMismatch(
                        f"applied migration {component!r} v{version} differs from the current immutable plan"
                    )

            if preflight is not None:
                # This callback must be read-only. It runs under BEGIN IMMEDIATE,
                # before schema statements or migration history are committed.
                preflight(self._connection)

            current_version = max(by_version, default=0)
            newly_applied: list[int] = []
            for migration in plan:
                if migration.version <= current_version:
                    self._verify_migration(component, migration)
                    continue
                if migration.version != current_version + 1:
                    raise SchemaMigrationPlanInvalid(
                        f"migration plan has a gap after version {current_version}"
                    )
                try:
                    # Conditional DDL is evaluated inside the runner-owned
                    # transaction, so schema inspection and mutation are atomic.
                    for condition_query, statement in migration.conditional_statements:
                        condition_rows = self._connection.execute(condition_query).fetchall()
                        if (
                            len(condition_rows) != 1
                            or len(condition_rows[0]) != 1
                            or condition_rows[0][0] not in (0, 1, False, True)
                        ):
                            raise SchemaMigrationPreconditionError(
                                f"migration {component!r} v{migration.version} condition must return scalar 0 or 1"
                            )
                        if condition_rows[0][0] in (1, True):
                            self._connection.execute(statement)

                    for query in migration.precondition_queries:
                        rows = self._connection.execute(query).fetchall()
                        if len(rows) != 1 or len(rows[0]) != 1 or rows[0][0] not in (1, True):
                            raise SchemaMigrationPreconditionError(
                                f"migration {component!r} v{migration.version} ({migration.name}) precondition failed"
                            )

                    for statement in migration.statements:
                        self._connection.execute(statement)
                except SchemaMigrationPreconditionError:
                    raise
                except sqlite3.Error as exc:
                    raise SchemaMigrationExecutionError(
                        f"migration {component!r} v{migration.version} ({migration.name}) failed"
                    ) from exc
                self._verify_migration(component, migration)
                self._connection.execute(
                    f"""
                    INSERT INTO {self._HISTORY_TABLE}
                        (component, version, name, checksum, applied_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (component, migration.version, migration.name, migration.checksum, applied_at),
                )
                newly_applied.append(migration.version)
                current_version = migration.version

            self._connection.commit()
            return SchemaMigrationResult(
                component=component,
                applied_versions=tuple(newly_applied),
                current_version=current_version,
            )
        except BaseException:
            if self._connection.in_transaction:
                self._connection.rollback()
            raise
