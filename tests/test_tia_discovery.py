"""Tests for provider-neutral TIA discovery ingestion."""

import sqlite3
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from tia.companies import CounterpartyRole
from tia.discovery import (
    CandidateSeed,
    DiscoveryIngestionError,
    DiscoveryIngestionService,
    DiscoveryCandidateStatus,
    SQLiteDiscoveryRepository,
)
from tia.requests import (
    BuyerMode,
    ProductRequirements,
    TradeRequest,
    TradeRequestLifecycle,
    TradeRequestStatus,
)


class FakeDiscoveryAdapter:
    def __init__(self, seeds):
        self.seeds = tuple(seeds)

    def discover(self, request):
        self.request = request
        return iter(self.seeds)


def ready_request():
    request = TradeRequest(
        request_id="REQ-DISC-001",
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        title="Find fish oil buyers",
        buyer_mode=BuyerMode.BUYER_FIRST,
        product=ProductRequirements(
            product_name="Crude Fish Oil",
            grade_or_intended_use="Food-grade raw material",
            epa_dha_min_pct=Decimal("25"),
        ),
        target_countries=("Peru", "Morocco"),
        annual_quantity_tonnes=Decimal("30000"),
        created_by="EMP-002",
        created_at="2026-11-27T08:00:00Z",
    )
    ready = TradeRequestLifecycle.transition(
        request, target=TradeRequestStatus.READY_FOR_DISCOVERY,
        actor_id="EMP-002", occurred_at="2026-11-27T08:05:00Z",
    )
    return TradeRequestLifecycle.transition(
        ready, target=TradeRequestStatus.IN_DISCOVERY,
        actor_id="EMP-002", occurred_at="2026-11-27T08:06:00Z",
    )


def seed(name="Pacific Marine Oils S.A.", country="Peru"):
    return CandidateSeed(
        legal_name=name,
        country=country,
        roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.MANUFACTURER),
        source_url="https://example.org/profile",
        source_name="Public company profile",
        discovered_at="2026-11-27T08:10:00Z",
        website_url="https://example.org",
    )


class DiscoveryIngestionTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteDiscoveryRepository(self.connection)
        self.service = DiscoveryIngestionService(self.repository)

    def tearDown(self):
        self.connection.close()

    def test_ingests_sourced_candidates_for_an_in_discovery_request(self):
        request = ready_request()
        adapter = FakeDiscoveryAdapter((seed(),))
        result = self.service.run(request, adapter)
        self.assertEqual((result.accepted_count, result.duplicate_count), (1, 0))
        candidates = self.repository.list_for_request(
            request.request_id, business_id="BUS-TIA",
        )
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].source_url, "https://example.org/profile")
        self.assertEqual(candidates[0].status, DiscoveryCandidateStatus.DISCOVERED)

    def test_retry_suppresses_exact_duplicate_candidates(self):
        request = ready_request()
        adapter = FakeDiscoveryAdapter((seed(), seed("  PACIFIC   MARINE OILS S.A. ")))
        result = self.service.run(request, adapter)
        self.assertEqual((result.accepted_count, result.duplicate_count), (1, 1))
        self.assertEqual(len(self.repository.list_for_request(
            request.request_id, business_id="BUS-TIA",
        )), 1)

    def test_discovery_cannot_run_before_request_enters_discovery(self):
        request = ready_request()
        draft = TradeRequest(
            request_id="REQ-DRAFT",
            scope=request.scope,
            title=request.title,
            buyer_mode=request.buyer_mode,
            product=request.product,
            target_countries=request.target_countries,
            annual_quantity_tonnes=request.annual_quantity_tonnes,
            created_by=request.created_by,
        )
        with self.assertRaises(DiscoveryIngestionError):
            self.service.run(draft, FakeDiscoveryAdapter((seed(),)))

    def test_business_scoped_listing_does_not_leak_candidates(self):
        request = ready_request()
        self.service.run(request, FakeDiscoveryAdapter((seed(),)))
        self.assertEqual(
            self.repository.list_for_request(
                request.request_id, business_id="BUS-OTHER",
            ),
            (),
        )

    def test_candidate_without_source_is_rejected(self):
        with self.assertRaises(ValueError):
            CandidateSeed(
                legal_name="Unknown", country="Peru",
                roles=(CounterpartyRole.SUPPLIER,),
                source_url="", source_name="",
                discovered_at="2026-11-27T08:10:00Z",
            )

    def test_candidate_source_rejects_malformed_or_credentialed_urls(self):
        for value in (
            "https://",
            "https://example.org with-space",
            "https://user:password@example.org/profile",
            "https://example.org:invalid/profile",
            "file:///etc/passwd",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    CandidateSeed(
                        legal_name="Unknown", country="Peru",
                        roles=(CounterpartyRole.SUPPLIER,),
                        source_url=value, source_name="Public profile",
                        discovered_at="2026-11-27T08:10:00Z",
                    )

    def test_candidate_discovery_timestamp_requires_iso8601_offset(self):
        for value in ("yesterday", "2026-11-27T08:10:00", "2026-11-27"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    CandidateSeed(
                        legal_name="Unknown", country="Peru",
                        roles=(CounterpartyRole.SUPPLIER,),
                        source_url="https://example.org/profile",
                        source_name="Public profile", discovered_at=value,
                    )

    def test_candidate_website_url_is_validated_by_the_same_source_policy(self):
        with self.assertRaises(ValueError):
            CandidateSeed(
                legal_name="Unknown", country="Peru",
                roles=(CounterpartyRole.SUPPLIER,),
                source_url="https://example.org/profile",
                source_name="Public profile",
                discovered_at="2026-11-27T08:10:00Z",
                website_url="https://user:password@example.org",
            )

    def test_country_case_and_spacing_variants_share_candidate_identity(self):
        request = ready_request()
        result = self.service.run(request, FakeDiscoveryAdapter((
            seed(country="Peru"), seed(country="  PERU  "),
        )))
        self.assertEqual((result.accepted_count, result.duplicate_count), (1, 1))
        stored = self.repository.list_for_request(request.request_id, business_id="BUS-TIA")
        self.assertEqual(stored[0].country, "Peru")

    def test_country_aliases_are_not_guessed_or_merged(self):
        request = ready_request()
        result = self.service.run(request, FakeDiscoveryAdapter((
            seed(country="Peru"), seed(country="PE"),
        )))
        self.assertEqual((result.accepted_count, result.duplicate_count), (2, 0))

    def test_unicode_company_name_normalization_matches_counterparty_rules(self):
        request = ready_request()
        result = self.service.run(request, FakeDiscoveryAdapter((
            seed(name="ＰＡＣＩＦＩＣ　ＭＡＲＩＮＥ ＯＩＬＳ"),
            seed(name="Pacific Marine Oils"),
        )))
        self.assertEqual((result.accepted_count, result.duplicate_count), (1, 1))
        stored = self.repository.list_for_request(request.request_id, business_id="BUS-TIA")
        self.assertEqual(stored[0].legal_name, "ＰＡＣＩＦＩＣ　ＭＡＲＩＮＥ ＯＩＬＳ")

    def test_legacy_country_column_is_migrated_without_rewriting_source_value(self):
        self.connection.execute("DROP TABLE tia_discovery_candidates")
        self.connection.execute("""
            CREATE TABLE tia_discovery_candidates (
                candidate_id TEXT PRIMARY KEY, group_id TEXT NOT NULL,
                business_id TEXT NOT NULL, request_id TEXT NOT NULL,
                normalized_name TEXT NOT NULL, country TEXT NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE (business_id, request_id, normalized_name, country)
            )
        """)
        self.connection.execute("""
            INSERT INTO tia_discovery_candidates
                (candidate_id, group_id, business_id, request_id,
                 normalized_name, country, record_json)
            VALUES ('legacy-1', 'GRP-001', 'BUS-TIA', 'REQ-DISC-001',
                    'pacific marine oils', '  PERU  ', '{}')
        """)
        SQLiteDiscoveryRepository(self.connection)
        row = self.connection.execute(
            "SELECT country, normalized_country FROM tia_discovery_candidates"
        ).fetchone()
        self.assertEqual(row, ("  PERU  ", "peru"))

    def test_legacy_country_normalization_collision_fails_closed(self):
        self.connection.execute("DROP TABLE tia_discovery_candidates")
        self.connection.execute("""
            CREATE TABLE tia_discovery_candidates (
                candidate_id TEXT PRIMARY KEY, group_id TEXT NOT NULL,
                business_id TEXT NOT NULL, request_id TEXT NOT NULL,
                normalized_name TEXT NOT NULL, country TEXT NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE (business_id, request_id, normalized_name, country)
            )
        """)
        for candidate_id, country in (("legacy-1", "Peru"), ("legacy-2", " PERU ")):
            self.connection.execute("""
                INSERT INTO tia_discovery_candidates
                    (candidate_id, group_id, business_id, request_id,
                     normalized_name, country, record_json)
                VALUES (?, 'GRP-001', 'BUS-TIA', 'REQ-DISC-001',
                        'pacific marine oils', ?, '{}')
            """, (candidate_id, country))
        from tia.discovery.sqlite_repository import DiscoveryRepositoryError
        with self.assertRaisesRegex(DiscoveryRepositoryError, "collide"):
            SQLiteDiscoveryRepository(self.connection)


if __name__ == "__main__":
    unittest.main()
