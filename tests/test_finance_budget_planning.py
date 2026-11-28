"""Batch acceptance cases for D06 budget planning and variance."""
import sqlite3
import unittest
from dataclasses import replace
from decimal import Decimal
from group_foundation.models import Scope
from group_operating_systems.finance.budgeting import (
    BudgetLine, BudgetPlan, BudgetStatus, build_budget_snapshot,
)
from group_operating_systems.finance.budget_repository import SQLiteBudgetRepository
from group_operating_systems.finance.models import (
    FinanceControlRecord, FinanceRecordType, FinanceStatus,
)


class BudgetPlanningAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.repo=SQLiteBudgetRepository(self.db)
        self.scope=Scope("GRP-001",company_id="CO-001",business_id="BUS-001")
        self.plan=BudgetPlan("BUD-001",self.scope,"2026-11-01","2026-11-30","USD",
            (BudgetLine("BL-001","hosting","CC-TECH",Decimal("100"),Decimal("10")),
             BudgetLine("BL-002","professional_services","CC-OPS",Decimal("200"),Decimal("0"))),
            "EMP-003","2026-11-01T00:00:00Z","BUD-IDEM-001")

    def tearDown(self): self.db.close()

    def test_budget_roundtrip_and_scope_filter(self):
        self.repo.create(self.plan)
        self.assertEqual(self.repo.get("BUD-001"),self.plan)
        other=Scope("GRP-001",company_id="CO-001",business_id="BUS-002")
        self.assertEqual(self.repo.list_for_scope(other),())

    def test_budget_rejects_duplicate_category_cost_center(self):
        with self.assertRaisesRegex(ValueError,"must be unique"):
            BudgetPlan("BUD-BAD",self.scope,"2026-11-01","2026-11-30","USD",
                (BudgetLine("1","hosting","CC-TECH",Decimal("10")),
                 BudgetLine("2","hosting","CC-TECH",Decimal("20"))),
                "EMP-003","2026-11-01T00:00:00Z","IDEM-BAD")

    def test_approved_budget_is_immutable(self):
        self.repo.create(self.plan)
        approved=BudgetPlan(self.plan.budget_id,self.scope,self.plan.period_start,self.plan.period_end,
            self.plan.currency,self.plan.lines,self.plan.created_by,self.plan.created_at,
            self.plan.idempotency_key,BudgetStatus.APPROVED,"APR-BUD-001",2)
        self.repo.save(approved,expected_version=1)
        changed=BudgetPlan(self.plan.budget_id,self.scope,self.plan.period_start,self.plan.period_end,
            self.plan.currency,self.plan.lines,self.plan.created_by,self.plan.created_at,
            self.plan.idempotency_key,BudgetStatus.APPROVED,"APR-BUD-001",3)
        from group_operating_systems.finance.budget_repository import BudgetConflict
        with self.assertRaises(BudgetConflict):
            self.repo.save(changed,expected_version=2)

    def test_variance_separates_actual_committed_and_remaining_forecast(self):
        records=(
            FinanceControlRecord("COST-001",self.scope,FinanceRecordType.COST_RECORD,
                "Hosting invoice",Decimal("30"),"USD","EMP-003","hosting",
                FinanceStatus.RECORDED,created_at="2026-11-15T00:00:00Z",cost_center_ref="CC-TECH"),
            FinanceControlRecord("COM-001",self.scope,FinanceRecordType.COMMITMENT_REQUEST,
                "Hosting renewal",Decimal("20"),"USD","EMP-003","hosting",
                FinanceStatus.APPROVED,created_at="2026-11-16T00:00:00Z",cost_center_ref="CC-TECH"),
        )
        approved=replace(self.plan,status=BudgetStatus.APPROVED,approval_ref='APR-BUD-001',version=2)
        snapshot=build_budget_snapshot(approved,records)
        hosting=snapshot.lines[0]
        self.assertEqual(hosting.actual,Decimal("30"))
        self.assertEqual(hosting.committed,Decimal("20"))
        self.assertEqual(hosting.projected_total,Decimal("60"))
        self.assertEqual(hosting.variance_to_budget,Decimal("40"))
        self.assertEqual(snapshot.total_budgeted,Decimal("300"))


if __name__=="__main__":
    unittest.main()
