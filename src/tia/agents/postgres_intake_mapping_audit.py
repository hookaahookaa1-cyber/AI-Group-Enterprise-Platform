"""Caller-scheduled typed Foundation audit relay for TIA Intake mapping revisions.

The immutable mapping set and its source-owned audit intent are committed in one
TIA transaction. This relay uses a separate Foundation connection and marks the
source intent DELIVERED only after typed append plus exact primary read-back.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Protocol

from group_foundation.audit_contract import (
    AppendDisposition,
    ExactEventDisposition,
    FoundationAuditAppendPort,
    FoundationAuditAppendReceipt,
    FoundationAuditEnvelopeV1,
)

TIA_INTAKE_MAPPING_AUDIT_SOURCE_SYSTEM = "tia.intake.payload_mapping"
class IntakeMappingAuditRelayError(RuntimeError):
    """A source-owned Intake mapping audit intent could not be safely delivered."""


@dataclass(frozen=True, slots=True)
class IntakeMappingAuditOutboxRecord:
    outbox_id: str
    mapping_set_id: str
    source_system: str
    source_event_id: str
    event_json: object
    event_digest: str
    delivery_state: str
    hold_code: str | None
    foundation_event_id: str | None
    created_at: datetime
    delivered_at: datetime | None


@dataclass(frozen=True, slots=True)
class IntakeMappingAuditSnapshot:
    pending_count: int
    delivered_count: int
    unknown_count: int
    quarantined_count: int
    oldest_pending_at: datetime | None
    oldest_pending_age_seconds: float | None


@dataclass(frozen=True, slots=True)
class IntakeMappingAuditBatchResult:
    attempted_count: int
    delivered_count: int
    failed_outbox_ids: tuple[str, ...]
    pending_count: int
    unknown_count: int
    quarantined_count: int


@dataclass(frozen=True, slots=True)
class IntakeMappingD05EventDisposition:
    decision_ref: str
    producer_event_name: str
    resource_type: str
    event_class: str
    status: str

    def __post_init__(self) -> None:
        for name in ("decision_ref", "producer_event_name", "resource_type", "event_class", "status"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")


class IntakeMappingD05DispositionReader(Protocol):
    """Trusted Foundation D05 registry port; no concrete reader is enabled in this package."""

    def resolve_producer_event_disposition(
        self, producer_event_name: str, resource_type: str,
    ) -> IntakeMappingD05EventDisposition: ...


class PostgreSQLIntakePayloadMappingAuditRelay:
    """Foundation-only EC-08 relay. No hidden scheduler or cross-store atomicity claim."""

    _HOLD_CODES = frozenset({
        "FOUNDATION_OUTCOME_UNKNOWN",
        "FOUNDATION_EVENT_CONFLICT",
        "FOUNDATION_READBACK_INCOMPLETE",
        "FOUNDATION_APPEND_REJECTED",
        "INVALID_SOURCE_AUDIT_PROJECTION",
    })

    def __init__(
        self,
        connection: Any,
        foundation_append_port: FoundationAuditAppendPort,
        *,
        d05_disposition_reader: IntakeMappingD05DispositionReader | None = None,
    ) -> None:
        if not callable(getattr(connection, "cursor", None)) or not callable(getattr(connection, "transaction", None)):
            raise TypeError("caller-managed PostgreSQL TIA connection is required")
        if foundation_append_port is None or not callable(getattr(foundation_append_port, "append", None)):
            raise ValueError("typed FoundationAuditAppendPort is required")
        if not callable(getattr(foundation_append_port, "read_exact", None)):
            raise ValueError("Foundation exact primary read-back is required")
        foundation_connection = getattr(foundation_append_port, "connection", None)
        if foundation_connection is None or foundation_connection is connection:
            raise ValueError("Foundation audit must use a separate authoritative connection")
        self.connection = connection
        self.foundation_append_port = foundation_append_port
        self.d05_disposition_reader = d05_disposition_reader

    @staticmethod
    def _canonical(value: object) -> str:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

    @staticmethod
    def _digest(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    @classmethod
    def _record(cls, row) -> IntakeMappingAuditOutboxRecord:
        event_json = row[4]
        if isinstance(event_json, str):
            event_json = json.loads(event_json)
        return IntakeMappingAuditOutboxRecord(
            outbox_id=row[0],
            mapping_set_id=row[1],
            source_system=row[2],
            source_event_id=row[3],
            event_json=event_json,
            event_digest=row[5],
            delivery_state=row[6],
            hold_code=row[7],
            foundation_event_id=row[8],
            created_at=row[9],
            delivered_at=row[10],
        )

    def _load(self, outbox_id: str) -> IntakeMappingAuditOutboxRecord:
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """SELECT outbox_id,mapping_set_id,source_system,source_event_id,event_json,
                              event_digest,delivery_state,hold_code,foundation_event_id,created_at,delivered_at
                         FROM tia_intake_payload_mapping_audit_outbox WHERE outbox_id=%s""",
                    (outbox_id,),
                )
                row = cur.fetchone()
        if row is None:
            raise IntakeMappingAuditRelayError("Intake mapping audit outbox record does not exist")
        return self._record(row)

    def pending(self, *, limit: int = 100) -> tuple[IntakeMappingAuditOutboxRecord, ...]:
        return self._list_state("PENDING", limit=limit)

    def unknown(self, *, limit: int = 100) -> tuple[IntakeMappingAuditOutboxRecord, ...]:
        return self._list_state("UNKNOWN", limit=limit)

    def quarantined(self, *, limit: int = 100) -> tuple[IntakeMappingAuditOutboxRecord, ...]:
        return self._list_state("QUARANTINED", limit=limit)

    def _list_state(self, state: str, *, limit: int) -> tuple[IntakeMappingAuditOutboxRecord, ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """SELECT outbox_id,mapping_set_id,source_system,source_event_id,event_json,
                              event_digest,delivery_state,hold_code,foundation_event_id,created_at,delivered_at
                         FROM tia_intake_payload_mapping_audit_outbox
                        WHERE delivery_state=%s ORDER BY created_at,outbox_id LIMIT %s""",
                    (state, limit),
                )
                rows = cur.fetchall()
        return tuple(self._record(row) for row in rows)

    @classmethod
    def _approved_policy_class_ref(self) -> str:
        if self.d05_disposition_reader is None:
            raise IntakeMappingAuditRelayError(
                "authoritative D05 event-class reader is not configured; source intent remains PENDING"
            )
        disposition = self.d05_disposition_reader.resolve_producer_event_disposition(
            "tia.intake.payload_mapping.create",
            "tia_intake_payload_mapping_set",
        )
        if (
            not isinstance(disposition, IntakeMappingD05EventDisposition)
            or disposition.producer_event_name != "tia.intake.payload_mapping.create"
            or disposition.resource_type != "tia_intake_payload_mapping_set"
            or disposition.event_class != "EC-08"
            or disposition.status != "APPROVED"
        ):
            raise IntakeMappingAuditRelayError(
                "D05 has no exact APPROVED EC-08 disposition for Intake mapping creation; source intent remains PENDING"
            )
        return disposition.decision_ref

    def _envelope(
        self, item: IntakeMappingAuditOutboxRecord, *, policy_class_ref: str,
    ) -> FoundationAuditEnvelopeV1:
        event = item.event_json
        if not isinstance(event, dict):
            raise IntakeMappingAuditRelayError("source-owned audit projection must be a JSON object")
        canonical_event = self._canonical(event)
        if self._digest(canonical_event) != item.event_digest:
            raise IntakeMappingAuditRelayError("source-owned audit projection digest is invalid")
        if (
            item.outbox_id != item.mapping_set_id
            or item.source_system != TIA_INTAKE_MAPPING_AUDIT_SOURCE_SYSTEM
            or item.source_event_id != item.mapping_set_id
            or event.get("schema") != "tia.intake.payload_mapping.audit.v1"
            or event.get("action") != "tia.intake.payload_mapping.create"
            or event.get("resource_type") != "tia_intake_payload_mapping_set"
            or event.get("resource_id") != item.mapping_set_id
            or event.get("outcome") != "CREATED"
            or event.get("actor_kind") not in {"employee", "virtual_agent_employee"}
            or event.get("classification") != "business_confidential"
            or event.get("classification_policy_id") != "DEC-TIA-WP2-WP3-CLASSIFICATION-001"
            or event.get("classification_policy_version") != "1"
            or not isinstance(event.get("mapping_set_digest"), str)
            or len(event.get("mapping_set_digest")) != 64
            or not isinstance(event.get("source_policy_receipts_digest"), str)
            or len(event.get("source_policy_receipts_digest")) != 64
        ):
            raise IntakeMappingAuditRelayError("source audit projection identity/action/resource is not approved")
        scope = event.get("scope")
        if (
            not isinstance(scope, dict)
            or set(scope) != {"group_id", "company_id", "business_id"}
            or not all(isinstance(scope[key], str) and scope[key].strip() for key in ("group_id", "business_id"))
            or (scope["company_id"] is not None and not isinstance(scope["company_id"], str))
        ):
            raise IntakeMappingAuditRelayError("exact Foundation Group/Company/Business scope is required")
        actor_id = event.get("actor_employee_id")
        principal_id = event.get("actor_principal_id")
        correlation_id = event.get("idempotency_key_digest")
        if not all(isinstance(value, str) and value.strip() for value in (actor_id, principal_id, correlation_id)):
            raise IntakeMappingAuditRelayError("Foundation-resolved actor and correlation references are required")
        occurred = event.get("occurred_at")
        if not isinstance(occurred, str):
            raise IntakeMappingAuditRelayError("audit occurred_at must be a timestamp string")
        parsed = datetime.fromisoformat(occurred.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise IntakeMappingAuditRelayError("audit occurred_at must be timezone-aware")
        occurred_at = parsed.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
        scope_ref = self._canonical(scope)
        return FoundationAuditEnvelopeV1(
            source_system=item.source_system,
            source_event_id=item.source_event_id,
            producer_event_name="tia.intake.payload_mapping.create",
            actor_ref=actor_id,
            actor_kind=event["actor_kind"],
            scope_ref=scope_ref,
            resource_type="tia_intake_payload_mapping_set",
            resource_id=item.mapping_set_id,
            outcome="CREATED",
            occurred_at=occurred_at,
            correlation_id=correlation_id,
            policy_class_ref=policy_class_ref,
            provenance_refs=(
                "intake_mapping_projection_json:" + canonical_event,
                "decision:" + policy_class_ref,
                "foundation_principal_ref:" + principal_id,
            ),
        )

    def _lookup(self, expected: FoundationAuditEnvelopeV1) -> str | None:
        try:
            result = self.foundation_append_port.read_exact(expected)
        except Exception:
            return None
        if result is None or getattr(result, "identity", None) != expected.identity:
            return None
        disposition = getattr(result, "disposition", None)
        if disposition is ExactEventDisposition.FOUND_CONFLICT:
            return "CONFLICT"
        if disposition is ExactEventDisposition.FOUND_MATCH:
            stored = getattr(result, "stored_envelope", None)
            if (
                not isinstance(stored, FoundationAuditEnvelopeV1)
                or stored.identity != expected.identity
                or stored.canonical_immutable_content() != expected.canonical_immutable_content()
            ):
                return "CONFLICT"
            return "MATCH"
        if disposition is ExactEventDisposition.NOT_FOUND_COMPLETE:
            return "ABSENT"
        if disposition is ExactEventDisposition.UNKNOWN:
            return None
        return None

    def _update_state(
        self, outbox_id: str, *, state: str, hold_code: str | None = None,
        foundation_event_id: str | None = None,
    ) -> None:
        if state not in {"PENDING", "DELIVERED", "UNKNOWN", "QUARANTINED"}:
            raise ValueError("unsupported delivery state")
        if state in {"UNKNOWN", "QUARANTINED"} and hold_code not in self._HOLD_CODES:
            raise ValueError("unsupported delivery hold code")
        delivered_at = datetime.now(timezone.utc) if state == "DELIVERED" else None
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """UPDATE tia_intake_payload_mapping_audit_outbox
                          SET delivery_state=%s,hold_code=%s,foundation_event_id=%s,delivered_at=%s
                        WHERE outbox_id=%s AND delivery_state IN ('PENDING','UNKNOWN')""",
                    (state, hold_code, foundation_event_id, delivered_at, outbox_id),
                )
                if cur.rowcount != 1:
                    cur.execute(
                        """SELECT delivery_state,hold_code,foundation_event_id
                             FROM tia_intake_payload_mapping_audit_outbox WHERE outbox_id=%s""",
                        (outbox_id,),
                    )
                    current = cur.fetchone()
                    if current is None:
                        raise IntakeMappingAuditRelayError("outbox record disappeared during state transition")
                    if current[0] != state or current[1] != hold_code or current[2] != foundation_event_id:
                        raise IntakeMappingAuditRelayError("outbox delivery-state compare-and-set failed")

    def _acknowledge(self, item: IntakeMappingAuditOutboxRecord) -> bool:
        self._update_state(
            item.outbox_id,
            state="DELIVERED",
            foundation_event_id=item.source_event_id,
        )
        return True

    def _quarantine(self, item: IntakeMappingAuditOutboxRecord, code: str) -> None:
        self._update_state(item.outbox_id, state="QUARANTINED", hold_code=code)

    def _mark_unknown(self, item: IntakeMappingAuditOutboxRecord, code: str = "FOUNDATION_OUTCOME_UNKNOWN") -> None:
        self._update_state(item.outbox_id, state="UNKNOWN", hold_code=code)

    def _reset_pending(self, item: IntakeMappingAuditOutboxRecord) -> None:
        self._update_state(item.outbox_id, state="PENDING")

    def relay_one(self, outbox_id: str) -> bool:
        item = self._load(outbox_id)
        if item.delivery_state == "DELIVERED":
            return False
        if item.delivery_state == "QUARANTINED":
            raise IntakeMappingAuditRelayError("Intake mapping audit intent is quarantined")
        if item.delivery_state == "UNKNOWN":
            raise IntakeMappingAuditRelayError("UNKNOWN must be reconciled before another Foundation append")
        if item.delivery_state != "PENDING":
            raise IntakeMappingAuditRelayError("unsupported Intake mapping audit delivery state")
        policy_class_ref = self._approved_policy_class_ref()
        try:
            expected = self._envelope(item, policy_class_ref=policy_class_ref)
        except Exception:
            self._quarantine(item, "INVALID_SOURCE_AUDIT_PROJECTION")
            raise

        before = self._lookup(expected)
        if before == "MATCH":
            return self._acknowledge(item)
        if before == "CONFLICT":
            self._quarantine(item, "FOUNDATION_EVENT_CONFLICT")
            raise IntakeMappingAuditRelayError("Foundation source identity exists with conflicting immutable content")
        if before is None:
            self._mark_unknown(item, "FOUNDATION_READBACK_INCOMPLETE")
            raise IntakeMappingAuditRelayError("Foundation exact primary read-back is incomplete")
        if before != "ABSENT":
            self._mark_unknown(item, "FOUNDATION_READBACK_INCOMPLETE")
            raise IntakeMappingAuditRelayError("Foundation exact read-back returned an unsupported disposition")

        try:
            receipt = self.foundation_append_port.append(expected)
        except Exception:
            after_error = self._lookup(expected)
            if after_error == "MATCH":
                return self._acknowledge(item)
            if after_error == "CONFLICT":
                self._quarantine(item, "FOUNDATION_EVENT_CONFLICT")
                raise IntakeMappingAuditRelayError("Foundation append resolved to an immutable event conflict")
            if after_error == "ABSENT":
                # Complete absence proves retry is safe; retain PENDING and stable identity.
                raise IntakeMappingAuditRelayError("Foundation append failed with complete absence; retry remains PENDING")
            self._mark_unknown(item)
            raise IntakeMappingAuditRelayError("Foundation append outcome is unknown; source event is held")

        if (
            not isinstance(receipt, FoundationAuditAppendReceipt)
            or receipt.identity != expected.identity
            or receipt.immutable_content != expected.canonical_immutable_content()
        ):
            self._mark_unknown(item)
            raise IntakeMappingAuditRelayError("typed Foundation receipt does not bind the exact immutable envelope")
        if receipt.disposition is AppendDisposition.CONFLICT:
            self._quarantine(item, "FOUNDATION_EVENT_CONFLICT")
            raise IntakeMappingAuditRelayError("Foundation typed append reported an immutable event conflict")
        if receipt.disposition is AppendDisposition.REJECTED:
            self._quarantine(item, "FOUNDATION_APPEND_REJECTED")
            raise IntakeMappingAuditRelayError("Foundation rejected the exact Intake mapping audit event")
        if receipt.disposition is AppendDisposition.COMMITTED:
            after_commit = self._lookup(expected)
            if after_commit == "MATCH":
                return self._acknowledge(item)
            if after_commit == "CONFLICT":
                self._quarantine(item, "FOUNDATION_EVENT_CONFLICT")
                raise IntakeMappingAuditRelayError("Foundation read-back found conflicting immutable content")
            self._mark_unknown(item, "FOUNDATION_READBACK_INCOMPLETE")
            raise IntakeMappingAuditRelayError("COMMITTED receipt lacks exact primary read-back")
        if receipt.disposition in {AppendDisposition.STAGED, AppendDisposition.UNKNOWN}:
            after_unknown = self._lookup(expected)
            if after_unknown == "MATCH":
                return self._acknowledge(item)
            if after_unknown == "CONFLICT":
                self._quarantine(item, "FOUNDATION_EVENT_CONFLICT")
                raise IntakeMappingAuditRelayError("Foundation event identity conflicts after ambiguous append")
            if after_unknown == "ABSENT":
                self._reset_pending(item)
                raise IntakeMappingAuditRelayError("append was not confirmed and exact absence allows safe retry")
            self._mark_unknown(item)
            raise IntakeMappingAuditRelayError("Foundation append outcome remains unknown")
        self._mark_unknown(item)
        raise IntakeMappingAuditRelayError("Foundation append returned an unsupported disposition")

    def reconcile_unknown(self, outbox_id: str) -> str:
        item = self._load(outbox_id)
        if item.delivery_state != "UNKNOWN":
            return item.delivery_state
        policy_class_ref = self._approved_policy_class_ref()
        expected = self._envelope(item, policy_class_ref=policy_class_ref)
        result = self._lookup(expected)
        if result == "MATCH":
            self._acknowledge(item)
            return "DELIVERED"
        if result == "CONFLICT":
            self._quarantine(item, "FOUNDATION_EVENT_CONFLICT")
            return "QUARANTINED"
        if result == "ABSENT":
            self._reset_pending(item)
            return "PENDING"
        return "UNKNOWN"

    def relay_batch(self, *, limit: int = 100) -> IntakeMappingAuditBatchResult:
        batch = self.pending(limit=limit)
        delivered = 0
        failed: list[str] = []
        for item in batch:
            try:
                if self.relay_one(item.outbox_id):
                    delivered += 1
            except Exception:
                failed.append(item.outbox_id)
        snapshot = self.snapshot()
        return IntakeMappingAuditBatchResult(
            attempted_count=len(batch),
            delivered_count=delivered,
            failed_outbox_ids=tuple(failed),
            pending_count=snapshot.pending_count,
            unknown_count=snapshot.unknown_count,
            quarantined_count=snapshot.quarantined_count,
        )

    def reconcile_unknown_batch(self, *, limit: int = 100) -> tuple[tuple[str, str], ...]:
        outcomes = []
        for item in self.unknown(limit=limit):
            try:
                outcomes.append((item.outbox_id, self.reconcile_unknown(item.outbox_id)))
            except Exception:
                outcomes.append((item.outbox_id, "UNKNOWN"))
        return tuple(outcomes)

    def snapshot(self, *, observed_at: datetime | None = None) -> IntakeMappingAuditSnapshot:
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
                        COUNT(*) FILTER (WHERE delivery_state='UNKNOWN'),
                        COUNT(*) FILTER (WHERE delivery_state='QUARANTINED'),
                        MIN(created_at) FILTER (WHERE delivery_state='PENDING')
                       FROM tia_intake_payload_mapping_audit_outbox"""
                )
                pending, delivered, unknown, quarantined, oldest = cur.fetchone()
        oldest_utc = oldest.astimezone(timezone.utc) if oldest is not None else None
        age = max(0.0, (observed - oldest_utc).total_seconds()) if oldest_utc else None
        return IntakeMappingAuditSnapshot(
            pending_count=int(pending or 0),
            delivered_count=int(delivered or 0),
            unknown_count=int(unknown or 0),
            quarantined_count=int(quarantined or 0),
            oldest_pending_at=oldest,
            oldest_pending_age_seconds=age,
        )
