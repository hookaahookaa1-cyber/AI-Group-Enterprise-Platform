"""Deterministic one-batch event worker; intentionally no background thread."""
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Mapping

from .consumer_uow import ConsumerUnitOfWorkPort
from .events import EventEnvelope, EventStatus
from .ports import ConsumerInboxPort, EventOutboxPort
from .health import MetricRegistry


EventHandler = Callable[[ConsumerUnitOfWorkPort, EventEnvelope], None]


@dataclass(frozen=True, slots=True)
class WorkerRun:
    claimed: int
    acknowledged: int
    retried: int
    dead_lettered: int
    duplicate_skipped: int
    stale_claims: int


class EventWorker:
    """Runs one bounded batch with lease-aware ack/retry and inbox deduplication."""

    def __init__(self, consumer_name: str, outbox: EventOutboxPort,
                 inbox: ConsumerInboxPort, handlers: Mapping[str, EventHandler],
                 metrics: MetricRegistry | None = None):
        if not consumer_name or len(consumer_name) > 128:
            raise ValueError("consumer_name is required and must be <=128 characters")
        if outbox is None or inbox is None:
            raise ValueError("outbox and inbox are required")
        self.consumer_name = consumer_name
        self.outbox = outbox
        self.inbox = inbox
        self.handlers = dict(handlers)
        self.metrics = metrics
        if any(not key or not callable(handler) for key, handler in self.handlers.items()):
            raise ValueError("every event type must have a callable handler")

    def run_once(self, *, limit=1, now: datetime | None = None) -> WorkerRun:
        deliveries = self.outbox.claim(limit=limit, now=now)
        acked = retried = dead = duplicates = stale = 0
        for delivery in deliveries:
            event = delivery.envelope
            handler = self.handlers.get(event.event_type)
            if handler is None:
                error_code = "NO_HANDLER"
            else:
                try:
                    processed = self.inbox.process_once(self.consumer_name, event, handler)
                    if self.outbox.acknowledge(event.event_id, delivery.claim_token, now=now):
                        acked += 1
                        if not processed:
                            duplicates += 1
                    else:
                        stale += 1
                    continue
                except Exception:
                    error_code = "HANDLER_ERROR"
            try:
                status = self.outbox.retry(
                    event.event_id, claim_token=delivery.claim_token,
                    error_code=error_code, now=now,
                )
                if status == EventStatus.DEAD_LETTER:
                    dead += 1
                else:
                    retried += 1
            except ValueError:
                stale += 1
        result = WorkerRun(len(deliveries), acked, retried, dead, duplicates, stale)
        if self.metrics is not None:
            for outcome, count in (
                ("claimed", result.claimed), ("acknowledged", result.acknowledged),
                ("retried", result.retried), ("dead_lettered", result.dead_lettered),
                ("duplicate_skipped", result.duplicate_skipped), ("stale_claims", result.stale_claims),
            ):
                if count:
                    self.metrics.increment(
                        "event_worker.operations", count,
                        labels={"service": "event-worker", "outcome": outcome},
                    )
        return result
