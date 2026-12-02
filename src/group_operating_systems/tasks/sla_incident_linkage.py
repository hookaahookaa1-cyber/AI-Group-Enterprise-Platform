"""Idempotent internal incident linkage for confirmed SLA breach events."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from ai_group_platform.events import EventEnvelope
from ai_group_platform.incidents import (
    IncidentSeverity, SQLiteIncidentRegistry,
)

SLA_BREACH_CONFIRMED_EVENT = "operations.sla.breach.confirmed"
SLA_BREACH_CONFIRMED_SCHEMA_VERSION = 1


class SLABreachIncidentLinkError(RuntimeError):
    pass


class SQLiteSLABreachIncidentInbox:
    """Inbox marker and incident creation share one caller-owned transaction."""
    def __init__(self, connection: sqlite3.Connection):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A shared sqlite3.Connection is required")
        self.db = connection
        self.db.execute("""CREATE TABLE IF NOT EXISTS operations_sla_incident_inbox (
            event_id TEXT PRIMARY KEY, business_id TEXT NOT NULL,
            incident_id TEXT NOT NULL, processed_at TEXT NOT NULL)""")

    def has(self, event_id: str) -> bool:
        return self.db.execute(
            "SELECT 1 FROM operations_sla_incident_inbox WHERE event_id=?",
            (event_id,),
        ).fetchone() is not None

    def record(self, event_id: str, business_id: str, incident_id: str, processed_at: str) -> None:
        self.db.execute(
            "INSERT INTO operations_sla_incident_inbox VALUES (?,?,?,?)",
            (event_id, business_id, incident_id, processed_at),
        )


class SLABreachIncidentEventHandler:
    REQUIRED_PAYLOAD_KEYS = {
        "sla_id", "task_id", "group_id", "company_id", "business_id",
        "service_id", "priority", "evidence_refs", "sla_version",
    }

    def __init__(self, *, incidents: SQLiteIncidentRegistry,
                 inbox: SQLiteSLABreachIncidentInbox, connection: sqlite3.Connection,
                 clock, notifications=None):
        if incidents.db is not connection or inbox.db is not connection:
            raise ValueError("Incident registry and inbox must share the event transaction connection")
        self.incidents = incidents
        self.inbox = inbox
        self.db = connection
        self.clock = clock
        if notifications is not None and notifications.db is not connection:
            raise ValueError("Notification inbox must share the incident transaction connection")
        self.notifications = notifications

    @staticmethod
    def _severity(priority: str) -> IncidentSeverity:
        value = priority.strip().lower()
        if value in {"critical", "urgent", "p0", "emergency"}:
            return IncidentSeverity.CRITICAL
        if value in {"high", "p1"}:
            return IncidentSeverity.HIGH
        if value in {"medium", "normal", "p2"}:
            return IncidentSeverity.MEDIUM
        return IncidentSeverity.LOW

    def handle(self, envelope: EventEnvelope) -> str:
        if not isinstance(envelope, EventEnvelope):
            raise TypeError("EventEnvelope is required")
        if envelope.event_type != SLA_BREACH_CONFIRMED_EVENT or envelope.schema_version != SLA_BREACH_CONFIRMED_SCHEMA_VERSION:
            raise SLABreachIncidentLinkError("Unsupported SLA breach event contract")
        payload = dict(envelope.payload)
        if set(payload) != self.REQUIRED_PAYLOAD_KEYS:
            raise SLABreachIncidentLinkError("SLA breach event payload keys do not match the contract")
        for key in ("sla_id", "task_id", "group_id", "business_id", "service_id", "priority"):
            if not isinstance(payload[key], str) or not payload[key].strip():
                raise SLABreachIncidentLinkError(f"{key} must be non-empty text")
        if payload["business_id"] != envelope.business_id:
            raise SLABreachIncidentLinkError("Event Business scope does not match its envelope")
        if not isinstance(payload["company_id"], str):
            raise SLABreachIncidentLinkError("company_id must be a string")
        if not isinstance(payload["evidence_refs"], list) or not payload["evidence_refs"] or any(
            not isinstance(ref, str) or not ref.strip() for ref in payload["evidence_refs"]
        ):
            raise SLABreachIncidentLinkError("Verified breach evidence references are required")
        if isinstance(payload["sla_version"], bool) or not isinstance(payload["sla_version"], int) or payload["sla_version"] < 2:
            raise SLABreachIncidentLinkError("Invalid SLA source version")
        occurred_at = envelope.occurred_at
        if occurred_at is None or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
            raise SLABreachIncidentLinkError("Event occurrence timestamp must be timezone-aware")
        if self.db.in_transaction:
            raise RuntimeError("SLA incident handler owns its transaction")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if self.inbox.has(envelope.event_id):
                row = self.db.execute(
                    "SELECT incident_id FROM operations_sla_incident_inbox WHERE event_id=?",
                    (envelope.event_id,),
                ).fetchone()
                self.db.commit()
                return row[0]
            incident, _ = self.incidents.open_or_get(
                business_id=payload["business_id"],
                service_id=payload["service_id"],
                fingerprint="sla-breach:"+payload["sla_id"],
                severity=self._severity(payload["priority"]),
                reason_code="SLA_BREACH_CONFIRMED",
                incident_id="INC-SLA-"+payload["sla_id"],
                occurred_at=occurred_at,
                commit=False,
            )
            processed_at = datetime.fromisoformat(self.clock().replace("Z", "+00:00"))
            if processed_at.tzinfo is None or processed_at.utcoffset() is None:
                raise SLABreachIncidentLinkError("Handler clock must be timezone-aware")
            processed_at_text = processed_at.astimezone(timezone.utc).isoformat()
            self.inbox.record(envelope.event_id, payload["business_id"],
                              incident.incident_id, processed_at_text)
            if self.notifications is not None:
                self.notifications.create_incident_notification(
                    source_event_id=envelope.event_id, business_id=payload["business_id"],
                    group_id=payload["group_id"], company_id=payload["company_id"],
                    incident_id=incident.incident_id, created_at=processed_at_text)
            self.db.commit()
            return incident.incident_id
        except BaseException:
            self.db.rollback()
            raise
