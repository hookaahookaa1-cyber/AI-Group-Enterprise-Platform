"""Business-scoped incident register and health-to-incident bridge.

This local reference records operational incidents without sending notifications.
It stores bounded codes rather than free-form payloads or customer data.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
import re
from hashlib import sha256
import sqlite3
from uuid import uuid4

from .health import HealthSnapshot, HealthState


class IncidentSeverity(StrEnum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class IncidentStatus(StrEnum):
    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    MITIGATING = "MITIGATING"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


@dataclass(frozen=True, slots=True)
class Incident:
    incident_id: str
    business_id: str
    service_id: str
    fingerprint: str
    severity: IncidentSeverity
    status: IncidentStatus
    reason_code: str
    opened_at: datetime
    updated_at: datetime
    acknowledged_by: str | None = None
    resolved_by: str | None = None
    resolution_code: str | None = None


@dataclass(frozen=True, slots=True)
class IncidentEvent:
    event_id: str
    incident_id: str
    actor_id: str
    action: str
    reason_code: str
    occurred_at: datetime


class IncidentRegistryError(RuntimeError):
    pass


class IncidentNotFound(IncidentRegistryError):
    pass


class InvalidIncidentTransition(IncidentRegistryError):
    pass


from typing import Protocol


class IncidentRegistryPort(Protocol):
    def open_or_get(self, *, business_id: str, service_id: str, fingerprint: str,
                    severity: IncidentSeverity, reason_code: str, incident_id: str | None = None,
                    occurred_at: datetime | None = None, commit: bool = True,
                    actor_id: str = "SYSTEM") -> tuple[Incident, bool]: ...
    def get(self, incident_id: str, *, business_id: str) -> Incident: ...
    def list_active(self, *, business_id: str, limit: int = 100) -> tuple[Incident, ...]: ...
    def transition(self, incident_id: str, *, business_id: str, target: IncidentStatus,
                   actor_id: str, reason_code: str, occurred_at: datetime | None = None) -> Incident: ...


class SQLiteIncidentRegistry:
    _code = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
    _fingerprint = re.compile(r"^[A-Za-z0-9_.:-]{1,160}$")

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a caller-managed sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError(
                "incident registry schema initialization cannot run inside an active transaction"
            )
        self.db = connection
        self.db.row_factory = sqlite3.Row
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS platform_incidents (
                incident_id TEXT PRIMARY KEY,
                business_id TEXT NOT NULL,
                service_id TEXT NOT NULL,
                fingerprint TEXT NOT NULL,
                severity TEXT NOT NULL,
                status TEXT NOT NULL,
                reason_code TEXT NOT NULL,
                opened_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                acknowledged_by TEXT,
                resolved_by TEXT,
                resolution_code TEXT
            )"""
        )
        self.db.execute(
            """CREATE UNIQUE INDEX IF NOT EXISTS idx_platform_incident_active_fingerprint
            ON platform_incidents(business_id, service_id, fingerprint)
            WHERE status IN ('OPEN','ACKNOWLEDGED','MITIGATING')"""
        )
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS platform_incident_events (
                event_id TEXT PRIMARY KEY,
                incident_id TEXT NOT NULL,
                actor_id TEXT NOT NULL,
                action TEXT NOT NULL,
                reason_code TEXT NOT NULL,
                occurred_at TEXT NOT NULL,
                FOREIGN KEY(incident_id) REFERENCES platform_incidents(incident_id)
            )"""
        )
        self.db.execute(
            "CREATE INDEX IF NOT EXISTS idx_platform_incident_business_status ON platform_incidents(business_id,status,updated_at)"
        )
        self.db.commit()

    @classmethod
    def _validate_code(cls, value: str, name: str) -> str:
        if not isinstance(value, str) or not cls._code.fullmatch(value):
            raise ValueError(f"{name} must be a bounded uppercase code")
        return value

    @staticmethod
    def _timestamp(value: datetime | None = None) -> datetime:
        instant = value or datetime.now(timezone.utc)
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("incident timestamps must be timezone-aware")
        return instant.astimezone(timezone.utc)

    @staticmethod
    def _from_row(row: sqlite3.Row) -> Incident:
        return Incident(
            row["incident_id"], row["business_id"], row["service_id"],
            row["fingerprint"], IncidentSeverity(row["severity"]),
            IncidentStatus(row["status"]), row["reason_code"],
            datetime.fromisoformat(row["opened_at"]),
            datetime.fromisoformat(row["updated_at"]),
            row["acknowledged_by"], row["resolved_by"], row["resolution_code"],
        )

    def open_or_get(
        self, *, business_id: str, service_id: str, fingerprint: str,
        severity: IncidentSeverity, reason_code: str, incident_id: str | None = None,
        occurred_at: datetime | None = None, commit: bool = True,
        actor_id: str = "SYSTEM",
    ) -> tuple[Incident, bool]:
        for name, value in (("business_id", business_id), ("service_id", service_id)):
            if not isinstance(value, str) or not value.strip() or len(value) > 128:
                raise ValueError(f"{name} must be non-empty text <=128 characters")
        if not isinstance(fingerprint, str) or not self._fingerprint.fullmatch(fingerprint):
            raise ValueError("fingerprint must be bounded stable identifier text")
        if not isinstance(severity, IncidentSeverity):
            raise ValueError("severity must be an IncidentSeverity")
        code = self._validate_code(reason_code, "reason_code")
        identifier = incident_id or f"INC-{uuid4().hex}"
        if not isinstance(identifier, str) or not identifier.strip() or len(identifier) > 128:
            raise ValueError("incident_id must be non-empty text <=128 characters")
        if not isinstance(actor_id, str) or not actor_id.strip() or len(actor_id) > 128:
            raise ValueError("actor_id is required")
        instant = self._timestamp(occurred_at).isoformat()
        if commit and self.db.in_transaction:
            raise RuntimeError("incident creation cannot start inside an active transaction")
        if not commit and not self.db.in_transaction:
            raise RuntimeError("commit=False requires a caller-owned transaction")
        if commit:
            self.db.execute("BEGIN IMMEDIATE")
        try:
            existing = self.db.execute(
                """SELECT * FROM platform_incidents WHERE business_id=? AND service_id=?
                   AND fingerprint=? AND status IN ('OPEN','ACKNOWLEDGED','MITIGATING')""",
                (business_id, service_id, fingerprint),
            ).fetchone()
            if existing is not None:
                if commit:
                    self.db.commit()
                return self._from_row(existing), False
            self.db.execute(
                """INSERT INTO platform_incidents
                   (incident_id,business_id,service_id,fingerprint,severity,status,reason_code,opened_at,updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (identifier, business_id, service_id, fingerprint, severity.value,
                 IncidentStatus.OPEN.value, code, instant, instant),
            )
            self.db.execute(
                "INSERT INTO platform_incident_events VALUES (?,?,?,?,?,?)",
                (f"IE-{uuid4().hex}", identifier, actor_id, "OPENED", code, instant),
            )
            row = self.db.execute(
                "SELECT * FROM platform_incidents WHERE incident_id=?", (identifier,),
            ).fetchone()
            if commit:
                self.db.commit()
            return self._from_row(row), True
        except BaseException:
            if commit:
                self.db.rollback()
            raise

    def get(self, incident_id: str, *, business_id: str) -> Incident:
        row = self.db.execute(
            "SELECT * FROM platform_incidents WHERE incident_id=? AND business_id=?",
            (incident_id, business_id),
        ).fetchone()
        if row is None:
            raise IncidentNotFound(incident_id)
        return self._from_row(row)

    def list_active(self, *, business_id: str, limit: int = 100) -> tuple[Incident, ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("Incident list limit must be between 1 and 100")
        rows = self.db.execute(
            """SELECT * FROM platform_incidents WHERE business_id=?
               AND status IN ('OPEN','ACKNOWLEDGED','MITIGATING')
               ORDER BY opened_at,incident_id LIMIT ?""",
            (business_id, limit),
        ).fetchall()
        return tuple(self._from_row(row) for row in rows)

    def transition(
        self, incident_id: str, *, business_id: str, target: IncidentStatus,
        actor_id: str, reason_code: str, occurred_at: datetime | None = None,
    ) -> Incident:
        if not isinstance(target, IncidentStatus):
            raise ValueError("target must be an IncidentStatus")
        if not isinstance(actor_id, str) or not actor_id.strip() or len(actor_id) > 128:
            raise ValueError("actor_id is required")
        code = self._validate_code(reason_code, "reason_code")
        instant = self._timestamp(occurred_at).isoformat()
        if self.db.in_transaction:
            raise RuntimeError("incident transition cannot start inside an active transaction")
        transitions = {
            IncidentStatus.ACKNOWLEDGED: {IncidentStatus.OPEN},
            IncidentStatus.MITIGATING: {IncidentStatus.OPEN, IncidentStatus.ACKNOWLEDGED},
            IncidentStatus.RESOLVED: {IncidentStatus.OPEN, IncidentStatus.ACKNOWLEDGED, IncidentStatus.MITIGATING},
            IncidentStatus.CLOSED: {IncidentStatus.RESOLVED},
        }
        self.db.execute("BEGIN IMMEDIATE")
        try:
            current = self.get(incident_id, business_id=business_id)
            if current.status not in transitions.get(target, set()):
                raise InvalidIncidentTransition(f"{current.status.value} cannot transition to {target.value}")
            acknowledged_by = actor_id if target == IncidentStatus.ACKNOWLEDGED else current.acknowledged_by
            resolved_by = actor_id if target == IncidentStatus.RESOLVED else current.resolved_by
            resolution_code = code if target == IncidentStatus.RESOLVED else current.resolution_code
            self.db.execute(
                """UPDATE platform_incidents SET status=?,updated_at=?,acknowledged_by=?,
                   resolved_by=?,resolution_code=? WHERE incident_id=? AND business_id=?""",
                (target.value, instant, acknowledged_by, resolved_by, resolution_code,
                 incident_id, business_id),
            )
            self.db.execute(
                "INSERT INTO platform_incident_events VALUES (?,?,?,?,?,?)",
                (f"IE-{uuid4().hex}", incident_id, actor_id, target.value, code, instant),
            )
            updated = self.get(incident_id, business_id=business_id)
            self.db.commit()
            return updated
        except BaseException:
            self.db.rollback()
            raise

    def history(self, incident_id: str, *, business_id: str) -> tuple[IncidentEvent, ...]:
        self.get(incident_id, business_id=business_id)
        rows = self.db.execute(
            """SELECT e.* FROM platform_incident_events e JOIN platform_incidents i
               ON i.incident_id=e.incident_id WHERE e.incident_id=? AND i.business_id=?
               ORDER BY e.occurred_at,e.rowid""",
            (incident_id, business_id),
        ).fetchall()
        return tuple(IncidentEvent(
            row["event_id"], row["incident_id"], row["actor_id"], row["action"],
            row["reason_code"], datetime.fromisoformat(row["occurred_at"]),
        ) for row in rows)


class HealthIncidentBridge:
    """Turn non-healthy aggregate checks into deduplicated Business incidents."""

    def __init__(self, incidents: SQLiteIncidentRegistry) -> None:
        self.incidents = incidents

    def record_snapshot(
        self, business_id: str, snapshot: HealthSnapshot, *,
        occurred_at: datetime | None = None,
    ) -> tuple[Incident, ...]:
        if not isinstance(snapshot, HealthSnapshot):
            raise TypeError("snapshot must be a HealthSnapshot")
        recorded = []
        for check in snapshot.checks:
            if check.state == HealthState.HEALTHY:
                continue
            reason = check.reason_code or f"HEALTH_{check.state.value}"
            severity = (
                IncidentSeverity.CRITICAL
                if check.critical and check.state == HealthState.UNHEALTHY
                else IncidentSeverity.HIGH if check.critical
                else IncidentSeverity.MEDIUM
            )
            incident, _ = self.incidents.open_or_get(
                business_id=business_id, service_id=check.service_id,
                fingerprint=f"health:{sha256((check.service_id + chr(0) + reason).encode()).hexdigest()}",
                severity=severity, reason_code=reason, occurred_at=occurred_at,
            )
            recorded.append(incident)
        return tuple(recorded)
