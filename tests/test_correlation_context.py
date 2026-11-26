from permission_fixtures import seed_permission_catalogue
import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.models import AssignmentStatus, Scope
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class CorrelationContextTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repository = SQLiteRegistryRepository(Path(self.temp.name) / "correlation.sqlite3")
        self.app = FoundationApplication(self.repository)
        seed_permission_catalogue(self.app)

    def tearDown(self):
        self.repository.close()
        self.temp.cleanup()

    def test_one_operation_id_flows_across_registry_access_and_governance(self):
        with self.app.correlation("telegram-update-7781") as correlation_id:
            self.assertEqual("telegram-update-7781", correlation_id)
            self.app.create_group("G-1", "Group")
            self.app.create_company("C-1", "G-1", "Company")
            self.app.create_business("B-1", "G-1", "C-1", "Business")
            self.app.create_employee("EMP-1", "Employee One")
            self.app.create_role("ROLE-1", "Test Role")
            self.app.create_assignment("ASN-1", "EMP-1", "ROLE-1", Scope("G-1"), AssignmentStatus.ASSIGNED)
            self.app.grant_role_permission(
                mapping_id="RPM-1-READ", role_id="ROLE-1",
                permission="business:read", scope=Scope("G-1"), approved_by="OWNER",
            )
            self.app.grant_business_access(
                grant_id="GR-1", subject_id="EMP-1", permission="business:read",
                business_id="B-1", approved_by="OWNER",
            )
            self.app.create_decision(
                decision_id="DEC-1", decision_type="operating", scope_key="business:B-1",
                requester_id="EMP-1", preparer_id="EMP-2",
                content="Use controlled process", rationale="Traceability",
            )

        events = self.repository.audit_events
        related = [event for event in events if event.resource_id in {"G-1", "C-1", "B-1", "GR-1", "DEC-1"}]
        self.assertGreaterEqual(len(related), 5)
        self.assertEqual({"telegram-update-7781"}, {event.correlation_id for event in related})

    def test_separate_and_nested_operations_do_not_leak_correlation_ids(self):
        with self.app.correlation("outer-operation"):
            self.app.create_group("G-1", "Group")
            with self.app.correlation("nested-operation"):
                self.app.create_company("C-1", "G-1", "Company")
            self.app.create_business("B-1", "G-1", "C-1", "Business")
        self.app.create_group("G-2", "Second Group")

        by_resource = {event.resource_id: event.correlation_id for event in self.repository.audit_events}
        self.assertEqual("outer-operation", by_resource["G-1"])
        self.assertEqual("nested-operation", by_resource["C-1"])
        self.assertEqual("outer-operation", by_resource["B-1"])
        self.assertNotEqual("outer-operation", by_resource["G-2"])
        self.assertTrue(by_resource["G-2"])

    def test_blank_explicit_correlation_id_is_rejected(self):
        with self.assertRaises(ValueError):
            with self.app.correlation("   "):
                pass


if __name__ == "__main__":
    unittest.main()
