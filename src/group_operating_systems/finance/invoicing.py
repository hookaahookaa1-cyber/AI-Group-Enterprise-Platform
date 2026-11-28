"""Accounts payable/receivable invoice and settlement evidence records."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError


class InvoiceKind(StrEnum):
    RECEIVABLE="receivable"
    PAYABLE="payable"


class InvoiceStatus(StrEnum):
    DRAFT="draft"
    TAX_READY="tax_ready"
    REVIEWED="reviewed"
    APPROVED="approved"
    POSTED="posted"
    PARTIALLY_SETTLED="partially_settled"
    SETTLED="settled"
    VOID="void"


class SettlementStatus(StrEnum):
    RECORDED="recorded"
    VERIFIED="verified"
    REJECTED="rejected"


@dataclass(frozen=True,slots=True)
class InvoiceLine:
    line_id:str
    description:str
    quantity:Decimal
    unit_price:Decimal
    revenue_expense_account_ref:str
    tax_code:str

    def __post_init__(self):
        for key in ("line_id","description","revenue_expense_account_ref","tax_code"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        for key in ("quantity","unit_price"):
            value=getattr(self,key)
            if not isinstance(value,Decimal) or not value.is_finite() or value<=0:
                raise ValueError(f"{key} must be a positive Decimal")
    @property
    def line_amount(self): return self.quantity*self.unit_price


@dataclass(frozen=True,slots=True)
class InvoiceRecord:
    invoice_id:str
    scope:Scope
    legal_entity_ref:str
    jurisdiction_code:str
    counterparty_ref:str
    invoice_number:str
    kind:InvoiceKind
    issue_date:str
    due_date:str
    currency:str
    lines:tuple[InvoiceLine,...]
    source_document_ref:str
    prepared_by:str
    created_at:str
    status:InvoiceStatus=InvoiceStatus.DRAFT
    tax_rule_ref:str|None=None
    tax_amount:Decimal|None=None
    tax_calculation_ref:str|None=None
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    approval_ref:str|None=None
    journal_ref:str|None=None
    settled_amount:Decimal=Decimal("0")
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("invoice_id","legal_entity_ref","jurisdiction_code","counterparty_ref",
                    "invoice_number","issue_date","due_date","currency","source_document_ref","prepared_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext):
            raise ValueError("Invoice activity jurisdiction context is required")
        if not self.jurisdiction_context.allows_jurisdiction(self.jurisdiction_code):
            raise JurisdictionContextError("Invoice jurisdiction must be included in its explicit activity context")
        object.__setattr__(self,"kind",InvoiceKind(self.kind))
        object.__setattr__(self,"status",InvoiceStatus(self.status))
        if len(self.currency)!=3 or self.currency.upper()!=self.currency or not self.currency.isalpha():
            raise ValueError("Currency must be three-letter uppercase code")
        if self.due_date<self.issue_date: raise ValueError("Invoice due date cannot predate issue date")
        if not isinstance(self.lines,tuple) or not self.lines or any(not isinstance(x,InvoiceLine) for x in self.lines):
            raise ValueError("Invoice requires structured line items")
        if len({x.line_id for x in self.lines})!=len(self.lines): raise ValueError("Invoice line IDs must be unique")
        if not isinstance(self.settled_amount,Decimal) or not self.settled_amount.is_finite() or self.settled_amount<0:
            raise ValueError("settled_amount must be a non-negative Decimal")
        if self.tax_amount is not None and (not isinstance(self.tax_amount,Decimal) or not self.tax_amount.is_finite() or self.tax_amount<0):
            raise ValueError("tax_amount must be a non-negative Decimal")
        if self.tax_amount is not None and not all((self.tax_rule_ref,self.tax_calculation_ref)):
            raise ValueError("Calculated tax requires active rule and calculation evidence")
        if self.status in {InvoiceStatus.TAX_READY,InvoiceStatus.REVIEWED,InvoiceStatus.APPROVED,
            InvoiceStatus.POSTED,InvoiceStatus.PARTIALLY_SETTLED,InvoiceStatus.SETTLED} and self.tax_amount is None:
            raise ValueError("Invoice must have jurisdiction-verified tax calculation before approval")
        if self.status in {InvoiceStatus.REVIEWED,InvoiceStatus.APPROVED,InvoiceStatus.POSTED,
            InvoiceStatus.PARTIALLY_SETTLED,InvoiceStatus.SETTLED} and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Invoice requires independent Finance review")
        if self.status in {InvoiceStatus.APPROVED,InvoiceStatus.POSTED,InvoiceStatus.PARTIALLY_SETTLED,InvoiceStatus.SETTLED} and not self.approval_ref:
            raise ValueError("Invoice requires Owner approval")
        if self.status in {InvoiceStatus.POSTED,InvoiceStatus.PARTIALLY_SETTLED,InvoiceStatus.SETTLED} and not self.journal_ref:
            raise ValueError("Invoice posting requires a verified ledger journal")
        if self.status==InvoiceStatus.SETTLED and self.settled_amount!=self.total_amount:
            raise ValueError("Settled invoice amount must equal invoice total")
        if self.settled_amount>self.total_amount: raise ValueError("Settlement cannot exceed invoice total")
        if self.version<1: raise ValueError("Version must be positive")

    @property
    def subtotal(self): return sum((x.line_amount for x in self.lines),Decimal("0"))
    @property
    def total_amount(self):
        if self.tax_amount is None: return self.subtotal
        return self.subtotal+self.tax_amount
    @property
    def outstanding_amount(self): return self.total_amount-self.settled_amount


@dataclass(frozen=True,slots=True)
class SettlementRecord:
    settlement_id:str
    invoice_id:str
    scope:Scope
    amount:Decimal
    currency:str
    settled_at:str
    external_reference:str
    evidence_ref:str
    recorded_by:str
    created_at:str
    status:SettlementStatus=SettlementStatus.RECORDED
    verified_by:str|None=None
    verified_at:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("settlement_id","invoice_id","currency","settled_at","external_reference","evidence_ref","recorded_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.amount,Decimal) or not self.amount.is_finite() or self.amount<=0:
            raise ValueError("Settlement amount must be positive Decimal")
        if len(self.currency)!=3 or self.currency.upper()!=self.currency or not self.currency.isalpha():
            raise ValueError("Currency must be three-letter uppercase code")
        object.__setattr__(self,"status",SettlementStatus(self.status))
        if self.status==SettlementStatus.VERIFIED and not all((self.verified_by,self.verified_at)):
            raise ValueError("Verified settlement requires independent verifier")
        if self.version<1: raise ValueError("Version must be positive")
