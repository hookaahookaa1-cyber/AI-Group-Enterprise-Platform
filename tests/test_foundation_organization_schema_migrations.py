import sqlite3
import unittest

from ai_group_platform.schema_migrations import SchemaMigrationVerificationError
from group_foundation.models import Business, Company, Group, LegalEntity
from group_foundation.sqlite_repository import SQLiteRegistryRepository


ORG_SCHEMA = (
    """
    CREATE TABLE groups (
        group_id TEXT PRIMARY KEY,
        name TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE companies (
        company_id TEXT PRIMARY KEY,
        group_id TEXT NOT NULL,
        name TEXT NOT NULL,
        operating_status TEXT NOT NULL,
        UNIQUE(company_id, group_id),
        FOREIGN KEY(group_id) REFERENCES groups(group_id)
    )
    """,
    """
    CREATE TABLE businesses (
        business_id TEXT PRIMARY KEY,
        group_id TEXT NOT NULL,
        company_id TEXT NOT NULL,
        name TEXT NOT NULL,
        operating_status TEXT NOT NULL,
        FOREIGN KEY(group_id) REFERENCES groups(group_id),
        FOREIGN KEY(company_id, group_id)
            REFERENCES companies(company_id, group_id)
    )
    """,
    """
    CREATE TABLE legal_entities (
        legal_entity_id TEXT PRIMARY KEY,
        company_id TEXT NOT NULL,
        registered_name TEXT NOT NULL,
        jurisdiction TEXT NOT NULL,
        registration_evidence_ref TEXT NOT NULL,
        FOREIGN KEY(company_id) REFERENCES companies(company_id)
    )
    """,
)


def create_org_schema(connection, *, table_count=4):
    for statement in ORG_SCHEMA[:table_count]:
        connection.execute(statement)


class FoundationOrganizationSchemaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", isolation_level=None)

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_creates_parent_first_hierarchy_and_downstream_schema(self):
        repository = SQLiteRegistryRepository(connection=self.connection)

        repository.add_group(Group("GRP-1", "Group One"))
        repository.add_company(Company("CMP-1", "GRP-1", "Company One"))
        repository.add_business(Business("BUS-1", "GRP-1", "CMP-1", "Business One"))
        repository.add_legal_entity(LegalEntity(
            "LE-1", "CMP-1", "Registered Company One", "EG", "evidence://LE-1",
        ))

        self.assertEqual("Group One", repository.groups["GRP-1"].name)
        self.assertEqual("CMP-1", repository.businesses["BUS-1"].company_id)
        self.assertEqual("EG", repository.legal_entities["LE-1"].jurisdiction)
        self.assertEqual(
            1,
            self.connection.execute(
                """
                SELECT COUNT(*) FROM ai_group_schema_migrations
                WHERE component='group_foundation.organization_registry' AND version=1
                """
            ).fetchone()[0],
        )
        self.assertEqual(
            1,
            self.connection.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='role_permission_grants'"
            ).fetchone()[0],
        )
        self.assertEqual(
            {"assignments_scope_insert", "assignments_scope_update"},
            {
                row[0] for row in self.connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='trigger' "
                    "AND tbl_name='assignments'"
                ).fetchall()
            },
        )
        self.assertEqual([], self.connection.execute("PRAGMA foreign_key_check").fetchall())

    def test_matching_legacy_hierarchy_is_adopted_without_rewriting_rows(self):
        create_org_schema(self.connection)
        self.connection.execute("INSERT INTO groups VALUES ('GRP-OLD', 'Legacy Group')")
        self.connection.execute(
            "INSERT INTO companies VALUES ('CMP-OLD', 'GRP-OLD', 'Legacy Company', 'planned')"
        )
        self.connection.execute(
            "INSERT INTO businesses VALUES ('BUS-OLD', 'GRP-OLD', 'CMP-OLD', 'Legacy Business', 'planned')"
        )
        self.connection.execute(
            "INSERT INTO legal_entities VALUES "
            "('LE-OLD', 'CMP-OLD', 'Legacy Registered Name', 'EG', 'evidence://legacy')"
        )
        before = {
            table: tuple(tuple(row) for row in self.connection.execute(
                f"SELECT * FROM {table} ORDER BY 1"
            ).fetchall())
            for table in ("groups", "companies", "businesses", "legal_entities")
        }

        repository = SQLiteRegistryRepository(connection=self.connection)

        after = {
            table: tuple(tuple(row) for row in self.connection.execute(
                f"SELECT * FROM {table} ORDER BY 1"
            ).fetchall())
            for table in ("groups", "companies", "businesses", "legal_entities")
        }
        self.assertEqual(before, after)
        self.assertIn("GRP-OLD", repository.groups)
        self.assertIn("CMP-OLD", repository.companies)
        self.assertIn("BUS-OLD", repository.businesses)
        self.assertIn("LE-OLD", repository.legal_entities)

    def test_partial_parent_baseline_creates_only_missing_child_tables(self):
        create_org_schema(self.connection, table_count=2)
        self.connection.execute("INSERT INTO groups VALUES ('GRP-PARTIAL', 'Partial Group')")
        self.connection.execute(
            "INSERT INTO companies VALUES ('CMP-PARTIAL', 'GRP-PARTIAL', 'Partial Company', 'planned')"
        )

        repository = SQLiteRegistryRepository(connection=self.connection)

        self.assertIn("GRP-PARTIAL", repository.groups)
        self.assertIn("CMP-PARTIAL", repository.companies)
        self.assertEqual({}, repository.businesses)
        self.assertEqual({}, repository.legal_entities)
        self.assertEqual([], self.connection.execute("PRAGMA foreign_key_check").fetchall())

    def test_extra_legacy_column_fails_closed_without_creating_missing_tables(self):
        self.connection.execute(
            "CREATE TABLE groups (group_id TEXT PRIMARY KEY, name TEXT NOT NULL, legacy_extra TEXT)"
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_foundation.organization_registry'"
            ).fetchone()[0],
        )
        self.assertEqual(
            {"group_id", "name", "legacy_extra"},
            {
                row[1] for row in self.connection.execute(
                    "PRAGMA table_info(groups)"
                ).fetchall()
            },
        )
        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='companies'"
            ).fetchone()[0],
        )

    def test_missing_composite_company_key_fails_closed(self):
        self.connection.execute(ORG_SCHEMA[0])
        self.connection.execute(
            """
            CREATE TABLE companies (
                company_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                name TEXT NOT NULL,
                operating_status TEXT NOT NULL,
                FOREIGN KEY(group_id) REFERENCES groups(group_id)
            )
            """
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_foundation.organization_registry'"
            ).fetchone()[0],
        )
        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='businesses'"
            ).fetchone()[0],
        )

    def test_orphaned_legacy_company_fails_closed(self):
        create_org_schema(self.connection, table_count=2)
        self.connection.execute(
            "INSERT INTO companies VALUES ('CMP-ORPHAN', 'MISSING-GROUP', 'Orphan', 'planned')"
        )

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteRegistryRepository(connection=self.connection)

        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_foundation.organization_registry'"
            ).fetchone()[0],
        )
        self.assertEqual(
            "MISSING-GROUP",
            self.connection.execute(
                "SELECT group_id FROM companies WHERE company_id='CMP-ORPHAN'"
            ).fetchone()[0],
        )

    def test_cross_group_business_parent_link_remains_rejected(self):
        repository = SQLiteRegistryRepository(connection=self.connection)
        repository.add_group(Group("GRP-A", "Group A"))
        repository.add_group(Group("GRP-B", "Group B"))
        repository.add_company(Company("CMP-B", "GRP-B", "Company B"))

        with self.assertRaises(sqlite3.IntegrityError):
            repository.add_business(Business(
                "BUS-CROSS", "GRP-A", "CMP-B", "Cross-group Business",
            ))

        self.assertNotIn("BUS-CROSS", repository.businesses)

    def test_business_can_exist_without_legal_entity(self):
        repository = SQLiteRegistryRepository(connection=self.connection)
        repository.add_group(Group("GRP-NO-LEGAL", "Group"))
        repository.add_company(Company("CMP-NO-LEGAL", "GRP-NO-LEGAL", "Company"))
        repository.add_business(Business(
            "BUS-NO-LEGAL", "GRP-NO-LEGAL", "CMP-NO-LEGAL", "Business",
        ))

        self.assertIn("BUS-NO-LEGAL", repository.businesses)
        self.assertEqual({}, repository.legal_entities)


if __name__ == "__main__":
    unittest.main()
