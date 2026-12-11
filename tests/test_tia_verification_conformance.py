"""Shared SQLite/PostgreSQL conformance for criterion-level TIA verification checks."""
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
from tia.verification import (
    VerificationCheck, VerificationOutcome, VerificationRepository,
    VerificationAlreadyExists, SQLiteVerificationRepository,
    PostgreSQLVerificationRepository, VERIFICATION_POSTGRES_MIGRATIONS,
)


def check(check_id="VFY-001", *, business_id="BUS-A", reviewed_at="2026-12-01T10:00:00Z",
          outcome=VerificationOutcome.CONFIRMED, evidence_ids=("EV-001",)):
    return VerificationCheck(
        check_id=check_id, scope=Scope("GRP-001", "COMP-001", business_id),
        counterparty_id="CP-001", criterion_key="export_activity",
        outcome=outcome, evidence_ids=evidence_ids,
        rationale="Reviewer assessed the linked evidence; this is not legal certification.",
        reviewed_by="EMP-002", reviewed_at=reviewed_at,
    )


class VerificationConformanceMixin:
    def test_repository_port_round_trip_preserves_all_review_and_evidence_fields(self):
        item = check()
        self.repository.add(item)
        self.assertIsInstance(self.repository, VerificationRepository)
        self.assertEqual(self.repository.list_for_counterparty("CP-001", business_id="BUS-A"), (item,))

    def test_unverified_outcome_round_trips_without_evidence(self):
        item = check("VFY-UNVERIFIED", outcome=VerificationOutcome.UNVERIFIED, evidence_ids=())
        self.repository.add(item)
        self.assertEqual(self.repository.list_for_counterparty("CP-001", business_id="BUS-A"), (item,))

    def test_duplicate_check_id_maps_to_domain_error_and_business_isolation(self):
        item = check()
        self.repository.add(item)
        with self.assertRaises(VerificationAlreadyExists):
            self.repository.add(item)
        self.repository.add(check("VFY-OTHER", business_id="BUS-B"))
        self.assertEqual(
            self.repository.list_for_counterparty("CP-001", business_id="BUS-B"),
            (check("VFY-OTHER", business_id="BUS-B"),),
        )

    def test_history_order_and_limit_are_deterministic(self):
        older = check("VFY-001", reviewed_at="2026-12-01T09:00:00Z")
        newer = check("VFY-002", reviewed_at="2026-12-01T10:00:00Z")
        self.repository.add(older)
        self.repository.add(newer)
        self.assertEqual(self.repository.list_for_counterparty("CP-001", business_id="BUS-A", limit=1), (newer,))
        self.assertEqual(self.repository.list_for_counterparty("CP-001", business_id="BUS-A"), (newer, older))

    def test_repository_never_commits_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        item = check("VFY-ROLLBACK")
        self.repository.add(item)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        self.assertEqual(self.repository.list_for_counterparty("CP-001", business_id="BUS-A"), ())


class SQLiteVerificationConformanceTests(VerificationConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteVerificationRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLVerificationConformanceTests(VerificationConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_verification_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.verification", VERIFICATION_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLVerificationRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
