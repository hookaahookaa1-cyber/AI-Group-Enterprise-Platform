import json
import sqlite3
import unittest

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied, SchemaMigrationVerificationError,
)
from group_operating_systems.workforce.competency_taxonomy import (
    CompetencyAlias, CompetencyDefinition, CompetencyTaxonomy, TaxonomyStatus,
)
from group_operating_systems.workforce.competency_taxonomy_repository import (
    CompetencyTaxonomyNotApproved, SQLiteCompetencyTaxonomyRepository,
)


APPROVED_AT = "2026-12-01T10:00:00+00:00"


def approved_taxonomy(version="1.0.0"):
    definition = CompetencyDefinition(
        competency_id="competency.market_analysis",
        taxonomy_id="D09-COMPETENCIES", taxonomy_version=version,
        name="Market Analysis", family="commercial",
        definition="Analyze market structure and demand",
        evidence_criteria=("Current verified assessment",),
        owner_department_id="D09", status=TaxonomyStatus.APPROVED,
        approved_by="OWNER", approved_at=APPROVED_AT,
        approval_evidence_ref="evidence://d09/taxonomy/market-analysis",
    )
    alias = CompetencyAlias(
        alias_id="alias-" + version, taxonomy_id="D09-COMPETENCIES",
        taxonomy_version=version,
        canonical_competency_id="competency.market_analysis",
        source_system="company_role_package", source_value="market_analysis",
        status=TaxonomyStatus.APPROVED, approved_by="OWNER",
        approved_at=APPROVED_AT,
        approval_evidence_ref="evidence://d09/taxonomy/market-analysis-alias",
    )
    return CompetencyTaxonomy(
        taxonomy_id="D09-COMPETENCIES", version=version,
        owner_department_id="D09", definitions=(definition,), aliases=(alias,),
        status=TaxonomyStatus.APPROVED, approved_by="OWNER",
        approved_at=APPROVED_AT,
        approval_evidence_ref="evidence://d09/taxonomy/approval",
    )


def draft_taxonomy(version="1.1.0"):
    return CompetencyTaxonomy(
        taxonomy_id="D09-COMPETENCIES", version=version,
        owner_department_id="D09", definitions=(), status=TaxonomyStatus.DRAFT,
    )


def create_legacy_table(connection, *, unique=True, autoincrement=True, latest_index=False):
    sequence_decl = (
        "sequence INTEGER PRIMARY KEY AUTOINCREMENT"
        if autoincrement else "sequence INTEGER PRIMARY KEY"
    )
    unique_decl = ", UNIQUE(taxonomy_id, version)" if unique else ""
    connection.execute(
        f"""
        CREATE TABLE group_d09_competency_taxonomies (
            {sequence_decl},
            taxonomy_id TEXT NOT NULL,
            version TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            record_json TEXT NOT NULL
            {unique_decl}
        )
        """
    )
    if latest_index:
        connection.execute(
            "CREATE INDEX idx_d09_taxonomy_latest "
            "ON group_d09_competency_taxonomies(taxonomy_id, sequence DESC)"
        )


def insert_taxonomy(connection, sequence, taxonomy, created_at="2026-12-01T10:00:00+00:00", raw=None):
    connection.execute(
        "INSERT INTO group_d09_competency_taxonomies "
        "(sequence, taxonomy_id, version, status, created_at, record_json) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            sequence, taxonomy.taxonomy_id, taxonomy.version, taxonomy.status.value,
            created_at, raw if raw is not None else SQLiteCompetencyTaxonomyRepository._serialize(taxonomy),
        ),
    )


class CompetencyTaxonomyMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_records_version_and_preserves_latest_draft_blocking(self):
        repository = SQLiteCompetencyTaxonomyRepository(self.connection)
        approved = approved_taxonomy("1.0.0")
        draft = draft_taxonomy("1.1.0")
        repository.create(approved)
        repository.create(draft)
        self.connection.commit()

        self.assertEqual(
            self.connection.execute(
                "SELECT version FROM ai_group_schema_migrations "
                "WHERE component='group_operating_systems.d09_competency_taxonomies'"
            ).fetchall(),
            [(1,)],
        )
        reopened = SQLiteCompetencyTaxonomyRepository(self.connection)
        self.assertEqual(reopened.get_latest("D09-COMPETENCIES"), draft)
        with self.assertRaises(CompetencyTaxonomyNotApproved):
            reopened.get_latest_approved("D09-COMPETENCIES")

    def test_matching_legacy_rows_are_adopted_without_rewriting_and_latest_index_is_added(self):
        create_legacy_table(self.connection, latest_index=False)
        approved = approved_taxonomy("1.0.0")
        draft = draft_taxonomy("1.1.0")
        insert_taxonomy(self.connection, 7, approved, "2026-11-30T09:00:00+00:00")
        insert_taxonomy(self.connection, 11, draft, "2026-12-01T10:00:00+00:00")
        before = self.connection.execute(
            "SELECT sequence, taxonomy_id, version, status, created_at, record_json "
            "FROM group_d09_competency_taxonomies ORDER BY sequence"
        ).fetchall()
        self.connection.commit()

        repository = SQLiteCompetencyTaxonomyRepository(self.connection)

        after = self.connection.execute(
            "SELECT sequence, taxonomy_id, version, status, created_at, record_json "
            "FROM group_d09_competency_taxonomies ORDER BY sequence"
        ).fetchall()
        self.assertEqual(after, before)
        self.assertEqual(repository.get("D09-COMPETENCIES", "1.0.0"), approved)
        self.assertEqual(repository.get_latest("D09-COMPETENCIES"), draft)
        with self.assertRaises(CompetencyTaxonomyNotApproved):
            repository.get_latest_approved("D09-COMPETENCIES")
        self.assertIsNotNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND name='idx_d09_taxonomy_latest'"
        ).fetchone())

    def test_missing_taxonomy_version_unique_constraint_fails_closed(self):
        create_legacy_table(self.connection, unique=False)
        insert_taxonomy(self.connection, 1, approved_taxonomy())
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteCompetencyTaxonomyRepository(self.connection)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_non_autoincrement_sequence_schema_fails_closed(self):
        create_legacy_table(self.connection, autoincrement=False)
        insert_taxonomy(self.connection, 1, approved_taxonomy())
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteCompetencyTaxonomyRepository(self.connection)

    def test_malformed_taxonomy_json_fails_closed_without_rewriting(self):
        create_legacy_table(self.connection)
        insert_taxonomy(self.connection, 1, approved_taxonomy(), raw="{broken")
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteCompetencyTaxonomyRepository(self.connection)
        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_d09_competency_taxonomies"
            ).fetchone()[0],
            "{broken",
        )

    def test_relational_taxonomy_identity_mismatch_fails_closed(self):
        create_legacy_table(self.connection)
        record = approved_taxonomy()
        bad = json.loads(SQLiteCompetencyTaxonomyRepository._serialize(record))
        bad["version"] = "9.9.9"
        for definition in bad["definitions"]:
            definition["taxonomy_version"] = "9.9.9"
        for alias in bad["aliases"]:
            alias["taxonomy_version"] = "9.9.9"
        insert_taxonomy(self.connection, 1, record, raw=json.dumps(bad))
        self.connection.commit()
        with self.assertRaisesRegex(SchemaMigrationVerificationError, "relational identity"):
            SQLiteCompetencyTaxonomyRepository(self.connection)

    def test_invalid_nested_alias_target_fails_closed(self):
        create_legacy_table(self.connection)
        record = approved_taxonomy()
        bad = json.loads(SQLiteCompetencyTaxonomyRepository._serialize(record))
        bad["aliases"][0]["canonical_competency_id"] = "missing.competency"
        insert_taxonomy(self.connection, 1, record, raw=json.dumps(bad))
        self.connection.commit()
        with self.assertRaisesRegex(SchemaMigrationVerificationError, "nested domain"):
            SQLiteCompetencyTaxonomyRepository(self.connection)

    def test_schema_drift_is_detected(self):
        SQLiteCompetencyTaxonomyRepository(self.connection)
        self.connection.execute(
            "ALTER TABLE group_d09_competency_taxonomies ADD COLUMN unexpected TEXT"
        )
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteCompetencyTaxonomyRepository(self.connection)

    def test_existing_migration_verifies_inside_caller_owned_transaction(self):
        SQLiteCompetencyTaxonomyRepository(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        SQLiteCompetencyTaxonomyRepository(self.connection)
        self.assertTrue(self.connection.in_transaction)
        self.connection.rollback()

    def test_first_adoption_inside_caller_transaction_is_rejected_without_mutation(self):
        create_legacy_table(self.connection)
        insert_taxonomy(self.connection, 1, approved_taxonomy())
        self.connection.commit()
        self.connection.execute("BEGIN")
        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteCompetencyTaxonomyRepository(self.connection)
        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()


if __name__ == "__main__":
    unittest.main()
