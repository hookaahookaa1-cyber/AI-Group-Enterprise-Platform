import json
import sqlite3
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from group_foundation.models import Scope
from group_operating_systems.tasks import TaskExecutionEnvelope, TaskRecord
from group_operating_systems.tasks.sqlite_execution_contracts import (
    SQLiteTaskExecutionContractRepository,
    TaskExecutionContractAlreadyExists,
    TaskExecutionContractNotFound,
    TaskExecutionContractVersionUnsupported,
    TaskExecutionIdempotencyConflict,
)
from group_operating_systems.tasks.sqlite_repository import SQLiteTaskRepository, TaskNotFound


def envelope(scope=None):
    return TaskExecutionEnvelope(
        task_id="TASK-DB-001",
        task_type="market_research",
        task_type_version="1.0.0",
        scope=scope or Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001"),
        requester_ref="principal:owner",
        accountable_owner_ref="EMP-002",
        objective="Produce an evidence-backed market overview",
        priority="normal",
        input_contract_ref="MarketResearch.Input@1.0.0",
        inputs={"market": "Egypt", "filters": ["industrial", "B2B"]},
        required_competencies=("market_analysis", "source_verification"),
        required_capabilities=("market_research", "source_verification"),
        required_permission_refs=("research.read",),
        allowed_tool_refs=("research.search@1.0.0",),
        workflow_ref="market-research-playbook@1.0.0",
        output_contract_ref="MarketResearch.Output@1.0.0",
        acceptance_criteria=("Cite primary sources", "Separate facts from estimates"),
        idempotency_key="idem:TASK-DB-001",
        correlation_id="corr:TASK-DB-001",
        created_at="2026-11-28T10:00:00+02:00",
        updated_at="2026-11-28T10:00:00+02:00",
        evidence_refs=("evidence://source/1",),
        dependencies=("TASK-PREV-001",),
        output={"summary": {"count": 3}},
    )


class SQLiteTaskExecutionContractRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.task = TaskRecord(
            task_id="TASK-DB-001",
            scope=self.scope,
            title="Market research",
            created_by="EMP-005",
        )
        self.task_repository = SQLiteTaskRepository(self.connection)
        self.contracts = SQLiteTaskExecutionContractRepository(self.connection, self.task_repository)

    def tearDown(self):
        self.connection.close()

    def test_attach_and_read_round_trip_nested_contract(self):
        self.task_repository.create(self.task)
        original = envelope()
        self.contracts.attach(original)
        restored = self.contracts.get("TASK-DB-001")
        self.assertEqual(restored, original)
        self.assertEqual(restored.inputs["filters"], ("industrial", "B2B"))
        self.assertEqual(restored.output["summary"]["count"], 3)

    def test_attach_requires_existing_task(self):
        with self.assertRaises(TaskNotFound):
            self.contracts.attach(envelope())

    def test_attach_requires_exact_matching_scope(self):
        self.task_repository.create(self.task)
        with self.assertRaisesRegex(ValueError, "scope must match"):
            self.contracts.attach(envelope(Scope("GROUP-OTHER")))

    def test_only_one_immutable_contract_can_be_attached(self):
        self.task_repository.create(self.task)
        self.contracts.attach(envelope())
        with self.assertRaises(TaskExecutionContractAlreadyExists):
            self.contracts.attach(envelope())

    def test_missing_contract_is_distinct_from_missing_task(self):
        with self.assertRaises(TaskExecutionContractNotFound):
            self.contracts.get("TASK-DB-001")

    def test_contract_survives_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "task-contracts.sqlite"
            first = sqlite3.connect(db_path)
            first_tasks = SQLiteTaskRepository(first)
            first_contracts = SQLiteTaskExecutionContractRepository(first, first_tasks)
            first_tasks.create(self.task)
            first_contracts.attach(envelope())
            first.commit()
            first.close()

            second = sqlite3.connect(db_path)
            second_tasks = SQLiteTaskRepository(second)
            second_contracts = SQLiteTaskExecutionContractRepository(second, second_tasks)
            self.assertEqual(second_contracts.get("TASK-DB-001"), envelope())
            second.close()

    def test_idempotency_key_cannot_be_reused_for_another_task(self):
        self.task_repository.create(self.task)
        first = envelope()
        self.contracts.attach(first)
        second_task = TaskRecord(
            task_id="TASK-DB-002",
            scope=self.scope,
            title="Second market research",
            created_by="EMP-005",
        )
        self.task_repository.create(second_task)
        second = replace(first, task_id="TASK-DB-002")
        with self.assertRaises(TaskExecutionIdempotencyConflict):
            self.contracts.attach(second)

    def test_additive_migration_adds_and_backfills_idempotency_column(self):
        legacy_connection = sqlite3.connect(":memory:")
        legacy_tasks = SQLiteTaskRepository(legacy_connection)
        legacy_connection.execute(
            "CREATE TABLE group_task_execution_contracts "
            "(task_id TEXT PRIMARY KEY, schema_version INTEGER NOT NULL, contract_json TEXT NOT NULL)"
        )
        legacy_record = json.loads(self.contracts._serialize(envelope()))
        legacy_connection.execute(
            "INSERT INTO group_task_execution_contracts (task_id, schema_version, contract_json) "
            "VALUES (?, 1, ?)",
            ("TASK-DB-001", json.dumps(legacy_record)),
        )
        legacy_contracts = SQLiteTaskExecutionContractRepository(legacy_connection, legacy_tasks)
        columns = {
            row[1] for row in legacy_connection.execute(
                "PRAGMA table_info(group_task_execution_contracts)"
            ).fetchall()
        }
        self.assertIn("idempotency_key", columns)
        migrated_key = legacy_connection.execute(
            "SELECT idempotency_key FROM group_task_execution_contracts WHERE task_id = ?",
            ("TASK-DB-001",),
        ).fetchone()[0]
        self.assertEqual(migrated_key, "idem:TASK-DB-001")

        second_task = TaskRecord(
            task_id="TASK-DB-002",
            scope=self.scope,
            title="Duplicate idempotency",
            created_by="EMP-005",
        )
        legacy_tasks.create(second_task)
        with self.assertRaises(TaskExecutionIdempotencyConflict):
            legacy_contracts.attach(replace(envelope(), task_id="TASK-DB-002"))
        legacy_connection.close()

    def test_schema_v1_contracts_without_competencies_remain_readable(self):
        self.task_repository.create(self.task)
        legacy = json.loads(self.contracts._serialize(envelope()))
        legacy.pop("required_competencies", None)
        self.connection.execute(
            "INSERT INTO group_task_execution_contracts "
            "(task_id, schema_version, idempotency_key, contract_json) VALUES (?, 1, ?, ?)",
            ("TASK-DB-001", "idem:TASK-DB-001", json.dumps(legacy)),
        )
        restored = self.contracts.get("TASK-DB-001")
        self.assertEqual(restored.required_competencies, ())

    def test_unsupported_schema_version_fails_closed(self):
        self.task_repository.create(self.task)
        self.contracts.attach(envelope())
        self.connection.execute(
            "UPDATE group_task_execution_contracts SET schema_version = 99 WHERE task_id = ?",
            ("TASK-DB-001",),
        )
        with self.assertRaises(TaskExecutionContractVersionUnsupported):
            self.contracts.get("TASK-DB-001")


if __name__ == "__main__":
    unittest.main()
