"""Process-local worker heartbeat health; external supervision remains required."""
from dataclasses import dataclass
import sqlite3
from datetime import datetime, timezone
import math
from .health import HealthRegistry, HealthSnapshot, HealthState, MetricRegistry
from .worker import WorkerHeartbeatTracker


@dataclass(frozen=True, slots=True)
class WorkerHealthResult:
    snapshot: HealthSnapshot
    completed_runs: int
    last_completed_at: datetime | None
    age_seconds: float | None


class WorkerHeartbeatHealthProbe:
    """Reports heartbeat freshness without claiming to supervise a dead process."""
    def __init__(self, heartbeat: WorkerHeartbeatTracker, health: HealthRegistry, *,
                 service_id: str = "event-worker", max_age_seconds: float = 120.0,
                 metrics: MetricRegistry | None = None):
        if heartbeat is None or health is None:
            raise ValueError("heartbeat tracker and health registry are required")
        if not service_id or len(service_id) > 64:
            raise ValueError("service_id is required and must be <=64 characters")
        if isinstance(max_age_seconds, bool) or not isinstance(max_age_seconds, (int, float)) or not math.isfinite(max_age_seconds) or max_age_seconds <= 0:
            raise ValueError("max_age_seconds must be positive")
        self.heartbeat = heartbeat
        self.health = health
        self.service_id = service_id
        self.max_age_seconds = float(max_age_seconds)
        self.metrics = metrics

    def check(self, *, now: datetime | None = None) -> WorkerHealthResult:
        instant = now or datetime.now(timezone.utc)
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("now must be timezone-aware")
        instant = instant.astimezone(timezone.utc)
        try:
            state = self.heartbeat.snapshot()
        except sqlite3.Error:
            self.health.record(self.service_id, HealthState.UNHEALTHY, critical=True,
                               checked_at=instant, reason_code="WORKER_HEARTBEAT_UNAVAILABLE")
            return WorkerHealthResult(self.health.snapshot(now=instant), 0, None, None)
        except (TypeError, ValueError, KeyError):
            self.health.record(self.service_id, HealthState.UNHEALTHY, critical=True,
                               checked_at=instant, reason_code="WORKER_HEARTBEAT_INVALID")
            return WorkerHealthResult(self.health.snapshot(now=instant), 0, None, None)
        age = None if state.last_completed_at is None else max(
            0.0, (instant - state.last_completed_at).total_seconds(),
        )
        if age is None:
            health_state, reason = HealthState.UNKNOWN, "WORKER_NOT_RUN"
        elif age > self.max_age_seconds:
            health_state, reason = HealthState.UNHEALTHY, "WORKER_HEARTBEAT_STALE"
        else:
            health_state, reason = HealthState.HEALTHY, None
        self.health.record(self.service_id, health_state, critical=True, checked_at=instant, reason_code=reason)
        if self.metrics is not None:
            self.metrics.set_gauge("event_worker.completed_runs", state.completed_runs,
                                   labels={"service": self.service_id})
            self.metrics.set_gauge("event_worker.heartbeat_age_seconds", age if age is not None else 0,
                                   labels={"service": self.service_id})
            self.metrics.set_gauge("event_worker.last_claimed", state.last_claimed,
                                   labels={"service": self.service_id})
            self.metrics.set_gauge("event_worker.last_retried", state.last_retried,
                                   labels={"service": self.service_id})
        return WorkerHealthResult(self.health.snapshot(now=instant), state.completed_runs,
                                  state.last_completed_at, age)
