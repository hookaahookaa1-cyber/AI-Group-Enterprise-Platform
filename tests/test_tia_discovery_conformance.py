"""Shared SQLite/PostgreSQL conformance for TIA Discovery candidates."""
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
from tia.companies.models import CounterpartyRole, normalize_legal_name
from tia.discovery import (
    DISCOVERY_POSTGRES_MIGRATIONS,
    DiscoveryCandidate,
    DiscoveryCandidateNotFound,
    DiscoveryCandidateStatus,
    DiscoveryRepository,
    DiscoveryRepositoryError,
    PostgreSQLDiscoveryRepository,
    SQLiteDiscoveryRepository,
)


def candidate(
    candidate_id, *, business_id="BUS-TIA", request_id="REQ-001",
    legal_name="Pacific Marine Oils S.A.", country="Peru",
    status=DiscoveryCandidateStatus.DISCOVERED,
):
    return DiscoveryCandidate(
        candidate_id=candidate_id,
        request_id=request_id,
        scope=Scope("GRP-001", company_id="COMP-001", business_id=business_id),
        legal_name=legal_name,
        normalized_name=normalize_legal_name(legal_name),
        country=country,
        roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.MANUFACTURER),
        source_url="https://example.org/profile",
        source_name="Public company profile",
        discovered_at="2026-11-27T08:10:00Z",
        website_url="https://example.org",
        status=status,
    )


class DiscoveryConformanceMixin:
    def test_repository_implements_driver_independent_port(self):
        self.assertIsInstance(self.repository, DiscoveryRepository)

    def test_add_and_read_preserves_source_scope_roles_and_status(self):
        item = candidate("DCR-001")
        self.assertTrue(self.repository.add(item))
        self.assertEqual(
            self.repository.get_for_request(
                item.candidate_id, request_id=item.request_id, business_id="BUS-TIA",
            ),
            item,
        )

    def test_exact_retry_duplicate_returns_false_without_second_record(self):
        first = candidate("DCR-001")
        retry = candidate(
            "DCR-002", legal_name="  PACIFIC   MARINE OILS S.A. ",
            country="  PERU  ",
        )
        self.assertTrue(self.repository.add(first))
        self.assertFalse(self.repository.add(retry))
        self.assertEqual(
            self.repository.list_for_request("REQ-001", business_id="BUS-TIA"),
            (first,),
        )

    def test_country_aliases_are_not_guessed_or_merged(self):
        first = candidate("DCR-001", country="Peru")
        second = candidate("DCR-002", country="PE")
        self.assertTrue(self.repository.add(first))
        self.assertTrue(self.repository.add(second))

    def test_unicode_company_name_normalization_matches_counterparty_rules(self):
        first = candidate("DCR-001", legal_name="ＰＡＣＩＦＩＣ　ＭＡＲＩＮＥ ＯＩＬＳ")
        second = candidate("DCR-002", legal_name="Pacific Marine Oils")
        self.assertTrue(self.repository.add(first))
        self.assertFalse(self.repository.add(second))
        stored = self.repository.list_for_request("REQ-001", business_id="BUS-TIA")
        self.assertEqual(stored[0].legal_name, "ＰＡＣＩＦＩＣ　ＭＡＲＩＮＥ ＯＩＬＳ")

    def test_duplicate_candidate_identifier_with_different_identity_fails(self):
        self.repository.add(candidate("DCR-001"))
        with self.assertRaises(DiscoveryRepositoryError):
            self.repository.add(candidate(
                "DCR-001", legal_name="Different Marine Supplier",
            ))

    def test_reads_and_lists_are_exact_business_and_request_scoped(self):
        first = candidate("DCR-001")
        other_business = candidate("DCR-002", business_id="BUS-OTHER")
        other_request = candidate("DCR-003", request_id="REQ-OTHER")
        for item in (first, other_business, other_request):
            self.repository.add(item)
        self.assertEqual(
            self.repository.list_for_request("REQ-001", business_id="BUS-TIA"),
            (first,),
        )
        with self.assertRaises(DiscoveryCandidateNotFound):
            self.repository.get_for_request(
                "DCR-001", request_id="REQ-001", business_id="BUS-OTHER",
            )

    def test_listing_is_deterministic_and_bounded(self):
        zed = candidate("DCR-003", legal_name="Zed Marine")
        alpha = candidate("DCR-002", legal_name="Alpha Marine")
        beta = candidate("DCR-001", legal_name="Beta Marine")
        for item in (zed, beta, alpha):
            self.repository.add(item)
        self.assertEqual(
            self.repository.list_for_request("REQ-001", business_id="BUS-TIA", limit=1),
            (alpha,),
        )
        self.assertEqual(
            self.repository.list_for_request("REQ-001", business_id="BUS-TIA"),
            (alpha, beta, zed),
        )

    def test_status_compare_and_set_preserves_other_fields(self):
        original = candidate("DCR-001")
        self.repository.add(original)
        updated = self.repository.set_status(
            original,
            expected_status=DiscoveryCandidateStatus.DISCOVERED,
            target_status=DiscoveryCandidateStatus.ACCEPTED,
        )
        self.assertEqual(updated.status, DiscoveryCandidateStatus.ACCEPTED)
        self.assertEqual(updated.source_url, original.source_url)
        self.assertEqual(
            self.repository.get_for_request(
                "DCR-001", request_id="REQ-001", business_id="BUS-TIA",
            ),
            updated,
        )
        with self.assertRaises(DiscoveryRepositoryError):
            self.repository.set_status(
                original,
                expected_status=DiscoveryCandidateStatus.DISCOVERED,
                target_status=DiscoveryCandidateStatus.REJECTED,
            )

    def test_repository_never_commits_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        item = candidate("DCR-ROLLBACK")
        self.assertTrue(self.repository.add(item))
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        with self.assertRaises(DiscoveryCandidateNotFound):
            self.repository.get_for_request(
                item.candidate_id, request_id=item.request_id,
                business_id=item.scope.business_id,
            )


class SQLiteDiscoveryConformanceTests(DiscoveryConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteDiscoveryRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLDiscoveryConformanceTests(DiscoveryConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_discovery_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.discovery", DISCOVERY_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLDiscoveryRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


if __name__ == "__main__":
    unittest.main()
