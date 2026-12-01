import sqlite3
import unittest
from unittest.mock import patch

from ai_group_platform.schema_migrations import SchemaMigrationVerificationError
from group_foundation.assignment_schema_migrations import prepare_assignment_schema
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Department, Employee,
    Group, JobRole, Scope,
)
from group_foundation.organization_schema_migrations import prepare_organization_registry_schema
from group_foundation.principal_identity_schema_migrations import prepare_principal_identity_schema
from group_foundation.registry_service import RegistryService
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.workforce_schema_migrations import prepare_workforce_catalog_schema


ASSIGNMENTS_SCHEMA = """
CREATE TABLE assignments (
    assignment_id TEXT PRIMARY KEY,
    employee_id TEXT NOT NULL,
    role_id TEXT NOT NULL,
    group_id TEXT NOT NULL,
    company_id TEXT,
    business_id TEXT,
    status TEXT NOT NULL,
    FOREIGN KEY(employee_id) REFERENCES employees(employee_id),
    FOREIGN KEY(role_id) REFERENCES job_roles(role_id),
    FOREIGN KEY(group_id) REFERENCES groups(group_id),
    FOREIGN KEY(company_id) REFERENCES companies(company_id),
    FOREIGN KEY(business_id) REFERENCES businesses(business_id)
)
"""


def prepare_parent_tables(connection):
    prepare_organization_registry_schema(connection)
    prepare_workforce_catalog_schema(connection)
    prepare_principal_identity_schema(connection)
    connection.execute("INSERT INTO groups VALUES ('GRP-A', 'Group A')")
    connection.execute("INSERT INTO groups VALUES ('GRP-B', 'Group B')")
    connection.execute(
        "INSERT INTO companies VALUES ('CMP-A', 'GRP-A', 'Company A', 'planned')"
    )
    connection.execute(
        "INSERT INTO companies VALUES ('CMP-B', 'GRP-B', 'Company B', 'planned')"
    )
    connection.execute(
        "INSERT INTO businesses VALUES ('BUS-A', 'GRP-A', 'CMP-A', 'Business A', 'planned')"
    )
    connection.execute(
        "INSERT INTO businesses VALUES ('BUS-B', 'GRP-B', 'CMP-B', 'Business B', 'planned')"
    )
    connection.execute("INSERT INTO departments VALUES ('DEP-A', 'Department A')")
    connection.execute(
        "INSERT INTO employees VALUES ('EMP-A', 'Employee A', 'virtual')"
    )
    connection.execute("INSERT INTO job_roles VALUES ('ROLE-A', 'Role A', 'DEP-A')")


class AssignmentIntegritySchemaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", isolation_level=None)

    def tearDown(self):
        self.connection.close()

    def _repository_with_parents(self):
        repository = SQLiteRegistryRepository(connection=self.connection)
        repository.add_group(Group("GRP-A", "Group A"))
        repository.add_group(Group("GRP-B", "Group B"))
        repository.add_company(Company("CMP-A", "GRP-A", "Company A"))
        repository.add_company(Company("CMP-B", "GRP-B", "Company B"))
        repository.add_business(Business("BUS-A", "GRP-A", "CMP-A", "Business A"))
        repository.add_business(Business("BUS-B", "GRP-B", "CMP-B", "Business B"))
        repository.add_department(Department("DEP-A", "Department A"))
        repository.add_employee(Employee("EMP-A", "Employee A"))
        repository.add_role(JobRole("ROLE-A", "Role A", "DEP-A"))
        return repository

    def _valid_assignment(self, assignment_id="ASN-VALID"):
        return Assignment(
            assignment_id, "EMP-A", "ROLE-A",
            Scope("GRP-A", "CMP-A", "BUS-A"), AssignmentStatus.ASSIGNED,
        )

    def test_fresh_install_creates_both_scope_triggers_and_accepts_valid_assignments(self):
        repository = self._repository_with_parents()
        repository.add_assignment(self._valid_assignment())

        triggers = {
            row[0] for row in self.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='assignments'"
            ).fetchall()
        }
        self.assertEqual(
            {"assignments_scope_insert", "assignments_scope_update"}, triggers,
        )
        self.assertEqual(
            1,
            self.connection.execute(
                """
                SELECT COUNT(*) FROM ai_group_schema_migrations
                WHERE component='group_foundation.assignments' AND version=1
                """
            ).fetchone()[0],
        )
        self.assertEqual("ASN-VALID", repository.assignments["ASN-VALID"].assignment_id)
        self.assertEqual([], self.connection.execute("PRAGMA foreign_key_check").fetchall())

    def test_insert_trigger_rejects_company_outside_assignment_group(self):
        repository = self._repository_with_parents()

        with self.assertRaisesRegex(sqlite3.IntegrityError, "assignment company/group scope mismatch"):
            repository.add_assignment(Assignment(
                "ASN-BAD-COMPANY", "EMP-A", "ROLE-A",
                Scope("GRP-A", "CMP-B"), AssignmentStatus.ASSIGNED,
            ))

        self.assertNotIn("ASN-BAD-COMPANY", repository.assignments)

    def test_insert_trigger_rejects_business_outside_group_or_company(self):
        repository = self._repository_with_parents()

        with self.assertRaisesRegex(sqlite3.IntegrityError, "assignment business scope mismatch"):
            repository.add_assignment(Assignment(
                "ASN-BAD-BUSINESS", "EMP-A", "ROLE-A",
                Scope("GRP-A", "CMP-A", "BUS-B"), AssignmentStatus.ASSIGNED,
            ))

        self.assertNotIn("ASN-BAD-BUSINESS", repository.assignments)

    def test_update_trigger_rejects_company_and_business_scope_changes(self):
        repository = self._repository_with_parents()
        repository.add_assignment(self._valid_assignment())

        with self.assertRaisesRegex(sqlite3.IntegrityError, "assignment company/group scope mismatch"):
            self.connection.execute(
                "UPDATE assignments SET company_id='CMP-B' WHERE assignment_id='ASN-VALID'"
            )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "assignment business scope mismatch"):
            self.connection.execute(
                "UPDATE assignments SET business_id='BUS-B' WHERE assignment_id='ASN-VALID'"
            )

        row = self.connection.execute(
            "SELECT company_id, business_id FROM assignments WHERE assignment_id='ASN-VALID'"
        ).fetchone()
        self.assertEqual(("CMP-A", "BUS-A"), tuple(row))

    def test_null_company_and_business_scope_remain_valid_and_status_update_is_not_blocked(self):
        repository = self._repository_with_parents()
        repository.add_assignment(Assignment(
            "ASN-GROUP", "EMP-A", "ROLE-A", Scope("GRP-A"), AssignmentStatus.DRAFT,
        ))

        self.connection.execute(
            "UPDATE assignments SET status='completed' WHERE assignment_id='ASN-GROUP'"
        )
        self.assertEqual(
            ("completed", None, None),
            tuple(self.connection.execute(
                "SELECT status, company_id, business_id FROM assignments WHERE assignment_id='ASN-GROUP'"
            ).fetchone()),
        )

    def test_matching_legacy_assignment_row_is_adopted_and_missing_triggers_are_added(self):
        prepare_parent_tables(self.connection)
        self.connection.execute(ASSIGNMENTS_SCHEMA)
        self.connection.execute(
            "INSERT INTO assignments VALUES "
            "('ASN-LEGACY', 'EMP-A', 'ROLE-A', 'GRP-A', 'CMP-A', 'BUS-A', 'assigned')"
        )
        before = tuple(self.connection.execute("SELECT * FROM assignments").fetchone())

        repository = SQLiteRegistryRepository(connection=self.connection)

        after = tuple(self.connection.execute("SELECT * FROM assignments").fetchone())
        self.assertEqual(before, after)
        self.assertIn("ASN-LEGACY", repository.assignments)
        self.assertEqual(
            {"assignments_scope_insert", "assignments_scope_update"},
            {
                row[0] for row in self.connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='assignments'"
                ).fetchall()
            },
        )

    def test_wrong_existing_scope_trigger_fails_closed(self):
        prepare_parent_tables(self.connection)
        self.connection.execute(ASSIGNMENTS_SCHEMA)
        self.connection.execute(
            """
            CREATE TRIGGER assignments_scope_insert
            BEFORE INSERT ON assignments
            BEGIN
                SELECT 1;
            END
            """
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_foundation.assignments'"
            ).fetchone()[0],
        )
        self.assertEqual(
            1,
            self.connection.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' "
                "AND name='assignments_scope_insert'"
            ).fetchone()[0],
        )

    def test_existing_scope_mismatch_fails_closed_before_read_model_hydration(self):
        prepare_parent_tables(self.connection)
        self.connection.execute(ASSIGNMENTS_SCHEMA)
        self.connection.execute(
            "INSERT INTO assignments VALUES "
            "('ASN-ORPHAN-SCOPE', 'EMP-A', 'ROLE-A', 'GRP-A', 'CMP-B', NULL, 'assigned')"
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_foundation.assignments'"
            ).fetchone()[0],
        )

    def test_unknown_assignment_status_fails_closed(self):
        prepare_parent_tables(self.connection)
        self.connection.execute(ASSIGNMENTS_SCHEMA)
        self.connection.execute(
            "INSERT INTO assignments VALUES "
            "('ASN-UNKNOWN', 'EMP-A', 'ROLE-A', 'GRP-A', NULL, NULL, 'running')"
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

    def test_assignment_record_and_audit_rollback_together(self):
        repository = self._repository_with_parents()
        registry = RegistryService(repository)
        original_append = repository.append_audit

        def fail_assignment_audit(event):
            if event.action == "registry.create.assignment":
                raise RuntimeError("simulated assignment audit failure")
            original_append(event)

        with patch.object(repository, "append_audit", side_effect=fail_assignment_audit):
            with self.assertRaisesRegex(RuntimeError, "simulated assignment audit failure"):
                registry.register_assignment(self._valid_assignment("ASN-ATOMIC"))

        self.assertNotIn("ASN-ATOMIC", repository.assignments)
        self.assertFalse(any(
            event.action == "registry.create.assignment" and event.resource_id == "ASN-ATOMIC"
            for event in repository.audit_events
        ))


if __name__ == "__main__":
    unittest.main()
