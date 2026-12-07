"""AP/AR invoice lifecycle and settlement evidence; never executes payments."""
from __future__ import annotations
from dataclasses import replace
from decimal import Decimal
from typing import Callable
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.jurisdiction import JurisdictionContextError
from .invoicing import InvoiceRecord,InvoiceStatus,SettlementRecord,SettlementStatus
from .invoice_repository import SQLiteInvoiceRepository


class InvoiceServiceError(RuntimeError): pass


class InvoiceApplicationService:
    def __init__(self,*,context_verifier,authorizer,legal_entity_verifier,counterparty_verifier,
                 tax_rule_verifier,tax_calculator,qualified_reviewer,approval_verifier,
                 ledger_verifier,settlement_verifier,repository:SQLiteInvoiceRepository,
                 audit_sink,transaction_context:Callable[[],object],permission_refs:dict[str,str],
                 clock:Callable[[],str]):
        required={"invoice.create","invoice.tax.calculate","invoice.review","invoice.approve",
            "invoice.posting.record","settlement.record","settlement.verify","invoice.read"}
        if not isinstance(permission_refs,dict) or set(permission_refs)!=required:
            raise ValueError("Exact AP/AR invoice permission references are required")
        self.context_verifier=context_verifier; self.authorizer=authorizer
        self.legal_entity_verifier=legal_entity_verifier; self.counterparty_verifier=counterparty_verifier
        self.tax_rule_verifier=tax_rule_verifier; self.tax_calculator=tax_calculator
        self.qualified_reviewer=qualified_reviewer; self.approval_verifier=approval_verifier
        self.ledger_verifier=ledger_verifier; self.settlement_verifier=settlement_verifier
        self.repository=repository; self.audit_sink=audit_sink
        self.transaction_context=transaction_context; self.permission_refs=dict(permission_refs); self.clock=clock

    def _trusted(self,context):
        if not isinstance(context,TrustedRequestContext): raise InvoiceServiceError("Trusted context required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext): raise InvoiceServiceError("Invalid trusted context")
        return trusted

    def _authorize(self,trusted,key,scope):
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs[key],scope)

    def _audit(self,trusted,record,action,correlation_id):
        self.audit_sink.record_invoice_event(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,scope=record.scope,invoice_id=record.invoice_id,
            status=record.status.value,version=record.version,action=action,correlation_id=correlation_id)

    def create_draft(self,context,invoice:InvoiceRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"invoice.create",invoice.scope)
        if invoice.prepared_by!=trusted.principal.employee_id or invoice.status!=InvoiceStatus.DRAFT:
            raise InvoiceServiceError("Invoice preparer must match authenticated employee")
        if invoice.tax_amount is not None or invoice.tax_rule_ref is not None or invoice.tax_calculation_ref is not None or invoice.settled_amount!=Decimal("0"):
            raise InvoiceServiceError("Draft invoice cannot contain precomputed tax or settlement values")
        if not self.legal_entity_verifier.verify_active_legal_entity(
            invoice.legal_entity_ref,jurisdiction_code=invoice.jurisdiction_code,scope=invoice.scope):
            raise InvoiceServiceError("An active verified legal entity and jurisdiction are required")
        if not self.counterparty_verifier.verify_counterparty(
            invoice.counterparty_ref,kind=invoice.kind,scope=invoice.scope):
            raise InvoiceServiceError("Counterparty is not verified for AP/AR")
        with self.transaction_context():
            saved=self.repository.create_invoice(invoice)
            self._audit(trusted,saved,"invoice.draft_created",correlation_id)
        return saved

    def calculate_tax(self,context,invoice_id,*,tax_rule_ref,correlation_id):
        trusted=self._trusted(context); invoice=self.repository.get_invoice(invoice_id)
        self._authorize(trusted,"invoice.tax.calculate",invoice.scope)
        if invoice.status!=InvoiceStatus.DRAFT:
            raise InvoiceServiceError("Tax may be calculated only for a Draft invoice")
        try:
            invoice.jurisdiction_context.require_determined()
        except JurisdictionContextError as exc:
            raise InvoiceServiceError("Cross-border jurisdiction review must be completed before tax calculation") from exc
        if not self.tax_rule_verifier.is_active_rule(tax_rule_ref,
            jurisdiction_code=invoice.jurisdiction_code,legal_entity_ref=invoice.legal_entity_ref,
            tax_date=invoice.issue_date,scope=invoice.scope):
            raise InvoiceServiceError("No active official tax rule applies to this entity, jurisdiction and date")
        result=self.tax_calculator.calculate_invoice_tax(
            tax_rule_ref,legal_entity_ref=invoice.legal_entity_ref,jurisdiction_code=invoice.jurisdiction_code,
            invoice_date=invoice.issue_date,currency=invoice.currency,lines=invoice.lines,scope=invoice.scope)
        if not isinstance(result,dict) or not isinstance(result.get("tax_amount"),type(invoice.subtotal)):
            raise InvoiceServiceError("Tax engine must return an explicit Decimal amount")
        if result.get("tax_amount")<0 or not isinstance(result.get("calculation_ref"),str) or not result["calculation_ref"].strip():
            raise InvoiceServiceError("Tax calculation evidence is invalid")
        updated=replace(invoice,status=InvoiceStatus.TAX_READY,tax_rule_ref=tax_rule_ref,
            tax_amount=result["tax_amount"],tax_calculation_ref=result["calculation_ref"],
            version=invoice.version+1)
        with self.transaction_context():
            saved=self.repository.save_invoice(updated,expected_version=invoice.version)
            self._audit(trusted,saved,"invoice.tax_calculated",correlation_id)
        return saved

    def review(self,context,invoice_id,*,correlation_id):
        trusted=self._trusted(context); invoice=self.repository.get_invoice(invoice_id)
        self._authorize(trusted,"invoice.review",invoice.scope)
        if invoice.status!=InvoiceStatus.TAX_READY or trusted.principal.employee_id==invoice.prepared_by:
            raise InvoiceServiceError("Invoice requires independent Finance review after tax calculation")
        if not self.qualified_reviewer.is_invoice_reviewer(trusted.principal.employee_id,
            kind=invoice.kind,scope=invoice.scope):
            raise InvoiceServiceError("Finance reviewer qualification is not verified")
        reviewed=replace(invoice,status=InvoiceStatus.REVIEWED,reviewed_by=trusted.principal.employee_id,
            reviewed_at=self.clock(),version=invoice.version+1)
        with self.transaction_context():
            saved=self.repository.save_invoice(reviewed,expected_version=invoice.version)
            self._audit(trusted,saved,"invoice.reviewed",correlation_id)
        return saved

    def approve(self,context,invoice_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); invoice=self.repository.get_invoice(invoice_id)
        self._authorize(trusted,"invoice.approve",invoice.scope)
        if invoice.status!=InvoiceStatus.REVIEWED:
            raise InvoiceServiceError("Only independently reviewed invoices may be approved")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=invoice_id,scope=invoice.scope):
            raise InvoiceServiceError("Owner approval evidence is not verified")
        approved=replace(invoice,status=InvoiceStatus.APPROVED,approval_ref=approval_ref,version=invoice.version+1)
        with self.transaction_context():
            saved=self.repository.save_invoice(approved,expected_version=invoice.version)
            self._audit(trusted,saved,"invoice.approved",correlation_id)
        return saved

    def record_posting(self,context,invoice_id,*,journal_ref,correlation_id):
        trusted=self._trusted(context); invoice=self.repository.get_invoice(invoice_id)
        self._authorize(trusted,"invoice.posting.record",invoice.scope)
        if invoice.status!=InvoiceStatus.APPROVED or not self.ledger_verifier.verify_posted_invoice_journal(
            journal_ref,invoice=invoice,scope=invoice.scope):
            raise InvoiceServiceError("Only a verified posted double-entry journal may be linked to invoice")
        posted=replace(invoice,status=InvoiceStatus.POSTED,journal_ref=journal_ref,version=invoice.version+1)
        with self.transaction_context():
            saved=self.repository.save_invoice(posted,expected_version=invoice.version)
            self._audit(trusted,saved,"invoice.posted",correlation_id)
        return saved

    def record_settlement(self,context,settlement:SettlementRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"settlement.record",settlement.scope)
        if settlement.recorded_by!=trusted.principal.employee_id or settlement.status!=SettlementStatus.RECORDED:
            raise InvoiceServiceError("Settlement recorder must match authenticated actor")
        invoice=self.repository.get_invoice(settlement.invoice_id)
        if invoice.scope!=settlement.scope or invoice.status not in {
            InvoiceStatus.POSTED,InvoiceStatus.PARTIALLY_SETTLED}:
            raise InvoiceServiceError("Settlement requires a posted invoice in exact scope")
        if settlement.currency!=invoice.currency or settlement.amount>invoice.outstanding_amount:
            raise InvoiceServiceError("Settlement currency mismatch or amount exceeds outstanding invoice balance")
        if not self.settlement_verifier.verify_external_settlement(
            settlement.evidence_ref,external_reference=settlement.external_reference,
            invoice=invoice,amount=settlement.amount,settled_at=settlement.settled_at,scope=settlement.scope):
            raise InvoiceServiceError("External settlement evidence is not verified")
        with self.transaction_context():
            saved=self.repository.create_settlement(settlement)
            self._audit(trusted,invoice,"settlement.recorded",correlation_id)
        return saved

    def verify_settlement(self,context,settlement_id,*,correlation_id):
        trusted=self._trusted(context); settlement=self.repository.get_settlement(settlement_id)
        self._authorize(trusted,"settlement.verify",settlement.scope)
        if settlement.status!=SettlementStatus.RECORDED or trusted.principal.employee_id==settlement.recorded_by:
            raise InvoiceServiceError("Settlement requires independent verification")
        if not self.qualified_reviewer.is_invoice_reviewer(trusted.principal.employee_id,
            kind="settlement",scope=settlement.scope):
            raise InvoiceServiceError("Settlement reviewer qualification is not verified")
        if not self.settlement_verifier.verify_external_settlement(
            settlement.evidence_ref,external_reference=settlement.external_reference,
            invoice=self.repository.get_invoice(settlement.invoice_id),amount=settlement.amount,
            settled_at=settlement.settled_at,scope=settlement.scope):
            raise InvoiceServiceError("Settlement evidence failed revalidation")
        invoice=self.repository.get_invoice(settlement.invoice_id)
        if invoice.status not in {InvoiceStatus.POSTED,InvoiceStatus.PARTIALLY_SETTLED} or settlement.amount>invoice.outstanding_amount:
            raise InvoiceServiceError("Settlement would exceed the current outstanding invoice balance")
        verified=replace(settlement,status=SettlementStatus.VERIFIED,
            verified_by=trusted.principal.employee_id,verified_at=self.clock(),version=settlement.version+1)
        new_amount=invoice.settled_amount+settlement.amount
        new_status=InvoiceStatus.SETTLED if new_amount==invoice.total_amount else InvoiceStatus.PARTIALLY_SETTLED
        updated_invoice=replace(invoice,status=new_status,settled_amount=new_amount,version=invoice.version+1)
        with self.transaction_context():
            saved=self.repository.save_settlement(verified,expected_version=settlement.version)
            saved_invoice=self.repository.save_invoice(updated_invoice,expected_version=invoice.version)
            self._audit(trusted,saved_invoice,"settlement.verified",correlation_id)
        return saved

    def list_invoices(self,context,scope,*,purpose,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"invoice.read",scope)
        if not isinstance(purpose,str) or not purpose.strip(): raise ValueError("Finance read purpose is required")
        overflow=False
        with self.transaction_context():
            # Read one beyond the established bound to detect truncation. Never
            # return a plausible but incomplete invoice register.
            records=self.repository.list_invoices_for_scope(scope,limit=501)
            overflow=len(records)>500
            self.audit_sink.record_invoice_read(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=scope,purpose=purpose,
                result_count=len(records),correlation_id=correlation_id)
        if overflow:
            raise InvoiceServiceError(
                "Invoice result exceeds the supported 500-record bound; "
                "no partial result was returned"
            )
        return records
