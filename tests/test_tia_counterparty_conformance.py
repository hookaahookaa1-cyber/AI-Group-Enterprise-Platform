"""Shared SQLite/PostgreSQL conformance for TIA counterparties."""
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
from tia.companies import (
    COUNTERPARTY_POSTGRES_MIGRATIONS,
    CounterpartyAlreadyExists,
    CounterpartyNotFound,
    CounterpartyProfile,
    CounterpartyRepository,
    CounterpartyRole,
    CounterpartyStatus,
    PostgreSQLCounterpartyRepository,
    SQLiteCounterpartyRepository,
)


def party(counterparty_id, *, business_id="BUS-TIA", legal_name="Pacific Marine Oils S.A.", country="Peru"):
    return CounterpartyProfile(
        counterparty_id=counterparty_id,
        scope=Scope("GRP-001", company_id="COMP-001", business_id=business_id),
        legal_name=legal_name,
        country=country,
        roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.MANUFACTURER),
        source_refs=("https://example.org/company-profile",),
        website_url="https://example.org",
        status=CounterpartyStatus.DISCOVERED,
    )


class CounterpartyConformanceMixin:
    def test_repository_implements_driver_independent_port(self):
        self.assertIsInstance(self.repository, CounterpartyRepository)

    def test_create_and_read_preserves_scope_roles_sources_and_status(self):
        item = party("CP-001")
        self.repository.create(item)
        self.assertEqual(self.repository.get("CP-001", business_id="BUS-TIA"), item)

    def test_duplicate_identifier_maps_to_domain_exception(self):
        self.repository.create(party("CP-001"))
        with self.assertRaises(CounterpartyAlreadyExists):
            self.repository.create(party("CP-001", legal_name="Different Supplier"))

    def test_exact_business_normalized_name_country_identity_is_unique(self):
        self.repository.create(party("CP-001"))
        with self.assertRaises(CounterpartyAlreadyExists):
            self.repository.create(
                party("CP-002", legal_name="  PACIFIC   MARINE OILS S.A.  "),
            )

    def test_same_name_and_country_in_another_business_is_separate(self):
        first = party("CP-001")
        second = party("CP-002", business_id="BUS-OTHER")
        self.repository.create(first)
        self.repository.create(second)
        self.assertEqual(self.repository.list_for_business("BUS-TIA"), (first,))
        self.assertEqual(self.repository.list_for_business("BUS-OTHER"), (second,))

    def test_cross_business_read_is_not_found(self):
        self.repository.create(party("CP-001"))
        with self.assertRaises(CounterpartyNotFound):
            self.repository.get("CP-001", business_id="BUS-OTHER")

    def test_listing_is_deterministic_limited_and_business_scoped(self):
        zed = party("CP-003", legal_name="Zed Marine")
        alpha = party("CP-002", legal_name="Alpha Marine")
        other = party("CP-004", business_id="BUS-OTHER", legal_name="Other Business")
        for item in (zed, other, alpha):
            self.repository.create(item)
        self.assertEqual(
            self.repository.list_for_business("BUS-TIA", limit=1),
            (alpha,),
        )
        self.assertEqual(
            self.repository.list_for_business("BUS-TIA"),
            (alpha, zed),
        )

    def test_repository_never_commits_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        item = party("CP-ROLLBACK")
        self.repository.create(item)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        with self.assertRaises(CounterpartyNotFound):
            self.repository.get("CP-ROLLBACK", business_id="BUS-TIA")


class SQLiteCounterpartyConformanceTests(CounterpartyConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteCounterpartyRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLCounterpartyConformanceTests(CounterpartyConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_cp_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.counterparties", COUNTERPARTY_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLCounterpartyRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
