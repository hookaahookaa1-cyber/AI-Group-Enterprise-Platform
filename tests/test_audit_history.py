import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class AuditHistoryQueryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "audit-history.sqlite3"
        self.repository = SQLiteRegistryRepository(self.database)
        self.app = FoundationApplication(self.repository)

    def tearDown(self):
        self.repository.close()
        self.temp.cleanup()

    def test_query_reconstructs_one_operation_across_resources(self):
        with self.app.correlation("op-100"):
            self.app.create_group("G-100", "Group")
            self.app.create_company("C-100", "G-100", "Company")
            self.app.create_business("B-100", "G-100", "C-100", "Business")
        with self.app.correlation("op-200"):
            self.app.create_group("G-200", "Other Group")

        events = self.app.audit_history(correlation_id="op-100")
        self.assertEqual(
            ["G-100", "C-100", "B-100"],
            [event.resource_id for event in events],
        )
        self.assertEqual({"op-100"}, {event.correlation_id for event in events})

    def test_resource_filters_compose_with_operation_filter(self):
        with self.app.correlation("op-filter"):
            self.app.create_group("G-F", "Group")
            self.app.create_company("C-F", "G-F", "Company")
            self.app.create_business("B-F", "G-F", "Business")

        events = self.app.audit_history(
            correlation_id="op-filter", resource_type="business", resource_id="B-F"
        )
        self.assertEqual(1, len(events))
        self.assertEqual("registry.create.business", events[0].action)

    def test_audit_history_survives_database_reopen(self):
        with self.app.correlation("op-reopen"):
            self.app.create_group("G-R", "Group")
            self.app.create_company("C-R", "G-R", "Company")
        self.repository.close()
        reopened = SQLiteRegistryRepository(self.database)
        try:
            app = FoundationApplication(reopened)
            events = app.audit_history(correlation_id="op-reopen")
            self.assertEqual({"G-R", "C-R"}, {event.resource_id for event in events})
            self.assertTrue(all(event.occurred_at for event in events))
        finally:
            reopened.close()

    def test_unknown_correlation_returns_empty_history(self):
        self.assertEqual((), self.app.audit_history(correlation_id="missing-operation"))


if __name__ == "__main__":
    unittest.main()
