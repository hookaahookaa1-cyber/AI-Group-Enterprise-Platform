"""SQLite transactional consumer inbox for idempotent local event handling."""
from datetime import datetime, timezone
import sqlite3
from typing import Callable
from .events import EventEnvelope

class InboxError(RuntimeError):
    pass

class SQLiteConsumerInbox:
    """Deduplicates deliveries and commits handler DB writes with the inbox marker.

    Handlers must perform only writes on the supplied connection. External side
    effects must be emitted through an outbox after commit; they are not atomic
    with this local inbox transaction.
    """
    def __init__(self, connection: sqlite3.Connection):
        self.db=connection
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
                     handler: Callable[[sqlite3.Connection,EventEnvelope],None]) -> bool:
        if not consumer_name or len(consumer_name)>128:
            raise ValueError("consumer_name is required and must be <=128 characters")
        if not callable(handler):
            raise TypeError("handler must be callable")
        if self.db.in_transaction:
            raise InboxError("consumer inbox cannot start inside a caller-owned transaction")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            cur=self.db.execute(
                "INSERT OR IGNORE INTO platform_consumer_inbox"
                "(consumer_name,event_id,business_id,processed_at) VALUES(?,?,?,?)",
                (consumer_name,envelope.event_id,envelope.business_id,
                 datetime.now(timezone.utc).isoformat(timespec="microseconds"))
            )
            if cur.rowcount==0:
                self.db.rollback()
                return False
            handler(self.db,envelope)
            self.db.commit()
            return True
        except Exception:
            self.db.rollback()
            raise

    def was_processed(self,consumer_name: str,event_id: str) -> bool:
        row=self.db.execute(
            "SELECT 1 FROM platform_consumer_inbox WHERE consumer_name=? AND event_id=?",
            (consumer_name,event_id)
        ).fetchone()
        return row is not None
