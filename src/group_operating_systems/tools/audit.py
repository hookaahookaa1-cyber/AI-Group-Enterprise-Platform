"""Durable metadata-only audit sink for Group Tool Broker calls."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext


_ALLOWED_OUTCOMES = frozenset({
    "started", "completed", "idempotent_replay", "failed", "outcome_unknown",
})


class AuditIntegrityError(RuntimeError):
    pass


class SQLiteGroupToolAuditSink:
    """Append-only SQLite reference audit sink; stores no tool payload or secret."""

    def __init__(self, connection: sqlite3.Connection, *, clock=None) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self.connection = connection
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS group_tool_audit_events (
                event_id TEXT PRIMARY KEY,
                principal_id TEXT NOT NULL,
                employee_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                correlation_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT,
                tool_ref TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                outcome TEXT NOT NULL CHECK(outcome IN (
                    'started', 'completed', 'idempotent_replay', 'failed', 'outcome_unknown'
                )),
                approval_ref TEXT,
                occurred_at TEXT NOT NULL,
                prev_hash TEXT NOT NULL DEFAULT '',
                event_hash TEXT NOT NULL DEFAULT ''
            )
        """)
        self.connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_group_tool_audit_task_time "
            "ON group_tool_audit_events(task_id, occurred_at, event_id)"
        )
        self.connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_group_tool_audit_scope_time "
            "ON group_tool_audit_events(group_id, company_id, business_id, occurred_at)"
        )
        columns = {row[1] for row in self.connection.execute(
            "PRAGMA table_info(group_tool_audit_events)"
        ).fetchall()}
        needs_backfill = False
        if "prev_hash" not in columns:
            self.connection.execute(
                "ALTER TABLE group_tool_audit_events ADD COLUMN prev_hash TEXT NOT NULL DEFAULT ''"
            )
            needs_backfill = True
        if "event_hash" not in columns:
            self.connection.execute(
                "ALTER TABLE group_tool_audit_events ADD COLUMN event_hash TEXT NOT NULL DEFAULT ''"
            )
            needs_backfill = True
        if needs_backfill:
            self._backfill_hash_chain()
        self.connection.commit()

    @staticmethod
    def _required_text(name: str, value: object, *, limit: int = 256) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise ValueError(f"{name} must be non-empty text of at most {limit} characters")
        return value

    @staticmethod
    def _hash_record(previous_hash: str, fields: tuple[object, ...]) -> str:
        material = json.dumps(
            [previous_hash, *fields], sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
        return hashlib.sha256(material).hexdigest()

    def _backfill_hash_chain(self) -> None:
        rows = self.connection.execute("""
            SELECT event_id, principal_id, employee_id, task_id, correlation_id,
                   group_id, company_id, business_id, tool_ref, idempotency_key,
                   payload_digest, outcome, approval_ref, occurred_at
            FROM group_tool_audit_events ORDER BY rowid
        """).fetchall()
        previous = ""
        for row in rows:
            fields = tuple(row)
            event_hash = self._hash_record(previous, fields)
            self.connection.execute(
                "UPDATE group_tool_audit_events SET prev_hash=?, event_hash=? WHERE event_id=?",
                (previous, event_hash, row[0]),
            )
            previous = event_hash

    async def record_attempt(
        self, *, principal_id: str, employee_id: str, task_id: str,
        correlation_id: str, scope: Scope, tool_ref: str,
        idempotency_key: str, payload_digest: str, outcome: str,
        approval_ref: str | None,
    ) -> None:
        values = {
            "principal_id": self._required_text("principal_id", principal_id),
            "employee_id": self._required_text("employee_id", employee_id),
            "task_id": self._required_text("task_id", task_id),
            "correlation_id": self._required_text("correlation_id", correlation_id),
            "tool_ref": self._required_text("tool_ref", tool_ref),
            "idempotency_key": self._required_text("idempotency_key", idempotency_key),
        }
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if not isinstance(payload_digest, str) or re.fullmatch(r"[a-f0-9]{64}", payload_digest) is None:
            raise ValueError("payload_digest must be a lowercase SHA-256 hex digest")
        if outcome not in _ALLOWED_OUTCOMES:
            raise ValueError("outcome is not a supported Group Tool audit outcome")
        if approval_ref is not None:
            approval_ref = self._required_text("approval_ref", approval_ref)
        occurred_at = self.clock()
        if not isinstance(occurred_at, datetime) or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
            raise ValueError("audit clock must return a timezone-aware datetime")
        occurred_text = occurred_at.astimezone(timezone.utc).isoformat(timespec="microseconds")
        event_id = uuid4().hex
        fields = (
            event_id, values["principal_id"], values["employee_id"], values["task_id"],
            values["correlation_id"], scope.group_id, scope.company_id, scope.business_id,
            values["tool_ref"], values["idempotency_key"], payload_digest, outcome,
            approval_ref, occurred_text,
        )
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            latest = self.connection.execute(
                "SELECT event_hash FROM group_tool_audit_events ORDER BY rowid DESC LIMIT 1"
            ).fetchone()
            previous_hash = latest[0] if latest else ""
            event_hash = self._hash_record(previous_hash, fields)
            self.connection.execute("""
                INSERT INTO group_tool_audit_events (
                    event_id, principal_id, employee_id, task_id, correlation_id,
                    group_id, company_id, business_id, tool_ref, idempotency_key,
                    payload_digest, outcome, approval_ref, occurred_at, prev_hash, event_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (*fields, previous_hash, event_hash))
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def verify_chain(self) -> "AuditChainVerification":
        rows = self.connection.execute("""
            SELECT event_id, principal_id, employee_id, task_id, correlation_id,
                   group_id, company_id, business_id, tool_ref, idempotency_key,
                   payload_digest, outcome, approval_ref, occurred_at, prev_hash, event_hash
            FROM group_tool_audit_events ORDER BY rowid
        """).fetchall()
        previous = ""
        for row in rows:
            fields = tuple(row[:14])
            expected = self._hash_record(previous, fields)
            if row[14] != previous or row[15] != expected:
                return AuditChainVerification(
                    valid=False, event_count=len(rows), first_invalid_event_id=row[0],
                )
            previous = row[15]
        return AuditChainVerification(valid=True, event_count=len(rows), first_invalid_event_id=None)

    def chain_head(self) -> tuple[int, str]:
        row = self.connection.execute(
            "SELECT COUNT(*), (SELECT event_hash FROM group_tool_audit_events ORDER BY rowid DESC LIMIT 1) "
            "FROM group_tool_audit_events"
        ).fetchone()
        return int(row[0]), str(row[1] or "")

    def hash_at(self, sequence: int) -> str | None:
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
            raise ValueError("sequence must be a positive integer")
        row = self.connection.execute(
            "SELECT event_hash FROM group_tool_audit_events ORDER BY rowid LIMIT 1 OFFSET ?",
            (sequence - 1,),
        ).fetchone()
        return str(row[0]) if row is not None else None


@dataclass(frozen=True, slots=True)
class AuditChainVerification:
    valid: bool
    event_count: int
    first_invalid_event_id: str | None


@dataclass(frozen=True, slots=True)
class GroupToolAuditRecord:
    """Bounded metadata-only audit view; deliberately excludes digest and idempotency key."""
    event_id: str
    principal_id: str
    employee_id: str
    task_id: str
    correlation_id: str
    scope: Scope
    tool_ref: str
    outcome: str
    approval_ref: str | None
    occurred_at: datetime


class SQLiteGroupToolAuditReader:
    """Exact-scope, permission-gated reader for Group Tool audit metadata."""

    def __init__(self, connection: sqlite3.Connection, context_verifier, authorizer, *,
                 permission_ref: str = "group.tool.audit.read") -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        if context_verifier is None or not callable(getattr(context_verifier, "verify", None)):
            raise ValueError("A trusted-context verifier is required")
        if authorizer is None or not callable(getattr(authorizer, "require_scope", None)):
            raise ValueError("A Foundation scope authorizer is required")
        self.connection = connection
        self.audit_sink = SQLiteGroupToolAuditSink(connection)
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.permission_ref = SQLiteGroupToolAuditSink._required_text(
            "permission_ref", permission_ref, limit=128,
        )

    def list_events(self, context: TrustedRequestContext, *, scope: Scope,
                    limit: int = 50, before: datetime | None = None) -> tuple[GroupToolAuditRecord, ...]:
        if not isinstance(context, TrustedRequestContext):
            raise TypeError("A Foundation trusted request context is required")
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("limit must be an integer between 1 and 100")
        if before is not None and (
            not isinstance(before, datetime) or before.tzinfo is None or before.utcoffset() is None
        ):
            raise ValueError("before must be timezone-aware")
        trusted = self.context_verifier.verify(context)
        if not isinstance(trusted, TrustedRequestContext):
            raise PermissionError("Foundation context verifier returned an invalid principal")
        self.authorizer.require_scope(
            trusted.principal.employee_id, self.permission_ref, scope,
        )
        integrity = self.audit_sink.verify_chain()
        if not integrity.valid:
            raise AuditIntegrityError("Group Tool audit chain integrity verification failed")
        query = (
            "SELECT event_id, principal_id, employee_id, task_id, correlation_id, "
            "group_id, company_id, business_id, tool_ref, outcome, approval_ref, occurred_at "
            "FROM group_tool_audit_events "
            "WHERE group_id=? AND company_id IS ? AND business_id IS ?"
        )
        args: list[object] = [scope.group_id, scope.company_id, scope.business_id]
        if before is not None:
            query += " AND occurred_at < ?"
            args.append(before.astimezone(timezone.utc).isoformat(timespec="microseconds"))
        query += " ORDER BY occurred_at DESC, event_id DESC LIMIT ?"
        args.append(limit)
        rows = self.connection.execute(query, tuple(args)).fetchall()
        return tuple(
            GroupToolAuditRecord(
                event_id=row[0], principal_id=row[1], employee_id=row[2],
                task_id=row[3], correlation_id=row[4],
                scope=Scope(row[5], company_id=row[6], business_id=row[7]),
                tool_ref=row[8], outcome=row[9], approval_ref=row[10],
                occurred_at=datetime.fromisoformat(row[11]),
            )
            for row in rows
        )
