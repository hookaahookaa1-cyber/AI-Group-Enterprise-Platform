import sqlite3
import unittest
from datetime import datetime, timezone

from ai_group_platform.schedule_store import (
    MisfirePolicy, RecurringSchedule, RecurringScheduleStorePort,
    SQLiteRecurringScheduleStore,
)


class RecurringScheduleStorePortTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = SQLiteRecurringScheduleStore(self.db)

    def tearDown(self):
        self.db.close()

    def test_constructor_rejects_caller_owned_transaction_before_schema_mutation(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("CREATE TABLE sentinel(value TEXT)")
            connection.execute("BEGIN")
            connection.execute("INSERT INTO sentinel(value) VALUES('preserve')")
            self.assertTrue(connection.in_transaction)
            original_row_factory = connection.row_factory

            with self.assertRaisesRegex(RuntimeError, "active transaction"):
                SQLiteRecurringScheduleStore(connection)

            self.assertTrue(connection.in_transaction)
            self.assertIs(connection.row_factory, original_row_factory)
            for table in ("platform_recurring_schedules", "platform_schedule_control_actions"):
                self.assertIsNone(connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                    (table,),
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

    def test_sqlite_adapter_satisfies_schedule_store_port(self):
        self.assertIsInstance(self.store, RecurringScheduleStorePort)

    def test_due_schedule_round_trip_and_enable_toggle(self):
        due = datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)
        schedule = RecurringSchedule(
            "sched-port", "TIA", "platform.tick", {"task": "refresh"},
            "corr-port", 60, due, 1, MisfirePolicy.COALESCE,
        )
        self.store.create(schedule, created_at=due)
        rows = self.store.list_due(now=due, limit=10)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].schedule_id, "sched-port")
        self.assertEqual(rows[0].payload, {"task": "refresh"})
        self.assertTrue(self.store.set_enabled("sched-port", False))
        self.assertEqual(self.store.list_due(now=due, limit=10), [])


if __name__ == "__main__":
    unittest.main()
