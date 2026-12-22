"""PostgreSQL Foundation audit participant tests."""
import os
from contextlib import contextmanager
from dataclasses import replace
import unittest
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.schema_migrations import SchemaMigrationVerificationError
from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from ai_group_platform.unit_of_work import PostgresRepositoryUnitOfWorkFactory
from group_foundation.errors import DuplicateRecordError
from group_foundation.audit_contract import (
    AppendDisposition, ExactEventDisposition, FoundationAuditEnvelopeV1,
)
from group_foundation.postgres_audit_store import (
    PostgreSQLFoundationAuditStore, _audit_event_migrations,
)
from group_foundation.repository import (
    AuditAppendStatus, AuditEvent, AuditEventLookupStatus,
)


DSN = os.environ.get("TIA_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLFoundationAuditStoreTests(unittest.TestCase):
    def setUp(self):
        self.connection = psycopg.connect(DSN)
        self.schema = "foundation_audit_" + uuid4().hex
        self.connection.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()

    def tearDown(self):
        self.connection.rollback()
        self.connection.execute("SET search_path TO public")
        self.connection.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
        self.connection.commit()
        self.connection.close()

    @staticmethod
    def event(event_id, *, occurred_at="2026-12-11T10:00:00+00:00", correlation_id="corr-1"):
        return AuditEvent(
            event_id, "EMP-1", "tia.tool.invoke", "tool_invocation", "INV-1",
            "business:BUS-1", "allowed", "", occurred_at, correlation_id,
        )

    def test_schema_baseline_is_exact_and_idempotent(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        PostgreSQLFoundationAuditStore(self.connection)
        columns = self.connection.execute("""
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_schema=current_schema() AND table_name='audit_events'
            ORDER BY ordinal_position
        """).fetchall()
        self.assertEqual(len(columns), 14)
        self.assertEqual(
            [(row[0], row[1], row[2]) for row in columns],
            [
                ("event_id", "text", "YES"),
                ("actor_id", "text", "NO"),
                ("action", "text", "NO"),
                ("resource_type", "text", "NO"),
                ("resource_id", "text", "NO"),
                ("scope_key", "text", "NO"),
                ("outcome", "text", "NO"),
                ("reason", "text", "NO"),
                ("occurred_at", "text", "NO"),
                ("correlation_id", "text", "YES"),
                ("source_system", "text", "YES"),
                ("source_event_id", "text", "YES"),
                ("schema_version", "smallint", "YES"),
                ("immutable_content", "bytea", "YES"),
            ],
        )
        self.assertEqual(columns[8][3], "''::text")
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM pg_index WHERE indrelid=to_regclass('audit_events') AND NOT indisprimary"
            ).fetchone()[0],
            2,
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM pg_constraint WHERE conrelid=to_regclass('audit_events')"
            ).fetchone()[0],
            1,
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM pg_trigger WHERE tgrelid=to_regclass('audit_events') AND NOT tgisinternal"
            ).fetchone()[0],
            0,
        )
        self.assertIs(store.connection, self.connection)
        self.connection.commit()

    @staticmethod
    def envelope(**changes):
        base = FoundationAuditEnvelopeV1(
            source_system="tia.tool_broker",
            source_event_id="tia.tool.invoke:v1:00000000-0000-4000-8000-000000000001",
            producer_event_name="tia.tool.invoke",
            actor_ref="worker:EMP-1",
            actor_kind="worker",
            scope_ref="business:BUS-1",
            resource_type="tia_tool_invocation",
            resource_id="TASK-1",
            outcome="started",
            occurred_at="2026-12-22T02:00:00+00:00",
            correlation_id="corr-typed-1",
            policy_class_ref="W1-EC-08/READ_ONLY",
            provenance_refs=("tool_id:tool-1", "idempotency_key:idem-1"),
        )
        return replace(base, **changes)

    def test_nullable_event_and_correlation_identity_are_preserved(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        store.append_audit(self.event(None, correlation_id=None))
        store.append_audit(self.event(None, correlation_id=None))
        self.connection.commit()
        self.assertEqual(
            2, self.connection.execute("SELECT COUNT(*) FROM audit_events WHERE event_id IS NULL").fetchone()[0]
        )
        self.assertEqual(
            2, self.connection.execute("SELECT COUNT(*) FROM audit_events WHERE correlation_id IS NULL").fetchone()[0]
        )

    def test_duplicate_non_null_event_id_maps_to_foundation_error(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.event("event-1")
        store.append_audit(event)
        self.connection.commit()
        with self.assertRaises(DuplicateRecordError):
            with store.transaction():
                store.append_audit(event)
        self.connection.commit()
        self.assertEqual(
            1, self.connection.execute("SELECT COUNT(*) FROM audit_events WHERE event_id='event-1'").fetchone()[0]
        )

    def test_append_once_returns_commit_receipt_and_exact_lookup(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.event("append-once-event")
        receipt = store.append_audit_once(event)
        self.assertEqual(receipt.status, AuditAppendStatus.COMMITTED)
        self.assertEqual(receipt.event_id, event.event_id)
        self.assertEqual(len(receipt.content_sha256), 64)
        lookup = store.lookup_audit_event(event)
        self.assertEqual(lookup.status, AuditEventLookupStatus.FOUND_EXACT)
        self.assertEqual(self.connection.info.transaction_status, 0)

    def test_append_once_confirms_commit_after_lost_commit_acknowledgement(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.event("commit-ack-loss-event")

        class CommitAckLossConnection:
            def __init__(self, connection):
                self._connection = connection
                self.info = connection.info
                self._raise_after_commit = True

            def execute(self, *args, **kwargs):
                return self._connection.execute(*args, **kwargs)

            @contextmanager
            def transaction(self):
                with self._connection.transaction():
                    yield
                if self._raise_after_commit:
                    self._raise_after_commit = False
                    raise ConnectionError("simulated lost COMMIT acknowledgement")

        # The delegate commits successfully; only the caller's acknowledgement
        # is lost. The store must use authoritative exact-ID read-back.
        store._connection = CommitAckLossConnection(self.connection)
        receipt = store.append_audit_once(event)
        self.assertEqual(receipt.status, AuditAppendStatus.COMMITTED)
        self.assertEqual(receipt.result_code, "ACK_LOSS_CONFIRMED")
        self.assertEqual(receipt.event_id, event.event_id)
        self.assertEqual(self.connection.info.transaction_status, 0)
        self.assertEqual(
            1, self.connection.execute(
                "SELECT COUNT(*) FROM audit_events WHERE event_id=%s",
                (event.event_id,),
            ).fetchone()[0],
        )
        self.connection.commit()

    def test_append_once_refuses_caller_owned_transaction_without_mutation(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.event("caller-owned-event")
        with self.connection.transaction():
            receipt = store.append_audit_once(event)
            self.assertEqual(receipt.status, AuditAppendStatus.UNKNOWN)
            self.assertEqual(receipt.result_code, "CALLER_TRANSACTION_ACTIVE")
        self.assertEqual(
            0, self.connection.execute(
                "SELECT COUNT(*) FROM audit_events WHERE event_id=%s", (event.event_id,)
            ).fetchone()[0],
        )

    def test_exact_lookup_inside_caller_transaction_is_unknown_and_does_not_take_ownership(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.event("lookup-caller-owned")
        with self.connection.transaction():
            result = store.lookup_audit_event(event)
            self.assertEqual(result.status, AuditEventLookupStatus.UNKNOWN_INCOMPLETE)
            self.assertEqual(result.result_code, "CALLER_TRANSACTION_ACTIVE")
        self.assertEqual(self.connection.info.transaction_status, 0)

    def test_append_once_confirms_exact_duplicate_and_reports_content_conflict(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.event("duplicate-once-event")
        first = store.append_audit_once(event)
        duplicate = store.append_audit_once(event)
        self.assertEqual(first.status, AuditAppendStatus.COMMITTED)
        self.assertEqual(duplicate.status, AuditAppendStatus.COMMITTED)
        self.assertEqual(duplicate.result_code, "ALREADY_COMMITTED")
        conflict = self.event("duplicate-once-event", correlation_id="different-correlation")
        result = store.append_audit_once(conflict)
        self.assertEqual(result.status, AuditAppendStatus.CONFLICT)
        self.assertEqual(result.result_code, "EVENT_ID_CONTENT_CONFLICT")

    def test_typed_append_rejects_postgres_nul_text_before_mutation(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.envelope(actor_ref="worker:EMP-1" + chr(0) + "bad")
        receipt = store.append(event)
        self.assertEqual(receipt.disposition, AppendDisposition.REJECTED)
        self.assertEqual(
            store.read_exact(self.envelope()).disposition,
            ExactEventDisposition.NOT_FOUND_COMPLETE,
        )

    def test_typed_append_is_source_namespaced_and_compares_full_immutable_content(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.envelope()
        first = store.append(event)
        self.assertEqual(first.disposition, AppendDisposition.COMMITTED)
        self.assertEqual(first.identity, event.identity)
        self.assertEqual(store.read_exact(event).disposition, ExactEventDisposition.FOUND_MATCH)

        duplicate = store.append(event)
        self.assertEqual(duplicate.disposition, AppendDisposition.COMMITTED)
        conflict = store.append(replace(event, outcome="completed"))
        self.assertEqual(conflict.disposition, AppendDisposition.CONFLICT)

        absent = store.read_exact(replace(event, source_event_id="different-transition"))
        self.assertEqual(absent.disposition, ExactEventDisposition.NOT_FOUND_COMPLETE)

    def test_typed_source_identity_namespace_prevents_legacy_event_id_collision(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        first = self.envelope(source_system="tia.tool_broker", source_event_id="same-id")
        second = self.envelope(source_system="another.producer", source_event_id="same-id")
        self.assertEqual(store.append(first).disposition, AppendDisposition.COMMITTED)
        self.assertEqual(store.append(second).disposition, AppendDisposition.COMMITTED)
        rows = self.connection.execute(
            "SELECT event_id,source_system FROM audit_events WHERE source_event_id='same-id' ORDER BY source_system"
        ).fetchall()
        self.assertEqual(len(rows), 2)
        self.assertNotEqual(rows[0][0], rows[1][0])

    def test_typed_legacy_projection_is_readable_without_free_form_reason(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.envelope()
        self.assertEqual(store.append(event).disposition, AppendDisposition.COMMITTED)
        projected = store.list_audit_events(
            resource_type=event.resource_type, resource_id=event.resource_id,
        )
        self.assertEqual(len(projected), 1)
        self.assertEqual(projected[0].action, event.producer_event_name)
        self.assertEqual(projected[0].actor_id, event.actor_ref)
        self.assertEqual(projected[0].scope_key, event.scope_ref)
        self.assertEqual(projected[0].outcome, event.outcome)
        self.assertEqual(projected[0].reason, "")

    def test_typed_append_inside_caller_transaction_is_staged_and_resolved_after_commit(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.envelope()
        with self.connection.transaction():
            transaction_ref = store.current_transaction_ref()
            receipt = store.append(event, transaction_ref=transaction_ref)
            self.assertEqual(receipt.disposition, AppendDisposition.STAGED)
            self.assertEqual(receipt.transaction_ref, transaction_ref)
        resolved = store.resolve_staged(
            receipt, transaction_outcome=AppendDisposition.COMMITTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.COMMITTED)
        self.assertIsNone(resolved.transaction_ref)
        self.assertEqual(store.read_exact(event).disposition, ExactEventDisposition.FOUND_MATCH)

    def test_typed_staged_receipt_resolves_after_store_recreation(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.envelope()
        with self.connection.transaction():
            transaction_ref = store.current_transaction_ref()
            receipt = store.append(event, transaction_ref=transaction_ref)
            self.assertEqual(receipt.disposition, AppendDisposition.STAGED)
        restarted_connection = psycopg.connect(DSN)
        try:
            restarted_connection.execute(f'SET search_path TO "{self.schema}"')
            restarted_connection.commit()
            restarted_store = PostgreSQLFoundationAuditStore(restarted_connection)
            resolved = restarted_store.resolve_staged(
                receipt, transaction_outcome=AppendDisposition.COMMITTED,
            )
            self.assertEqual(resolved.disposition, AppendDisposition.COMMITTED)
            self.assertEqual(
                restarted_store.read_exact(event).disposition,
                ExactEventDisposition.FOUND_MATCH,
            )
        finally:
            restarted_connection.rollback()
            restarted_connection.close()

    def test_typed_append_inside_caller_transaction_rollback_resolves_rejected(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.envelope()
        with self.assertRaisesRegex(RuntimeError, "rollback typed"):
            with self.connection.transaction():
                transaction_ref = store.current_transaction_ref()
                receipt = store.append(event, transaction_ref=transaction_ref)
                self.assertEqual(receipt.disposition, AppendDisposition.STAGED)
                raise RuntimeError("rollback typed")
        resolved = store.resolve_staged(
            receipt, transaction_outcome=AppendDisposition.REJECTED,
        )
        self.assertEqual(resolved.disposition, AppendDisposition.REJECTED)
        self.assertEqual(store.read_exact(event).disposition, ExactEventDisposition.NOT_FOUND_COMPLETE)

    def test_typed_append_rejects_missing_or_mismatched_caller_transaction_reference(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.envelope()
        with self.connection.transaction():
            missing = store.append(event)
            wrong = store.append(event, transaction_ref="pg-uow:wrong:1")
            self.assertEqual(missing.disposition, AppendDisposition.REJECTED)
            self.assertEqual(wrong.disposition, AppendDisposition.REJECTED)
        self.assertEqual(store.read_exact(event).disposition, ExactEventDisposition.NOT_FOUND_COMPLETE)

    def test_typed_exact_read_is_unknown_inside_caller_transaction(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.envelope()
        with self.connection.transaction():
            result = store.read_exact(event)
            self.assertEqual(result.disposition, ExactEventDisposition.UNKNOWN)

    def test_typed_append_confirms_commit_after_lost_commit_acknowledgement(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.envelope()

        class CommitAckLossConnection:
            def __init__(self, connection):
                self._connection = connection
                self.info = connection.info
                self._raise_after_commit = True

            def execute(self, *args, **kwargs):
                return self._connection.execute(*args, **kwargs)

            def transaction(self):
                @contextmanager
                def wrapped():
                    with self._connection.transaction():
                        yield
                    if self._raise_after_commit:
                        self._raise_after_commit = False
                        raise ConnectionError("simulated lost typed COMMIT acknowledgement")
                return wrapped()

        store._connection = CommitAckLossConnection(self.connection)
        receipt = store.append(event)
        self.assertEqual(receipt.disposition, AppendDisposition.COMMITTED)
        self.assertEqual(
            store.read_exact(event).disposition, ExactEventDisposition.FOUND_MATCH,
        )

    def test_typed_staged_resolution_preserves_unknown_for_safe_retry(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.envelope()
        with self.connection.transaction():
            transaction_ref = store.current_transaction_ref()
            staged = store.append(event, transaction_ref=transaction_ref)
        exact_read = store.read_exact
        attempts = {"count": 0}

        def transient_unknown(expected):
            attempts["count"] += 1
            if attempts["count"] == 1:
                from group_foundation.audit_contract import ExactEventLookupResult
                return ExactEventLookupResult(expected.identity, ExactEventDisposition.UNKNOWN)
            return exact_read(expected)

        store.read_exact = transient_unknown
        first = store.resolve_staged(
            staged, transaction_outcome=AppendDisposition.UNKNOWN,
        )
        self.assertEqual(first.disposition, AppendDisposition.UNKNOWN)
        self.assertEqual(first.transaction_ref, staged.transaction_ref)
        second = store.resolve_staged(
            staged, transaction_outcome=AppendDisposition.UNKNOWN,
        )
        self.assertEqual(second.disposition, AppendDisposition.COMMITTED)
        self.assertEqual(attempts["count"], 2)

    def test_typed_exact_absence_is_unknown_while_same_identity_writer_is_uncommitted(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        reader_connection = psycopg.connect(DSN)
        try:
            reader_connection.execute(f'SET search_path TO "{self.schema}"')
            reader_connection.execute("SET lock_timeout='100ms'")
            reader_connection.commit()
            reader_store = PostgreSQLFoundationAuditStore(reader_connection)
            event = self.envelope()
            with self.connection.transaction():
                transaction_ref = store.current_transaction_ref()
                staged = store.append(event, transaction_ref=transaction_ref)
                self.assertEqual(staged.disposition, AppendDisposition.STAGED)
                uncertain = reader_store.read_exact(event)
                self.assertEqual(uncertain.disposition, ExactEventDisposition.UNKNOWN)
            self.assertEqual(
                reader_store.read_exact(event).disposition,
                ExactEventDisposition.FOUND_MATCH,
            )
        finally:
            reader_connection.rollback()
            reader_connection.close()

    def test_typed_exact_read_rejects_replica_as_unknown(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        event = self.envelope()
        class Cursor:
            def fetchone(self):
                return (True,)

        class ReadReplicaConnection:
            def __init__(self, connection):
                self._connection = connection
                self.info = connection.info

            def transaction(self):
                return self._connection.transaction()

            def execute(self, query, *args, **kwargs):
                if query == "SELECT pg_is_in_recovery()":
                    return Cursor()
                return self._connection.execute(query, *args, **kwargs)

        store._connection = ReadReplicaConnection(self.connection)
        result = store.read_exact(event)
        self.assertEqual(result.disposition, ExactEventDisposition.UNKNOWN)

    def test_typed_legacy_event_id_collision_is_conflict_not_overwrite(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        first = self.envelope(source_system="first", source_event_id="one")
        second = self.envelope(source_system="second", source_event_id="two")
        original = store._typed_legacy_event_id
        store._typed_legacy_event_id = lambda identity: "fnd-audit:v1:forced-collision"
        try:
            self.assertEqual(store.append(first).disposition, AppendDisposition.COMMITTED)
            self.assertEqual(store.append(second).disposition, AppendDisposition.CONFLICT)
        finally:
            store._typed_legacy_event_id = original

    def test_new_typed_component_preserves_old_v1_history_without_reverification(self):
        runner = PostgresSchemaMigrationRunner(self.connection)
        runner.apply("group_foundation.audit_events", _audit_event_migrations())
        old_history = self.connection.execute(
            """SELECT version,name,checksum FROM ai_group_schema_migrations
               WHERE component='group_foundation.audit_events'"""
        ).fetchone()
        self.assertIsNotNone(old_history)
        self.connection.commit()

        store = PostgreSQLFoundationAuditStore(self.connection)
        PostgreSQLFoundationAuditStore(self.connection)
        new_history = self.connection.execute(
            """SELECT version,name,checksum FROM ai_group_schema_migrations
               WHERE component='group_foundation.audit_events.typed_contract'"""
        ).fetchone()
        old_history_after = self.connection.execute(
            """SELECT version,name,checksum FROM ai_group_schema_migrations
               WHERE component='group_foundation.audit_events'"""
        ).fetchone()
        self.assertEqual(old_history_after, old_history)
        self.assertIsNotNone(new_history)
        self.assertEqual(new_history[0], 1)
        self.assertEqual(
            14,
            self.connection.execute(
                """SELECT COUNT(*) FROM information_schema.columns
                   WHERE table_schema=current_schema() AND table_name='audit_events'"""
            ).fetchone()[0],
        )

    def test_existing_ten_column_legacy_table_is_expanded_without_rewriting_rows(self):
        legacy = self.event("legacy-before-typed")
        self.connection.execute("""
            CREATE TABLE audit_events (
                event_id TEXT, actor_id TEXT NOT NULL, action TEXT NOT NULL,
                resource_type TEXT NOT NULL, resource_id TEXT NOT NULL, scope_key TEXT NOT NULL,
                outcome TEXT NOT NULL, reason TEXT NOT NULL,
                occurred_at TEXT NOT NULL DEFAULT '', correlation_id TEXT
            )
        """)
        self.connection.execute(
            """INSERT INTO audit_events
               (event_id,actor_id,action,resource_type,resource_id,scope_key,outcome,reason,occurred_at,correlation_id)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (legacy.event_id, legacy.actor_id, legacy.action, legacy.resource_type,
             legacy.resource_id, legacy.scope_key, legacy.outcome, legacy.reason,
             legacy.occurred_at, legacy.correlation_id),
        )
        self.connection.commit()
        store = PostgreSQLFoundationAuditStore(self.connection)
        row = self.connection.execute(
            "SELECT event_id,reason,source_system FROM audit_events WHERE event_id=%s",
            (legacy.event_id,),
        ).fetchone()
        self.assertEqual(row, (legacy.event_id, legacy.reason, None))
        self.connection.commit()
        self.assertEqual(store.append(self.envelope()).disposition, AppendDisposition.COMMITTED)

    def test_unit_of_work_commits_and_rolls_back_audit_with_other_participant(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        self.connection.execute("CREATE TABLE caller_records (record_id TEXT PRIMARY KEY)")
        self.connection.commit()
        uow_factory = PostgresRepositoryUnitOfWorkFactory(
            self.connection, repositories={"foundation_audit": store},
        )
        with uow_factory.transaction() as unit:
            self.connection.execute("INSERT INTO caller_records VALUES ('committed')")
            store.append_audit(self.event("committed-event"))
        self.assertEqual("COMMITTED", unit.outcome.value)
        self.assertEqual(1, self.connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0])
        self.assertEqual(1, self.connection.execute("SELECT COUNT(*) FROM caller_records").fetchone()[0])
        self.connection.commit()

        with self.assertRaises(RuntimeError):
            with uow_factory.transaction() as rolled_back:
                self.connection.execute("INSERT INTO caller_records VALUES ('rolled-back')")
                store.append_audit(self.event("rolled-back-event"))
                raise RuntimeError("force outer rollback")
        self.assertEqual("ROLLED_BACK", rolled_back.outcome.value)
        self.assertEqual(1, self.connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0])
        self.assertEqual(1, self.connection.execute("SELECT COUNT(*) FROM caller_records").fetchone()[0])
        self.connection.commit()

    def test_store_transaction_joins_caller_transaction_without_committing_it(self):
        store = PostgreSQLFoundationAuditStore(self.connection)
        self.connection.execute("CREATE TABLE caller_work (value TEXT NOT NULL)")
        self.connection.commit()
        with self.assertRaises(RuntimeError):
            with self.connection.transaction():
                self.connection.execute("INSERT INTO caller_work VALUES ('pending')")
                with store.transaction():
                    store.append_audit(self.event("nested-event"))
                raise RuntimeError("rollback outer transaction")
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0])
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0])
        self.connection.commit()

    def test_schema_drift_from_nullable_event_id_to_primary_key_fails_closed(self):
        self.connection.execute("""
            CREATE TABLE audit_events (
                event_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, action TEXT NOT NULL,
                resource_type TEXT NOT NULL, resource_id TEXT NOT NULL, scope_key TEXT NOT NULL,
                outcome TEXT NOT NULL, reason TEXT NOT NULL,
                occurred_at TEXT NOT NULL DEFAULT '', correlation_id TEXT
            )
        """)
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            PostgreSQLFoundationAuditStore(self.connection)
        self.assertIsNone(
            self.connection.execute("SELECT to_regclass('ai_group_schema_migrations')").fetchone()[0]
        )
        self.connection.commit()


if __name__ == "__main__":
    unittest.main()
