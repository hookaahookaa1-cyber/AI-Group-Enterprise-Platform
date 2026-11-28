"""SQLite persistence for invoice and settlement evidence."""
from __future__ import annotations
import json,sqlite3
from dataclasses import fields
from decimal import Decimal
from enum import StrEnum
from group_foundation.models import Scope
from .invoicing import InvoiceRecord,InvoiceLine,InvoiceKind,InvoiceStatus,SettlementRecord,SettlementStatus
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, CrossBorderReviewStatus, validate_context_transition


class InvoiceRepositoryError(RuntimeError): pass
class InvoiceRecordNotFound(InvoiceRepositoryError): pass
class InvoiceRecordConflict(InvoiceRepositoryError): pass


class SQLiteInvoiceRepository:
    def __init__(self,connection:sqlite3.Connection):
        if not isinstance(connection,sqlite3.Connection): raise TypeError("SQLite connection required")
        self.connection=connection
        connection.execute("""CREATE TABLE IF NOT EXISTS group_finance_invoices (
            invoice_id TEXT PRIMARY KEY, group_id TEXT NOT NULL, company_id TEXT, business_id TEXT,
            legal_entity_ref TEXT NOT NULL, counterparty_ref TEXT NOT NULL, invoice_number TEXT NOT NULL,
            kind TEXT NOT NULL, status TEXT NOT NULL, version INTEGER NOT NULL, invoice_json TEXT NOT NULL,
            UNIQUE(group_id,company_id,business_id,legal_entity_ref,counterparty_ref,invoice_number,kind))""")
        connection.execute("""CREATE TABLE IF NOT EXISTS group_finance_settlements (
            settlement_id TEXT PRIMARY KEY, invoice_id TEXT NOT NULL, group_id TEXT NOT NULL,
            company_id TEXT, business_id TEXT, external_reference TEXT NOT NULL,
            status TEXT NOT NULL, version INTEGER NOT NULL,
            settlement_json TEXT NOT NULL, UNIQUE(invoice_id,external_reference))""")

    @staticmethod
    def _scope(scope): return {"group_id":scope.group_id,"company_id":scope.company_id,"business_id":scope.business_id}

    @classmethod
    def _invoice_json(cls,record):
        d={}
        for f in fields(record):
            value=getattr(record,f.name)
            if isinstance(value,Scope): value=cls._scope(value)
            elif isinstance(value,StrEnum): value=value.value
            elif isinstance(value,Decimal): value=str(value)
            elif isinstance(value,ActivityJurisdictionContext):
                value={"cross_border":value.cross_border,"country_codes":list(value.country_codes),
                    "connection_type":value.connection_type,"evidence_refs":list(value.evidence_refs),
                    "review_status":value.review_status.value,"reviewed_by":value.reviewed_by,
                    "determination_ref":value.determination_ref,"owner_approval_ref":value.owner_approval_ref}
            elif isinstance(value,tuple): value=[{k:(str(getattr(x,k)) if isinstance(getattr(x,k),Decimal) else getattr(x,k)) for k in ("line_id","description","quantity","unit_price","revenue_expense_account_ref","tax_code")} for x in value]
            d[f.name]=value
        return json.dumps(d,sort_keys=True,separators=(",",":"))

    @classmethod
    def _settlement_json(cls,record):
        d={}
        for f in fields(record):
            value=getattr(record,f.name)
            if isinstance(value,Scope): value=cls._scope(value)
            elif isinstance(value,StrEnum): value=value.value
            elif isinstance(value,Decimal): value=str(value)
            d[f.name]=value
        return json.dumps(d,sort_keys=True,separators=(",",":"))

    @staticmethod
    def _scope_from(d):
        return Scope(d["group_id"],company_id=d.get("company_id"),business_id=d.get("business_id"))

    @classmethod
    def _invoice_from(cls,raw):
        d=json.loads(raw); d["scope"]=cls._scope_from(d["scope"])
        d["kind"]=InvoiceKind(d["kind"]); d["status"]=InvoiceStatus(d["status"])
        if "jurisdiction_context" in d:
            jc=d["jurisdiction_context"]
            d["jurisdiction_context"]=ActivityJurisdictionContext(
                cross_border=jc["cross_border"],country_codes=tuple(jc["country_codes"]),
                connection_type=jc.get("connection_type"),evidence_refs=tuple(jc.get("evidence_refs",())),
                review_status=CrossBorderReviewStatus(jc["review_status"]),reviewed_by=jc.get("reviewed_by"),
                determination_ref=jc.get("determination_ref"),owner_approval_ref=jc.get("owner_approval_ref"))
        d["lines"]=tuple(InvoiceLine(**{**x,"quantity":Decimal(x["quantity"]),"unit_price":Decimal(x["unit_price"])}) for x in d["lines"])
        for key in ("tax_amount","settled_amount"):
            if d.get(key) is not None: d[key]=Decimal(d[key])
        return InvoiceRecord(**d)

    @classmethod
    def _settlement_from(cls,raw):
        d=json.loads(raw); d["scope"]=cls._scope_from(d["scope"])
        d["amount"]=Decimal(d["amount"]); d["status"]=SettlementStatus(d["status"])
        return SettlementRecord(**d)

    def create_invoice(self,record:InvoiceRecord):
        if not isinstance(record,InvoiceRecord) or record.version!=1 or record.status!=InvoiceStatus.DRAFT:
            raise ValueError("New invoices must start as Draft version 1")
        duplicate=self.connection.execute("""SELECT 1 FROM group_finance_invoices
            WHERE group_id=? AND company_id IS ? AND business_id IS ? AND legal_entity_ref=?
            AND counterparty_ref=? AND invoice_number=? AND kind=? LIMIT 1""",
            (record.scope.group_id,record.scope.company_id,record.scope.business_id,
             record.legal_entity_ref,record.counterparty_ref,record.invoice_number,record.kind.value)).fetchone()
        if duplicate: raise InvoiceRecordConflict("Duplicate invoice number for this entity/counterparty/type")
        try:
            self.connection.execute("INSERT INTO group_finance_invoices VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (record.invoice_id,record.scope.group_id,record.scope.company_id,record.scope.business_id,
                 record.legal_entity_ref,record.counterparty_ref,record.invoice_number,record.kind.value,
                 record.status.value,record.version,self._invoice_json(record)))
        except sqlite3.IntegrityError as exc: raise InvoiceRecordConflict(record.invoice_id) from exc
        return record

    def get_invoice(self,invoice_id):
        row=self.connection.execute("SELECT invoice_json FROM group_finance_invoices WHERE invoice_id=?",(invoice_id,)).fetchone()
        if row is None: raise InvoiceRecordNotFound(invoice_id)
        return self._invoice_from(row[0])

    def save_invoice(self,record,*,expected_version):
        prior=self.get_invoice(record.invoice_id)
        immutable=("scope","legal_entity_ref","jurisdiction_code","counterparty_ref","invoice_number","kind",
            "issue_date","due_date","currency","lines","source_document_ref","prepared_by","created_at")
        if any(getattr(prior,k)!=getattr(record,k) for k in immutable):
            raise InvoiceRecordConflict("Invoice identity, scope, source and original lines are immutable")
        try:
            validate_context_transition(prior.jurisdiction_context, record.jurisdiction_context)
        except ValueError as exc:
            raise InvoiceRecordConflict("Invoice jurisdiction context transition is invalid") from exc
        if record.version!=expected_version+1: raise ValueError("Version must increment exactly once")
        cur=self.connection.execute("""UPDATE group_finance_invoices SET status=?,version=?,invoice_json=?
            WHERE invoice_id=? AND version=?""",(record.status.value,record.version,self._invoice_json(record),record.invoice_id,expected_version))
        if cur.rowcount!=1: raise InvoiceRecordConflict(record.invoice_id)
        return record

    def create_settlement(self,record:SettlementRecord):
        if not isinstance(record,SettlementRecord) or record.version!=1 or record.status!=SettlementStatus.RECORDED:
            raise ValueError("New settlements must start as Recorded version 1")
        try:
            self.connection.execute("INSERT INTO group_finance_settlements VALUES (?,?,?,?,?,?,?,?,?)",
                (record.settlement_id,record.invoice_id,record.scope.group_id,record.scope.company_id,
                 record.scope.business_id,record.external_reference,record.status.value,record.version,self._settlement_json(record)))
        except sqlite3.IntegrityError as exc: raise InvoiceRecordConflict(record.settlement_id) from exc
        return record

    def get_settlement(self,settlement_id):
        row=self.connection.execute("SELECT settlement_json FROM group_finance_settlements WHERE settlement_id=?",(settlement_id,)).fetchone()
        if row is None: raise InvoiceRecordNotFound(settlement_id)
        return self._settlement_from(row[0])

    def save_settlement(self,record,*,expected_version):
        prior=self.get_settlement(record.settlement_id)
        if any(getattr(prior,k)!=getattr(record,k) for k in ("invoice_id","scope","amount","currency","settled_at","external_reference","evidence_ref","recorded_by","created_at")):
            raise InvoiceRecordConflict("Settlement source and amount are immutable")
        if record.version!=expected_version+1: raise ValueError("Version must increment exactly once")
        cur=self.connection.execute("""UPDATE group_finance_settlements SET status=?,version=?,settlement_json=?
            WHERE settlement_id=? AND version=?""",(record.status.value,record.version,self._settlement_json(record),record.settlement_id,expected_version))
        if cur.rowcount!=1: raise InvoiceRecordConflict(record.settlement_id)
        return record

    def list_settlements(self,invoice_id):
        rows=self.connection.execute("SELECT settlement_json FROM group_finance_settlements WHERE invoice_id=? ORDER BY settlement_id",(invoice_id,)).fetchall()
        return tuple(self._settlement_from(x[0]) for x in rows)

    def list_invoices_for_scope(self,scope:Scope,*,limit=250):
        rows=self.connection.execute("""SELECT invoice_json FROM group_finance_invoices
            WHERE group_id=? AND company_id IS ? AND business_id IS ? ORDER BY invoice_id LIMIT ?""",
            (scope.group_id,scope.company_id,scope.business_id,limit)).fetchall()
        return tuple(self._invoice_from(x[0]) for x in rows)
