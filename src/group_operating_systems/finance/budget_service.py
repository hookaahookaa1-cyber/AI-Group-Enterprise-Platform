"""Authorized budget plan submission, approval and reporting lifecycle."""
from __future__ import annotations
from dataclasses import replace
from typing import Callable
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.jurisdiction import JurisdictionContextError
from .budgeting import BudgetPlan,BudgetStatus,build_budget_snapshot
from .budget_repository import SQLiteBudgetRepository
from .sqlite_repository import SQLiteFinanceRepository


class BudgetServiceError(RuntimeError): pass


class BudgetApplicationService:
    def __init__(self,*,context_verifier,authorizer,approval_verifier,
                 budget_repository:SQLiteBudgetRepository,finance_repository:SQLiteFinanceRepository,
                 audit_sink,transaction_context:Callable[[],object],permission_refs:dict[str,str],clock:Callable[[],str]):
        required={"budget.create","budget.submit","budget.approve","budget.read"}
        if not isinstance(permission_refs,dict) or set(permission_refs)!=required:
            raise ValueError("Exact budget permission references are required")
        if budget_repository.connection is not finance_repository._connection:
            raise ValueError("Budget and finance repositories must share one transaction connection")
        self.context_verifier=context_verifier; self.authorizer=authorizer
        self.approval_verifier=approval_verifier; self.budgets=budget_repository
        self.finance=finance_repository; self.audit_sink=audit_sink
        self.transaction_context=transaction_context; self.permission_refs=dict(permission_refs); self.clock=clock

    def _trusted(self,context):
        if not isinstance(context,TrustedRequestContext): raise BudgetServiceError("Trusted context required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext): raise BudgetServiceError("Invalid trusted context")
        return trusted

    def _authorize(self,trusted,key,scope):
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs[key],scope)

    def _audit(self,trusted,plan,action,correlation_id):
        self.audit_sink.record_budget_event(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,scope=plan.scope,budget_id=plan.budget_id,
            action=action,status=plan.status.value,version=plan.version,correlation_id=correlation_id)

    def create_draft(self,context,plan:BudgetPlan,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"budget.create",plan.scope)
        if plan.created_by!=trusted.principal.employee_id or plan.status!=BudgetStatus.DRAFT:
            raise BudgetServiceError("Only the authenticated preparer may create a Draft budget")
        with self.transaction_context():
            saved=self.budgets.create(plan); self._audit(trusted,saved,"budget.draft_created",correlation_id)
        return saved

    def submit(self,context,budget_id,*,approval_request_id,expected_version,correlation_id):
        trusted=self._trusted(context); plan=self.budgets.get(budget_id)
        self._authorize(trusted,"budget.submit",plan.scope)
        if trusted.principal.employee_id!=plan.created_by or plan.status!=BudgetStatus.DRAFT or plan.version!=expected_version:
            raise BudgetServiceError("Only the budget preparer may submit the expected Draft version")
        if not approval_request_id or not approval_request_id.strip(): raise BudgetServiceError("Approval request reference is required")
        pending=replace(plan,status=BudgetStatus.PENDING_APPROVAL,approval_ref=approval_request_id,version=plan.version+1)
        with self.transaction_context():
            saved=self.budgets.save(pending,expected_version=expected_version)
            self._audit(trusted,saved,"budget.submitted",correlation_id)
        return saved

    def approve(self,context,budget_id,*,approval_request_id,expected_version,correlation_id):
        trusted=self._trusted(context); plan=self.budgets.get(budget_id)
        self._authorize(trusted,"budget.approve",plan.scope)
        if trusted.principal.employee_id==plan.created_by:
            raise BudgetServiceError("Budget preparer cannot approve their own budget")
        if plan.status!=BudgetStatus.PENDING_APPROVAL or plan.version!=expected_version or plan.approval_ref!=approval_request_id:
            raise BudgetServiceError("Budget is not the expected pending approval")
        try:
            plan.jurisdiction_context.require_determined()
        except JurisdictionContextError as exc:
            raise BudgetServiceError("Cross-border jurisdiction review must be completed before budget approval") from exc
        if not self.approval_verifier.verify_approved_request(approval_request_id,task_id=budget_id,scope=plan.scope):
            raise BudgetServiceError("Foundation approval evidence is not verified")
        approved=replace(plan,status=BudgetStatus.APPROVED,version=plan.version+1)
        with self.transaction_context():
            saved=self.budgets.save(approved,expected_version=expected_version)
            self._audit(trusted,saved,"budget.approved",correlation_id)
        return saved

    def report(self,context,budget_id,*,correlation_id):
        trusted=self._trusted(context); plan=self.budgets.get(budget_id)
        self._authorize(trusted,"budget.read",plan.scope)
        with self.transaction_context():
            records=self.finance.list_for_scope(plan.scope,limit=500)
            if len(records) >= 500:
                raise BudgetServiceError("Finance source record limit reached; a complete paginated report is required")
            snapshot=build_budget_snapshot(plan,records)
            self.audit_sink.record_budget_read(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=plan.scope,budget_id=budget_id,
                correlation_id=correlation_id)
        return snapshot
