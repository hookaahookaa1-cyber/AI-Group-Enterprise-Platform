"""PostgreSQL relay for the transactional TIA model-usage audit outbox.

Foundation append/confirmation is deliberately outside the source transaction.
The source ACK is written only after a typed Foundation receipt and exact primary
read-back prove the same source-namespaced immutable event.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from typing import Any

from group_foundation.audit_contract import (
    AppendDisposition,
    ExactEventDisposition,
    FoundationAuditAppendPort,
    FoundationAuditAppendReceipt,
    FoundationAuditEnvelopeV1,
)
from group_foundation.models import Scope
from .model_usage_audit import (
    ModelUsageActorResolver, ModelUsageAuditIdentityError, ModelUsageAuditRelayError,
    ModelUsageOutboxRecord, ModelUsageOutboxSnapshot, ModelUsageRelayBatchResult,
)


TIA_MODEL_USAGE_AUDIT_SOURCE_SYSTEM = "tia.model_usage"
TIA_MODEL_USAGE_AUDIT_D05_DECISION = "D05-W1-EC09-001"


@dataclass(frozen=True, slots=True)
class ModelUsageWitnessRequiredItem:
    """Payload-free pointer for an EC-10 witness-required source event."""

    outbox_id: str
    reservation_id: str
    event_type: str
    business_id: str
    event_time: datetime


class PostgreSQLModelUsageAuditOutboxRelay:
    """Deliver PostgreSQL usage outbox records through Foundation's typed audit port."""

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

    _FOUNDATION_ONLY_EVENT_TYPES = frozenset({
        "reservation_created",
        "released_before_invocation",
    })
    _WITNESS_REQUIRED_EVENT_TYPES = frozenset({
        "invocation_counted",
        "invocation_outcome_uncertain",
    })

    _OUTCOMES = {
        "reservation_created": "RESERVED",
        "released_before_invocation": "RELEASED",
        "invocation_counted": "COUNTED",
        "invocation_outcome_uncertain": "OUTCOME_UNCERTAIN",
    }

    def __init__(
        self,
        connection: Any,
        foundation_append_port: FoundationAuditAppendPort,
        actor_resolver: ModelUsageActorResolver,
    ) -> None:
        if not callable(getattr(connection, "cursor", None)) or not callable(
            getattr(connection, "transaction", None)
        ):
            raise TypeError("a caller-managed psycopg connection is required")
        if foundation_append_port is None or not callable(
            getattr(foundation_append_port, "append", None)
        ):
            raise ValueError("FoundationAuditAppendPort typed append is required")
        if not callable(getattr(foundation_append_port, "read_exact", None)):
            raise ValueError("FoundationAuditAppendPort exact primary read-back is required")
        foundation_connection = getattr(foundation_append_port, "connection", None)
        if foundation_connection is None:
            raise ValueError("Foundation audit port must expose its authoritative PostgreSQL connection")
        if foundation_connection is connection:
            raise ValueError("Foundation audit port must use a separate authoritative connection")
        if actor_resolver is None or not callable(
            getattr(actor_resolver, "resolve_actor_id", None)
        ):
            raise ValueError("a trusted workload actor resolver is required")
        self.connection = connection
        self.foundation_append_port = foundation_append_port
        # Compatibility alias for existing runtime composition diagnostics.
        self.repository = foundation_append_port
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

    def witness_required(self, *, limit: int = 100) -> tuple[ModelUsageWitnessRequiredItem, ...]:
        """Read-only, payload-free inventory of pending EC-10 WITNESS_REQUIRED outcomes."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """SELECT outbox_id,reservation_id,event_type,business_id,event_time
                       FROM tia_model_usage_audit_outbox
                       WHERE delivery_state='PENDING' AND event_type IN
                       ('invocation_counted','invocation_outcome_uncertain')
                       ORDER BY event_time,outbox_id LIMIT %s""",
                    (limit,),
                )
                rows = cur.fetchall()
        return tuple(ModelUsageWitnessRequiredItem(*row) for row in rows)

    @staticmethod
    def _scope_ref(item: ModelUsageOutboxRecord) -> str:
        return json.dumps(
            {
                "group_id": item.group_id,
                "company_id": item.company_id,
                "business_id": item.business_id,
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

    @staticmethod
    def _reason(item: ModelUsageOutboxRecord) -> str:
        """Return the bounded, deterministic D04-approved model-usage projection."""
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

    @classmethod
    def _envelope(
        cls, item: ModelUsageOutboxRecord, *, actor_id: str,
    ) -> FoundationAuditEnvelopeV1:
        if item.event_type not in cls._FOUNDATION_ONLY_EVENT_TYPES:
            raise ModelUsageAuditRelayError(
                "model-usage event requires EC-10 witness and is not eligible for Foundation-only relay"
            )
        action = cls._ACTIONS.get(item.event_type)
        expected_outcome = cls._OUTCOMES.get(item.event_type)
        if action is None or expected_outcome is None:
            raise ModelUsageAuditRelayError("unsupported model-usage audit event type")
        if item.lifecycle_status != expected_outcome:
            raise ModelUsageAuditRelayError(
                "model-usage audit action/outcome pair is not approved"
            )
        if (
            not isinstance(item.event_time, datetime)
            or item.event_time.tzinfo is None
            or item.event_time.utcoffset() is None
        ):
            raise ModelUsageAuditRelayError("model-usage event time must be timezone-aware")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise ModelUsageAuditIdentityError("frozen Foundation actor identity is required")
        scope = Scope(
            group_id=item.group_id,
            company_id=item.company_id,
            business_id=item.business_id,
        )
        if not all((scope.group_id, scope.company_id, scope.business_id)):
            raise ModelUsageAuditIdentityError(
                "exact Group/Company/Business scope is required"
            )
        occurred_at = (
            item.event_time.astimezone(timezone.utc)
            .isoformat(timespec="microseconds")
            .replace("+00:00", "Z")
        )
        return FoundationAuditEnvelopeV1(
            source_system=TIA_MODEL_USAGE_AUDIT_SOURCE_SYSTEM,
            source_event_id=item.outbox_id,
            producer_event_name=action,
            actor_ref=actor_id,
            actor_kind=("worker_employee" if item.worker_id else "virtual_agent_employee"),
            scope_ref=cls._scope_ref(item),
            resource_type="tia_model_usage",
            resource_id=item.reservation_id,
            outcome=item.lifecycle_status,
            occurred_at=occurred_at,
            correlation_id=item.correlation_id,
            provenance_refs=(
                "model_usage_reason_json:" + cls._reason(item),
                "decision:" + TIA_MODEL_USAGE_AUDIT_D05_DECISION,
            ),
        )

    def _read_exact(self, expected: FoundationAuditEnvelopeV1) -> str | None:
        try:
            result = self.foundation_append_port.read_exact(expected)
        except Exception:
            return None
        if (
            result is None
            or getattr(result, "identity", None) != expected.identity
            or not isinstance(
                getattr(result, "disposition", None), ExactEventDisposition,
            )
        ):
            return None
        stored = getattr(result, "stored_envelope", None)
        if result.disposition is ExactEventDisposition.FOUND_MATCH:
            if (
                not isinstance(stored, FoundationAuditEnvelopeV1)
                or stored.identity != expected.identity
                or stored.canonical_immutable_content()
                != expected.canonical_immutable_content()
            ):
                return "CONFLICT"
            return "MATCH"
        if result.disposition is ExactEventDisposition.FOUND_CONFLICT:
            return "CONFLICT"
        if result.disposition is ExactEventDisposition.NOT_FOUND_COMPLETE:
            return "ABSENT"
        return None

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
                    if (
                        current is None
                        or current[0] != "QUARANTINED"
                        or current[1] != hold_code
                    ):
                        raise ModelUsageAuditRelayError(
                            "model-usage quarantine compare-and-set failed"
                        )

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
                        COUNT(*) FILTER (WHERE delivery_state='QUARANTINED'),
                        COUNT(*) FILTER (WHERE delivery_state='PENDING' AND event_type IN ('invocation_counted','invocation_outcome_uncertain'))
                    FROM tia_model_usage_audit_outbox"""
                )
                pending, delivered, oldest, quarantined, witness_required = cur.fetchone()
        oldest_utc = oldest.astimezone(timezone.utc) if oldest is not None else None
        age_seconds = max(0.0, (observed - oldest_utc).total_seconds()) if oldest_utc else None
        return ModelUsageOutboxSnapshot(
            pending_count=int(pending or 0), delivered_count=int(delivered or 0),
            oldest_pending_at=oldest, oldest_pending_age_seconds=age_seconds,
            quarantined_count=int(quarantined or 0),
            witness_required_count=int(witness_required or 0),
        )

    def _freeze_actor(self, item: ModelUsageOutboxRecord) -> str:
        if item.foundation_actor_id:
            return item.foundation_actor_id
        scope = Scope(
            group_id=item.group_id,
            company_id=item.company_id,
            business_id=item.business_id,
        )
        if item.worker_id is not None:
            resolve_worker = getattr(
                self.actor_resolver, "resolve_actor_id_for_worker", None,
            )
            if not callable(resolve_worker) or not item.task_attempt_id:
                raise ModelUsageAuditIdentityError(
                    "worker-bound model usage requires an exact worker actor resolver and task attempt ID"
                )
            candidate = resolve_worker(
                worker_id=item.worker_id,
                actor_role_id=item.actor_role_id,
                scope=scope,
            )
        else:
            candidate = self.actor_resolver.resolve_actor_id(
                actor_role_id=item.actor_role_id, scope=scope,
            )
        if not isinstance(candidate, str) or not candidate.strip():
            raise ModelUsageAuditIdentityError(
                "trusted actor resolver returned no authenticated actor ID"
            )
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
                    raise ModelUsageAuditRelayError(
                        "model-usage outbox record does not exist"
                    )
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

    def _acknowledge(self, item: ModelUsageOutboxRecord) -> bool:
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
                    if (
                        current is None
                        or current[0] != "DELIVERED"
                        or current[1] != item.outbox_id
                    ):
                        raise ModelUsageAuditRelayError(
                            "outbox acknowledgement compare-and-set failed"
                        )
        return changed == 1

    def _hold(self, outbox_id: str, code: str, message: str):
        self._quarantine(outbox_id, code)
        raise ModelUsageAuditRelayError(message)

    def relay_one(self, outbox_id: str) -> bool:
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._COLUMNS},delivery_state,hold_code "
                    "FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
                    (outbox_id,),
                )
                row = cur.fetchone()
        if row is None:
            raise ModelUsageAuditRelayError("model-usage outbox record does not exist")
        item = self._record(row[:20])
        if row[20] == "DELIVERED":
            return False
        if row[20] == "QUARANTINED":
            raise ModelUsageAuditRelayError("model-usage audit outbox record is quarantined")
        if row[20] != "PENDING":
            raise ModelUsageAuditRelayError("model-usage audit outbox state is unsupported")

        if item.event_type in self._WITNESS_REQUIRED_EVENT_TYPES:
            raise ModelUsageAuditRelayError(
                "model-usage event requires EC-10 witness; Foundation-only relay cannot append or ACK it"
            )
        if item.event_type not in self._FOUNDATION_ONLY_EVENT_TYPES:
            raise ModelUsageAuditRelayError("unsupported model-usage audit event type")
        action = self._ACTIONS.get(item.event_type)
        expected_outcome = self._OUTCOMES.get(item.event_type)
        if action is None or expected_outcome is None or item.lifecycle_status != expected_outcome:
            raise ModelUsageAuditRelayError(
                "model-usage audit action/outcome pair is not approved"
            )

        actor_id = self._freeze_actor(item)
        expected = self._envelope(item, actor_id=actor_id)
        lookup = self._read_exact(expected)
        if lookup == "MATCH":
            return self._acknowledge(item)
        if lookup == "CONFLICT":
            self._hold(
                outbox_id, "FOUNDATION_EVENT_CONFLICT",
                "Foundation source identity exists with different immutable content",
            )
        if lookup is None:
            self._hold(
                outbox_id, "FOUNDATION_READBACK_INCOMPLETE",
                "Foundation exact primary read-back is incomplete",
            )
        if lookup != "ABSENT":
            self._hold(
                outbox_id, "FOUNDATION_READBACK_INCOMPLETE",
                "Foundation exact primary read-back returned an unsupported disposition",
            )

        # Complete exact absence is the only permission to append. No source
        # transaction is held open across this Foundation-owned transaction.
        try:
            receipt = self.foundation_append_port.append(expected)
        except Exception:
            after_error = self._read_exact(expected)
            if after_error == "MATCH":
                return self._acknowledge(item)
            if after_error == "CONFLICT":
                self._hold(
                    outbox_id, "FOUNDATION_EVENT_CONFLICT",
                    "Foundation append outcome resolved to an immutable event conflict",
                )
            self._hold(
                outbox_id, "FOUNDATION_OUTCOME_UNKNOWN",
                "Foundation append outcome is unknown; source event is held",
            )

        if (
            not isinstance(receipt, FoundationAuditAppendReceipt)
            or receipt.identity != expected.identity
            or receipt.immutable_content != expected.canonical_immutable_content()
        ):
            self._hold(
                outbox_id, "FOUNDATION_OUTCOME_UNKNOWN",
                "Foundation typed append receipt does not bind the exact immutable envelope",
            )
        if receipt.disposition is AppendDisposition.CONFLICT:
            self._hold(
                outbox_id, "FOUNDATION_EVENT_CONFLICT",
                "Foundation typed append reported an immutable event conflict",
            )
        if receipt.disposition is AppendDisposition.REJECTED:
            self._hold(
                outbox_id, "FOUNDATION_APPEND_REJECTED",
                "Foundation typed append rejected the exact model-usage event",
            )
        if receipt.disposition is not AppendDisposition.COMMITTED:
            after_unknown = self._read_exact(expected)
            if after_unknown == "MATCH":
                return self._acknowledge(item)
            if after_unknown == "CONFLICT":
                self._hold(
                    outbox_id, "FOUNDATION_EVENT_CONFLICT",
                    "Foundation event identity conflicts after an ambiguous append",
                )
            self._hold(
                outbox_id, "FOUNDATION_OUTCOME_UNKNOWN",
                "Foundation append outcome remains unknown; source event is held",
            )

        # A typed COMMITTED receipt is necessary but not sufficient: source ACK
        # requires a separate exact primary read-back of every immutable field.
        after_commit = self._read_exact(expected)
        if after_commit == "MATCH":
            return self._acknowledge(item)
        if after_commit == "CONFLICT":
            self._hold(
                outbox_id, "FOUNDATION_EVENT_CONFLICT",
                "Foundation read-back found conflicting immutable content after append",
            )
        self._hold(
            outbox_id, "FOUNDATION_READBACK_INCOMPLETE",
            "Foundation committed receipt was not followed by exact primary confirmation",
        )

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
