"""SQLite fixed-interval recurring event scheduler with explicit misfire policies."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import StrEnum
import json
import sqlite3
from typing import Mapping, Any
from .events import EventEnvelope
from .publisher import ContractAwarePublisher

class MisfirePolicy(StrEnum):
    SKIP="SKIP"
    COALESCE="COALESCE"
    CATCH_UP="CATCH_UP"

@dataclass(frozen=True,slots=True)
class RecurringSchedule:
    schedule_id: str
    business_id: str
    event_type: str
    payload: Mapping[str,Any]
    correlation_id: str
    interval_seconds: int
    next_run_at: datetime
    schema_version: int=1
    misfire_policy: MisfirePolicy=MisfirePolicy.COALESCE

@dataclass(frozen=True,slots=True)
class ScheduleTickResult:
    schedules_examined: int
    events_published: int
    occurrences_skipped: int
    still_due: int

def _utc(value):
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("schedule timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)

def _iso(value):
    return _utc(value).isoformat(timespec="microseconds")

class SQLiteRecurringScheduler:
    """Fixed-interval scheduler; no cron parser or background process is included."""
    def __init__(self,publisher: ContractAwarePublisher):
        if publisher is None: raise ValueError("publisher is required")
        self.publisher=publisher
        self.outbox=publisher.outbox
        self.db=self.outbox.db
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS platform_recurring_schedules("
            "schedule_id TEXT PRIMARY KEY,business_id TEXT NOT NULL,event_type TEXT NOT NULL,"
            "payload_json TEXT NOT NULL,correlation_id TEXT NOT NULL,schema_version INTEGER NOT NULL,"
            "interval_seconds INTEGER NOT NULL,next_run_at TEXT NOT NULL,misfire_policy TEXT NOT NULL,"
            "enabled INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL)"
        )
        self.db.execute("CREATE INDEX IF NOT EXISTS idx_recurring_schedules_due ON platform_recurring_schedules(enabled,next_run_at)")
        self.db.commit()

    def create(self,schedule: RecurringSchedule):
        if not schedule.schedule_id or len(schedule.schedule_id)>128: raise ValueError("invalid schedule_id")
        if not schedule.business_id or not schedule.event_type or not schedule.correlation_id:
            raise ValueError("business_id, event_type and correlation_id are required")
        if not isinstance(schedule.interval_seconds,int) or isinstance(schedule.interval_seconds,bool) or schedule.interval_seconds<1:
            raise ValueError("interval_seconds must be a positive integer")
        if schedule.schema_version<1: raise ValueError("schema_version must be positive")
        if not isinstance(schedule.misfire_policy,MisfirePolicy): raise ValueError("invalid misfire policy")
        next_run=_utc(schedule.next_run_at)
        try:
            payload_json=json.dumps(dict(schedule.payload),sort_keys=True,separators=(",",":"),allow_nan=False)
        except (TypeError,ValueError) as exc:
            raise ValueError("schedule payload must be finite JSON data") from exc
        sample=EventEnvelope(schedule.event_type,schedule.business_id,dict(schedule.payload),schedule.correlation_id,schedule.schema_version)
        self.publisher.registry.validate(sample)
        self.db.execute(
            "INSERT INTO platform_recurring_schedules(schedule_id,business_id,event_type,payload_json,correlation_id,schema_version,interval_seconds,next_run_at,misfire_policy,enabled,created_at) VALUES(?,?,?,?,?,?,?,?,?,1,?)",
            (schedule.schedule_id,schedule.business_id,schedule.event_type,payload_json,schedule.correlation_id,schedule.schema_version,schedule.interval_seconds,_iso(next_run),schedule.misfire_policy.value,_iso(datetime.now(timezone.utc)))
        )
        self.db.commit()

    def set_enabled(self,schedule_id: str,enabled: bool):
        if not isinstance(enabled,bool): raise ValueError("enabled must be boolean")
        cur=self.db.execute("UPDATE platform_recurring_schedules SET enabled=? WHERE schedule_id=?",(1 if enabled else 0,schedule_id))
        self.db.commit()
        return cur.rowcount==1

    def tick(self,*,now: datetime|None=None,limit: int=100,max_catch_up_per_schedule: int=10) -> ScheduleTickResult:
        instant=_utc(now or datetime.now(timezone.utc))
        if not isinstance(limit,int) or isinstance(limit,bool) or limit<1: raise ValueError("limit must be positive")
        if not isinstance(max_catch_up_per_schedule,int) or isinstance(max_catch_up_per_schedule,bool) or max_catch_up_per_schedule<1:
            raise ValueError("max_catch_up_per_schedule must be positive")
        examined=published=skipped=still_due=0
        with self.outbox.transaction():
            rows=self.db.execute(
                "SELECT * FROM platform_recurring_schedules WHERE enabled=1 AND next_run_at<=? ORDER BY next_run_at,schedule_id LIMIT ?",
                (_iso(instant),limit)
            ).fetchall()
            for row in rows:
                examined+=1
                scheduled=datetime.fromisoformat(row["next_run_at"]).astimezone(timezone.utc)
                interval=timedelta(seconds=row["interval_seconds"])
                elapsed=instant-scheduled
                due_count=int(elapsed.total_seconds()//row["interval_seconds"])+1
                policy=MisfirePolicy(row["misfire_policy"])
                payload=json.loads(row["payload_json"])
                if policy==MisfirePolicy.SKIP and scheduled<instant:
                    next_run=scheduled+interval*due_count
                    skipped+=due_count
                    count=0
                elif policy==MisfirePolicy.COALESCE:
                    occurrence=scheduled+interval*(due_count-1)
                    self._publish(row,payload,occurrence)
                    published+=1
                    skipped+=due_count-1
                    next_run=occurrence+interval
                    count=1
                else:
                    count=min(due_count,max_catch_up_per_schedule)
                    for index in range(count):
                        occurrence=scheduled+interval*index
                        self._publish(row,payload,occurrence)
                        published+=1
                    next_run=scheduled+interval*count
                    skipped+=0
                self.db.execute("UPDATE platform_recurring_schedules SET next_run_at=? WHERE schedule_id=?",(_iso(next_run),row["schedule_id"]))
                if next_run<=instant: still_due+=1
        return ScheduleTickResult(examined,published,skipped,still_due)

    def _publish(self,row,payload,occurrence):
        envelope=EventEnvelope(row["event_type"],row["business_id"],payload,row["correlation_id"],schema_version=row["schema_version"])
        key=f"schedule:{row['schedule_id']}:{_iso(occurrence)}"
        self.publisher.publish(envelope,idempotency_key=key,available_at=occurrence,commit=False)
