import sqlite3
import tempfile
import unittest
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from group_foundation.models import Scope
from group_operating_systems.knowledge import (
    KnowledgeClassification,
    KnowledgeLifecyclePolicy,
    KnowledgeNotFound,
    KnowledgeRecord,
    KnowledgeStatus,
    SQLiteKnowledgeRepository,
)


def make_knowledge(record_id="KNOWLEDGE-MIGRATION-001"):
    return KnowledgeRecord(
        record_id=record_id,
        scope=Scope("GROUP-KNOWLEDGE", company_id="COMP-KNOWLEDGE", business_id="BUS-KNOWLEDGE"),
        title="Supplier verification procedure",
        category="operating_procedure",
        owner_id="EMP-KNOWLEDGE-OWNER",
        summary="Metadata and references for an evidence-backed procedure.",
        source_refs=("source://procedure/official",),
        evidence_refs=("evidence://procedure/reviewed",),
        tags=("supplier", "verification"),
        created_at="2026-11-28T09:00:00Z",
        classification=KnowledgeClassification.CONFIDENTIAL,
        audience_refs=("EMP-READER",),
        document_refs=("object://scanned/procedure-001",),
        retention_until="2028-11-28",
    )


def create_legacy_table(connection, *, include_business_id=True):
    business_column = "business_id TEXT NULL," if include_business_id else ""
    connection.execute(
        f"""
        CREATE TABLE group_knowledge_records (
            record_id TEXT PRIMARY KEY,
            group_id TEXT NOT NULL,
            company_id TEXT NULL,
            {business_column}
            category TEXT NOT NULL,
            status TEXT NOT NULL,
            version INTEGER NOT NULL,
            record_json TEXT NOT NULL
        )
        """
    )


class SQLiteKnowledgeRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_repeat_construction_and_metadata_round_trip(self):
        first = SQLiteKnowledgeRepository(self.connection)
        second = SQLiteKnowledgeRepository(self.connection)
        record = make_knowledge()
        first.create(record)
        restored = second.get(record.record_id)
        self.assertEqual(restored, record)
        self.assertEqual(restored.document_refs, ("object://scanned/procedure-001",))
        self.assertEqual(
            self.connection.execute(
                "SELECT version FROM ai_group_schema_migrations "
                "WHERE component='group_operating_systems.knowledge'"
            ).fetchall(),
            [(1,)],
        )

    def test_matching_legacy_table_is_adopted_without_rewriting_metadata(self):
        create_legacy_table(self.connection)
        record = make_knowledge()
        raw = SQLiteKnowledgeRepository._serialize(record)
        self.connection.execute(
            """
            INSERT INTO group_knowledge_records
                (record_id, group_id, company_id, business_id, category, status, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.record_id, record.scope.group_id, record.scope.company_id,
                record.scope.business_id, record.category, record.status.value,
                record.version, raw,
            ),
        )
        self.connection.commit()

        repository = SQLiteKnowledgeRepository(self.connection)

        self.assertEqual(repository.get(record.record_id), record)
        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_knowledge_records WHERE record_id=?",
                (record.record_id,),
            ).fetchone()[0],
            raw,
        )

    def test_mismatched_legacy_columns_fail_closed_without_rewriting(self):
        create_legacy_table(self.connection, include_business_id=False)
        self.connection.execute(
            """
            INSERT INTO group_knowledge_records
                (record_id, group_id, company_id, category, status, version, record_json)
            VALUES ('LEGACY', 'g', NULL, 'reference', 'draft', 1, '{}')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteKnowledgeRepository(self.connection)

        columns = {
            row[1] for row in self.connection.execute(
                "PRAGMA table_info(group_knowledge_records)"
            ).fetchall()
        }
        self.assertNotIn("business_id", columns)
        self.assertEqual(
            self.connection.execute("SELECT record_json FROM group_knowledge_records").fetchone()[0],
            "{}",
        )

    def test_malformed_json_fails_closed_without_rewriting_existing_metadata(self):
        create_legacy_table(self.connection)
        self.connection.execute(
            """
            INSERT INTO group_knowledge_records
                (record_id, group_id, company_id, business_id, category, status, version, record_json)
            VALUES ('BROKEN', 'g', NULL, NULL, 'reference', 'draft', 1, '{broken')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteKnowledgeRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_knowledge_records WHERE record_id='BROKEN'"
            ).fetchone()[0],
            "{broken",
        )

    def test_relational_scope_or_identity_mismatch_fails_closed(self):
        create_legacy_table(self.connection)
        record = make_knowledge()
        raw = SQLiteKnowledgeRepository._serialize(record)
        self.connection.execute(
            """
            INSERT INTO group_knowledge_records
                (record_id, group_id, company_id, business_id, category, status, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.record_id, "GROUP-OTHER", record.scope.company_id,
                record.scope.business_id, record.category, record.status.value,
                record.version, raw,
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteKnowledgeRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT group_id FROM group_knowledge_records WHERE record_id=?",
                (record.record_id,),
            ).fetchone()[0],
            "GROUP-OTHER",
        )

    def test_schema_drift_after_adoption_is_detected(self):
        SQLiteKnowledgeRepository(self.connection)
        self.connection.execute("ALTER TABLE group_knowledge_records ADD COLUMN unexpected TEXT")
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteKnowledgeRepository(self.connection)

    def test_constructor_verifies_only_inside_caller_owned_transaction(self):
        repository = SQLiteKnowledgeRepository(self.connection)
        record = make_knowledge()
        self.connection.commit()
        self.connection.execute("BEGIN")
        repository.create(record)

        verified = SQLiteKnowledgeRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(verified.get(record.record_id), record)
        self.connection.rollback()
        with self.assertRaises(KnowledgeNotFound):
            repository.get(record.record_id)

    def test_first_time_adoption_is_rejected_inside_caller_transaction_without_mutation(self):
        create_legacy_table(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute(
            """
            INSERT INTO group_knowledge_records
                (record_id, group_id, company_id, business_id, category, status, version, record_json)
            VALUES ('LEGACY', 'g', NULL, NULL, 'reference', 'draft', 1, '{}')
            """
        )

        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteKnowledgeRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()

    def test_review_supersede_and_archive_history_survive_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "knowledge.sqlite"
            first = sqlite3.connect(path)
            repository = SQLiteKnowledgeRepository(first)
            record = make_knowledge()
            repository.create(record)
            reviewed = KnowledgeLifecyclePolicy.review(
                record, reviewer_id="EMP-KNOWLEDGE-REVIEWER",
                occurred_at="2026-11-28T10:00:00Z",
            )
            repository.save(reviewed, expected_version=1)
            superseded = KnowledgeLifecyclePolicy.supersede(
                reviewed, actor_id="EMP-KNOWLEDGE-OWNER",
                occurred_at="2026-11-29T10:00:00Z",
                replacement_record_id="KNOWLEDGE-REPLACEMENT",
                reason="Procedure revised",
            )
            repository.save(superseded, expected_version=2)
            archived = KnowledgeLifecyclePolicy.archive(
                superseded, actor_id="EMP-KNOWLEDGE-OWNER",
                occurred_at="2026-11-30T10:00:00Z",
                reason="Retention completed",
            )
            repository.save(archived, expected_version=3)
            first.commit()
            first.close()

            second = sqlite3.connect(path)
            reopened = SQLiteKnowledgeRepository(second)
            restored = reopened.get(record.record_id)
            self.assertEqual(restored, archived)
            self.assertEqual(len(restored.history), 3)
            self.assertEqual(restored.document_refs, ("object://scanned/procedure-001",))
            second.close()


if __name__ == "__main__":
    unittest.main()
