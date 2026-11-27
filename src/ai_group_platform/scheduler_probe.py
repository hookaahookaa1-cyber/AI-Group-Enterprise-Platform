"""Aggregate health probe for the local recurring scheduler."""
from dataclasses import dataclass
from datetime import datetime, timezone
from time import monotonic
import sqlite3
from .health import HealthRegistry, HealthSnapshot, HealthState, MetricRegistry

@dataclass(frozen=True, slots=True)
class SchedulerHealthResult:
    snapshot: HealthSnapshot
    enabled_schedules: int
    overdue_schedules: int
    oldest_overdue_seconds: float
    latency_ms: float | None

class SQLiteSchedulerHealthProbe:
    """Reports schedule backlog aggregates only; never exposes schedule IDs or payloads."""
    def __init__(self, scheduler, health: HealthRegistry, *,
                 service_id: str = "recurring-scheduler",
                 warning_overdue: int = 1, critical_overdue: int = 25,
                 metrics: MetricRegistry | None = None):
        if scheduler is None or health is None:
            raise ValueError("scheduler and health registry are required")
        if not service_id or len(service_id) > 64:
            raise ValueError("service_id is required and must be <=64 characters")
        if not isinstance(warning_overdue,int) or isinstance(warning_overdue,bool) or warning_overdue < 0:
            raise ValueError("warning_overdue must be a non-negative integer")
        if not isinstance(critical_overdue,int) or isinstance(critical_overdue,bool) or critical_overdue <= warning_overdue:
            raise ValueError("critical_overdue must exceed warning_overdue")
        self.scheduler=scheduler
        self.health=health
        self.service_id=service_id
        self.warning_overdue=warning_overdue
        self.critical_overdue=critical_overdue
        self.metrics=metrics

    def check(self, *, now: datetime | None = None) -> SchedulerHealthResult:
        instant=now or datetime.now(timezone.utc)
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("now must be timezone-aware")
        instant=instant.astimezone(timezone.utc)
        started=monotonic()
        try:
            db=self.scheduler.db
            db.execute("SELECT 1").fetchone()
            malformed=db.execute("SELECT COUNT(*) FROM platform_recurring_schedules WHERE enabled=1 AND julianday(next_run_at) IS NULL").fetchone()[0]
            if malformed:
                raise ValueError("enabled scheduler state contains an invalid timestamp")
            row=db.execute(
                "SELECT COUNT(*) AS enabled_count, "
                "SUM(CASE WHEN next_run_at<=? THEN 1 ELSE 0 END) AS overdue_count, "
                "MIN(CASE WHEN next_run_at<=? THEN next_run_at ELSE NULL END) AS oldest_due "
                "FROM platform_recurring_schedules WHERE enabled=1",
                (instant.isoformat(timespec="microseconds"),instant.isoformat(timespec="microseconds"))
            ).fetchone()
            enabled=int(row["enabled_count"] or 0)
            overdue=int(row["overdue_count"] or 0)
            oldest=0.0
            if row["oldest_due"] is not None:
                due=datetime.fromisoformat(row["oldest_due"])
                if due.tzinfo is None or due.utcoffset() is None:
                    raise ValueError("stored schedule timestamp is not timezone-aware")
                oldest=max(0.0,(instant-due.astimezone(timezone.utc)).total_seconds())
            latency=(monotonic()-started)*1000
            if overdue>=self.critical_overdue:
                state,reason=HealthState.UNHEALTHY,"SCHEDULER_BACKLOG_CRITICAL"
            elif (overdue>=self.warning_overdue if self.warning_overdue>0 else overdue>0):
                state,reason=HealthState.DEGRADED,"SCHEDULER_BACKLOG_HIGH"
            else:
                state,reason=HealthState.HEALTHY,None
            self.health.record(self.service_id,state,critical=True,latency_ms=latency,reason_code=reason)
            if self.metrics is not None:
                self.metrics.set_gauge("scheduler.enabled_schedules",enabled,labels={"service":self.service_id})
                self.metrics.set_gauge("scheduler.overdue_schedules",overdue,labels={"service":self.service_id})
                self.metrics.set_gauge("scheduler.oldest_overdue_seconds",oldest,labels={"service":self.service_id})
                self.metrics.observe("scheduler.health_probe_ms",latency,labels={"service":self.service_id})
            return SchedulerHealthResult(self.health.snapshot(),enabled,overdue,oldest,latency)
        except sqlite3.Error:
            self.health.record(self.service_id,HealthState.UNHEALTHY,critical=True,reason_code="SCHEDULER_UNAVAILABLE")
            if self.metrics is not None:
                self.metrics.increment("scheduler.health_probe_failures",labels={"service":self.service_id})
            return SchedulerHealthResult(self.health.snapshot(),0,0,0.0,None)
        except (TypeError,ValueError):
            self.health.record(self.service_id,HealthState.UNHEALTHY,critical=True,reason_code="SCHEDULER_STATE_INVALID")
            if self.metrics is not None:
                self.metrics.increment("scheduler.health_probe_failures",labels={"service":self.service_id})
            return SchedulerHealthResult(self.health.snapshot(),0,0,0.0,None)
