"""Durable lifecycle ledger for routed model execution attempts."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import sqlite3
from typing import Protocol
from uuid import uuid4


class ModelInvocationReconciliationRequired(RuntimeError):
    """A prior attempt may have reached a provider and must not be replayed blindly."""


@dataclass(frozen=True, slots=True)
class ModelInvocationAttempt:
    attempt_id: str
    task_id: str
    task_idempotency_key: str
    provider_id: str
    model_id: str
    contract_version: str
    target_id: str
    correlation_id: str
    status: str
    provider_request_id: str | None
    failure_code: str | None
    created_at: datetime
    updated_at: datetime

    @property
    def reconciliation_state(self) -> str:
        if self.status in {"execution_started", "completed", "outcome_uncertain"}:
            return "required"
        return "not_required"


class ModelInvocationLedger(Protocol):
    def create_attempt(
        self, *, task_id: str, task_idempotency_key: str, provider_id: str,
        model_id: str, contract_version: str, target_id: str, correlation_id: str,
    ) -> ModelInvocationAttempt: ...
    def mark_execution_started(self, attempt_id: str) -> None: ...
    def mark_pre_execution_failure(self, attempt_id: str, *, failure_code: str) -> None: ...
    def mark_completed(self, attempt_id: str, *, provider_request_id: str | None) -> None: ...
    def mark_outcome_uncertain(
        self, attempt_id: str, *, failure_code: str, provider_request_id: str | None = None,
    ) -> None: ...
    def mark_cancelled_not_executed(
        self, attempt_id: str, *, failure_code: str, provider_request_id: str | None = None,
    ) -> None: ...


class SQLiteModelInvocationLedger:
    """Caller-managed SQLite ledger; each lifecycle transition commits atomically."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError("SQLiteModelInvocationLedger cannot initialize schema inside an active transaction")
        self.connection = connection
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_model_invocations (
                attempt_id TEXT PRIMARY KEY,
                task_id TEXT NOT NULL,
                task_idempotency_key TEXT NOT NULL,
                provider_id TEXT NOT NULL,
                model_id TEXT NOT NULL,
                contract_version TEXT NOT NULL,
                target_id TEXT NOT NULL,
                correlation_id TEXT NOT NULL,
                status TEXT NOT NULL,
                provider_request_id TEXT,
                failure_code TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        self.connection.execute(
            """CREATE INDEX IF NOT EXISTS idx_tia_model_invocations_task
               ON tia_model_invocations(task_id, task_idempotency_key, created_at)"""
        )
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_model_invocation_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                attempt_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                event_time TEXT NOT NULL,
                details_json TEXT NOT NULL,
                FOREIGN KEY(attempt_id) REFERENCES tia_model_invocations(attempt_id)
            )
            """
        )
        self.connection.commit()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="microseconds")

    @staticmethod
    def _record(row: sqlite3.Row | tuple) -> ModelInvocationAttempt:
        keys = (
            "attempt_id", "task_id", "task_idempotency_key", "provider_id",
            "model_id", "contract_version", "target_id", "correlation_id",
            "status", "provider_request_id", "failure_code", "created_at", "updated_at",
        )
        item = dict(zip(keys, row))
        return ModelInvocationAttempt(
            **{**item, "created_at": datetime.fromisoformat(item["created_at"]),
               "updated_at": datetime.fromisoformat(item["updated_at"])}
        )

    def _event(self, attempt_id: str, event_type: str, details: dict | None = None) -> None:
        self.connection.execute(
            """INSERT INTO tia_model_invocation_events
               (attempt_id, event_type, event_time, details_json) VALUES (?, ?, ?, ?)""",
            (attempt_id, event_type, self._now(), json.dumps(
                details or {}, sort_keys=True, separators=(",", ":"), allow_nan=False,
            )),
        )

    def create_attempt(
        self, *, task_id, task_idempotency_key, provider_id, model_id,
        contract_version, target_id, correlation_id,
    ) -> ModelInvocationAttempt:
        identity = (task_id, task_idempotency_key, provider_id, model_id, contract_version, target_id, correlation_id)
        if any(not isinstance(value, str) or not value.strip() for value in identity):
            raise ValueError("model invocation identity fields are required")
        if self.connection.in_transaction:
            raise RuntimeError("model attempt creation requires an independent SQLite transaction")
        try:
            self.connection.execute("BEGIN IMMEDIATE")
            previous = self.connection.execute(
                """SELECT status FROM tia_model_invocations
                   WHERE task_id = ? AND task_idempotency_key = ?""",
                (task_id, task_idempotency_key),
            ).fetchall()
            safe_to_retry = {"failed_before_execution", "cancelled_not_executed"}
            if any(row[0] not in safe_to_retry for row in previous):
                raise ModelInvocationReconciliationRequired(
                    "a prior model attempt may have reached the provider; reconciliation is required"
                )
            attempt_id, instant = str(uuid4()), self._now()
            self.connection.execute(
                """INSERT INTO tia_model_invocations
                   (attempt_id, task_id, task_idempotency_key, provider_id, model_id,
                    contract_version, target_id, correlation_id, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'created', ?, ?)""",
                (attempt_id, *identity, instant, instant),
            )
            self._event(attempt_id, "attempt_created")
            row = self.connection.execute(
                "SELECT * FROM tia_model_invocations WHERE attempt_id = ?", (attempt_id,),
            ).fetchone()
            if row is None:
                raise RuntimeError("created model attempt could not be read back")
            attempt = self._record(row)
            self.connection.commit()
            return attempt
        except BaseException:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise

    def _transition(
        self, attempt_id: str, *, expected: str, status: str, event_type: str,
        failure_code: str | None = None, provider_request_id: str | None = None,
    ) -> None:
        if failure_code is not None and (not isinstance(failure_code, str) or not failure_code.strip()):
            raise ValueError("failure_code must be non-empty when provided")
        if provider_request_id is not None and (
            not isinstance(provider_request_id, str) or not provider_request_id.strip()
        ):
            raise ValueError("provider_request_id must be non-empty when provided")
        instant = self._now()
        with self.connection:
            cursor = self.connection.execute(
                """UPDATE tia_model_invocations
                   SET status = ?, provider_request_id = COALESCE(?, provider_request_id),
                       failure_code = ?, updated_at = ?
                   WHERE attempt_id = ? AND status = ?""",
                (status, provider_request_id, failure_code, instant, attempt_id, expected),
            )
            if cursor.rowcount != 1:
                raise ModelInvocationReconciliationRequired(
                    "model invocation lifecycle transition could not be committed"
                )
            details = {}
            if failure_code is not None:
                details["failure_code"] = failure_code
            if provider_request_id is not None:
                details["provider_request_id"] = provider_request_id
            self._event(attempt_id, event_type, details)
            if status in {"execution_started", "completed", "outcome_uncertain"}:
                self._event(attempt_id, "reconciliation_required", {"state": "required"})

    def mark_execution_started(self, attempt_id: str) -> None:
        self._transition(attempt_id, expected="created", status="execution_started", event_type="execution_started")

    def mark_pre_execution_failure(self, attempt_id: str, *, failure_code: str) -> None:
        self._transition(
            attempt_id, expected="created", status="failed_before_execution",
            event_type="failed_before_execution", failure_code=failure_code,
        )

    def mark_completed(self, attempt_id: str, *, provider_request_id: str | None) -> None:
        self._transition(
            attempt_id, expected="execution_started", status="completed",
            event_type="completed", provider_request_id=provider_request_id,
        )

    def mark_outcome_uncertain(
        self, attempt_id: str, *, failure_code: str, provider_request_id: str | None = None,
    ) -> None:
        self._transition(
            attempt_id, expected="execution_started", status="outcome_uncertain",
            event_type="outcome_uncertain", failure_code=failure_code,
            provider_request_id=provider_request_id,
        )

    def mark_cancelled_not_executed(
        self, attempt_id: str, *, failure_code: str, provider_request_id: str | None = None,
    ) -> None:
        self._transition(
            attempt_id, expected="execution_started", status="cancelled_not_executed",
            event_type="cancelled_not_executed", failure_code=failure_code,
            provider_request_id=provider_request_id,
        )

    def get_attempt(self, attempt_id: str) -> ModelInvocationAttempt | None:
        row = self.connection.execute(
            "SELECT * FROM tia_model_invocations WHERE attempt_id = ?", (attempt_id,),
        ).fetchone()
        return None if row is None else self._record(row)

    def list_attempts(self, *, task_id: str, task_idempotency_key: str) -> tuple[ModelInvocationAttempt, ...]:
        rows = self.connection.execute(
            """SELECT * FROM tia_model_invocations
               WHERE task_id = ? AND task_idempotency_key = ? ORDER BY created_at, attempt_id""",
            (task_id, task_idempotency_key),
        ).fetchall()
        return tuple(self._record(row) for row in rows)

    def list_events(self, attempt_id: str) -> tuple[dict[str, object], ...]:
        rows = self.connection.execute(
            """SELECT event_type, event_time, details_json FROM tia_model_invocation_events
               WHERE attempt_id = ? ORDER BY event_id""",
            (attempt_id,),
        ).fetchall()
        return tuple({
            "event_type": row[0],
            "event_time": datetime.fromisoformat(row[1]),
            "details": json.loads(row[2]),
        } for row in rows)
