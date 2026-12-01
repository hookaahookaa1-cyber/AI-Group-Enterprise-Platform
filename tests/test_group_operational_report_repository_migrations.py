import sqlite3
import tempfile
import unittest
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from group_foundation.models import Scope
from group_operating_systems.reports import (
    OperationalReport,
    ReportLifecyclePolicy,
    ReportStatus,
    ReportType,
    ReportNotFound,
    SQLiteOperationalReportRepository,
)


def make_report(report_id="REPORT-MIGRATION-001"):
    return OperationalReport(
        report_id=report_id,
        scope=Scope("GROUP-REPORT", company_id="COMP-REPORT", business_id="BUS-REPORT"),
        report_type=ReportType.PERFORMANCE,
        title="Supplier verification performance",
        period_start="2026-11-01T00:00:00Z",
        period_end="2026-12-01T00:00:00Z",
        prepared_by="EMP-ANALYST",
        generated_at="2026-11-27T09:00:00Z",
        summary="Three tasks completed during the reporting period.",
        findings=("Three tasks completed",),
        recommendations=("Continue evidence sampling",),
        source_refs=("TASK-001", "TASK-002"),
        quality_notes=("No missing due dates",),
    )


def create_legacy_table(connection, *, include_business_id=True):
    business_column = "business_id TEXT NULL," if include_business_id else ""
    connection.execute(
        f"""
        CREATE TABLE group_operational_reports (
            report_id TEXT PRIMARY KEY,
            group_id TEXT NOT NULL,
            company_id TEXT NULL,
            {business_column}
            report_type TEXT NOT NULL,
            period_end TEXT NOT NULL,
            status TEXT NOT NULL,
            version INTEGER NOT NULL,
            record_json TEXT NOT NULL
        )
        """
    )


class SQLiteOperationalReportRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_repeat_construction_and_round_trip(self):
        first = SQLiteOperationalReportRepository(self.connection)
        second = SQLiteOperationalReportRepository(self.connection)
        report = make_report()
        first.create(report)
        self.assertEqual(second.get(report.report_id), report)
        self.assertEqual(
            self.connection.execute(
                "SELECT version FROM ai_group_schema_migrations "
                "WHERE component='group_operating_systems.operational_reports'"
            ).fetchall(),
            [(1,)],
        )

    def test_matching_legacy_table_is_adopted_without_rewriting_report(self):
        create_legacy_table(self.connection)
        report = make_report()
        raw = SQLiteOperationalReportRepository._serialize(report)
        self.connection.execute(
            """
            INSERT INTO group_operational_reports
                (report_id, group_id, company_id, business_id, report_type, period_end, status, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report.report_id, report.scope.group_id, report.scope.company_id,
                report.scope.business_id, report.report_type.value, report.period_end,
                report.status.value, report.version, raw,
            ),
        )
        self.connection.commit()

        repository = SQLiteOperationalReportRepository(self.connection)

        self.assertEqual(repository.get(report.report_id), report)
        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_operational_reports WHERE report_id=?",
                (report.report_id,),
            ).fetchone()[0],
            raw,
        )

    def test_mismatched_legacy_columns_fail_closed_without_rewriting(self):
        create_legacy_table(self.connection, include_business_id=False)
        self.connection.execute(
            """
            INSERT INTO group_operational_reports
                (report_id, group_id, company_id, report_type, period_end, status, version, record_json)
            VALUES ('LEGACY', 'g', NULL, 'performance', '2026-12-01T00:00:00Z', 'draft', 1, '{}')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteOperationalReportRepository(self.connection)

        columns = {
            row[1] for row in self.connection.execute(
                "PRAGMA table_info(group_operational_reports)"
            ).fetchall()
        }
        self.assertNotIn("business_id", columns)
        self.assertEqual(
            self.connection.execute("SELECT record_json FROM group_operational_reports").fetchone()[0],
            "{}",
        )

    def test_malformed_json_fails_closed_without_rewriting_existing_report(self):
        create_legacy_table(self.connection)
        self.connection.execute(
            """
            INSERT INTO group_operational_reports
                (report_id, group_id, company_id, business_id, report_type, period_end, status, version, record_json)
            VALUES ('BROKEN', 'g', NULL, NULL, 'performance', '2026-12-01T00:00:00Z', 'draft', 1, '{broken')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteOperationalReportRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_operational_reports WHERE report_id='BROKEN'"
            ).fetchone()[0],
            "{broken",
        )

    def test_relational_scope_or_identity_mismatch_fails_closed(self):
        create_legacy_table(self.connection)
        report = make_report()
        raw = SQLiteOperationalReportRepository._serialize(report)
        self.connection.execute(
            """
            INSERT INTO group_operational_reports
                (report_id, group_id, company_id, business_id, report_type, period_end, status, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report.report_id, "GROUP-OTHER", report.scope.company_id,
                report.scope.business_id, report.report_type.value, report.period_end,
                report.status.value, report.version, raw,
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteOperationalReportRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT group_id FROM group_operational_reports WHERE report_id=?",
                (report.report_id,),
            ).fetchone()[0],
            "GROUP-OTHER",
        )

    def test_schema_drift_after_adoption_is_detected(self):
        SQLiteOperationalReportRepository(self.connection)
        self.connection.execute("ALTER TABLE group_operational_reports ADD COLUMN unexpected TEXT")
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteOperationalReportRepository(self.connection)

    def test_constructor_verifies_only_inside_caller_owned_transaction(self):
        repository = SQLiteOperationalReportRepository(self.connection)
        report = make_report()
        self.connection.commit()
        self.connection.execute("BEGIN")
        repository.create(report)

        verified = SQLiteOperationalReportRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(verified.get(report.report_id), report)
        self.connection.rollback()
        with self.assertRaises(ReportNotFound):
            repository.get(report.report_id)

    def test_first_time_adoption_is_rejected_inside_caller_transaction_without_mutation(self):
        create_legacy_table(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute(
            """
            INSERT INTO group_operational_reports
                (report_id, group_id, company_id, business_id, report_type, period_end, status, version, record_json)
            VALUES ('LEGACY', 'g', NULL, NULL, 'performance', '2026-12-01T00:00:00Z', 'draft', 1, '{}')
            """
        )

        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteOperationalReportRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()

    def test_review_and_archive_history_survive_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "operational-reports.sqlite"
            first = sqlite3.connect(path)
            repository = SQLiteOperationalReportRepository(first)
            report = make_report()
            repository.create(report)
            reviewed = ReportLifecyclePolicy.review(
                report, reviewer_id="EMP-OWNER", occurred_at="2026-11-28T09:00:00Z",
            )
            repository.save(reviewed, expected_version=1)
            archived = ReportLifecyclePolicy.archive(
                reviewed, actor_id="EMP-OWNER", occurred_at="2026-12-01T09:00:00Z",
                reason="Reporting period closed",
            )
            repository.save(archived, expected_version=2)
            first.commit()
            first.close()

            second = sqlite3.connect(path)
            reopened = SQLiteOperationalReportRepository(second)
            restored = reopened.get(report.report_id)
            self.assertEqual(restored, archived)
            self.assertEqual(len(restored.history), 2)
            second.close()


if __name__ == "__main__":
    unittest.main()
