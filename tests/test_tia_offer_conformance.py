"""Shared SQLite/PostgreSQL conformance for TIA supplier offers."""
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
from tia.offers import (
    OFFER_POSTGRES_MIGRATIONS,
    Offer,
    OfferAlreadyExists,
    OfferConcurrencyConflict,
    OfferNotFound,
    OfferQualitySpec,
    OfferRepository,
    OfferStatus,
    PostgreSQLOfferRepository,
    SQLiteOfferRepository,
)


def offer(
    offer_id="OFF-001", *, business_id="BUS-TIA", source_reference="EMAIL-001",
    price=Decimal("1250.00"), version=1, status=OfferStatus.RECEIVED,
):
    return Offer(
        offer_id=offer_id,
        request_id="REQ-001",
        counterparty_id="CP-001",
        scope=Scope("GRP-001", company_id="COMP-001", business_id=business_id),
        source_reference=source_reference,
        quoted_at="2026-11-27T10:20:00Z",
        price_per_tonne=price,
        currency="USD",
        quantity_min_tonnes=Decimal("500"),
        quantity_max_tonnes=Decimal("1000"),
        incoterm_code="CIF",
        incoterm_version="Incoterms 2020",
        delivery_port="Shanghai",
        quality_specs=(
            OfferQualitySpec("EPA+DHA", "25", "%"),
            OfferQualitySpec("FFA", "10", "%"),
        ),
        source_evidence_ids=("EV-001", "EV-002"),
        created_by="EMP-001",
        created_at="2026-11-27T10:21:00Z",
        original_price_text="USD 1,250 per metric tonne CIF Shanghai",
        valid_until="2026-12-15",
        payment_terms="To be confirmed",
        lead_time_days=30,
        open_questions=("Confirm offer validity and payment terms.",),
        updated_at="2026-11-27T10:21:00Z",
        version=version,
        status=status,
    )


class OfferConformanceMixin:
    def test_repository_implements_provider_neutral_port(self):
        self.assertIsInstance(self.repository, OfferRepository)

    def test_create_read_preserves_decimal_source_and_incoterm_values(self):
        item = offer()
        self.repository.create(item)
        stored = self.repository.get_for_business("OFF-001", business_id="BUS-TIA")
        self.assertEqual(stored, item)
        self.assertEqual(stored.price_per_tonne, Decimal("1250.00"))
        self.assertEqual(stored.quantity_min_tonnes, Decimal("500"))
        self.assertEqual(stored.source_evidence_ids, ("EV-001", "EV-002"))
        self.assertEqual(stored.incoterm_code, "CIF")
        self.assertEqual(stored.incoterm_version, "Incoterms 2020")
        self.assertEqual(stored.delivery_port, "Shanghai")
        self.assertEqual(stored.open_questions, ("Confirm offer validity and payment terms.",))

    def test_natural_source_identity_duplicate_maps_without_poisoning_transaction(self):
        first = offer()
        self.repository.create(first)
        with self.assertRaises(OfferAlreadyExists):
            self.repository.create(offer("OFF-002"))
        self.assertTrue(self.transaction_is_active())
        self.assertEqual(
            self.repository.get_for_business("OFF-001", business_id="BUS-TIA"),
            first,
        )

    def test_offer_identifier_duplicate_is_rejected(self):
        self.repository.create(offer())
        with self.assertRaises(OfferAlreadyExists):
            self.repository.create(offer(
                source_reference="EMAIL-002",
            ))

    def test_cross_business_read_and_listing_are_isolated(self):
        item = offer()
        other = offer("OFF-OTHER", business_id="BUS-OTHER", source_reference="EMAIL-OTHER")
        self.repository.create(item)
        self.repository.create(other)
        with self.assertRaises(OfferNotFound):
            self.repository.get_for_business("OFF-001", business_id="BUS-OTHER")
        self.assertEqual(
            self.repository.list_for_request("REQ-001", business_id="BUS-OTHER"),
            (other,),
        )

    def test_listing_is_deterministic_and_bounded(self):
        items = (
            offer("OFF-003", source_reference="EMAIL-003"),
            offer("OFF-001", source_reference="EMAIL-001"),
            offer("OFF-002", source_reference="EMAIL-002"),
        )
        for item in items:
            self.repository.create(item)
        self.assertEqual(
            self.repository.list_for_request("REQ-001", business_id="BUS-TIA", limit=1),
            (items[1],),
        )
        self.assertEqual(
            self.repository.list_for_request("REQ-001", business_id="BUS-TIA"),
            (items[1], items[2], items[0]),
        )

    def test_save_uses_optimistic_version_and_preserves_immutable_identity(self):
        original = offer()
        self.repository.create(original)
        updated = replace(
            original, price_per_tonne=Decimal("1300.00"),
            status=OfferStatus.UNDER_REVIEW, version=2,
            updated_at="2026-11-28T10:00:00Z",
        )
        self.repository.save(updated, expected_version=1)
        self.assertEqual(
            self.repository.get_for_business("OFF-001", business_id="BUS-TIA"),
            updated,
        )
        with self.assertRaises(OfferConcurrencyConflict):
            self.repository.save(
                replace(updated, version=2, status=OfferStatus.REJECTED),
                expected_version=1,
            )

    def test_save_rejects_mutation_of_immutable_source_or_scope(self):
        original = offer()
        self.repository.create(original)
        changed = replace(
            original, version=2, source_reference="EMAIL-CHANGED",
        )
        with self.assertRaisesRegex(ValueError, "immutable"):
            self.repository.save(changed, expected_version=1)

    def test_repository_never_commits_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        item = offer("OFF-ROLLBACK", source_reference="EMAIL-ROLLBACK")
        self.repository.create(item)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        with self.assertRaises(OfferNotFound):
            self.repository.get_for_business(
                item.offer_id, business_id=item.scope.business_id,
            )


class SQLiteOfferConformanceTests(OfferConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteOfferRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLOfferConformanceTests(OfferConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_offers_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.offers", OFFER_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLOfferRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
