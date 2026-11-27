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
