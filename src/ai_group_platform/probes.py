"""Health probes for the local SQLite event outbox."""
from dataclasses import dataclass
from datetime import datetime, timezone
from time import monotonic
import sqlite3
from .events import EventStatus, SQLiteEventOutbox
from .health import HealthRegistry, HealthSnapshot, HealthState, MetricRegistry

@dataclass(frozen=True, slots=True)
class OutboxHealthResult:
    snapshot: HealthSnapshot
    pending: int
    in_flight: int
    dead_letter: int
    latency_ms: float | None
    oldest_pending_age_seconds: float

class SQLiteOutboxHealthProbe:
    """Reports bounded aggregate state only; never reads or exposes event payloads."""
    def __init__(self, outbox: SQLiteEventOutbox, health: HealthRegistry, *,
                 service_id: str = "event-outbox", warning_pending: int = 100,
                 critical_pending: int = 1000, metrics: MetricRegistry | None = None):
        if outbox is None or health is None:
            raise ValueError("outbox and health registry are required")
        if not service_id or len(service_id) > 64:
            raise ValueError("service_id is required and must be <=64 characters")
        if any(isinstance(value,bool) or not isinstance(value,int) for value in (warning_pending,critical_pending)) or warning_pending < 0 or critical_pending <= warning_pending:
            raise ValueError("critical_pending must be greater than non-negative warning_pending")
        self.outbox=outbox
        self.health=health
        self.service_id=service_id
        self.warning_pending=warning_pending
        self.critical_pending=critical_pending
        self.metrics=metrics

    def check(self, *, now: datetime | None = None) -> OutboxHealthResult:
        instant = now or datetime.now(timezone.utc)
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("now must be timezone-aware")
        instant = instant.astimezone(timezone.utc)
        started=monotonic()
        try:
            self.outbox.db.execute("SELECT 1").fetchone()
            rows=self.outbox.db.execute(
                "SELECT status,COUNT(*) AS amount FROM platform_event_outbox GROUP BY status"
            ).fetchall()
            counts={str(row["status"]):int(row["amount"]) for row in rows}
            oldest_row = self.outbox.db.execute(
                "SELECT MIN(created_at) AS oldest_created FROM platform_event_outbox WHERE status=?",
                (EventStatus.PENDING.value,),
            ).fetchone()
            oldest_age = 0.0
            if oldest_row["oldest_created"] is not None:
                oldest_created = datetime.fromisoformat(oldest_row["oldest_created"])
                if oldest_created.tzinfo is None or oldest_created.utcoffset() is None:
                    raise ValueError("stored outbox timestamp is not timezone-aware")
                oldest_age = max(0.0, (instant - oldest_created.astimezone(timezone.utc)).total_seconds())
            pending=counts.get(EventStatus.PENDING.value,0)
            in_flight=counts.get(EventStatus.IN_FLIGHT.value,0)
            dead=counts.get(EventStatus.DEAD_LETTER.value,0)
            latency=(monotonic()-started)*1000
            if pending >= self.critical_pending:
                state,reason=HealthState.UNHEALTHY,"OUTBOX_BACKLOG_CRITICAL"
            elif pending >= self.warning_pending and self.warning_pending > 0:
                state,reason=HealthState.DEGRADED,"OUTBOX_BACKLOG_HIGH"
            else:
                state,reason=HealthState.HEALTHY,None
            self.health.record(self.service_id,state,critical=True,latency_ms=latency,reason_code=reason)
            if self.metrics is not None:
                self.metrics.set_gauge("event_outbox.pending",pending,labels={"service":self.service_id})
                self.metrics.set_gauge("event_outbox.in_flight",in_flight,labels={"service":self.service_id})
                self.metrics.set_gauge("event_outbox.dead_letter",dead,labels={"service":self.service_id})
                self.metrics.set_gauge("event_outbox.oldest_pending_age_seconds",oldest_age,labels={"service":self.service_id})
                self.metrics.observe("event_outbox.health_probe_ms",latency,labels={"service":self.service_id})
            return OutboxHealthResult(self.health.snapshot(),pending,in_flight,dead,latency,oldest_age)
        except sqlite3.Error:
            self.health.record(self.service_id,HealthState.UNHEALTHY,critical=True,reason_code="OUTBOX_UNAVAILABLE")
            if self.metrics is not None:
                self.metrics.increment("event_outbox.health_probe_failures",labels={"service":self.service_id})
            return OutboxHealthResult(self.health.snapshot(),0,0,0,None,0.0)
        except (TypeError, ValueError):
            self.health.record(self.service_id,HealthState.UNHEALTHY,critical=True,reason_code="OUTBOX_STATE_INVALID")
            if self.metrics is not None:
                self.metrics.increment("event_outbox.health_probe_failures",labels={"service":self.service_id})
            return OutboxHealthResult(self.health.snapshot(),0,0,0,None,0.0)
