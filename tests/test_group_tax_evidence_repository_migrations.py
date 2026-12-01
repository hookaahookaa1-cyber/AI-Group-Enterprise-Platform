import sqlite3
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from group_foundation.models import Scope
from group_operating_systems.finance.tax import TaxRuleEvidence, TaxRuleStatus
from group_operating_systems.finance.tax_repository import (
    SQLiteTaxEvidenceRepository,
    TaxEvidenceNotFound,
)


def make_tax_evidence(rule_id="TAX-MIGRATION-001"):
    return TaxRuleEvidence(
        rule_id=rule_id,
        scope=Scope("GROUP-TAX", company_id="COMP-TAX", business_id="BUS-TAX"),
        jurisdiction_code="EG",
        legal_entity_ref="LEGAL-ENTITY-001",
        tax_registration_ref="TAX-REG-001",
        activity_code="commercial_trading",
        tax_type="VAT",
        tax_period="2026",
        rule_reference="Official provision 1",
        parameters=(("rate_reference", "source-only-unpopulated"),),
        official_source_ref="https://official.example.invalid/tax/rule-1",
        source_publisher="Official tax authority",
        source_published_at="2026-01-01",
        source_retrieved_at="2026-11-28T10:00:00Z",
        effective_from="2026-01-01",
        effective_to=None,
        created_by="EMP-TAX-PREPARER",
        created_at="2026-11-28T10:00:00Z",
    )


def create_legacy_table(connection, *, include_business_id=True):
    business_column = "business_id TEXT," if include_business_id else ""
    connection.execute(
        f"""
        CREATE TABLE group_tax_rule_evidence (
            rule_id TEXT PRIMARY KEY,
            group_id TEXT NOT NULL,
            company_id TEXT,
            {business_column}
            jurisdiction_code TEXT NOT NULL,
            legal_entity_ref TEXT NOT NULL,
            tax_period TEXT NOT NULL,
            version INTEGER NOT NULL,
            record_json TEXT NOT NULL
        )
        """
    )


class SQLiteTaxEvidenceRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_repeat_construction_and_round_trip(self):
        first = SQLiteTaxEvidenceRepository(self.connection)
        second = SQLiteTaxEvidenceRepository(self.connection)
        record = make_tax_evidence()
        first.create(record)
        self.assertEqual(second.get(record.rule_id), record)
        self.assertEqual(
            self.connection.execute(
                "SELECT version FROM ai_group_schema_migrations "
                "WHERE component='group_operating_systems.tax_rule_evidence'"
            ).fetchall(),
            [(1,)],
        )

    def test_matching_legacy_table_is_adopted_without_rewriting_evidence(self):
        create_legacy_table(self.connection)
        record = make_tax_evidence()
        raw = SQLiteTaxEvidenceRepository._serialize(record)
        self.connection.execute(
            """
            INSERT INTO group_tax_rule_evidence
                (rule_id, group_id, company_id, business_id, jurisdiction_code,
                 legal_entity_ref, tax_period, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.rule_id, record.scope.group_id, record.scope.company_id,
                record.scope.business_id, record.jurisdiction_code, record.legal_entity_ref,
                record.tax_period, record.version, raw,
            ),
        )
        self.connection.commit()

        repository = SQLiteTaxEvidenceRepository(self.connection)

        self.assertEqual(repository.get(record.rule_id), record)
        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_tax_rule_evidence WHERE rule_id=?",
                (record.rule_id,),
            ).fetchone()[0],
            raw,
        )

    def test_mismatched_legacy_columns_fail_closed_without_rewriting(self):
        create_legacy_table(self.connection, include_business_id=False)
        self.connection.execute(
            """
            INSERT INTO group_tax_rule_evidence
                (rule_id, group_id, company_id, jurisdiction_code, legal_entity_ref,
                 tax_period, version, record_json)
            VALUES ('LEGACY', 'g', NULL, 'EG', 'ENTITY', '2026', 1, '{}')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteTaxEvidenceRepository(self.connection)

        columns = {
            row[1] for row in self.connection.execute(
                "PRAGMA table_info(group_tax_rule_evidence)"
            ).fetchall()
        }
        self.assertNotIn("business_id", columns)
        self.assertEqual(
            self.connection.execute("SELECT record_json FROM group_tax_rule_evidence").fetchone()[0],
            "{}",
        )

    def test_malformed_json_fails_closed_without_rewriting_existing_evidence(self):
        create_legacy_table(self.connection)
        self.connection.execute(
            """
            INSERT INTO group_tax_rule_evidence
                (rule_id, group_id, company_id, business_id, jurisdiction_code,
                 legal_entity_ref, tax_period, version, record_json)
            VALUES ('BROKEN', 'g', NULL, NULL, 'EG', 'ENTITY', '2026', 1, '{broken')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteTaxEvidenceRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_tax_rule_evidence WHERE rule_id='BROKEN'"
            ).fetchone()[0],
            "{broken",
        )

    def test_relational_scope_or_tax_identity_mismatch_fails_closed(self):
        create_legacy_table(self.connection)
        record = make_tax_evidence()
        self.connection.execute(
            """
            INSERT INTO group_tax_rule_evidence
                (rule_id, group_id, company_id, business_id, jurisdiction_code,
                 legal_entity_ref, tax_period, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.rule_id, "GROUP-OTHER", record.scope.company_id,
                record.scope.business_id, record.jurisdiction_code, record.legal_entity_ref,
                record.tax_period, record.version, SQLiteTaxEvidenceRepository._serialize(record),
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteTaxEvidenceRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT group_id FROM group_tax_rule_evidence WHERE rule_id=?",
                (record.rule_id,),
            ).fetchone()[0],
            "GROUP-OTHER",
        )

    def test_schema_drift_after_adoption_is_detected(self):
        SQLiteTaxEvidenceRepository(self.connection)
        self.connection.execute("ALTER TABLE group_tax_rule_evidence ADD COLUMN unexpected TEXT")
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteTaxEvidenceRepository(self.connection)

    def test_constructor_verifies_only_inside_caller_owned_transaction(self):
        repository = SQLiteTaxEvidenceRepository(self.connection)
        record = make_tax_evidence()
        self.connection.commit()
        self.connection.execute("BEGIN")
        repository.create(record)

        verified = SQLiteTaxEvidenceRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(verified.get(record.rule_id), record)
        self.connection.rollback()
        with self.assertRaises(TaxEvidenceNotFound):
            repository.get(record.rule_id)

    def test_first_time_adoption_is_rejected_inside_caller_transaction_without_mutation(self):
        create_legacy_table(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute(
            """
            INSERT INTO group_tax_rule_evidence
                (rule_id, group_id, company_id, business_id, jurisdiction_code,
                 legal_entity_ref, tax_period, version, record_json)
            VALUES ('LEGACY', 'g', NULL, NULL, 'EG', 'ENTITY', '2026', 1, '{}')
            """
        )

        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteTaxEvidenceRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()

    def test_review_and_owner_activation_status_survive_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tax-evidence.sqlite"
            first = sqlite3.connect(path)
            repository = SQLiteTaxEvidenceRepository(first)
            record = make_tax_evidence()
            repository.create(record)
            reviewed = replace(
                record, status=TaxRuleStatus.REVIEWED, reviewed_by="EMP-TAX-REVIEWER",
                reviewed_at="2026-11-29T10:00:00Z", version=2,
            )
            repository.save(reviewed, expected_version=1)
            active = replace(
                reviewed, status=TaxRuleStatus.ACTIVE, approval_ref="APR-OWNER-TAX-001",
                version=3,
            )
            repository.save(active, expected_version=2)
            first.commit()
            first.close()

            second = sqlite3.connect(path)
            reopened = SQLiteTaxEvidenceRepository(second)
            restored = reopened.get(record.rule_id)
            self.assertEqual(restored, active)
            self.assertEqual(restored.approval_ref, "APR-OWNER-TAX-001")
            second.close()


if __name__ == "__main__":
    unittest.main()
