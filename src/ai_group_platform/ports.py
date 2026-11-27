"""Provider-facing contracts for event persistence and delivery.

The transactional outbox records application events. A delivery queue claims
messages for a worker or an outbox relay. These are separate ports so a durable
database outbox can feed a replaceable broker without coupling application
handlers to a broker SDK.
"""
from __future__ import annotations

from contextlib import AbstractContextManager
from datetime import datetime
from typing import TYPE_CHECKING, Callable, Protocol, runtime_checkable

from .consumer_uow import ConsumerUnitOfWorkPort

if TYPE_CHECKING:
    from .broker import BrokerPublishReceipt

from .events import DeadLetterSummary, EventDelivery, EventEnvelope, EventStatus


@runtime_checkable
class TransactionBoundaryPort(Protocol):
    """Atomic transaction scope shared by participating persistence adapters."""

    def transaction(self) -> AbstractContextManager[object]: ...


@runtime_checkable
class EventOutboxPort(Protocol):
    """Transactional, idempotent application event persistence boundary."""

    def transaction(self) -> AbstractContextManager[object]: ...
    def publish(
        self, envelope: EventEnvelope, *, idempotency_key: str,
        available_at: datetime | None = None, commit: bool = True,
    ) -> bool: ...
    def cancel(self, event_id: str, *, commit: bool = True) -> bool: ...
    def get(self, event_id: str) -> EventDelivery | None: ...
    def list_dead_letters(
        self, *, limit: int = 100, business_id: str | None = None,
    ) -> tuple[DeadLetterSummary, ...]: ...


@runtime_checkable
class EventDeliveryQueuePort(Protocol):
    """Lease-aware at-least-once delivery queue consumed by workers or relays."""

    def claim(self, *, limit: int = 1, now: datetime | None = None) -> list[EventDelivery]: ...
    def acknowledge(
        self, event_id: str, claim_token: str, *, now: datetime | None = None,
    ) -> bool: ...
    def retry(
        self, event_id: str, *, claim_token: str, error_code: str,
        now: datetime | None = None,
    ) -> EventStatus: ...


@runtime_checkable
class ConsumerInboxPort(Protocol):
    """Idempotent consumer boundary; handlers receive a repository-only UoW."""

    def process_once(
        self, consumer_name: str, envelope: EventEnvelope,
        handler: Callable[[ConsumerUnitOfWorkPort, EventEnvelope], None],
    ) -> bool: ...
    def was_processed(self, consumer_name: str, event_id: str) -> bool: ...


@runtime_checkable
class EventPublisherPort(Protocol):
    """Validated application event publication boundary."""

    def publish(
        self, envelope: EventEnvelope, *, idempotency_key: str,
        available_at: datetime | None = None, commit: bool = True,
    ) -> bool: ...


@runtime_checkable
class EventBrokerPublisherPort(Protocol):
    """Provider adapter that publishes a stable message ID to an external broker."""

    def publish(self, envelope: EventEnvelope, *, message_id: str) -> BrokerPublishReceipt: ...
