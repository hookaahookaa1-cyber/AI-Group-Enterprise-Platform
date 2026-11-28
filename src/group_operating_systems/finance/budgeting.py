"""Scoped budget plans and variance calculations; no payment execution."""
from __future__ import annotations

from dataclasses import dataclass, field
from group_operating_systems.jurisdiction import ActivityJurisdictionContext
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope
from .models import FinanceControlRecord, FinanceRecordType, FinanceStatus


class BudgetStatus(StrEnum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    CLOSED = "closed"


@dataclass(frozen=True, slots=True)
class BudgetLine:
    line_id: str
    category: str
    cost_center_ref: str
    budget_amount: Decimal
    remaining_forecast: Decimal = Decimal("0")

    def __post_init__(self):
        for key in ("line_id", "category", "cost_center_ref"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        for key in ("budget_amount","remaining_forecast"):
            value=getattr(self,key)
            if not isinstance(value,Decimal) or not value.is_finite() or value < 0:
                raise ValueError(f"{key} must be a finite non-negative Decimal")


@dataclass(frozen=True, slots=True)
class BudgetPlan:
    budget_id: str
    scope: Scope
    period_start: str
    period_end: str
    currency: str
    lines: tuple[BudgetLine,...]
    created_by: str
    created_at: str
    idempotency_key: str
    status: BudgetStatus = BudgetStatus.DRAFT
    approval_ref: str | None = None
    version: int = 1
    jurisdiction_context: ActivityJurisdictionContext = field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        if not isinstance(self.jurisdiction_context, ActivityJurisdictionContext):
            raise ValueError("Budget activity jurisdiction context is required")
        for key in ("budget_id","period_start","period_end","currency","created_by","created_at","idempotency_key"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("A Foundation scope is required")
        if len(self.currency)!=3 or not self.currency.isalpha() or self.currency.upper()!=self.currency:
            raise ValueError("currency must be a three-letter uppercase code")
        if not isinstance(self.lines,tuple) or not self.lines or any(not isinstance(x,BudgetLine) for x in self.lines):
            raise ValueError("A budget requires typed budget lines")
        if len({x.line_id for x in self.lines})!=len(self.lines): raise ValueError("Budget line IDs must be unique")
        if len({(x.category,x.cost_center_ref) for x in self.lines})!=len(self.lines):
            raise ValueError("Budget category/cost-center pairs must be unique")
        if self.period_end < self.period_start: raise ValueError("Budget period is invalid")
        object.__setattr__(self,"status",BudgetStatus(self.status))
        if self.version < 1: raise ValueError("Budget version must be positive")
        if self.status in {BudgetStatus.PENDING_APPROVAL, BudgetStatus.APPROVED} and not self.approval_ref:
            raise ValueError("Approved budgets require a governed approval reference")


@dataclass(frozen=True, slots=True)
class BudgetVarianceLine:
    category: str
    cost_center_ref: str
    budgeted: Decimal
    actual: Decimal
    committed: Decimal
    remaining_forecast: Decimal
    projected_total: Decimal
    variance_to_budget: Decimal


@dataclass(frozen=True, slots=True)
class BudgetSnapshot:
    budget_id: str
    scope: Scope
    period_start: str
    period_end: str
    currency: str
    lines: tuple[BudgetVarianceLine,...]
    total_budgeted: Decimal
    total_actual: Decimal
    total_committed: Decimal
    total_projected: Decimal
    total_variance: Decimal


def build_budget_snapshot(plan: BudgetPlan, records: tuple[FinanceControlRecord,...]) -> BudgetSnapshot:
    if not isinstance(plan,BudgetPlan): raise TypeError("plan must be a BudgetPlan")
    if plan.status != BudgetStatus.APPROVED:
        raise ValueError("Budget variance reporting requires an approved budget")
    totals={}
    for line in plan.lines:
        totals[(line.category,line.cost_center_ref)]=[Decimal("0"),Decimal("0")]
    for record in records:
        if (record.scope != plan.scope or record.currency != plan.currency
                or record.jurisdiction_context != plan.jurisdiction_context): continue
        record_start = record.period_start or (record.created_at[:10] if record.created_at else "")
        record_end = record.period_end or record_start
        if not record_start or record_end < plan.period_start or record_start > plan.period_end:
            continue
        key=(record.category, record.cost_center_ref or "")
        if key not in totals: continue
        if record.record_type == FinanceRecordType.COST_RECORD and record.status == FinanceStatus.RECORDED:
            totals[key][0]+=record.amount
        elif record.record_type == FinanceRecordType.COMMITMENT_REQUEST and record.status == FinanceStatus.APPROVED:
            totals[key][1]+=record.amount
    result=[]
    for line in plan.lines:
        actual,committed=totals[(line.category,line.cost_center_ref)]
        projected=actual+committed+line.remaining_forecast
        result.append(BudgetVarianceLine(line.category,line.cost_center_ref,line.budget_amount,
            actual,committed,line.remaining_forecast,projected,line.budget_amount-projected))
    return BudgetSnapshot(plan.budget_id,plan.scope,plan.period_start,plan.period_end,plan.currency,
        tuple(result),sum((x.budgeted for x in result),Decimal("0")),
        sum((x.actual for x in result),Decimal("0")),sum((x.committed for x in result),Decimal("0")),
        sum((x.projected_total for x in result),Decimal("0")),
        sum((x.variance_to_budget for x in result),Decimal("0")))
