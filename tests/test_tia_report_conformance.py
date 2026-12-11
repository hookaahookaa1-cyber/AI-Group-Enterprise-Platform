"""Shared SQLite/PostgreSQL conformance for immutable TIA reports."""
import os
import sqlite3
import unittest
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")
try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from group_foundation.models import Scope
from tia.reporting import (
    ReportSection, TIAReport, TIAReportRepository,
    TIAReportAlreadyExists, TIAReportNotFound,
    SQLiteTIAReportRepository, PostgreSQLTIAReportRepository,
    TIA_REPORT_POSTGRES_MIGRATIONS,
)


def report(report_id="RPT-001", *, business_id="BUS-A", generated_at="2026-12-01T10:00:00Z"):
    scope = Scope("GRP-001", "CO-001", business_id)
    sections = (
        ReportSection("1. Trade Request", "Request REQ-001; product details preserved."),
        ReportSection("6. Supplier Offers", "OFF-001 — USD 1,250/tonne CIF Shanghai.", ("EV-001",)),
        ReportSection("8. Risk Review", "HOLD_FOR_CLARIFICATION; reviewer EMP-002.", ("EV-002",)),
        ReportSection("10. Open Items & Limitations", "- Confirm TOTOX requirement."),
    )
    markdown = (
        "# TIA Commercial Intelligence Report — Test Request\n\n"
        "Request: REQ-001 | Business: " + business_id + "\n\n"
        + "\n\n".join(f"## {item.heading}\n\n{item.body}" for item in sections)
    )
    return TIAReport(
        report_id=report_id, request_id="REQ-001", scope=scope,
        generated_by="EMP-001", generated_at=generated_at,
        title="TIA Commercial Intelligence Report — Test Request",
        sections=sections,
        counterparty_ids=("CP-001",),
        discovery_candidate_ids=("DCR-001",),
        rfq_ids=("RFQ-001",),
        offer_ids=("OFF-001",),
        verification_check_ids=("VFY-001",),
        analysis_ids=("ANL-001",),
        risk_review_ids=("RISK-001",),
        evidence_ids=("EV-001", "EV-002"),
        open_items=("Confirm TOTOX requirement.", "Confirm payment terms."),
        limitations=("Not legal or regulatory certification.", "No commercial commitment is authorized."),
        markdown=markdown,
    )


class ReportConformanceMixin:
    def test_port_round_trip_preserves_all_structured_fields_and_rendered_markdown(self):
        item = report()
        self.repository.add(item)
        self.assertIsInstance(self.repository, TIAReportRepository)
        self.assertEqual(self.repository.get_for_business(item.report_id, business_id="BUS-A"), item)

    def test_duplicate_id_maps_to_domain_error_and_scope_isolation(self):
        item = report()
        self.repository.add(item)
        with self.assertRaises(TIAReportAlreadyExists):
            self.repository.add(item)
        with self.assertRaises(TIAReportNotFound):
            self.repository.get_for_business(item.report_id, business_id="BUS-B")
        self.repository.add(report("RPT-B", business_id="BUS-B"))
        self.assertEqual(self.repository.list_for_request("REQ-001", business_id="BUS-B"), (report("RPT-B", business_id="BUS-B"),))

    def test_report_history_is_deterministic_and_bounded(self):
        older = report("RPT-001", generated_at="2026-12-01T09:00:00Z")
        newer = report("RPT-002", generated_at="2026-12-01T10:00:00Z")
        self.repository.add(older)
        self.repository.add(newer)
        self.assertEqual(self.repository.list_for_request("REQ-001", business_id="BUS-A", limit=1), (newer,))
        self.assertEqual(self.repository.list_for_request("REQ-001", business_id="BUS-A"), (newer, older))

    def test_repository_never_commits_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        item = report("RPT-ROLLBACK")
        self.repository.add(item)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        with self.assertRaises(TIAReportNotFound):
            self.repository.get_for_business(item.report_id, business_id="BUS-A")


class SQLiteReportConformanceTests(ReportConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteTIAReportRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLReportConformanceTests(ReportConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_reports_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.reports", TIA_REPORT_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLTIAReportRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
