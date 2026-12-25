"""Shared SQLite/PostgreSQL conformance for persisted Offer fact/evidence mappings."""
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
from tia.provenance.models import FieldMappingState, OfferFactEvidenceLink, OfferFactKey
from tia.provenance.postgres_repository import (
    OFFER_FACT_EVIDENCE_POSTGRES_MIGRATIONS,
    PostgreSQLOfferFactEvidenceLinkRepository,
)
from tia.provenance.repository import (
    OfferFactEvidenceLinkAlreadyExists, OfferFactEvidenceLinkRepository,
)
from tia.provenance.sqlite_repository import SQLiteOfferFactEvidenceLinkRepository


def link(link_id="OFL-001", *, business_id="BUS-TIA", offer_version=1):
    return OfferFactEvidenceLink(
        link_id=link_id,
        scope=Scope("GRP-001", company_id="COMP-001", business_id=business_id),
        offer_id="OFF-001",
        offer_version=offer_version,
        fact_key=OfferFactKey.PRICE,
        fact_value_snapshot="1250.00",
        evidence_id="EV-001",
        source_locator="https://example.org/offer",
        extraction_method="manual_document_review",
        linked_by="EMP-001",
        linked_at="2026-11-27T10:30:00Z",
        state=FieldMappingState.MAPPING_REVIEWED,
        mapping_reviewed_by="EMP-001",
        mapping_reviewed_at="2026-11-27T10:31:00Z",
    )


class OfferFactEvidenceConformanceMixin:
    def test_repository_implements_provider_neutral_port(self):
        self.assertIsInstance(self.repository, OfferFactEvidenceLinkRepository)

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

    def test_duplicate_link_identity_rejected_without_poisoning_transaction(self):
        item = link()
        self.repository.add(item)
        with self.assertRaises(OfferFactEvidenceLinkAlreadyExists):
            self.repository.add(item)
        self.assertTrue(self.transaction_is_active())
        self.assertEqual(
            self.repository.list_for_offer(
                "OFF-001", business_id="BUS-TIA", offer_version=1,
            ),
            (item,),
        )

    def test_business_scope_isolation_and_version_isolation(self):
        first = link()
        other_business = link("OFL-002", business_id="BUS-OTHER")
        next_version = link("OFL-003", offer_version=2)
        for item in (first, other_business, next_version):
            self.repository.add(item)
        self.assertEqual(
            self.repository.list_for_offer("OFF-001", business_id="BUS-OTHER", offer_version=1),
            (other_business,),
        )
        self.assertEqual(
            self.repository.list_for_offer("OFF-001", business_id="BUS-TIA", offer_version=2),
            (next_version,),
        )

    def test_repository_never_commits_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        item = link("OFL-ROLLBACK")
        self.repository.add(item)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        self.assertEqual(
            self.repository.list_for_offer("OFF-001", business_id="BUS-TIA", offer_version=1),
            (),
        )


class SQLiteOfferFactEvidenceConformanceTests(OfferFactEvidenceConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteOfferFactEvidenceLinkRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLOfferFactEvidenceConformanceTests(OfferFactEvidenceConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_offer_fact_links_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.offer-fact-evidence-links", OFFER_FACT_EVIDENCE_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLOfferFactEvidenceLinkRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
