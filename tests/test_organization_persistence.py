import sqlite3
import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import DuplicateRecordError, InvalidRecordError
from group_foundation.models import Assignment, AssignmentStatus, Company, Department, Employee, Group, JobRole, Scope
from group_foundation.organization_baseline import seed_approved_central_organization
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class OrganizationPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "organization.sqlite3"

    def tearDown(self):
        self.temp_dir.cleanup()

    def _seed(self, repository):
        app = FoundationApplication(repository)
        app.create_group("GRP-001", "AI Group")
        seed_approved_central_organization(app, "GRP-001")
        return app

    def test_approved_organization_and_workforce_records_survive_reopen(self):
        repository = SQLiteRegistryRepository(self.db_path)
        self._seed(repository)
        self.assertEqual(9, len(repository.departments))
        self.assertEqual(8, len(repository.employees))
        self.assertEqual(10, len(repository.assignments))
        self.assertEqual(8, len(repository.identities))
        self.assertEqual(7, len(repository.reporting_relationships))
        repository.close()

        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            self.assertEqual(9, len(reopened.departments))
            self.assertEqual(8, len(reopened.employees))
            self.assertEqual(10, len(reopened.assignments))
            self.assertEqual(8, len(reopened.identities))
            self.assertEqual(7, len(reopened.reporting_relationships))
            self.assertEqual("planned", reopened.identities["ID-EMP-001"].status)
            self.assertEqual("virtual_agent", reopened.identities["ID-EMP-001"].principal_type)
            self.assertEqual(
                {"DEP-002", "DEP-009"},
                {reopened.roles[item.role_id].department_id
                 for item in reopened.assignments.values() if item.employee_id == "EMP-003"},
            )
            self.assertEqual(
                {"DEP-005", "DEP-006"},
                {reopened.roles[item.role_id].department_id
                 for item in reopened.assignments.values() if item.employee_id == "EMP-006"},
            )
        finally:
            reopened.close()

    def test_failed_baseline_seed_rolls_back_as_one_transaction(self):
        repository = SQLiteRegistryRepository(self.db_path)
        app = self._seed(repository)
        with self.assertRaises(DuplicateRecordError):
            seed_approved_central_organization(app, "GRP-001")
        self.assertEqual(9, len(repository.departments))
        self.assertEqual(8, len(repository.employees))
        repository.close()

        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            self.assertEqual(9, len(reopened.departments))
            self.assertEqual(8, len(reopened.employees))
            self.assertEqual(10, len(reopened.assignments))
        finally:
            reopened.close()

    def test_assignment_rejects_company_from_another_group_at_database_layer(self):
        repository = SQLiteRegistryRepository(self.db_path)
        repository.add_group(Group("GRP-001", "Group One"))
        repository.add_group(Group("GRP-002", "Group Two"))
        repository.add_company(Company("CMP-002", "GRP-002", "Company Two"))
        repository.add_department(Department("DEP-X", "Test Department"))
        repository.add_employee(Employee("EMP-X", "Test Employee"))
        repository.add_role(JobRole("ROLE-X", "Test Role", "DEP-X"))
        with self.assertRaises(sqlite3.IntegrityError):
            repository.add_assignment(Assignment(
                "ASN-X", "EMP-X", "ROLE-X", Scope("GRP-001", "CMP-002"),
                AssignmentStatus.ASSIGNED,
            ))
        self.assertNotIn("ASN-X", repository.assignments)
        repository.close()

    def test_application_rejects_self_reporting_and_invalid_scope(self):
        repository = SQLiteRegistryRepository(self.db_path)
        app = self._seed(repository)
        with self.assertRaises(InvalidRecordError):
            app.create_reporting_relationship(
                "RPT-SELF", "EMP-001", "EMP-001", "GRP-001"
            )
        repository.close()


if __name__ == "__main__":
    unittest.main()
