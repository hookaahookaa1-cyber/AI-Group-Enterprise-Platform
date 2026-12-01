import json
import sqlite3
import tempfile
import unittest
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied, SchemaMigrationVerificationError,
)
from group_foundation.models import Scope
from group_operating_systems.finance.ledger import (
    AccountClass, AccountNormalSide, JournalEntry, JournalLine, JournalStatus, LedgerAccount,
)
from group_operating_systems.finance.ledger_repository import SQLiteAccountingRepository


SCOPE = Scope("GROUP-LEDGER", company_id="COMP-LEDGER", business_id="BUS-LEDGER")


def account_records():
    return (
        LedgerAccount("ACC-CASH", SCOPE, "1000", "Cash", AccountClass.ASSET,
                      AccountNormalSide.DEBIT, "EMP-FINANCE", "2026-11-28T00:00:00Z"),
        LedgerAccount("ACC-EXPENSE", SCOPE, "6000", "Expense", AccountClass.EXPENSE,
                      AccountNormalSide.DEBIT, "EMP-FINANCE", "2026-11-28T00:00:00Z"),
    )


def journal_record():
    return JournalEntry(
        "JRN-LEDGER-001", SCOPE, "2026-11-28", "USD", "Operating expense",
        "EMP-FINANCE", "2026-11-28T10:00:00Z",
        (
            JournalLine("ACC-EXPENSE", Decimal("10.000000000000000001"), Decimal("0")),
            JournalLine("ACC-CASH", Decimal("0"), Decimal("10.000000000000000001")),
        ),
        ("evidence://ledger/001",), "IDEM-LEDGER-001", "CORR-LEDGER-001",
    )


def posted_journal():
    draft = journal_record()
    return replace(
        draft, status=JournalStatus.POSTED, posted_by="EMP-APPROVER",
        posted_at="2026-11-28T11:00:00Z", approval_ref="APR-LEDGER-001", version=2,
    )


def create_legacy_tables(connection, *, account_unique=True, journal_unique=True):
    account_constraint = (
        ", UNIQUE(group_id, company_id, business_id, code)" if account_unique else ""
    )
    journal_constraint = ", UNIQUE(idempotency_key)" if journal_unique else ""
    connection.execute(
        f"""
        CREATE TABLE group_ledger_accounts (
            account_id TEXT PRIMARY KEY, group_id TEXT NOT NULL, company_id TEXT,
            business_id TEXT, code TEXT NOT NULL, version INTEGER NOT NULL,
            account_json TEXT NOT NULL {account_constraint}
        )
        """
    )
    connection.execute(
        f"""
        CREATE TABLE group_ledger_journals (
            journal_id TEXT PRIMARY KEY, group_id TEXT NOT NULL, company_id TEXT,
            business_id TEXT, entry_date TEXT NOT NULL, status TEXT NOT NULL,
            idempotency_key TEXT NOT NULL, version INTEGER NOT NULL,
            journal_json TEXT NOT NULL {journal_constraint}
        )
        """
    )


def insert_legacy_records(connection, *, account_json_override=None, journal_json_override=None):
    accounts = account_records()
    for account in accounts:
        raw = account_json_override if account.account_id == "ACC-CASH" and account_json_override is not None else SQLiteAccountingRepository._account_json(account)
        connection.execute(
            "INSERT INTO group_ledger_accounts VALUES (?,?,?,?,?,?,?)",
            (account.account_id, SCOPE.group_id, SCOPE.company_id, SCOPE.business_id,
             account.code, account.version, raw),
        )
    journal = posted_journal()
    raw = journal_json_override if journal_json_override is not None else SQLiteAccountingRepository._journal_json(journal)
    connection.execute(
        "INSERT INTO group_ledger_journals VALUES (?,?,?,?,?,?,?,?,?)",
        (journal.journal_id, SCOPE.group_id, SCOPE.company_id, SCOPE.business_id,
         journal.entry_date, journal.status.value, journal.idempotency_key, journal.version, raw),
    )


class DoubleEntryLedgerMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_uses_versioned_schema_and_preserves_decimal_after_reopen(self):
        repository = SQLiteAccountingRepository(self.connection)
        for account in account_records():
            repository.create_account(account)
        draft = journal_record()
        repository.create_journal(draft)
        repository.save_journal(posted_journal(), expected_version=1)
        self.connection.commit()
        self.assertEqual(
            self.connection.execute(
                "SELECT version FROM ai_group_schema_migrations "
                "WHERE component='group_operating_systems.double_entry_ledger'"
            ).fetchall(),
            [(1,)],
        )
        self.connection.close()

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ledger.sqlite"
            first = sqlite3.connect(path)
            repo = SQLiteAccountingRepository(first)
            for account in account_records():
                repo.create_account(account)
            repo.create_journal(journal_record())
            repo.save_journal(posted_journal(), expected_version=1)
            first.commit()
            first.close()

            second = sqlite3.connect(path)
            reopened = SQLiteAccountingRepository(second)
            journal = reopened.get_journal("JRN-LEDGER-001")
            self.assertEqual(journal.lines[0].debit, Decimal("10.000000000000000001"))
            trial = reopened.trial_balance(
                SCOPE, period_start="2026-11-01", period_end="2026-11-30", currency="USD",
            )
            self.assertEqual(trial.total_debits, Decimal("10.000000000000000001"))
            self.assertEqual(trial.total_credits, Decimal("10.000000000000000001"))
            second.close()

    def test_matching_legacy_tables_are_adopted_without_rewriting_json(self):
        create_legacy_tables(self.connection)
        insert_legacy_records(self.connection)
        before_accounts = self.connection.execute(
            "SELECT account_id, account_json FROM group_ledger_accounts ORDER BY account_id"
        ).fetchall()
        before_journals = self.connection.execute(
            "SELECT journal_id, journal_json FROM group_ledger_journals"
        ).fetchall()
        self.connection.commit()

        repository = SQLiteAccountingRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT account_id, account_json FROM group_ledger_accounts ORDER BY account_id"
            ).fetchall(),
            before_accounts,
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT journal_id, journal_json FROM group_ledger_journals"
            ).fetchall(),
            before_journals,
        )
        self.assertEqual(repository.get_journal("JRN-LEDGER-001"), posted_journal())

    def test_missing_account_code_unique_constraint_fails_closed(self):
        create_legacy_tables(self.connection, account_unique=False)
        insert_legacy_records(self.connection)
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteAccountingRepository(self.connection)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_missing_journal_idempotency_unique_constraint_fails_closed(self):
        create_legacy_tables(self.connection, journal_unique=False)
        insert_legacy_records(self.connection)
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteAccountingRepository(self.connection)

    def test_malformed_account_json_fails_closed_without_rewriting(self):
        create_legacy_tables(self.connection)
        insert_legacy_records(self.connection, account_json_override="{broken")
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteAccountingRepository(self.connection)
        self.assertEqual(
            self.connection.execute(
                "SELECT account_json FROM group_ledger_accounts WHERE account_id='ACC-CASH'"
            ).fetchone()[0],
            "{broken",
        )

    def test_relational_account_identity_mismatch_fails_closed(self):
        create_legacy_tables(self.connection)
        bad = json.loads(SQLiteAccountingRepository._account_json(account_records()[0]))
        bad["scope"]["business_id"] = "BUSINESS-OTHER"
        insert_legacy_records(self.connection, account_json_override=json.dumps(bad))
        self.connection.commit()
        with self.assertRaisesRegex(SchemaMigrationVerificationError, "relational identity"):
            SQLiteAccountingRepository(self.connection)

    def test_exact_decimal_imbalance_in_legacy_journal_fails_closed(self):
        create_legacy_tables(self.connection)
        bad = json.loads(SQLiteAccountingRepository._journal_json(posted_journal()))
        bad["lines"][1]["credit"] = "10.000000000000000002"
        insert_legacy_records(self.connection, journal_json_override=json.dumps(bad))
        self.connection.commit()
        with self.assertRaisesRegex(SchemaMigrationVerificationError, "Decimal"):
            SQLiteAccountingRepository(self.connection)

    def test_journal_cannot_reference_account_outside_its_scope(self):
        create_legacy_tables(self.connection)
        accounts = account_records()
        repository_json = [SQLiteAccountingRepository._account_json(a) for a in accounts]
        for account in accounts:
            self.connection.execute(
                "INSERT INTO group_ledger_accounts VALUES (?,?,?,?,?,?,?)",
                (account.account_id, SCOPE.group_id, SCOPE.company_id, SCOPE.business_id,
                 account.code, account.version, SQLiteAccountingRepository._account_json(account)),
            )
        other_scope = Scope("GROUP-LEDGER", company_id="COMP-LEDGER", business_id="BUSINESS-OTHER")
        other = LedgerAccount("ACC-OTHER", other_scope, "1000", "Other cash",
            AccountClass.ASSET, AccountNormalSide.DEBIT, "EMP-FINANCE", "2026-11-28T00:00:00Z")
        self.connection.execute(
            "INSERT INTO group_ledger_accounts VALUES (?,?,?,?,?,?,?)",
            (other.account_id, other_scope.group_id, other_scope.company_id, other_scope.business_id,
             other.code, other.version, SQLiteAccountingRepository._account_json(other)),
        )
        bad = replace(posted_journal(), lines=(
            JournalLine("ACC-EXPENSE", Decimal("10"), Decimal("0")),
            JournalLine("ACC-OTHER", Decimal("0"), Decimal("10")),
        ))
        self.connection.execute(
            "INSERT INTO group_ledger_journals VALUES (?,?,?,?,?,?,?,?,?)",
            (bad.journal_id, SCOPE.group_id, SCOPE.company_id, SCOPE.business_id,
             bad.entry_date, bad.status.value, bad.idempotency_key, bad.version,
             SQLiteAccountingRepository._journal_json(bad)),
        )
        self.connection.commit()
        with self.assertRaisesRegex(SchemaMigrationVerificationError, "cross-scope"):
            SQLiteAccountingRepository(self.connection)

    def test_multiple_direct_reversals_fail_closed(self):
        create_legacy_tables(self.connection)
        for account in account_records():
            self.connection.execute(
                "INSERT INTO group_ledger_accounts VALUES (?,?,?,?,?,?,?)",
                (account.account_id, SCOPE.group_id, SCOPE.company_id, SCOPE.business_id,
                 account.code, account.version, SQLiteAccountingRepository._account_json(account)),
            )
        original = posted_journal()
        self.connection.execute(
            "INSERT INTO group_ledger_journals VALUES (?,?,?,?,?,?,?,?,?)",
            (original.journal_id, SCOPE.group_id, SCOPE.company_id, SCOPE.business_id,
             original.entry_date, original.status.value, original.idempotency_key, original.version,
             SQLiteAccountingRepository._journal_json(original)),
        )
        for suffix in ("A", "B"):
            reversal = JournalEntry(
                "REV-" + suffix, SCOPE, "2026-11-29", "USD", "Reverse",
                "EMP-FINANCE", "2026-11-29T10:00:00Z",
                (
                    JournalLine("ACC-EXPENSE", Decimal("0"), Decimal("10.000000000000000001")),
                    JournalLine("ACC-CASH", Decimal("10.000000000000000001"), Decimal("0")),
                ),
                ("evidence://reversal/" + suffix,), "IDEM-REV-" + suffix,
                "CORR-REV-" + suffix, reversal_of=original.journal_id,
            )
            self.connection.execute(
                "INSERT INTO group_ledger_journals VALUES (?,?,?,?,?,?,?,?,?)",
                (reversal.journal_id, SCOPE.group_id, SCOPE.company_id, SCOPE.business_id,
                 reversal.entry_date, reversal.status.value, reversal.idempotency_key,
                 reversal.version, SQLiteAccountingRepository._journal_json(reversal)),
            )
        self.connection.commit()
        with self.assertRaisesRegex(SchemaMigrationVerificationError, "multiple direct reversals"):
            SQLiteAccountingRepository(self.connection)

    def test_schema_drift_is_detected(self):
        SQLiteAccountingRepository(self.connection)
        self.connection.execute("ALTER TABLE group_ledger_accounts ADD COLUMN unexpected TEXT")
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteAccountingRepository(self.connection)

    def test_existing_migration_verifies_inside_caller_owned_transaction(self):
        SQLiteAccountingRepository(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        SQLiteAccountingRepository(self.connection)
        self.assertTrue(self.connection.in_transaction)
        self.connection.rollback()

    def test_first_adoption_inside_caller_transaction_is_rejected_without_mutation(self):
        create_legacy_tables(self.connection)
        insert_legacy_records(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteAccountingRepository(self.connection)
        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()


if __name__ == "__main__":
    unittest.main()
