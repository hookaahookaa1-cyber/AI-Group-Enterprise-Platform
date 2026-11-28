"""Bounded outbox worker for confirmed SLA breach → internal incident events."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from ai_group_platform.events import EventStatus, SQLiteEventOutbox
from .sla_incident_linkage import SLABreachIncidentEventHandler


@dataclass(frozen=True, slots=True)
class SLAIncidentWorkerBatchResult:
    claimed: int
    acknowledged: int
    retried: int
    dead_lettered: int


class SLAIncidentOutboxWorker:
    """Process only the SLA incident event contract; rely on inbox replay safety."""
    def __init__(self, *, outbox: SQLiteEventOutbox,
                 handler: SLABreachIncidentEventHandler, clock):
        if not isinstance(outbox, SQLiteEventOutbox):
            raise TypeError("SQLiteEventOutbox is required")
        if not isinstance(handler, SLABreachIncidentEventHandler):
            raise TypeError("SLABreachIncidentEventHandler is required")
        self.outbox = outbox
        self.handler = handler
        self.clock = clock

    def process_once(self, *, limit: int = 10) -> SLAIncidentWorkerBatchResult:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("worker batch limit must be between 1 and 100")
        now = datetime.fromisoformat(self.clock().replace("Z", "+00:00"))
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("worker clock must be timezone-aware")
        deliveries = self.outbox.claim(limit=limit, now=now.astimezone(timezone.utc))
        acknowledged = retried = dead_lettered = 0
        for delivery in deliveries:
            token = delivery.claim_token
            if not token:
                continue
            try:
                if delivery.envelope.event_type != "operations.sla.breach.confirmed":
                    raise ValueError("UNSUPPORTED_EVENT_TYPE")
                self.handler.handle(delivery.envelope)
                if self.outbox.acknowledge(delivery.envelope.event_id, token, now=now):
                    acknowledged += 1
            except Exception as exc:
                error_code = type(exc).__name__.upper()
                status = self.outbox.retry(
                    delivery.envelope.event_id, claim_token=token,
                    error_code=error_code, now=now,
                )
                if status == EventStatus.DEAD_LETTER:
                    dead_lettered += 1
                else:
                    retried += 1
        return SLAIncidentWorkerBatchResult(
            claimed=len(deliveries), acknowledged=acknowledged,
            retried=retried, dead_lettered=dead_lettered,
        )
