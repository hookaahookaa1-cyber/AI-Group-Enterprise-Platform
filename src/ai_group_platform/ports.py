"""Provider-facing contracts for durable event delivery components.

These protocols describe the application-facing event boundary. They do not
claim that the current SQLite scheduler/worker composition is provider-neutral:
SQLiteConsumerInbox handlers still receive a SQLite connection, and the current
recurring scheduler still shares the outbox database transaction.
"""
from __future__ import annotations

from contextlib import AbstractContextManager
from datetime import datetime
from typing import Callable, Protocol, runtime_checkable

from .events import DeadLetterSummary, EventDelivery, EventEnvelope, EventStatus


@runtime_checkable
class TransactionBoundaryPort(Protocol):
    """Atomic transaction scope shared by participating persistence adapters."""

    def transaction(self) -> AbstractContextManager[object]: ...


@runtime_checkable
class EventOutboxPort(Protocol):
    """Durable, idempotent event delivery port."""

    def transaction(self) -> AbstractContextManager[object]: ...
    def publish(
        self, envelope: EventEnvelope, *, idempotency_key: str,
        available_at: datetime | None = None, commit: bool = True,
    ) -> bool: ...
    def cancel(self, event_id: str, *, commit: bool = True) -> bool: ...
    def claim(self, *, limit: int = 1, now: datetime | None = None) -> list[EventDelivery]: ...
    def acknowledge(
        self, event_id: str, claim_token: str, *, now: datetime | None = None,
    ) -> bool: ...
    def retry(
        self, event_id: str, *, claim_token: str, error_code: str,
        now: datetime | None = None,
    ) -> EventStatus: ...
    def get(self, event_id: str) -> EventDelivery | None: ...
    def list_dead_letters(
        self, *, limit: int = 100, business_id: str | None = None,
    ) -> tuple[DeadLetterSummary, ...]: ...


@runtime_checkable
class ConsumerInboxPort(Protocol):
    """Idempotent consumer boundary.

    The handler callback currently receives a SQLite connection in the
    reference adapter. A future cross-database handler contract must replace
    that callback argument with a provider-neutral unit-of-work interface.
    """

    def process_once(
        self, consumer_name: str, envelope: EventEnvelope,
        handler: Callable[..., None],
    ) -> bool: ...
    def was_processed(self, consumer_name: str, event_id: str) -> bool: ...


@runtime_checkable
class EventPublisherPort(Protocol):
    """Validated application event publication boundary."""

    def publish(
        self, envelope: EventEnvelope, *, idempotency_key: str,
        available_at: datetime | None = None, commit: bool = True,
    ) -> bool: ...
