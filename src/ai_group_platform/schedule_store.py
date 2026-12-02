"""Provider-facing persistence boundary for recurring schedules."""
from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
import json
import hashlib
import sqlite3
from typing import Any, Mapping, Protocol, runtime_checkable


class MisfirePolicy(StrEnum):
    SKIP = "SKIP"
    COALESCE = "COALESCE"
    CATCH_UP = "CATCH_UP"


@dataclass(frozen=True, slots=True)
class RecurringSchedule:
    schedule_id: str
    business_id: str
    event_type: str
    payload: Mapping[str, Any]
    correlation_id: str
    interval_seconds: int
    next_run_at: datetime
    schema_version: int = 1
    misfire_policy: MisfirePolicy = MisfirePolicy.COALESCE


@dataclass(frozen=True, slots=True)
class DueSchedule:
    schedule_id: str
    business_id: str
    event_type: str
    payload: Mapping[str, Any]
    correlation_id: str
    schema_version: int
    interval_seconds: int
    next_run_at: datetime
    misfire_policy: MisfirePolicy


@dataclass(frozen=True, slots=True)
class ScheduleStatus:
    schedule_id: str
    business_id: str
    event_type: str
    interval_seconds: int
    next_run_at: datetime
    enabled: bool
    misfire_policy: MisfirePolicy


@dataclass(frozen=True, slots=True)
class ScheduleControlAction:
    schedule_id: str
    business_id: str
    actor_id: str
    enabled: bool
    reason_code: str
    occurred_at: datetime


@runtime_checkable
class RecurringScheduleStorePort(Protocol):
    """Schedule repository contract; transaction coordination is external."""

    def create(self, schedule: RecurringSchedule, *, created_at: datetime, enabled: bool = True) -> None: ...
    def set_enabled(self, schedule_id: str, enabled: bool) -> bool: ...
    def set_enabled_for_business(self, schedule_id: str, business_id: str, enabled: bool, *, actor_id: str, reason_code: str, idempotency_key: str, occurred_at: datetime) -> bool: ...
    def get_status_for_business(self, schedule_id: str, business_id: str) -> ScheduleStatus | None: ...
    def list_control_actions(self, schedule_id: str, business_id: str, *, limit: int = 50) -> tuple[ScheduleControlAction, ...]: ...
    def list_due(self, *, now: datetime, limit: int) -> list[DueSchedule]: ...
    def update_next_run(self, schedule_id: str, next_run_at: datetime) -> None: ...


class SQLiteRecurringScheduleStore:
    """SQLite reference adapter. Must share the outbox transaction connection."""

    def __init__(self, connection: sqlite3.Connection):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a caller-managed sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError(
                "recurring schedule schema initialization cannot run inside an active transaction"
            )
        self.db = connection
        self.db.row_factory = sqlite3.Row
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS platform_recurring_schedules("
            "schedule_id TEXT PRIMARY KEY,business_id TEXT NOT NULL,event_type TEXT NOT NULL,"
            "payload_json TEXT NOT NULL,correlation_id TEXT NOT NULL,schema_version INTEGER NOT NULL,"
            "interval_seconds INTEGER NOT NULL,next_run_at TEXT NOT NULL,misfire_policy TEXT NOT NULL,"
            "enabled INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL)"
        )
        self.db.execute(
            "CREATE INDEX IF NOT EXISTS idx_recurring_schedules_due "
            "ON platform_recurring_schedules(enabled,next_run_at)"
        )
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS platform_schedule_control_actions ("
            "action_id INTEGER PRIMARY KEY AUTOINCREMENT, schedule_id TEXT NOT NULL,"
            "business_id TEXT NOT NULL, actor_id TEXT NOT NULL, enabled INTEGER NOT NULL,"
            "reason_code TEXT NOT NULL, idempotency_key TEXT NOT NULL, occurred_at TEXT NOT NULL,"
            "request_digest TEXT NOT NULL, UNIQUE(schedule_id,idempotency_key))"
        )
        self.db.commit()

    @staticmethod
    def _iso(value: datetime) -> str:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("schedule timestamps must be timezone-aware")
        return value.astimezone(timezone.utc).isoformat(timespec="microseconds")

    def create(self, schedule: RecurringSchedule, *, created_at: datetime, enabled: bool = True) -> None:
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be boolean")
        payload_json = json.dumps(
            dict(schedule.payload), sort_keys=True, separators=(",", ":"), allow_nan=False
        )
        self.db.execute(
            "INSERT INTO platform_recurring_schedules(schedule_id,business_id,event_type,"
            "payload_json,correlation_id,schema_version,interval_seconds,next_run_at,"
            "misfire_policy,enabled,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (schedule.schedule_id, schedule.business_id, schedule.event_type, payload_json,
             schedule.correlation_id, schedule.schema_version, schedule.interval_seconds,
             self._iso(schedule.next_run_at), schedule.misfire_policy.value,
             1 if enabled else 0, self._iso(created_at)),
        )
        self.db.commit()

    def set_enabled(self, schedule_id: str, enabled: bool) -> bool:
        cur = self.db.execute(
            "UPDATE platform_recurring_schedules SET enabled=? WHERE schedule_id=?",
            (1 if enabled else 0, schedule_id),
        )
        self.db.commit()
        return cur.rowcount == 1

    def set_enabled_for_business(
        self, schedule_id: str, business_id: str, enabled: bool, *,
        actor_id: str, reason_code: str, idempotency_key: str, occurred_at: datetime,
    ) -> bool:
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be boolean")
        for name, value in (("schedule_id", schedule_id), ("business_id", business_id),
                            ("actor_id", actor_id), ("reason_code", reason_code),
                            ("idempotency_key", idempotency_key)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        occurred = self._iso(occurred_at)
        request_digest = hashlib.sha256(json.dumps({
            "schedule_id": schedule_id, "business_id": business_id,
            "enabled": enabled, "actor_id": actor_id, "reason_code": reason_code,
        }, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
        with self.db:
            previous = self.db.execute(
                "SELECT request_digest,enabled FROM platform_schedule_control_actions "
                "WHERE schedule_id=? AND idempotency_key=?",
                (schedule_id, idempotency_key),
            ).fetchone()
            if previous is not None:
                if previous["request_digest"] != request_digest:
                    raise ValueError("schedule control idempotency key was reused for a different request")
                return bool(previous["enabled"]) == enabled
            cur = self.db.execute(
                "UPDATE platform_recurring_schedules SET enabled=? "
                "WHERE schedule_id=? AND business_id=?",
                (1 if enabled else 0, schedule_id, business_id),
            )
            if cur.rowcount != 1:
                return False
            self.db.execute(
                "INSERT INTO platform_schedule_control_actions "
                "(schedule_id,business_id,actor_id,enabled,reason_code,idempotency_key,occurred_at,request_digest) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (schedule_id,business_id,actor_id,int(enabled),reason_code,idempotency_key,
                 occurred,request_digest),
            )
        return True

    def get_status_for_business(self, schedule_id: str, business_id: str) -> ScheduleStatus | None:
        if not isinstance(schedule_id, str) or not schedule_id.strip():
            raise ValueError("schedule_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        row = self.db.execute(
            "SELECT schedule_id,business_id,event_type,interval_seconds,next_run_at,enabled,misfire_policy "
            "FROM platform_recurring_schedules WHERE schedule_id=? AND business_id=?",
            (schedule_id, business_id),
        ).fetchone()
        if row is None:
            return None
        return ScheduleStatus(
            row["schedule_id"], row["business_id"], row["event_type"],
            row["interval_seconds"], datetime.fromisoformat(row["next_run_at"]),
            bool(row["enabled"]), MisfirePolicy(row["misfire_policy"]),
        )

    def list_control_actions(self, schedule_id: str, business_id: str, *, limit: int = 50) -> tuple[ScheduleControlAction, ...]:
        for name, value in (("schedule_id", schedule_id), ("business_id", business_id)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
            raise ValueError("control history limit must be between 1 and 100")
        rows = self.db.execute(
            "SELECT schedule_id,business_id,actor_id,enabled,reason_code,occurred_at "
            "FROM platform_schedule_control_actions WHERE schedule_id=? AND business_id=? "
            "ORDER BY action_id DESC LIMIT ?",
            (schedule_id, business_id, limit),
        ).fetchall()
        return tuple(ScheduleControlAction(
            row["schedule_id"], row["business_id"], row["actor_id"],
            bool(row["enabled"]), row["reason_code"], datetime.fromisoformat(row["occurred_at"]),
        ) for row in rows)

    def list_due(self, *, now: datetime, limit: int) -> list[DueSchedule]:
        rows = self.db.execute(
            "SELECT * FROM platform_recurring_schedules WHERE enabled=1 AND next_run_at<=? "
            "ORDER BY next_run_at,schedule_id LIMIT ?",
            (self._iso(now), limit),
        ).fetchall()
        return [
            DueSchedule(
                row["schedule_id"], row["business_id"], row["event_type"],
                json.loads(row["payload_json"]), row["correlation_id"], row["schema_version"],
                row["interval_seconds"], datetime.fromisoformat(row["next_run_at"]),
                MisfirePolicy(row["misfire_policy"]),
            )
            for row in rows
        ]

    def update_next_run(self, schedule_id: str, next_run_at: datetime) -> None:
        self.db.execute(
            "UPDATE platform_recurring_schedules SET next_run_at=? WHERE schedule_id=?",
            (self._iso(next_run_at), schedule_id),
        )
