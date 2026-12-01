import sqlite3
import tempfile
import unittest
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from group_foundation.models import Scope
from group_operating_systems.finance.invoicing import (
    InvoiceKind,
    InvoiceLine,
    InvoiceRecord,
    InvoiceStatus,
    SettlementRecord,
    SettlementStatus,
)
from group_operating_systems.finance.invoice_repository import (
    InvoiceRecordConflict,
    InvoiceRecordNotFound,
    SQLiteInvoiceRepository,
)


SCOPE = Scope("GROUP-INVOICE", company_id="COMP-INVOICE", business_id="BUS-INVOICE")


def make_invoice(invoice_id="INV-MIGRATION-001", invoice_number="AR-MIGRATION-001"):
    return InvoiceRecord(
        invoice_id=invoice_id,
        scope=SCOPE,
        legal_entity_ref="LEGAL-ENTITY-001",
        jurisdiction_code="EG",
        counterparty_ref="CUSTOMER-001",
        invoice_number=invoice_number,
        kind=InvoiceKind.RECEIVABLE,
        issue_date="2026-11-28",
        due_date="2026-12-28",
        currency="EGP",
        lines=(
            InvoiceLine(
                "LINE-001", "Consulting services", Decimal("1.00"), Decimal("100.00"),
                "ACCOUNT-REVENUE", "STANDARD",
            ),
        ),
        source_document_ref="document://invoice/source-001",
        prepared_by="EMP-FINANCE",
        created_at="2026-11-28T10:00:00Z",
        status=InvoiceStatus.POSTED,
        tax_rule_ref="TAX-RULE-EG-001",
        tax_amount=Decimal("20.00"),
        tax_calculation_ref="tax-calculation://001",
        reviewed_by="EMP-FINANCE-REVIEWER",
        reviewed_at="2026-11-28T11:00:00Z",
        approval_ref="APR-INVOICE-001",
        journal_ref="JOURNAL-001",
    )


def make_settlement(invoice, settlement_id="SET-MIGRATION-001", external_reference="BANK-REF-001"):
    return SettlementRecord(
        settlement_id=settlement_id,
        invoice_id=invoice.invoice_id,
        scope=invoice.scope,
        amount=Decimal("50.000000000000000001"),
        currency=invoice.currency,
        settled_at="2026-11-29T10:00:00Z",
        external_reference=external_reference,
        evidence_ref="evidence://bank/settlement-001",
        recorded_by="EMP-FINANCE",
        created_at="2026-11-29T10:05:00Z",
    )


def create_legacy_tables(connection, *, invoice_unique=True, settlement_unique=True):
    invoice_constraint = (
        "UNIQUE(group_id,company_id,business_id,legal_entity_ref,counterparty_ref,invoice_number,kind)"
        if invoice_unique else ""
    )
    settlement_constraint = (
        "UNIQUE(invoice_id,external_reference)" if settlement_unique else ""
    )
    connection.execute(
        f"""
        CREATE TABLE group_finance_invoices (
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
            {invoice_constraint}
        )
        """
    )
    connection.execute(
        f"""
        CREATE TABLE group_finance_settlements (
            settlement_id TEXT PRIMARY KEY,
            invoice_id TEXT NOT NULL,
            group_id TEXT NOT NULL,
            company_id TEXT,
            business_id TEXT,
            external_reference TEXT NOT NULL,
            status TEXT NOT NULL,
            version INTEGER NOT NULL,
            settlement_json TEXT NOT NULL,
            {settlement_constraint}
        )
        """
    )


class SQLiteInvoiceRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_round_trip_and_unique_invoice_settlement_identity(self):
        repository = SQLiteInvoiceRepository(self.connection)
        invoice = make_invoice()
        settlement = make_settlement(invoice)
        repository.create_invoice(invoice)
        repository.create_settlement(settlement)
        self.assertEqual(repository.get_invoice(invoice.invoice_id), invoice)
        self.assertEqual(repository.get_settlement(settlement.settlement_id), settlement)
        self.assertEqual(repository.list_settlements(invoice.invoice_id), (settlement,))
        with self.assertRaises(InvoiceRecordConflict):
            repository.create_invoice(make_invoice("INV-DUPLICATE", invoice.invoice_number))
        with self.assertRaises(InvoiceRecordConflict):
            repository.create_settlement(make_settlement(invoice, "SET-DUPLICATE", settlement.external_reference))
        self.assertEqual(
            self.connection.execute(
                "SELECT version FROM ai_group_schema_migrations "
                "WHERE component='group_operating_systems.invoices_and_settlements'"
            ).fetchall(),
            [(1,)],
        )

    def test_matching_legacy_invoice_and_settlement_tables_are_adopted_without_rewriting(self):
        create_legacy_tables(self.connection)
        invoice = make_invoice()
        settlement = make_settlement(invoice)
        invoice_raw = SQLiteInvoiceRepository._invoice_json(invoice)
        settlement_raw = SQLiteInvoiceRepository._settlement_json(settlement)
        self.connection.execute(
            "INSERT INTO group_finance_invoices VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                invoice.invoice_id, invoice.scope.group_id, invoice.scope.company_id,
                invoice.scope.business_id, invoice.legal_entity_ref, invoice.counterparty_ref,
                invoice.invoice_number, invoice.kind.value, invoice.status.value,
                invoice.version, invoice_raw,
            ),
        )
        self.connection.execute(
            "INSERT INTO group_finance_settlements VALUES (?,?,?,?,?,?,?,?,?)",
            (
                settlement.settlement_id, settlement.invoice_id, settlement.scope.group_id,
                settlement.scope.company_id, settlement.scope.business_id,
                settlement.external_reference, settlement.status.value, settlement.version,
                settlement_raw,
            ),
        )
        self.connection.commit()

        repository = SQLiteInvoiceRepository(self.connection)

        self.assertEqual(repository.get_invoice(invoice.invoice_id), invoice)
        self.assertEqual(repository.get_settlement(settlement.settlement_id), settlement)
        self.assertEqual(
            self.connection.execute(
                "SELECT invoice_json FROM group_finance_invoices WHERE invoice_id=?",
                (invoice.invoice_id,),
            ).fetchone()[0],
            invoice_raw,
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT settlement_json FROM group_finance_settlements WHERE settlement_id=?",
                (settlement.settlement_id,),
            ).fetchone()[0],
            settlement_raw,
        )

    def test_missing_invoice_business_unique_constraint_fails_closed(self):
        create_legacy_tables(self.connection, invoice_unique=False)
        invoice = make_invoice()
        self.connection.execute(
            "INSERT INTO group_finance_invoices VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                invoice.invoice_id, invoice.scope.group_id, invoice.scope.company_id,
                invoice.scope.business_id, invoice.legal_entity_ref, invoice.counterparty_ref,
                invoice.invoice_number, invoice.kind.value, invoice.status.value,
                invoice.version, SQLiteInvoiceRepository._invoice_json(invoice),
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteInvoiceRepository(self.connection)

        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM group_finance_invoices").fetchone()[0],
            1,
        )
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_missing_settlement_unique_constraint_fails_closed(self):
        create_legacy_tables(self.connection, settlement_unique=False)
        invoice = make_invoice()
        settlement = make_settlement(invoice)
        self.connection.execute(
            "INSERT INTO group_finance_invoices VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                invoice.invoice_id, invoice.scope.group_id, invoice.scope.company_id,
                invoice.scope.business_id, invoice.legal_entity_ref, invoice.counterparty_ref,
                invoice.invoice_number, invoice.kind.value, invoice.status.value,
                invoice.version, SQLiteInvoiceRepository._invoice_json(invoice),
            ),
        )
        self.connection.execute(
            "INSERT INTO group_finance_settlements VALUES (?,?,?,?,?,?,?,?,?)",
            (
                settlement.settlement_id, settlement.invoice_id, settlement.scope.group_id,
                settlement.scope.company_id, settlement.scope.business_id,
                settlement.external_reference, settlement.status.value, settlement.version,
                SQLiteInvoiceRepository._settlement_json(settlement),
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteInvoiceRepository(self.connection)

    def test_malformed_invoice_or_settlement_json_fails_closed(self):
        create_legacy_tables(self.connection)
        self.connection.execute(
            """
            INSERT INTO group_finance_invoices
                (invoice_id, group_id, company_id, business_id, legal_entity_ref, counterparty_ref,
                 invoice_number, kind, status, version, invoice_json)
            VALUES ('BROKEN', 'g', NULL, NULL, 'ENTITY', 'CUSTOMER', 'INV-1', 'receivable', 'draft', 1, '{broken')
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteInvoiceRepository(self.connection)

        self.assertEqual(
            self.connection.execute(
                "SELECT invoice_json FROM group_finance_invoices WHERE invoice_id='BROKEN'"
            ).fetchone()[0],
            "{broken",
        )

    def test_relational_scope_mismatch_fails_closed(self):
        create_legacy_tables(self.connection)
        invoice = make_invoice()
        self.connection.execute(
            "INSERT INTO group_finance_invoices VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                invoice.invoice_id, "GROUP-OTHER", invoice.scope.company_id,
                invoice.scope.business_id, invoice.legal_entity_ref, invoice.counterparty_ref,
                invoice.invoice_number, invoice.kind.value, invoice.status.value,
                invoice.version, SQLiteInvoiceRepository._invoice_json(invoice),
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteInvoiceRepository(self.connection)

    def test_orphan_or_wrong_scope_settlement_fails_closed(self):
        create_legacy_tables(self.connection)
        invoice = make_invoice()
        settlement = make_settlement(invoice)
        self.connection.execute(
            "INSERT INTO group_finance_settlements VALUES (?,?,?,?,?,?,?,?,?)",
            (
                settlement.settlement_id, "MISSING-INVOICE", settlement.scope.group_id,
                settlement.scope.company_id, settlement.scope.business_id,
                settlement.external_reference, settlement.status.value, settlement.version,
                SQLiteInvoiceRepository._settlement_json(settlement),
            ),
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteInvoiceRepository(self.connection)

    def test_schema_drift_in_either_table_is_detected(self):
        SQLiteInvoiceRepository(self.connection)
        self.connection.execute("ALTER TABLE group_finance_settlements ADD COLUMN unexpected TEXT")
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteInvoiceRepository(self.connection)

    def test_constructor_verifies_only_inside_caller_owned_transaction(self):
        repository = SQLiteInvoiceRepository(self.connection)
        invoice = make_invoice()
        self.connection.commit()
        self.connection.execute("BEGIN")
        repository.create_invoice(invoice)

        verified = SQLiteInvoiceRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(verified.get_invoice(invoice.invoice_id), invoice)
        self.connection.rollback()
        with self.assertRaises(InvoiceRecordNotFound):
            repository.get_invoice(invoice.invoice_id)

    def test_first_time_adoption_is_rejected_inside_caller_transaction_without_mutation(self):
        create_legacy_tables(self.connection)
        self.connection.commit()
        self.connection.execute("BEGIN")
        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteInvoiceRepository(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())
        self.connection.rollback()

    def test_invoice_and_settlement_updates_rollback_as_one_unit(self):
        repository = SQLiteInvoiceRepository(self.connection)
        invoice = make_invoice()
        settlement = make_settlement(invoice)
        repository.create_invoice(invoice)
        repository.create_settlement(settlement)
        verified = replace(
            settlement, status=SettlementStatus.VERIFIED,
            verified_by="EMP-REVIEWER", verified_at="2026-11-30T10:00:00Z", version=2,
        )
        partially_settled = replace(
            invoice, status=InvoiceStatus.PARTIALLY_SETTLED,
            settled_amount=settlement.amount, version=2,
        )
        self.connection.execute("BEGIN")
        repository.save_settlement(verified, expected_version=1)
        repository.save_invoice(partially_settled, expected_version=1)
        self.connection.rollback()

        self.assertEqual(repository.get_settlement(settlement.settlement_id), settlement)
        self.assertEqual(repository.get_invoice(invoice.invoice_id), invoice)

    def test_verified_settlement_and_invoice_state_survive_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invoice-settlements.sqlite"
            first = sqlite3.connect(path)
            repository = SQLiteInvoiceRepository(first)
            invoice = make_invoice()
            settlement = make_settlement(invoice)
            repository.create_invoice(invoice)
            repository.create_settlement(settlement)
            verified = replace(
                settlement, status=SettlementStatus.VERIFIED,
                verified_by="EMP-REVIEWER", verified_at="2026-11-30T10:00:00Z", version=2,
            )
            partially_settled = replace(
                invoice, status=InvoiceStatus.PARTIALLY_SETTLED,
                settled_amount=settlement.amount, version=2,
            )
            repository.save_settlement(verified, expected_version=1)
            repository.save_invoice(partially_settled, expected_version=1)
            first.commit()
            first.close()

            second = sqlite3.connect(path)
            reopened = SQLiteInvoiceRepository(second)
            self.assertEqual(reopened.get_invoice(invoice.invoice_id), partially_settled)
            self.assertEqual(reopened.get_settlement(settlement.settlement_id), verified)
            self.assertEqual(reopened.get_invoice(invoice.invoice_id).settled_amount, Decimal("50.000000000000000001"))
            second.close()


if __name__ == "__main__":
    unittest.main()
