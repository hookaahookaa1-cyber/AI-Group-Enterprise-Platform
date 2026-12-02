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


@dataclass(frozen=True, slots=True)
class PreparedGroupToolAuditEvent:
    """Immutable, payload-free event envelope prepared before a local append."""
    sequence: int
    event_id: str
    principal_id: str
    employee_id: str
    task_id: str
    correlation_id: str
    group_id: str
    company_id: str | None
    business_id: str | None
    tool_ref: str
    idempotency_key: str
    payload_digest: str
    outcome: str
    approval_ref: str | None
    occurred_at: str
    previous_hash: str
    event_hash: str
    schema_version: int = 1
    stream_id: str = "group-tool-audit/global-v1"

    def __post_init__(self) -> None:
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 1:
            raise ValueError("prepared event sequence must be a positive integer")
        if self.schema_version != 1 or self.stream_id != "group-tool-audit/global-v1":
            raise ValueError("unsupported audit envelope schema or stream")
        for name in ("event_id", "principal_id", "employee_id", "task_id",
                     "correlation_id", "group_id", "tool_ref", "idempotency_key"):
            SQLiteGroupToolAuditSink._required_text(name, getattr(self, name))
        if re.fullmatch(r"[a-f0-9]{64}", self.payload_digest or "") is None:
            raise ValueError("payload_digest must be a lowercase SHA-256 hex digest")
        if self.outcome not in _ALLOWED_OUTCOMES:
            raise ValueError("outcome is not supported")
        if self.approval_ref is not None:
            SQLiteGroupToolAuditSink._required_text("approval_ref", self.approval_ref)
        if not isinstance(self.occurred_at, str) or not self.occurred_at:
            raise ValueError("occurred_at is required")
        if self.previous_hash and re.fullmatch(r"[a-f0-9]{64}", self.previous_hash) is None:
            raise ValueError("previous_hash must be empty or a SHA-256 digest")
        expected = SQLiteGroupToolAuditSink._hash_record(
            self.previous_hash, self.fields,
        )
        if self.event_hash != expected:
            raise ValueError("prepared event hash does not match its canonical fields")

    @property
    def fields(self) -> tuple[object, ...]:
        return (
            self.event_id, self.principal_id, self.employee_id, self.task_id,
            self.correlation_id, self.group_id, self.company_id, self.business_id,
            self.tool_ref, self.idempotency_key, self.payload_digest, self.outcome,
            self.approval_ref, self.occurred_at,
        )

    def canonical_envelope(self) -> dict[str, object]:
        """Return the privacy-minimized witness envelope, not the local audit record."""
        return {
            "schema_version": self.schema_version,
            "hash_algorithm": "sha-256",
            "hash_version": 1,
            "stream_id": self.stream_id,
            "sequence": self.sequence,
            "intent_id": self.event_id,
            "event_id": self.event_id,
            "group_id": self.group_id,
            "company_id": self.company_id,
            "business_id": self.business_id,
            "idempotency_key_digest": hashlib.sha256(
                self.idempotency_key.encode("utf-8")
            ).hexdigest(),
            "previous_hash": self.previous_hash,
            "event_hash": self.event_hash,
        }


class SQLiteGroupToolAuditSink:
    """Append-only SQLite reference audit sink; stores no tool payload or secret."""

    def __init__(self, connection: sqlite3.Connection, *, clock=None) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError("SQLiteGroupToolAuditSink cannot initialize schema inside an active transaction")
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
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS group_tool_audit_outbox (
                event_id TEXT PRIMARY KEY,
                stream_id TEXT NOT NULL,
                sequence INTEGER NOT NULL,
                event_hash TEXT NOT NULL,
                event_json TEXT NOT NULL,
                state TEXT NOT NULL CHECK(state IN (
                    'PENDING_WITNESS', 'WITNESSED', 'LOCAL_COMMITTED', 'COMPLETED'
                )),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        self.connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_group_tool_audit_outbox_pending "
            "ON group_tool_audit_outbox(stream_id, state, sequence)"
        )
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

    def prepare_attempt(
        self, *, principal_id: str, employee_id: str, task_id: str,
        correlation_id: str, scope: Scope, tool_ref: str,
        idempotency_key: str, payload_digest: str, outcome: str,
        approval_ref: str | None,
    ) -> PreparedGroupToolAuditEvent:
        """Build a stable event envelope without writing to the local audit table.

        The caller may submit canonical_envelope() to an independent witness before
        append_prepared(). The returned sequence/head is optimistic and is rechecked
        under the local write transaction; it is not an independent reservation.
        """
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
        sequence, previous_hash = self.chain_head()
        sequence += 1
        fields = (
            event_id, values["principal_id"], values["employee_id"], values["task_id"],
            values["correlation_id"], scope.group_id, scope.company_id, scope.business_id,
            values["tool_ref"], values["idempotency_key"], payload_digest, outcome,
            approval_ref, occurred_text,
        )
        event_hash = self._hash_record(previous_hash, fields)
        return PreparedGroupToolAuditEvent(
            sequence=sequence, event_id=event_id, principal_id=values["principal_id"],
            employee_id=values["employee_id"], task_id=values["task_id"],
            correlation_id=values["correlation_id"], group_id=scope.group_id,
            company_id=scope.company_id, business_id=scope.business_id,
            tool_ref=values["tool_ref"], idempotency_key=values["idempotency_key"],
            payload_digest=payload_digest, outcome=outcome, approval_ref=approval_ref,
            occurred_at=occurred_text, previous_hash=previous_hash, event_hash=event_hash,
        )

    @staticmethod
    def _serialize_prepared_event(event: PreparedGroupToolAuditEvent) -> str:
        return json.dumps({
            "sequence": event.sequence, "event_id": event.event_id,
            "principal_id": event.principal_id, "employee_id": event.employee_id,
            "task_id": event.task_id, "correlation_id": event.correlation_id,
            "group_id": event.group_id, "company_id": event.company_id,
            "business_id": event.business_id, "tool_ref": event.tool_ref,
            "idempotency_key": event.idempotency_key,
            "payload_digest": event.payload_digest, "outcome": event.outcome,
            "approval_ref": event.approval_ref, "occurred_at": event.occurred_at,
            "previous_hash": event.previous_hash, "event_hash": event.event_hash,
            "schema_version": event.schema_version, "stream_id": event.stream_id,
        }, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

    @staticmethod
    def _deserialize_prepared_event(raw: str) -> PreparedGroupToolAuditEvent:
        item = json.loads(raw)
        return PreparedGroupToolAuditEvent(**item)

    def stage_prepared_event(self, event: PreparedGroupToolAuditEvent) -> None:
        """Durably stage the exact metadata event before contacting the witness."""
        if not isinstance(event, PreparedGroupToolAuditEvent):
            raise TypeError("event must be a PreparedGroupToolAuditEvent")
        encoded = self._serialize_prepared_event(event)
        now = self.clock()
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("audit clock must return a timezone-aware datetime")
        timestamp = now.astimezone(timezone.utc).isoformat(timespec="microseconds")
        with self.connection:
            row = self.connection.execute(
                "SELECT event_json, stream_id, sequence, event_hash "
                "FROM group_tool_audit_outbox WHERE event_id=?", (event.event_id,),
            ).fetchone()
            if row is None:
                pending = self.connection.execute(
                    """SELECT event_id FROM group_tool_audit_outbox
                       WHERE stream_id=? AND state <> 'COMPLETED' LIMIT 1""",
                    (event.stream_id,),
                ).fetchone()
                if pending is not None:
                    raise AuditIntegrityError(
                        "another audit outbox event is unresolved; reconcile it before staging the next sequence"
                    )
            if row is not None:
                if row != (encoded, event.stream_id, event.sequence, event.event_hash):
                    raise AuditIntegrityError("outbox event ID is already bound to another event")
                return
            self.connection.execute(
                """INSERT INTO group_tool_audit_outbox
                   (event_id, stream_id, sequence, event_hash, event_json, state, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, 'PENDING_WITNESS', ?, ?)""",
                (event.event_id, event.stream_id, event.sequence, event.event_hash,
                 encoded, timestamp, timestamp),
            )

    def list_outbox_events(
        self, stream_id: str, *, include_completed: bool = False,
    ) -> tuple[tuple[PreparedGroupToolAuditEvent, str], ...]:
        states = ("PENDING_WITNESS", "WITNESSED", "LOCAL_COMMITTED", "COMPLETED")
        query = (
            "SELECT event_json, state FROM group_tool_audit_outbox WHERE stream_id=? "
        )
        if not include_completed:
            query += "AND state <> 'COMPLETED' "
        query += "ORDER BY sequence, event_id"
        rows = self.connection.execute(query, (stream_id,)).fetchall()
        return tuple((self._deserialize_prepared_event(row[0]), row[1]) for row in rows)

    def set_outbox_state(
        self, event_id: str, *, expected_state: str, new_state: str,
    ) -> None:
        allowed = {
            "PENDING_WITNESS": {"WITNESSED"},
            "WITNESSED": {"LOCAL_COMMITTED"},
            "LOCAL_COMMITTED": {"COMPLETED"},
            "COMPLETED": set(),
        }
        if new_state not in allowed.get(expected_state, set()):
            raise ValueError("invalid audit outbox state transition")
        now = self.clock().astimezone(timezone.utc).isoformat(timespec="microseconds")
        with self.connection:
            cursor = self.connection.execute(
                """UPDATE group_tool_audit_outbox SET state=?, updated_at=?
                   WHERE event_id=? AND state=?""",
                (new_state, now, event_id, expected_state),
            )
            if cursor.rowcount != 1:
                row = self.connection.execute(
                    "SELECT state FROM group_tool_audit_outbox WHERE event_id=?", (event_id,),
                ).fetchone()
                if row is None or row[0] != new_state:
                    raise AuditIntegrityError("audit outbox compare-and-set transition failed")

    def append_prepared(self, event: PreparedGroupToolAuditEvent) -> None:
        """Commit exactly the prepared envelope if its expected stream head is current."""
        if not isinstance(event, PreparedGroupToolAuditEvent):
            raise TypeError("event must be a PreparedGroupToolAuditEvent")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            latest = self.connection.execute(
                "SELECT COUNT(*), (SELECT event_hash FROM group_tool_audit_events ORDER BY rowid DESC LIMIT 1) "
                "FROM group_tool_audit_events"
            ).fetchone()
            current_sequence, current_hash = int(latest[0]), str(latest[1] or "")
            if event.sequence != current_sequence + 1 or event.previous_hash != current_hash:
                raise AuditIntegrityError(
                    "Prepared audit event is stale; re-read the stream head and reconcile its witness intent"
                )
            self.connection.execute("""
                INSERT INTO group_tool_audit_events (
                    event_id, principal_id, employee_id, task_id, correlation_id,
                    group_id, company_id, business_id, tool_ref, idempotency_key,
                    payload_digest, outcome, approval_ref, occurred_at, prev_hash, event_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (*event.fields, event.previous_hash, event.event_hash))
            # If this event was staged, advance its outbox state in the SAME transaction.
            outbox = self.connection.execute(
                "SELECT state FROM group_tool_audit_outbox WHERE event_id=?",
                (event.event_id,),
            ).fetchone()
            if outbox is not None:
                if outbox[0] not in {"WITNESSED", "LOCAL_COMMITTED"}:
                    raise AuditIntegrityError("outbox event must be witnessed before local append")
                now = self.clock().astimezone(timezone.utc).isoformat(timespec="microseconds")
                self.connection.execute(
                    """UPDATE group_tool_audit_outbox SET state='LOCAL_COMMITTED', updated_at=?
                       WHERE event_id=?""", (now, event.event_id),
                )
            self.connection.commit()
        except BaseException:
            # The local chain row and its outbox transition share this adapter-owned
            # transaction. Cancellation must roll both back before recovery retries.
            self.connection.rollback()
            raise

    async def record_attempt(
        self, *, principal_id: str, employee_id: str, task_id: str,
        correlation_id: str, scope: Scope, tool_ref: str,
        idempotency_key: str, payload_digest: str, outcome: str,
        approval_ref: str | None,
    ) -> None:
        """Legacy convenience path; it does not perform independent witness I/O."""
        event = self.prepare_attempt(
            principal_id=principal_id, employee_id=employee_id, task_id=task_id,
            correlation_id=correlation_id, scope=scope, tool_ref=tool_ref,
            idempotency_key=idempotency_key, payload_digest=payload_digest,
            outcome=outcome, approval_ref=approval_ref,
        )
        self.append_prepared(event)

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
