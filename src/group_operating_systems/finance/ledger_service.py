"""Authorized application service for the double-entry management ledger."""
from __future__ import annotations

from dataclasses import replace
from typing import Callable
from group_foundation.trusted_identity import TrustedRequestContext
from .ledger import JournalEntry, JournalStatus, LedgerAccount
from .ledger_repository import SQLiteAccountingRepository


class AccountingServiceError(RuntimeError): pass


class SQLiteAccountingApplicationService:
    def __init__(self, *, context_verifier, authorizer, repository: SQLiteAccountingRepository,
                 approval_verifier, audit_sink, transaction_context: Callable[[], object],
                 permission_refs: dict[str,str], clock: Callable[[],str]):
        required={"account.create","account.read","journal.create","journal.post","ledger.read"}
        if not isinstance(permission_refs,dict) or set(permission_refs)!=required:
            raise ValueError("Exact accounting permission references are required")
        if not callable(transaction_context) or not callable(clock):
            raise TypeError("Transaction context and clock are required")
        self.context_verifier=context_verifier; self.authorizer=authorizer; self.repository=repository
        self.approval_verifier=approval_verifier; self.audit_sink=audit_sink
        self.transaction_context=transaction_context; self.permission_refs=dict(permission_refs); self.clock=clock

    def _trusted(self, context):
        if not isinstance(context,TrustedRequestContext): raise AccountingServiceError("Trusted context required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext): raise AccountingServiceError("Invalid trusted context")
        return trusted

    def _authorize(self, trusted, key, scope):
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs[key],scope)

    def create_account(self, context, account: LedgerAccount):
        trusted=self._trusted(context); self._authorize(trusted,"account.create",account.scope)
        if account.created_by != trusted.principal.employee_id:
            raise AccountingServiceError("Account creator must match authenticated employee")
        with self.transaction_context():
            saved=self.repository.create_account(account)
            self.audit_sink.record_accounting_event(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=account.scope,action="account.created",
                resource_id=account.account_id,version=account.version,correlation_id="account:"+account.account_id)
        return saved

    def create_journal(self, context, journal: JournalEntry):
        trusted=self._trusted(context); self._authorize(trusted,"journal.create",journal.scope)
        if journal.created_by != trusted.principal.employee_id:
            raise AccountingServiceError("Journal creator must match authenticated employee")
        with self.transaction_context():
            saved=self.repository.create_journal(journal)
            self.audit_sink.record_accounting_event(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=journal.scope,action="journal.draft_created",
                resource_id=journal.journal_id,version=journal.version,correlation_id=journal.correlation_id)
        return saved

    def post_journal(self, context, journal_id: str, *, expected_version: int,
                     approval_ref: str, correlation_id: str):
        trusted=self._trusted(context)
        journal=self.repository.get_journal(journal_id)
        self._authorize(trusted,"journal.post",journal.scope)
        if journal.status != JournalStatus.DRAFT or journal.version != expected_version:
            raise AccountingServiceError("Journal is not the expected draft version")
        if not self.approval_verifier.verify_approved_request(
            approval_ref,resource_id=journal_id,scope=journal.scope,action="accounting.journal.post"):
            raise AccountingServiceError("A separately verified approval is required to post a journal")
        posted=replace(journal,status=JournalStatus.POSTED,posted_by=trusted.principal.employee_id,
            posted_at=self.clock(),approval_ref=approval_ref,version=journal.version+1)
        with self.transaction_context():
            saved=self.repository.save_journal(posted,expected_version=expected_version)
            self.audit_sink.record_accounting_event(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=journal.scope,action="journal.posted",
                resource_id=journal_id,version=saved.version,correlation_id=correlation_id)
        return saved

    def read_trial_balance(self, context, scope, *, period_start, period_end, currency, correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"ledger.read",scope)
        with self.transaction_context():
            result=self.repository.trial_balance(scope,period_start=period_start,period_end=period_end,currency=currency)
            self.audit_sink.record_accounting_event(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=scope,action="ledger.trial_balance.read",
                resource_id=period_start+":"+period_end,version=1,correlation_id=correlation_id)
        return result
