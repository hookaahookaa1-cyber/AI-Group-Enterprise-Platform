"""PostgreSQL Foundation audit participant tests."""
import os
from contextlib import contextmanager
import unittest
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.schema_migrations import SchemaMigrationVerificationError
from ai_group_platform.unit_of_work import PostgresRepositoryUnitOfWorkFactory
from group_foundation.errors import DuplicateRecordError
from group_foundation.postgres_audit_store import PostgreSQLFoundationAuditStore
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
        self.assertEqual(len(columns), 10)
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
            ],
        )
        self.assertEqual(columns[8][3], "''::text")
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM pg_index WHERE indrelid=to_regclass('audit_events')"
            ).fetchone()[0],
            1,
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM pg_constraint WHERE conrelid=to_regclass('audit_events')"
            ).fetchone()[0],
            0,
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM pg_trigger WHERE tgrelid=to_regclass('audit_events') AND NOT tgisinternal"
            ).fetchone()[0],
            0,
        )
        self.assertIs(store.connection, self.connection)
        self.connection.commit()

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
