"""Prepared final-batch acceptance tests for Finance AP/AR and settlement records."""
import sqlite3
import unittest
from decimal import Decimal
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal,TrustedRequestContext
from group_operating_systems.finance.invoicing import (
    InvoiceLine,InvoiceRecord,InvoiceKind,InvoiceStatus,SettlementRecord,SettlementStatus,
)
from group_operating_systems.finance.invoice_repository import SQLiteInvoiceRepository,InvoiceRecordConflict
from group_operating_systems.finance.invoice_service import InvoiceApplicationService,InvoiceServiceError
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError


def _actor(employee,principal):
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


class _LegalEntity:
    def verify_active_legal_entity(self,entity,*,jurisdiction_code,scope):
        return entity=="ENTITY-001" and jurisdiction_code=="EG"


class _Counterparty:
    def verify_counterparty(self,ref,*,kind,scope): return ref=="CUSTOMER-001"


class _TaxRule:
    def is_active_rule(self,ref,*,jurisdiction_code,legal_entity_ref,tax_date,scope):
        return ref=="TAX-RULE-ACTIVE" and jurisdiction_code=="EG"


class _TaxCalculator:
    def calculate_invoice_tax(self,ref,**kwargs):
        return {"tax_amount":Decimal("20.00"),"calculation_ref":"fixture://tax-calculation/001"}


class _Reviewer:
    def is_invoice_reviewer(self,employee,*,kind,scope):
        return employee=="EMP-FIN-REVIEWER"


class _Approval:
    def verify_approved_request(self,ref,*,task_id,scope): return ref=="APR-OWNER-"+task_id


class _Ledger:
    def verify_posted_invoice_journal(self,ref,*,invoice,scope):
        return ref=="JOURNAL-001" and invoice.total_amount==Decimal("120.00")


class _Settlement:
    def verify_external_settlement(self,ref,*,external_reference,invoice,amount,settled_at,scope):
        return ref.startswith("fixture://bank-evidence/") and bool(external_reference)


class _Audit:
    def __init__(self): self.events=[]
    def record_invoice_event(self,**event): self.events.append(event)
    def record_invoice_read(self,**event): self.events.append(event)


class FinanceInvoiceAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GROUP-001",company_id="CO-001",business_id="BUS-001")
        self.repo=SQLiteInvoiceRepository(self.db)
        self.audit=_Audit()
        self.service=InvoiceApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),legal_entity_verifier=_LegalEntity(),
            counterparty_verifier=_Counterparty(),tax_rule_verifier=_TaxRule(),
            tax_calculator=_TaxCalculator(),qualified_reviewer=_Reviewer(),approval_verifier=_Approval(),
            ledger_verifier=_Ledger(),settlement_verifier=_Settlement(),repository=self.repo,
            audit_sink=self.audit,transaction_context=lambda:self.db,
            permission_refs={key:"p."+key for key in (
                "invoice.create","invoice.tax.calculate","invoice.review","invoice.approve",
                "invoice.posting.record","settlement.record","settlement.verify","invoice.read")},
            clock=lambda:"2026-11-28T15:00:00Z")

    def tearDown(self): self.db.close()

    def draft(self,invoice_id="INV-001",number="AR-2026-001"):
        return InvoiceRecord(invoice_id,self.scope,"ENTITY-001","EG","CUSTOMER-001",number,
            InvoiceKind.RECEIVABLE,"2026-11-28","2026-12-28","EGP",
            (InvoiceLine("LINE-1","Consulting services",Decimal("1"),Decimal("100.00"),
                "ACCOUNT-REVENUE","STANDARD"),),
            "fixture://invoice/source/001","EMP-FIN","2026-11-28T10:00:00Z")

    def test_invoice_requires_jurisdiction_tax_review_owner_approval_and_posted_journal(self):
        draft=self.draft()
        self.service.create_draft(_actor("EMP-FIN","p-fin"),draft,correlation_id="i1")
        ready=self.service.calculate_tax(_actor("EMP-FIN","p-fin"),"INV-001",
            tax_rule_ref="TAX-RULE-ACTIVE",correlation_id="i2")
        self.assertEqual(ready.total_amount,Decimal("120.00"))
        reviewed=self.service.review(_actor("EMP-FIN-REVIEWER","p-reviewer"),"INV-001",correlation_id="i3")
        self.assertEqual(reviewed.status,InvoiceStatus.REVIEWED)
        approved=self.service.approve(_actor("EMP-OWNER","p-owner"),"INV-001",
            approval_ref="APR-OWNER-INV-001",correlation_id="i4")
        self.assertEqual(approved.status,InvoiceStatus.APPROVED)
        posted=self.service.record_posting(_actor("EMP-FIN","p-fin"),"INV-001",
            journal_ref="JOURNAL-001",correlation_id="i5")
        self.assertEqual(posted.status,InvoiceStatus.POSTED)

    def test_ap_ar_settlements_are_evidence_only_and_cannot_exceed_outstanding_balance(self):
        self.service.create_draft(_actor("EMP-FIN","p-fin"),self.draft(),correlation_id="i6")
        self.service.calculate_tax(_actor("EMP-FIN","p-fin"),"INV-001",
            tax_rule_ref="TAX-RULE-ACTIVE",correlation_id="i7")
        self.service.review(_actor("EMP-FIN-REVIEWER","p-reviewer"),"INV-001",correlation_id="i8")
        self.service.approve(_actor("EMP-OWNER","p-owner"),"INV-001",
            approval_ref="APR-OWNER-INV-001",correlation_id="i9")
        self.service.record_posting(_actor("EMP-FIN","p-fin"),"INV-001",
            journal_ref="JOURNAL-001",correlation_id="i10")
        first=SettlementRecord("SET-001","INV-001",self.scope,Decimal("50"),"EGP",
            "2026-11-29","BANK-REF-001","fixture://bank-evidence/001","EMP-FIN","2026-11-29T10:00:00Z")
        self.service.record_settlement(_actor("EMP-FIN","p-fin"),first,correlation_id="i11")
        verified=self.service.verify_settlement(_actor("EMP-FIN-REVIEWER","p-reviewer"),"SET-001",correlation_id="i12")
        self.assertEqual(verified.status,SettlementStatus.VERIFIED)
        self.assertEqual(self.repo.get_invoice("INV-001").status,InvoiceStatus.PARTIALLY_SETTLED)
        second=SettlementRecord("SET-002","INV-001",self.scope,Decimal("70"),"EGP",
            "2026-12-01","BANK-REF-002","fixture://bank-evidence/002","EMP-FIN","2026-12-01T10:00:00Z")
        self.service.record_settlement(_actor("EMP-FIN","p-fin"),second,correlation_id="i13")
        self.service.verify_settlement(_actor("EMP-FIN-REVIEWER","p-reviewer"),"SET-002",correlation_id="i14")
        self.assertEqual(self.repo.get_invoice("INV-001").status,InvoiceStatus.SETTLED)

    def test_invoice_requires_verified_legal_entity_and_active_jurisdiction_rule(self):
        invalid=InvoiceRecord("INV-002",self.scope,"ENTITY-UNKNOWN","EG","CUSTOMER-001",
            "AR-2026-002",InvoiceKind.RECEIVABLE,"2026-11-28","2026-12-28","USD",
            (InvoiceLine("LINE-1","Service",Decimal("1"),Decimal("50"),
                "ACCOUNT-REVENUE","UNKNOWN"),),
            "fixture://invoice/source/002","EMP-FIN","2026-11-28T10:00:00Z")
        with self.assertRaises(InvoiceServiceError):
            self.service.create_draft(_actor("EMP-FIN","p-fin"),invalid,correlation_id="i15")

    def test_pending_cross_border_context_blocks_tax_calculation(self):
        pending = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "SA"),
            connection_type="cross-border service delivery",
            evidence_refs=("contract:CTR-XB",),
        )
        invoice = InvoiceRecord(
            "INV-XB", self.scope, "ENTITY-001", "EG", "CUSTOMER-001", "AR-XB-001",
            InvoiceKind.RECEIVABLE, "2026-11-28", "2026-12-28", "EGP",
            (InvoiceLine("LINE-XB", "Service", Decimal("1"), Decimal("100"),
                "ACCOUNT-REVENUE", "STANDARD"),),
            "fixture://invoice/source/xb", "EMP-FIN", "2026-11-28T10:00:00Z",
            jurisdiction_context=pending,
        )
        self.service.create_draft(_actor("EMP-FIN", "p-fin"), invoice, correlation_id="xb1")
        with self.assertRaisesRegex(InvoiceServiceError, "Cross-border jurisdiction review"):
            self.service.calculate_tax(_actor("EMP-FIN", "p-fin"), "INV-XB",
                tax_rule_ref="TAX-RULE-ACTIVE", correlation_id="xb2")

    def test_invoice_context_is_persisted_and_immutable(self):
        pending = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "AE"),
            connection_type="goods movement",
            evidence_refs=("shipping:SHIP-1",),
        )
        invoice = InvoiceRecord(
            "INV-XB-2", self.scope, "ENTITY-001", "AE", "CUSTOMER-001", "AR-XB-002",
            InvoiceKind.RECEIVABLE, "2026-11-28", "2026-12-28", "AED",
            (InvoiceLine("LINE-XB-2", "Goods", Decimal("1"), Decimal("100"),
                "ACCOUNT-REVENUE", "STANDARD"),),
            "fixture://invoice/source/xb2", "EMP-FIN", "2026-11-28T10:00:00Z",
            jurisdiction_context=pending,
        )
        self.repo.create_invoice(invoice)
        restored = self.repo.get_invoice("INV-XB-2")
        self.assertEqual(restored.jurisdiction_context, pending)
        determined = ActivityJurisdictionContext.cross_border_determined(
            country_codes=("EG", "AE"), connection_type="goods movement",
            evidence_refs=("shipping:SHIP-1",), reviewed_by="EMP-LEGAL",
            determination_ref="DET-XB-2", owner_approval_ref="APR-XB-2",
        )
        from dataclasses import replace
        changed = replace(restored, jurisdiction_context=determined, version=2)
        saved = self.repo.save_invoice(changed, expected_version=1)
        self.assertEqual(saved.jurisdiction_context, determined)
        self.assertEqual(self.repo.get_invoice("INV-XB-2").jurisdiction_context, determined)

    def test_invoice_country_must_be_in_activity_context(self):
        with self.assertRaises(JurisdictionContextError):
            self.draft().__class__(
                "INV-INVALID", self.scope, "ENTITY-001", "SA", "CUSTOMER-001", "AR-INVALID",
                InvoiceKind.RECEIVABLE, "2026-11-28", "2026-12-28", "SAR",
                (InvoiceLine("LINE-INVALID", "Service", Decimal("1"), Decimal("50"),
                    "ACCOUNT-REVENUE", "STANDARD"),),
                "fixture://invoice/source/invalid", "EMP-FIN", "2026-11-28T10:00:00Z",
            )


    def test_list_invoices_uses_trusted_scope_requires_purpose_and_audits_read(self):
        self.service.create_draft(_actor("EMP-FIN","p-fin"),self.draft(),correlation_id="read-setup")
        records=self.service.list_invoices(
            _actor("EMP-FIN","p-fin"),self.scope,
            purpose="reconcile the November receivables register",correlation_id="read-001")
        self.assertEqual(tuple(record.invoice_id for record in records),("INV-001",))
        read_event=next(event for event in self.audit.events if "purpose" in event)
        self.assertEqual(read_event["employee_id"],"EMP-FIN")
        self.assertEqual(read_event["scope"],self.scope)
        self.assertEqual(read_event["purpose"],"reconcile the November receivables register")
        self.assertEqual(read_event["result_count"],1)
        self.assertEqual(read_event["correlation_id"],"read-001")

    def test_list_invoices_rejects_blank_purpose_before_read_audit(self):
        with self.assertRaisesRegex(ValueError,"purpose is required"):
            self.service.list_invoices(
                _actor("EMP-FIN","p-fin"),self.scope,purpose="  ",correlation_id="read-blank")
        self.assertFalse(any("purpose" in event for event in self.audit.events))

    def test_list_invoices_denial_occurs_before_read_audit(self):
        class _Deny:
            def require_scope(self,employee,permission,scope):
                raise PermissionError("exact-scope read denied")
        self.service.authorizer=_Deny()
        with self.assertRaisesRegex(PermissionError,"exact-scope read denied"):
            self.service.list_invoices(
                _actor("EMP-FIN","p-fin"),self.scope,
                purpose="reconcile the November receivables register",correlation_id="read-denied")
        self.assertFalse(any("purpose" in event for event in self.audit.events))


    def test_invoice_read_audit_failure_is_propagated(self):
        self.service.create_draft(_actor("EMP-FIN","p-fin"),self.draft(),correlation_id="read-failure-setup")
        class _FailingAudit:
            def record_invoice_read(self,**event):
                raise RuntimeError("invoice read audit unavailable")
        self.service.audit_sink=_FailingAudit()
        with self.assertRaisesRegex(RuntimeError,"invoice read audit unavailable"):
            self.service.list_invoices(
                _actor("EMP-FIN","p-fin"),self.scope,
                purpose="reconcile the November receivables register",correlation_id="read-audit-failure")

    def test_invoice_list_fails_closed_instead_of_returning_a_truncated_register(self):
        for index in range(501):
            self.repo.create_invoice(self.draft(
                invoice_id=f"INV-{index:04d}", number=f"AR-2026-{index:04d}",
            ))
        with self.assertRaisesRegex(InvoiceServiceError, "no partial result"):
            self.service.list_invoices(
                _actor("EMP-FIN", "p-fin"), self.scope,
                purpose="complete invoice register review", correlation_id="invoice-overflow",
            )
        read_event = next(event for event in reversed(self.audit.events) if "purpose" in event)
        self.assertEqual(read_event["result_count"], 501)


if __name__=="__main__":
    unittest.main()
