"""Durable metadata-only audit sink for Group Tool Broker calls."""
from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

from group_foundation.models import Scope


_ALLOWED_OUTCOMES = frozenset({
    "started", "completed", "idempotent_replay", "failed", "outcome_unknown",
})


class SQLiteGroupToolAuditSink:
    """Append-only SQLite reference audit sink; stores no tool payload or secret."""

    def __init__(self, connection: sqlite3.Connection, *, clock=None) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self.connection = connection
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS group_tool_audit_events (
                event_id TEXT PRIMARY KEY,
                principal_id TEXT NOT NULL,
                employee_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                correlation_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT,
                tool_ref TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                outcome TEXT NOT NULL CHECK(outcome IN (
                    'started', 'completed', 'idempotent_replay', 'failed', 'outcome_unknown'
                )),
                approval_ref TEXT,
                occurred_at TEXT NOT NULL
            )
        """)
        self.connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_group_tool_audit_task_time "
            "ON group_tool_audit_events(task_id, occurred_at, event_id)"
        )
        self.connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_group_tool_audit_scope_time "
            "ON group_tool_audit_events(group_id, company_id, business_id, occurred_at)"
        )
        self.connection.commit()

    @staticmethod
    def _required_text(name: str, value: object, *, limit: int = 256) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise ValueError(f"{name} must be non-empty text of at most {limit} characters")
        return value

    async def record_attempt(
        self, *, principal_id: str, employee_id: str, task_id: str,
        correlation_id: str, scope: Scope, tool_ref: str,
        idempotency_key: str, payload_digest: str, outcome: str,
        approval_ref: str | None,
    ) -> None:
        values = {
            "principal_id": self._required_text("principal_id", principal_id),
            "employee_id": self._required_text("employee_id", employee_id),
            "task_id": self._required_text("task_id", task_id),
            "correlation_id": self._required_text("correlation_id", correlation_id),
            "tool_ref": self._required_text("tool_ref", tool_ref),
            "idempotency_key": self._required_text("idempotency_key", idempotency_key),
        }
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if not isinstance(payload_digest, str) or re.fullmatch(r"[a-f0-9]{64}", payload_digest) is None:
            raise ValueError("payload_digest must be a lowercase SHA-256 hex digest")
        if outcome not in _ALLOWED_OUTCOMES:
            raise ValueError("outcome is not a supported Group Tool audit outcome")
        if approval_ref is not None:
            approval_ref = self._required_text("approval_ref", approval_ref)
        occurred_at = self.clock()
        if not isinstance(occurred_at, datetime) or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
            raise ValueError("audit clock must return a timezone-aware datetime")
        event_id = uuid4().hex
        with self.connection:
            self.connection.execute("""
                INSERT INTO group_tool_audit_events (
                    event_id, principal_id, employee_id, task_id, correlation_id,
                    group_id, company_id, business_id, tool_ref, idempotency_key,
                    payload_digest, outcome, approval_ref, occurred_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                event_id, values["principal_id"], values["employee_id"],
                values["task_id"], values["correlation_id"], scope.group_id,
                scope.company_id, scope.business_id, values["tool_ref"],
                values["idempotency_key"], payload_digest, outcome, approval_ref,
                occurred_at.astimezone(timezone.utc).isoformat(timespec="microseconds"),
            ))
