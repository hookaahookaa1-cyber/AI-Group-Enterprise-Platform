import sqlite3
import unittest

from ai_group_platform.schema_migrations import SchemaMigrationVerificationError
from group_foundation.models import Department, Employee, JobRole
from group_foundation.sqlite_repository import SQLiteRegistryRepository


WORKFORCE_SCHEMA = (
    """
    CREATE TABLE departments (
        department_id TEXT PRIMARY KEY,
        name TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE employees (
        employee_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        workforce_type TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE job_roles (
        role_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        department_id TEXT,
        FOREIGN KEY(department_id) REFERENCES departments(department_id)
    )
    """,
)


def create_workforce_schema(connection, *, table_count=3):
    for statement in WORKFORCE_SCHEMA[:table_count]:
        connection.execute(statement)


class WorkforceCatalogSchemaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", isolation_level=None)

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_creates_workforce_catalog_before_downstream_tables(self):
        repository = SQLiteRegistryRepository(connection=self.connection)

        repository.add_department(Department("DEP-1", "Department One"))
        repository.add_employee(Employee("EMP-1", "Employee One", "contractor"))
        repository.add_role(JobRole("ROLE-1", "Role One", "DEP-1"))
        repository.add_role(JobRole("ROLE-CEO", "Group CEO", None))

        self.assertEqual("contractor", repository.employees["EMP-1"].workforce_type)
        self.assertEqual("DEP-1", repository.roles["ROLE-1"].department_id)
        self.assertIsNone(repository.roles["ROLE-CEO"].department_id)
        self.assertEqual(
            1,
            self.connection.execute(
                """
                SELECT COUNT(*) FROM ai_group_schema_migrations
                WHERE component='group_foundation.workforce_catalog' AND version=1
                """
            ).fetchone()[0],
        )
        for table in ("assignments", "principal_identities", "reporting_relationships",
                      "evidence_records", "role_permission_grants"):
            self.assertEqual(
                1,
                self.connection.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name=?",
                    (table,),
                ).fetchone()[0],
            )
        self.assertEqual([], self.connection.execute("PRAGMA foreign_key_check").fetchall())

    def test_matching_legacy_workforce_rows_are_adopted_without_rewriting(self):
        create_workforce_schema(self.connection)
        self.connection.execute("INSERT INTO departments VALUES ('DEP-OLD', 'Legacy Department')")
        self.connection.execute(
            "INSERT INTO employees VALUES ('EMP-OLD', 'Legacy Employee', 'virtual')"
        )
        self.connection.execute(
            "INSERT INTO job_roles VALUES ('ROLE-OLD', 'Legacy Role', 'DEP-OLD')"
        )
        before = {
            table: tuple(tuple(row) for row in self.connection.execute(
                f"SELECT * FROM {table} ORDER BY 1"
            ).fetchall())
            for table in ("departments", "employees", "job_roles")
        }

        repository = SQLiteRegistryRepository(connection=self.connection)

        after = {
            table: tuple(tuple(row) for row in self.connection.execute(
                f"SELECT * FROM {table} ORDER BY 1"
            ).fetchall())
            for table in ("departments", "employees", "job_roles")
        }
        self.assertEqual(before, after)
        self.assertIn("DEP-OLD", repository.departments)
        self.assertIn("EMP-OLD", repository.employees)
        self.assertIn("ROLE-OLD", repository.roles)

    def test_partial_department_employee_baseline_adds_job_roles(self):
        create_workforce_schema(self.connection, table_count=2)
        self.connection.execute("INSERT INTO departments VALUES ('DEP-PARTIAL', 'Partial Department')")
        self.connection.execute(
            "INSERT INTO employees VALUES ('EMP-PARTIAL', 'Partial Employee', 'virtual')"
        )

        repository = SQLiteRegistryRepository(connection=self.connection)

        self.assertIn("DEP-PARTIAL", repository.departments)
        self.assertIn("EMP-PARTIAL", repository.employees)
        self.assertEqual({}, repository.roles)
        self.assertEqual([], self.connection.execute("PRAGMA foreign_key_check").fetchall())

    def test_extra_legacy_column_fails_closed_without_creating_missing_tables(self):
        self.connection.execute(
            "CREATE TABLE departments (department_id TEXT PRIMARY KEY, name TEXT NOT NULL, legacy_extra TEXT)"
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_foundation.workforce_catalog'"
            ).fetchone()[0],
        )
        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='employees'"
            ).fetchone()[0],
        )

    def test_wrong_job_role_department_foreign_key_fails_closed(self):
        self.connection.execute(WORKFORCE_SCHEMA[0])
        self.connection.execute(
            """
            CREATE TABLE job_roles (
                role_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                department_id TEXT,
                FOREIGN KEY(department_id) REFERENCES departments(name)
            )
            """
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_foundation.workforce_catalog'"
            ).fetchone()[0],
        )

    def test_orphaned_legacy_job_role_fails_closed(self):
        create_workforce_schema(self.connection, table_count=1)
        self.connection.execute(
            """
            CREATE TABLE job_roles (
                role_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                department_id TEXT,
                FOREIGN KEY(department_id) REFERENCES departments(department_id)
            )
            """
        )
        self.connection.execute(
            "INSERT INTO job_roles VALUES ('ROLE-ORPHAN', 'Orphan Role', 'MISSING-DEPARTMENT')"
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_foundation.workforce_catalog'"
            ).fetchone()[0],
        )
        self.assertEqual(
            "MISSING-DEPARTMENT",
            self.connection.execute(
                "SELECT department_id FROM job_roles WHERE role_id='ROLE-ORPHAN'"
            ).fetchone()[0],
        )


if __name__ == "__main__":
    unittest.main()
