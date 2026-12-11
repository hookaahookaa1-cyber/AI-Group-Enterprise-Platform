"""PostgreSQL adapter for the Group-owned AI-agent capability profile store.

All writes participate in the caller's psycopg transaction. Reservation claims
lock the employee profile row so concurrent slot reservations serialize per
agent; this adapter never commits or rolls back.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

from group_foundation.models import Scope

from .agent_models import AgentCapabilityProfile, AgentCapabilityStatus
from .agent_repository import (
    SQLiteAgentCapabilityRepository,
    AgentCapabilityRepositoryError,
    AgentCapabilityProfileNotFound,
    AgentCapabilityProfileExists,
    AgentCapabilityConcurrencyConflict,
    AgentCapabilityReservationConflict,
)


def _capability_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    statements = (
        """CREATE TABLE IF NOT EXISTS group_agent_capability_profiles (
            employee_id TEXT PRIMARY KEY,
            principal_ref TEXT NOT NULL UNIQUE,
            group_id TEXT NOT NULL,
            schema_version INTEGER NOT NULL,
            version INTEGER NOT NULL,
            record_json TEXT NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS group_agent_capability_profile_versions (
            employee_id TEXT NOT NULL,
            version INTEGER NOT NULL,
            record_json TEXT NOT NULL,
            PRIMARY KEY (employee_id, version)
        )""",
        """CREATE TABLE IF NOT EXISTS group_agent_task_reservations (
            task_id TEXT PRIMARY KEY,
            employee_id TEXT NOT NULL,
            group_id TEXT NOT NULL,
            status TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )""",
    )
    verification_queries = (
        """SELECT COUNT(*)=6
            AND SUM(CASE WHEN ordinal_position=1 AND column_name='employee_id' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
            AND SUM(CASE WHEN ordinal_position=2 AND column_name='principal_ref' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
            AND SUM(CASE WHEN ordinal_position=3 AND column_name='group_id' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
            AND SUM(CASE WHEN ordinal_position=4 AND column_name='schema_version' AND data_type='integer' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
            AND SUM(CASE WHEN ordinal_position=5 AND column_name='version' AND data_type='integer' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
            AND SUM(CASE WHEN ordinal_position=6 AND column_name='record_json' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
           FROM information_schema.columns
           WHERE table_schema=current_schema() AND table_name='group_agent_capability_profiles'""",
        """SELECT COUNT(*)=2
            AND COUNT(*) FILTER (WHERE contype='p' AND pg_get_constraintdef(oid)='PRIMARY KEY (employee_id)')=1
            AND COUNT(*) FILTER (WHERE contype='u' AND pg_get_constraintdef(oid)='UNIQUE (principal_ref)')=1
           FROM pg_constraint
           WHERE conrelid=to_regclass('group_agent_capability_profiles')""",
        """SELECT COUNT(*)=2 FROM pg_index
           WHERE indrelid=to_regclass('group_agent_capability_profiles')""",
        """SELECT COUNT(*)=3
            AND SUM(CASE WHEN ordinal_position=1 AND column_name='employee_id' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
            AND SUM(CASE WHEN ordinal_position=2 AND column_name='version' AND data_type='integer' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
            AND SUM(CASE WHEN ordinal_position=3 AND column_name='record_json' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
           FROM information_schema.columns
           WHERE table_schema=current_schema() AND table_name='group_agent_capability_profile_versions'""",
        """SELECT COUNT(*)=1
            AND COUNT(*) FILTER (WHERE contype='p' AND pg_get_constraintdef(oid)='PRIMARY KEY (employee_id, version)')=1
           FROM pg_constraint
           WHERE conrelid=to_regclass('group_agent_capability_profile_versions')""",
        """SELECT COUNT(*)=1 FROM pg_index
           WHERE indrelid=to_regclass('group_agent_capability_profile_versions')""",
        """SELECT COUNT(*)=5
            AND SUM(CASE WHEN ordinal_position=1 AND column_name='task_id' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
            AND SUM(CASE WHEN ordinal_position=2 AND column_name='employee_id' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
            AND SUM(CASE WHEN ordinal_position=3 AND column_name='group_id' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
            AND SUM(CASE WHEN ordinal_position=4 AND column_name='status' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
            AND SUM(CASE WHEN ordinal_position=5 AND column_name='updated_at' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
           FROM information_schema.columns
           WHERE table_schema=current_schema() AND table_name='group_agent_task_reservations'""",
        """SELECT COUNT(*)=1
            AND COUNT(*) FILTER (WHERE contype='p' AND pg_get_constraintdef(oid)='PRIMARY KEY (task_id)')=1
           FROM pg_constraint
           WHERE conrelid=to_regclass('group_agent_task_reservations')""",
        """SELECT COUNT(*)=1 FROM pg_index
           WHERE indrelid=to_regclass('group_agent_task_reservations')""",
        """SELECT NOT EXISTS (
            SELECT 1 FROM pg_constraint
            WHERE conrelid IN (
                to_regclass('group_agent_capability_profiles'),
                to_regclass('group_agent_capability_profile_versions'),
                to_regclass('group_agent_task_reservations')
            ) AND contype='f'
        )""",
        """SELECT NOT EXISTS (
            SELECT 1 FROM pg_trigger
            WHERE tgrelid IN (
                to_regclass('group_agent_capability_profiles'),
                to_regclass('group_agent_capability_profile_versions'),
                to_regclass('group_agent_task_reservations')
            ) AND NOT tgisinternal
        )""",
    )
    return (
        SchemaMigration(
            version=1,
            name="baseline_group_agent_capability_profiles_and_reservations",
            statements=statements,
            verification_queries=verification_queries,
        ),
    )


class PostgreSQLAgentCapabilityRepository(SQLiteAgentCapabilityRepository):
    """PostgreSQL implementation sharing the SQLite reference's pure JSON codec."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "execute", None)) or not hasattr(connection, "info"):
            raise TypeError("a caller-managed psycopg connection is required")
        self._connection = connection
        from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner

        runner = PostgresSchemaMigrationRunner(connection)
        migrations = _capability_migrations()
        if connection.info.transaction_status == 0:
            runner.apply("group_operating_systems.agent_capability", migrations)
        else:
            runner.verify("group_operating_systems.agent_capability", migrations)

    @property
    def connection(self):
        return self._connection

    @contextmanager
    def _read_transaction(self) -> Iterator[None]:
        if self._connection.info.transaction_status == 0:
            with self._connection.transaction():
                yield
        else:
            yield

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self._connection.transaction():
            yield

    def get_scope(self, employee_id: str) -> Scope:
        with self._read_transaction():
            row = self._connection.execute(
                "SELECT group_id FROM group_agent_capability_profiles WHERE employee_id=%s",
                (employee_id,),
            ).fetchone()
        if row is None:
            raise AgentCapabilityProfileNotFound(employee_id)
        return Scope(row[0])

    def create(self, profile: AgentCapabilityProfile) -> AgentCapabilityProfile:
        if not isinstance(profile, AgentCapabilityProfile):
            raise TypeError("profile must be an AgentCapabilityProfile")
        if profile.version != 1:
            raise ValueError("New agent capability profiles must start at version 1")
        serialized = self._serialize(profile)
        try:
            self._connection.execute(
                """INSERT INTO group_agent_capability_profiles
                   (employee_id,principal_ref,group_id,schema_version,version,record_json)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (profile.employee_id, profile.principal_ref, profile.scope.group_id,
                 self.SCHEMA_VERSION, profile.version, serialized),
            )
        except Exception as exc:
            if getattr(exc, "sqlstate", None) == "23505":
                raise AgentCapabilityProfileExists(profile.employee_id) from exc
            raise
        self._connection.execute(
            """INSERT INTO group_agent_capability_profile_versions
               (employee_id,version,record_json) VALUES (%s,%s,%s)""",
            (profile.employee_id, profile.version, serialized),
        )
        return profile

    def get(self, employee_id: str) -> AgentCapabilityProfile:
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT schema_version,record_json,principal_ref,group_id
                   FROM group_agent_capability_profiles WHERE employee_id=%s""",
                (employee_id,),
            ).fetchone()
        if row is None:
            raise AgentCapabilityProfileNotFound(employee_id)
        if row[0] != self.SCHEMA_VERSION:
            raise AgentCapabilityRepositoryError("Unsupported agent capability profile schema version")
        profile = self._deserialize(row[1])
        if profile.employee_id != employee_id:
            raise AgentCapabilityRepositoryError("Agent capability profile key mismatch")
        if profile.principal_ref != row[2] or profile.scope.group_id != row[3]:
            raise AgentCapabilityRepositoryError("Agent capability profile identity/scope mismatch")
        return profile

    def get_version(self, employee_id: str, version: int) -> AgentCapabilityProfile:
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT record_json FROM group_agent_capability_profile_versions
                   WHERE employee_id=%s AND version=%s""",
                (employee_id, version),
            ).fetchone()
        if row is None:
            raise AgentCapabilityProfileNotFound(f"{employee_id}@{version}")
        profile = self._deserialize(row[0])
        if profile.employee_id != employee_id or profile.version != version:
            raise AgentCapabilityRepositoryError("Agent capability profile version key mismatch")
        return profile

    def _get_for_update(self, employee_id: str) -> AgentCapabilityProfile:
        row = self._connection.execute(
            """SELECT schema_version,record_json,principal_ref,group_id
               FROM group_agent_capability_profiles WHERE employee_id=%s FOR UPDATE""",
            (employee_id,),
        ).fetchone()
        if row is None:
            raise AgentCapabilityProfileNotFound(employee_id)
        if row[0] != self.SCHEMA_VERSION:
            raise AgentCapabilityRepositoryError("Unsupported agent capability profile schema version")
        profile = self._deserialize(row[1])
        if profile.employee_id != employee_id:
            raise AgentCapabilityRepositoryError("Agent capability profile key mismatch")
        if profile.principal_ref != row[2] or profile.scope.group_id != row[3]:
            raise AgentCapabilityRepositoryError("Agent capability profile identity/scope mismatch")
        return profile

    def save(self, profile: AgentCapabilityProfile, *, expected_version: int) -> AgentCapabilityProfile:
        if not isinstance(profile, AgentCapabilityProfile):
            raise TypeError("profile must be an AgentCapabilityProfile")
        if profile.version != expected_version + 1:
            raise ValueError("Updated profile version must be exactly expected_version + 1")
        current = self._get_for_update(profile.employee_id)
        if profile.scope != current.scope or profile.principal_ref != current.principal_ref:
            raise AgentCapabilityRepositoryError("Agent identity and Group scope are immutable")
        active_slots = self.active_task_count(profile.employee_id, profile.scope)
        if active_slots and profile.status != AgentCapabilityStatus.ACTIVE:
            raise AgentCapabilityRepositoryError("Cannot suspend or retire an agent with active task slots")
        if active_slots > profile.max_concurrent_tasks:
            raise AgentCapabilityRepositoryError("Cannot reduce concurrency below active task reservations")
        serialized = self._serialize(profile)
        cursor = self._connection.execute(
            """UPDATE group_agent_capability_profiles
               SET version=%s,record_json=%s
               WHERE employee_id=%s AND version=%s""",
            (profile.version, serialized, profile.employee_id, expected_version),
        )
        if cursor.rowcount == 0:
            raise AgentCapabilityConcurrencyConflict(profile.employee_id)
        self._connection.execute(
            """INSERT INTO group_agent_capability_profile_versions
               (employee_id,version,record_json) VALUES (%s,%s,%s)""",
            (profile.employee_id, profile.version, serialized),
        )
        return profile

    def active_task_count(self, employee_id: str, scope: Scope) -> int:
        with self._read_transaction():
            count = self._connection.execute(
                """SELECT COUNT(*) FROM group_agent_task_reservations
                   WHERE employee_id=%s AND group_id=%s AND status='reserved'""",
                (employee_id, scope.group_id),
            ).fetchone()[0]
        return int(count)

    def reserve_task_slot(
        self, *, employee_id: str, task_id: str, scope: Scope, updated_at: str,
    ) -> bool:
        profile = self._get_for_update(employee_id)
        if profile.scope.group_id != scope.group_id or profile.status != AgentCapabilityStatus.ACTIVE:
            return False
        existing = self._connection.execute(
            """SELECT employee_id,group_id,status FROM group_agent_task_reservations
               WHERE task_id=%s FOR UPDATE""",
            (task_id,),
        ).fetchone()
        if existing is not None and existing[2] == "reserved":
            if existing[0] == employee_id and existing[1] == scope.group_id:
                return True
            raise AgentCapabilityReservationConflict(
                "Task already has a different active agent reservation"
            )
        if self.active_task_count(employee_id, scope) >= profile.max_concurrent_tasks:
            return False
        if existing is not None:
            cursor = self._connection.execute(
                """UPDATE group_agent_task_reservations
                   SET employee_id=%s,group_id=%s,status='reserved',updated_at=%s
                   WHERE task_id=%s AND status<>'reserved'""",
                (employee_id, scope.group_id, updated_at, task_id),
            )
            if cursor.rowcount == 1:
                return True
        else:
            cursor = self._connection.execute(
                """INSERT INTO group_agent_task_reservations
                   (task_id,employee_id,group_id,status,updated_at)
                   VALUES (%s,%s,%s,'reserved',%s)
                   ON CONFLICT(task_id) DO NOTHING""",
                (task_id, employee_id, scope.group_id, updated_at),
            )
            if cursor.rowcount == 1:
                return True
        current = self._connection.execute(
            "SELECT employee_id,group_id,status FROM group_agent_task_reservations WHERE task_id=%s",
            (task_id,),
        ).fetchone()
        if current is not None and current[2] == "reserved" and current[0] == employee_id and current[1] == scope.group_id:
            return True
        raise AgentCapabilityReservationConflict(
            "Task already has a different active agent reservation"
        )

    def release_task_slot(self, task_id: str, *, updated_at: str) -> None:
        self._connection.execute(
            """UPDATE group_agent_task_reservations
               SET status='released',updated_at=%s
               WHERE task_id=%s AND status='reserved'""",
            (updated_at, task_id),
        )
