"""Local/reference SQLite persistence adapter for Group task records.

The caller owns the SQLite connection and transaction boundary. This adapter
is not a production database selection and performs exact-scope filtering only;
authorization must be enforced by the application service before access.
"""

from __future__ import annotations

import json
import sqlite3

from ai_group_platform.schema_migrations import (
    SchemaMigration,
    SQLiteSchemaMigrationRunner,
)
from group_foundation.models import AssignmentStatus, Scope

from .models import TaskRecord, TaskTransitionRecord


_TASK_SCHEMA_COMPONENT = "group_operating_systems.tasks"
_TASK_SCHEMA_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="baseline_group_task_records",
        statements=(
            """
            CREATE TABLE IF NOT EXISTS group_task_records (
                task_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*) = 7
               AND SUM(name='task_id' AND type='TEXT' AND pk=1) = 1
               AND SUM(name='group_id' AND type='TEXT' AND "notnull"=1) = 1
               AND SUM(name='company_id' AND type='TEXT' AND "notnull"=0 AND pk=0) = 1
               AND SUM(name='business_id' AND type='TEXT' AND "notnull"=0 AND pk=0) = 1
               AND SUM(name='status' AND type='TEXT' AND "notnull"=1) = 1
               AND SUM(name='version' AND type='INTEGER' AND "notnull"=1) = 1
               AND SUM(name='record_json' AND type='TEXT' AND "notnull"=1) = 1
            FROM pragma_table_info('group_task_records')
            """,
        ),
    ),
)


class TaskRepositoryError(RuntimeError):
    pass


class TaskAlreadyExists(TaskRepositoryError):
    pass


class TaskNotFound(TaskRepositoryError):
    pass


class TaskConcurrencyConflict(TaskRepositoryError):
    pass


class TaskScopeChangeRejected(TaskRepositoryError):
    pass


class SQLiteTaskRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        migrations = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            # Never take ownership of a caller transaction. Existing installations
            # must be migrated before entering a unit of work.
            migrations.verify(_TASK_SCHEMA_COMPONENT, _TASK_SCHEMA_MIGRATIONS)
        else:
            migrations.apply(_TASK_SCHEMA_COMPONENT, _TASK_SCHEMA_MIGRATIONS)

    @staticmethod
    def _serialize(task: TaskRecord) -> str:
        record = {
            "task_id": task.task_id,
            "scope": {
                "group_id": task.scope.group_id,
                "company_id": task.scope.company_id,
                "business_id": task.scope.business_id,
            },
            "title": task.title,
            "description": task.description,
            "created_by": task.created_by,
            "assignee_id": task.assignee_id,
            "status": AssignmentStatus(task.status).value,
            "due_at": task.due_at,
            "approval_request_id": task.approval_request_id,
            "version": task.version,
            "created_at": task.created_at,
            "updated_at": task.updated_at,
            "history": [
                {
                    "task_id": item.task_id,
                    "from_status": AssignmentStatus(item.from_status).value,
                    "to_status": AssignmentStatus(item.to_status).value,
                    "actor_id": item.actor_id,
                    "occurred_at": item.occurred_at,
                    "reason": item.reason,
                    "approval_request_id": item.approval_request_id,
                }
                for item in task.history
            ],
        }
        return json.dumps(record, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _deserialize(raw: str) -> TaskRecord:
        record = json.loads(raw)
        scope_data = record["scope"]
        history = tuple(
            TaskTransitionRecord(
                task_id=item["task_id"],
                from_status=AssignmentStatus(item["from_status"]),
                to_status=AssignmentStatus(item["to_status"]),
                actor_id=item["actor_id"],
                occurred_at=item["occurred_at"],
                reason=item.get("reason", ""),
                approval_request_id=item.get("approval_request_id"),
            )
            for item in record.get("history", [])
        )
        return TaskRecord(
            task_id=record["task_id"],
            scope=Scope(
                scope_data["group_id"],
                company_id=scope_data.get("company_id"),
                business_id=scope_data.get("business_id"),
            ),
            title=record["title"],
            description=record.get("description", ""),
            created_by=record["created_by"],
            assignee_id=record.get("assignee_id"),
            status=AssignmentStatus(record["status"]),
            due_at=record.get("due_at"),
            approval_request_id=record.get("approval_request_id"),
            version=record["version"],
            created_at=record.get("created_at", ""),
            updated_at=record.get("updated_at", ""),
            history=history,
        )

    def create(self, task: TaskRecord) -> TaskRecord:
        if not isinstance(task, TaskRecord):
            raise TypeError("task must be a TaskRecord")
        if task.version != 1 or task.history:
            raise ValueError("New tasks must start at version 1 with empty history")
        try:
            self._connection.execute(
                """
                INSERT INTO group_task_records
                    (task_id, group_id, company_id, business_id, status, version, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task.task_id,
                    task.scope.group_id,
                    task.scope.company_id,
                    task.scope.business_id,
                    AssignmentStatus(task.status).value,
                    task.version,
                    self._serialize(task),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise TaskAlreadyExists(task.task_id) from exc
        return task

    def get_scope(self, task_id: str) -> Scope:
        """Return only the minimum scope metadata needed for pre-read authorization."""
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id is required")
        row = self._connection.execute(
            "SELECT group_id, company_id, business_id FROM group_task_records WHERE task_id = ?",
            (task_id,),
        ).fetchone()
        if row is None:
            raise TaskNotFound(task_id)
        return Scope(row[0], company_id=row[1], business_id=row[2])

    def get(self, task_id: str) -> TaskRecord:
        row = self._connection.execute(
            "SELECT record_json FROM group_task_records WHERE task_id = ?",
            (task_id,),
        ).fetchone()
        if row is None:
            raise TaskNotFound(task_id)
        return self._deserialize(row[0])

    def save(self, task: TaskRecord, *, expected_version: int) -> TaskRecord:
        if not isinstance(task, TaskRecord):
            raise TypeError("task must be a TaskRecord")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if task.version != expected_version + 1:
            raise ValueError("Updated task version must be exactly expected_version + 1")
        existing = self.get(task.task_id)
        if (
            existing.scope != task.scope
            or existing.created_by != task.created_by
        ):
            raise TaskScopeChangeRejected(
                "Task scope and creator are immutable after creation"
            )
        cursor = self._connection.execute(
            """
            UPDATE group_task_records
               SET status = ?, version = ?, record_json = ?
             WHERE task_id = ? AND version = ?
            """,
            (
                AssignmentStatus(task.status).value,
                task.version,
                self._serialize(task),
                task.task_id,
                expected_version,
            ),
        )
        if cursor.rowcount == 0:
            exists = self._connection.execute(
                "SELECT 1 FROM group_task_records WHERE task_id = ?",
                (task.task_id,),
            ).fetchone()
            if exists is None:
                raise TaskNotFound(task.task_id)
            raise TaskConcurrencyConflict(task.task_id)
        return task

    def list_for_scope(self, scope: Scope, *, limit: int = 100) -> tuple[TaskRecord, ...]:
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM group_task_records
             WHERE group_id = ? AND company_id IS ? AND business_id IS ?
             ORDER BY task_id
             LIMIT ?
            """,
            (scope.group_id, scope.company_id, scope.business_id, limit),
        ).fetchall()
        return tuple(self._deserialize(row[0]) for row in rows)
