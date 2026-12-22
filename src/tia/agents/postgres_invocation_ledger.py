"""Caller-managed PostgreSQL adapter for governed TIA tool invocations.

The adapter owns no connection and never opens/closes it. Each state transition
uses a transaction on the supplied psycopg connection. Fenced claims require
the task-store validator to expose the exact same connection object.
"""
from __future__ import annotations

import json
from typing import Any

from group_foundation.models import Scope

from .postgres_tool_audit_outbox import PostgreSQLTIAToolAuditOutbox, TIAAuditIntent

from .invocation_ledger import (
    ToolIdempotencyConflict,
    ToolInvocationLeaseFenceRejected,
    ToolReconciliationRequired,
    UnknownTransitionResult,
)


class PostgreSQLTIAToolInvocationLedger:
    """PostgreSQL implementation of the TIA ToolInvocationLedger contract."""

    def __init__(
        self, connection: Any, *, audit_outbox: PostgreSQLTIAToolAuditOutbox | None = None,
    ) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        if not callable(getattr(connection, "transaction", None)):
            raise TypeError("A psycopg transaction-capable connection is required")
        if audit_outbox is not None and audit_outbox.connection is not connection:
            raise ValueError("Tool invocation ledger and TIA audit outbox must share the exact connection object")
        self._connection = connection
        self._audit_outbox = audit_outbox

    @property
    def connection(self):
        return self._connection

    @property
    def audit_outbox(self):
        return self._audit_outbox

    def _persist_audit_intent_in_current_transaction(
        self, intent: TIAAuditIntent | None,
    ) -> None:
        if intent is None:
            return
        if self._audit_outbox is None:
            raise ToolReconciliationRequired(
                "Typed source intent was supplied without the PostgreSQL TIA audit outbox"
            )
        try:
            self._audit_outbox.persist_intent_in_current_transaction(intent)
        except Exception as exc:
            raise ToolReconciliationRequired(
                "Invocation transition and typed source intent could not be committed together"
            ) from exc

    def _assert_audit_intent_in_current_transaction(
        self, intent: TIAAuditIntent | None,
    ) -> None:
        if intent is None:
            return
        if self._audit_outbox is None:
            raise ToolReconciliationRequired(
                "Typed source intent cannot be verified without the PostgreSQL TIA audit outbox"
            )
        try:
            self._audit_outbox.assert_intent_in_current_transaction(intent)
        except Exception as exc:
            raise ToolReconciliationRequired(
                "Exact invocation state exists without its matching typed source intent"
            ) from exc

    def _audit_intent_exactly_persisted(self, intent: TIAAuditIntent | None) -> bool:
        if intent is None:
            return True
        if self._audit_outbox is None:
            return False
        try:
            if self._connection.info.transaction_status != 0:
                self._audit_outbox.assert_intent_in_current_transaction(intent)
                return True
            record = self._audit_outbox.get_by_transition_key(intent.transition_key)
        except Exception:
            return False
        return self._audit_outbox.intent_matches_record(intent, record)

    @staticmethod
    def _serialize(result) -> dict[str, Any]:
        return {
            "tool_id": result.tool_id,
            "output_contract": result.output_contract,
            "payload": dict(result.payload),
            "evidence_ids": list(result.evidence_ids),
            "warnings": list(result.warnings),
        }

    @staticmethod
    def _deserialize(raw):
        from .tool_broker import ToolCallResult
        item = raw if isinstance(raw, dict) else json.loads(raw)
        return ToolCallResult(
            tool_id=item["tool_id"],
            output_contract=item["output_contract"],
            payload=item["payload"],
            evidence_ids=tuple(item["evidence_ids"]),
            warnings=tuple(item["warnings"]),
        )

    def _claim_in_transaction(
        self, *, task_id, scope, tool_ref, idempotency_key,
        payload_digest, allow_completed_replay,
    ):
        with self._connection.cursor() as cur:
            cur.execute(
                """INSERT INTO tia_tool_invocations
                   (task_id, tool_ref, idempotency_key, group_id, company_id,
                    business_id, payload_digest, status, result_json)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, 'started', NULL)
                   ON CONFLICT (task_id, tool_ref, idempotency_key) DO NOTHING
                   RETURNING task_id""",
                (task_id, tool_ref, idempotency_key, scope.group_id,
                 scope.company_id, scope.business_id, payload_digest),
            )
            inserted = cur.fetchone()
            if inserted is not None:
                return None
            cur.execute(
                """SELECT group_id, company_id, business_id, payload_digest,
                          status, result_json
                   FROM tia_tool_invocations
                   WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s
                   FOR UPDATE""",
                (task_id, tool_ref, idempotency_key),
            )
            row = cur.fetchone()
        if row is None:
            raise ToolReconciliationRequired("Invocation claim could not be read back")
        stored_scope = Scope(row[0], company_id=row[1], business_id=row[2])
        if stored_scope != scope or row[3] != payload_digest:
            raise ToolIdempotencyConflict(
                "Idempotency key is bound to another scope, contract or payload"
            )
        if row[4] == "completed" and row[5] is not None and allow_completed_replay:
            return self._deserialize(row[5])
        raise ToolReconciliationRequired(
            "A prior invocation exists and cannot be replayed without reconciliation"
        )

    def claim(
        self, *, task_id, scope, tool_ref, idempotency_key, payload_digest,
        allow_completed_replay, audit_intent: TIAAuditIntent | None = None,
        replay_audit_intent: TIAAuditIntent | None = None,
    ):
        with self._connection.transaction():
            cached = self._claim_in_transaction(
                task_id=task_id, scope=scope, tool_ref=tool_ref,
                idempotency_key=idempotency_key, payload_digest=payload_digest,
                allow_completed_replay=allow_completed_replay,
            )
            self._persist_audit_intent_in_current_transaction(
                replay_audit_intent if cached is not None else audit_intent,
            )
            return cached

    def claim_fenced(
        self, *, task_id, scope, tool_ref, idempotency_key, payload_digest,
        allow_completed_replay, lease_validator, fencing_generation,
        worker_id, attempt_id, audit_intent: TIAAuditIntent | None = None,
        replay_audit_intent: TIAAuditIntent | None = None,
    ):
        validator_connection = getattr(lease_validator, "connection", None)
        if validator_connection is not self._connection:
            raise ToolInvocationLeaseFenceRejected(
                "Fenced PostgreSQL claim requires task store and invocation ledger to share the exact connection"
            )
        if getattr(getattr(self._connection, "info", None), "transaction_status", None) is not None:
            from psycopg.pq import TransactionStatus
            if self._connection.info.transaction_status != TransactionStatus.IDLE:
                raise ToolInvocationLeaseFenceRejected(
                    "Fenced invocation claim cannot join an unrelated active transaction"
                )
        if not callable(getattr(lease_validator, "is_attempt_current", None)):
            raise ToolInvocationLeaseFenceRejected(
                "Fenced invocation claim requires exact worker/attempt lease validation"
            )
        with self._connection.transaction():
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
            self._persist_audit_intent_in_current_transaction(
                replay_audit_intent if cached is not None else audit_intent,
            )
            return cached

    def complete(
        self, *, task_id, tool_ref, idempotency_key, result,
        audit_intent: TIAAuditIntent | None = None,
    ):
        serialized = self._serialize(result)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """UPDATE tia_tool_invocations
                       SET status='completed', result_json=%s::jsonb
                       WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s
                         AND status='started'""",
                    (json.dumps(serialized, ensure_ascii=False, allow_nan=False),
                     task_id, tool_ref, idempotency_key),
                )
                if cur.rowcount != 1:
                    raise ToolReconciliationRequired(
                        "Invocation result could not be committed"
                    )
            self._persist_audit_intent_in_current_transaction(audit_intent)

    def mark_unknown(
        self, *, task_id, tool_ref, idempotency_key,
        audit_intent: TIAAuditIntent | None = None,
    ):
        try:
            with self._connection.transaction():
                with self._connection.cursor() as cur:
                    cur.execute(
                        """UPDATE tia_tool_invocations SET status='outcome_unknown'
                           WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s
                             AND status='started'""",
                        (task_id, tool_ref, idempotency_key),
                    )
                    if cur.rowcount == 1:
                        self._persist_audit_intent_in_current_transaction(audit_intent)
                        return UnknownTransitionResult.TRANSITIONED
                    if cur.rowcount != 0:
                        raise ToolReconciliationRequired(
                            "Invocation UNKNOWN transition affected an unexpected number of rows"
                        )
                    cur.execute(
                        """SELECT status FROM tia_tool_invocations
                           WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s""",
                        (task_id, tool_ref, idempotency_key),
                    )
                    row = cur.fetchone()
                    if row is not None and row[0] == "outcome_unknown":
                        self._assert_audit_intent_in_current_transaction(audit_intent)
                        return UnknownTransitionResult.ALREADY_UNKNOWN
                    raise ToolReconciliationRequired(
                        "Exact invocation record is missing or has a conflicting state"
                    )
        except ToolReconciliationRequired:
            raise
        except Exception as transition_error:
            try:
                with self._connection.cursor() as cur:
                    cur.execute(
                        """SELECT status FROM tia_tool_invocations
                           WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s""",
                        (task_id, tool_ref, idempotency_key),
                    )
                    row = cur.fetchone()
            except Exception as read_error:
                raise ToolReconciliationRequired(
                    "UNKNOWN transition acknowledgement failed and exact read-back is unavailable"
                ) from read_error
            if row is not None and row[0] == "outcome_unknown":
                if self._audit_intent_exactly_persisted(audit_intent):
                    return UnknownTransitionResult.ALREADY_UNKNOWN
                raise ToolReconciliationRequired(
                    "UNKNOWN invocation state was not accompanied by its exact typed source intent"
                ) from transition_error
            raise ToolReconciliationRequired(
                "UNKNOWN transition was not proven by exact-key read-back"
            ) from transition_error

    def mark_not_executed(
        self, *, task_id, tool_ref, idempotency_key,
        audit_intent: TIAAuditIntent | None = None,
    ):
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """UPDATE tia_tool_invocations
                       SET status='not_executed_before_provider'
                       WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s
                         AND status='started'""",
                    (task_id, tool_ref, idempotency_key),
                )
                if cur.rowcount != 1:
                    raise ToolReconciliationRequired(
                        "Pre-invocation non-execution state could not be committed"
                    )
            self._persist_audit_intent_in_current_transaction(audit_intent)

    def release_unstarted(self, *, task_id, tool_ref, idempotency_key):
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """DELETE FROM tia_tool_invocations
                       WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s
                         AND status='started'""",
                    (task_id, tool_ref, idempotency_key),
                )
