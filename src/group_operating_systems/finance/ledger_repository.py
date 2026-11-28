"""SQLite reference persistence for the double-entry management ledger."""
from __future__ import annotations

import json
import sqlite3
from decimal import Decimal

from group_foundation.models import Scope
from .ledger import (
    AccountClass, AccountNormalSide, JournalEntry, JournalLine, JournalStatus,
    LedgerAccount, TrialBalance, TrialBalanceLine,
)


class LedgerRepositoryError(RuntimeError): pass
class LedgerDuplicate(LedgerRepositoryError): pass
class LedgerNotFound(LedgerRepositoryError): pass
class LedgerConflict(LedgerRepositoryError): pass
class LedgerInvariantError(LedgerRepositoryError): pass


class SQLiteAccountingRepository:
    """Caller-managed transaction; posted journal rows are immutable."""

    def __init__(self, connection: sqlite3.Connection):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed SQLite connection is required")
        self.connection = connection
        connection.execute("""CREATE TABLE IF NOT EXISTS group_ledger_accounts (
            account_id TEXT PRIMARY KEY, group_id TEXT NOT NULL, company_id TEXT,
            business_id TEXT, code TEXT NOT NULL, version INTEGER NOT NULL,
            account_json TEXT NOT NULL, UNIQUE(group_id, company_id, business_id, code))""")
        connection.execute("""CREATE TABLE IF NOT EXISTS group_ledger_journals (
            journal_id TEXT PRIMARY KEY, group_id TEXT NOT NULL, company_id TEXT,
            business_id TEXT, entry_date TEXT NOT NULL, status TEXT NOT NULL,
            idempotency_key TEXT NOT NULL UNIQUE, version INTEGER NOT NULL,
            journal_json TEXT NOT NULL)""")

    @staticmethod
    def _scope(data):
        return Scope(data["group_id"], company_id=data.get("company_id"), business_id=data.get("business_id"))

    @classmethod
    def _account_json(cls, a):
        return json.dumps({
            "account_id":a.account_id,"scope":{"group_id":a.scope.group_id,"company_id":a.scope.company_id,"business_id":a.scope.business_id},
            "code":a.code,"name":a.name,"account_class":a.account_class.value,"normal_side":a.normal_side.value,
            "created_by":a.created_by,"created_at":a.created_at,"parent_account_id":a.parent_account_id,
            "active":a.active,"postable":a.postable,"version":a.version,"is_contra":a.is_contra},sort_keys=True,separators=(",",":"))

    @classmethod
    def _account_from(cls, raw):
        d=json.loads(raw); s=d["scope"]
        return LedgerAccount(d["account_id"],Scope(s["group_id"],company_id=s.get("company_id"),business_id=s.get("business_id")),
            d["code"],d["name"],AccountClass(d["account_class"]),AccountNormalSide(d["normal_side"]),
            d["created_by"],d["created_at"],d.get("parent_account_id"),d["active"],d["postable"],d["version"],d.get("is_contra",False))

    @classmethod
    def _journal_json(cls, j):
        return json.dumps({
            "journal_id":j.journal_id,"scope":{"group_id":j.scope.group_id,"company_id":j.scope.company_id,"business_id":j.scope.business_id},
            "entry_date":j.entry_date,"currency":j.currency,"memo":j.memo,"created_by":j.created_by,"created_at":j.created_at,
            "lines":[{"account_id":x.account_id,"debit":str(x.debit),"credit":str(x.credit),"description":x.description,
                "cost_center_ref":x.cost_center_ref,"project_ref":x.project_ref} for x in j.lines],
            "evidence_refs":list(j.evidence_refs),"idempotency_key":j.idempotency_key,"correlation_id":j.correlation_id,
            "status":j.status.value,"posted_by":j.posted_by,"posted_at":j.posted_at,"approval_ref":j.approval_ref,
            "reversal_of":j.reversal_of,"version":j.version},sort_keys=True,separators=(",",":"))

    @classmethod
    def _journal_from(cls, raw):
        d=json.loads(raw); s=d["scope"]
        return JournalEntry(d["journal_id"],Scope(s["group_id"],company_id=s.get("company_id"),business_id=s.get("business_id")),
            d["entry_date"],d["currency"],d["memo"],d["created_by"],d["created_at"],
            tuple(JournalLine(x["account_id"],Decimal(x["debit"]),Decimal(x["credit"]),x["description"],x.get("cost_center_ref"),x.get("project_ref")) for x in d["lines"]),
            tuple(d["evidence_refs"]),d["idempotency_key"],d["correlation_id"],JournalStatus(d["status"]),
            d.get("posted_by"),d.get("posted_at"),d.get("approval_ref"),d.get("reversal_of"),d["version"])

    def create_account(self, account: LedgerAccount):
        if not isinstance(account, LedgerAccount): raise TypeError("account must be LedgerAccount")
        if account.parent_account_id:
            parent = self.get_account(account.parent_account_id)
            if parent.scope != account.scope or parent.postable:
                raise LedgerInvariantError("Parent account must be in the same scope and non-postable")
        try:
            self.connection.execute("INSERT INTO group_ledger_accounts VALUES (?,?,?,?,?,?,?)",
                (account.account_id,account.scope.group_id,account.scope.company_id,account.scope.business_id,
                 account.code,account.version,self._account_json(account)))
        except sqlite3.IntegrityError as exc: raise LedgerDuplicate(account.account_id) from exc
        return account

    def get_account(self, account_id):
        row=self.connection.execute("SELECT account_json FROM group_ledger_accounts WHERE account_id=?",(account_id,)).fetchone()
        if row is None: raise LedgerNotFound(account_id)
        return self._account_from(row[0])

    def list_accounts(self, scope: Scope):
        rows=self.connection.execute("""SELECT account_json FROM group_ledger_accounts
            WHERE group_id=? AND company_id IS ? AND business_id IS ? ORDER BY code""",
            (scope.group_id,scope.company_id,scope.business_id)).fetchall()
        return tuple(self._account_from(x[0]) for x in rows)

    def create_journal(self, journal: JournalEntry):
        if not isinstance(journal, JournalEntry) or journal.status != JournalStatus.DRAFT or journal.version != 1:
            raise ValueError("New journals must be draft version 1")
        existing=self.connection.execute("SELECT journal_json FROM group_ledger_journals WHERE idempotency_key=?",(journal.idempotency_key,)).fetchone()
        if existing:
            prior=self._journal_from(existing[0])
            if prior != journal: raise LedgerConflict("Idempotency key reused with different journal content")
            return prior
        for line in journal.lines:
            account=self.get_account(line.account_id)
            if account.scope != journal.scope or not account.active or not account.postable:
                raise LedgerInvariantError("Journal account is inactive, non-postable or outside exact scope")
        if journal.reversal_of:
            original = self.get_journal(journal.reversal_of)
            if original.status != JournalStatus.POSTED or original.scope != journal.scope or original.currency != journal.currency:
                raise LedgerInvariantError("A reversal must reference a posted journal in the same scope and currency")
            expected = tuple(sorted(((line.account_id, line.credit, line.debit, line.description, line.cost_center_ref, line.project_ref) for line in original.lines), key=lambda item: (item[0], str(item[1]), str(item[2]), item[3])))
            actual = tuple(sorted(((line.account_id, line.debit, line.credit, line.description, line.cost_center_ref, line.project_ref) for line in journal.lines), key=lambda item: (item[0], str(item[1]), str(item[2]), item[3])))
            if expected != actual:
                raise LedgerInvariantError("Reversal lines must exactly negate the original journal")
            if journal.entry_date < original.entry_date:
                raise LedgerInvariantError("A reversal cannot predate its original journal")
            existing_rows = self.connection.execute(
                "SELECT journal_json FROM group_ledger_journals WHERE group_id=? AND company_id IS ? AND business_id IS ?",
                (journal.scope.group_id, journal.scope.company_id, journal.scope.business_id),
            ).fetchall()
            if any(self._journal_from(row[0]).reversal_of == original.journal_id for row in existing_rows):
                raise LedgerInvariantError("An original journal can have only one direct reversal")
        try:
            self.connection.execute("INSERT INTO group_ledger_journals VALUES (?,?,?,?,?,?,?,?,?)",
                (journal.journal_id,journal.scope.group_id,journal.scope.company_id,journal.scope.business_id,
                 journal.entry_date,journal.status.value,journal.idempotency_key,journal.version,self._journal_json(journal)))
        except sqlite3.IntegrityError as exc: raise LedgerDuplicate(journal.journal_id) from exc
        return journal

    def get_journal(self, journal_id):
        row=self.connection.execute("SELECT journal_json FROM group_ledger_journals WHERE journal_id=?",(journal_id,)).fetchone()
        if row is None: raise LedgerNotFound(journal_id)
        return self._journal_from(row[0])

    def save_journal(self, journal: JournalEntry, *, expected_version: int):
        existing=self.get_journal(journal.journal_id)
        if existing.status != JournalStatus.DRAFT:
            raise LedgerInvariantError("Posted journals are immutable; use a separately approved reversal")
        if journal.scope != existing.scope or journal.created_by != existing.created_by or journal.idempotency_key != existing.idempotency_key:
            raise LedgerInvariantError("Journal ownership and scope are immutable")
        if journal.version != expected_version + 1:
            raise ValueError("Journal version must increment exactly once")
        cur=self.connection.execute("""UPDATE group_ledger_journals SET status=?,version=?,journal_json=?
            WHERE journal_id=? AND version=? AND status='draft'""",
            (journal.status.value,journal.version,self._journal_json(journal),journal.journal_id,expected_version))
        if cur.rowcount != 1: raise LedgerConflict(journal.journal_id)
        return journal

    def list_journals(self, scope: Scope, *, period_start: str, period_end: str):
        rows=self.connection.execute("""SELECT journal_json FROM group_ledger_journals
            WHERE group_id=? AND company_id IS ? AND business_id IS ? AND entry_date BETWEEN ? AND ?
            ORDER BY entry_date,journal_id""",
            (scope.group_id,scope.company_id,scope.business_id,period_start,period_end)).fetchall()
        return tuple(self._journal_from(x[0]) for x in rows)

    def trial_balance(self, scope: Scope, *, period_start: str, period_end: str, currency: str):
        accounts=self.list_accounts(scope)
        totals={a.account_id:[Decimal("0"),Decimal("0")] for a in accounts}
        for journal in self.list_journals(scope,period_start=period_start,period_end=period_end):
            if journal.status != JournalStatus.POSTED or journal.currency != currency: continue
            for line in journal.lines:
                if line.account_id not in totals: raise LedgerInvariantError("Posted journal references unknown scoped account")
                totals[line.account_id][0]+=line.debit; totals[line.account_id][1]+=line.credit
        lines=[]
        for account in accounts:
            debit,credit=totals[account.account_id]
            net=debit-credit
            lines.append(TrialBalanceLine(account.account_id,account.code,account.name,account.account_class,
                debit,credit,max(net,Decimal("0")),max(-net,Decimal("0"))))
        return TrialBalance(scope,period_start,period_end,currency,tuple(lines),
            sum((x.debit_total for x in lines),Decimal("0")),sum((x.credit_total for x in lines),Decimal("0")))
