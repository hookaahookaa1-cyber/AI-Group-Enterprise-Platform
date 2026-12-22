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
                    SELECT 1 FROM pg_constraint
                    WHERE conrelid=to_regclass('audit_events') AND contype='f'
                )""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM pg_trigger
                    WHERE tgrelid=to_regclass('audit_events') AND NOT tgisinternal
                )""",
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
                "CREATE UNIQUE INDEX IF NOT EXISTS audit_events_event_id_uq ON audit_events(event_id)",
                """CREATE UNIQUE INDEX IF NOT EXISTS audit_events_source_identity_uq
                   ON audit_events(source_system, source_event_id)
                   WHERE source_system IS NOT NULL AND source_event_id IS NOT NULL""",
                """DO $
                   BEGIN
                       IF NOT EXISTS (
                           SELECT 1 FROM pg_constraint
                           WHERE conrelid=to_regclass('audit_events')
                             AND conname='audit_events_typed_fields_all_or_none_ck'
                       ) THEN
                           ALTER TABLE audit_events
                           ADD CONSTRAINT audit_events_typed_fields_all_or_none_ck
                           CHECK (
                               (source_system IS NULL AND source_event_id IS NULL
                                AND schema_version IS NULL AND immutable_content IS NULL)
                               OR
                               (source_system IS NOT NULL AND source_event_id IS NOT NULL
                                AND schema_version IS NOT NULL AND immutable_content IS NOT NULL)
                           );
                       END IF;
                   END
                   $""",
            ),
            verification_queries=(
                """SELECT COUNT(*)=14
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
                """SELECT COUNT(*)=2
                    AND COUNT(*) FILTER (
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
                """SELECT COUNT(*)=1
                    AND COUNT(*) FILTER (
                        WHERE conname='audit_events_typed_fields_all_or_none_ck' AND contype='c'
                    )=1
                   FROM pg_constraint WHERE conrelid=to_regclass('audit_events')""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM pg_constraint
                    WHERE conrelid=to_regclass('audit_events') AND contype='f'
                )""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM pg_trigger
                    WHERE tgrelid=to_regclass('audit_events') AND NOT tgisinternal
                )""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM audit_events
                    WHERE NOT (
                        (source_system IS NULL AND source_event_id IS NULL
                         AND schema_version IS NULL AND immutable_content IS NULL)
                        OR
                        (source_system IS NOT NULL AND source_event_id IS NOT NULL
                         AND schema_version=1 AND immutable_content IS NOT NULL)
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
