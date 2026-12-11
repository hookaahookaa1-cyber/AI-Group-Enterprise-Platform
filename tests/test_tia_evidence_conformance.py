"""Shared SQLite/PostgreSQL conformance for TIA evidence associations."""
import os
import sqlite3
import unittest
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")
try:
    import psycopg
except ImportError:  # pragma: no cover - optional dependency
    psycopg = None

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from group_foundation.models import Scope
from tia.evidence import (
    TIA_EVIDENCE_POSTGRES_MIGRATIONS,
    ClaimAssessment,
    EvidenceAlreadyExists,
    EvidenceClassification,
    EvidenceItem,
    EvidenceNotFound,
    EvidencePolarity,
    PostgreSQLTIAEvidenceRepository,
    SQLiteTIAEvidenceRepository,
    TIAEvidenceRepository,
)


def evidence(evidence_id="EV-001", *, business_id="BUS-TIA", collected_at="2026-11-27T08:30:00Z", polarity=EvidencePolarity.SUPPORTS):
    return EvidenceItem(
        evidence_id=evidence_id,
        scope=Scope("GRP-001", company_id="COMP-001", business_id=business_id),
        subject_type="counterparty",
        subject_id="CP-001",
        claim_key="exports_fish_oil",
        source_url="https://example.org/export-profile",
        source_name=f"Official company profile {evidence_id}",
        collected_at=collected_at,
        observation=f"Source observation {evidence_id}",
        polarity=polarity,
        source_published_at="2026-10-01",
        source_context="Company export capabilities page",
    )


def assessment(assessment_id="ASM-001", *, evidence_ids=("EV-001",), assessed_at="2026-11-27T08:40:00Z", business_id="BUS-TIA"):
    return ClaimAssessment(
        assessment_id=assessment_id,
        scope=Scope("GRP-001", company_id="COMP-001", business_id=business_id),
        subject_type="counterparty",
        subject_id="CP-001",
        claim_key="exports_fish_oil",
        classification=EvidenceClassification.UNVERIFIED,
        evidence_ids=evidence_ids,
        rationale="A source is recorded; independent corroboration and eligibility checks remain open.",
        assessed_by="EMP-002",
        assessed_at=assessed_at,
    )


class EvidenceConformanceMixin:
    def test_repository_implements_provider_neutral_port(self):
        self.assertIsInstance(self.repository, TIAEvidenceRepository)

    def test_source_and_assessment_round_trip(self):
        item = evidence()
        self.repository.add_evidence(item)
        self.assertEqual(self.repository.get_evidence("EV-001", business_id="BUS-TIA"), item)
        record = assessment()
        self.repository.add_assessment(record)
        self.assertEqual(
            self.repository.list_assessments(
                business_id="BUS-TIA", subject_type="counterparty",
                subject_id="CP-001", claim_key="exports_fish_oil",
            ),
            (record,),
        )

    def test_assessment_cannot_reference_evidence_from_another_business(self):
        self.repository.add_evidence(evidence(business_id="BUS-OTHER"))
        with self.assertRaises(EvidenceNotFound):
            self.repository.add_assessment(assessment(business_id="BUS-TIA"))

    def test_evidence_read_is_business_scoped(self):
        self.repository.add_evidence(evidence())
        with self.assertRaises(EvidenceNotFound):
            self.repository.get_evidence("EV-001", business_id="BUS-OTHER")

    def test_duplicate_evidence_and_assessment_ids_are_rejected(self):
        item = evidence()
        self.repository.add_evidence(item)
        with self.assertRaises(EvidenceAlreadyExists):
            self.repository.add_evidence(item)
        self.assertTrue(self.transaction_is_active())
        self.assertEqual(self.repository.get_evidence("EV-001", business_id="BUS-TIA"), item)
        record = assessment()
        self.repository.add_assessment(record)
        with self.assertRaises(EvidenceAlreadyExists):
            self.repository.add_assessment(record)
        self.assertTrue(self.transaction_is_active())
        self.assertEqual(
            self.repository.list_assessments(
                business_id="BUS-TIA", subject_type="counterparty",
                subject_id="CP-001", claim_key="exports_fish_oil",
            ),
            (record,),
        )

    def test_assessment_classification_does_not_change_when_new_source_is_added(self):
        self.repository.add_evidence(evidence())
        record = assessment()
        self.repository.add_assessment(record)
        self.repository.add_evidence(evidence(
            "EV-002", collected_at="2026-11-27T08:45:00Z",
            polarity=EvidencePolarity.CONTRADICTS,
        ))
        latest = self.repository.list_assessments(
            business_id="BUS-TIA", subject_type="counterparty",
            subject_id="CP-001", claim_key="exports_fish_oil",
        )
        self.assertEqual(latest[0].classification, EvidenceClassification.UNVERIFIED)

    def test_subject_evidence_listing_is_deterministic_limited_and_business_scoped(self):
        older = evidence("EV-001", collected_at="2026-11-27T08:30:00Z")
        newer = evidence("EV-002", collected_at="2026-11-27T08:45:00Z")
        other = evidence("EV-003", business_id="BUS-OTHER", collected_at="2026-11-27T09:00:00Z")
        for item in (older, other, newer):
            self.repository.add_evidence(item)
        self.assertEqual(
            self.repository.list_for_subject(
                "CP-001", business_id="BUS-TIA", limit=1,
            ),
            (newer,),
        )
        self.assertEqual(
            self.repository.list_for_subject("CP-001", business_id="BUS-TIA"),
            (newer, older),
        )

    def test_assessment_listing_is_ordered_and_claim_scoped(self):
        self.repository.add_evidence(evidence())
        first = assessment("ASM-001", assessed_at="2026-11-27T08:40:00Z")
        second = assessment("ASM-002", assessed_at="2026-11-27T08:50:00Z")
        self.repository.add_assessment(first)
        self.repository.add_assessment(second)
        self.assertEqual(
            self.repository.list_assessments(
                business_id="BUS-TIA", subject_type="counterparty",
                subject_id="CP-001", claim_key="exports_fish_oil", limit=1,
            ),
            (second,),
        )
        self.assertEqual(
            self.repository.list_assessments(
                business_id="BUS-OTHER", subject_type="counterparty",
                subject_id="CP-001", claim_key="exports_fish_oil",
            ),
            (),
        )

    def test_repository_never_commits_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        item = evidence("EV-ROLLBACK")
        self.repository.add_evidence(item)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        with self.assertRaises(EvidenceNotFound):
            self.repository.get_evidence("EV-ROLLBACK", business_id="BUS-TIA")


class SQLiteEvidenceConformanceTests(EvidenceConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteTIAEvidenceRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLEvidenceConformanceTests(EvidenceConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_evidence_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.evidence-associations", TIA_EVIDENCE_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLTIAEvidenceRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
