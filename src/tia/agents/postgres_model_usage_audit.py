"""PostgreSQL relay for the transactional TIA model-usage audit outbox.

Foundation append/confirmation is deliberately outside the source transaction.
The source ACK is written only after an immutable Foundation event is confirmed.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any

from group_foundation.models import Scope
from group_foundation.repository import AuditEvent
from .model_usage_audit import (
    ModelUsageActorResolver, ModelUsageAuditIdentityError, ModelUsageAuditRelayError,
    ModelUsageOutboxRecord, ModelUsageOutboxSnapshot, ModelUsageRelayBatchResult,
)


class PostgreSQLModelUsageAuditOutboxRelay:
    """Deliver PostgreSQL usage outbox records with append-or-confirm semantics."""

    _COLUMNS = (
        "outbox_id,reservation_id,event_type,event_time,group_id,company_id,business_id,"
        "provider_id,model_id,task_id,correlation_id,idempotency_key,actor_role_id,target_id,"
        "contract_version,lifecycle_status,failure_code,foundation_actor_id,worker_id,task_attempt_id"
    )

    _ACTIONS = {
        "reservation_created": "tia.model_usage.reservation_created",
        "released_before_invocation": "tia.model_usage.released_before_invocation",
        "invocation_counted": "tia.model_usage.invocation_counted",
        "invocation_outcome_uncertain": "tia.model_usage.invocation_outcome_uncertain",
    }

    _OUTCOMES = {
        "reservation_created": "RESERVED",
        "released_before_invocation": "RELEASED",
        "invocation_counted": "COUNTED",
        "invocation_outcome_uncertain": "OUTCOME_UNCERTAIN",
    }

    def __init__(self, connection: Any, repository: Any, actor_resolver: ModelUsageActorResolver) -> None:
        if not callable(getattr(connection, "cursor", None)) or not callable(getattr(connection, "transaction", None)):
            raise TypeError("a caller-managed psycopg connection is required")
        if repository is None or not callable(getattr(repository, "append_audit", None)):
            raise ValueError("a Foundation audit repository is required")
        if not callable(getattr(repository, "list_audit_events", None)):
            raise ValueError("Foundation repository must support audit event lookup for idempotent confirmation")
        if actor_resolver is None or not callable(getattr(actor_resolver, "resolve_actor_id", None)):
            raise ValueError("a trusted workload actor resolver is required")
        self.connection = connection
        self.repository = repository
        self.actor_resolver = actor_resolver

    @staticmethod
    def _record(row) -> ModelUsageOutboxRecord:
        return ModelUsageOutboxRecord(
            outbox_id=row[0], reservation_id=row[1], event_type=row[2], event_time=row[3],
            group_id=row[4], company_id=row[5], business_id=row[6], provider_id=row[7],
            model_id=row[8], task_id=row[9], correlation_id=row[10], idempotency_key=row[11],
            actor_role_id=row[12], target_id=row[13], contract_version=row[14],
            lifecycle_status=row[15], failure_code=row[16], foundation_actor_id=row[17],
            worker_id=row[18], task_attempt_id=row[19],
        )

    def pending(self, *, limit: int = 100) -> tuple[ModelUsageOutboxRecord, ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._COLUMNS} FROM tia_model_usage_audit_outbox "
                    "WHERE delivery_state='PENDING' ORDER BY event_time,outbox_id LIMIT %s",
                    (limit,),
                )
                rows = cur.fetchall()
        return tuple(self._record(row) for row in rows)

    @staticmethod
    def _scope_key(item: ModelUsageOutboxRecord) -> str:
        return f"business:{item.business_id}"

    @staticmethod
    def _reason(item: ModelUsageOutboxRecord) -> str:
        """Return the bounded, deterministic FND-079 reason representation.

        The allowlist is intentionally reference-only: no prompts, model outputs,
        token counts, costs, provider payload, exception text or details_json.
        """
        reason = {
            "schema": "tia.model_usage.audit.v1",
            "provider_id": item.provider_id,
            "model_id": item.model_id,
            "target_id": item.target_id,
            "contract_version": item.contract_version,
            "task_id": item.task_id,
            "reservation_id": item.reservation_id,
            "idempotency_key": item.idempotency_key,
            "actor_role_id": item.actor_role_id,
            "worker_id": item.worker_id or "",
            "task_attempt_id": item.task_attempt_id or "",
            "lifecycle_status": item.lifecycle_status,
        }
        if item.failure_code:
            reason["failure_code"] = item.failure_code
        return json.dumps(reason, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _same_event(existing: AuditEvent, expected: AuditEvent) -> bool:
        return all(getattr(existing, key) == getattr(expected, key) for key in (
            "event_id", "actor_id", "action", "resource_type", "resource_id",
            "scope_key", "outcome", "reason", "occurred_at", "correlation_id",
        ))

    def _confirm_existing(self, expected: AuditEvent) -> bool:
        events = self.repository.list_audit_events(
            resource_type=expected.resource_type, resource_id=expected.resource_id,
        )
        matches = [event for event in events if event.event_id == expected.event_id]
        if not matches:
            return False
        if len(matches) != 1 or not self._same_event(matches[0], expected):
            raise ModelUsageAuditRelayError("Foundation event ID exists with different immutable content")
        return True

    def snapshot(self) -> ModelUsageOutboxSnapshot:
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """SELECT
                        COUNT(*) FILTER (WHERE delivery_state='PENDING'),
                        COUNT(*) FILTER (WHERE delivery_state='DELIVERED'),
                        MIN(event_time) FILTER (WHERE delivery_state='PENDING')
                    FROM tia_model_usage_audit_outbox"""
                )
                pending, delivered, oldest = cur.fetchone()
        return ModelUsageOutboxSnapshot(
            pending_count=int(pending or 0), delivered_count=int(delivered or 0),
            oldest_pending_at=oldest,
        )

    def _freeze_actor(self, item: ModelUsageOutboxRecord) -> str:
        if item.foundation_actor_id:
            return item.foundation_actor_id
        scope = Scope(group_id=item.group_id, company_id=item.company_id, business_id=item.business_id)
        if item.worker_id is not None:
            resolve_worker = getattr(self.actor_resolver, "resolve_actor_id_for_worker", None)
            if not callable(resolve_worker) or not item.task_attempt_id:
                raise ModelUsageAuditIdentityError(
                    "worker-bound model usage requires an exact worker actor resolver and task attempt ID"
                )
            candidate = resolve_worker(
                worker_id=item.worker_id, actor_role_id=item.actor_role_id, scope=scope,
            )
        else:
            candidate = self.actor_resolver.resolve_actor_id(actor_role_id=item.actor_role_id, scope=scope)
        if not isinstance(candidate, str) or not candidate.strip():
            raise ModelUsageAuditIdentityError("trusted actor resolver returned no authenticated actor ID")
        # Freeze principal in its own committed source transaction before the external append.
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """SELECT foundation_actor_id FROM tia_model_usage_audit_outbox
                    WHERE outbox_id=%s FOR UPDATE""",
                    (item.outbox_id,),
                )
                row = cur.fetchone()
                if row is None:
                    raise ModelUsageAuditRelayError("model-usage outbox record does not exist")
                if row[0] is None:
                    cur.execute(
                        "UPDATE tia_model_usage_audit_outbox SET foundation_actor_id=%s "
                        "WHERE outbox_id=%s AND foundation_actor_id IS NULL",
                        (candidate, item.outbox_id),
                    )
                    actor_id = candidate
                else:
                    actor_id = row[0]
        return actor_id

    def relay_one(self, outbox_id: str) -> bool:
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._COLUMNS},delivery_state FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
                    (outbox_id,),
                )
                row = cur.fetchone()
        if row is None:
            raise ModelUsageAuditRelayError("model-usage outbox record does not exist")
        item = self._record(row[:20])
        if row[20] == "DELIVERED":
            return False
        action = self._ACTIONS.get(item.event_type)
        expected_outcome = self._OUTCOMES.get(item.event_type)
        if action is None or expected_outcome is None:
            raise ModelUsageAuditRelayError("unsupported model-usage audit event type")
        if item.lifecycle_status != expected_outcome:
            raise ModelUsageAuditRelayError("model-usage audit action/outcome pair is not approved")
        actor_id = self._freeze_actor(item)
        expected = AuditEvent(
            event_id=item.outbox_id, actor_id=actor_id,
            action=action,
            resource_type="tia_model_usage", resource_id=item.reservation_id,
            scope_key=self._scope_key(item), outcome=item.lifecycle_status,
            reason=self._reason(item), occurred_at=item.event_time.isoformat(),
            correlation_id=item.correlation_id,
        )
        if not self._confirm_existing(expected):
            try:
                foundation_transaction = getattr(self.repository, "transaction", None)
                if callable(foundation_transaction):
                    with foundation_transaction():
                        self.repository.append_audit(expected)
                else:
                    self.repository.append_audit(expected)
            except BaseException:
                # Append may have committed before transport/cancellation failure.
                # Only an exact immutable read-back is proof; absence is not proof.
                if not self._confirm_existing(expected):
                    raise
            if not self._confirm_existing(expected):
                raise ModelUsageAuditRelayError("Foundation append was not durably confirmed")
        # ACK after append-or-confirm. A lost COMMIT acknowledgement is retried by
        # confirming the deterministic Foundation event before another source ACK.
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """UPDATE tia_model_usage_audit_outbox
                    SET delivery_state='DELIVERED',delivered_at=%s,foundation_event_id=%s
                    WHERE outbox_id=%s AND delivery_state='PENDING'""",
                    (datetime.now(timezone.utc), item.outbox_id, item.outbox_id),
                )
                changed = cur.rowcount
                if changed != 1:
                    cur.execute(
                        "SELECT delivery_state,foundation_event_id FROM tia_model_usage_audit_outbox "
                        "WHERE outbox_id=%s",
                        (item.outbox_id,),
                    )
                    current = cur.fetchone()
                    if current is None or current[0] != "DELIVERED" or current[1] != item.outbox_id:
                        raise ModelUsageAuditRelayError("outbox acknowledgement compare-and-set failed")
        return changed == 1

    def relay_batch(self, *, limit: int = 100) -> ModelUsageRelayBatchResult:
        batch = self.pending(limit=limit)
        delivered = 0
        failed: list[str] = []
        for item in batch:
            try:
                if self.relay_one(item.outbox_id):
                    delivered += 1
            except Exception:
                failed.append(item.outbox_id)
        health = self.snapshot()
        return ModelUsageRelayBatchResult(
            attempted_count=len(batch), delivered_count=delivered,
            failed_outbox_ids=tuple(failed), pending_count=health.pending_count,
            oldest_pending_at=health.oldest_pending_at,
        )

    def relay_pending(self, *, limit: int = 100) -> int:
        delivered = 0
        for item in self.pending(limit=limit):
            if self.relay_one(item.outbox_id):
                delivered += 1
        return delivered
