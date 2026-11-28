"""Recurring event scheduler using a replaceable schedule repository."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from .events import EventEnvelope
from .ports import EventOutboxPort, TransactionBoundaryPort
from .publisher import ContractAwarePublisher
from .schedule_store import (
    MisfirePolicy,
    RecurringSchedule,
    RecurringScheduleStorePort,
    SQLiteRecurringScheduleStore,
)


@dataclass(frozen=True, slots=True)
class ScheduleTickResult:
    schedules_examined: int
    events_published: int
    occurrences_skipped: int
    still_due: int


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("schedule timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def _iso(value: datetime) -> str:
    return _utc(value).isoformat(timespec="microseconds")


class SQLiteTransactionBoundary:
    """Compatibility boundary for the current shared SQLite outbox transaction."""

    def __init__(self, outbox: EventOutboxPort):
        self.outbox = outbox

    def transaction(self):
        return self.outbox.transaction()


class RecurringScheduler:
    """Fixed-interval scheduler with replaceable persistence and transaction ports.

    The schedule store and publisher/outbox must participate in the same atomic
    transaction boundary for tick() to preserve schedule-advance/outbox atomicity.
    The default SQLite composition satisfies this by sharing one connection.
    """

    def __init__(
        self,
        publisher: ContractAwarePublisher,
        schedule_store: RecurringScheduleStorePort | None = None,
        transaction_boundary: TransactionBoundaryPort | None = None,
    ):
        if publisher is None:
            raise ValueError("publisher is required")
        self.publisher = publisher
        self.store = schedule_store or SQLiteRecurringScheduleStore(publisher.outbox.db)
        # Transitional compatibility for existing SQLite health probes and
        # scheduling helpers. New scheduler logic uses the store port only.
        self.db = getattr(self.store, "db", None)
        self.transaction_boundary = transaction_boundary or SQLiteTransactionBoundary(publisher.outbox)
        if isinstance(self.store, SQLiteRecurringScheduleStore) and self.store.db is not publisher.outbox.db:
            raise ValueError("SQLite schedule store must share the outbox connection")

    def create(self, schedule: RecurringSchedule, *, enabled: bool = True):
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be boolean")
        if not schedule.schedule_id or len(schedule.schedule_id) > 128:
            raise ValueError("invalid schedule_id")
        if not schedule.business_id or not schedule.event_type or not schedule.correlation_id:
            raise ValueError("business_id, event_type and correlation_id are required")
        if not isinstance(schedule.interval_seconds, int) or isinstance(schedule.interval_seconds, bool) or schedule.interval_seconds < 1:
            raise ValueError("interval_seconds must be a positive integer")
        if schedule.schema_version < 1:
            raise ValueError("schema_version must be positive")
        if not isinstance(schedule.misfire_policy, MisfirePolicy):
            raise ValueError("invalid misfire policy")
        next_run = _utc(schedule.next_run_at)
        try:
            import json
            json.dumps(dict(schedule.payload), sort_keys=True, separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError("schedule payload must be finite JSON data") from exc
        sample = EventEnvelope(
            schedule.event_type, schedule.business_id, dict(schedule.payload),
            schedule.correlation_id, schedule.schema_version,
        )
        self.publisher.registry.validate(sample)
        normalized = RecurringSchedule(
            schedule.schedule_id, schedule.business_id, schedule.event_type,
            dict(schedule.payload), schedule.correlation_id, schedule.interval_seconds,
            next_run, schedule.schema_version, schedule.misfire_policy,
        )
        self.store.create(normalized, created_at=datetime.now(timezone.utc), enabled=enabled)

    def set_enabled(self, schedule_id: str, enabled: bool):
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be boolean")
        return self.store.set_enabled(schedule_id, enabled)

    def set_enabled_for_business(
        self, schedule_id: str, business_id: str, enabled: bool, *,
        actor_id: str, reason_code: str, idempotency_key: str, occurred_at: datetime,
    ) -> bool:
        """Audited, idempotent state change constrained to the persisted Business."""
        if not isinstance(schedule_id, str) or not schedule_id.strip():
            raise ValueError("schedule_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be boolean")
        return self.store.set_enabled_for_business(
            schedule_id, business_id, enabled, actor_id=actor_id,
            reason_code=reason_code, idempotency_key=idempotency_key,
            occurred_at=occurred_at,
        )

    def get_schedule_status(self, schedule_id: str, business_id: str):
        """Read schedule metadata for one exact Business, without payload data."""
        return self.store.get_status_for_business(schedule_id, business_id)

    def list_control_actions(self, schedule_id: str, business_id: str, *, limit: int = 50):
        """Return bounded schedule-control metadata for one exact Business."""
        return self.store.list_control_actions(schedule_id, business_id, limit=limit)

    def tick(
        self, *, now: datetime | None = None, limit: int = 100,
        max_catch_up_per_schedule: int = 10,
    ) -> ScheduleTickResult:
        instant = _utc(now or datetime.now(timezone.utc))
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("limit must be positive")
        if not isinstance(max_catch_up_per_schedule, int) or isinstance(max_catch_up_per_schedule, bool) or max_catch_up_per_schedule < 1:
            raise ValueError("max_catch_up_per_schedule must be positive")
        examined = published = skipped = still_due = 0
        with self.transaction_boundary.transaction():
            rows = self.store.list_due(now=instant, limit=limit)
            for row in rows:
                examined += 1
                scheduled = _utc(row.next_run_at)
                interval = timedelta(seconds=row.interval_seconds)
                due_count = int((instant - scheduled).total_seconds() // row.interval_seconds) + 1
                if row.misfire_policy == MisfirePolicy.SKIP and scheduled < instant:
                    next_run = scheduled + interval * due_count
                    skipped += due_count
                elif row.misfire_policy == MisfirePolicy.COALESCE:
                    occurrence = scheduled + interval * (due_count - 1)
                    self._publish(row, occurrence)
                    published += 1
                    skipped += due_count - 1
                    next_run = occurrence + interval
                else:
                    count = min(due_count, max_catch_up_per_schedule)
                    for index in range(count):
                        self._publish(row, scheduled + interval * index)
                        published += 1
                    next_run = scheduled + interval * count
                self.store.update_next_run(row.schedule_id, next_run)
                if next_run <= instant:
                    still_due += 1
        return ScheduleTickResult(examined, published, skipped, still_due)

    def _publish(self, row, occurrence: datetime):
        envelope = EventEnvelope(
            row.event_type, row.business_id, row.payload, row.correlation_id,
            schema_version=row.schema_version, occurred_at=occurrence,
        )
        key = f"schedule:{row.schedule_id}:{_iso(occurrence)}"
        self.publisher.publish(envelope, idempotency_key=key, available_at=occurrence, commit=False)


# Backward-compatible public name retained for existing imports.
SQLiteRecurringScheduler = RecurringScheduler
