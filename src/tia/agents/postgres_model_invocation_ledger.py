"""Caller-managed PostgreSQL adapter for routed model invocation lifecycle records."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any
from uuid import uuid4

from .model_invocation_ledger import (
    ModelInvocationAttempt,
    ModelInvocationReconciliationRequired,
)


class PostgreSQLModelInvocationLedger:
    """PostgreSQL implementation of ModelInvocationLedger.

    The connection is caller-owned. Each lifecycle operation uses one
    transaction, and attempt creation serializes the exact task/idempotency
    pair with a transaction-scoped advisory lock to prevent concurrent
    attempts from bypassing the prior-attempt reconciliation rule.
    """

    _SAFE_TO_RETRY = frozenset({"failed_before_execution", "cancelled_not_executed"})
    _RECONCILIATION_STATUSES = frozenset({
        "execution_started", "completed", "outcome_uncertain",
    })

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        if not callable(getattr(connection, "transaction", None)):
            raise TypeError("A psycopg transaction-capable connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    def _record(row) -> ModelInvocationAttempt:
        return ModelInvocationAttempt(
            attempt_id=row[0], task_id=row[1], task_idempotency_key=row[2],
            provider_id=row[3], model_id=row[4], contract_version=row[5],
            target_id=row[6], correlation_id=row[7], status=row[8],
            provider_request_id=row[9], failure_code=row[10],
            created_at=row[11], updated_at=row[12],
        )

    def _event(self, attempt_id: str, event_type: str, details: dict | None = None) -> None:
        with self._connection.cursor() as cur:
            cur.execute(
                """INSERT INTO tia_model_invocation_events
                   (attempt_id,event_type,event_time,details_json)
                   VALUES (%s,%s,%s,%s::jsonb)""",
                (attempt_id, event_type, self._now(),
                 json.dumps(details or {}, sort_keys=True, separators=(",", ":"), allow_nan=False)),
            )

    def create_attempt(
        self, *, task_id: str, task_idempotency_key: str, provider_id: str,
        model_id: str, contract_version: str, target_id: str, correlation_id: str,
    ) -> ModelInvocationAttempt:
        identity = (
            task_id, task_idempotency_key, provider_id, model_id,
            contract_version, target_id, correlation_id,
        )
        if any(not isinstance(value, str) or not value.strip() for value in identity):
            raise ValueError("model invocation identity fields are required")
        attempt_id = str(uuid4())
        instant = self._now()
        # PostgreSQL has no row to lock when this task/key has never been seen.
        # The advisory lock serializes first-attempt races without a global table lock.
        lock_key = f"{len(task_id)}:{task_id}{len(task_idempotency_key)}:{task_idempotency_key}"
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                    (lock_key,),
                )
                cur.execute(
                    """SELECT status FROM tia_model_invocations
                       WHERE task_id=%s AND task_idempotency_key=%s
                       ORDER BY created_at,attempt_id FOR UPDATE""",
                    (task_id, task_idempotency_key),
                )
                previous = tuple(row[0] for row in cur.fetchall())
                if any(status not in self._SAFE_TO_RETRY for status in previous):
                    raise ModelInvocationReconciliationRequired(
                        "a prior model attempt may have reached the provider; reconciliation is required"
                    )
                cur.execute(
                    """INSERT INTO tia_model_invocations
                       (attempt_id,task_id,task_idempotency_key,provider_id,model_id,
                        contract_version,target_id,correlation_id,status,created_at,updated_at)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'created',%s,%s)
                       RETURNING attempt_id,task_id,task_idempotency_key,provider_id,
                                 model_id,contract_version,target_id,correlation_id,status,
                                 provider_request_id,failure_code,created_at,updated_at""",
                    (attempt_id, *identity, instant, instant),
                )
                row = cur.fetchone()
            if row is None:
                raise RuntimeError("created model attempt could not be read back")
            attempt = self._record(row)
            self._event(attempt_id, "attempt_created")
            return attempt

    def _transition(
        self, attempt_id: str, *, expected: str, status: str, event_type: str,
        failure_code: str | None = None, provider_request_id: str | None = None,
    ) -> None:
        if failure_code is not None and (
            not isinstance(failure_code, str) or not failure_code.strip()
        ):
            raise ValueError("failure_code must be non-empty when provided")
        if provider_request_id is not None and (
            not isinstance(provider_request_id, str) or not provider_request_id.strip()
        ):
            raise ValueError("provider_request_id must be non-empty when provided")
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """UPDATE tia_model_invocations
                       SET status=%s,provider_request_id=COALESCE(%s,provider_request_id),
                           failure_code=%s,updated_at=%s
                       WHERE attempt_id=%s AND status=%s
                       RETURNING attempt_id""",
                    (status, provider_request_id, failure_code, self._now(), attempt_id, expected),
                )
                if cur.fetchone() is None:
                    raise ModelInvocationReconciliationRequired(
                        "model invocation lifecycle transition could not be committed"
                    )
            details = {}
            if failure_code is not None:
                details["failure_code"] = failure_code
            if provider_request_id is not None:
                details["provider_request_id"] = provider_request_id
            self._event(attempt_id, event_type, details)
            if status in self._RECONCILIATION_STATUSES:
                self._event(attempt_id, "reconciliation_required", {"state": "required"})

    def mark_execution_started(self, attempt_id: str) -> None:
        self._transition(
            attempt_id, expected="created", status="execution_started",
            event_type="execution_started",
        )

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
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT attempt_id,task_id,task_idempotency_key,provider_id,model_id,
                          contract_version,target_id,correlation_id,status,provider_request_id,
                          failure_code,created_at,updated_at
                   FROM tia_model_invocations WHERE attempt_id=%s""",
                (attempt_id,),
            )
            row = cur.fetchone()
        return None if row is None else self._record(row)

    def list_attempts(
        self, *, task_id: str, task_idempotency_key: str,
    ) -> tuple[ModelInvocationAttempt, ...]:
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT attempt_id,task_id,task_idempotency_key,provider_id,model_id,
                          contract_version,target_id,correlation_id,status,provider_request_id,
                          failure_code,created_at,updated_at
                   FROM tia_model_invocations
                   WHERE task_id=%s AND task_idempotency_key=%s
                   ORDER BY created_at,attempt_id""",
                (task_id, task_idempotency_key),
            )
            rows = cur.fetchall()
        return tuple(self._record(row) for row in rows)

    def list_events(self, attempt_id: str) -> tuple[dict[str, object], ...]:
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT event_type,event_time,details_json
                   FROM tia_model_invocation_events
                   WHERE attempt_id=%s ORDER BY event_id""",
                (attempt_id,),
            )
            rows = cur.fetchall()
        return tuple({
            "event_type": row[0],
            "event_time": row[1],
            "details": row[2] if isinstance(row[2], dict) else json.loads(row[2]),
        } for row in rows)
