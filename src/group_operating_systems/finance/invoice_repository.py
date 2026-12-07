"""SQLite persistence for invoice and settlement evidence."""
from __future__ import annotations
import json,sqlite3
from dataclasses import fields
from decimal import Decimal
from enum import StrEnum
from ai_group_platform.schema_migrations import SchemaMigration, SQLiteSchemaMigrationRunner
from group_foundation.models import Scope
from .invoicing import InvoiceRecord,InvoiceLine,InvoiceKind,InvoiceStatus,SettlementRecord,SettlementStatus
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, CrossBorderReviewStatus, validate_context_transition


_INVOICE_SCHEMA_COMPONENT = "group_operating_systems.invoices_and_settlements"
_INVOICE_SCHEMA_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="baseline_group_finance_invoices_and_settlements",
        statements=(
            """
            CREATE TABLE IF NOT EXISTS group_finance_invoices (
                invoice_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT,
                legal_entity_ref TEXT NOT NULL,
                counterparty_ref TEXT NOT NULL,
                invoice_number TEXT NOT NULL,
                kind TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                invoice_json TEXT NOT NULL,
                UNIQUE(group_id, company_id, business_id, legal_entity_ref, counterparty_ref, invoice_number, kind)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS group_finance_settlements (
                settlement_id TEXT PRIMARY KEY,
                invoice_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT,
                external_reference TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                settlement_json TEXT NOT NULL,
                UNIQUE(invoice_id, external_reference)
            )
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*)=11
               AND SUM(name='invoice_id' AND type='TEXT' AND "notnull"=0 AND pk=1)=1
               AND SUM(name='group_id' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='company_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='business_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='legal_entity_ref' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='counterparty_ref' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='invoice_number' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='kind' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='status' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='version' AND type='INTEGER' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='invoice_json' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
            FROM pragma_table_info('group_finance_invoices')
            """,
            """
            SELECT COUNT(*)=7
            FROM pragma_index_info('sqlite_autoindex_group_finance_invoices_2')
            WHERE (seqno=0 AND name='group_id')
               OR (seqno=1 AND name='company_id')
               OR (seqno=2 AND name='business_id')
               OR (seqno=3 AND name='legal_entity_ref')
               OR (seqno=4 AND name='counterparty_ref')
               OR (seqno=5 AND name='invoice_number')
               OR (seqno=6 AND name='kind')
            """,
            """
            SELECT COUNT(*)=0
            FROM group_finance_invoices
            WHERE CASE
                WHEN json_valid(invoice_json)=0 THEN 1
                WHEN json_type(invoice_json) IS NOT 'object' THEN 1
                WHEN json_type(invoice_json, '$.scope') IS NOT 'object' THEN 1
                WHEN json_type(invoice_json, '$.lines') IS NOT 'array' THEN 1
                WHEN json_array_length(invoice_json, '$.lines')=0 THEN 1
                WHEN json_type(invoice_json, '$.jurisdiction_context') IS NOT NULL
                     AND json_type(invoice_json, '$.jurisdiction_context') IS NOT 'object' THEN 1
                WHEN json_type(invoice_json, '$.jurisdiction_context')='object'
                     AND (json_type(invoice_json, '$.jurisdiction_context.cross_border') IS NULL
                          OR json_type(invoice_json, '$.jurisdiction_context.cross_border') NOT IN ('true', 'false')) THEN 1
                WHEN json_type(invoice_json, '$.jurisdiction_context')='object'
                     AND json_type(invoice_json, '$.jurisdiction_context.country_codes') IS NOT 'array' THEN 1
                WHEN json_type(invoice_json, '$.jurisdiction_context')='object'
                     AND json_type(invoice_json, '$.jurisdiction_context.review_status') IS NOT 'text' THEN 1
                WHEN json_type(invoice_json, '$.jurisdiction_context.evidence_refs') IS NOT NULL
                     AND json_type(invoice_json, '$.jurisdiction_context.evidence_refs') IS NOT 'array' THEN 1
                WHEN json_type(invoice_json, '$.invoice_id') IS NOT 'text' THEN 1
                WHEN json_type(invoice_json, '$.legal_entity_ref') IS NOT 'text' THEN 1
                WHEN json_type(invoice_json, '$.jurisdiction_code') IS NOT 'text' THEN 1
                WHEN json_type(invoice_json, '$.counterparty_ref') IS NOT 'text' THEN 1
                WHEN json_type(invoice_json, '$.invoice_number') IS NOT 'text' THEN 1
                WHEN json_type(invoice_json, '$.kind') IS NOT 'text' THEN 1
                WHEN json_extract(invoice_json, '$.kind') NOT IN ('receivable', 'payable') THEN 1
                WHEN json_type(invoice_json, '$.issue_date') IS NOT 'text' THEN 1
                WHEN json_type(invoice_json, '$.due_date') IS NOT 'text' THEN 1
                WHEN json_extract(invoice_json, '$.due_date') < json_extract(invoice_json, '$.issue_date') THEN 1
                WHEN json_type(invoice_json, '$.currency') IS NOT 'text' THEN 1
                WHEN length(json_extract(invoice_json, '$.currency'))!=3
                     OR upper(json_extract(invoice_json, '$.currency'))!=json_extract(invoice_json, '$.currency') THEN 1
                WHEN json_type(invoice_json, '$.source_document_ref') IS NOT 'text' THEN 1
                WHEN json_type(invoice_json, '$.prepared_by') IS NOT 'text' THEN 1
                WHEN json_type(invoice_json, '$.created_at') IS NOT 'text' THEN 1
                WHEN json_type(invoice_json, '$.status') IS NOT 'text' THEN 1
                WHEN json_extract(invoice_json, '$.status') NOT IN ('draft', 'tax_ready', 'reviewed', 'approved', 'posted', 'partially_settled', 'settled', 'void') THEN 1
                WHEN json_type(invoice_json, '$.settled_amount') IS NOT 'text' THEN 1
                WHEN json_type(invoice_json, '$.version') IS NOT 'integer' OR json_extract(invoice_json, '$.version') < 1 THEN 1
                WHEN json_extract(invoice_json, '$.invoice_id') IS NOT invoice_id THEN 1
                WHEN json_extract(invoice_json, '$.scope.group_id') IS NOT group_id THEN 1
                WHEN json_extract(invoice_json, '$.scope.company_id') IS NOT company_id THEN 1
                WHEN json_extract(invoice_json, '$.scope.business_id') IS NOT business_id THEN 1
                WHEN json_extract(invoice_json, '$.legal_entity_ref') IS NOT legal_entity_ref THEN 1
                WHEN json_extract(invoice_json, '$.counterparty_ref') IS NOT counterparty_ref THEN 1
                WHEN json_extract(invoice_json, '$.invoice_number') IS NOT invoice_number THEN 1
                WHEN json_extract(invoice_json, '$.kind') IS NOT kind THEN 1
                WHEN json_extract(invoice_json, '$.status') IS NOT status THEN 1
                WHEN json_extract(invoice_json, '$.version') IS NOT version THEN 1
                WHEN json_type(invoice_json, '$.tax_amount') IS NOT NULL
                     AND json_type(invoice_json, '$.tax_amount') NOT IN ('text', 'null') THEN 1
                WHEN json_type(invoice_json, '$.tax_amount')='text'
                     AND (json_type(invoice_json, '$.tax_rule_ref') IS NOT 'text'
                          OR json_type(invoice_json, '$.tax_calculation_ref') IS NOT 'text') THEN 1
                WHEN json_extract(invoice_json, '$.status') IN ('tax_ready', 'reviewed', 'approved', 'posted', 'partially_settled', 'settled')
                     AND json_type(invoice_json, '$.tax_amount') IS NOT 'text' THEN 1
                WHEN json_extract(invoice_json, '$.status') IN ('reviewed', 'approved', 'posted', 'partially_settled', 'settled')
                     AND (json_type(invoice_json, '$.reviewed_by') IS NOT 'text'
                          OR json_type(invoice_json, '$.reviewed_at') IS NOT 'text') THEN 1
                WHEN json_extract(invoice_json, '$.status') IN ('approved', 'posted', 'partially_settled', 'settled')
                     AND json_type(invoice_json, '$.approval_ref') IS NOT 'text' THEN 1
                WHEN json_extract(invoice_json, '$.status') IN ('posted', 'partially_settled', 'settled')
                     AND json_type(invoice_json, '$.journal_ref') IS NOT 'text' THEN 1
                WHEN EXISTS (
                    SELECT 1 FROM json_each(invoice_json, '$.lines') AS line
                    WHERE json_type(line.value) IS NOT 'object'
                       OR json_type(line.value, '$.line_id') IS NOT 'text'
                       OR json_type(line.value, '$.description') IS NOT 'text'
                       OR json_type(line.value, '$.quantity') IS NOT 'text'
                       OR json_type(line.value, '$.unit_price') IS NOT 'text'
                       OR json_type(line.value, '$.revenue_expense_account_ref') IS NOT 'text'
                       OR json_type(line.value, '$.tax_code') IS NOT 'text'
                ) THEN 1
                WHEN EXISTS (
                    SELECT json_extract(line.value, '$.line_id')
                    FROM json_each(invoice_json, '$.lines') AS line
                    GROUP BY json_extract(line.value, '$.line_id')
                    HAVING COUNT(*) > 1
                ) THEN 1
                ELSE 0
            END=1
            """,
            """
            SELECT COUNT(*)=9
               AND SUM(name='settlement_id' AND type='TEXT' AND "notnull"=0 AND pk=1)=1
               AND SUM(name='invoice_id' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='group_id' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='company_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='business_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='external_reference' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='status' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='version' AND type='INTEGER' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='settlement_json' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
            FROM pragma_table_info('group_finance_settlements')
            """,
            """
            SELECT COUNT(*)=2
            FROM pragma_index_info('sqlite_autoindex_group_finance_settlements_2')
            WHERE (seqno=0 AND name='invoice_id')
               OR (seqno=1 AND name='external_reference')
            """,
            """
            SELECT COUNT(*)=0
            FROM group_finance_settlements
            WHERE CASE
                WHEN json_valid(settlement_json)=0 THEN 1
                WHEN json_type(settlement_json) IS NOT 'object' THEN 1
                WHEN json_type(settlement_json, '$.scope') IS NOT 'object' THEN 1
                WHEN json_type(settlement_json, '$.settlement_id') IS NOT 'text' THEN 1
                WHEN json_type(settlement_json, '$.invoice_id') IS NOT 'text' THEN 1
                WHEN json_type(settlement_json, '$.amount') IS NOT 'text' THEN 1
                WHEN json_type(settlement_json, '$.currency') IS NOT 'text' THEN 1
                WHEN length(json_extract(settlement_json, '$.currency'))!=3
                     OR upper(json_extract(settlement_json, '$.currency'))!=json_extract(settlement_json, '$.currency') THEN 1
                WHEN json_type(settlement_json, '$.settled_at') IS NOT 'text' THEN 1
                WHEN json_type(settlement_json, '$.external_reference') IS NOT 'text' THEN 1
                WHEN json_type(settlement_json, '$.evidence_ref') IS NOT 'text' THEN 1
                WHEN json_type(settlement_json, '$.recorded_by') IS NOT 'text' THEN 1
                WHEN json_type(settlement_json, '$.created_at') IS NOT 'text' THEN 1
                WHEN json_type(settlement_json, '$.status') IS NOT 'text' THEN 1
                WHEN json_extract(settlement_json, '$.status') NOT IN ('recorded', 'verified', 'rejected') THEN 1
                WHEN json_type(settlement_json, '$.version') IS NOT 'integer' OR json_extract(settlement_json, '$.version') < 1 THEN 1
                WHEN json_extract(settlement_json, '$.settlement_id') IS NOT settlement_id THEN 1
                WHEN json_extract(settlement_json, '$.invoice_id') IS NOT invoice_id THEN 1
                WHEN json_extract(settlement_json, '$.scope.group_id') IS NOT group_id THEN 1
                WHEN json_extract(settlement_json, '$.scope.company_id') IS NOT company_id THEN 1
                WHEN json_extract(settlement_json, '$.scope.business_id') IS NOT business_id THEN 1
                WHEN json_extract(settlement_json, '$.external_reference') IS NOT external_reference THEN 1
                WHEN json_extract(settlement_json, '$.status') IS NOT status THEN 1
                WHEN json_extract(settlement_json, '$.version') IS NOT version THEN 1
                WHEN json_extract(settlement_json, '$.status')='verified'
                     AND (json_type(settlement_json, '$.verified_by') IS NOT 'text'
                          OR json_type(settlement_json, '$.verified_at') IS NOT 'text') THEN 1
                ELSE 0
            END=1
            """,
            """
            SELECT COUNT(*)=0
            FROM group_finance_settlements AS settlement
            LEFT JOIN group_finance_invoices AS invoice ON invoice.invoice_id=settlement.invoice_id
            WHERE invoice.invoice_id IS NULL
               OR settlement.group_id IS NOT invoice.group_id
               OR settlement.company_id IS NOT invoice.company_id
               OR settlement.business_id IS NOT invoice.business_id
               OR json_extract(invoice.invoice_json, '$.status') NOT IN ('posted', 'partially_settled', 'settled')
               OR json_extract(settlement.settlement_json, '$.currency')
                  IS NOT json_extract(invoice.invoice_json, '$.currency')
            """,
        ),
    ),
)


class InvoiceRepositoryError(RuntimeError): pass
class InvoiceRecordNotFound(InvoiceRepositoryError): pass
class InvoiceRecordConflict(InvoiceRepositoryError): pass


class SQLiteInvoiceRepository:
    def __init__(self,connection:sqlite3.Connection):
        if not isinstance(connection,sqlite3.Connection): raise TypeError("SQLite connection required")
        self.connection=connection
        migration_runner = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            # Invoice and settlement tables share one atomic lifecycle boundary.
            migration_runner.verify(_INVOICE_SCHEMA_COMPONENT, _INVOICE_SCHEMA_MIGRATIONS)
        else:
            migration_runner.apply(_INVOICE_SCHEMA_COMPONENT, _INVOICE_SCHEMA_MIGRATIONS)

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
        if not isinstance(scope, Scope):
            raise TypeError("Foundation scope required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 501:
            raise ValueError("limit must be an integer between 1 and 501")
        rows=self.connection.execute("""SELECT invoice_json FROM group_finance_invoices
            WHERE group_id=? AND company_id IS ? AND business_id IS ? ORDER BY invoice_id LIMIT ?""",
            (scope.group_id,scope.company_id,scope.business_id,limit)).fetchall()
        return tuple(self._invoice_from(x[0]) for x in rows)
