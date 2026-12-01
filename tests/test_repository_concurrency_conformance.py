"""Shared optimistic-concurrency and idempotency conformance probes.

The probes preserve each repository's declared identity and key scope. They do
not impose one global idempotency-key dimension across domain repositories.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
import sqlite3
import tempfile
from threading import Barrier
import unittest

from group_foundation.models import Scope
from group_operating_systems.finance.budgeting import BudgetLine, BudgetPlan
from group_operating_systems.finance.budget_repository import (
    BudgetConflict,
    SQLiteBudgetRepository,
)
from group_operating_systems.tasks import TaskRecord
from group_operating_systems.tasks.sqlite_repository import (
    SQLiteTaskRepository,
    TaskConcurrencyConflict,
    TaskScopeChangeRejected,
)
from tests.test_tia_trade_requests import sample_request
from tia.requests.sqlite_repository import (
    SQLiteTradeRequestRepository,
    TradeRequestConcurrencyConflict,
)


class RepositoryConcurrencyConformanceTests(unittest.TestCase):
    def _assert_single_compare_and_set_winner(
        self, *, repository_factory, initial_record, record_id, update_record, conflict_type,
        assert_winner,
    ):
        with tempfile.TemporaryDirectory() as directory:
            path = directory + "/repository.sqlite"
            initializer = sqlite3.connect(path)
            repository_factory(initializer).create(initial_record)
            initializer.commit()
            initializer.close()

            barrier = Barrier(2)

            def write(label):
                connection = sqlite3.connect(path, timeout=10)
                try:
                    connection.execute("PRAGMA busy_timeout=10000")
                    repository = repository_factory(connection)
                    snapshot = repository.get(record_id)
                    updated = update_record(snapshot, label)
                    barrier.wait(timeout=5)
                    try:
                        repository.save(updated, expected_version=snapshot.version)
                        connection.commit()
                        return ("saved", label)
                    except conflict_type:
                        connection.rollback()
                        return ("conflict", label)
                finally:
                    connection.close()

            with ThreadPoolExecutor(max_workers=2) as executor:
                first = executor.submit(write, "writer-a")
                second = executor.submit(write, "writer-b")
                outcomes = (first.result(timeout=15), second.result(timeout=15))

            self.assertEqual(sorted(outcome[0] for outcome in outcomes), ["conflict", "saved"])
            winner = next(label for result, label in outcomes if result == "saved")

            verification = sqlite3.connect(path)
            try:
                repository = repository_factory(verification)
                current = repository.get(record_id)
                self.assertEqual(current.version, 2)
                assert_winner(current, winner)
            finally:
                verification.close()

    def test_group_task_repository_has_single_winner_for_concurrent_expected_version(self):
        scope = Scope("GRP-CAS", company_id="COMP-CAS", business_id="BUS-CAS")
        task = TaskRecord(
            task_id="TASK-CAS-001",
            scope=scope,
            title="Concurrency probe",
            description="initial",
            created_by="EMP-OWNER",
        )
        self._assert_single_compare_and_set_winner(
            repository_factory=SQLiteTaskRepository,
            initial_record=task,
            record_id=task.task_id,
            update_record=lambda current, label: replace(
                current, version=current.version + 1, description=f"updated-{label}",
            ),
            conflict_type=TaskConcurrencyConflict,
            assert_winner=lambda current, winner: self.assertEqual(
                current.description, f"updated-{winner}",
            ),
        )

    def test_tia_trade_request_repository_has_single_winner_for_concurrent_expected_version(self):
        request = sample_request(request_id="REQ-CAS-001")
        self._assert_single_compare_and_set_winner(
            repository_factory=SQLiteTradeRequestRepository,
            initial_record=request,
            record_id=request.request_id,
            update_record=lambda current, label: replace(
                current, version=current.version + 1, title=f"updated-{label}",
            ),
            conflict_type=TradeRequestConcurrencyConflict,
            assert_winner=lambda current, winner: self.assertEqual(
                current.title, f"updated-{winner}",
            ),
        )

    def test_group_budget_repository_has_single_winner_for_concurrent_expected_version(self):
        scope = Scope("GRP-CAS", company_id="COMP-CAS", business_id="BUS-CAS")
        plan = BudgetPlan(
            "BUD-CAS-001", scope, "2026-12-01", "2026-12-31", "USD",
            (
                BudgetLine("BL-CAS-001", "hosting", "CC-TECH", Decimal("100"), Decimal("10")),
                BudgetLine("BL-CAS-002", "professional_services", "CC-OPS", Decimal("200"), Decimal("0")),
            ),
            "EMP-OWNER", "2026-12-01T00:00:00Z", "BUD-CAS-IDEM-001",
        )
        self._assert_single_compare_and_set_winner(
            repository_factory=SQLiteBudgetRepository,
            initial_record=plan,
            record_id=plan.budget_id,
            update_record=lambda current, label: replace(
                current,
                version=current.version + 1,
                lines=(
                    BudgetLine(
                        "BL-CAS-001", "hosting", "CC-TECH",
                        Decimal("150") if label == "writer-a" else Decimal("175"),
                        Decimal("10"),
                    ),
                    current.lines[1],
                ),
            ),
            conflict_type=BudgetConflict,
            assert_winner=lambda current, winner: self.assertEqual(
                current.lines[0].budget_amount,
                Decimal("150") if winner == "writer-a" else Decimal("175"),
            ),
        )

    def test_group_task_scope_and_creator_are_immutable(self):
        scope = Scope("GRP-CAS", company_id="COMP-CAS", business_id="BUS-CAS")
        task = TaskRecord(
            task_id="TASK-SCOPE-001", scope=scope,
            title="Immutable scope", created_by="EMP-OWNER",
        )
        connection = sqlite3.connect(":memory:")
        try:
            repository = SQLiteTaskRepository(connection)
            repository.create(task)
            connection.commit()
            with self.assertRaises(TaskScopeChangeRejected):
                repository.save(
                    replace(
                        task, version=2,
                        scope=Scope("GRP-CAS", company_id="COMP-CAS", business_id="BUS-OTHER"),
                    ),
                    expected_version=1,
                )
            with self.assertRaises(TaskScopeChangeRejected):
                repository.save(
                    replace(task, version=2, created_by="EMP-OTHER"),
                    expected_version=1,
                )
            self.assertEqual(repository.get(task.task_id), task)
        finally:
            connection.close()

    def test_tia_request_scope_and_creator_are_immutable(self):
        request = sample_request(request_id="REQ-SCOPE-001")
        connection = sqlite3.connect(":memory:")
        try:
            repository = SQLiteTradeRequestRepository(connection)
            repository.create(request)
            connection.commit()
            with self.assertRaises(ValueError):
                repository.save(
                    replace(
                        request, version=2,
                        scope=Scope("GRP-001", business_id="BUS-OTHER"),
                    ),
                    expected_version=1,
                )
            with self.assertRaises(ValueError):
                repository.save(
                    replace(request, version=2, created_by="EMP-OTHER"),
                    expected_version=1,
                )
            self.assertEqual(repository.get(request.request_id), request)
        finally:
            connection.close()

    def test_budget_idempotency_replay_and_global_key_conflict_are_explicit(self):
        scope = Scope("GRP-CAS", company_id="COMP-CAS", business_id="BUS-CAS")
        plan = BudgetPlan(
            "BUD-IDEM-001", scope, "2026-12-01", "2026-12-31", "USD",
            (BudgetLine("BL-IDEM-001", "hosting", "CC-TECH", Decimal("100"), Decimal("10")),),
            "EMP-OWNER", "2026-12-01T00:00:00Z", "GLOBAL-BUDGET-IDEM-001",
        )
        connection = sqlite3.connect(":memory:")
        try:
            repository = SQLiteBudgetRepository(connection)
            self.assertEqual(repository.create(plan), plan)
            self.assertEqual(repository.create(plan), plan)
            changed = replace(
                plan,
                lines=(BudgetLine(
                    "BL-IDEM-001", "hosting", "CC-TECH", Decimal("125"), Decimal("10"),
                ),),
            )
            with self.assertRaises(BudgetConflict):
                repository.create(changed)
            other_scope = Scope("GRP-CAS", company_id="COMP-CAS", business_id="BUS-OTHER")
            other = replace(
                plan, budget_id="BUD-IDEM-OTHER", scope=other_scope,
            )
            with self.assertRaises(BudgetConflict):
                repository.create(other)
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
