import sqlite3
import unittest

from ai_group_platform.consumer_uow import SQLiteConsumerUnitOfWorkFactory
from ai_group_platform.events import EventEnvelope
from ai_group_platform.inbox import InboxError, SQLiteConsumerInbox


class EffectsRepository:
    def __init__(self, connection):
        self.connection = connection

    def add(self, event):
        self.connection.execute(
            "INSERT INTO effects(event_id,amount) VALUES(?,?)",
            (event.event_id, 1),
        )


class ConsumerInboxTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE effects(id INTEGER PRIMARY KEY AUTOINCREMENT,event_id TEXT NOT NULL,amount INTEGER NOT NULL)")
        self.repository = EffectsRepository(self.db)
        factory = SQLiteConsumerUnitOfWorkFactory(
            self.db, repositories={"effects": self.repository}
        )
        self.inbox = SQLiteConsumerInbox(self.db, unit_of_work_factory=factory)
        self.event = EventEnvelope("trade.opportunity.created", "TIA", {"id": "OP-1"}, "corr-1")

    def tearDown(self):
        self.db.close()

    def handler(self, unit_of_work, event):
        unit_of_work.repository("effects").add(event)

    def test_constructor_rejects_caller_owned_transaction_before_schema_mutation(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("CREATE TABLE sentinel(value TEXT)")
            factory = SQLiteConsumerUnitOfWorkFactory(connection)
            connection.execute("BEGIN")
            connection.execute("INSERT INTO sentinel(value) VALUES('preserve')")
            self.assertTrue(connection.in_transaction)
            original_row_factory = connection.row_factory

            with self.assertRaisesRegex(RuntimeError, "active transaction"):
                SQLiteConsumerInbox(connection, unit_of_work_factory=factory)

            self.assertTrue(connection.in_transaction)
            self.assertIs(connection.row_factory, original_row_factory)
            self.assertIsNone(connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name='platform_consumer_inbox'"
            ).fetchone())
            self.assertEqual(
                connection.execute("SELECT value FROM sentinel").fetchone()[0],
                "preserve",
            )
            connection.rollback()
            self.assertFalse(connection.in_transaction)
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM sentinel").fetchone()[0],
                0,
            )
        finally:
            connection.close()

    def test_duplicate_delivery_commits_effect_once(self):
        self.assertTrue(self.inbox.process_once("scoring", self.event, self.handler))
        self.assertFalse(self.inbox.process_once("scoring", self.event, self.handler))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM effects").fetchone()[0], 1)

    def test_distinct_consumers_process_same_event_independently(self):
        self.assertTrue(self.inbox.process_once("scoring", self.event, self.handler))
        self.assertTrue(self.inbox.process_once("audit", self.event, self.handler))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM effects").fetchone()[0], 2)

    def test_handler_failure_rolls_back_effect_and_inbox_marker(self):
        def fail(unit_of_work, event):
            unit_of_work.repository("effects").add(event)
            raise RuntimeError("simulated failure")
        with self.assertRaises(RuntimeError):
            self.inbox.process_once("scoring", self.event, fail)
        self.assertFalse(self.inbox.was_processed("scoring", self.event.event_id))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM effects").fetchone()[0], 0)
        self.assertTrue(self.inbox.process_once("scoring", self.event, self.handler))

    def test_commit_failure_rolls_back_inbox_marker_and_allows_retry(self):
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("CREATE TABLE parents(id INTEGER PRIMARY KEY)")
        self.db.execute(
            "CREATE TABLE deferred_effects(event_id TEXT NOT NULL, parent_id INTEGER NOT NULL, "
            "FOREIGN KEY(parent_id) REFERENCES parents(id) DEFERRABLE INITIALLY DEFERRED)"
        )

        class DeferredEffectsRepository:
            def __init__(self, connection):
                self.connection = connection

            def add(self, event, parent_id):
                self.connection.execute(
                    "INSERT INTO deferred_effects(event_id,parent_id) VALUES(?,?)",
                    (event.event_id, parent_id),
                )

        repository = DeferredEffectsRepository(self.db)
        factory = SQLiteConsumerUnitOfWorkFactory(
            self.db, repositories={"deferred_effects": repository},
        )
        inbox = SQLiteConsumerInbox(self.db, unit_of_work_factory=factory)

        def fail_at_commit(unit_of_work, event):
            unit_of_work.repository("deferred_effects").add(event, 404)

        with self.assertRaises(sqlite3.IntegrityError):
            inbox.process_once("commit-retry", self.event, fail_at_commit)

        self.assertFalse(inbox.was_processed("commit-retry", self.event.event_id))
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM deferred_effects").fetchone()[0], 0,
        )
        self.assertFalse(self.db.in_transaction)

        self.db.execute("INSERT INTO parents(id) VALUES(404)")
        self.db.commit()
        self.assertTrue(inbox.process_once(
            "commit-retry", self.event,
            lambda uow, event: uow.repository("deferred_effects").add(event, 404),
        ))
        self.assertTrue(inbox.was_processed("commit-retry", self.event.event_id))
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM deferred_effects").fetchone()[0], 1,
        )

    def test_caller_owned_transaction_is_not_committed(self):
        self.db.execute("BEGIN")
        with self.assertRaises(InboxError):
            self.inbox.process_once("scoring", self.event, self.handler)
        self.db.rollback()

    def test_sqlite_inbox_rejects_uow_factory_bound_to_another_connection(self):
        other = sqlite3.connect(":memory:")
        try:
            factory = SQLiteConsumerUnitOfWorkFactory(other)
            with self.assertRaisesRegex(ValueError, "inbox and unit-of-work factory"):
                SQLiteConsumerInbox(self.db, unit_of_work_factory=factory)
        finally:
            other.close()

    def test_sqlite_inbox_rejects_factory_without_connection_identity(self):
        with self.assertRaisesRegex(ValueError, "inbox and unit-of-work factory"):
            SQLiteConsumerInbox(self.db, unit_of_work_factory=object())

    def test_sqlite_uow_rejects_repository_bound_to_another_connection(self):
        other = sqlite3.connect(":memory:")
        try:
            repository = EffectsRepository(other)
            with self.assertRaisesRegex(ValueError, "exact shared connection"):
                SQLiteConsumerUnitOfWorkFactory(
                    self.db, repositories={"effects": repository},
                )
        finally:
            other.close()

    def test_sqlite_uow_rejects_repository_without_connection_contract(self):
        with self.assertRaisesRegex(ValueError, "exact shared connection"):
            SQLiteConsumerUnitOfWorkFactory(
                self.db, repositories={"effects": object()},
            )

    def test_sqlite_uow_accepts_repository_using_exact_connection(self):
        factory = SQLiteConsumerUnitOfWorkFactory(
            self.db, repositories={"effects": self.repository},
        )
        with factory.transaction() as unit_of_work:
            self.assertIs(unit_of_work.repository("effects"), self.repository)

    def test_consumer_name_is_validated(self):
        with self.assertRaises(ValueError):
            self.inbox.process_once("", self.event, self.handler)

    def test_handler_receives_repository_only_unit_of_work(self):
        captured = []
        self.inbox.process_once("scoring", self.event, lambda uow, event: captured.append(uow))
        self.assertFalse(hasattr(captured[0], "db"))
        self.assertIs(captured[0].repository("effects"), self.repository)


if __name__ == "__main__":
    unittest.main()
