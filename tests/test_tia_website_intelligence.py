"""Tests for website inspection result provenance and evidence persistence."""

import sqlite3
import unittest

from group_foundation.models import Scope
from tia.companies import CounterpartyProfile, CounterpartyRole
from tia.evidence import EvidencePolarity, SQLiteTIAEvidenceRepository
from tia.website_intelligence import (
    ExtractedWebsiteFact,
    WebsiteInspectionError,
    WebsiteInspectionResult,
    WebsiteInspectionService,
)


class FakeWebsiteAdapter:
    def __init__(self, result):
        self.result = result
        self.requested_url = None

    def inspect(self, url):
        self.requested_url = url
        return self.result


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
        self.service = WebsiteInspectionService(self.repository)

    def tearDown(self):
        self.connection.close()

    def test_inspection_results_are_persisted_as_source_evidence(self):
        adapter = FakeWebsiteAdapter(inspection_result())
        records = self.service.inspect(counterparty(), adapter)
        self.assertEqual(adapter.requested_url, "https://example.org")
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0].source_url, "https://example.org/about")
        self.assertEqual(records[0].source_name, "About Pacific Marine Oils")
        self.assertEqual(
            self.repository.get_evidence(records[0].evidence_id, business_id="BUS-TIA"),
            records[0],
        )

    def test_inspection_result_must_match_requested_url(self):
        adapter = FakeWebsiteAdapter(
            inspection_result(requested_url="https://different.example.org")
        )
        with self.assertRaises(WebsiteInspectionError):
            self.service.inspect(counterparty(), adapter)

    def test_counterparty_without_website_is_not_inspected(self):
        adapter = FakeWebsiteAdapter(inspection_result())
        with self.assertRaises(WebsiteInspectionError):
            self.service.inspect(counterparty(website_url=None), adapter)
        self.assertIsNone(adapter.requested_url)

    def test_inspection_does_not_auto_classify_claims_as_verified(self):
        adapter = FakeWebsiteAdapter(inspection_result())
        records = self.service.inspect(counterparty(), adapter)
        self.assertTrue(all(record.polarity in {
            EvidencePolarity.SUPPORTS, EvidencePolarity.NEUTRAL,
        } for record in records))


if __name__ == "__main__":
    unittest.main()
