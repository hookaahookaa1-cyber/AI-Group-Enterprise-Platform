"""Idempotent relay for the TIA reconciliation transactional audit outbox.

The Foundation audit repository is the delivery anchor. An outbox row is
acknowledged only after append succeeds or an exact event-ID match proves a
previous append succeeded before a process interruption.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime

from group_foundation.repository import AuditEvent, RegistryRepository


@dataclass(frozen=True, slots=True)
class AuditOutboxRelayBatchResult:
    """Payload-free result for one bounded, failure-isolated relay batch."""

    attempted_count: int
    delivered_count: int
    failed_event_ids: tuple[str, ...]
    pending_count: int
    delivered_total: int
    oldest_pending_at: datetime | None


class ReconciliationOutboxRelay:
    """Deliver payload-free reconciliation events to Foundation exactly once."""

    RESOURCE_TYPE = "tia_provider_reconciliation"

    def __init__(self, *, outbox_store=None, foundation_repository: RegistryRepository) -> None:
        if outbox_store is not None and not callable(getattr(outbox_store, "pending_audit_outbox", None)):
            raise TypeError("outbox_store must expose pending_audit_outbox")
        if outbox_store is not None and not callable(getattr(outbox_store, "acknowledge_audit_outbox", None)):
            raise TypeError("outbox_store must expose acknowledge_audit_outbox")
        if not callable(getattr(foundation_repository, "append_audit", None)):
            raise TypeError("Foundation repository must expose append_audit")
        if not callable(getattr(foundation_repository, "list_audit_events", None)):
            raise TypeError("Foundation repository must expose list_audit_events")
        self.outbox_store = outbox_store
        self.foundation_repository = foundation_repository

    @staticmethod
    def _event(entry: dict[str, str]) -> AuditEvent:
        required = (
            "event_id", "case_id", "group_id", "company_id", "business_id",
            "actor_role_id", "action", "outcome", "evidence_digest", "created_at",
        )
        if any(not isinstance(entry.get(key), str) or not entry[key].strip() for key in required):
            raise ValueError("reconciliation outbox row is missing required immutable metadata")
        scope_key = f"business:{entry['business_id']}"
        return AuditEvent(
            event_id=f"tia-reconciliation-outbox:{entry['event_id']}",
            actor_id=entry["actor_role_id"],
            action=f"tia.provider_reconciliation.{entry['action'].lower()}",
            resource_type=ReconciliationOutboxRelay.RESOURCE_TYPE,
            resource_id=entry["case_id"],
            scope_key=scope_key,
            outcome=entry["outcome"],
            reason=(
                f"outbox_event_id={entry['event_id']};"
                f"evidence_digest={entry['evidence_digest']}"
            ),
            occurred_at=ReconciliationOutboxRelay._provider_usage_created_at(entry),
            correlation_id=f"tia-reconciliation:{entry['case_id']}",
        )

    def _append_or_confirm(self, event: AuditEvent) -> None:
        try:
            self.foundation_repository.append_audit(event)
            return
        except Exception as append_error:
            # A crash after Foundation append but before outbox acknowledgement
            # causes a duplicate-key response on retry. Confirm exact identity
            # and content before treating that as successful delivery.
            existing = self.foundation_repository.list_audit_events(
                resource_type=event.resource_type, resource_id=event.resource_id,
            )
            matches = [item for item in existing if item.event_id == event.event_id]
            if len(matches) != 1 or matches[0] != event:
                raise RuntimeError(
                    "Foundation audit append was not confirmed; outbox remains pending"
                ) from append_error

    def relay_pending(self, *, limit: int = 100) -> int:
        """Relay a bounded batch and acknowledge only confirmed Foundation events."""
        if self.outbox_store is None:
            raise TypeError("reconciliation outbox relay requires an outbox_store")
        entries = self.outbox_store.pending_audit_outbox(limit=limit)
        delivered = 0
        for entry in entries:
            event = self._event(entry)
            self._append_or_confirm(event)
            # If acknowledgement fails, the deterministic event ID makes the
            # next relay attempt safe: it confirms the same Foundation record.
            self.outbox_store.acknowledge_audit_outbox(entry["event_id"])
            delivered += 1
        return delivered

    def relay_batch(self, *, limit: int = 100) -> AuditOutboxRelayBatchResult:
        """Attempt each reconciliation event independently; cancellation propagates."""
        if self.outbox_store is None:
            raise TypeError("reconciliation outbox relay requires an outbox_store")
        entries = self.outbox_store.pending_audit_outbox(limit=limit)
        delivered = 0
        failed: list[str] = []
        for entry in entries:
            try:
                self._append_or_confirm(self._event(entry))
                self.outbox_store.acknowledge_audit_outbox(entry["event_id"])
                delivered += 1
            except Exception:
                # Keep the failed event pending, but do not let one poison row
                # prevent later independent events in this bounded batch.
                failed.append(entry["event_id"])
        health = self.outbox_store.audit_outbox_health()
        return AuditOutboxRelayBatchResult(
            attempted_count=len(entries),
            delivered_count=delivered,
            failed_event_ids=tuple(failed),
            pending_count=health[0],
            delivered_total=health[1],
            oldest_pending_at=health[2],
        )

    @staticmethod
    def _provider_usage_created_at(entry: dict[str, str]) -> str:
        """Normalize SQLite text and PostgreSQL timestamptz without losing UTC offset."""
        value = entry.get("created_at")
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, str) and value.strip():
            return value
        raise ValueError("provider usage outbox created_at must be a timestamp")

    @staticmethod
    def _provider_usage_event_legacy(entry: dict[str, str]) -> AuditEvent:
        """Reconstruct the exact pre-v2 event for append-ack compatibility only."""
        required = (
            "event_id", "reservation_id", "group_id", "company_id", "business_id",
            "actor_id", "task_id", "correlation_id", "provider_id", "service_id",
            "tool_id", "idempotency_key", "payload_digest", "provider_request_id",
            "provider_receipt_ref", "actual_units", "actual_cost", "cost_basis", "currency",
            "outcome", "created_at",
        )
        if any(entry.get(key) is None or str(entry[key]).strip() == "" for key in required):
            raise ValueError("provider usage audit outbox row is missing immutable metadata")
        usage_actions = {
            "usage_settled": "tia.provider_usage.settled",
            "reservation_recorded": "tia.provider_usage.reservation_recorded",
            "released_before_invocation": "tia.provider_usage.released_before_invocation",
        }
        action = usage_actions.get(entry["outcome"])
        if action is None:
            raise ValueError("unsupported provider usage audit outbox outcome")
        return AuditEvent(
            event_id=f"tia-provider-usage-outbox:{entry['event_id']}",
            actor_id=entry["actor_id"],
            action=action,
            resource_type="tia_provider_usage",
            resource_id=entry["reservation_id"],
            scope_key=f"business:{entry['business_id']}",
            outcome=entry["outcome"],
            reason=(
                f"task_id={entry['task_id']};provider_id={entry['provider_id']};"
                f"service_id={entry['service_id']};tool_id={entry['tool_id']};"
                f"idempotency_key={entry['idempotency_key']};"
                f"payload_digest={entry['payload_digest']};"
                f"provider_request_id={entry['provider_request_id']};"
                f"provider_receipt_ref={entry['provider_receipt_ref']};"
                f"actual_units={entry['actual_units']};"
                f"actual_cost={entry['actual_cost']};currency={entry['currency']}"
            ),
            occurred_at=entry["created_at"],
            correlation_id=entry["correlation_id"],
        )

    @staticmethod
    def _provider_usage_receipt_digest(entry: dict[str, str]) -> str:
        """Hash exact provider receipt/accounting facts, including cost semantics."""
        preimage = {
            "schema": "tia.provider_usage.receipt-evidence.v2",
            "provider_id": str(entry["provider_id"]),
            "service_id": str(entry["service_id"]),
            "attempt_id": str(entry["idempotency_key"]),
            "provider_request_id": str(entry["provider_request_id"]),
            "provider_receipt_ref": str(entry["provider_receipt_ref"]),
            "actual_units": str(entry["actual_units"]),
            "actual_cost": str(entry["actual_cost"]),
            "cost_basis": str(entry["cost_basis"]),
            "currency": str(entry["currency"]),
        }
        encoded = json.dumps(preimage, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    @staticmethod
    def _provider_usage_receipt_digest_v1(entry: dict[str, str]) -> str:
        preimage = {
            "schema": "tia.provider_usage.receipt-evidence.v1",
            "provider_id": str(entry["provider_id"]),
            "service_id": str(entry["service_id"]),
            "attempt_id": str(entry["idempotency_key"]),
            "provider_request_id": str(entry["provider_request_id"]),
            "provider_receipt_ref": str(entry["provider_receipt_ref"]),
            "actual_units": str(entry["actual_units"]),
            "actual_cost": str(entry["actual_cost"]),
            "currency": str(entry["currency"]),
        }
        encoded = json.dumps(preimage, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    @staticmethod
    def _provider_usage_event_legacy_v2(entry: dict[str, str]) -> AuditEvent:
        """Reconstruct the prior v2 event for append-ack compatibility."""
        reason = {
            "schema": "tia.provider_usage.audit.v2",
            "source_event_id": str(entry["event_id"]),
            "task_id": str(entry["task_id"]),
            "provider_id": str(entry["provider_id"]),
            "service_id": str(entry["service_id"]),
            "tool_id": str(entry["tool_id"]),
            "attempt_id": str(entry["idempotency_key"]),
            "payload_digest": str(entry["payload_digest"]),
            "receipt_evidence_digest": ReconciliationOutboxRelay._provider_usage_receipt_digest_v1(entry),
            "actual_units": str(entry["actual_units"]),
            "actual_cost": str(entry["actual_cost"]),
            "currency": str(entry["currency"]),
        }
        usage_actions = {
            "usage_settled": "tia.provider_usage.settled",
            "reservation_recorded": "tia.provider_usage.reservation_recorded",
            "released_before_invocation": "tia.provider_usage.released_before_invocation",
        }
        action = usage_actions.get(entry["outcome"])
        if action is None:
            raise ValueError("unsupported provider usage audit outbox outcome")
        return AuditEvent(
            event_id=f"tia-provider-usage-outbox:{entry['event_id']}", actor_id=entry["actor_id"],
            action=action, resource_type="tia_provider_usage", resource_id=entry["reservation_id"],
            scope_key=f"business:{entry['business_id']}", outcome=entry["outcome"],
            reason=json.dumps(reason, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
            occurred_at=entry["created_at"], correlation_id=entry["correlation_id"],
        )

    @staticmethod
    def _provider_usage_event(entry: dict[str, str]) -> AuditEvent:
        """Build minimized cost-basis-aware Foundation event; raw provider tokens stay source-side."""
        required = (
            "event_id", "reservation_id", "group_id", "company_id", "business_id",
            "actor_id", "task_id", "correlation_id", "provider_id", "service_id",
            "tool_id", "idempotency_key", "payload_digest", "provider_request_id",
            "provider_receipt_ref", "actual_units", "actual_cost", "cost_basis", "currency",
            "outcome", "created_at",
        )
        if any(entry.get(key) is None or str(entry[key]).strip() == "" for key in required):
            raise ValueError("provider usage audit outbox row is missing immutable metadata")
        usage_actions = {
            "usage_settled": "tia.provider_usage.settled",
            "reservation_recorded": "tia.provider_usage.reservation_recorded",
            "released_before_invocation": "tia.provider_usage.released_before_invocation",
        }
        action = usage_actions.get(entry["outcome"])
        if action is None:
            raise ValueError("unsupported provider usage audit outbox outcome")
        reason = {
            "schema": "tia.provider_usage.audit.v3",
            "source_event_id": str(entry["event_id"]),
            "task_id": str(entry["task_id"]),
            "provider_id": str(entry["provider_id"]),
            "service_id": str(entry["service_id"]),
            "tool_id": str(entry["tool_id"]),
            "attempt_id": str(entry["idempotency_key"]),
            "payload_digest": str(entry["payload_digest"]),
            "receipt_evidence_digest": ReconciliationOutboxRelay._provider_usage_receipt_digest(entry),
            "actual_units": str(entry["actual_units"]),
            "actual_cost": str(entry["actual_cost"]),
            "cost_basis": str(entry["cost_basis"]),
            "currency": str(entry["currency"]),
        }
        return AuditEvent(
            event_id=f"tia-provider-usage-outbox:{entry['event_id']}", actor_id=entry["actor_id"],
            action=action, resource_type="tia_provider_usage", resource_id=entry["reservation_id"],
            scope_key=f"business:{entry['business_id']}", outcome=entry["outcome"],
            reason=json.dumps(reason, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
            occurred_at=entry["created_at"], correlation_id=entry["correlation_id"],
        )

    def _append_or_confirm_provider_usage_event(self, entry: dict[str, str]) -> None:
        """Append cost-basis-aware v3, while confirming exact prior v2/v1 events on replay."""
        event = self._provider_usage_event(entry)
        legacy_v2 = self._provider_usage_event_legacy_v2(entry)
        legacy_v1 = self._provider_usage_event_legacy(entry)
        try:
            self.foundation_repository.append_audit(event)
            return
        except Exception as append_error:
            existing = self.foundation_repository.list_audit_events(
                resource_type=event.resource_type, resource_id=event.resource_id,
            )
            matches = [item for item in existing if item.event_id == event.event_id]
            if len(matches) == 1 and matches[0] in (event, legacy_v2, legacy_v1):
                return
            raise RuntimeError(
                "Foundation provider-usage append was not confirmed; source outbox remains pending"
            ) from append_error

    def relay_provider_usage_pending(self, *, usage_outbox_store, limit: int = 100) -> int:
        """Relay atomically committed provider-settlement events to Foundation.

        The usage guard writes each event in the same SQLite transaction as
        SETTLED state. This method only transports and acknowledges it.
        """
        pending = getattr(usage_outbox_store, "pending_provider_usage_audit_outbox", None)
        acknowledge = getattr(usage_outbox_store, "acknowledge_provider_usage_audit_outbox", None)
        if not callable(pending) or not callable(acknowledge):
            raise TypeError("usage_outbox_store must expose pending and acknowledge methods")
        entries = pending(limit=limit)
        delivered = 0
        for entry in entries:
            self._append_or_confirm_provider_usage_event(entry)
            acknowledge(entry["event_id"])
            delivered += 1
        return delivered

    def relay_provider_usage_batch(
        self, *, usage_outbox_store, limit: int = 100,
    ) -> AuditOutboxRelayBatchResult:
        """Attempt each provider-usage event independently; cancellation propagates."""
        pending = getattr(usage_outbox_store, "pending_provider_usage_audit_outbox", None)
        acknowledge = getattr(usage_outbox_store, "acknowledge_provider_usage_audit_outbox", None)
        health_snapshot = getattr(usage_outbox_store, "provider_usage_audit_outbox_health", None)
        if not callable(pending) or not callable(acknowledge) or not callable(health_snapshot):
            raise TypeError("usage_outbox_store must expose pending, acknowledge and health methods")
        entries = pending(limit=limit)
        delivered = 0
        failed: list[str] = []
        for entry in entries:
            try:
                self._append_or_confirm_provider_usage_event(entry)
                acknowledge(entry["event_id"])
                delivered += 1
            except Exception:
                failed.append(entry["event_id"])
        health = health_snapshot()
        return AuditOutboxRelayBatchResult(
            attempted_count=len(entries),
            delivered_count=delivered,
            failed_event_ids=tuple(failed),
            pending_count=health[0],
            delivered_total=health[1],
            oldest_pending_at=health[2],
        )
