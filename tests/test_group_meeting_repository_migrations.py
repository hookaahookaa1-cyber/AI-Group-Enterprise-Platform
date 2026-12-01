import sqlite3
import tempfile
import unittest
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from group_foundation.models import Scope
from group_operating_systems.meetings import (
    MeetingLifecyclePolicy,
    MeetingNotFound,
    MeetingRecord,
    MeetingStatus,
    SQLiteMeetingRepository,
)


def make_meeting(meeting_id="MEETING-MIGRATION-001"):
    return MeetingRecord(
        meeting_id=meeting_id,
        scope=Scope("GROUP-MEETING", company_id="COMP-MEETING", business_id="BUS-MEETING"),
        title="Supplier verification review",
        organizer_id="EMP-ORGANIZER",
        scheduled_at="2026-11-28T10:00:00+00:00",
        participants=("EMP-ORGANIZER", "EMP-REVIEWER"),
        agenda=("Review evidence", "Confirm next actions"),
    )


def create_legacy_table(connection, *, include_business_id=True):
    business_column = "business_id TEXT NULL," if include_business_id else ""
    connection.execute(
        f"""
        CREATE TABLE group_meeting_records (
            meeting_id TEXT PRIMARY KEY,
            group_id TEXT NOT NULL,
            company_id TEXT NULL,
            {business_column}
            scheduled_at TEXT NOT NULL,
            status TEXT NOT NULL,
            version INTEGER NOT NULL,
            record_json TEXT NOT NULL
        )
        """
    )


class SQLiteMeetingRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_repeat_construction_and_round_trip(self):
        first = SQLiteMeetingRepository(self.connection)
        second = SQLiteMeetingRepository(self.connection)
        meeting = make_meeting()
        first.create(meeting)
        self.assertEqual(second.get(meeting.meeting_id), meeting)
        self.assertEqual(
            self.connection.execute(
                "SELECT version FROM ai_group_schema_migrations "
                "WHERE component='group_operating_systems.meetings'"
            ).fetchall(),
            [(1,)],
        )

    def test_matching_legacy_table_is_adopted_without_rewriting_record(self):
        create_legacy_table(self.connection)
        meeting = make_meeting()
        raw = SQLiteMeetingRepository._serialize(meeting)
        self.connection.execute(
            """
            INSERT INTO group_meeting_records
                (meeting_id, group_id, company_id, business_id, scheduled_at, status, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                meeting.meeting_id, meeting.scope.group_id, meeting.scope.company_id,
                meeting.scope.business_id, meeting.scheduled_at, meeting.status.value,
                meeting.version, raw,
            ),
        )
        self.connection.commit()

        repository = SQLiteMeetingRepository(self.connection)

        self.assertEqual(repository.get(meeting.meeting_id), meeting)
        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_meeting_records WHERE meeting_id=?",
                (meeting.meeting_id,),
            ).fetchone()[0],
            raw,
        )

    def test_mismatched_legacy_columns_fail_closed_without_rewriting(self):
        create_legacy_table(self.connection, include_business_id=False)
        self.connection.execute(
            """
            INSERT INTO group_meeting_records
                (meeting_id, group_id, company_id, scheduled_at, status, version, record_json)
            VALUES ('LEGACY', 'GROUP-LEGACY', NULL, '2026-11-28T10:00:00Z', 'scheduled', 1, '{}')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteMeetingRepository(self.connection)

        columns = {
            row[1] for row in self.connection.execute(
                "PRAGMA table_info(group_meeting_records)"
            ).fetchall()
        }
        self.assertNotIn("business_id", columns)
        self.assertEqual(
            self.connection.execute("SELECT record_json FROM group_meeting_records").fetchone()[0],
            "{}",
        )

    def test_malformed_json_fails_closed_without_rewriting_existing_row(self):
        create_legacy_table(self.connection)
        self.connection.execute(
            """
            INSERT INTO group_meeting_records
                (meeting_id, group_id, company_id, business_id, scheduled_at, status, version, record_json)
            VALUES ('BROKEN', 'g', NULL, NULL, '2026-11-28T10:00:00Z', 'scheduled', 1, '{broken')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteMeetingRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_meeting_records WHERE meeting_id='BROKEN'"
            ).fetchone()[0],
            "{broken",
        )

    def test_relational_scope_or_identity_mismatch_fails_closed(self):
        create_legacy_table(self.connection)
        meeting = make_meeting()
        raw = SQLiteMeetingRepository._serialize(meeting)
        self.connection.execute(
            """
            INSERT INTO group_meeting_records
                (meeting_id, group_id, company_id, business_id, scheduled_at, status, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                meeting.meeting_id, "GROUP-OTHER", meeting.scope.company_id,
                meeting.scope.business_id, meeting.scheduled_at, meeting.status.value,
                meeting.version, raw,
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteMeetingRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT group_id FROM group_meeting_records WHERE meeting_id=?",
                (meeting.meeting_id,),
            ).fetchone()[0],
            "GROUP-OTHER",
        )

    def test_schema_drift_after_adoption_is_detected(self):
        SQLiteMeetingRepository(self.connection)
        self.connection.execute("ALTER TABLE group_meeting_records ADD COLUMN unexpected TEXT")
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteMeetingRepository(self.connection)

    def test_constructor_verifies_only_inside_caller_owned_transaction(self):
        repository = SQLiteMeetingRepository(self.connection)
        meeting = make_meeting()
        self.connection.commit()
        self.connection.execute("BEGIN")
        repository.create(meeting)

        verified = SQLiteMeetingRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(verified.get(meeting.meeting_id), meeting)
        self.connection.rollback()
        with self.assertRaises(MeetingNotFound):
            repository.get(meeting.meeting_id)

    def test_first_time_adoption_is_rejected_inside_caller_transaction_without_mutation(self):
        create_legacy_table(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute(
            """
            INSERT INTO group_meeting_records
                (meeting_id, group_id, company_id, business_id, scheduled_at, status, version, record_json)
            VALUES ('LEGACY', 'g', NULL, NULL, '2026-11-28T10:00:00Z', 'scheduled', 1, '{}')
            """
        )

        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteMeetingRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()

    def test_meeting_transition_history_survives_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "meetings.sqlite"
            first = sqlite3.connect(path)
            repository = SQLiteMeetingRepository(first)
            meeting = make_meeting()
            repository.create(meeting)
            started = MeetingLifecyclePolicy.start(
                meeting, actor_id="EMP-ORGANIZER", occurred_at="2026-11-28T10:05:00+00:00",
            )
            repository.save(started, expected_version=1)
            completed = MeetingLifecyclePolicy.complete(
                started,
                actor_id="EMP-ORGANIZER",
                occurred_at="2026-11-28T11:00:00+00:00",
                minutes="Evidence reviewed and next steps confirmed.",
                task_refs=("TASK-001",),
                decision_refs=("DECISION-001",),
            )
            repository.save(completed, expected_version=2)
            first.commit()
            first.close()

            second = sqlite3.connect(path)
            reopened = SQLiteMeetingRepository(second)
            restored = reopened.get(meeting.meeting_id)
            self.assertEqual(restored, completed)
            self.assertEqual(len(restored.history), 2)
            second.close()


if __name__ == "__main__":
    unittest.main()
