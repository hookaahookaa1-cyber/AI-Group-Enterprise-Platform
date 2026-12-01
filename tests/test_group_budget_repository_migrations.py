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
from group_operating_systems.finance.budgeting import BudgetLine, BudgetPlan, BudgetStatus
from group_operating_systems.finance.budget_repository import (
    BudgetNotFound,
    SQLiteBudgetRepository,
)


def make_budget(budget_id="BUDGET-MIGRATION-001", key="idem:budget-migration-001"):
    return BudgetPlan(
        budget_id=budget_id,
        scope=Scope("GROUP-BUDGET", company_id="COMP-BUDGET", business_id="BUS-BUDGET"),
        period_start="2026-11-01",
        period_end="2026-11-30",
        currency="USD",
        lines=(
            BudgetLine(
                "LINE-001", "hosting", "CC-TECH",
                Decimal("100.000000000000000001"),
                Decimal("12.500000000000000001"),
            ),
            BudgetLine("LINE-002", "operations", "CC-OPS", Decimal("250"), Decimal("0")),
        ),
        created_by="EMP-BUDGET-PREPARER",
        created_at="2026-11-01T00:00:00Z",
        idempotency_key=key,
    )


def create_legacy_table(connection, *, unique_idempotency=True, include_business_id=True):
    business_column = "business_id TEXT," if include_business_id else ""
    key_column = "idempotency_key TEXT NOT NULL UNIQUE," if unique_idempotency else "idempotency_key TEXT NOT NULL,"
    connection.execute(
        f"""
        CREATE TABLE group_budget_plans (
            budget_id TEXT PRIMARY KEY,
            group_id TEXT NOT NULL,
            company_id TEXT,
            {business_column}
            {key_column}
            version INTEGER NOT NULL,
            budget_json TEXT NOT NULL
        )
        """
    )


class SQLiteBudgetRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_repeat_construction_idempotency_and_decimal_round_trip(self):
        first = SQLiteBudgetRepository(self.connection)
        second = SQLiteBudgetRepository(self.connection)
        budget = make_budget()
        first.create(budget)
        self.assertEqual(second.get(budget.budget_id), budget)
        self.assertEqual(
            second.create(budget),
            budget,
        )
        self.assertEqual(
            second.list_for_scope(budget.scope),
            (budget,),
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT version FROM ai_group_schema_migrations "
                "WHERE component='group_operating_systems.budget_plans'"
            ).fetchall(),
            [(1,)],
        )

    def test_matching_legacy_table_is_adopted_without_rewriting_budget_json(self):
        create_legacy_table(self.connection)
        budget = make_budget()
        raw = SQLiteBudgetRepository._serialize(budget)
        self.connection.execute(
            """
            INSERT INTO group_budget_plans
                (budget_id, group_id, company_id, business_id, idempotency_key, version, budget_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                budget.budget_id, budget.scope.group_id, budget.scope.company_id,
                budget.scope.business_id, budget.idempotency_key, budget.version, raw,
            ),
        )
        self.connection.commit()

        repository = SQLiteBudgetRepository(self.connection)

        self.assertEqual(repository.get(budget.budget_id), budget)
        self.assertEqual(
            self.connection.execute(
                "SELECT budget_json FROM group_budget_plans WHERE budget_id=?",
                (budget.budget_id,),
            ).fetchone()[0],
            raw,
        )

    def test_legacy_table_without_unique_idempotency_constraint_fails_closed(self):
        create_legacy_table(self.connection, unique_idempotency=False)
        budget = make_budget()
        self.connection.execute(
            """
            INSERT INTO group_budget_plans
                (budget_id, group_id, company_id, business_id, idempotency_key, version, budget_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                budget.budget_id, budget.scope.group_id, budget.scope.company_id,
                budget.scope.business_id, budget.idempotency_key, budget.version,
                SQLiteBudgetRepository._serialize(budget),
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteBudgetRepository(self.connection)

        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM group_budget_plans").fetchone()[0],
            1,
        )
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_mismatched_legacy_columns_fail_closed_without_rewriting(self):
        create_legacy_table(self.connection, include_business_id=False)
        self.connection.execute(
            """
            INSERT INTO group_budget_plans
                (budget_id, group_id, company_id, idempotency_key, version, budget_json)
            VALUES ('LEGACY', 'g', NULL, 'idem:legacy', 1, '{}')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteBudgetRepository(self.connection)

        columns = {
            row[1] for row in self.connection.execute("PRAGMA table_info(group_budget_plans)").fetchall()
        }
        self.assertNotIn("business_id", columns)
        self.assertEqual(
            self.connection.execute("SELECT budget_json FROM group_budget_plans").fetchone()[0],
            "{}",
        )

    def test_malformed_json_fails_closed_without_rewriting_existing_budget(self):
        create_legacy_table(self.connection)
        self.connection.execute(
            """
            INSERT INTO group_budget_plans
                (budget_id, group_id, company_id, business_id, idempotency_key, version, budget_json)
            VALUES ('BROKEN', 'g', NULL, NULL, 'idem:broken', 1, '{broken')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteBudgetRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT budget_json FROM group_budget_plans WHERE budget_id='BROKEN'"
            ).fetchone()[0],
            "{broken",
        )

    def test_relational_scope_or_idempotency_mismatch_fails_closed(self):
        create_legacy_table(self.connection)
        budget = make_budget()
        self.connection.execute(
            """
            INSERT INTO group_budget_plans
                (budget_id, group_id, company_id, business_id, idempotency_key, version, budget_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                budget.budget_id, "GROUP-OTHER", budget.scope.company_id,
                budget.scope.business_id, budget.idempotency_key, budget.version,
                SQLiteBudgetRepository._serialize(budget),
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteBudgetRepository(self.connection)

        self.assertEqual(
            self.connection.execute("SELECT group_id FROM group_budget_plans").fetchone()[0],
            "GROUP-OTHER",
        )

    def test_schema_drift_after_adoption_is_detected(self):
        SQLiteBudgetRepository(self.connection)
        self.connection.execute("ALTER TABLE group_budget_plans ADD COLUMN unexpected TEXT")
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteBudgetRepository(self.connection)

    def test_constructor_verifies_only_inside_caller_owned_finance_transaction(self):
        repository = SQLiteBudgetRepository(self.connection)
        budget = make_budget()
        self.connection.commit()
        self.connection.execute("BEGIN")
        repository.create(budget)

        verified = SQLiteBudgetRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(verified.get(budget.budget_id), budget)
        self.connection.rollback()
        with self.assertRaises(BudgetNotFound):
            repository.get(budget.budget_id)

    def test_first_time_adoption_is_rejected_inside_caller_transaction_without_mutation(self):
        create_legacy_table(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.connection.execute(
            """
            INSERT INTO group_budget_plans
                (budget_id, group_id, company_id, business_id, idempotency_key, version, budget_json)
            VALUES ('LEGACY', 'g', NULL, NULL, 'idem:legacy', 1, '{}')
            """
        )

        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteBudgetRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()

    def test_submission_and_approval_versions_and_decimal_precision_survive_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "budget-plans.sqlite"
            first = sqlite3.connect(path)
            repository = SQLiteBudgetRepository(first)
            budget = make_budget()
            repository.create(budget)
            pending = replace(
                budget,
                status=BudgetStatus.PENDING_APPROVAL,
                approval_ref="APR-BUDGET-001",
                version=2,
            )
            repository.save(pending, expected_version=1)
            approved = replace(pending, status=BudgetStatus.APPROVED, version=3)
            repository.save(approved, expected_version=2)
            first.commit()
            first.close()

            second = sqlite3.connect(path)
            reopened = SQLiteBudgetRepository(second)
            restored = reopened.get(budget.budget_id)
            self.assertEqual(restored, approved)
            self.assertEqual(restored.lines[0].budget_amount, Decimal("100.000000000000000001"))
            self.assertEqual(restored.lines[0].remaining_forecast, Decimal("12.500000000000000001"))
            second.close()


if __name__ == "__main__":
    unittest.main()
