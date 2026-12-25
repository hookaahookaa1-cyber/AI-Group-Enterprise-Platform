"""Shared SQLite/PostgreSQL conformance for calculation-input evidence mappings."""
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
from tia.provenance.models import (
    AnalysisInputEvidenceLink, AnalysisInputKind, FieldMappingState,
)
from tia.provenance.postgres_repository import (
    ANALYSIS_INPUT_EVIDENCE_POSTGRES_MIGRATIONS,
    PostgreSQLAnalysisInputEvidenceLinkRepository,
)
from tia.provenance.repository import (
    AnalysisInputEvidenceLinkAlreadyExists, AnalysisInputEvidenceLinkRepository,
)
from tia.provenance.sqlite_repository import SQLiteAnalysisInputEvidenceLinkRepository


def link(link_id="AIEL-001", *, business_id="BUS-TIA", offer_version=1, input_key="freight"):
    return AnalysisInputEvidenceLink(
        link_id=link_id,
        scope=Scope("GRP-001", company_id="COMP-001", business_id=business_id),
        offer_id="OFF-001",
        offer_version=offer_version,
        input_key=input_key,
        input_kind=AnalysisInputKind.FREIGHT,
        input_value_snapshot="100",
        evidence_id="EV-FREIGHT-001",
        source_locator="https://carrier.example/quote#freight",
        extraction_method="owner_reviewed_quote_field_mapping",
        linked_by="EMP-001",
        linked_at="2026-12-25T10:00:00Z",
        unit="per_tonne",
        currency="USD",
        base_currency="USD",
        state=FieldMappingState.MAPPING_REVIEWED,
        mapping_reviewed_by="EMP-001",
        mapping_reviewed_at="2026-12-25T10:01:00Z",
    )


class AnalysisInputEvidenceConformanceMixin:
    def test_repository_implements_provider_neutral_port(self):
        self.assertIsInstance(self.repository, AnalysisInputEvidenceLinkRepository)

    def test_append_and_exact_offer_version_readback(self):
        item = link()
        self.repository.add(item)
        self.assertEqual(
            self.repository.list_for_offer(
                "OFF-001", business_id="BUS-TIA", offer_version=1,
            ),
            (item,),
        )
        self.assertEqual(
            self.repository.list_for_offer(
                "OFF-001", business_id="BUS-TIA", offer_version=2,
            ),
            (),
        )

    def test_duplicate_link_identity_is_rejected_without_poisoning_transaction(self):
        item = link()
        self.repository.add(item)
        with self.assertRaises(AnalysisInputEvidenceLinkAlreadyExists):
            self.repository.add(item)
        self.assertTrue(self.transaction_is_active())
        self.assertEqual(
            self.repository.list_for_offer(
                "OFF-001", business_id="BUS-TIA", offer_version=1,
            ),
            (item,),
        )

    def test_one_evidence_mapping_per_input_and_offer_version(self):
        self.repository.add(link("AIEL-UNIQUE-001"))
        with self.assertRaises(AnalysisInputEvidenceLinkAlreadyExists):
            self.repository.add(link("AIEL-UNIQUE-002"))
        self.assertEqual(
            ("AIEL-UNIQUE-001",),
            tuple(item.link_id for item in self.repository.list_for_offer(
                "OFF-001", business_id="BUS-TIA", offer_version=1,
            )),
        )

    def test_business_offer_version_and_input_key_isolation(self):
        values = (
            link(),
            link("AIEL-002", business_id="BUS-OTHER"),
            link("AIEL-003", offer_version=2),
            link("AIEL-004", input_key="insurance"),
        )
        for item in values:
            self.repository.add(item)
        self.assertEqual(
            self.repository.list_for_offer("OFF-001", business_id="BUS-OTHER", offer_version=1),
            (values[1],),
        )
        self.assertEqual(
            self.repository.list_for_offer("OFF-001", business_id="BUS-TIA", offer_version=2),
            (values[2],),
        )
        self.assertEqual(
            self.repository.list_for_offer("OFF-001", business_id="BUS-TIA", offer_version=1),
            (values[0], values[3]),
        )

    def test_repository_never_commits_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        item = link("AIEL-ROLLBACK")
        self.repository.add(item)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        self.assertEqual(
            self.repository.list_for_offer("OFF-001", business_id="BUS-TIA", offer_version=1),
            (),
        )


class SQLiteAnalysisInputEvidenceConformanceTests(AnalysisInputEvidenceConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteAnalysisInputEvidenceLinkRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLAnalysisInputEvidenceConformanceTests(AnalysisInputEvidenceConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_analysis_input_evidence_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.analysis-input-evidence-links",
            ANALYSIS_INPUT_EVIDENCE_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLAnalysisInputEvidenceLinkRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
