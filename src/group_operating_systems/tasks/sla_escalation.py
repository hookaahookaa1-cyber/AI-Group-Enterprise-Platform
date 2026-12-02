"""Idempotent internal SLA escalation-review cases and event consumer.

The consumer records work for a human reviewer. It never marks an SLA breached,
changes task state, opens external notifications, or makes a legal/commercial
determination. The inbox and review repository must share one transaction.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Mapping

from ai_group_platform.consumer_uow import ConsumerUnitOfWorkPort
from ai_group_platform.events import EventEnvelope
from group_foundation.models import Scope
from .sla_events import SLA_SCAN_EVENT
from .sla_repository import SQLiteSLARepository
from .sla_models import SLAStatus


class SLAReviewCaseError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class SLAReviewCase:
    case_id: str
    business_id: str
    group_id: str
    company_id: str | None
    service_id: str
    sla_id: str
    task_id: str
    review_type: str
    status: str
    first_seen_at: str
    source_event_id: str


class SQLiteSLAReviewCaseRepository:
    """Persist SLA review cases with explicit schema and operation transaction ownership.

    Construction creates the case table and index and commits that schema
    initialization. Case-operation methods do not commit; the caller's inbox
    Unit of Work owns each operation's commit and rollback.
    """

    def __init__(self, connection: sqlite3.Connection):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a shared sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError("SLA review case schema initialization requires an idle connection")
        self.db = connection
        self.db.row_factory = sqlite3.Row
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS operations_sla_review_cases (
                case_id TEXT PRIMARY KEY,
                business_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                service_id TEXT NOT NULL,
                sla_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                review_type TEXT NOT NULL,
                status TEXT NOT NULL,
                first_seen_at TEXT NOT NULL,
                source_event_id TEXT NOT NULL,
                UNIQUE(business_id, sla_id, review_type)
            )"""
        )
        self.db.execute(
            """CREATE INDEX IF NOT EXISTS idx_sla_review_cases_business_status
               ON operations_sla_review_cases(business_id, status, first_seen_at)"""
        )
        self.db.commit()

    @property
    def connection(self) -> sqlite3.Connection:
        """Expose the exact transaction connection for UoW composition checks."""
        return self.db

    def create_or_get(self, *, business_id: str, group_id: str,
                      company_id: str | None, service_id: str, sla_id: str,
                      task_id: str, review_type: str, first_seen_at: str,
                      source_event_id: str) -> tuple[SLAReviewCase, bool]:
        allowed = {"TARGET_DUE_REVIEW", "ESCALATION_DUE_REVIEW"}
        if review_type not in allowed:
            raise ValueError("unsupported SLA review type")
        values = (business_id, group_id, service_id, sla_id, task_id,
                  first_seen_at, source_event_id)
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise ValueError("SLA review case identifiers and timestamp are required")
        if company_id is not None and (not isinstance(company_id, str) or not company_id.strip()):
            raise ValueError("company_id must be null or non-empty text")
        case_id = f"SLA-REVIEW:{business_id}:{sla_id}:{review_type}"
        self.db.execute(
            """INSERT OR IGNORE INTO operations_sla_review_cases
               (case_id,business_id,group_id,company_id,service_id,sla_id,task_id,
                review_type,status,first_seen_at,source_event_id)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (case_id,business_id,group_id,company_id,service_id,sla_id,task_id,
             review_type,"REVIEW_REQUIRED",first_seen_at,source_event_id),
        )
        created = self.db.execute("SELECT changes()").fetchone()[0] == 1
        row = self.db.execute(
            """SELECT * FROM operations_sla_review_cases
               WHERE business_id=? AND sla_id=? AND review_type=?""",
            (business_id,sla_id,review_type),
        ).fetchone()
        return SLAReviewCase(
            row["case_id"],row["business_id"],row["group_id"],row["company_id"],
            row["service_id"],row["sla_id"],row["task_id"],row["review_type"],
            row["status"],row["first_seen_at"],row["source_event_id"],
        ), created

    def get(self, case_id: str) -> SLAReviewCase | None:
        row = self.db.execute(
            "SELECT * FROM operations_sla_review_cases WHERE case_id=?", (case_id,)
        ).fetchone()
        if row is None:
            return None
        return SLAReviewCase(
            row["case_id"], row["business_id"], row["group_id"], row["company_id"],
            row["service_id"], row["sla_id"], row["task_id"], row["review_type"],
            row["status"], row["first_seen_at"], row["source_event_id"],
        )

    def list_open(self, *, business_id: str) -> tuple[SLAReviewCase, ...]:
        rows = self.db.execute(
            """SELECT * FROM operations_sla_review_cases
               WHERE business_id=? AND status='REVIEW_REQUIRED'
               ORDER BY first_seen_at,case_id""", (business_id,)
        ).fetchall()
        return tuple(SLAReviewCase(
            row["case_id"],row["business_id"],row["group_id"],row["company_id"],
            row["service_id"],row["sla_id"],row["task_id"],row["review_type"],
            row["status"],row["first_seen_at"],row["source_event_id"],
        ) for row in rows)


class SLAScanEventHandler:
    """Create exact-Business review cases from a scheduled scan event."""

    def __init__(self, *, expected_scope: Scope | None = None):
        if expected_scope is not None and not isinstance(expected_scope, Scope):
            raise TypeError("expected_scope must be a Foundation Scope")
        self.expected_scope = expected_scope

    def __call__(self, unit_of_work: ConsumerUnitOfWorkPort,
                 event: EventEnvelope) -> None:
        if event.event_type != SLA_SCAN_EVENT:
            raise SLAReviewCaseError("unexpected event type")
        payload = dict(event.payload)
        required = {"group_id", "company_id", "business_id", "service_id"}
        if set(payload) != required:
            raise SLAReviewCaseError("invalid SLA scan payload fields")
        if payload["business_id"] != event.business_id:
            raise SLAReviewCaseError("event and payload Business scope mismatch")
        scope = Scope(
            payload["group_id"],
            company_id=payload["company_id"] or None,
            business_id=payload["business_id"],
        )
        if self.expected_scope is not None and scope != self.expected_scope:
            raise SLAReviewCaseError("SLA scan scope is outside the consumer's configured scope")
        sla_repository = unit_of_work.repository("sla_repository")
        review_repository = unit_of_work.repository("sla_review_repository")
        if not isinstance(sla_repository, SQLiteSLARepository):
            raise SLAReviewCaseError("SLA repository is not configured")
        if not isinstance(review_repository, SQLiteSLAReviewCaseRepository):
            raise SLAReviewCaseError("SLA review repository is not configured")
        as_of = event.occurred_at.isoformat()
        records = sla_repository.list_due_for_service(
            scope, payload["service_id"], as_of=as_of,
        )
        for record in records:
            if record.status not in {SLAStatus.ON_TRACK, SLAStatus.BREACHED}:
                continue
            escalation_due = datetime.fromisoformat(
                record.escalation_at.replace("Z", "+00:00")
            ) <= event.occurred_at
            review_repository.create_or_get(
                business_id=scope.business_id,
                group_id=scope.group_id,
                company_id=scope.company_id,
                service_id=record.service_id,
                sla_id=record.sla_id,
                task_id=record.task_id,
                review_type=("ESCALATION_DUE_REVIEW" if escalation_due
                             else "TARGET_DUE_REVIEW"),
                first_seen_at=as_of,
                source_event_id=event.event_id,
            )
