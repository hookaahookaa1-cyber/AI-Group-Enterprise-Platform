"""Batch acceptance cases for the D06 double-entry management ledger.

These tests are prepared for the single final enterprise batch run. They are
intentionally not executed during the department build programme.
"""
import sqlite3
import unittest
from dataclasses import replace
from decimal import Decimal

from group_foundation.models import Scope
from group_operating_systems.finance.ledger import (
    AccountClass, AccountNormalSide, JournalEntry, JournalLine, JournalStatus, LedgerAccount,
)
from group_operating_systems.finance.ledger_repository import (
    LedgerConflict, LedgerInvariantError, SQLiteAccountingRepository,
)


class DoubleEntryLedgerAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.repo = SQLiteAccountingRepository(self.db)
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        self.cash = LedgerAccount("ACC-CASH", self.scope, "1000", "Cash",
            AccountClass.ASSET, AccountNormalSide.DEBIT, "EMP-003", "2026-11-28T00:00:00Z")
        self.expense = LedgerAccount("ACC-EXP", self.scope, "6000", "Operating expense",
            AccountClass.EXPENSE, AccountNormalSide.DEBIT, "EMP-003", "2026-11-28T00:00:00Z")
        self.revenue = LedgerAccount("ACC-REV", self.scope, "4000", "Revenue",
            AccountClass.REVENUE, AccountNormalSide.CREDIT, "EMP-003", "2026-11-28T00:00:00Z")
        for account in (self.cash, self.expense, self.revenue):
            self.repo.create_account(account)

    def tearDown(self):
        self.db.close()

    def journal(self, journal_id="JRN-001", *, debit="50.00", credit="50.00", key="IDEM-001"):
        return JournalEntry(
            journal_id, self.scope, "2026-11-28", "USD", "Record operating expense",
            "EMP-003", "2026-11-28T10:00:00Z",
            (JournalLine(self.expense.account_id, Decimal(debit), Decimal("0")),
             JournalLine(self.cash.account_id, Decimal("0"), Decimal(credit))),
            ("fixture://invoice/001",), key, "CORR-001")

    def posted(self, journal):
        self.repo.create_journal(journal)
        posted = replace(journal, status=JournalStatus.POSTED, posted_by="EMP-001",
            posted_at="2026-11-28T11:00:00Z", approval_ref="APR-001", version=2)
        return self.repo.save_journal(posted, expected_version=1)

    def test_balanced_journal_persists_and_trial_balance_balances(self):
        journal = self.journal()
        self.repo.create_journal(journal)
        self.posted(journal)
        trial = self.repo.trial_balance(self.scope, period_start="2026-11-01",
            period_end="2026-11-30", currency="USD")
        self.assertEqual(trial.total_debits, Decimal("50.00"))
        self.assertEqual(trial.total_credits, Decimal("50.00"))
        self.assertEqual(self.repo.get_journal("JRN-001").status, JournalStatus.POSTED)

    def test_unbalanced_journal_is_rejected_at_domain_boundary(self):
        with self.assertRaisesRegex(ValueError, "debits must equal credits"):
            self.journal(credit="49.99")

    def test_float_amounts_are_not_accepted(self):
        with self.assertRaisesRegex(ValueError, "Decimal"):
            JournalLine("ACC-CASH", 10.0, Decimal("0"))

    def test_account_normal_side_must_match_account_class(self):
        with self.assertRaisesRegex(ValueError, "Normal side"):
            LedgerAccount("ACC-BAD", self.scope, "9000", "Bad asset",
                AccountClass.ASSET, AccountNormalSide.CREDIT, "EMP-003", "2026-11-28T00:00:00Z")

    def test_journal_cannot_post_to_another_business_account(self):
        other_scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-002")
        other = LedgerAccount("ACC-OTHER", other_scope, "1000", "Other cash",
            AccountClass.ASSET, AccountNormalSide.DEBIT, "EMP-003", "2026-11-28T00:00:00Z")
        self.repo.create_account(other)
        bad = replace(self.journal(), lines=(
            JournalLine(self.expense.account_id, Decimal("50"), Decimal("0")),
            JournalLine(other.account_id, Decimal("0"), Decimal("50"))))
        with self.assertRaises(LedgerInvariantError):
            self.repo.create_journal(bad)

    def test_idempotency_key_reuse_with_changed_payload_is_rejected(self):
        first = self.journal()
        self.repo.create_journal(first)
        changed = replace(first, journal_id="JRN-OTHER", memo="Different memo")
        with self.assertRaises(LedgerConflict):
            self.repo.create_journal(changed)

    def test_posted_journal_is_immutable(self):
        journal = self.journal()
        self.posted(journal)
        altered = replace(journal, status=JournalStatus.DRAFT, memo="Altered", version=3)
        with self.assertRaises(LedgerInvariantError):
            self.repo.save_journal(altered, expected_version=2)

    def test_reversal_must_exactly_negate_posted_journal(self):
        original = self.journal()
        self.posted(original)
        reversal = JournalEntry(
            "JRN-REV-001", self.scope, "2026-11-29", "USD", "Reverse original",
            "EMP-003", "2026-11-29T10:00:00Z",
            (JournalLine(self.expense.account_id, Decimal("0"), Decimal("50")),
             JournalLine(self.cash.account_id, Decimal("50"), Decimal("0"))),
            ("fixture://reversal/001",), "IDEM-REV-001", "CORR-REV-001",
            reversal_of="JRN-001")
        self.repo.create_journal(reversal)
        invalid = replace(reversal, journal_id="JRN-REV-002", idempotency_key="IDEM-REV-002",
            lines=(JournalLine(self.expense.account_id, Decimal("0"), Decimal("49")),
                   JournalLine(self.cash.account_id, Decimal("49"), Decimal("0"))))
        with self.assertRaises(LedgerInvariantError):
            self.repo.create_journal(invalid)

    def test_trial_balance_isolated_by_exact_business_scope(self):
        self.posted(self.journal())
        other = Scope("GRP-001", company_id="CO-001", business_id="BUS-002")
        trial = self.repo.trial_balance(other, period_start="2026-11-01",
            period_end="2026-11-30", currency="USD")
        self.assertEqual(trial.total_debits, Decimal("0"))
        self.assertEqual(trial.total_credits, Decimal("0"))


    def test_authorized_trial_balance_read_is_audited_at_application_boundary(self):
        from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
        from group_operating_systems.finance.ledger_service import SQLiteAccountingApplicationService

        class _Context:
            def verify(self,context): return context
        class _Authorizer:
            def require_scope(self,employee,permission,scope):
                if employee!="EMP-003" or permission!="p.ledger.read" or scope!=self_scope:
                    raise PermissionError("ledger read denied")
        class _Audit:
            def __init__(self): self.events=[]
            def record_accounting_event(self,**event): self.events.append(event)

        self.posted(self.journal())
        self_scope=self.scope
        audit=_Audit()
        service=SQLiteAccountingApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),repository=self.repo,
            approval_verifier=object(),audit_sink=audit,transaction_context=lambda:self.db,
            permission_refs={"account.create":"p.account.create","account.read":"p.account.read",
                "journal.create":"p.journal.create","journal.post":"p.journal.post",
                "ledger.read":"p.ledger.read"},clock=lambda:"2026-11-28T12:00:00Z")
        actor=TrustedRequestContext(
            principal=TrustedPrincipal(principal_id="principal-finance",employee_id="EMP-003",
                issuer="https://synthetic.invalid",subject="principal-finance"),
            authenticated_at="2026-11-28T10:00:00+00:00",
            authentication_method="synthetic_test_fixture",expires_at=1795860000,
            session_id="session:EMP-003")
        result=service.read_trial_balance(actor,self.scope,period_start="2026-11-01",
            period_end="2026-11-30",currency="USD",correlation_id="ledger-read-001")
        self.assertEqual(result.total_debits,Decimal("50.00"))
        self.assertEqual(result.total_credits,Decimal("50.00"))
        self.assertEqual(len(audit.events),1)
        self.assertEqual(audit.events[0]["action"],"ledger.trial_balance.read")
        self.assertEqual(audit.events[0]["scope"],self.scope)
        self.assertEqual(audit.events[0]["correlation_id"],"ledger-read-001")

    def test_trial_balance_read_denial_occurs_before_audit(self):
        from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
        from group_operating_systems.finance.ledger_service import SQLiteAccountingApplicationService

        class _Context:
            def verify(self,context): return context
        class _Deny:
            def require_scope(self,employee,permission,scope):
                raise PermissionError("ledger read denied")
        class _Audit:
            def __init__(self): self.events=[]
            def record_accounting_event(self,**event): self.events.append(event)

        audit=_Audit()
        service=SQLiteAccountingApplicationService(
            context_verifier=_Context(),authorizer=_Deny(),repository=self.repo,
            approval_verifier=object(),audit_sink=audit,transaction_context=lambda:self.db,
            permission_refs={"account.create":"p.account.create","account.read":"p.account.read",
                "journal.create":"p.journal.create","journal.post":"p.journal.post",
                "ledger.read":"p.ledger.read"},clock=lambda:"2026-11-28T12:00:00Z")
        actor=TrustedRequestContext(
            principal=TrustedPrincipal(principal_id="principal-finance",employee_id="EMP-003",
                issuer="https://synthetic.invalid",subject="principal-finance"),
            authenticated_at="2026-11-28T10:00:00+00:00",
            authentication_method="synthetic_test_fixture",expires_at=1795860000,
            session_id="session:EMP-003")
        with self.assertRaisesRegex(PermissionError,"ledger read denied"):
            service.read_trial_balance(actor,self.scope,period_start="2026-11-01",
                period_end="2026-11-30",currency="USD",correlation_id="ledger-read-denied")
        self.assertEqual(audit.events,[])


    def test_trial_balance_audit_failure_is_propagated(self):
        from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
        from group_operating_systems.finance.ledger_service import SQLiteAccountingApplicationService

        class _Context:
            def verify(self,context): return context
        class _Authorizer:
            def require_scope(self,employee,permission,scope):
                if employee!="EMP-003" or permission!="p.ledger.read" or scope!=self_scope:
                    raise PermissionError("ledger read denied")
        class _FailingAudit:
            def record_accounting_event(self,**event):
                raise RuntimeError("ledger read audit unavailable")

        self.posted(self.journal())
        self_scope=self.scope
        service=SQLiteAccountingApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),repository=self.repo,
            approval_verifier=object(),audit_sink=_FailingAudit(),transaction_context=lambda:self.db,
            permission_refs={"account.create":"p.account.create","account.read":"p.account.read",
                "journal.create":"p.journal.create","journal.post":"p.journal.post",
                "ledger.read":"p.ledger.read"},clock=lambda:"2026-11-28T12:00:00Z")
        actor=TrustedRequestContext(
            principal=TrustedPrincipal(principal_id="principal-finance",employee_id="EMP-003",
                issuer="https://synthetic.invalid",subject="principal-finance"),
            authenticated_at="2026-11-28T10:00:00+00:00",
            authentication_method="synthetic_test_fixture",expires_at=1795860000,
            session_id="session:EMP-003")
        with self.assertRaisesRegex(RuntimeError,"ledger read audit unavailable"):
            service.read_trial_balance(actor,self.scope,period_start="2026-11-01",
                period_end="2026-11-30",currency="USD",correlation_id="ledger-read-audit-failure")


if __name__ == "__main__":
    unittest.main()
