"""Broker publication value objects and provider-neutral delivery relay."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol, runtime_checkable

from .events import EventEnvelope, EventStatus
from .ports import EventBrokerPublisherPort, EventDeliveryQueuePort


@dataclass(frozen=True, slots=True)
class BrokerPublishReceipt:
    """Evidence that a broker accepted a message; not proof of consumer processing."""

    message_id: str
    accepted_at: datetime
    duplicate: bool = False

    def __post_init__(self):
        if not isinstance(self.message_id, str) or not self.message_id.strip():
            raise ValueError("message_id is required")
        if not isinstance(self.accepted_at, datetime) or self.accepted_at.tzinfo is None or self.accepted_at.utcoffset() is None:
            raise ValueError("accepted_at must be timezone-aware")
        if not isinstance(self.duplicate, bool):
            raise ValueError("duplicate must be boolean")


@dataclass(frozen=True, slots=True)
class RelayRun:
    claimed: int
    published: int
    retried: int
    dead_lettered: int
    stale_claims: int


class OutboxRelay:
    """Moves durable outbox events to a broker with at-least-once semantics.

    A stable event_id is used as the broker message_id. If broker acceptance
    succeeds but local acknowledgement is lost, the relay may publish again.
    Broker-side deduplication is useful but not assumed; downstream consumers
    must still deduplicate by event_id through their transactional inbox.
    """

    def __init__(self, source: EventDeliveryQueuePort, broker: EventBrokerPublisherPort):
        if source is None or broker is None:
            raise ValueError("source delivery queue and broker publisher are required")
        self.source = source
        self.broker = broker

    def run_once(self, *, limit: int = 100, now: datetime | None = None) -> RelayRun:
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1 or limit > 1000:
            raise ValueError("relay limit must be between 1 and 1000")
        deliveries = self.source.claim(limit=limit, now=now)
        published = retried = dead = stale = 0
        for delivery in deliveries:
            event = delivery.envelope
            try:
                receipt = self.broker.publish(event, message_id=event.event_id)
                if not isinstance(receipt, BrokerPublishReceipt) or receipt.message_id != event.event_id:
                    raise ValueError("broker returned an invalid publication receipt")
            except Exception:
                try:
                    status = self.source.retry(
                        event.event_id, claim_token=delivery.claim_token,
                        error_code="BROKER_PUBLISH_FAILED", now=now,
                    )
                    if status == EventStatus.DEAD_LETTER:
                        dead += 1
                    else:
                        retried += 1
                except ValueError:
                    stale += 1
                continue

            if self.source.acknowledge(event.event_id, delivery.claim_token, now=now):
                published += 1
            else:
                stale += 1

        return RelayRun(len(deliveries), published, retried, dead, stale)
