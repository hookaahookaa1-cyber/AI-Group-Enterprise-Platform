"""Tests for the built-in dependency-free website HTML parser."""

import unittest
from datetime import datetime, timezone

from tia.website_intelligence import WebsitePageDocument
from tia.website_intelligence.html_parser import BasicHTMLWebsiteInspectionAdapter


class BasicHTMLWebsiteInspectionAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = BasicHTMLWebsiteInspectionAdapter(
            clock=lambda: datetime(2026, 12, 9, 4, 0, tzinfo=timezone.utc),
        )

    def test_extracts_explicit_metadata_headings_and_published_contacts(self):
        html = b"""<!doctype html><html><head>
          <title>Pacific Marine Oils</title>
          <meta name="description" content="Supplier of marine oil ingredients">
          <script>fake secret text</script></head><body>
          <h1>Our Products</h1><h2>Crude Fish Oil</h2>
          <a href="mailto:sales@example.org">Email sales</a>
          <a href="tel:+5115550100">Call us</a>
          <p>We publish product information for customers.</p>
          </body></html>"""
        result = self.adapter.inspect_document(WebsitePageDocument("text/html", html))
        self.assertEqual(result.page_title, "Pacific Marine Oils")
        self.assertEqual(result.inspected_at, "2026-12-09T04:00:00Z")
        keyed = {item.claim_key: item for item in result.facts}
        self.assertEqual(keyed["website_description"].observation, "Supplier of marine oil ingredients")
        self.assertIn("Crude Fish Oil", [item.observation for item in result.facts])
        self.assertEqual(keyed["published_mailto"].observation, "sales@example.org")
        self.assertEqual(keyed["published_tel"].observation, "+5115550100")
        self.assertNotIn("fake secret text", " ".join(item.observation for item in result.facts))

    def test_deduplicates_repeated_headings_and_bounds_fact_count(self):
        adapter = BasicHTMLWebsiteInspectionAdapter(
            clock=lambda: datetime(2026, 12, 9, tzinfo=timezone.utc), max_facts=2,
        )
        result = adapter.inspect_document(WebsitePageDocument(
            "text/html", b"<title>Company</title><h1>Products</h1><h2>Products</h2><h2>Factory</h2>",
        ))
        self.assertLessEqual(len(result.facts), 2)
        self.assertEqual(sum(item.observation == "Products" for item in result.facts), 1)

    def test_rejects_non_utf8_and_pages_without_extractable_facts(self):
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            self.adapter.inspect_document(WebsitePageDocument("text/html", b"\xff"))
        with self.assertRaisesRegex(ValueError, "no extractable"):
            self.adapter.inspect_document(WebsitePageDocument("text/html", b"<html><script>x</script></html>"))

    def test_rejects_naive_clock(self):
        adapter = BasicHTMLWebsiteInspectionAdapter(clock=lambda: datetime(2026, 12, 9))
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            adapter.inspect_document(WebsitePageDocument("text/html", b"<title>Company</title>"))


if __name__ == "__main__":
    unittest.main()
