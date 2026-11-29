"""Idempotent relay for the TIA reconciliation transactional audit outbox.

The Foundation audit repository is the delivery anchor. An outbox row is
acknowledged only after append succeeds or an exact event-ID match proves a
previous append succeeded before a process interruption.
"""
from __future__ import annotations

from group_foundation.models import Scope
from group_foundation.repository import AuditEvent, RegistryRepository


class ReconciliationOutboxRelay:
    """Deliver payload-free reconciliation events to Foundation exactly once."""

    RESOURCE_TYPE = "tia_provider_reconciliation"

    def __init__(self, *, outbox_store, foundation_repository: RegistryRepository) -> None:
        if not callable(getattr(outbox_store, "pending_audit_outbox", None)):
            raise TypeError("outbox_store must expose pending_audit_outbox")
        if not callable(getattr(outbox_store, "acknowledge_audit_outbox", None)):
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
            occurred_at=entry["created_at"],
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
                resource_type=self.RESOURCE_TYPE, resource_id=event.resource_id,
            )
            match = next((item for item in existing if item.event_id == event.event_id), None)
            if match is None or match != event:
                raise RuntimeError(
                    "Foundation audit append was not confirmed; outbox remains pending"
                ) from append_error

    def relay_pending(self, *, limit: int = 100) -> int:
        """Relay a bounded batch and acknowledge only confirmed Foundation events."""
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
