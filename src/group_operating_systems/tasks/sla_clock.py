"""Governed SLA clock pause/resume with append-only pause interval history."""
from __future__ import annotations

import math
import sqlite3
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Callable

from group_foundation.trusted_identity import TrustedRequestContext
from .sla_models import SLAStatus
from .sla_repository import SQLiteSLARepository, SLARecordNotFound


class SLAClockControlError(RuntimeError):
    pass


class SLAClockControlConflict(SLAClockControlError):
    pass


@dataclass(frozen=True, slots=True)
class SLAPauseInterval:
    pause_id: str
    sla_id: str
    business_id: str
    paused_at: str
    resumed_at: str | None
    pause_reason: str
    resume_reason: str
    paused_by: str
    resumed_by: str | None
    pause_idempotency_key: str
    resume_idempotency_key: str | None
    version: int = 1


class SQLiteSLAPauseIntervalRepository:
    """Pause history shares the SLA repository's connection and transaction."""
    def __init__(self, connection: sqlite3.Connection):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A shared sqlite3.Connection is required")
        self.db = connection
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS operations_sla_pause_intervals (
            pause_id TEXT PRIMARY KEY, sla_id TEXT NOT NULL, business_id TEXT NOT NULL,
            paused_at TEXT NOT NULL, resumed_at TEXT, pause_reason TEXT NOT NULL,
            resume_reason TEXT NOT NULL, paused_by TEXT NOT NULL, resumed_by TEXT,
            pause_idempotency_key TEXT NOT NULL UNIQUE, resume_idempotency_key TEXT UNIQUE,
            version INTEGER NOT NULL)""")
        self.db.execute("CREATE INDEX IF NOT EXISTS idx_sla_pause_open ON operations_sla_pause_intervals(sla_id,resumed_at)")

    @staticmethod
    def _from(row):
        return SLAPauseInterval(*tuple(row))

    def get_open(self, sla_id: str):
        row = self.db.execute(
            "SELECT * FROM operations_sla_pause_intervals WHERE sla_id=? AND resumed_at IS NULL",
            (sla_id,),
        ).fetchone()
        return None if row is None else self._from(row)

    def get_by_pause_key(self, key: str):
        row = self.db.execute("SELECT * FROM operations_sla_pause_intervals WHERE pause_idempotency_key=?", (key,)).fetchone()
        return None if row is None else self._from(row)

    def get_by_resume_key(self, key: str):
        row = self.db.execute("SELECT * FROM operations_sla_pause_intervals WHERE resume_idempotency_key=?", (key,)).fetchone()
        return None if row is None else self._from(row)

    def create(self, interval: SLAPauseInterval):
        try:
            self.db.execute("INSERT INTO operations_sla_pause_intervals VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                tuple(getattr(interval, name) for name in SLAPauseInterval.__dataclass_fields__))
        except sqlite3.IntegrityError as exc:
            raise SLAClockControlConflict("Pause interval or idempotency key already exists") from exc
        return interval

    def close(self, interval: SLAPauseInterval, *, expected_version: int):
        if interval.version != expected_version + 1 or interval.resumed_at is None:
            raise ValueError("A resumed interval must advance exactly one version and have a resume time")
        cursor = self.db.execute("""UPDATE operations_sla_pause_intervals
            SET resumed_at=?,resume_reason=?,resumed_by=?,resume_idempotency_key=?,version=?
            WHERE pause_id=? AND version=? AND resumed_at IS NULL""",
            (interval.resumed_at, interval.resume_reason, interval.resumed_by,
             interval.resume_idempotency_key, interval.version, interval.pause_id, expected_version))
        if cursor.rowcount != 1:
            raise SLAClockControlConflict("Pause interval changed concurrently")
        return interval


class SLATaskClockControlService:
    def __init__(self, *, context_verifier, authorizer, repository: SQLiteSLARepository,
                 interval_repository: SQLiteSLAPauseIntervalRepository, audit_sink,
                 transaction_context: Callable[[], object], permission_refs: dict[str, str],
                 clock: Callable[[], str]):
        required = {"pause": "sla.task.pause", "resume": "sla.task.resume"}
        if permission_refs != required:
            raise ValueError("Exact SLA clock permission references are required")
        if repository.connection is not interval_repository.db:
            raise ValueError("SLA and pause-interval repositories must share one connection")
        self.context_verifier=context_verifier; self.authorizer=authorizer
        self.repository=repository; self.interval_repository=interval_repository
        self.audit_sink=audit_sink; self.transaction_context=transaction_context
        self.permission_refs=dict(permission_refs); self.clock=clock

    def _trusted(self, context):
        if not isinstance(context, TrustedRequestContext):
            raise SLAClockControlError("Trusted request context is required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted, TrustedRequestContext):
            raise SLAClockControlError("Invalid trusted request context")
        return trusted

    def _now(self):
        now=datetime.fromisoformat(self.clock().replace("Z","+00:00"))
        if now.tzinfo is None or now.utcoffset() is None:
            raise SLAClockControlError("SLA clock must be timezone-aware")
        return now

    def pause(self, context, sla_id: str, *, reason: str, idempotency_key: str, correlation_id: str):
        trusted=self._trusted(context)
        record=self.repository.get_record(sla_id)
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs["pause"],record.scope)
        if not isinstance(reason,str) or not reason.strip() or not isinstance(idempotency_key,str) or not idempotency_key.strip():
            raise ValueError("Pause reason and idempotency key are required")
        now=self._now()
        started=datetime.fromisoformat(record.started_at.replace("Z","+00:00"))
        if now < started: raise SLAClockControlError("Cannot pause before SLA start")
        with self.transaction_context():
            existing=self.interval_repository.get_by_pause_key(idempotency_key)
            if existing is not None:
                if existing.sla_id != sla_id: raise SLAClockControlConflict("Pause idempotency key belongs to another SLA")
                return self.repository.get_record(sla_id)
            current=self.repository.get_record(sla_id)
            if current.status != SLAStatus.ON_TRACK:
                raise SLAClockControlError("Only an active ON_TRACK SLA can be paused")
            interval=SLAPauseInterval(
                f"SLA-PAUSE:{sla_id}:{current.version+1}",sla_id,current.scope.business_id,
                now.isoformat(),None,reason.strip(),"",trusted.principal.employee_id,None,
                idempotency_key,None,1)
            self.interval_repository.create(interval)
            updated=replace(current,status=SLAStatus.PAUSED,version=current.version+1)
            saved=self.repository.save_record(updated,expected_version=current.version)
            self.audit_sink.record_sla_clock_event(
                principal_id=trusted.principal.principal_id,employee_id=trusted.principal.employee_id,
                scope=current.scope,sla_id=sla_id,action="sla.clock.paused",
                reason=reason.strip(),paused_at=now.isoformat(),version=saved.version,
                correlation_id=correlation_id)
            return saved

    def resume(self, context, sla_id: str, *, reason: str, idempotency_key: str, correlation_id: str):
        trusted=self._trusted(context)
        record=self.repository.get_record(sla_id)
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs["resume"],record.scope)
        if not isinstance(reason,str) or not reason.strip() or not isinstance(idempotency_key,str) or not idempotency_key.strip():
            raise ValueError("Resume reason and idempotency key are required")
        now=self._now()
        with self.transaction_context():
            prior=self.interval_repository.get_by_resume_key(idempotency_key)
            if prior is not None:
                if prior.sla_id != sla_id: raise SLAClockControlConflict("Resume idempotency key belongs to another SLA")
                return self.repository.get_record(sla_id)
            current=self.repository.get_record(sla_id)
            if current.status != SLAStatus.PAUSED:
                raise SLAClockControlError("Only a paused SLA can be resumed")
            interval=self.interval_repository.get_open(sla_id)
            if interval is None:
                raise SLAClockControlConflict("Paused SLA has no open pause interval")
            paused_at=datetime.fromisoformat(interval.paused_at.replace("Z","+00:00"))
            seconds=(now-paused_at).total_seconds()
            if seconds < 0: raise SLAClockControlError("Resume time precedes pause time")
            minutes=math.ceil(seconds/60)
            closed=replace(interval,resumed_at=now.isoformat(),resume_reason=reason.strip(),
                           resumed_by=trusted.principal.employee_id,
                           resume_idempotency_key=idempotency_key,version=interval.version+1)
            self.interval_repository.close(closed,expected_version=interval.version)
            updated=replace(current,status=SLAStatus.ON_TRACK,
                            paused_minutes=current.paused_minutes+minutes,version=current.version+1)
            saved=self.repository.save_record(updated,expected_version=current.version)
            self.audit_sink.record_sla_clock_event(
                principal_id=trusted.principal.principal_id,employee_id=trusted.principal.employee_id,
                scope=current.scope,sla_id=sla_id,action="sla.clock.resumed",
                reason=reason.strip(),resumed_at=now.isoformat(),pause_duration_minutes=minutes,
                version=saved.version,correlation_id=correlation_id)
            return saved
