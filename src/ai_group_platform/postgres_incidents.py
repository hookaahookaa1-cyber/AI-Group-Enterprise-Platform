"""PostgreSQL authoritative adapter for the Platform incident registry."""
from __future__ import annotations

from datetime import datetime, timezone
import re
from uuid import uuid4

from .incidents import (
    Incident, IncidentEvent, IncidentNotFound, IncidentSeverity, IncidentStatus,
    IncidentRegistryError, InvalidIncidentTransition,
)


class PostgreSQLIncidentRegistry:
    _code = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
    _fingerprint = re.compile(r"^[A-Za-z0-9_.:-]{1,160}$")
    _columns = (
        "incident_id,business_id,service_id,fingerprint,severity,status,reason_code,"
        "opened_at,updated_at,acknowledged_by,resolved_by,resolution_code"
    )
    _active = "status IN ('OPEN','ACKNOWLEDGED','MITIGATING')"

    def __init__(self, connection) -> None:
        if connection is None or not callable(getattr(connection, "execute", None)):
            raise TypeError("a caller-managed PostgreSQL connection is required")
        self.connection = connection
        self.db = connection

    def _in_transaction(self) -> bool:
        return getattr(getattr(self.connection, "info", None), "transaction_status", 0) != 0

    @staticmethod
    def _timestamp(value: datetime | None = None) -> datetime:
        instant = value or datetime.now(timezone.utc)
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("incident timestamps must be timezone-aware")
        return instant.astimezone(timezone.utc)

    @classmethod
    def _validate_code(cls, value: str, name: str) -> str:
        if not isinstance(value, str) or not cls._code.fullmatch(value):
            raise ValueError(f"{name} must be a bounded uppercase code")
        return value

    @staticmethod
    def _from_row(row) -> Incident:
        return Incident(
            row[0], row[1], row[2], row[3], IncidentSeverity(row[4]),
            IncidentStatus(row[5]), row[6], row[7], row[8], row[9], row[10], row[11],
        )

    def _read_transaction(self):
        class _Read:
            def __init__(self, owner): self.owner = owner; self.context = None
            def __enter__(self):
                if self.owner._in_transaction(): return None
                self.context = self.owner.connection.transaction()
                return self.context.__enter__()
            def __exit__(self, typ, value, traceback):
                if self.context is None: return False
                return self.context.__exit__(typ, value, traceback)
        return _Read(self)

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
        instant = self._timestamp(occurred_at)
        if commit and self._in_transaction():
            raise RuntimeError("incident creation cannot start inside an active transaction")
        if not commit and not self._in_transaction():
            raise RuntimeError("commit=False requires a caller-owned transaction")
        if commit:
            with self.connection.transaction():
                return self._open_or_get_in_transaction(
                    business_id, service_id, fingerprint, severity, code,
                    identifier, instant, actor_id,
                )
        return self._open_or_get_in_transaction(
            business_id, service_id, fingerprint, severity, code,
            identifier, instant, actor_id,
        )

    def _open_or_get_in_transaction(self, business_id, service_id, fingerprint,
                                    severity, code, identifier, instant, actor_id):
        for _ in range(2):
            row = self.connection.execute(
                f"""INSERT INTO platform_incidents
                    (incident_id,business_id,service_id,fingerprint,severity,status,reason_code,opened_at,updated_at)
                    VALUES (%s,%s,%s,%s,%s,'OPEN',%s,%s,%s)
                    ON CONFLICT (business_id,service_id,fingerprint)
                    WHERE status IN ('OPEN','ACKNOWLEDGED','MITIGATING')
                    DO NOTHING RETURNING {self._columns}""",
                (identifier,business_id,service_id,fingerprint,severity.value,code,instant,instant),
            ).fetchone()
            if row is not None:
                self.connection.execute(
                    """INSERT INTO platform_incident_events
                       (event_id,incident_id,actor_id,action,reason_code,occurred_at)
                       VALUES (%s,%s,%s,'OPENED',%s,%s)""",
                    (f"IE-{uuid4().hex}",identifier,actor_id,code,instant),
                )
                return self._from_row(row), True
            existing = self.connection.execute(
                f"SELECT {self._columns} FROM platform_incidents WHERE business_id=%s AND service_id=%s AND fingerprint=%s AND {self._active} FOR UPDATE",
                (business_id,service_id,fingerprint),
            ).fetchone()
            if existing is not None:
                return self._from_row(existing), False
        raise IncidentRegistryError("active incident fingerprint changed during concurrent creation")

    def get(self, incident_id: str, *, business_id: str) -> Incident:
        with self._read_transaction():
            row = self.connection.execute(
                f"SELECT {self._columns} FROM platform_incidents WHERE incident_id=%s AND business_id=%s",
                (incident_id,business_id),
            ).fetchone()
        if row is None:
            raise IncidentNotFound(incident_id)
        return self._from_row(row)

    def list_active(self, *, business_id: str, limit: int = 100) -> tuple[Incident, ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("Incident list limit must be between 1 and 100")
        with self._read_transaction():
            rows = self.connection.execute(
                f"SELECT {self._columns} FROM platform_incidents WHERE business_id=%s AND {self._active} ORDER BY opened_at,incident_id LIMIT %s",
                (business_id,limit),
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
        instant = self._timestamp(occurred_at)
        if self._in_transaction():
            raise RuntimeError("incident transition cannot start inside an active transaction")
        transitions = {
            IncidentStatus.ACKNOWLEDGED: {IncidentStatus.OPEN},
            IncidentStatus.MITIGATING: {IncidentStatus.OPEN, IncidentStatus.ACKNOWLEDGED},
            IncidentStatus.RESOLVED: {IncidentStatus.OPEN, IncidentStatus.ACKNOWLEDGED, IncidentStatus.MITIGATING},
            IncidentStatus.CLOSED: {IncidentStatus.RESOLVED},
        }
        with self.connection.transaction():
            current_row = self.connection.execute(
                f"SELECT {self._columns} FROM platform_incidents WHERE incident_id=%s AND business_id=%s FOR UPDATE",
                (incident_id,business_id),
            ).fetchone()
            if current_row is None:
                raise IncidentNotFound(incident_id)
            current = self._from_row(current_row)
            if current.status not in transitions.get(target, set()):
                raise InvalidIncidentTransition(f"{current.status.value} cannot transition to {target.value}")
            acknowledged_by = actor_id if target == IncidentStatus.ACKNOWLEDGED else current.acknowledged_by
            resolved_by = actor_id if target == IncidentStatus.RESOLVED else current.resolved_by
            resolution_code = code if target == IncidentStatus.RESOLVED else current.resolution_code
            updated = self.connection.execute(
                f"""UPDATE platform_incidents SET status=%s,updated_at=%s,acknowledged_by=%s,
                    resolved_by=%s,resolution_code=%s WHERE incident_id=%s AND business_id=%s
                    RETURNING {self._columns}""",
                (target.value,instant,acknowledged_by,resolved_by,resolution_code,incident_id,business_id),
            ).fetchone()
            self.connection.execute(
                """INSERT INTO platform_incident_events
                   (event_id,incident_id,actor_id,action,reason_code,occurred_at)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (f"IE-{uuid4().hex}",incident_id,actor_id,target.value,code,instant),
            )
            return self._from_row(updated)

    def history(self, incident_id: str, *, business_id: str) -> tuple[IncidentEvent, ...]:
        with self._read_transaction():
            incident = self.connection.execute(
                "SELECT 1 FROM platform_incidents WHERE incident_id=%s AND business_id=%s",
                (incident_id,business_id),
            ).fetchone()
            if incident is None:
                raise IncidentNotFound(incident_id)
            rows = self.connection.execute(
                """SELECT event_id,incident_id,actor_id,action,reason_code,occurred_at
                   FROM platform_incident_events WHERE incident_id=%s
                   ORDER BY event_sequence""",
                (incident_id,),
            ).fetchall()
        return tuple(IncidentEvent(row[0],row[1],row[2],row[3],row[4],row[5]) for row in rows)
