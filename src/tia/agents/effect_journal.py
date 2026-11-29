"""Durable, fail-closed journal for TIA write-capable tool effects.

The journal is an audit sink for ToolBroker. An operation left STARTED or
OUTCOME_UNKNOWN blocks automatic reuse of its idempotency key until an
authorized operator records an evidence-backed reconciliation decision.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import sqlite3
from typing import Callable, Protocol

from group_foundation.models import Scope


class ToolEffectReconciliationAuthorizer(Protocol):
    def authorize_reconciliation(
        self, *, actor_ref: str, business_id: str, task_id: str,
        tool_id: str, idempotency_key: str, resolution: str, evidence_ref: str,
    ) -> bool:
        """Verify the actor's current Foundation authority for this exact resolution."""
        ...


class ToolEffectJournalError(RuntimeError):
    """Base error for durable external-effect journal operations."""


class ToolEffectReconciliationRequired(ToolEffectJournalError):
    """An earlier attempt may have produced an effect and must be reconciled."""


@dataclass(frozen=True, slots=True)
class ToolEffectRecord:
    task_id: str
    correlation_id: str
    group_id: str
    company_id: str
    business_id: str
    tool_id: str
    idempotency_key: str
    approval_ref: str | None
    payload_digest: str
    state: str
    created_at: datetime
    updated_at: datetime
    resolution_actor_ref: str | None
    resolution_evidence_ref: str | None
    attempt_id: str | None = None
    fencing_generation: int | None = None


def _now_text() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class SQLiteToolEffectJournal:
    """SQLite reference journal implementing ToolBroker's ToolAuditSink contract.

    It deliberately stores digests and identifiers only, never tool payloads,
    credentials, secrets, or adapter output.
    """

    def __init__(
        self, connection: sqlite3.Connection, *,
        resolution_authorizer: ToolEffectReconciliationAuthorizer | None = None,
        lease_validator: Callable[[str, str, int], bool] | None = None,
    ) -> None:
        if connection is None:
            raise ValueError("a SQLite connection is required")
        self.db = connection
        self.db.row_factory = sqlite3.Row
        self.resolution_authorizer = resolution_authorizer
        self.lease_validator = lease_validator
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS tia_tool_effect_operations (
                task_id TEXT NOT NULL,
                tool_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                correlation_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                approval_ref TEXT,
                payload_digest TEXT NOT NULL,
                state TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                resolution_actor_ref TEXT,
                resolution_evidence_ref TEXT,
                attempt_id TEXT,
                fencing_generation INTEGER,
                PRIMARY KEY(task_id, tool_id, idempotency_key)
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS tia_tool_effect_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                tool_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                outcome TEXT NOT NULL,
                occurred_at TEXT NOT NULL,
                actor_ref TEXT,
                evidence_ref TEXT,
                attempt_id TEXT,
                fencing_generation INTEGER,
                FOREIGN KEY(task_id, tool_id, idempotency_key)
                    REFERENCES tia_tool_effect_operations(task_id, tool_id, idempotency_key)
            )
        """)
        operation_columns = {row["name"] for row in self.db.execute("PRAGMA table_info(tia_tool_effect_operations)").fetchall()}
        if "attempt_id" not in operation_columns:
            self.db.execute("ALTER TABLE tia_tool_effect_operations ADD COLUMN attempt_id TEXT")
        if "fencing_generation" not in operation_columns:
            self.db.execute("ALTER TABLE tia_tool_effect_operations ADD COLUMN fencing_generation INTEGER")
        event_columns = {row["name"] for row in self.db.execute("PRAGMA table_info(tia_tool_effect_events)").fetchall()}
        if "attempt_id" not in event_columns:
            self.db.execute("ALTER TABLE tia_tool_effect_events ADD COLUMN attempt_id TEXT")
        if "fencing_generation" not in event_columns:
            self.db.execute("ALTER TABLE tia_tool_effect_events ADD COLUMN fencing_generation INTEGER")
        self.db.execute("""
            CREATE INDEX IF NOT EXISTS idx_tia_tool_effect_state
            ON tia_tool_effect_operations(state, updated_at)
        """)
        self.db.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS uq_tia_tool_effect_business_key
            ON tia_tool_effect_operations(business_id, tool_id, idempotency_key)
        """)
        self.db.commit()

    async def record_attempt(
        self,
        *,
        task_id: str,
        correlation_id: str,
        scope: Scope,
        tool_id: str,
        idempotency_key: str,
        approval_ref: str | None,
        payload_digest: str,
        outcome: str,
        attempt_id: str | None = None,
        fencing_generation: int | None = None,
    ) -> None:
        """Record ToolBroker's started/completed/outcome_unknown lifecycle."""
        if not isinstance(scope, Scope):
            raise ValueError("an exact Business scope is required")
        for name, value in (
            ("task_id", task_id), ("correlation_id", correlation_id),
            ("tool_id", tool_id), ("idempotency_key", idempotency_key),
            ("payload_digest", payload_digest),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if outcome not in {"started", "completed", "outcome_unknown"}:
            raise ValueError("unsupported tool-effect outcome")
        instant = _now_text()
        key = (task_id, tool_id, idempotency_key)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if self.lease_validator is not None:
                if (
                    not isinstance(attempt_id, str) or not attempt_id.strip()
                    or isinstance(fencing_generation, bool) or not isinstance(fencing_generation, int)
                    or not self.lease_validator(task_id, attempt_id, fencing_generation)
                ):
                    raise ToolEffectJournalError("Stale or unowned task attempt cannot write an authoritative tool effect")
            existing = self.db.execute(
                """SELECT * FROM tia_tool_effect_operations
                WHERE task_id=? AND tool_id=? AND idempotency_key=?""", key,
            ).fetchone()
            collision = self.db.execute(
                """SELECT task_id FROM tia_tool_effect_operations
                WHERE business_id=? AND tool_id=? AND idempotency_key=? AND task_id<>?""",
                (scope.business_id, tool_id, idempotency_key, task_id),
            ).fetchone()
            if collision is not None:
                raise ToolEffectReconciliationRequired(
                    "This Business-level tool idempotency key is already bound to another task"
                )
            if outcome == "started":
                if existing is not None:
                    raise ToolEffectReconciliationRequired(
                        "This tool idempotency key already has an execution record; reconcile before another attempt"
                    )
                self.db.execute(
                    """INSERT INTO tia_tool_effect_operations
                    (task_id,tool_id,idempotency_key,correlation_id,group_id,company_id,
                     business_id,approval_ref,payload_digest,state,created_at,updated_at,
                     attempt_id,fencing_generation)
                    VALUES(?,?,?,?,?,?,?,?,?,'STARTED',?,?,?,?)""",
                    (task_id, tool_id, idempotency_key, correlation_id, scope.group_id,
                     scope.company_id, scope.business_id, approval_ref, payload_digest,
                     instant, instant, attempt_id, fencing_generation),
                )
            else:
                if existing is None or existing["state"] != "STARTED":
                    raise ToolEffectReconciliationRequired(
                        "No matching started tool-effect operation exists for this outcome"
                    )
                if (
                    existing["payload_digest"] != payload_digest
                    or existing["business_id"] != scope.business_id
                    or existing["company_id"] != scope.company_id
                    or existing["group_id"] != scope.group_id
                    or existing["approval_ref"] != approval_ref
                    or existing["correlation_id"] != correlation_id
                ):
                    raise ToolEffectJournalError("Tool-effect identity, scope, approval or payload digest changed")
                state = "COMPLETED" if outcome == "completed" else "OUTCOME_UNKNOWN"
                self.db.execute(
                    """UPDATE tia_tool_effect_operations SET state=?,updated_at=?,
                    attempt_id=COALESCE(?,attempt_id),fencing_generation=COALESCE(?,fencing_generation)
                    WHERE task_id=? AND tool_id=? AND idempotency_key=? AND state='STARTED'""",
                    (state, instant, attempt_id, fencing_generation, *key),
                )
            self.db.execute(
                """INSERT INTO tia_tool_effect_events
                (task_id,tool_id,idempotency_key,outcome,occurred_at,attempt_id,fencing_generation)
                VALUES(?,?,?,?,?,?,?)""",
                (*key, outcome, instant, attempt_id, fencing_generation),
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def resolve(
        self,
        *,
        task_id: str,
        tool_id: str,
        idempotency_key: str,
        expected_state: str,
        resolution: str,
        actor_ref: str,
        evidence_ref: str,
    ) -> ToolEffectRecord:
        """Record a human reconciliation decision; never triggers another effect."""
        if expected_state not in {"STARTED", "OUTCOME_UNKNOWN"}:
            raise ValueError("only uncertain operations may be reconciled")
        if resolution not in {"confirmed_applied", "confirmed_not_applied"}:
            raise ValueError("resolution must be confirmed_applied or confirmed_not_applied")
        for name, value in (("actor_ref", actor_ref), ("evidence_ref", evidence_ref)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if self.resolution_authorizer is None:
            raise ToolEffectJournalError("A Foundation-backed reconciliation authorizer is required")
        existing = self.get(task_id, tool_id, idempotency_key)
        if existing is None or existing.state != expected_state:
            raise ToolEffectReconciliationRequired("Operation state changed or is not awaiting reconciliation")
        authorized = self.resolution_authorizer.authorize_reconciliation(
            actor_ref=actor_ref, business_id=existing.business_id, task_id=task_id,
            tool_id=tool_id, idempotency_key=idempotency_key,
            resolution=resolution, evidence_ref=evidence_ref,
        )
        if authorized is not True:
            raise ToolEffectJournalError("Foundation denied this effect reconciliation decision")
        instant = _now_text()
        key = (task_id, tool_id, idempotency_key)
        final_state = "RECONCILED_APPLIED" if resolution == "confirmed_applied" else "RECONCILED_NOT_APPLIED"
        self.db.execute("BEGIN IMMEDIATE")
        try:
            cursor = self.db.execute(
                """UPDATE tia_tool_effect_operations SET state=?,updated_at=?,
                resolution_actor_ref=?,resolution_evidence_ref=?
                WHERE task_id=? AND tool_id=? AND idempotency_key=? AND state=?""",
                (final_state, instant, actor_ref, evidence_ref, *key, expected_state),
            )
            if cursor.rowcount != 1:
                raise ToolEffectReconciliationRequired("Operation state changed or is not awaiting reconciliation")
            self.db.execute(
                """INSERT INTO tia_tool_effect_events
                (task_id,tool_id,idempotency_key,outcome,occurred_at,actor_ref,evidence_ref)
                VALUES(?,?,?,?,?,?,?)""",
                (*key, resolution, instant, actor_ref, evidence_ref),
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        record = self.get(task_id, tool_id, idempotency_key)
        if record is None:
            raise ToolEffectJournalError("Reconciled operation could not be read back")
        return record

    def get(self, task_id: str, tool_id: str, idempotency_key: str) -> ToolEffectRecord | None:
        row = self.db.execute(
            """SELECT * FROM tia_tool_effect_operations
            WHERE task_id=? AND tool_id=? AND idempotency_key=?""",
            (task_id, tool_id, idempotency_key),
        ).fetchone()
        if row is None:
            return None
        return ToolEffectRecord(
            task_id=row["task_id"], correlation_id=row["correlation_id"],
            group_id=row["group_id"], company_id=row["company_id"],
            business_id=row["business_id"], tool_id=row["tool_id"],
            idempotency_key=row["idempotency_key"], approval_ref=row["approval_ref"],
            payload_digest=row["payload_digest"], state=row["state"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            resolution_actor_ref=row["resolution_actor_ref"],
            resolution_evidence_ref=row["resolution_evidence_ref"],
            attempt_id=row["attempt_id"], fencing_generation=row["fencing_generation"],
        )

    def list_uncertain(self, *, business_id: str | None = None) -> tuple[ToolEffectRecord, ...]:
        """List STARTED and OUTCOME_UNKNOWN operations requiring reconciliation."""
        if business_id is None:
            rows = self.db.execute(
                """SELECT * FROM tia_tool_effect_operations
                WHERE state IN ('STARTED','OUTCOME_UNKNOWN') ORDER BY created_at,task_id"""
            ).fetchall()
        else:
            rows = self.db.execute(
                """SELECT * FROM tia_tool_effect_operations
                WHERE state IN ('STARTED','OUTCOME_UNKNOWN') AND business_id=?
                ORDER BY created_at,task_id""", (business_id,),
            ).fetchall()
        return tuple(
            ToolEffectRecord(
                task_id=row["task_id"], correlation_id=row["correlation_id"],
                group_id=row["group_id"], company_id=row["company_id"],
                business_id=row["business_id"], tool_id=row["tool_id"],
                idempotency_key=row["idempotency_key"], approval_ref=row["approval_ref"],
                payload_digest=row["payload_digest"], state=row["state"],
                created_at=datetime.fromisoformat(row["created_at"]),
                updated_at=datetime.fromisoformat(row["updated_at"]),
                resolution_actor_ref=row["resolution_actor_ref"],
                resolution_evidence_ref=row["resolution_evidence_ref"],
            )
            for row in rows
        )


class CompositeToolAuditSink:
    """Write to the durable effect journal and any additional audit sink."""

    def __init__(self, *sinks) -> None:
        if not sinks or any(sink is None or not callable(getattr(sink, "record_attempt", None)) for sink in sinks):
            raise ValueError("at least one valid tool audit sink is required")
        self.sinks = tuple(sinks)

    async def record_attempt(self, **event) -> None:
        # Preserve order: the durable local journal is written before optional
        # external audit anchors. Any failure is fail-closed by ToolBroker.
        for sink in self.sinks:
            await sink.record_attempt(**event)
