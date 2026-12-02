"""Deterministic one-batch event worker; intentionally no background thread."""
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import RLock
import sqlite3
from typing import Callable, Mapping

from .consumer_uow import ConsumerUnitOfWorkPort
from .events import EventEnvelope, EventStatus
from .ports import ConsumerInboxPort, EventDeliveryQueuePort
from .health import MetricRegistry


EventHandler = Callable[[ConsumerUnitOfWorkPort, EventEnvelope], None]


@dataclass(frozen=True, slots=True)
class WorkerHeartbeat:
    last_completed_at: datetime | None
    completed_runs: int
    last_claimed: int
    last_acknowledged: int
    last_retried: int
    last_dead_lettered: int


class WorkerHeartbeatTracker:
    """Process-local completion heartbeat; it is not an external process supervisor."""
    def __init__(self):
        self._lock = RLock()
        self._heartbeat = WorkerHeartbeat(None, 0, 0, 0, 0, 0)

    def record(self, completed_at: datetime, result: "WorkerRun") -> WorkerHeartbeat:
        if completed_at.tzinfo is None or completed_at.utcoffset() is None:
            raise ValueError("completed_at must be timezone-aware")
        with self._lock:
            self._heartbeat = WorkerHeartbeat(
                completed_at.astimezone(timezone.utc),
                self._heartbeat.completed_runs + 1,
                result.claimed, result.acknowledged, result.retried, result.dead_lettered,
            )
            return self._heartbeat

    def snapshot(self) -> WorkerHeartbeat:
        with self._lock:
            return self._heartbeat



class SQLiteWorkerHeartbeatStore:
    """Durable, metadata-only completion heartbeat for one stable worker ID."""
    def __init__(self, db: sqlite3.Connection, worker_id: str):
        if db is None:
            raise ValueError("database connection is required")
        if not isinstance(worker_id, str) or not worker_id.strip() or len(worker_id) > 128:
            raise ValueError("worker_id is required and must be <=128 characters")
        if db.in_transaction:
            raise RuntimeError(
                "worker heartbeat schema initialization cannot run inside an active transaction"
            )
        self.db = db
        self.worker_id = worker_id
        self.db.row_factory = sqlite3.Row
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS platform_worker_heartbeats (
                worker_id TEXT PRIMARY KEY,
                last_completed_at TEXT NOT NULL,
                completed_runs INTEGER NOT NULL CHECK(completed_runs >= 1),
                last_claimed INTEGER NOT NULL CHECK(last_claimed >= 0),
                last_acknowledged INTEGER NOT NULL CHECK(last_acknowledged >= 0),
                last_retried INTEGER NOT NULL CHECK(last_retried >= 0),
                last_dead_lettered INTEGER NOT NULL CHECK(last_dead_lettered >= 0)
            )
        """)
        self.db.commit()

    def record(self, completed_at: datetime, result: "WorkerRun") -> WorkerHeartbeat:
        if completed_at.tzinfo is None or completed_at.utcoffset() is None:
            raise ValueError("completed_at must be timezone-aware")
        timestamp = completed_at.astimezone(timezone.utc).isoformat(timespec="microseconds")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.db.execute("""
                INSERT INTO platform_worker_heartbeats (
                    worker_id, last_completed_at, completed_runs, last_claimed,
                    last_acknowledged, last_retried, last_dead_lettered
                ) VALUES (?, ?, 1, ?, ?, ?, ?)
                ON CONFLICT(worker_id) DO UPDATE SET
                    last_completed_at=excluded.last_completed_at,
                    completed_runs=platform_worker_heartbeats.completed_runs + 1,
                    last_claimed=excluded.last_claimed,
                    last_acknowledged=excluded.last_acknowledged,
                    last_retried=excluded.last_retried,
                    last_dead_lettered=excluded.last_dead_lettered
            """, (self.worker_id, timestamp, result.claimed, result.acknowledged,
                  result.retried, result.dead_lettered))
            self.db.commit()
        except BaseException:
            if self.db.in_transaction:
                self.db.rollback()
            raise
        return self.snapshot()

    def snapshot(self) -> WorkerHeartbeat:
        row = self.db.execute(
            "SELECT last_completed_at, completed_runs, last_claimed, "
            "last_acknowledged, last_retried, last_dead_lettered "
            "FROM platform_worker_heartbeats WHERE worker_id=?",
            (self.worker_id,),
        ).fetchone()
        if row is None:
            return WorkerHeartbeat(None, 0, 0, 0, 0, 0)
        return WorkerHeartbeat(
            datetime.fromisoformat(row["last_completed_at"]),
            int(row["completed_runs"]), int(row["last_claimed"]),
            int(row["last_acknowledged"]), int(row["last_retried"]),
            int(row["last_dead_lettered"]),
        )


@dataclass(frozen=True, slots=True)
class WorkerRun:
    claimed: int
    acknowledged: int
    retried: int
    dead_lettered: int
    duplicate_skipped: int
    stale_claims: int


class EventWorker:
    """Consumes a delivery queue using a transactional inbox and repository UoW."""

    def __init__(self, consumer_name: str, queue: EventDeliveryQueuePort,
                 inbox: ConsumerInboxPort, handlers: Mapping[str, EventHandler],
                 metrics: MetricRegistry | None = None,
                 heartbeat: WorkerHeartbeatTracker | None = None):
        if not consumer_name or len(consumer_name) > 128:
            raise ValueError("consumer_name is required and must be <=128 characters")
        if queue is None or inbox is None:
            raise ValueError("queue and inbox are required")
        self.consumer_name = consumer_name
        self.queue = queue
        # Backward-compatible attribute; the worker depends only on the queue port.
        self.outbox = queue
        self.inbox = inbox
        self.handlers = dict(handlers)
        self.metrics = metrics
        self.heartbeat = heartbeat
        if any(not key or not callable(handler) for key, handler in self.handlers.items()):
            raise ValueError("every event type must have a callable handler")

    def run_once(self, *, limit=1, now: datetime | None = None) -> WorkerRun:
        deliveries = self.queue.claim(limit=limit, now=now)
        acked = retried = dead = duplicates = stale = 0
        for delivery in deliveries:
            event = delivery.envelope
            handler = self.handlers.get(event.event_type)
            if handler is None:
                error_code = "NO_HANDLER"
            else:
                try:
                    processed = self.inbox.process_once(self.consumer_name, event, handler)
                    if self.queue.acknowledge(event.event_id, delivery.claim_token, now=now):
                        acked += 1
                        if not processed:
                            duplicates += 1
                    else:
                        stale += 1
                    continue
                except Exception:
                    error_code = "HANDLER_ERROR"
            try:
                status = self.queue.retry(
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
        if self.heartbeat is not None:
            completed_at = now or datetime.now(timezone.utc)
            self.heartbeat.record(completed_at, result)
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
