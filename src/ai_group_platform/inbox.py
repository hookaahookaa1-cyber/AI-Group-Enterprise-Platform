"""Transactional consumer inbox with provider-neutral handler unit of work."""
from datetime import datetime, timezone
import sqlite3
from typing import Callable

from .unit_of_work import UnitOfWorkFactoryPort, SQLiteRepositoryUnitOfWorkFactory
from .events import EventEnvelope


class InboxError(RuntimeError):
    pass


ConsumerHandler = Callable[[object, EventEnvelope], None]


class SQLiteConsumerInbox:
    """Deduplicates deliveries in the same transaction as repository writes.

    Handlers receive a repository-only unit of work, never a SQLite connection.
    Repositories registered with the SQLite unit-of-work factory must share
    this inbox's connection and must not commit independently. External side
    effects must be emitted through an outbox after commit.
    """

    def __init__(self, connection: sqlite3.Connection, *,
                 unit_of_work_factory: UnitOfWorkFactoryPort | None = None):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a caller-managed sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError(
                "consumer inbox schema initialization cannot run inside an active transaction"
            )
        self.db = connection
        factory = unit_of_work_factory or SQLiteRepositoryUnitOfWorkFactory(connection)
        if getattr(factory, "connection", None) is not connection:
            raise ValueError(
                "SQLite consumer inbox and unit-of-work factory must use the exact same connection"
            )
        self.unit_of_work_factory = factory
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS platform_consumer_inbox("
            "consumer_name TEXT NOT NULL,event_id TEXT NOT NULL,business_id TEXT NOT NULL,"
            "processed_at TEXT NOT NULL,PRIMARY KEY(consumer_name,event_id))"
        )
        self.db.execute(
            "CREATE INDEX IF NOT EXISTS idx_consumer_inbox_business "
            "ON platform_consumer_inbox(business_id,processed_at)"
        )
        self.db.commit()

    def process_once(self, consumer_name: str, envelope: EventEnvelope,
                     handler: ConsumerHandler) -> bool:
        if not consumer_name or len(consumer_name) > 128:
            raise ValueError("consumer_name is required and must be <=128 characters")
        if not callable(handler):
            raise TypeError("handler must be callable")
        if self.db.in_transaction:
            raise InboxError("consumer inbox cannot start inside a caller-owned transaction")
        try:
            with self.unit_of_work_factory.transaction() as unit_of_work:
                cur = self.db.execute(
                    "INSERT OR IGNORE INTO platform_consumer_inbox"
                    "(consumer_name,event_id,business_id,processed_at) VALUES(?,?,?,?)",
                    (consumer_name, envelope.event_id, envelope.business_id,
                     datetime.now(timezone.utc).isoformat(timespec="microseconds")),
                )
                if cur.rowcount == 0:
                    raise _DuplicateDelivery()
                handler(unit_of_work, envelope)
            return True
        except _DuplicateDelivery:
            return False

    def was_processed(self, consumer_name: str, event_id: str) -> bool:
        row = self.db.execute(
            "SELECT 1 FROM platform_consumer_inbox WHERE consumer_name=? AND event_id=?",
            (consumer_name, event_id),
        ).fetchone()
        return row is not None


class _DuplicateDelivery(Exception):
    """Internal rollback signal for an already-processed event."""
