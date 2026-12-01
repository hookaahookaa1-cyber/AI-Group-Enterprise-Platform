import sqlite3
import unittest

from ai_group_platform.schema_migrations import SchemaMigrationVerificationError
from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
from group_foundation.sqlite_repository import SQLiteRegistryRepository


EMPLOYEES_SCHEMA = """
CREATE TABLE employees (
    employee_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    workforce_type TEXT NOT NULL
)
"""

PRINCIPAL_IDENTITY_SCHEMA = """
CREATE TABLE principal_identities (
    identity_id TEXT PRIMARY KEY,
    employee_id TEXT NOT NULL UNIQUE,
    principal_type TEXT NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY(employee_id) REFERENCES employees(employee_id)
)
"""


class PrincipalIdentitySchemaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", isolation_level=None)

    def tearDown(self):
        self.connection.close()

    def _create_legacy_identity(self, *, status="planned", principal_type="virtual_agent"):
        self.connection.execute(EMPLOYEES_SCHEMA)
        self.connection.execute(
            "INSERT INTO employees VALUES ('EMP-LEGACY', 'Legacy Employee', 'virtual')"
        )
        self.connection.execute(PRINCIPAL_IDENTITY_SCHEMA)
        self.connection.execute(
            "INSERT INTO principal_identities VALUES (?, ?, ?, ?)",
            ("IDENTITY-LEGACY", "EMP-LEGACY", principal_type, status),
        )

    def test_fresh_install_creates_versioned_identity_schema_and_preserves_free_text_principal_type(self):
        repository = SQLiteRegistryRepository(connection=self.connection)
        repository.add_employee(Employee("EMP-1", "Employee One"))
        identity = PrincipalIdentity(
            "IDENTITY-1", "EMP-1", "partner_agent", IdentityStatus.PLANNED,
        )

        repository.add_identity(identity)

        self.assertEqual(identity, repository.identities["IDENTITY-1"])
        self.assertEqual(
            1,
            self.connection.execute(
                """
                SELECT COUNT(*) FROM ai_group_schema_migrations
                WHERE component='group_foundation.principal_identities' AND version=1
                """
            ).fetchone()[0],
        )
        self.assertEqual([], self.connection.execute("PRAGMA foreign_key_check").fetchall())

    def test_matching_legacy_identity_rows_are_adopted_without_rewriting(self):
        self._create_legacy_identity(status="active", principal_type="virtual_agent")
        before = tuple(tuple(row) for row in self.connection.execute(
            "SELECT * FROM principal_identities"
        ).fetchall())

        repository = SQLiteRegistryRepository(connection=self.connection)

        after = tuple(tuple(row) for row in self.connection.execute(
            "SELECT * FROM principal_identities"
        ).fetchall())
        self.assertEqual(before, after)
        self.assertEqual(IdentityStatus.ACTIVE, repository.identities["IDENTITY-LEGACY"].status)

    def test_extra_legacy_column_fails_closed(self):
        self.connection.execute(EMPLOYEES_SCHEMA)
        self.connection.execute(
            "INSERT INTO employees VALUES ('EMP-1', 'Employee', 'virtual')"
        )
        self.connection.execute(
            PRINCIPAL_IDENTITY_SCHEMA.replace(
                "status TEXT NOT NULL,",
                "status TEXT NOT NULL, legacy_extra TEXT,"
            )
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_foundation.principal_identities'"
            ).fetchone()[0],
        )

    def test_missing_unique_employee_constraint_fails_closed(self):
        self.connection.execute(EMPLOYEES_SCHEMA)
        self.connection.execute(
            """
            CREATE TABLE principal_identities (
                identity_id TEXT PRIMARY KEY,
                employee_id TEXT NOT NULL,
                principal_type TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY(employee_id) REFERENCES employees(employee_id)
            )
            """
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_foundation.principal_identities'"
            ).fetchone()[0],
        )

    def test_wrong_employee_foreign_key_fails_closed(self):
        self.connection.execute(EMPLOYEES_SCHEMA)
        self.connection.execute(
            """
            CREATE TABLE principal_identities (
                identity_id TEXT PRIMARY KEY,
                employee_id TEXT NOT NULL UNIQUE,
                principal_type TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY(employee_id) REFERENCES employees(name)
            )
            """
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

    def test_orphaned_legacy_employee_reference_fails_closed(self):
        self.connection.execute(EMPLOYEES_SCHEMA)
        self.connection.execute(PRINCIPAL_IDENTITY_SCHEMA)
        self.connection.execute(
            "INSERT INTO principal_identities VALUES "
            "('IDENTITY-ORPHAN', 'MISSING-EMPLOYEE', 'virtual_agent', 'planned')"
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            "MISSING-EMPLOYEE",
            self.connection.execute(
                "SELECT employee_id FROM principal_identities WHERE identity_id='IDENTITY-ORPHAN'"
            ).fetchone()[0],
        )

    def test_unknown_identity_status_fails_closed_before_repository_hydration(self):
        self._create_legacy_identity(status="enabled", principal_type="virtual_agent")

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_foundation.principal_identities'"
            ).fetchone()[0],
        )

    def test_duplicate_employee_identity_remains_rejected_by_unique_key(self):
        repository = SQLiteRegistryRepository(connection=self.connection)
        repository.add_employee(Employee("EMP-UNIQUE", "Employee"))
        repository.add_identity(PrincipalIdentity(
            "IDENTITY-FIRST", "EMP-UNIQUE", "virtual_agent", IdentityStatus.PLANNED,
        ))

        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO principal_identities VALUES (?, ?, ?, ?)",
                ("IDENTITY-SECOND", "EMP-UNIQUE", "virtual_agent", "planned"),
            )


if __name__ == "__main__":
    unittest.main()
