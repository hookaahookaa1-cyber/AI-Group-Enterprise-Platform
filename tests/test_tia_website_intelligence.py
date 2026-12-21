"""Tests for website inspection result provenance and evidence persistence."""
from tia.website_intelligence.postgres_retrieval_limiter import InMemoryRetrievalReservationLimiter


import sqlite3
import unittest
from urllib.parse import urlsplit

from group_foundation.models import Scope
from tia.companies import CounterpartyProfile, CounterpartyRole
from tia.evidence import EvidencePolarity, SQLiteTIAEvidenceRepository
from group_operating_systems.research.retrieval_policy import RetrievalAuthorizationDisposition
from tia.research_integration.source_retrieval_contracts import AuthorizedHTTPRetrieval, AutomatedHTTPRetrievalProfileV1
from tia.website_intelligence.inspection import WebsiteInspectionError
from tia.website_intelligence import (
    ExtractedWebsiteFact,
    WebsiteInspectionContent,
    WebsiteInspectionError,
    WebsiteInspectionResult,
    PinnedWebsiteHTTPFetcher,
    WebsiteInspectionService,
)


class FakeWebsiteAdapter:
    def __init__(self, result):
        self.result = result
        self.document = None

    def inspect_document(self, document):
        self.document = document
        return WebsiteInspectionContent(
            page_title=self.result.page_title,
            inspected_at=self.result.inspected_at,
            facts=self.result.facts,
        )


class URLFetchingAdapter:
    def __init__(self):
        self.requested_url = None

    def inspect(self, url):
        self.requested_url = url
        return inspection_result()


def counterparty(**overrides):
    values = dict(
        counterparty_id="CP-001",
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        legal_name="Pacific Marine Oils S.A.",
        country="Peru",
        roles=(CounterpartyRole.SUPPLIER,),
        source_refs=("https://example.org/profile",),
        website_url="https://example.org",
    )
    values.update(overrides)
    return CounterpartyProfile(**values)



def authorized_retrieval(target):
    parsed = urlsplit(target.website_url)
    profile = AutomatedHTTPRetrievalProfileV1
    return AuthorizedHTTPRetrieval(
        source_id="SRC-TEST", source_version=1, scope=target.scope,
        grant_id="GRANT-TEST", purpose="tia.website.inspect",
        origin=f"{parsed.scheme}://{parsed.netloc}", path_prefix="/",
        expires_at="2030-01-01T00:00:00Z",
        timeout_seconds=profile.TIMEOUT_SECONDS,
        max_response_bytes=profile.MAX_RESPONSE_BYTES,
        max_redirects=profile.MAX_REDIRECTS,
        max_url_length=profile.MAX_URL_LENGTH,
        max_concurrency_per_source=profile.MAX_CONCURRENCY_PER_SOURCE,
        max_requests_per_minute=profile.MAX_REQUESTS_PER_MINUTE,
        allowed_content_types=profile.ALLOWED_CONTENT_TYPES,
    )


def inspection_result(**overrides):
    values = dict(
        requested_url="https://example.org",
        final_url="https://example.org/about",
        page_title="About Pacific Marine Oils",
        inspected_at="2026-11-27T08:50:00Z",
        facts=(
            ExtractedWebsiteFact(
                claim_key="product_range",
                observation="The page lists crude fish oil among its products.",
                polarity=EvidencePolarity.SUPPORTS,
                context="Products page",
            ),
            ExtractedWebsiteFact(
                claim_key="export_capability",
                observation="The page does not state export destinations.",
                polarity=EvidencePolarity.NEUTRAL,
                context="Company overview",
            ),
        ),
    )
    values.update(overrides)
    return WebsiteInspectionResult(**values)


class WebsiteInspectionTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteTIAEvidenceRepository(self.connection)
        self.fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: ("93.184.216.34",),
            automated_retrieval_enabled=True,
            activated_source_ids={"SRC-TEST"},
            retrieval_limiter=InMemoryRetrievalReservationLimiter(),
        )
        self.fetcher._request_once = lambda url, ip, *, deadline: (
            200, {"content-type": "text/html"}, b"<html>safe</html>",
        )
        self.service = WebsiteInspectionService(
            self.repository, fetcher=self.fetcher,
            retrieval_authorizer=lambda target, _context: authorized_retrieval(target),
        )

    def tearDown(self):
        self.connection.close()


    def test_http_inspection_fails_closed_without_d03_retrieval_authorizer(self):
        calls = []
        self.fetcher._request_once = lambda url, ip, *, deadline: (
            calls.append(url) or (200, {"content-type": "text/html"}, b"<html>safe</html>")
        )
        unbound = WebsiteInspectionService(self.repository, fetcher=self.fetcher)
        with self.assertRaisesRegex(WebsiteInspectionError, "D03 source-specific retrieval authorization"):
            unbound.inspect(counterparty(), authorization_context=object())
        self.assertEqual(calls, [])

    def test_http_inspection_rejects_non_authorized_d03_dispositions(self):
        denied = WebsiteInspectionService(
            self.repository, fetcher=self.fetcher,
            retrieval_authorizer=lambda _counterparty, _context: RetrievalAuthorizationDisposition.UNKNOWN,
        )
        with self.assertRaisesRegex(WebsiteInspectionError, "typed, transport-enforceable"):
            denied.inspect(counterparty(), authorization_context=object())

    def test_inspection_results_are_persisted_as_source_evidence(self):
        adapter = FakeWebsiteAdapter(inspection_result())
        records = self.service.inspect(counterparty(), adapter, authorization_context=object())
        self.assertEqual(adapter.document.body, b"<html>safe</html>")
        self.assertFalse(hasattr(adapter.document, "requested_url"))
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0].source_url, "https://example.org/")
        self.assertEqual(records[0].source_name, "About Pacific Marine Oils")
        self.assertEqual(
            self.repository.get_evidence(records[0].evidence_id, business_id="BUS-TIA"),
            records[0],
        )

    def test_default_inspector_fetches_parses_and_persists_real_html_evidence(self):
        self.fetcher._request_once = lambda url, ip, *, deadline: (
            200, {"content-type": "text/html"},
            b"<html><head><title>Pacific Marine Oils</title>"
            b'<meta name="description" content="Marine oil supplier"></head>'
            b"<body><h1>Crude Fish Oil</h1>"
            b'<a href="mailto:sales@example.org">Contact</a></body></html>',
        )
        records = self.service.inspect(counterparty(), authorization_context=object())
        self.assertGreaterEqual(len(records), 3)
        self.assertTrue(all(item.subject_id == "CP-001" for item in records))
        self.assertTrue(all(item.source_url == "https://example.org/" for item in records))
        self.assertTrue(all(item.source_name == "Pacific Marine Oils" for item in records))
        by_key = {item.claim_key: item for item in records}
        self.assertEqual(by_key["website_description"].observation, "Marine oil supplier")
        self.assertEqual(by_key["published_mailto"].observation, "sales@example.org")
        self.assertIn("Crude Fish Oil", [item.observation for item in records])
        self.assertTrue(all(item.collected_at.endswith("Z") for item in records))

    def test_adapter_cannot_supply_or_override_source_urls(self):
        adapter = FakeWebsiteAdapter(
            inspection_result(requested_url="https://different.example.org")
        )
        records = self.service.inspect(counterparty(), adapter, authorization_context=object())
        self.assertEqual(records[0].source_url, "https://example.org/")

    def test_counterparty_without_website_is_not_inspected(self):
        adapter = FakeWebsiteAdapter(inspection_result())
        with self.assertRaises(WebsiteInspectionError):
            self.service.inspect(counterparty(website_url=None), adapter)
        self.assertIsNone(adapter.document)

    def test_legacy_url_adapter_is_rejected_before_fetch_or_invocation(self):
        adapter = URLFetchingAdapter()
        fetch_calls = []
        self.fetcher.fetch = lambda url: fetch_calls.append(url)
        with self.assertRaisesRegex(WebsiteInspectionError, "URL-fetching adapters are unsupported"):
            self.service.inspect(counterparty(), adapter)
        self.assertEqual(fetch_calls, [])
        self.assertIsNone(adapter.requested_url)

    def test_inspection_does_not_auto_classify_claims_as_verified(self):
        adapter = FakeWebsiteAdapter(inspection_result())
        records = self.service.inspect(counterparty(), adapter)
        self.assertTrue(all(record.polarity in {
            EvidencePolarity.SUPPORTS, EvidencePolarity.NEUTRAL,
        } for record in records))


if __name__ == "__main__":
    unittest.main()
