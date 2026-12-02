"""Migration compatibility tests for the SQLite Discovery repository."""

import sqlite3
import unittest

from ai_group_platform.schema_migrations import (
    SchemaMigrationChecksumMismatch,
    SQLiteSchemaMigrationRunner,
)
from tia.discovery.sqlite_repository import (
    DiscoveryRepositoryError,
    SQLiteDiscoveryRepository,
    _discovery_migrations,
    _discovery_migration_preflight,
    _NORMALIZE_COUNTRY_FUNCTION,
    normalize_country_identity,
)


class DiscoveryRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def _legacy_table(self):
        self.connection.execute(
            """
            CREATE TABLE tia_discovery_candidates (
                candidate_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                normalized_name TEXT NOT NULL,
                country TEXT NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE (business_id, request_id, normalized_name, country)
            )
            """
        )

    def test_fresh_install_records_both_versions_and_is_repeatable(self):
        repository = SQLiteDiscoveryRepository(self.connection)
        first = self.connection.execute(
            "SELECT version, name, checksum FROM ai_group_schema_migrations "
            "WHERE component='tia.discovery_candidates' ORDER BY version"
        ).fetchall()
        self.assertEqual([row[0] for row in first], [1, 2])
        self.assertTrue(all(len(row[2]) == 64 for row in first))
        SQLiteDiscoveryRepository(self.connection)
        second = self.connection.execute(
            "SELECT version, name, checksum FROM ai_group_schema_migrations "
            "WHERE component='tia.discovery_candidates' ORDER BY version"
        ).fetchall()
        self.assertEqual(first, second)
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM pragma_table_info('tia_discovery_candidates') "
                "WHERE name='normalized_country'"
            ).fetchone()[0],
            1,
        )
        self.assertIsNotNone(repository)

    def test_legacy_rows_are_adopted_without_rewriting_country_or_json(self):
        self._legacy_table()
        self.connection.execute(
            """
            INSERT INTO tia_discovery_candidates
                (candidate_id, group_id, business_id, request_id,
                 normalized_name, country, record_json)
            VALUES ('legacy-1', 'GRP-001', 'BUS-TIA', 'REQ-1',
                    'pacific marine oils', '  PERU  ', '{"source":"legacy"}')
            """
        )
        self.connection.commit()

        SQLiteDiscoveryRepository(self.connection)

        row = self.connection.execute(
            "SELECT country, normalized_country, record_json "
            "FROM tia_discovery_candidates WHERE candidate_id='legacy-1'"
        ).fetchone()
        self.assertEqual(row, ("  PERU  ", "peru", '{"source":"legacy"}'))

    def test_collision_fails_before_ddl_and_preserves_legacy_rows(self):
        self._legacy_table()
        for candidate_id, country in (("legacy-1", "Peru"), ("legacy-2", " PERU ")):
            self.connection.execute(
                """
                INSERT INTO tia_discovery_candidates
                    (candidate_id, group_id, business_id, request_id,
                     normalized_name, country, record_json)
                VALUES (?, 'GRP-001', 'BUS-TIA', 'REQ-1',
                        'pacific marine oils', ?, '{}')
                """,
                (candidate_id, country),
            )
        self.connection.commit()

        with self.assertRaisesRegex(DiscoveryRepositoryError, "collide"):
            SQLiteDiscoveryRepository(self.connection)

        self.assertFalse(self.connection.in_transaction)
        self.assertEqual(
            self.connection.execute(
                "SELECT candidate_id, country, record_json "
                "FROM tia_discovery_candidates ORDER BY candidate_id"
            ).fetchall(),
            [("legacy-1", "Peru", "{}"), ("legacy-2", " PERU ", "{}")],
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM pragma_table_info('tia_discovery_candidates') "
                "WHERE name='normalized_country'"
            ).fetchone()[0],
            0,
        )
        self.assertIsNone(
            self.connection.execute(
                "SELECT 1 FROM sqlite_master WHERE name='ai_group_schema_migrations'"
            ).fetchone()
        )

    def test_wrong_existing_identity_index_definition_rolls_back_adoption(self):
        self._legacy_table()
        self.connection.execute(
            """
            CREATE UNIQUE INDEX ux_tia_discovery_candidate_identity
                ON tia_discovery_candidates(country)
            """
        )
        self.connection.execute(
            """
            INSERT INTO tia_discovery_candidates
                (candidate_id, group_id, business_id, request_id,
                 normalized_name, country, record_json)
            VALUES ('legacy-1', 'GRP-001', 'BUS-TIA', 'REQ-1',
                    'pacific marine oils', 'Peru', '{}')
            """
        )
        self.connection.commit()

        from ai_group_platform.schema_migrations import SchemaMigrationVerificationError
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteDiscoveryRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM pragma_table_info('tia_discovery_candidates') "
                "WHERE name='normalized_country'"
            ).fetchone()[0],
            0,
        )
        self.assertIsNone(
            self.connection.execute(
                "SELECT 1 FROM sqlite_master WHERE name='ai_group_schema_migrations'"
            ).fetchone()
        )
        self.assertIsNotNone(
            self.connection.execute(
                "SELECT 1 FROM sqlite_master "
                "WHERE type='index' AND name='ux_tia_discovery_candidate_identity'"
            ).fetchone()
        )

    def test_read_only_verify_can_run_inside_caller_transaction(self):
        SQLiteDiscoveryRepository(self.connection)
        self.connection.execute("BEGIN")
        runner = SQLiteSchemaMigrationRunner(self.connection)
        result = runner.verify(
            "tia.discovery_candidates",
            _discovery_migrations(),
            preflight=_discovery_migration_preflight,
        )
        self.assertEqual(result.current_version, 2)
        self.assertTrue(self.connection.in_transaction)
        self.connection.rollback()

    def test_changed_applied_plan_fails_checksum_verification(self):
        SQLiteDiscoveryRepository(self.connection)
        changed = _discovery_migrations()
        from dataclasses import replace
        changed = (changed[0], replace(
            changed[1],
            name="normalize_discovery_country_identity_changed",
        ))
        runner = SQLiteSchemaMigrationRunner(self.connection)
        with self.assertRaises(SchemaMigrationChecksumMismatch):
            runner.apply(
                "tia.discovery_candidates",
                changed,
                preflight=_discovery_migration_preflight,
            )

    def test_country_function_keeps_unicode_and_alias_distinction(self):
        self.connection.create_function(
            _NORMALIZE_COUNTRY_FUNCTION,
            1,
            normalize_country_identity,
            deterministic=True,
        )
        self.assertEqual(
            self.connection.execute(
                f"SELECT {_NORMALIZE_COUNTRY_FUNCTION}('  ＰＥＲＵ  ')"
            ).fetchone()[0],
            "peru",
        )
        self.assertEqual(
            self.connection.execute(
                f"SELECT {_NORMALIZE_COUNTRY_FUNCTION}('PE'), "
                f"{_NORMALIZE_COUNTRY_FUNCTION}('Peru')"
            ).fetchone(),
            ("pe", "peru"),
        )


if __name__ == "__main__":
    unittest.main()
