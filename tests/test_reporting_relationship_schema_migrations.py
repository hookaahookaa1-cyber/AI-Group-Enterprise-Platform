import sqlite3
import unittest
from unittest.mock import patch

from ai_group_platform.schema_migrations import SchemaMigrationVerificationError
from group_foundation.assignment_schema_migrations import prepare_assignment_schema
from group_foundation.models import Employee, Group, ReportingRelationship
from group_foundation.organization_schema_migrations import prepare_organization_registry_schema
from group_foundation.principal_identity_schema_migrations import prepare_principal_identity_schema
from group_foundation.registry_service import RegistryService
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.workforce_schema_migrations import prepare_workforce_catalog_schema


REPORTING_SCHEMA = """
CREATE TABLE reporting_relationships (
    relationship_id TEXT PRIMARY KEY,
    manager_employee_id TEXT NOT NULL,
    report_employee_id TEXT NOT NULL,
    group_id TEXT NOT NULL,
    relationship_type TEXT NOT NULL,
    active INTEGER NOT NULL,
    CHECK(manager_employee_id <> report_employee_id),
    UNIQUE(manager_employee_id, report_employee_id, relationship_type),
    FOREIGN KEY(manager_employee_id) REFERENCES employees(employee_id),
    FOREIGN KEY(report_employee_id) REFERENCES employees(employee_id),
    FOREIGN KEY(group_id) REFERENCES groups(group_id)
)
"""


def prepare_parent_tables(connection):
    prepare_organization_registry_schema(connection)
    prepare_workforce_catalog_schema(connection)
    prepare_principal_identity_schema(connection)
    prepare_assignment_schema(connection)
    connection.execute("INSERT INTO groups VALUES ('GRP-A', 'Group A')")
    connection.execute("INSERT INTO groups VALUES ('GRP-B', 'Group B')")
    connection.execute("INSERT INTO employees VALUES ('EMP-A', 'Employee A', 'virtual')")
    connection.execute("INSERT INTO employees VALUES ('EMP-B', 'Employee B', 'virtual')")


class ReportingRelationshipSchemaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", isolation_level=None)

    def tearDown(self):
        self.connection.close()

    def _repository_with_people(self):
        repository = SQLiteRegistryRepository(connection=self.connection)
        repository.add_group(Group("GRP-A", "Group A"))
        repository.add_group(Group("GRP-B", "Group B"))
        repository.add_employee(Employee("EMP-A", "Employee A"))
        repository.add_employee(Employee("EMP-B", "Employee B"))
        return repository

    def test_fresh_install_preserves_relationship_type_and_active_false(self):
        repository = self._repository_with_people()
        relationship = ReportingRelationship(
            "REL-1", "EMP-A", "EMP-B", "GRP-A", "mentorship", False,
        )

        repository.add_reporting_relationship(relationship)

        self.assertEqual(relationship, repository.reporting_relationships["REL-1"])
        self.assertEqual(
            1,
            self.connection.execute(
                """
                SELECT COUNT(*) FROM ai_group_schema_migrations
                WHERE component='group_foundation.reporting_relationships' AND version=1
                """
            ).fetchone()[0],
        )
        self.assertEqual([], self.connection.execute("PRAGMA foreign_key_check").fetchall())

    def test_matching_legacy_row_with_nonzero_active_integer_is_adopted_without_rewriting(self):
        prepare_parent_tables(self.connection)
        self.connection.execute(REPORTING_SCHEMA)
        self.connection.execute(
            "INSERT INTO reporting_relationships VALUES "
            "('REL-LEGACY', 'EMP-A', 'EMP-B', 'GRP-A', 'matrix_line', 2)"
        )
        before = tuple(self.connection.execute(
            "SELECT * FROM reporting_relationships"
        ).fetchone())

        repository = SQLiteRegistryRepository(connection=self.connection)

        after = tuple(self.connection.execute(
            "SELECT * FROM reporting_relationships"
        ).fetchone())
        self.assertEqual(before, after)
        self.assertTrue(repository.reporting_relationships["REL-LEGACY"].active)
        self.assertEqual("matrix_line", repository.reporting_relationships["REL-LEGACY"].relationship_type)

    def test_self_reporting_check_is_enforced_by_sqlite(self):
        repository = self._repository_with_people()

        with self.assertRaisesRegex(sqlite3.IntegrityError, "CHECK constraint failed"):
            self.connection.execute(
                "INSERT INTO reporting_relationships VALUES "
                "('REL-SELF', 'EMP-A', 'EMP-A', 'GRP-A', 'reports_to', 1)"
            )

        self.assertNotIn("REL-SELF", repository.reporting_relationships)

    def test_unique_relationship_key_excludes_group_id(self):
        repository = self._repository_with_people()
        repository.add_reporting_relationship(ReportingRelationship(
            "REL-ONE", "EMP-A", "EMP-B", "GRP-A", "reports_to", True,
        ))

        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO reporting_relationships VALUES "
                "('REL-TWO', 'EMP-A', 'EMP-B', 'GRP-B', 'reports_to', 1)"
            )

        self.assertNotIn("REL-TWO", repository.reporting_relationships)

    def test_extra_legacy_column_fails_closed(self):
        prepare_parent_tables(self.connection)
        self.connection.execute(
            REPORTING_SCHEMA.replace(
                "active INTEGER NOT NULL,",
                "active INTEGER NOT NULL, legacy_extra TEXT,"
            )
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_foundation.reporting_relationships'"
            ).fetchone()[0],
        )

    def test_missing_manager_report_type_unique_constraint_fails_closed(self):
        prepare_parent_tables(self.connection)
        self.connection.execute(
            """
            CREATE TABLE reporting_relationships (
                relationship_id TEXT PRIMARY KEY,
                manager_employee_id TEXT NOT NULL,
                report_employee_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                relationship_type TEXT NOT NULL,
                active INTEGER NOT NULL,
                CHECK(manager_employee_id <> report_employee_id),
                FOREIGN KEY(manager_employee_id) REFERENCES employees(employee_id),
                FOREIGN KEY(report_employee_id) REFERENCES employees(employee_id),
                FOREIGN KEY(group_id) REFERENCES groups(group_id)
            )
            """
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

    def test_self_reporting_legacy_row_fails_closed(self):
        prepare_parent_tables(self.connection)
        self.connection.execute(REPORTING_SCHEMA)
        self.connection.execute("PRAGMA ignore_check_constraints=ON")
        self.connection.execute(
            "INSERT INTO reporting_relationships VALUES "
            "('REL-SELF-LEGACY', 'EMP-A', 'EMP-A', 'GRP-A', 'reports_to', 1)"
        )
        self.connection.execute("PRAGMA ignore_check_constraints=OFF")

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

    def test_orphaned_employee_reference_fails_closed(self):
        prepare_parent_tables(self.connection)
        self.connection.execute(REPORTING_SCHEMA)
        self.connection.execute(
            "INSERT INTO reporting_relationships VALUES "
            "('REL-ORPHAN', 'MISSING-EMPLOYEE', 'EMP-B', 'GRP-A', 'reports_to', 1)"
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

    def test_reporting_relationship_record_and_audit_rollback_together(self):
        repository = self._repository_with_people()
        registry = RegistryService(repository)
        original_append = repository.append_audit

        def fail_reporting_audit(event):
            if event.action == "registry.create.reporting_relationship":
                raise RuntimeError("simulated reporting relationship audit failure")
            original_append(event)

        with patch.object(repository, "append_audit", side_effect=fail_reporting_audit):
            with self.assertRaisesRegex(RuntimeError, "simulated reporting relationship audit failure"):
                registry.register_reporting_relationship(ReportingRelationship(
                    "REL-ATOMIC", "EMP-A", "EMP-B", "GRP-A", "reports_to", True,
                ))

        self.assertNotIn("REL-ATOMIC", repository.reporting_relationships)
        self.assertFalse(any(
            event.action == "registry.create.reporting_relationship"
            and event.resource_id == "REL-ATOMIC"
            for event in repository.audit_events
        ))


if __name__ == "__main__":
    unittest.main()
