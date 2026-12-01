"""SQLite adapter for immutable task execution contract snapshots.

This is a local/reference adapter. The caller owns the connection and
transaction boundary; application services must authorize through Foundation.
"""
from __future__ import annotations

import json
import sqlite3
from collections.abc import Mapping
from typing import Any

from ai_group_platform.schema_migrations import (
    SchemaMigration,
    SQLiteSchemaMigrationRunner,
)
from group_foundation.models import AssignmentStatus, Scope

from .contracts import TaskExecutionEnvelope
from .sqlite_repository import SQLiteTaskRepository



_EXECUTION_CONTRACT_SCHEMA_COMPONENT = "group_operating_systems.task_execution_contracts"
_EXECUTION_CONTRACT_SCHEMA_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="baseline_group_task_execution_contracts",
        statements=(
            """
            CREATE TABLE IF NOT EXISTS group_task_execution_contracts (
                task_id TEXT PRIMARY KEY,
                schema_version INTEGER NOT NULL,
                idempotency_key TEXT,
                contract_json TEXT NOT NULL
            )
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*) BETWEEN 3 AND 4
               AND SUM(name='task_id' AND type='TEXT' AND "notnull"=0 AND pk=1)=1
               AND SUM(name='schema_version' AND type='INTEGER' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='contract_json' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND COALESCE(SUM(name='idempotency_key' AND type='TEXT' AND "notnull"=0 AND pk=0),0) IN (0,1)
            FROM pragma_table_info('group_task_execution_contracts')
            """,
        ),
    ),
    SchemaMigration(
        version=2,
        name="add_and_backfill_execution_contract_idempotency",
        statements=(
            """
            UPDATE group_task_execution_contracts
               SET idempotency_key = json_extract(contract_json, '$.idempotency_key')
             WHERE idempotency_key IS NULL
               AND json_type(contract_json, '$.idempotency_key') = 'text'
               AND length(trim(json_extract(contract_json, '$.idempotency_key'))) > 0
            """,
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_task_execution_contract_idempotency
            ON group_task_execution_contracts(idempotency_key)
            """,
        ),
        conditional_statements=(
            (
                """
                SELECT COUNT(*)=0
                FROM pragma_table_info('group_task_execution_contracts')
                WHERE name='idempotency_key'
                """,
                "ALTER TABLE group_task_execution_contracts ADD COLUMN idempotency_key TEXT",
            ),
        ),
        precondition_queries=(
            "SELECT COUNT(*)=0 FROM group_task_execution_contracts WHERE json_valid(contract_json)=0",
            "SELECT COUNT(*)=0 FROM group_task_execution_contracts WHERE json_type(contract_json)!='object'",
            """
            SELECT COUNT(*)=0
            FROM group_task_execution_contracts
            WHERE json_type(contract_json, '$.idempotency_key') NOT IN ('text', 'null')
               OR (
                    json_type(contract_json, '$.idempotency_key')='text'
                    AND length(trim(json_extract(contract_json, '$.idempotency_key')))=0
               )
            """,
            """
            SELECT COUNT(*)=0
            FROM group_task_execution_contracts
            WHERE idempotency_key IS NOT NULL
              AND (typeof(idempotency_key)!='text' OR length(trim(idempotency_key))=0)
            """,
            """
            SELECT COUNT(*)=0
            FROM group_task_execution_contracts
            WHERE idempotency_key IS NOT NULL
              AND json_type(contract_json, '$.idempotency_key')='text'
              AND idempotency_key != json_extract(contract_json, '$.idempotency_key')
            """,
            """
            SELECT NOT EXISTS (
                SELECT 1
                FROM (
                    SELECT COALESCE(
                        idempotency_key,
                        CASE
                            WHEN json_type(contract_json, '$.idempotency_key')='text'
                            THEN json_extract(contract_json, '$.idempotency_key')
                        END
                    ) AS effective_key
                    FROM group_task_execution_contracts
                )
                WHERE effective_key IS NOT NULL
                GROUP BY effective_key
                HAVING COUNT(*) > 1
            )
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*)=1
            FROM pragma_table_info('group_task_execution_contracts')
            WHERE name='idempotency_key' AND type='TEXT' AND "notnull"=0 AND pk=0
            """,
            """
            SELECT COUNT(*)=1
            FROM pragma_index_list('group_task_execution_contracts')
            WHERE name='idx_task_execution_contract_idempotency'
              AND "unique"=1 AND partial=0
            """,
            """
            SELECT COUNT(*)=1
            FROM pragma_index_info('idx_task_execution_contract_idempotency')
            WHERE seqno=0 AND name='idempotency_key'
            """,
            """
            SELECT COUNT(*)=0
            FROM group_task_execution_contracts
            WHERE CASE
                WHEN json_valid(contract_json)=0 THEN 1
                WHEN json_type(contract_json, '$.idempotency_key')='text'
                     AND (
                         idempotency_key IS NULL
                         OR idempotency_key != json_extract(contract_json, '$.idempotency_key')
                     ) THEN 1
                ELSE 0
            END=1
            """,
        ),
    ),
)


class TaskExecutionContractRepositoryError(RuntimeError):
    """Base error for execution contract persistence."""


class TaskExecutionContractAlreadyExists(TaskExecutionContractRepositoryError):
    pass


class TaskExecutionContractNotFound(TaskExecutionContractRepositoryError):
    pass


class TaskExecutionContractVersionUnsupported(TaskExecutionContractRepositoryError):
    pass


class TaskExecutionIdempotencyConflict(TaskExecutionContractRepositoryError):
    pass


def _thaw_json(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _thaw_json(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw_json(item) for item in value]
    return value


class SQLiteTaskExecutionContractRepository:
    """Persist one immutable versioned contract snapshot per existing task."""

    SCHEMA_VERSION = 2

    def __init__(
        self,
        connection: sqlite3.Connection,
        task_repository: SQLiteTaskRepository | None = None,
    ) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._tasks = task_repository or SQLiteTaskRepository(connection)
        migration_runner = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            # A caller-owned unit of work may only verify an already-migrated
            # repository; schema changes belong to startup outside that unit.
            migration_runner.verify(
                _EXECUTION_CONTRACT_SCHEMA_COMPONENT,
                _EXECUTION_CONTRACT_SCHEMA_MIGRATIONS,
            )
        else:
            migration_runner.apply(
                _EXECUTION_CONTRACT_SCHEMA_COMPONENT,
                _EXECUTION_CONTRACT_SCHEMA_MIGRATIONS,
            )

    @staticmethod
    def _serialize(envelope: TaskExecutionEnvelope) -> str:
        record = {
            "task_id": envelope.task_id,
            "task_type": envelope.task_type,
            "task_type_version": envelope.task_type_version,
            "scope": {
                "group_id": envelope.scope.group_id,
                "company_id": envelope.scope.company_id,
                "business_id": envelope.scope.business_id,
            },
            "requester_ref": envelope.requester_ref,
            "accountable_owner_ref": envelope.accountable_owner_ref,
            "objective": envelope.objective,
            "priority": envelope.priority,
            "input_contract_ref": envelope.input_contract_ref,
            "inputs": _thaw_json(envelope.inputs),
            "required_competencies": list(envelope.required_competencies),
            "required_capabilities": list(envelope.required_capabilities),
            "required_permission_refs": list(envelope.required_permission_refs),
            "allowed_tool_refs": list(envelope.allowed_tool_refs),
            "workflow_ref": envelope.workflow_ref,
            "output_contract_ref": envelope.output_contract_ref,
            "acceptance_criteria": list(envelope.acceptance_criteria),
            "idempotency_key": envelope.idempotency_key,
            "correlation_id": envelope.correlation_id,
            "created_at": envelope.created_at,
            "updated_at": envelope.updated_at,
            "status": AssignmentStatus(envelope.status).value,
            "assignee_ref": envelope.assignee_ref,
            "due_at": envelope.due_at,
            "evidence_refs": list(envelope.evidence_refs),
            "dependencies": list(envelope.dependencies),
            "reviewer_ref": envelope.reviewer_ref,
            "approval_policy_ref": envelope.approval_policy_ref,
            "output": _thaw_json(envelope.output) if envelope.output is not None else None,
            "attempt": envelope.attempt,
        }
        return json.dumps(record, separators=(",", ":"), sort_keys=True, allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> TaskExecutionEnvelope:
        record = json.loads(raw)
        scope_data = record["scope"]
        return TaskExecutionEnvelope(
            task_id=record["task_id"],
            task_type=record["task_type"],
            task_type_version=record["task_type_version"],
            scope=Scope(
                scope_data["group_id"],
                company_id=scope_data.get("company_id"),
                business_id=scope_data.get("business_id"),
            ),
            requester_ref=record["requester_ref"],
            accountable_owner_ref=record["accountable_owner_ref"],
            objective=record["objective"],
            priority=record["priority"],
            input_contract_ref=record["input_contract_ref"],
            inputs=record["inputs"],
            required_competencies=tuple(record.get("required_competencies", ())),
            required_capabilities=tuple(record["required_capabilities"]),
            required_permission_refs=tuple(record["required_permission_refs"]),
            allowed_tool_refs=tuple(record["allowed_tool_refs"]),
            workflow_ref=record["workflow_ref"],
            output_contract_ref=record["output_contract_ref"],
            acceptance_criteria=tuple(record["acceptance_criteria"]),
            idempotency_key=record["idempotency_key"],
            correlation_id=record["correlation_id"],
            created_at=record["created_at"],
            updated_at=record["updated_at"],
            status=AssignmentStatus(record["status"]),
            assignee_ref=record.get("assignee_ref"),
            due_at=record.get("due_at"),
            evidence_refs=tuple(record.get("evidence_refs", ())),
            dependencies=tuple(record.get("dependencies", ())),
            reviewer_ref=record.get("reviewer_ref"),
            approval_policy_ref=record.get("approval_policy_ref"),
            output=record.get("output"),
            attempt=record.get("attempt", 1),
        )

    def attach(self, envelope: TaskExecutionEnvelope) -> TaskExecutionEnvelope:
        """Attach an immutable contract to an existing task with exact scope."""
        if not isinstance(envelope, TaskExecutionEnvelope):
            raise TypeError("envelope must be a TaskExecutionEnvelope")
        task = self._tasks.get(envelope.task_id)
        if task.scope != envelope.scope:
            raise ValueError("Execution envelope scope must match the persisted task scope")
        try:
            self._connection.execute(
                """
                INSERT INTO group_task_execution_contracts
                    (task_id, schema_version, idempotency_key, contract_json)
                VALUES (?, ?, ?, ?)
                """,
                (
                    envelope.task_id,
                    self.SCHEMA_VERSION,
                    envelope.idempotency_key,
                    self._serialize(envelope),
                ),
            )
        except sqlite3.IntegrityError as exc:
            duplicate_key = self._connection.execute(
                "SELECT task_id FROM group_task_execution_contracts WHERE idempotency_key = ?",
                (envelope.idempotency_key,),
            ).fetchone()
            if duplicate_key is not None and duplicate_key[0] != envelope.task_id:
                raise TaskExecutionIdempotencyConflict(envelope.idempotency_key) from exc
            raise TaskExecutionContractAlreadyExists(envelope.task_id) from exc
        return envelope

    def get(self, task_id: str) -> TaskExecutionEnvelope:
        row = self._connection.execute(
            "SELECT schema_version, contract_json FROM group_task_execution_contracts WHERE task_id = ?",
            (task_id,),
        ).fetchone()
        if row is None:
            raise TaskExecutionContractNotFound(task_id)
        schema_version, raw = row
        if schema_version not in {1, self.SCHEMA_VERSION}:
            raise TaskExecutionContractVersionUnsupported(
                f"Unsupported task execution contract schema version: {schema_version}"
            )
        envelope = self._deserialize(raw)
        if envelope.task_id != task_id:
            raise TaskExecutionContractRepositoryError("Persisted contract key does not match task ID")
        return envelope
