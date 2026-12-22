"""PostgreSQL Foundation audit-event participant.

This adapter preserves the current SQLite audit table's nullable event_id and
correlation_id semantics. It exposes both a caller-owned transaction participant
and a separate transaction-owner typed append/exact lookup contract; it is not
an independent witness.
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
from typing import Any, Iterator

from .repository import (
    AUDIT_EVENT_IMMUTABLE_FIELDS, AuditAppendReceipt, AuditAppendStatus,
    AuditEvent, AuditEventLookupResult, AuditEventLookupStatus,
    audit_event_content_sha256,
)
from .errors import DuplicateRecordError
from .audit_contract import (
    AppendDisposition, ExactEventDisposition, ExactEventLookupResult,
    FoundationAuditAppendReceipt, FoundationAuditEnvelopeV1,
)


def _audit_event_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_legacy_compatible_audit_events",
            statements=(
                """CREATE TABLE IF NOT EXISTS audit_events (
                    event_id TEXT,
                    actor_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    resource_type TEXT NOT NULL,
                    resource_id TEXT NOT NULL,
                    scope_key TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    occurred_at TEXT NOT NULL DEFAULT '',
                    correlation_id TEXT
                )""",
                """CREATE UNIQUE INDEX IF NOT EXISTS audit_events_event_id_uq
                   ON audit_events(event_id)""",
            ),
            verification_queries=(
                """SELECT COUNT(*)=10
                    AND SUM(CASE WHEN column_name='event_id' AND data_type='text' AND is_nullable='YES' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='actor_id' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='action' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='resource_type' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='resource_id' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='scope_key' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='outcome' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='reason' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='occurred_at' AND data_type='text' AND is_nullable='NO' AND column_default=quote_literal('') || '::text' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='correlation_id' AND data_type='text' AND is_nullable='YES' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                   FROM information_schema.columns
                   WHERE table_schema=current_schema() AND table_name='audit_events'""",
                """SELECT COUNT(*)=1
                    AND COUNT(*) FILTER (WHERE i.indisunique AND NOT i.indisprimary AND i.indpred IS NULL AND i.indnkeyatts=1)=1
                    AND COUNT(*) FILTER (WHERE idx.relname='audit_events_event_id_uq')=1
                    AND (SELECT array_agg(a.attname ORDER BY k.ordinality)
                         FROM pg_index ix
                         JOIN pg_class ixrel ON ixrel.oid=ix.indexrelid
                         JOIN pg_class tbl ON tbl.oid=ix.indrelid
                         CROSS JOIN LATERAL unnest(ix.indkey) WITH ORDINALITY AS k(attnum,ordinality)
                         JOIN pg_attribute a ON a.attrelid=tbl.oid AND a.attnum=k.attnum
                         WHERE ixrel.relname='audit_events_event_id_uq'
                           AND tbl.oid=to_regclass('audit_events')
                           AND k.ordinality<=ix.indnkeyatts)=ARRAY['event_id']::name[]
                   FROM pg_index i
                   JOIN pg_class idx ON idx.oid=i.indexrelid
                   WHERE i.indrelid=to_regclass('audit_events')""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM audit_events
                    WHERE (event_id IS NOT NULL AND pg_typeof(event_id)::text<>'text')
                       OR pg_typeof(actor_id)::text<>'text'
                       OR pg_typeof(action)::text<>'text'
                       OR pg_typeof(resource_type)::text<>'text'
                       OR pg_typeof(resource_id)::text<>'text'
                       OR pg_typeof(scope_key)::text<>'text'
                       OR pg_typeof(outcome)::text<>'text'
                       OR pg_typeof(reason)::text<>'text'
                       OR pg_typeof(occurred_at)::text<>'text'
                       OR (correlation_id IS NOT NULL AND pg_typeof(correlation_id)::text<>'text')
                )""",
            ),
        ),
    )


def _typed_audit_event_migrations():
    """Versioned expansion of the same authoritative audit_events table."""
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="typed_source_namespaced_envelope_on_legacy_audit_events",
            statements=(
                """CREATE TABLE IF NOT EXISTS audit_events (
                    event_id TEXT,
                    actor_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    resource_type TEXT NOT NULL,
                    resource_id TEXT NOT NULL,
                    scope_key TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    occurred_at TEXT NOT NULL DEFAULT '',
                    correlation_id TEXT,
                    source_system TEXT,
                    source_event_id TEXT,
                    schema_version SMALLINT,
                    immutable_content BYTEA
                )""",
                "ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS source_system TEXT",
                "ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS source_event_id TEXT",
                "ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS schema_version SMALLINT",
                "ALTER TABLE audit_events ADD COLUMN IF NOT EXISTS immutable_content BYTEA",
                """ALTER TABLE audit_events
                   ADD CONSTRAINT audit_events_typed_fields_all_or_none_ck
                   CHECK (
                       (source_system IS NULL AND source_event_id IS NULL
                        AND schema_version IS NULL AND immutable_content IS NULL)
                       OR
                       (source_system IS NOT NULL AND source_event_id IS NOT NULL
                        AND schema_version IS NOT NULL AND immutable_content IS NOT NULL)
                   )""",
                "CREATE UNIQUE INDEX IF NOT EXISTS audit_events_event_id_uq ON audit_events(event_id)",
                """CREATE UNIQUE INDEX IF NOT EXISTS audit_events_source_identity_uq
                   ON audit_events(source_system, source_event_id)
                   WHERE source_system IS NOT NULL AND source_event_id IS NOT NULL""",
            ),
            verification_queries=(
                """SELECT COUNT(*)>=14
                    AND SUM(CASE WHEN column_name='event_id' AND data_type='text' AND is_nullable='YES' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='actor_id' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='action' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='resource_type' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='resource_id' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='scope_key' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='outcome' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='reason' AND data_type='text' AND is_nullable='NO' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='occurred_at' AND data_type='text' AND is_nullable='NO' AND column_default=quote_literal('') || '::text' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='correlation_id' AND data_type='text' AND is_nullable='YES' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='source_system' AND data_type='text' AND is_nullable='YES' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='source_event_id' AND data_type='text' AND is_nullable='YES' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='schema_version' AND data_type='smallint' AND is_nullable='YES' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='immutable_content' AND data_type='bytea' AND is_nullable='YES' AND column_default IS NULL THEN 1 ELSE 0 END)=1
                   FROM information_schema.columns
                   WHERE table_schema=current_schema() AND table_name='audit_events'""",
                """SELECT COUNT(*) FILTER (
                        WHERE idx.relname='audit_events_event_id_uq'
                          AND i.indisunique AND NOT i.indisprimary
                          AND i.indpred IS NULL AND i.indnkeyatts=1
                          AND (SELECT array_agg(a.attname ORDER BY k.ordinality)
                               FROM pg_index ix
                               JOIN pg_class ixrel ON ixrel.oid=ix.indexrelid
                               JOIN pg_class tbl ON tbl.oid=ix.indrelid
                               CROSS JOIN LATERAL unnest(ix.indkey) WITH ORDINALITY AS k(attnum,ordinality)
                               JOIN pg_attribute a ON a.attrelid=tbl.oid AND a.attnum=k.attnum
                               WHERE ixrel.relname='audit_events_event_id_uq'
                                 AND tbl.oid=to_regclass('audit_events')
                                 AND k.ordinality<=ix.indnkeyatts)=ARRAY['event_id']::name[]
                    )=1
                    AND COUNT(*) FILTER (
                        WHERE idx.relname='audit_events_source_identity_uq'
                          AND i.indisunique AND NOT i.indisprimary
                          AND i.indpred IS NOT NULL AND i.indnkeyatts=2
                          AND (SELECT array_agg(a.attname ORDER BY k.ordinality)
                               FROM pg_index ix
                               JOIN pg_class ixrel ON ixrel.oid=ix.indexrelid
                               JOIN pg_class tbl ON tbl.oid=ix.indrelid
                               CROSS JOIN LATERAL unnest(ix.indkey) WITH ORDINALITY AS k(attnum,ordinality)
                               JOIN pg_attribute a ON a.attrelid=tbl.oid AND a.attnum=k.attnum
                               WHERE ixrel.relname='audit_events_source_identity_uq'
                                 AND tbl.oid=to_regclass('audit_events')
                                 AND k.ordinality<=ix.indnkeyatts)=ARRAY['source_system','source_event_id']::name[]
                          AND pg_get_expr(i.indpred,i.indrelid) LIKE '%source_system IS NOT NULL%'
                          AND pg_get_expr(i.indpred,i.indrelid) LIKE '%source_event_id IS NOT NULL%'
                    )=1
                   FROM pg_index i
                   JOIN pg_class idx ON idx.oid=i.indexrelid
                   WHERE i.indrelid=to_regclass('audit_events') AND NOT i.indisprimary""",
                """SELECT COUNT(*) FILTER (
                        WHERE conname='audit_events_typed_fields_all_or_none_ck'
                          AND contype='c'
                          AND pg_get_constraintdef(oid) LIKE '%source_system IS NULL%'
                          AND pg_get_constraintdef(oid) LIKE '%source_event_id IS NULL%'
                          AND pg_get_constraintdef(oid) LIKE '%schema_version IS NULL%'
                          AND pg_get_constraintdef(oid) LIKE '%immutable_content IS NULL%'
                          AND pg_get_constraintdef(oid) LIKE '%source_system IS NOT NULL%'
                          AND pg_get_constraintdef(oid) LIKE '%source_event_id IS NOT NULL%'
                          AND pg_get_constraintdef(oid) LIKE '%schema_version IS NOT NULL%'
                          AND pg_get_constraintdef(oid) LIKE '%immutable_content IS NOT NULL%'
                    )=1
                   FROM pg_constraint WHERE conrelid=to_regclass('audit_events')""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM audit_events
                    WHERE NOT (
                        (source_system IS NULL AND source_event_id IS NULL
                         AND schema_version IS NULL AND immutable_content IS NULL)
                        OR
                        (source_system IS NOT NULL AND source_event_id IS NOT NULL
                         AND schema_version>=1 AND immutable_content IS NOT NULL)
                    )
                )""",
            ),
        ),
    )


class PostgreSQLFoundationAuditStore:
    """Caller-managed Foundation audit append participant on one psycopg connection.

    append_audit never commits or rolls back. transaction() owns a transaction
    only when the connection is idle; inside a caller transaction psycopg
    creates a savepoint, so the outer owner retains final commit/rollback.
    """

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "execute", None)) or not hasattr(connection, "info"):
            raise TypeError("a caller-managed psycopg connection is required")
        self._connection = connection
        self._staged_by_transaction: dict[str, dict[tuple[str, str], int]] = {}
        from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner

        runner = PostgresSchemaMigrationRunner(connection)
        if connection.info.transaction_status == 0:
            runner.apply("group_foundation.audit_events.typed_contract", _typed_audit_event_migrations())
        else:
            runner.verify("group_foundation.audit_events.typed_contract", _typed_audit_event_migrations())

    @property
    def connection(self):
        """Exact connection identity for Unit-of-Work composition."""
        return self._connection

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self._connection.transaction():
            yield

    def append_audit(self, event: AuditEvent) -> None:
        if not isinstance(event, AuditEvent):
            raise TypeError("event must be a Foundation AuditEvent")
        try:
            self._connection.execute(
                """INSERT INTO audit_events
                   (event_id,actor_id,action,resource_type,resource_id,scope_key,
                    outcome,reason,occurred_at,correlation_id)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (event.event_id, event.actor_id, event.action, event.resource_type,
                 event.resource_id, event.scope_key, event.outcome, event.reason,
                 event.occurred_at, event.correlation_id),
            )
        except Exception as exc:
            if getattr(exc, "sqlstate", None) == "23505":
                raise DuplicateRecordError(
                    f"Audit event already exists: {event.event_id}"
                ) from exc
            raise


    def _lookup_audit_event_in_current_transaction(
        self, expected: AuditEvent,
    ) -> AuditEventLookupResult:
        if not isinstance(expected, AuditEvent) or not expected.event_id:
            return AuditEventLookupResult(
                AuditEventLookupStatus.UNKNOWN_INCOMPLETE,
                getattr(expected, "event_id", ""),
                result_code="INVALID_LOOKUP_REQUEST",
            )
        try:
            if self._connection.execute("SELECT pg_is_in_recovery()").fetchone()[0]:
                return AuditEventLookupResult(
                    AuditEventLookupStatus.UNKNOWN_INCOMPLETE, expected.event_id,
                    result_code="READ_REPLICA_NOT_AUTHORITATIVE",
                )
            row = self._connection.execute(
                """SELECT event_id,actor_id,action,resource_type,resource_id,scope_key,
                          outcome,reason,occurred_at,correlation_id
                   FROM audit_events WHERE event_id=%s""",
                (expected.event_id,),
            ).fetchone()
        except Exception:
            return AuditEventLookupResult(
                AuditEventLookupStatus.UNKNOWN_INCOMPLETE, expected.event_id,
                result_code="LOOKUP_UNAVAILABLE",
            )
        if row is None:
            return AuditEventLookupResult(
                AuditEventLookupStatus.NOT_FOUND_COMPLETE, expected.event_id,
                result_code="PRIMARY_UNIQUE_INDEX_NOT_FOUND",
            )
        existing = AuditEvent(
            row[0], row[1], row[2], row[3], row[4], row[5], row[6],
            row[7], row[8] or "", row[9],
        )
        if any(
            getattr(existing, key) != getattr(expected, key)
            for key in AUDIT_EVENT_IMMUTABLE_FIELDS
        ):
            return AuditEventLookupResult(
                AuditEventLookupStatus.FOUND_CONFLICT, expected.event_id,
                event=existing, result_code="EVENT_ID_CONTENT_CONFLICT",
            )
        return AuditEventLookupResult(
            AuditEventLookupStatus.FOUND_EXACT, expected.event_id,
            event=existing, result_code="EXACT_MATCH",
        )

    def lookup_audit_event(self, expected: AuditEvent) -> AuditEventLookupResult:
        """Read one exact event from the authoritative primary outside caller transactions."""
        if not isinstance(expected, AuditEvent) or not expected.event_id:
            return AuditEventLookupResult(
                AuditEventLookupStatus.UNKNOWN_INCOMPLETE,
                getattr(expected, "event_id", ""),
                result_code="INVALID_LOOKUP_REQUEST",
            )
        if self._connection.info.transaction_status != 0:
            return AuditEventLookupResult(
                AuditEventLookupStatus.UNKNOWN_INCOMPLETE, expected.event_id,
                result_code="CALLER_TRANSACTION_ACTIVE",
            )
        try:
            with self._connection.transaction():
                result = self._lookup_audit_event_in_current_transaction(expected)
        except Exception:
            return AuditEventLookupResult(
                AuditEventLookupStatus.UNKNOWN_INCOMPLETE, expected.event_id,
                result_code="LOOKUP_UNAVAILABLE",
            )
        return result

    def append_audit_once(
        self, event: AuditEvent, *, allow_staged: bool = False,
    ) -> AuditAppendReceipt:
        """Return COMMITTED, or STAGED only for an explicitly atomic caller UoW."""
        fingerprint = audit_event_content_sha256(event) if isinstance(event, AuditEvent) else ""
        event_id = getattr(event, "event_id", "")
        if not isinstance(event, AuditEvent) or not isinstance(event_id, str) or not event_id.strip():
            return AuditAppendReceipt(
                AuditAppendStatus.REJECTED, event_id, fingerprint,
                "PREWRITE_VALIDATION_REJECTED",
            )

        if self._connection.info.transaction_status != 0:
            if not allow_staged:
                return AuditAppendReceipt(
                    AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                    "CALLER_TRANSACTION_ACTIVE",
                )
            try:
                transaction_ref = str(
                    self._connection.execute("SELECT pg_current_xact_id()::text").fetchone()[0]
                )
            except Exception:
                return AuditAppendReceipt(
                    AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                    "COMMIT_OUTCOME_UNKNOWN",
                )
            lookup = self._lookup_audit_event_in_current_transaction(event)
            if lookup.status is AuditEventLookupStatus.FOUND_CONFLICT:
                return AuditAppendReceipt(
                    AuditAppendStatus.CONFLICT, event_id, fingerprint,
                    "EVENT_ID_CONTENT_CONFLICT",
                )
            if lookup.status is AuditEventLookupStatus.UNKNOWN_INCOMPLETE:
                return AuditAppendReceipt(
                    AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                    lookup.result_code,
                )
            if lookup.status is AuditEventLookupStatus.NOT_FOUND_COMPLETE:
                try:
                    self.append_audit(event)
                except Exception:
                    return AuditAppendReceipt(
                        AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                        "COMMIT_OUTCOME_UNKNOWN",
                    )
                verified = self._lookup_audit_event_in_current_transaction(event)
                if verified.status is AuditEventLookupStatus.FOUND_CONFLICT:
                    return AuditAppendReceipt(
                        AuditAppendStatus.CONFLICT, event_id, fingerprint,
                        "EVENT_ID_CONTENT_CONFLICT",
                    )
                if verified.status is not AuditEventLookupStatus.FOUND_EXACT:
                    return AuditAppendReceipt(
                        AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                        verified.result_code or "LOOKUP_UNAVAILABLE",
                    )
            return AuditAppendReceipt(
                AuditAppendStatus.STAGED, event_id, fingerprint,
                "STAGED_IN_CALLER_UNIT_OF_WORK", transaction_ref=transaction_ref,
            )

        try:
            with self._connection.transaction():
                lookup = self._lookup_audit_event_in_current_transaction(event)
                if lookup.status is AuditEventLookupStatus.FOUND_CONFLICT:
                    return AuditAppendReceipt(
                        AuditAppendStatus.CONFLICT, event_id, fingerprint,
                        "EVENT_ID_CONTENT_CONFLICT",
                    )
                if lookup.status is AuditEventLookupStatus.UNKNOWN_INCOMPLETE:
                    return AuditAppendReceipt(
                        AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                        lookup.result_code,
                    )
                if lookup.status is AuditEventLookupStatus.NOT_FOUND_COMPLETE:
                    self.append_audit(event)
                    verified = self._lookup_audit_event_in_current_transaction(event)
                    if verified.status is not AuditEventLookupStatus.FOUND_EXACT:
                        raise RuntimeError("Foundation audit append read-back was not exact")
            return AuditAppendReceipt(
                AuditAppendStatus.COMMITTED, event_id, fingerprint,
                "ALREADY_COMMITTED" if lookup.status is AuditEventLookupStatus.FOUND_EXACT else "COMMITTED_INSERTED",
            )
        except DuplicateRecordError:
            lookup = self.lookup_audit_event(event)
            if lookup.status is AuditEventLookupStatus.FOUND_EXACT:
                return AuditAppendReceipt(AuditAppendStatus.COMMITTED, event_id, fingerprint, "ALREADY_COMMITTED")
            if lookup.status is AuditEventLookupStatus.FOUND_CONFLICT:
                return AuditAppendReceipt(AuditAppendStatus.CONFLICT, event_id, fingerprint, "EVENT_ID_CONTENT_CONFLICT")
            return AuditAppendReceipt(AuditAppendStatus.UNKNOWN, event_id, fingerprint, "LOOKUP_UNAVAILABLE")
        except Exception:
            lookup = self.lookup_audit_event(event)
            if lookup.status is AuditEventLookupStatus.FOUND_EXACT:
                return AuditAppendReceipt(AuditAppendStatus.COMMITTED, event_id, fingerprint, "ACK_LOSS_CONFIRMED")
            if lookup.status is AuditEventLookupStatus.FOUND_CONFLICT:
                return AuditAppendReceipt(AuditAppendStatus.CONFLICT, event_id, fingerprint, "EVENT_ID_CONTENT_CONFLICT")
            return AuditAppendReceipt(AuditAppendStatus.UNKNOWN, event_id, fingerprint, "COMMIT_OUTCOME_UNKNOWN")


    @staticmethod
    def _typed_legacy_event_id(identity: tuple[str, str]) -> str:
        """Map the namespaced identity pair to the legacy globally unique event_id."""
        source_system = identity[0].encode("utf-8")
        source_event_id = identity[1].encode("utf-8")
        framed = (
            b"foundation-audit-identity:v1" + bytes((0,))
            + len(source_system).to_bytes(8, "big") + source_system
            + len(source_event_id).to_bytes(8, "big") + source_event_id
        )
        return "fnd-audit:v1:" + hashlib.sha256(framed).hexdigest()

    @staticmethod
    def _typed_identity_lock_key(identity: tuple[str, str]) -> int:
        source_system = identity[0].encode("utf-8")
        source_event_id = identity[1].encode("utf-8")
        framed = (
            b"foundation-audit-lock:v1" + bytes((0,))
            + len(source_system).to_bytes(8, "big") + source_system
            + len(source_event_id).to_bytes(8, "big") + source_event_id
        )
        return int.from_bytes(hashlib.sha256(framed).digest()[:8], "big", signed=True)

    @staticmethod
    def _typed_immutable_content(envelope: FoundationAuditEnvelopeV1) -> bytes:
        text_values = (
            envelope.source_system, envelope.source_event_id,
            envelope.producer_event_name, envelope.actor_ref, envelope.actor_kind,
            envelope.scope_ref, envelope.resource_type, envelope.resource_id,
            envelope.outcome, envelope.occurred_at, envelope.correlation_id,
            envelope.policy_class_ref or "", *envelope.provenance_refs,
        )
        if any(chr(0) in value for value in text_values):
            raise ValueError("PostgreSQL text references cannot contain NUL")
        return envelope.canonical_immutable_content().encode("utf-8")

    @staticmethod
    def _decode_typed_envelope(content: bytes) -> FoundationAuditEnvelopeV1:
        payload = json.loads(bytes(content).decode("utf-8"))
        payload["provenance_refs"] = tuple(payload["provenance_refs"])
        return FoundationAuditEnvelopeV1(**payload)

    def current_transaction_ref(self) -> str:
        """Return a reference bound to this connection and its active PostgreSQL transaction."""
        if self._connection.info.transaction_status == 0:
            raise RuntimeError("a caller-owned PostgreSQL transaction must already be active")
        xid = self._connection.execute(
            "SELECT pg_current_xact_id()::text"
        ).fetchone()[0]
        return f"pg-uow:{id(self._connection)}:{xid}"

    def _lookup_typed_envelope_in_current_transaction(
        self, expected: FoundationAuditEnvelopeV1,
    ) -> ExactEventLookupResult:
        if not isinstance(expected, FoundationAuditEnvelopeV1):
            raise TypeError("expected must be a FoundationAuditEnvelopeV1")
        try:
            if self._connection.execute("SELECT pg_is_in_recovery()").fetchone()[0]:
                return ExactEventLookupResult(
                    expected.identity, ExactEventDisposition.UNKNOWN,
                )
            # Serialize exact absence checks with every typed append for this
            # identity. A plain MVCC SELECT could miss another writer's
            # uncommitted insert and incorrectly claim complete absence.
            self._connection.execute(
                "SELECT pg_advisory_xact_lock(%s)",
                (self._typed_identity_lock_key(expected.identity),),
            )
            row = self._connection.execute(
                """SELECT event_id, schema_version, immutable_content
                   FROM audit_events
                   WHERE source_system=%s AND source_event_id=%s""",
                expected.identity,
            ).fetchone()
        except Exception:
            return ExactEventLookupResult(
                expected.identity, ExactEventDisposition.UNKNOWN,
            )
        if row is None:
            # The constructor verifies the source-pair unique index. On the
            # authoritative primary, this exact-key absence is complete.
            return ExactEventLookupResult(
                expected.identity, ExactEventDisposition.NOT_FOUND_COMPLETE,
            )
        legacy_event_id, schema_version, immutable_content = row
        if (
            legacy_event_id != self._typed_legacy_event_id(expected.identity)
            or schema_version != expected.schema_version
            or immutable_content is None
        ):
            return ExactEventLookupResult(
                expected.identity, ExactEventDisposition.UNKNOWN,
            )
        try:
            stored = self._decode_typed_envelope(immutable_content)
        except (TypeError, ValueError, KeyError, UnicodeDecodeError, json.JSONDecodeError):
            return ExactEventLookupResult(
                expected.identity, ExactEventDisposition.UNKNOWN,
            )
        if stored.identity != expected.identity:
            return ExactEventLookupResult(
                expected.identity, ExactEventDisposition.UNKNOWN,
            )
        disposition = (
            ExactEventDisposition.FOUND_MATCH
            if bytes(immutable_content) == self._typed_immutable_content(expected)
            else ExactEventDisposition.FOUND_CONFLICT
        )
        return ExactEventLookupResult(expected.identity, disposition, stored)

    def read_exact(
        self, expected: FoundationAuditEnvelopeV1,
    ) -> ExactEventLookupResult:
        """Read one source-namespaced event from the authoritative primary."""
        if not isinstance(expected, FoundationAuditEnvelopeV1):
            raise TypeError("expected must be a FoundationAuditEnvelopeV1")
        if self._connection.info.transaction_status != 0:
            return ExactEventLookupResult(
                expected.identity, ExactEventDisposition.UNKNOWN,
            )
        try:
            with self._connection.transaction():
                result = self._lookup_typed_envelope_in_current_transaction(expected)
        except Exception:
            return ExactEventLookupResult(
                expected.identity, ExactEventDisposition.UNKNOWN,
            )
        return result

    def _insert_typed_envelope(self, envelope: FoundationAuditEnvelopeV1) -> None:
        immutable_content = self._typed_immutable_content(envelope)
        self._connection.execute(
            """INSERT INTO audit_events
               (event_id,actor_id,action,resource_type,resource_id,scope_key,
                outcome,reason,occurred_at,correlation_id,
                source_system,source_event_id,schema_version,immutable_content)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                self._typed_legacy_event_id(envelope.identity),
                envelope.actor_ref,
                envelope.producer_event_name,
                envelope.resource_type,
                envelope.resource_id,
                envelope.scope_ref,
                envelope.outcome,
                "",
                envelope.occurred_at,
                envelope.correlation_id,
                envelope.source_system,
                envelope.source_event_id,
                envelope.schema_version,
                immutable_content,
            ),
        )

    def _legacy_event_id_is_owned_by_another_identity(
        self, envelope: FoundationAuditEnvelopeV1,
    ) -> bool | None:
        if self._connection.info.transaction_status != 0:
            return None
        try:
            with self._connection.transaction():
                if self._connection.execute("SELECT pg_is_in_recovery()").fetchone()[0]:
                    return None
                row = self._connection.execute(
                    "SELECT source_system,source_event_id FROM audit_events WHERE event_id=%s",
                    (self._typed_legacy_event_id(envelope.identity),),
                ).fetchone()
        except Exception:
            return None
        return row is not None and (row[0], row[1]) != envelope.identity

    def append(
        self,
        envelope: FoundationAuditEnvelopeV1,
        *,
        transaction_ref: str | None = None,
    ) -> FoundationAuditAppendReceipt:
        """Append one typed envelope, preserving standalone and caller-owned transaction semantics."""
        if not isinstance(envelope, FoundationAuditEnvelopeV1):
            raise TypeError("envelope must be a FoundationAuditEnvelopeV1")
        try:
            self._typed_immutable_content(envelope)
            self._typed_legacy_event_id(envelope.identity)
        except (UnicodeEncodeError, ValueError):
            return FoundationAuditAppendReceipt.for_envelope(
                envelope, AppendDisposition.REJECTED,
            )

        if self._connection.info.transaction_status != 0:
            if not isinstance(transaction_ref, str) or not transaction_ref.strip():
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.REJECTED,
                )
            try:
                current_ref = self.current_transaction_ref()
            except Exception:
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.UNKNOWN,
                    transaction_ref=transaction_ref,
                )
            if current_ref != transaction_ref:
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.REJECTED,
                )
            lookup = self._lookup_typed_envelope_in_current_transaction(envelope)
            if lookup.disposition is ExactEventDisposition.FOUND_CONFLICT:
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.CONFLICT,
                )
            if lookup.disposition is ExactEventDisposition.UNKNOWN:
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.UNKNOWN,
                    transaction_ref=transaction_ref,
                )
            if lookup.disposition is ExactEventDisposition.FOUND_MATCH:
                pending = self._staged_by_transaction.get(transaction_ref, {})
                if envelope.identity not in pending:
                    return FoundationAuditAppendReceipt.for_envelope(
                        envelope, AppendDisposition.COMMITTED,
                    )
                pending[envelope.identity] += 1
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.STAGED,
                    transaction_ref=transaction_ref,
                )
            try:
                self._insert_typed_envelope(envelope)
            except Exception:
                pending = self._staged_by_transaction.setdefault(transaction_ref, {})
                pending[envelope.identity] = pending.get(envelope.identity, 0) + 1
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.UNKNOWN,
                    transaction_ref=transaction_ref,
                )
            pending = self._staged_by_transaction.setdefault(transaction_ref, {})
            pending[envelope.identity] = pending.get(envelope.identity, 0) + 1
            return FoundationAuditAppendReceipt.for_envelope(
                envelope, AppendDisposition.STAGED,
                transaction_ref=transaction_ref,
            )

        if transaction_ref is not None:
            return FoundationAuditAppendReceipt.for_envelope(
                envelope, AppendDisposition.REJECTED,
            )

        try:
            with self._connection.transaction():
                lookup = self._lookup_typed_envelope_in_current_transaction(envelope)
                if lookup.disposition is ExactEventDisposition.FOUND_MATCH:
                    disposition = AppendDisposition.COMMITTED
                elif lookup.disposition is ExactEventDisposition.FOUND_CONFLICT:
                    disposition = AppendDisposition.CONFLICT
                elif lookup.disposition is ExactEventDisposition.UNKNOWN:
                    disposition = AppendDisposition.UNKNOWN
                else:
                    self._insert_typed_envelope(envelope)
                    verified = self._lookup_typed_envelope_in_current_transaction(envelope)
                    if verified.disposition is not ExactEventDisposition.FOUND_MATCH:
                        raise RuntimeError("Foundation typed audit append read-back was not exact")
                    disposition = AppendDisposition.COMMITTED
            return FoundationAuditAppendReceipt.for_envelope(envelope, disposition)
        except Exception:
            lookup = self.read_exact(envelope)
            if lookup.disposition is ExactEventDisposition.FOUND_MATCH:
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.COMMITTED,
                )
            if lookup.disposition is ExactEventDisposition.FOUND_CONFLICT:
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.CONFLICT,
                )
            if lookup.disposition is ExactEventDisposition.NOT_FOUND_COMPLETE:
                collision = self._legacy_event_id_is_owned_by_another_identity(envelope)
                if collision is True:
                    return FoundationAuditAppendReceipt.for_envelope(
                        envelope, AppendDisposition.CONFLICT,
                    )
                if collision is None:
                    return FoundationAuditAppendReceipt.for_envelope(
                        envelope, AppendDisposition.UNKNOWN,
                    )
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.REJECTED,
                )
            return FoundationAuditAppendReceipt.for_envelope(
                envelope, AppendDisposition.UNKNOWN,
            )

    def resolve_staged(
        self,
        receipt: FoundationAuditAppendReceipt,
        *,
        transaction_outcome: AppendDisposition,
    ) -> FoundationAuditAppendReceipt:
        """Resolve a caller-owned append only after its outer transaction has ended."""
        if not isinstance(receipt, FoundationAuditAppendReceipt):
            raise TypeError("receipt must be a FoundationAuditAppendReceipt")
        if receipt.disposition not in {AppendDisposition.STAGED, AppendDisposition.UNKNOWN}:
            raise ValueError("only a transaction-bound unresolved receipt can be resolved")
        if receipt.transaction_ref is None:
            raise ValueError("unresolved receipt must retain its transaction reference")
        if transaction_outcome not in {
            AppendDisposition.COMMITTED, AppendDisposition.REJECTED,
            AppendDisposition.UNKNOWN,
        }:
            raise ValueError("transaction_outcome must be COMMITTED, REJECTED, or UNKNOWN")
        if self._connection.info.transaction_status != 0:
            return receipt

        transaction_ref = receipt.transaction_ref
        local_owners = [
            ref for ref, identities in self._staged_by_transaction.items()
            if receipt.identity in identities
        ]
        if local_owners and transaction_ref not in local_owners:
            return receipt.resolve(AppendDisposition.UNKNOWN)
        try:
            expected = self._decode_typed_envelope(receipt.immutable_content.encode("utf-8"))
        except (TypeError, ValueError, UnicodeDecodeError, json.JSONDecodeError):
            return receipt.resolve(AppendDisposition.UNKNOWN)
        if expected.identity != receipt.identity:
            return receipt.resolve(AppendDisposition.UNKNOWN)

        lookup = self.read_exact(expected)
        if lookup.disposition is ExactEventDisposition.FOUND_MATCH:
            if transaction_outcome is AppendDisposition.REJECTED:
                return receipt.resolve(AppendDisposition.UNKNOWN)
            resolved = receipt.resolve(AppendDisposition.COMMITTED)
        elif lookup.disposition is ExactEventDisposition.FOUND_CONFLICT:
            resolved = receipt.resolve(AppendDisposition.CONFLICT)
        elif lookup.disposition is ExactEventDisposition.NOT_FOUND_COMPLETE:
            if transaction_outcome is AppendDisposition.COMMITTED:
                return receipt.resolve(AppendDisposition.UNKNOWN)
            collision = self._legacy_event_id_is_owned_by_another_identity(expected)
            if collision is True:
                resolved = receipt.resolve(AppendDisposition.CONFLICT)
            elif collision is None:
                return receipt.resolve(AppendDisposition.UNKNOWN)
            else:
                resolved = receipt.resolve(AppendDisposition.REJECTED)
        else:
            return receipt.resolve(AppendDisposition.UNKNOWN)

        staged_identities = self._staged_by_transaction.get(transaction_ref)
        if staged_identities is not None and receipt.identity in staged_identities:
            staged_identities[receipt.identity] -= 1
            if staged_identities[receipt.identity] <= 0:
                del staged_identities[receipt.identity]
            if not staged_identities:
                self._staged_by_transaction.pop(transaction_ref, None)
        return resolved

    def list_audit_events(
        self, *, correlation_id: str | None = None,
        resource_type: str | None = None, resource_id: str | None = None,
    ) -> tuple[AuditEvent, ...]:
        """Return persisted events using stable chronological ordering and bound filters."""
        clauses = []
        values = []
        for column, value in (
            ("correlation_id", correlation_id),
            ("resource_type", resource_type),
            ("resource_id", resource_id),
        ):
            if value is not None:
                clauses.append(f"{column}=%s")
                values.append(value)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        rows = self._connection.execute(
            """SELECT event_id,actor_id,action,resource_type,resource_id,scope_key,
                      outcome,reason,occurred_at,correlation_id
               FROM audit_events""" + where + """
               ORDER BY occurred_at,event_id NULLS FIRST,correlation_id NULLS FIRST,
                        resource_type,resource_id,action,actor_id,scope_key,outcome,reason""",
            tuple(values),
        ).fetchall()
        return tuple(AuditEvent(
            row[0], row[1], row[2], row[3], row[4],
            row[5], row[6], row[7], row[8] or "", row[9],
        ) for row in rows)
