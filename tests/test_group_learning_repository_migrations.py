import sqlite3
import tempfile
import unittest
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from group_foundation.models import Scope
from group_operating_systems.knowledge import (
    LearningAssessment,
    LearningAssignment,
    LearningAssignmentStatus,
    LearningModule,
    LearningPath,
    LearningRecordConflict,
    LearningRecordNotFound,
    LearningResult,
    LearnerType,
    LearningStatus,
    SQLiteLearningRepository,
)


SCOPE = Scope("GROUP-LEARNING")


def learning_records():
    module = LearningModule(
        "MODULE-MIGRATION", SCOPE, "Evidence handling", "Learn source and evidence verification",
        ("KNOW-001",), ("evidence_assessment",), 90, "EMP-DESIGNER", "2026-11-28T09:00:00Z",
    )
    assessment = LearningAssessment(
        "ASSESSMENT-MIGRATION", module.module_id, SCOPE, "rubric://evidence-v1",
        "suite://evidence-v1", "1.0.0", Decimal("80"), 2,
        "assessor-policy://v1", "EMP-DESIGNER", "2026-11-28T09:10:00Z",
    )
    path = LearningPath(
        "PATH-MIGRATION", SCOPE, "Operations onboarding", "Evidence and task quality learning",
        ("ROLE-OPS",), (("evidence_assessment", "proficient"),),
        (module.module_id,), "EMP-DESIGNER", "2026-11-28T09:20:00Z",
    )
    assignment = LearningAssignment(
        "ASSIGNMENT-MIGRATION", "EMP-LEARNER", LearnerType.HUMAN, SCOPE,
        path.path_id, "EMP-MANAGER", "2026-12-15T00:00:00Z", "2026-11-28T09:30:00Z",
    )
    result = LearningResult(
        "RESULT-MIGRATION", assignment.assignment_id, module.module_id, assessment.assessment_id,
        assignment.learner_ref, SCOPE, "RUN-MIGRATION", Decimal("92.5"), True,
        ("evidence://evaluation/result-001",), "evaluation-runner-v1", "2026-11-28T10:00:00Z",
    )
    return {
        "module": module,
        "assessment": assessment,
        "path": path,
        "assignment": assignment,
        "result": result,
    }


def create_legacy_table(connection, *, composite_primary_key=True):
    primary_key = "PRIMARY KEY(record_type, record_id)" if composite_primary_key else "PRIMARY KEY(record_id)"
    connection.execute(
        f"""
        CREATE TABLE group_learning_records (
            record_type TEXT NOT NULL,
            record_id TEXT NOT NULL,
            group_id TEXT NOT NULL,
            learner_ref TEXT,
            status TEXT NOT NULL,
            version INTEGER NOT NULL,
            record_json TEXT NOT NULL,
            {primary_key}
        )
        """
    )


class SQLiteLearningRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_round_trips_all_five_record_types(self):
        records = learning_records()
        first = SQLiteLearningRepository(self.connection)
        second = SQLiteLearningRepository(self.connection)
        for record_type, record in records.items():
            first.create(record_type, record)
            self.assertEqual(second.get(record_type, getattr(record, second._KEYS[record_type])), record)

        self.assertEqual(
            self.repository.list_for_scope("module", SCOPE),
            (records["module"],),
        )
        self.assertEqual(
            self.repository.list_for_learner("EMP-LEARNER", SCOPE),
            (records["assignment"],),
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations "
                "WHERE component='group_operating_systems.learning' AND version=1"
            ).fetchone()[0],
            1,
        )

    def test_composite_key_allows_same_record_id_across_types_and_rejects_duplicate_pair(self):
        module = learning_records()["module"]
        assessment = replace(
            learning_records()["assessment"],
            assessment_id=module.module_id,
        )
        repository = SQLiteLearningRepository(self.connection)
        repository.create("module", module)
        repository.create("assessment", assessment)
        self.assertEqual(repository.get("assessment", module.module_id), assessment)
        with self.assertRaises(LearningRecordConflict):
            repository.create("module", module)

    def test_matching_legacy_table_with_all_record_types_is_adopted_without_rewriting(self):
        records = learning_records()
        create_legacy_table(self.connection)
        rows = []
        for record_type, record in records.items():
            record_id = getattr(record, SQLiteLearningRepository._KEYS[record_type])
            learner_ref = getattr(record, "learner_ref", None)
            status = getattr(record, "status", None)
            rows.append((
                record_type, record_id, record.scope.group_id, learner_ref,
                status.value if status is not None else "recorded",
                record.version, SQLiteLearningRepository._serialize(record),
            ))
        self.connection.executemany(
            "INSERT INTO group_learning_records VALUES (?, ?, ?, ?, ?, ?, ?)",
            rows,
        )
        self.connection.commit()

        adopted = SQLiteLearningRepository(self.connection)

        for record_type, record in records.items():
            record_id = getattr(record, adopted._KEYS[record_type])
            self.assertEqual(adopted.get(record_type, record_id), record)
        stored = self.connection.execute(
            "SELECT record_json FROM group_learning_records WHERE record_type='path'"
        ).fetchone()[0]
        self.assertEqual(stored, SQLiteLearningRepository._serialize(records["path"]))

    def test_wrong_composite_primary_key_fails_closed_without_rewriting_rows(self):
        create_legacy_table(self.connection, composite_primary_key=False)
        record = learning_records()["module"]
        self.connection.execute(
            "INSERT INTO group_learning_records VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                "module", record.module_id, record.scope.group_id, None,
                record.status.value, record.version, self.repository._serialize(record),
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteLearningRepository(self.connection)

        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM group_learning_records").fetchone()[0],
            1,
        )

    def test_malformed_json_fails_closed_without_rewriting_existing_row(self):
        create_legacy_table(self.connection)
        self.connection.execute(
            """
            INSERT INTO group_learning_records
                (record_type, record_id, group_id, learner_ref, status, version, record_json)
            VALUES ('module', 'BROKEN', 'GROUP-LEARNING', NULL, 'draft', 1, '{broken')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteLearningRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT record_json FROM group_learning_records WHERE record_id='BROKEN'"
            ).fetchone()[0],
            "{broken",
        )

    def test_record_type_key_group_scope_or_learner_identity_mismatch_fails_closed(self):
        create_legacy_table(self.connection)
        record = learning_records()["assignment"]
        self.connection.execute(
            """
            INSERT INTO group_learning_records
                (record_type, record_id, group_id, learner_ref, status, version, record_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "assignment", record.assignment_id, "GROUP-OTHER", record.learner_ref,
                record.status.value, record.version, self.repository._serialize(record),
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteLearningRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT group_id FROM group_learning_records WHERE record_id=?",
                (record.assignment_id,),
            ).fetchone()[0],
            "GROUP-OTHER",
        )

    def test_schema_drift_after_adoption_is_detected(self):
        SQLiteLearningRepository(self.connection)
        self.connection.execute("ALTER TABLE group_learning_records ADD COLUMN unexpected TEXT")
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteLearningRepository(self.connection)

    def test_constructor_verifies_only_inside_caller_owned_transaction(self):
        self.connection.commit()
        self.connection.execute("BEGIN")
        record = learning_records()["assignment"]
        repository = SQLiteLearningRepository(self.connection)
        repository.create("assignment", record)

        verified = SQLiteLearningRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(verified.get("assignment", record.assignment_id), record)
        self.connection.rollback()
        with self.assertRaises(LearningRecordNotFound):
            repository.get("assignment", record.assignment_id)

    def test_first_time_adoption_is_rejected_inside_caller_transaction_without_mutation(self):
        create_legacy_table(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute(
            """
            INSERT INTO group_learning_records
                (record_type, record_id, group_id, learner_ref, status, version, record_json)
            VALUES ('module', 'LEGACY', 'GROUP-LEARNING', NULL, 'draft', 1, '{}')
            """
        )

        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteLearningRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()

    def test_assignment_decimal_and_tuple_shapes_survive_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "learning.sqlite"
            first = sqlite3.connect(path)
            repository = SQLiteLearningRepository(first)
            records = learning_records()
            for record_type, record in records.items():
                repository.create(record_type, record)
            assignment = records["assignment"]
            started = replace(
                assignment,
                status=LearningAssignmentStatus.IN_PROGRESS,
                version=2,
            )
            repository.save("assignment", started, expected_version=1)
            first.commit()
            first.close()

            second = sqlite3.connect(path)
            reopened = SQLiteLearningRepository(second)
            self.assertEqual(reopened.get("assessment", records["assessment"].assessment_id), records["assessment"])
            self.assertEqual(reopened.get("path", records["path"].path_id), records["path"])
            self.assertEqual(reopened.get("assignment", assignment.assignment_id), started)
            self.assertEqual(reopened.get("result", records["result"].result_id), records["result"])
            second.close()


if __name__ == "__main__":
    unittest.main()
