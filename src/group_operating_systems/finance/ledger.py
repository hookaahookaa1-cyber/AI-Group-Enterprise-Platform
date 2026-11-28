"""Provider-neutral double-entry accounting domain records.

This module supplies a jurisdiction-neutral management-ledger core. It does not
select an accounting basis, legal entity, tax treatment, or statutory chart.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from group_foundation.models import Scope


class AccountClass(StrEnum):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"


class AccountNormalSide(StrEnum):
    DEBIT = "debit"
    CREDIT = "credit"


class JournalStatus(StrEnum):
    DRAFT = "draft"
    POSTED = "posted"


@dataclass(frozen=True, slots=True)
class LedgerAccount:
    account_id: str
    scope: Scope
    code: str
    name: str
    account_class: AccountClass
    normal_side: AccountNormalSide
    created_by: str
    created_at: str
    parent_account_id: str | None = None
    active: bool = True
    postable: bool = True
    version: int = 1
    is_contra: bool = False

    def __post_init__(self):
        for key in ("account_id", "code", "name", "created_by", "created_at"):
            value = getattr(self, key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{key} is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("A Foundation scope is required")
        object.__setattr__(self, "account_class", AccountClass(self.account_class))
        object.__setattr__(self, "normal_side", AccountNormalSide(self.normal_side))
        if self.version != 1:
            raise ValueError("New ledger accounts start at version 1")
        if self.parent_account_id == self.account_id:
            raise ValueError("An account cannot be its own parent")
        if not isinstance(self.active, bool) or not isinstance(self.postable, bool):
            raise ValueError("Account state flags must be boolean")
        if not isinstance(self.is_contra, bool):
            raise ValueError("is_contra must be boolean")
        expected = (
            AccountNormalSide.DEBIT
            if self.account_class in {AccountClass.ASSET, AccountClass.EXPENSE}
            else AccountNormalSide.CREDIT
        )
        if self.is_contra:
            expected = AccountNormalSide.CREDIT if expected == AccountNormalSide.DEBIT else AccountNormalSide.DEBIT
        if self.normal_side != expected:
            raise ValueError("Normal side conflicts with the account class/contra designation")


@dataclass(frozen=True, slots=True)
class JournalLine:
    account_id: str
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")
    description: str = ""
    cost_center_ref: str | None = None
    project_ref: str | None = None

    def __post_init__(self):
        if not isinstance(self.account_id, str) or not self.account_id.strip():
            raise ValueError("Journal line account_id is required")
        for key in ("debit", "credit"):
            value = getattr(self, key)
            if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
                raise ValueError(f"{key} must be a finite non-negative Decimal")
        if (self.debit > 0) == (self.credit > 0):
            raise ValueError("Each journal line must contain exactly one positive debit or credit")
        if not isinstance(self.description, str):
            raise ValueError("Line description must be text")


@dataclass(frozen=True, slots=True)
class JournalEntry:
    journal_id: str
    scope: Scope
    entry_date: str
    currency: str
    memo: str
    created_by: str
    created_at: str
    lines: tuple[JournalLine, ...]
    evidence_refs: tuple[str, ...]
    idempotency_key: str
    correlation_id: str
    status: JournalStatus = JournalStatus.DRAFT
    posted_by: str | None = None
    posted_at: str | None = None
    approval_ref: str | None = None
    reversal_of: str | None = None
    version: int = 1

    def __post_init__(self):
        for key in ("journal_id", "entry_date", "currency", "memo", "created_by",
                    "created_at", "idempotency_key", "correlation_id"):
            value = getattr(self, key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{key} is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("A Foundation scope is required")
        if len(self.currency) != 3 or self.currency.upper() != self.currency or not self.currency.isalpha():
            raise ValueError("currency must be a three-letter uppercase code")
        if not isinstance(self.lines, tuple) or len(self.lines) < 2:
            raise ValueError("A journal requires at least two lines")
        if any(not isinstance(line, JournalLine) for line in self.lines):
            raise TypeError("Journal lines must be JournalLine records")
        if sum((line.debit for line in self.lines), Decimal("0")) != sum(
            (line.credit for line in self.lines), Decimal("0")
        ):
            raise ValueError("Journal debits must equal credits")
        if sum((line.debit + line.credit for line in self.lines), Decimal("0")) <= 0:
            raise ValueError("A journal cannot have a zero total")
        if not isinstance(self.evidence_refs, tuple) or not self.evidence_refs:
            raise ValueError("At least one evidence reference is required")
        if any(not isinstance(ref, str) or not ref.strip() for ref in self.evidence_refs):
            raise ValueError("Evidence references must be non-empty")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("Evidence references must be unique")
        object.__setattr__(self, "status", JournalStatus(self.status))
        if self.version < 1:
            raise ValueError("Journal version must be positive")
        if self.status == JournalStatus.POSTED and not all((self.posted_by, self.posted_at, self.approval_ref)):
            raise ValueError("Posted journals require poster, timestamp and approval evidence")


@dataclass(frozen=True, slots=True)
class TrialBalanceLine:
    account_id: str
    account_code: str
    account_name: str
    account_class: AccountClass
    debit_total: Decimal
    credit_total: Decimal
    net_debit: Decimal
    net_credit: Decimal


@dataclass(frozen=True, slots=True)
class TrialBalance:
    scope: Scope
    period_start: str
    period_end: str
    currency: str
    lines: tuple[TrialBalanceLine, ...]
    total_debits: Decimal
    total_credits: Decimal

    def __post_init__(self):
        if self.total_debits != self.total_credits:
            raise ValueError("Trial balance must balance")
