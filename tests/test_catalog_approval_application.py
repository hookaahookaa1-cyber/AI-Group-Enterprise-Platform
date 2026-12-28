"""Persistence and concurrency tests for the catalog approval application layer."""
import sqlite3
import unittest

from group_foundation.models import Scope
from group_operating_systems.catalog.approval_application import (
    CatalogApprovalConcurrencyConflict,
    SQLiteCatalogApprovalRepository,
)
from group_operating_systems.catalog.approval_policy import (
    CatalogApprovalCase, CatalogApprovalStatus, submit_catalog_approval,
)


class SQLiteCatalogApprovalRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteCatalogApprovalRepository(self.connection)
        self.case = CatalogApprovalCase(
            case_id="CAP-PERSIST-001",
            package_ref="D01-TASK-001@1.0.0",
            package_fingerprint="a" * 64,
            department_id="D01",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            preparer_principal_id="AGENT-PREPARER",
            status=CatalogApprovalStatus.DRAFT,
            created_at="2026-11-29T10:00:00Z",
            updated_at="2026-11-29T10:00:00Z",
        )

    def tearDown(self):
        self.connection.close()

    def test_constructor_rejects_caller_owned_transaction_without_committing_it(self):
        self.connection.execute(
            "CREATE TABLE constructor_guard_sentinel (value TEXT PRIMARY KEY)"
        )
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute(
            "INSERT INTO constructor_guard_sentinel (value) VALUES (?)", ("preserve-me",)
        )

        with self.assertRaisesRegex(RuntimeError, "idle connection"):
            SQLiteCatalogApprovalRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(
            ("preserve-me",),
            self.connection.execute(
                "SELECT value FROM constructor_guard_sentinel"
            ).fetchone(),
        )
        self.connection.rollback()
        self.assertIsNone(self.connection.execute(
            "SELECT value FROM constructor_guard_sentinel"
        ).fetchone())

    def test_case_and_event_are_persisted_and_reloaded(self):
        with self.connection:
            self.repository.create(self.case, "AGENT-PREPARER", "2026-11-29T10:00:00Z")
        restored, version = self.repository.get(self.case.case_id)
        self.assertEqual(1, version)
        self.assertEqual(self.case, restored)
        events = self.repository.list_events(self.case.case_id)
        self.assertEqual(1, len(events))
        self.assertEqual("created", events[0]["event_type"])

    def test_transition_uses_optimistic_version_and_appends_version_event(self):
        with self.connection:
            self.repository.create(self.case, "AGENT-PREPARER", "2026-11-29T10:00:00Z")
        submitted = submit_catalog_approval(
            self.case, actor_principal_id="AGENT-PREPARER",
            occurred_at="2026-11-29T10:01:00Z",
        )
        with self.connection:
            saved, version = self.repository.transition(
                submitted, expected_version=1, event_type="submitted",
                actor="AGENT-PREPARER", occurred_at="2026-11-29T10:01:00Z",
            )
        self.assertEqual(2, version)
        self.assertEqual(CatalogApprovalStatus.AWAITING_APPROVALS, saved.status)
        with self.assertRaises(CatalogApprovalConcurrencyConflict):
            with self.connection:
                self.repository.transition(
                    submitted, expected_version=1, event_type="stale",
                    actor="AGENT-PREPARER", occurred_at="2026-11-29T10:02:00Z",
                )
        self.assertEqual(["created", "submitted"], [
            item["event_type"] for item in self.repository.list_events(self.case.case_id)
        ])

    def test_case_transition_and_event_roll_back_together(self):
        with self.connection:
            self.repository.create(self.case, "AGENT-PREPARER", "2026-11-29T10:00:00Z")
        submitted = submit_catalog_approval(
            self.case, actor_principal_id="AGENT-PREPARER",
            occurred_at="2026-11-29T10:01:00Z",
        )
        with self.assertRaises(RuntimeError):
            with self.connection:
                self.repository.transition(
                    submitted, expected_version=1, event_type="submitted",
                    actor="AGENT-PREPARER", occurred_at="2026-11-29T10:01:00Z",
                )
                raise RuntimeError("simulate audit failure")
        restored, version = self.repository.get(self.case.case_id)
        self.assertEqual(1, version)
        self.assertEqual(CatalogApprovalStatus.DRAFT, restored.status)
        self.assertEqual(["created"], [
            item["event_type"] for item in self.repository.list_events(self.case.case_id)
        ])


if __name__ == "__main__":
    unittest.main()
