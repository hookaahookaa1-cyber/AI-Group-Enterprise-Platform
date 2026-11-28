"""SQLite persistence for versioned, approval-gated budget plans."""
from __future__ import annotations
import json, sqlite3
from decimal import Decimal
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, CrossBorderReviewStatus, validate_context_transition
from .budgeting import BudgetLine, BudgetPlan, BudgetStatus


class BudgetRepositoryError(RuntimeError): pass
class BudgetConflict(BudgetRepositoryError): pass
class BudgetNotFound(BudgetRepositoryError): pass


class SQLiteBudgetRepository:
    def __init__(self, connection: sqlite3.Connection):
        if not isinstance(connection,sqlite3.Connection): raise TypeError("SQLite connection required")
        self.connection=connection
        connection.execute("""CREATE TABLE IF NOT EXISTS group_budget_plans (
            budget_id TEXT PRIMARY KEY, group_id TEXT NOT NULL, company_id TEXT,
            business_id TEXT, idempotency_key TEXT NOT NULL UNIQUE, version INTEGER NOT NULL,
            budget_json TEXT NOT NULL)""")

    @staticmethod
    def _serialize(plan):
        return json.dumps({"budget_id":plan.budget_id,
            "scope":{"group_id":plan.scope.group_id,"company_id":plan.scope.company_id,"business_id":plan.scope.business_id},
            "period_start":plan.period_start,"period_end":plan.period_end,"currency":plan.currency,
            "lines":[{"line_id":x.line_id,"category":x.category,"cost_center_ref":x.cost_center_ref,
                "budget_amount":str(x.budget_amount),"remaining_forecast":str(x.remaining_forecast)} for x in plan.lines],
            "created_by":plan.created_by,"created_at":plan.created_at,"idempotency_key":plan.idempotency_key,
            "status":plan.status.value,"approval_ref":plan.approval_ref,"version":plan.version,
            "jurisdiction_context":{"cross_border":plan.jurisdiction_context.cross_border,
                "country_codes":list(plan.jurisdiction_context.country_codes),
                "connection_type":plan.jurisdiction_context.connection_type,
                "evidence_refs":list(plan.jurisdiction_context.evidence_refs),
                "review_status":plan.jurisdiction_context.review_status.value,
                "reviewed_by":plan.jurisdiction_context.reviewed_by,
                "determination_ref":plan.jurisdiction_context.determination_ref,
                "owner_approval_ref":plan.jurisdiction_context.owner_approval_ref}},
            sort_keys=True,separators=(",",":"))

    @staticmethod
    def _deserialize(raw):
        d=json.loads(raw); s=d["scope"]
        jc=d.get("jurisdiction_context")
        context=ActivityJurisdictionContext() if jc is None else ActivityJurisdictionContext(
            cross_border=jc["cross_border"],country_codes=tuple(jc["country_codes"]),
            connection_type=jc.get("connection_type"),evidence_refs=tuple(jc.get("evidence_refs",())),
            review_status=CrossBorderReviewStatus(jc["review_status"]),reviewed_by=jc.get("reviewed_by"),
            determination_ref=jc.get("determination_ref"),owner_approval_ref=jc.get("owner_approval_ref"))
        return BudgetPlan(d["budget_id"],Scope(s["group_id"],company_id=s.get("company_id"),business_id=s.get("business_id")),
            d["period_start"],d["period_end"],d["currency"],
            tuple(BudgetLine(x["line_id"],x["category"],x["cost_center_ref"],Decimal(x["budget_amount"]),Decimal(x["remaining_forecast"])) for x in d["lines"]),
            d["created_by"],d["created_at"],d["idempotency_key"],BudgetStatus(d["status"]),d.get("approval_ref"),d["version"],context)

    def create(self, plan: BudgetPlan):
        if not isinstance(plan,BudgetPlan) or plan.version!=1 or plan.status!=BudgetStatus.DRAFT:
            raise ValueError("New budget plans must be draft version 1")
        existing=self.connection.execute("SELECT budget_json FROM group_budget_plans WHERE idempotency_key=?",(plan.idempotency_key,)).fetchone()
        if existing:
            prior=self._deserialize(existing[0])
            if prior!=plan: raise BudgetConflict("Budget idempotency key reused with different content")
            return prior
        self.connection.execute("INSERT INTO group_budget_plans VALUES (?,?,?,?,?,?,?)",
            (plan.budget_id,plan.scope.group_id,plan.scope.company_id,plan.scope.business_id,
             plan.idempotency_key,plan.version,self._serialize(plan)))
        return plan

    def get(self,budget_id):
        row=self.connection.execute("SELECT budget_json FROM group_budget_plans WHERE budget_id=?",(budget_id,)).fetchone()
        if row is None: raise BudgetNotFound(budget_id)
        return self._deserialize(row[0])

    def save(self,plan:BudgetPlan,*,expected_version:int):
        prior=self.get(plan.budget_id)
        if (prior.scope!=plan.scope or prior.created_by!=plan.created_by
                or prior.idempotency_key!=plan.idempotency_key):
            raise BudgetConflict("Budget ownership and scope are immutable")
        try:
            validate_context_transition(prior.jurisdiction_context, plan.jurisdiction_context)
        except ValueError as exc:
            raise BudgetConflict("Budget activity jurisdiction context transition is invalid") from exc
        if prior.status in {BudgetStatus.APPROVED,BudgetStatus.CLOSED}:
            raise BudgetConflict("Approved/closed budgets are immutable; create a controlled revision")
        if plan.version!=expected_version+1: raise ValueError("Budget version must increment exactly once")
        cur=self.connection.execute("""UPDATE group_budget_plans SET version=?,budget_json=?
            WHERE budget_id=? AND version=?""",(plan.version,self._serialize(plan),plan.budget_id,expected_version))
        if cur.rowcount!=1: raise BudgetConflict(plan.budget_id)
        return plan

    def list_for_scope(self,scope:Scope):
        rows=self.connection.execute("""SELECT budget_json FROM group_budget_plans
            WHERE group_id=? AND company_id IS ? AND business_id IS ? ORDER BY budget_id""",
            (scope.group_id,scope.company_id,scope.business_id)).fetchall()
        return tuple(self._deserialize(x[0]) for x in rows)
