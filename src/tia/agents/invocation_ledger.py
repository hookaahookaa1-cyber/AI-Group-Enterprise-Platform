"""Durable idempotency ledger for governed TIA tool invocations.

SQLite is a deterministic reference adapter. Production composition must inject
an approved durable store; this module does not select production persistence.
"""
from __future__ import annotations

import json
import sqlite3
from enum import StrEnum
from typing import Protocol, TYPE_CHECKING

from group_foundation.models import Scope

if TYPE_CHECKING:
    from .postgres_tool_audit_outbox import TIAAuditIntent
    from .task_store import AgentTaskStore
    from .tool_broker import ToolCallResult


class ToolIdempotencyConflict(RuntimeError):
    """An invocation key was reused for a different scope, contract or payload."""


class ToolReconciliationRequired(RuntimeError):
    """A previous attempt is incomplete or its outcome must be reconciled."""


class ToolInvocationLeaseFenceRejected(RuntimeError):
    """The task lease was stale or could not be checked in the invocation transaction."""


class UnknownTransitionResult(StrEnum):
    """Proof returned by the exact invocation UNKNOWN-state transition."""

    TRANSITIONED = "transitioned"
    ALREADY_UNKNOWN = "already_unknown"


class ToolInvocationLedger(Protocol):
    def claim(
        self, *, task_id: str, scope: Scope, tool_ref: str,
        idempotency_key: str, payload_digest: str, allow_completed_replay: bool,
        audit_intent: TIAAuditIntent | None = None,
        replay_audit_intent: TIAAuditIntent | None = None,
    ) -> ToolCallResult | None: ...
    def claim_fenced(
        self, *, task_id: str, scope: Scope, tool_ref: str,
        idempotency_key: str, payload_digest: str, allow_completed_replay: bool,
        lease_validator: AgentTaskStore, fencing_generation: int, worker_id: str, attempt_id: str,
        audit_intent: TIAAuditIntent | None = None,
        replay_audit_intent: TIAAuditIntent | None = None,
    ) -> ToolCallResult | None:
        """Atomically validate a governed task lease and claim its effect record."""
        ...
    def complete(
        self, *, task_id: str, tool_ref: str, idempotency_key: str,
        result: ToolCallResult, audit_intent: TIAAuditIntent | None = None,
    ) -> None: ...
    def mark_unknown(
        self, *, task_id: str, tool_ref: str, idempotency_key: str,
        audit_intent: TIAAuditIntent | None = None,
    ) -> UnknownTransitionResult: ...
    def mark_not_executed(
        self, *, task_id: str, tool_ref: str, idempotency_key: str,
        audit_intent: TIAAuditIntent | None = None,
    ) -> None: ...
    def release_unstarted(self, *, task_id: str, tool_ref: str, idempotency_key: str) -> None: ...


class SQLiteTIAToolInvocationLedger:
    """Caller-managed SQLite reference ledger with atomic claim semantics."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self.connection = connection
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_tool_invocations (
                task_id TEXT NOT NULL,
                tool_ref TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NULL,
                payload_digest TEXT NOT NULL,
                status TEXT NOT NULL,
                result_json TEXT NULL,
                PRIMARY KEY (task_id, tool_ref, idempotency_key)
            )
            """
        )

    @staticmethod
    def _serialize(result: ToolCallResult) -> str:
        return json.dumps({
            "tool_id": result.tool_id,
            "output_contract": result.output_contract,
            "payload": dict(result.payload),
            "evidence_ids": list(result.evidence_ids),
            "warnings": list(result.warnings),
        }, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> ToolCallResult:
        from .tool_broker import ToolCallResult
        item = json.loads(raw)
        return ToolCallResult(
            tool_id=item["tool_id"],
            output_contract=item["output_contract"],
            payload=item["payload"],
            evidence_ids=tuple(item["evidence_ids"]),
            warnings=tuple(item["warnings"]),
        )

    def _claim_in_transaction(
        self, *, task_id, scope, tool_ref, idempotency_key, payload_digest,
        allow_completed_replay,
    ):
        inserted = self.connection.execute(
            """INSERT OR IGNORE INTO tia_tool_invocations
               (task_id, tool_ref, idempotency_key, group_id, company_id,
                business_id, payload_digest, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'started')""",
            (task_id, tool_ref, idempotency_key, scope.group_id,
             scope.company_id, scope.business_id, payload_digest),
        ).rowcount
        if inserted == 1:
            return None
        row = self.connection.execute(
            """SELECT group_id, company_id, business_id, payload_digest,
                      status, result_json
               FROM tia_tool_invocations
               WHERE task_id = ? AND tool_ref = ? AND idempotency_key = ?""",
            (task_id, tool_ref, idempotency_key),
        ).fetchone()
        if row is None:
            raise ToolReconciliationRequired("Invocation claim could not be read back")
        stored_scope = Scope(row[0], company_id=row[1], business_id=row[2])
        if stored_scope != scope or row[3] != payload_digest:
            raise ToolIdempotencyConflict(
                "Idempotency key is bound to another scope, contract or payload"
            )
        if row[4] == "completed" and row[5] and allow_completed_replay:
            return self._deserialize(row[5])
        raise ToolReconciliationRequired(
            "A prior invocation exists and cannot be replayed without reconciliation"
        )

    def claim(
        self, *, task_id, scope, tool_ref, idempotency_key, payload_digest,
        allow_completed_replay, audit_intent=None, replay_audit_intent=None,
    ):
        if audit_intent is not None or replay_audit_intent is not None:
            raise NotImplementedError("SQLite reference ledger does not persist typed Foundation audit intents")
        with self.connection:
            return self._claim_in_transaction(
                task_id=task_id, scope=scope, tool_ref=tool_ref,
                idempotency_key=idempotency_key, payload_digest=payload_digest,
                allow_completed_replay=allow_completed_replay,
            )

    def claim_fenced(
        self, *, task_id, scope, tool_ref, idempotency_key, payload_digest,
        allow_completed_replay, lease_validator, fencing_generation, worker_id, attempt_id,
        audit_intent=None, replay_audit_intent=None,
    ):
        if audit_intent is not None or replay_audit_intent is not None:
            raise NotImplementedError("SQLite reference ledger does not persist typed Foundation audit intents")
        """Atomically validate a task lease and claim the sole effect record.

        The task store and invocation ledger must share this exact SQLite
        connection. The lock covers the lease read and invocation claim only;
        downstream adapter execution remains outside the transaction.
        """
        validator_connection = getattr(lease_validator, "connection", None)
        if validator_connection is None:
            validator_connection = getattr(lease_validator, "db", None)
        if validator_connection is not self.connection:
            raise ToolInvocationLeaseFenceRejected(
                "Fenced invocation claim requires the task store and invocation ledger to share one connection"
            )
        if self.connection.in_transaction:
            raise ToolInvocationLeaseFenceRejected(
                "Fenced invocation claim cannot join an unrelated active transaction"
            )
        try:
            self.connection.execute("BEGIN IMMEDIATE")
            if not callable(getattr(lease_validator, "is_attempt_current", None)):
                raise ToolInvocationLeaseFenceRejected(
                    "Fenced invocation claim requires exact worker/attempt lease validation"
                )
            if not lease_validator.is_attempt_current(
                task_id, worker_id, attempt_id, fencing_generation,
            ):
                raise ToolInvocationLeaseFenceRejected(
                    "Task worker/attempt lease is stale before the invocation claim was committed"
                )
            cached = self._claim_in_transaction(
                task_id=task_id, scope=scope, tool_ref=tool_ref,
                idempotency_key=idempotency_key, payload_digest=payload_digest,
                allow_completed_replay=allow_completed_replay,
            )
            self.connection.commit()
            return cached
        except Exception:
            self.connection.rollback()
            raise

    def complete(self, *, task_id, tool_ref, idempotency_key, result, audit_intent=None):
        if audit_intent is not None:
            raise NotImplementedError("SQLite reference ledger does not persist typed Foundation audit intents")
        with self.connection:
            cursor = self.connection.execute(
                """UPDATE tia_tool_invocations
                   SET status = 'completed', result_json = ?
                   WHERE task_id = ? AND tool_ref = ? AND idempotency_key = ?
                     AND status = 'started'""",
                (self._serialize(result), task_id, tool_ref, idempotency_key),
            )
            if cursor.rowcount != 1:
                raise ToolReconciliationRequired("Invocation result could not be committed")

    def mark_unknown(
        self, *, task_id, tool_ref, idempotency_key, audit_intent=None,
    ) -> UnknownTransitionResult:
        if audit_intent is not None:
            raise NotImplementedError("SQLite reference ledger does not persist typed Foundation audit intents")
        """Prove this exact invocation entered UNKNOWN, without repeating effects.

        A zero-row update is accepted only when exact-key read-back proves the
        same invocation is already outcome_unknown. If transaction acknowledgement
        is lost, read back after the transaction context exits; an UNKNOWN row
        proves state but does not authorize repeating downstream effects.
        """
        try:
            with self.connection:
                cursor = self.connection.execute(
                    """UPDATE tia_tool_invocations SET status = 'outcome_unknown'
                       WHERE task_id = ? AND tool_ref = ? AND idempotency_key = ?
                         AND status = 'started'""",
                    (task_id, tool_ref, idempotency_key),
                )
                if cursor.rowcount == 1:
                    return UnknownTransitionResult.TRANSITIONED
                if cursor.rowcount != 0:
                    raise ToolReconciliationRequired(
                        "Invocation UNKNOWN transition affected an unexpected number of rows"
                    )
                row = self.connection.execute(
                    """SELECT status FROM tia_tool_invocations
                       WHERE task_id = ? AND tool_ref = ? AND idempotency_key = ?""",
                    (task_id, tool_ref, idempotency_key),
                ).fetchone()
                if row is None:
                    raise ToolReconciliationRequired(
                        "Exact invocation record is missing; UNKNOWN transition is unproven"
                    )
                if row[0] == "outcome_unknown":
                    return UnknownTransitionResult.ALREADY_UNKNOWN
                raise ToolReconciliationRequired(
                    "Exact invocation record has a conflicting state; UNKNOWN transition is unproven"
                )
        except Exception as transition_error:
            # A context-manager/commit error can be reported after the database
            # committed. Resolve only through an exact primary-key read-back.
            try:
                row = self.connection.execute(
                    """SELECT status FROM tia_tool_invocations
                       WHERE task_id = ? AND tool_ref = ? AND idempotency_key = ?""",
                    (task_id, tool_ref, idempotency_key),
                ).fetchone()
            except Exception:
                raise ToolReconciliationRequired(
                    "UNKNOWN transition acknowledgement failed and exact read-back is unavailable"
                ) from transition_error
            if row is not None and row[0] == "outcome_unknown":
                return UnknownTransitionResult.ALREADY_UNKNOWN
            raise

    def mark_not_executed(self, *, task_id, tool_ref, idempotency_key, audit_intent=None):
        if audit_intent is not None:
            raise NotImplementedError("SQLite reference ledger does not persist typed Foundation audit intents")
        with self.connection:
            cursor=self.connection.execute(
                """UPDATE tia_tool_invocations SET status='not_executed_before_provider'
                   WHERE task_id=? AND tool_ref=? AND idempotency_key=? AND status='started'""",
                (task_id,tool_ref,idempotency_key))
            if cursor.rowcount != 1: raise ToolReconciliationRequired("Pre-invocation non-execution state could not be committed")

    def release_unstarted(self, *, task_id, tool_ref, idempotency_key):
        with self.connection:
            self.connection.execute(
                """DELETE FROM tia_tool_invocations
                   WHERE task_id = ? AND tool_ref = ? AND idempotency_key = ?
                     AND status = 'started'""",
                (task_id, tool_ref, idempotency_key),
            )
