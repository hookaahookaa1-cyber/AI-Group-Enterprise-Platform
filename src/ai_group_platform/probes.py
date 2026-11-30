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


@dataclass(frozen=True, slots=True)
class AuditAnchorHealthResult:
    snapshot: HealthSnapshot
    current_sequence: int
    anchor_sequence: int | None
    unanchored_events: int
    reason_code: str | None


class AuditAnchorHealthProbe:
    """Permission-gated aggregate probe for local-chain/independent-anchor status.

    Thresholds are mandatory caller-supplied policy values; no operational defaults
    are inferred here. The probe never reads audit payloads or emits identifiers.
    """
    def __init__(self, coordinator, trusted_context, health: HealthRegistry, *,
                 warning_unanchored: int, critical_unanchored: int,
                 service_id: str = "audit-anchor", metrics: MetricRegistry | None = None):
        if coordinator is None or not callable(getattr(coordinator, "verify", None)):
            raise ValueError("an audit anchor coordinator is required")
        if trusted_context is None:
            raise ValueError("a Foundation trusted context is required")
        if health is None:
            raise ValueError("health registry is required")
        if (isinstance(warning_unanchored, bool) or not isinstance(warning_unanchored, int)
                or warning_unanchored < 0):
            raise ValueError("warning_unanchored must be a non-negative integer")
        if (isinstance(critical_unanchored, bool) or not isinstance(critical_unanchored, int)
                or critical_unanchored <= warning_unanchored):
            raise ValueError("critical_unanchored must exceed warning_unanchored")
        if not isinstance(service_id, str) or not service_id or len(service_id) > 64:
            raise ValueError("service_id is required and must be <=64 characters")
        self.coordinator = coordinator
        self.trusted_context = trusted_context
        self.health = health
        self.warning_unanchored = warning_unanchored
        self.critical_unanchored = critical_unanchored
        self.service_id = service_id
        self.metrics = metrics

    def check(self) -> AuditAnchorHealthResult:
        started = monotonic()
        try:
            verification = self.coordinator.verify(self.trusted_context)
            current = verification.current_sequence
            anchor = verification.anchor_sequence
            unanchored = verification.unanchored_events
            reason = verification.reason_code
            if not verification.valid:
                state = HealthState.UNHEALTHY
                reason = reason or "AUDIT_ANCHOR_INVALID"
            elif unanchored >= self.critical_unanchored:
                state, reason = HealthState.UNHEALTHY, "AUDIT_ANCHOR_BACKLOG_CRITICAL"
            elif unanchored >= self.warning_unanchored and self.warning_unanchored > 0:
                state, reason = HealthState.DEGRADED, "AUDIT_ANCHOR_BACKLOG_HIGH"
            else:
                state = HealthState.HEALTHY
                reason = None
            latency = (monotonic() - started) * 1000
            self.health.record(self.service_id, state, critical=True,
                               latency_ms=latency, reason_code=reason)
            if self.metrics is not None:
                self.metrics.set_gauge("audit_anchor.current_sequence", current,
                                       labels={"service": self.service_id})
                self.metrics.set_gauge("audit_anchor.anchor_sequence", anchor or 0,
                                       labels={"service": self.service_id})
                self.metrics.set_gauge("audit_anchor.unanchored_events", unanchored,
                                       labels={"service": self.service_id})
                self.metrics.observe("audit_anchor.health_probe_ms", latency,
                                     labels={"service": self.service_id})
            return AuditAnchorHealthResult(self.health.snapshot(), current, anchor,
                                            unanchored, reason)
        except Exception:
            latency = (monotonic() - started) * 1000
            self.health.record(self.service_id, HealthState.UNHEALTHY, critical=True,
                               latency_ms=latency, reason_code="AUDIT_ANCHOR_CHECK_FAILED")
            if self.metrics is not None:
                self.metrics.increment("audit_anchor.health_probe_failures",
                                        labels={"service": self.service_id})
            return AuditAnchorHealthResult(self.health.snapshot(), 0, None, 0,
                                            "AUDIT_ANCHOR_CHECK_FAILED")
