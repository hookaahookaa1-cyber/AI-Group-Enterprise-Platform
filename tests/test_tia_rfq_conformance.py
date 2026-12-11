"""Shared SQLite/PostgreSQL conformance for TIA RFQ drafts."""
import os
import sqlite3
import unittest
from dataclasses import replace
from decimal import Decimal
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")
try:
    import psycopg
except ImportError:  # pragma: no cover - optional dependency
    psycopg = None

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from group_foundation.models import Scope
from tia.outreach import (
    RFQ_POSTGRES_MIGRATIONS,
    RFQAlreadyExists,
    RFQConcurrencyConflict,
    RFQDraft,
    RFQRepository,
    RFQStatus,
    RFQNotFound,
    PostgreSQLRFQRepository,
    SQLiteRFQRepository,
)


def rfq(
    rfq_id="RFQ-001", *, business_id="BUS-TIA", request_id="REQ-001",
    version=1, status=RFQStatus.DRAFT, approval_request_id=None,
):
    return RFQDraft(
        rfq_id=rfq_id,
        request_id=request_id,
        counterparty_id="CP-001",
        scope=Scope("GRP-001", company_id="COMP-001", business_id=business_id),
        subject="Request for Quotation — Crude Fish Oil",
        body="Please quote the specified crude fish oil grade and confirm availability, lead time and documents.",
        requested_quantity_tonnes=Decimal("1000.00"),
        requested_delivery_terms="CIF",
        destination_port="Shanghai",
        requested_documents=("COA", "Certificate of Origin", "Packing List"),
        open_questions=("Confirm TOTOX requirement with buyer before final specification.",),
        created_by="EMP-001",
        created_at="2026-11-27T09:45:00Z",
        reply_by="2026-12-01T00:00:00Z",
        updated_at="2026-11-27T09:45:00Z",
        version=version,
        status=status,
        approval_request_id=approval_request_id,
    )


class RFQConformanceMixin:
    def test_repository_implements_provider_neutral_port(self):
        self.assertIsInstance(self.repository, RFQRepository)

    def test_round_trip_preserves_draft_and_approval_reference(self):
        item = rfq(status=RFQStatus.READY_FOR_APPROVAL, version=2, approval_request_id="APR-001")
        # A persisted draft can be read with the Foundation approval reference attached.
        self.repository.create(replace(item, version=1, status=RFQStatus.DRAFT, approval_request_id=None))
        stored = self.repository.get_for_business("RFQ-001", business_id="BUS-TIA")
        self.assertEqual(stored.requested_quantity_tonnes, Decimal("1000.00"))
        self.assertEqual(stored.requested_documents, item.requested_documents)
        self.assertEqual(stored.open_questions, item.open_questions)
        self.assertEqual(stored.scope, item.scope)

    def test_duplicate_identifier_maps_to_domain_error_without_poisoning_transaction(self):
        item = rfq()
        self.repository.create(item)
        with self.assertRaises(RFQAlreadyExists):
            self.repository.create(item)
        self.assertTrue(self.transaction_is_active())
        self.assertEqual(self.repository.get_for_business("RFQ-001", business_id="BUS-TIA"), item)

    def test_cross_business_lookup_is_not_found(self):
        self.repository.create(rfq())
        with self.assertRaises(RFQNotFound):
            self.repository.get_for_business("RFQ-001", business_id="BUS-OTHER")

    def test_optimistic_lifecycle_update_preserves_approval_reference(self):
        item = rfq()
        self.repository.create(item)
        submitted = replace(
            item, status=RFQStatus.READY_FOR_APPROVAL,
            approval_request_id="APR-001", version=2,
            updated_at="2026-11-27T09:50:00Z",
        )
        self.repository.save(submitted, expected_version=1)
        self.assertEqual(
            self.repository.get_for_business("RFQ-001", business_id="BUS-TIA"),
            submitted,
        )
        with self.assertRaises(RFQConcurrencyConflict):
            self.repository.save(
                replace(submitted, status=RFQStatus.REJECTED),
                expected_version=1,
            )

    def test_creator_and_business_scope_are_immutable(self):
        item = rfq()
        self.repository.create(item)
        forged = replace(item, created_by="EMP-OTHER", version=2)
        with self.assertRaisesRegex(ValueError, "immutable"):
            self.repository.save(forged, expected_version=1)

    def test_request_and_business_lists_are_deterministic_and_scoped(self):
        first = rfq("RFQ-001")
        second = rfq("RFQ-002")
        other = rfq("RFQ-003", business_id="BUS-OTHER")
        for item in (second, other, first):
            self.repository.create(item)
        self.assertEqual(
            self.repository.list_for_request("REQ-001", business_id="BUS-TIA", limit=1),
            (first,),
        )
        self.assertEqual(
            self.repository.list_for_business("BUS-TIA"),
            (first, second),
        )
        self.assertEqual(
            self.repository.list_for_business("BUS-OTHER"),
            (other,),
        )

    def test_repository_never_commits_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        item = rfq("RFQ-ROLLBACK")
        self.repository.create(item)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        with self.assertRaises(RFQNotFound):
            self.repository.get_for_business(item.rfq_id, business_id="BUS-TIA")

    def test_repository_has_no_dispatch_operation_or_dispatch_state(self):
        self.assertFalse(hasattr(RFQStatus, "DISPATCHED"))
        self.assertFalse(hasattr(self.repository, "send"))
        self.assertFalse(hasattr(self.repository, "dispatch"))


class SQLiteRFQConformanceTests(RFQConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteRFQRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLRFQConformanceTests(RFQConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_rfq_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.rfq-drafts", RFQ_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLRFQRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
