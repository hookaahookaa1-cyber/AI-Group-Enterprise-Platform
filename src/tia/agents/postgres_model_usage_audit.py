"""Legacy PostgreSQL list/append model-usage audit relay retained for tests only.

Runtime composition uses postgres_model_usage_typed_audit.py. This adapter is
not a production path because filtered legacy reads do not prove exact completeness.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any

from group_foundation.models import Scope
from group_foundation.repository import (
    AuditAppendStatus, AuditEvent, AuditEventLookupStatus,
    audit_event_content_sha256,
)
from .model_usage_audit import (
    ModelUsageActorResolver, ModelUsageAuditIdentityError, ModelUsageAuditRelayError,
    ModelUsageOutboxRecord, ModelUsageOutboxSnapshot, ModelUsageRelayBatchResult,
)


class LegacyPostgreSQLModelUsageAuditOutboxRelay:
    """Legacy list/append reference retained for compatibility tests; not runtime-wired."""

    _FOUNDATION_ONLY_EVENT_TYPES = frozenset({"reservation_created", "released_before_invocation"})
    _WITNESS_REQUIRED_EVENT_TYPES = frozenset({"invocation_counted", "invocation_outcome_uncertain"})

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

    _LOOKUP_RESULT_CODES = {
        "EXACT_MATCH", "PRIMARY_UNIQUE_INDEX_NOT_FOUND", "UNIQUE_INDEX_NOT_FOUND",
        "REFERENCE_NOT_FOUND_COMPLETE", "CALLER_TRANSACTION_ACTIVE",
        "READ_REPLICA_NOT_AUTHORITATIVE", "LOOKUP_UNAVAILABLE",
        "EVENT_ID_CONTENT_CONFLICT", "INVALID_LOOKUP_REQUEST",
    }
    _APPEND_RESULT_CODES = {
        "COMMITTED_INSERTED", "ALREADY_COMMITTED", "PREWRITE_VALIDATION_REJECTED",
        "CALLER_TRANSACTION_ACTIVE", "EVENT_ID_CONTENT_CONFLICT",
        "COMMIT_OUTCOME_UNKNOWN", "LOOKUP_UNAVAILABLE",
        "NOT_AUTHORITATIVE_PRIMARY", "ACK_LOSS_CONFIRMED",
    }

    def __init__(self, connection: Any, repository: Any, actor_resolver: ModelUsageActorResolver) -> None:
        if not callable(getattr(connection, "cursor", None)) or not callable(getattr(connection, "transaction", None)):
            raise TypeError("a caller-managed psycopg connection is required")
        if repository is None or not callable(getattr(repository, "append_audit_once", None)):
            raise ValueError("Foundation repository must support typed transaction-owned audit append")
        if not callable(getattr(repository, "lookup_audit_event", None)):
            raise ValueError("Foundation repository must support exact event-ID lookup")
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
                    "WHERE delivery_state='PENDING' AND event_type IN "
                    "('reservation_created','released_before_invocation') "
                    "ORDER BY event_time,outbox_id LIMIT %s",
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

    def _confirm_existing(self, expected: AuditEvent):
        return self.repository.lookup_audit_event(expected)

    def _quarantine(self, outbox_id: str, hold_code: str) -> None:
        allowed = {
            "FOUNDATION_OUTCOME_UNKNOWN",
            "FOUNDATION_EVENT_CONFLICT",
            "FOUNDATION_READBACK_INCOMPLETE",
            "FOUNDATION_APPEND_REJECTED",
        }
        if hold_code not in allowed:
            raise ValueError("unsupported model-usage audit quarantine code")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """UPDATE tia_model_usage_audit_outbox
                       SET delivery_state='QUARANTINED',hold_code=%s,held_at=%s
                       WHERE outbox_id=%s AND delivery_state='PENDING'""",
                    (hold_code, datetime.now(timezone.utc), outbox_id),
                )
                if cur.rowcount != 1:
                    cur.execute(
                        "SELECT delivery_state,hold_code FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
                        (outbox_id,),
                    )
                    current = cur.fetchone()
                    if current is None or current[0] != "QUARANTINED" or current[1] != hold_code:
                        raise ModelUsageAuditRelayError("model-usage quarantine compare-and-set failed")

    def quarantined(self, *, limit: int = 100) -> tuple[tuple[str, str, str, str, datetime], ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """SELECT outbox_id,reservation_id,business_id,hold_code,held_at
                       FROM tia_model_usage_audit_outbox
                       WHERE delivery_state='QUARANTINED'
                       ORDER BY held_at,outbox_id LIMIT %s""",
                    (limit,),
                )
                rows = cur.fetchall()
        return tuple((row[0], row[1], row[2], row[3], row[4]) for row in rows)

    def snapshot(self, *, observed_at: datetime | None = None) -> ModelUsageOutboxSnapshot:
        """Return payload-free delivery health counters and oldest-pending age."""
        observed = observed_at or datetime.now(timezone.utc)
        if not isinstance(observed, datetime) or observed.tzinfo is None or observed.utcoffset() is None:
            raise ValueError("observed_at must be timezone-aware")
        observed = observed.astimezone(timezone.utc)
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """SELECT
                        COUNT(*) FILTER (WHERE delivery_state='PENDING'),
                        COUNT(*) FILTER (WHERE delivery_state='DELIVERED'),
                        MIN(event_time) FILTER (WHERE delivery_state='PENDING'),
                        COUNT(*) FILTER (WHERE delivery_state='QUARANTINED')
                    FROM tia_model_usage_audit_outbox"""
                )
                pending, delivered, oldest, quarantined = cur.fetchone()
        oldest_utc = oldest.astimezone(timezone.utc) if oldest is not None else None
        age_seconds = max(0.0, (observed - oldest_utc).total_seconds()) if oldest_utc else None
        return ModelUsageOutboxSnapshot(
            pending_count=int(pending or 0), delivered_count=int(delivered or 0),
            oldest_pending_at=oldest, oldest_pending_age_seconds=age_seconds,
            quarantined_count=int(quarantined or 0),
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
                    f"SELECT {self._COLUMNS},delivery_state,hold_code FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
                    (outbox_id,),
                )
                row = cur.fetchone()
        if row is None:
            raise ModelUsageAuditRelayError("model-usage outbox record does not exist")
        item = self._record(row[:20])
        if item.event_type in self._WITNESS_REQUIRED_EVENT_TYPES:
            raise ModelUsageAuditRelayError("model-usage event requires EC-10 witness; legacy Foundation-only relay cannot append or ACK it")
        if item.event_type not in self._FOUNDATION_ONLY_EVENT_TYPES:
            raise ModelUsageAuditRelayError("unsupported model-usage audit event type")
        if row[20] == "DELIVERED":
            return False
        if row[20] == "QUARANTINED":
            raise ModelUsageAuditRelayError("model-usage audit outbox record is quarantined")
        if row[20] != "PENDING":
            raise ModelUsageAuditRelayError("model-usage audit outbox state is unsupported")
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
        lookup = self._confirm_existing(expected)
        if lookup.result_code not in self._LOOKUP_RESULT_CODES:
            self._quarantine(outbox_id, "FOUNDATION_READBACK_INCOMPLETE")
            raise ModelUsageAuditRelayError("Foundation lookup returned an unapproved result code")
        if lookup.event_id != expected.event_id:
            self._quarantine(outbox_id, "FOUNDATION_EVENT_CONFLICT")
            raise ModelUsageAuditRelayError("Foundation lookup receipt does not bind the expected event ID")
        if lookup.status is AuditEventLookupStatus.FOUND_CONFLICT:
            self._quarantine(outbox_id, "FOUNDATION_EVENT_CONFLICT")
            raise ModelUsageAuditRelayError("Foundation event ID exists with different immutable content")
        if lookup.status is AuditEventLookupStatus.UNKNOWN_INCOMPLETE:
            self._quarantine(outbox_id, "FOUNDATION_READBACK_INCOMPLETE")
            raise ModelUsageAuditRelayError("Foundation exact-event lookup is incomplete")
        if lookup.status is AuditEventLookupStatus.FOUND_EXACT:
            if lookup.event is None or not self._same_event(lookup.event, expected):
                self._quarantine(outbox_id, "FOUNDATION_EVENT_CONFLICT")
                raise ModelUsageAuditRelayError("Foundation exact lookup did not return the expected immutable event")
        elif lookup.status is AuditEventLookupStatus.NOT_FOUND_COMPLETE:
            if lookup.event is not None:
                self._quarantine(outbox_id, "FOUNDATION_EVENT_CONFLICT")
                raise ModelUsageAuditRelayError("Foundation absence lookup unexpectedly returned an event")
            receipt = self.repository.append_audit_once(expected)
            expected_fingerprint = audit_event_content_sha256(expected)
            if (
                receipt.schema != "tia.foundation.audit-append.v1"
                or receipt.result_code not in self._APPEND_RESULT_CODES
                or receipt.event_id != expected.event_id
                or receipt.content_sha256 != expected_fingerprint
            ):
                self._quarantine(outbox_id, "FOUNDATION_EVENT_CONFLICT")
                raise ModelUsageAuditRelayError("Foundation append receipt does not bind the expected event")
            if receipt.status is AuditAppendStatus.CONFLICT:
                self._quarantine(outbox_id, "FOUNDATION_EVENT_CONFLICT")
                raise ModelUsageAuditRelayError("Foundation append reported an immutable event conflict")
            if receipt.status is AuditAppendStatus.REJECTED:
                self._quarantine(outbox_id, "FOUNDATION_APPEND_REJECTED")
                raise ModelUsageAuditRelayError("Foundation append was rejected before mutation")
            if receipt.status is AuditAppendStatus.UNKNOWN:
                self._quarantine(outbox_id, "FOUNDATION_OUTCOME_UNKNOWN")
                raise ModelUsageAuditRelayError("Foundation append outcome is unknown")
            if receipt.status is not AuditAppendStatus.COMMITTED:
                self._quarantine(outbox_id, "FOUNDATION_OUTCOME_UNKNOWN")
                raise ModelUsageAuditRelayError("Foundation append returned an unsupported result")
        else:
            self._quarantine(outbox_id, "FOUNDATION_READBACK_INCOMPLETE")
            raise ModelUsageAuditRelayError("Foundation exact-event lookup returned an unsupported result")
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
            oldest_pending_age_seconds=health.oldest_pending_age_seconds,
        )

    def relay_pending(self, *, limit: int = 100) -> int:
        delivered = 0
        for item in self.pending(limit=limit):
            if self.relay_one(item.outbox_id):
                delivered += 1
        return delivered
