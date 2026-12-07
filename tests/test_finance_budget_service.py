"""Prepared final-batch acceptance tests for the D06 budget application lifecycle."""
import sqlite3
import unittest
from decimal import Decimal
from dataclasses import replace
from group_operating_systems.jurisdiction import ActivityJurisdictionContext
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.finance.budgeting import BudgetLine, BudgetPlan, BudgetStatus
from group_operating_systems.finance.budget_repository import SQLiteBudgetRepository
from group_operating_systems.finance.budget_service import BudgetApplicationService, BudgetServiceError
from group_operating_systems.finance.sqlite_repository import SQLiteFinanceRepository


def _actor(employee, principal):
    return TrustedRequestContext(
        principal=TrustedPrincipal(principal_id=principal,employee_id=employee,
            issuer="https://synthetic.invalid",subject=principal),
        authenticated_at="2026-11-28T10:00:00+00:00",
        authentication_method="synthetic_test_fixture",expires_at=1795860000,
        session_id="session:"+employee)


class _Context:
    def verify(self,context): return context


class _Authorizer:
    def require_scope(self,employee,permission,scope):
        if not employee or not permission or not isinstance(scope,Scope): raise PermissionError("denied")


class _Approval:
    def __init__(self,approved=True): self.approved=approved
    def verify_approved_request(self,ref,*,task_id,scope): return self.approved and ref=="APR-BUD-001"


class _Audit:
    def __init__(self): self.events=[]
    def record_budget_event(self,**event): self.events.append(event)
    def record_budget_read(self,**event): self.events.append(event)


class BudgetApplicationAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GRP-001",company_id="CO-001",business_id="BUS-001")
        self.budgets=SQLiteBudgetRepository(self.db)
        self.finance=SQLiteFinanceRepository(self.db)
        self.audit=_Audit()
        self.service=BudgetApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),approval_verifier=_Approval(),
            budget_repository=self.budgets,finance_repository=self.finance,audit_sink=self.audit,
            transaction_context=lambda:self.db,
            permission_refs={"budget.create":"p.create","budget.submit":"p.submit",
                "budget.approve":"p.approve","budget.read":"p.read"},
            clock=lambda:"2026-11-28T10:00:00Z")
        self.plan=BudgetPlan("BUD-SVC-001",self.scope,"2026-11-01","2026-11-30","USD",
            (BudgetLine("BL-001","hosting","CC-TECH",Decimal("100")),),
            "EMP-PREPARER","2026-11-01T00:00:00Z","BUD-SVC-IDEM")

    def tearDown(self): self.db.close()

    def test_budget_requires_preparer_submission_and_independent_approval(self):
        draft=self.service.create_draft(_actor("EMP-PREPARER","p1"),self.plan,correlation_id="c1")
        pending=self.service.submit(_actor("EMP-PREPARER","p1"),draft.budget_id,
            approval_request_id="APR-BUD-001",expected_version=draft.version,correlation_id="c2")
        with self.assertRaises(BudgetServiceError):
            self.service.approve(_actor("EMP-PREPARER","p1"),draft.budget_id,
                approval_request_id="APR-BUD-001",expected_version=pending.version,correlation_id="c3")
        approved=self.service.approve(_actor("EMP-OWNER","p-owner"),draft.budget_id,
            approval_request_id="APR-BUD-001",expected_version=pending.version,correlation_id="c4")
        self.assertEqual(approved.status,BudgetStatus.APPROVED)
        self.assertEqual(len(self.audit.events),3)

    def test_budget_approval_requires_foundation_approval_evidence(self):
        self.service.approval_verifier.approved=False
        draft=self.service.create_draft(_actor("EMP-PREPARER","p1"),self.plan,correlation_id="c1")
        pending=self.service.submit(_actor("EMP-PREPARER","p1"),draft.budget_id,
            approval_request_id="APR-BUD-001",expected_version=draft.version,correlation_id="c2")
        with self.assertRaises(BudgetServiceError):
            self.service.approve(_actor("EMP-OWNER","p-owner"),draft.budget_id,
                approval_request_id="APR-BUD-001",expected_version=pending.version,correlation_id="c3")

    def test_pending_cross_border_budget_cannot_be_approved_and_context_roundtrips(self):
        pending_context = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "SA"),
            connection_type="cross-border operating budget",
            evidence_refs=("budget-scope:BUD-XB",),
        )
        plan = replace(self.plan, budget_id="BUD-XB", idempotency_key="BUD-XB-IDEM",
            jurisdiction_context=pending_context)
        self.service.create_draft(_actor("EMP-PREPARER", "p1"), plan, correlation_id="xb1")
        restored = self.budgets.get("BUD-XB")
        self.assertEqual(restored.jurisdiction_context, pending_context)
        pending = self.service.submit(_actor("EMP-PREPARER", "p1"), "BUD-XB",
            approval_request_id="APR-BUD-001", expected_version=1, correlation_id="xb2")
        with self.assertRaisesRegex(BudgetServiceError, "Cross-border jurisdiction review"):
            self.service.approve(_actor("EMP-OWNER", "p-owner"), "BUD-XB",
                approval_request_id="APR-BUD-001", expected_version=pending.version, correlation_id="xb3")


    def test_budget_report_uses_authorized_read_facade_and_records_audit(self):
        draft=self.service.create_draft(_actor("EMP-PREPARER","p1"),self.plan,correlation_id="report-setup")
        pending=self.service.submit(_actor("EMP-PREPARER","p1"),draft.budget_id,
            approval_request_id="APR-BUD-001",expected_version=draft.version,correlation_id="report-submit")
        self.service.approve(_actor("EMP-OWNER","p-owner"),draft.budget_id,
            approval_request_id="APR-BUD-001",expected_version=pending.version,correlation_id="report-approve")
        snapshot=self.service.report(
            _actor("EMP-FINANCE","p-finance"),self.plan.budget_id,correlation_id="report-001")
        self.assertIsNotNone(snapshot)
        read_event=next(event for event in self.audit.events if event.get("correlation_id")=="report-001")
        self.assertEqual(read_event["employee_id"],"EMP-FINANCE")
        self.assertEqual(read_event["scope"],self.scope)
        self.assertEqual(read_event["budget_id"],self.plan.budget_id)
        self.assertEqual(read_event["correlation_id"],"report-001")

    def test_budget_report_denial_occurs_before_read_audit(self):
        draft=self.service.create_draft(_actor("EMP-PREPARER","p1"),self.plan,correlation_id="report-setup")
        pending=self.service.submit(_actor("EMP-PREPARER","p1"),draft.budget_id,
            approval_request_id="APR-BUD-001",expected_version=draft.version,correlation_id="report-submit")
        self.service.approve(_actor("EMP-OWNER","p-owner"),draft.budget_id,
            approval_request_id="APR-BUD-001",expected_version=pending.version,correlation_id="report-approve")
        class _Deny:
            def require_scope(self,employee,permission,scope):
                raise PermissionError("budget read denied")
        self.service.authorizer=_Deny()
        with self.assertRaisesRegex(PermissionError,"budget read denied"):
            self.service.report(_actor("EMP-FINANCE","p-finance"),self.plan.budget_id,correlation_id="report-denied")
        self.assertFalse(any(event.get("correlation_id")=="report-denied" for event in self.audit.events))


    def test_budget_report_audit_failure_is_propagated(self):
        draft=self.service.create_draft(_actor("EMP-PREPARER","p1"),self.plan,correlation_id="failure-setup")
        pending=self.service.submit(_actor("EMP-PREPARER","p1"),draft.budget_id,
            approval_request_id="APR-BUD-001",expected_version=draft.version,correlation_id="failure-submit")
        self.service.approve(_actor("EMP-OWNER","p-owner"),draft.budget_id,
            approval_request_id="APR-BUD-001",expected_version=pending.version,correlation_id="failure-approve")
        class _FailingAudit:
            def record_budget_read(self,**event):
                raise RuntimeError("budget read audit unavailable")
        self.service.audit_sink=_FailingAudit()
        with self.assertRaisesRegex(RuntimeError,"budget read audit unavailable"):
            self.service.report(_actor("EMP-FINANCE","p-finance"),self.plan.budget_id,
                correlation_id="report-audit-failure")


if __name__=="__main__":
    unittest.main()
