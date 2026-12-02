import sqlite3
import tempfile
import unittest
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationPreconditionError,
    SchemaMigrationTransactionError,
    SQLiteSchemaMigrationRunner,
)
from group_foundation.application import FoundationApplication
from group_foundation.evidence_record_schema_migrations import (
    _evidence_record_migrations,
    prepare_evidence_record_schema,
)
from group_foundation.models import EvidenceRecord, EvidenceStatus
from group_foundation.sqlite_repository import SQLiteRegistryRepository


CREATE_EMPLOYEES = "CREATE TABLE employees(employee_id TEXT PRIMARY KEY)"
CREATE_LEGACY = """
CREATE TABLE evidence_records (
    evidence_id TEXT PRIMARY KEY,
    evidence_ref TEXT NOT NULL UNIQUE,
    resource_type TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    filename TEXT NOT NULL,
    declared_media_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL CHECK(size_bytes > 0),
    sha256 TEXT NOT NULL,
    storage_key TEXT NOT NULL UNIQUE,
    uploaded_by TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    verified_at TEXT,
    verification_note TEXT NOT NULL,
    FOREIGN KEY(uploaded_by) REFERENCES employees(employee_id)
)
"""


class EvidenceRecordSchemaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.runner = SQLiteSchemaMigrationRunner(self.db)
        self.db.execute(CREATE_EMPLOYEES)
        self.db.execute("INSERT INTO employees VALUES ('EMP-1')")
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def _history(self):
        exists = self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone()
        if exists is None:
            return ()
        return tuple(self.db.execute(
            "SELECT component, version, name FROM ai_group_schema_migrations "
            "WHERE component='group_foundation.evidence_records'"
        ).fetchall())

    def _create_legacy(self):
        self.db.execute(CREATE_LEGACY)

    def _insert_record(
        self,
        *,
        evidence_id=None,
        evidence_ref="opaque-legacy-ref",
        resource_type="custom-resource",
        resource_id="unregistered-resource",
        filename="legacy.bin",
        media_type="application/octet-stream",
        size_bytes=4,
        sha256="legacy-digest-without-format-check",
        storage_key="legacy/object-key",
        uploaded_by="EMP-1",
        status="stored_unverified",
        created_at="2026-12-02T00:00:00+00:00",
        verified_at=None,
        verification_note="",
    ):
        self.db.execute(
            "INSERT INTO evidence_records VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                evidence_id, evidence_ref, resource_type, resource_id, filename,
                media_type, size_bytes, sha256, storage_key, uploaded_by, status,
                created_at, verified_at, verification_note,
            ),
        )

    def test_fresh_database_creates_exact_metadata_table_and_history(self):
        prepare_evidence_record_schema(self.db)

        self.assertEqual(len(self._history()), 1)
        self.assertEqual(
            [row[1] for row in self.db.execute("PRAGMA table_info(evidence_records)")],
            [
                "evidence_id", "evidence_ref", "resource_type", "resource_id",
                "filename", "declared_media_type", "size_bytes", "sha256",
                "storage_key", "uploaded_by", "status", "created_at",
                "verified_at", "verification_note",
            ],
        )
        self.assertEqual(len(self.db.execute("PRAGMA index_list(evidence_records)").fetchall()), 3)
        self.assertEqual(len(self.db.execute("PRAGMA foreign_key_list(evidence_records)").fetchall()), 1)

    def test_exact_populated_legacy_metadata_is_adopted_without_rewriting(self):
        self._create_legacy()
        self._insert_record(
            evidence_id=None,
            evidence_ref="legacy-ref",
            verified_at=None,
            status="integrity_verified",
        )
        before = self.db.execute("SELECT * FROM evidence_records ORDER BY rowid").fetchall()
        self.db.commit()

        prepare_evidence_record_schema(self.db)

        after = self.db.execute("SELECT * FROM evidence_records ORDER BY rowid").fetchall()
        self.assertEqual(after, before)
        self.assertEqual(len(self._history()), 1)

    def test_all_status_values_are_accepted_and_invalid_status_fails(self):
        for status in ("stored_unverified", "integrity_verified", "integrity_failed"):
            with self.subTest(status=status):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS evidence_records")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self._create_legacy()
                self._insert_record(status=status)
                self.db.commit()
                prepare_evidence_record_schema(self.db)

        self.db.rollback()
        self.db.execute("DROP TABLE IF EXISTS evidence_records")
        self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
        self._create_legacy()
        self._insert_record(status="unknown")
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_evidence_record_schema(self.db)
        self.assertEqual(self._history(), ())

    def test_positive_size_and_integer_storage_are_required(self):
        for value in ("not-an-integer", 2.5, sqlite3.Binary(b"2")):
            with self.subTest(value=value):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS evidence_records")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self._create_legacy()
                self._insert_record(size_bytes=value)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_evidence_record_schema(self.db)
                self.assertEqual(self._history(), ())

        self.db.rollback()
        self.db.execute("DROP TABLE IF EXISTS evidence_records")
        self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
        self._create_legacy()
        self.db.execute("PRAGMA ignore_check_constraints=ON")
        self._insert_record(size_bytes=0)
        self.db.commit()
        self.db.execute("PRAGMA ignore_check_constraints=OFF")
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_evidence_record_schema(self.db)
        self.assertEqual(self._history(), ())

    def test_wrong_text_storage_class_fails_but_digest_and_resource_are_not_reinterpreted(self):
        self._create_legacy()
        self._insert_record(sha256="not-a-validated-digest", resource_type="unknown-kind")
        self.db.commit()
        prepare_evidence_record_schema(self.db)
        self.assertEqual(len(self._history()), 1)

        self.db.rollback()
        self.db.execute("DROP TABLE IF EXISTS evidence_records")
        self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
        self._create_legacy()
        self._insert_record()
        self.db.execute("UPDATE evidence_records SET filename=CAST('blob' AS BLOB)")
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_evidence_record_schema(self.db)
        self.assertEqual(self._history(), ())

    def test_unique_evidence_ref_and_storage_key_contracts_are_enforced(self):
        self._create_legacy()
        self._insert_record(evidence_ref="same-ref", storage_key="key-1")
        with self.assertRaises(sqlite3.IntegrityError):
            self._insert_record(evidence_ref="same-ref", storage_key="key-2")
        with self.assertRaises(sqlite3.IntegrityError):
            self._insert_record(evidence_ref="different-ref", storage_key="key-1")
        self.db.rollback()

        prepare_evidence_record_schema(self.db)
        indexes = self.db.execute("PRAGMA index_list(evidence_records)").fetchall()
        self.assertEqual(
            sorted((row[2], row[3], row[4]) for row in indexes),
            [(1, "pk", 0), (1, "u", 0), (1, "u", 0)],
        )

    def test_fk_orphan_uploader_fails_but_resource_and_evidence_ref_are_not_fks(self):
        self._create_legacy()
        self._insert_record(
            evidence_ref="opaque-ref",
            resource_type="not-registered",
            resource_id="not-present",
            uploaded_by="EMP-1",
        )
        self.db.commit()
        prepare_evidence_record_schema(self.db)

        self.db.rollback()
        self.db.execute("DROP TABLE IF EXISTS evidence_records")
        self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
        self._create_legacy()
        self._insert_record(uploaded_by="EMP-MISSING")
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_evidence_record_schema(self.db)
        self.assertEqual(self._history(), ())

    def test_schema_drift_in_unique_check_fk_and_columns_fails_closed(self):
        variants = (
            """
            CREATE TABLE evidence_records (
                evidence_id TEXT PRIMARY KEY, evidence_ref TEXT NOT NULL,
                resource_type TEXT NOT NULL, resource_id TEXT NOT NULL,
                filename TEXT NOT NULL, declared_media_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL CHECK(size_bytes > 0), sha256 TEXT NOT NULL,
                storage_key TEXT NOT NULL UNIQUE, uploaded_by TEXT NOT NULL,
                status TEXT NOT NULL, created_at TEXT NOT NULL, verified_at TEXT,
                verification_note TEXT NOT NULL,
                FOREIGN KEY(uploaded_by) REFERENCES employees(employee_id)
            )
            """,
            """
            CREATE TABLE evidence_records (
                evidence_id TEXT PRIMARY KEY, evidence_ref TEXT NOT NULL UNIQUE,
                resource_type TEXT NOT NULL, resource_id TEXT NOT NULL,
                filename TEXT NOT NULL, declared_media_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL, sha256 TEXT NOT NULL,
                storage_key TEXT NOT NULL UNIQUE, uploaded_by TEXT NOT NULL,
                status TEXT NOT NULL, created_at TEXT NOT NULL, verified_at TEXT,
                verification_note TEXT NOT NULL,
                FOREIGN KEY(uploaded_by) REFERENCES employees(employee_id)
            )
            """,
            """
            CREATE TABLE evidence_records (
                evidence_id TEXT PRIMARY KEY, evidence_ref TEXT NOT NULL UNIQUE,
                resource_type TEXT NOT NULL, resource_id TEXT NOT NULL,
                filename TEXT NOT NULL, declared_media_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL CHECK(size_bytes > 0), sha256 TEXT NOT NULL,
                storage_key TEXT NOT NULL UNIQUE, uploaded_by TEXT NOT NULL,
                status TEXT NOT NULL, created_at TEXT NOT NULL, verified_at TEXT,
                verification_note TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE evidence_records (
                evidence_id TEXT PRIMARY KEY, evidence_ref TEXT NOT NULL UNIQUE,
                resource_type TEXT NOT NULL, resource_id TEXT NOT NULL,
                filename TEXT NOT NULL, declared_media_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL CHECK(size_bytes > 0), sha256 TEXT NOT NULL,
                storage_key TEXT NOT NULL UNIQUE, uploaded_by TEXT NOT NULL,
                status TEXT NOT NULL, created_at TEXT NOT NULL, verified_at TEXT,
                verification_note TEXT NOT NULL, extra TEXT,
                FOREIGN KEY(uploaded_by) REFERENCES employees(employee_id)
            )
            """,
        )
        for ddl in variants:
            with self.subTest(ddl=ddl):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS evidence_records")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self.db.execute(ddl)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_evidence_record_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_extra_index_or_trigger_fails_closed(self):
        for ddl in (
            "CREATE INDEX evidence_status_idx ON evidence_records(status)",
            "CREATE TRIGGER evidence_guard BEFORE INSERT ON evidence_records BEGIN SELECT 1; END",
        ):
            with self.subTest(ddl=ddl):
                self.db.rollback()
                self.db.execute("DROP TABLE IF EXISTS evidence_records")
                self.db.execute("DROP TABLE IF EXISTS ai_group_schema_migrations")
                self._create_legacy()
                self.db.execute(ddl)
                self.db.commit()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    prepare_evidence_record_schema(self.db)
                self.assertEqual(self._history(), ())

    def test_missing_employee_parent_fails_before_table_creation(self):
        self.db.execute("DROP TABLE employees")
        self.db.commit()
        with self.assertRaises(SchemaMigrationPreconditionError):
            prepare_evidence_record_schema(self.db)
        self.assertEqual(self._history(), ())
        self.assertIsNone(self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='evidence_records'"
        ).fetchone())

    def test_repository_reopen_preserves_metadata_without_reading_content_store(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite3"
            repository = SQLiteRegistryRepository(path)
            app = FoundationApplication(repository)
            app.create_group("G-1", "Group")
            app.create_company("C-1", "G-1", "Company")
            app.create_business("B-1", "G-1", "C-1", "Business")
            app.create_employee("EMP-1", "Uploader")
            repository.connection.execute(
                """
                INSERT INTO evidence_records (
                    evidence_id, evidence_ref, resource_type, resource_id, filename,
                    declared_media_type, size_bytes, sha256, storage_key, uploaded_by,
                    status, created_at, verified_at, verification_note
                ) VALUES (NULL, 'opaque-ref', 'unknown-resource', 'missing-resource',
                          'legacy.bin', 'application/octet-stream', 4,
                          'legacy-digest', 'legacy/object', 'EMP-1',
                          'stored_unverified', '2026-12-02T00:00:00+00:00', NULL, '')
                """
            )
            repository.close()

            reopened = SQLiteRegistryRepository(path)
            try:
                record = reopened.evidence_records[None]
                self.assertEqual(record.evidence_ref, "opaque-ref")
                self.assertEqual(record.resource_type, "unknown-resource")
                self.assertEqual(record.sha256, "legacy-digest")
                self.assertEqual(record.status, EvidenceStatus.STORED_UNVERIFIED)
                self.assertIsNone(record.verified_at)
            finally:
                reopened.close()

    def test_apply_rejects_caller_transaction_without_invoking_preflight(self):
        called = []
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        with self.assertRaises(SchemaMigrationTransactionError):
            self.runner.apply(
                "group_foundation.evidence_records",
                _evidence_record_migrations(),
                preflight=lambda connection: called.append(True),
            )
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(called, [])
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)

    def test_verify_inside_caller_transaction_is_read_only_and_preserves_ownership(self):
        prepare_evidence_record_schema(self.db)
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        prepare_evidence_record_schema(self.db)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            self.db.execute("SELECT value FROM caller_state").fetchone()[0],
            "caller-owned",
        )
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)

    def test_verify_before_apply_inside_caller_transaction_fails_without_ownership_change(self):
        self.db.execute("CREATE TABLE caller_state(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_state VALUES ('caller-owned')")
        with self.assertRaises(SchemaMigrationNotApplied):
            prepare_evidence_record_schema(self.db)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            self.db.execute("SELECT value FROM caller_state").fetchone()[0],
            "caller-owned",
        )
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
