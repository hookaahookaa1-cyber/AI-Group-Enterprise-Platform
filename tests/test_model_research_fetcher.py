import sqlite3
import unittest
from datetime import datetime, timezone

from ai_group_platform.model_research_fetcher import OfficialModelSourceFetcher
from ai_group_platform.model_research_sources import (
    ModelResearchObservation,
    ModelResearchSource,
    ObservationOutcome,
    SQLiteModelResearchSourceRegistry,
)
from ai_group_platform.official_model_sources import (
    OFFICIAL_MODEL_RESEARCH_SOURCES,
    seed_official_model_research_sources,
)


class OfficialModelSourceFetcherTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
        self.source = ModelResearchSource(
            source_id="provider-models",
            provider_id="provider",
            label="Official model catalogue",
            url="https://provider.example/docs/models",
            publisher="Provider",
            source_kind="model_catalog",
            check_interval_seconds=3600,
            freshness_ttl_seconds=86400,
        )

    def test_fetch_records_digest_and_safe_metadata_without_storing_body(self):
        body = b"<html>official model catalogue content</html>"
        calls = []

        def transport(url, headers, timeout):
            calls.append((url, headers, timeout))
            return 200, {
                "Content-Type": "text/html; charset=utf-8",
                "ETag": '"v1"',
                "Last-Modified": "Fri, 27 Nov 2026 12:00:00 GMT",
            }, body

        fetcher = OfficialModelSourceFetcher(
            allowed_hosts={"provider.example"},
            transport=transport,
            clock=lambda: self.now,
        )
        observation = fetcher(self.source, None)
        self.assertEqual(observation.outcome, ObservationOutcome.SUCCESS)
        self.assertEqual(observation.content_sha256, __import__("hashlib").sha256(body).hexdigest())
        self.assertEqual(observation.source_revision, '"v1"')
        self.assertEqual(observation.facts, {
            "content_type": "text/html", "bytes_received": len(body)
        })
        self.assertNotIn(body.decode(), repr(observation.facts))
        self.assertEqual(calls[0][1]["Accept"], "text/html, application/json, text/plain, text/markdown;q=0.9")
        self.assertEqual(calls[0][2], 10.0)

    def test_conditional_request_uses_prior_validators_and_records_304(self):
        previous = ModelResearchObservation(
            observation_id="previous-success",
            source_id=self.source.source_id,
            checked_at=self.now,
            retrieved_at=self.now,
            outcome=ObservationOutcome.SUCCESS,
            http_status=200,
            etag='"v1"',
            last_modified="Fri, 27 Nov 2026 12:00:00 GMT",
            content_sha256="a" * 64,
        )
        seen = {}

        def transport(url, headers, timeout):
            seen.update(headers)
            return 304, {"ETag": '"v1"'}, b""

        fetcher = OfficialModelSourceFetcher(
            allowed_hosts={"provider.example"},
            transport=transport,
            clock=lambda: self.now,
        )
        observation = fetcher(self.source, previous)
        self.assertEqual(seen["If-None-Match"], '"v1"')
        self.assertEqual(seen["If-Modified-Since"], "Fri, 27 Nov 2026 12:00:00 GMT")
        self.assertEqual(observation.outcome, ObservationOutcome.NOT_MODIFIED)
        self.assertEqual(observation.http_status, 304)

    def test_unexpected_304_and_untrusted_hosts_fail_closed(self):
        calls = []

        def not_modified_transport(url, headers, timeout):
            calls.append(url)
            return 304, {"ETag": '"v1"'}, b""

        allowed_fetcher = OfficialModelSourceFetcher(
            allowed_hosts={"provider.example"},
            transport=not_modified_transport,
            clock=lambda: self.now,
        )
        unexpected = allowed_fetcher(self.source, None)
        self.assertEqual(unexpected.outcome, ObservationOutcome.FAILED)
        self.assertEqual(unexpected.failure_code, "UNEXPECTED_NOT_MODIFIED")

        untrusted_fetcher = OfficialModelSourceFetcher(
            allowed_hosts={"another.example"},
            transport=not_modified_transport,
            clock=lambda: self.now,
        )
        untrusted = untrusted_fetcher(self.source, None)
        self.assertEqual(untrusted.outcome, ObservationOutcome.FAILED)
        self.assertEqual(untrusted.failure_code, "SOURCE_HOST_NOT_ALLOWLISTED")
        self.assertEqual(calls, [self.source.url])

    def test_disabled_sources_cannot_be_fetched(self):
        disabled = ModelResearchSource(
            source_id=self.source.source_id,
            provider_id=self.source.provider_id,
            label=self.source.label,
            url=self.source.url,
            publisher=self.source.publisher,
            source_kind=self.source.source_kind,
            check_interval_seconds=self.source.check_interval_seconds,
            freshness_ttl_seconds=self.source.freshness_ttl_seconds,
            enabled=False,
        )
        fetcher = OfficialModelSourceFetcher(
            allowed_hosts={"provider.example"},
            transport=lambda url, headers, timeout: (200, {"Content-Type": "text/plain"}, b"ok"),
            clock=lambda: self.now,
        )
        with self.assertRaises(ValueError):
            fetcher(disabled, None)

    def test_non_success_status_unsupported_content_and_oversize_fail_closed(self):
        cases = [
            (503, {"Content-Type": "text/html"}, b"unavailable", "HTTP_503"),
            (200, {"Content-Type": "application/octet-stream"}, b"binary", "UNSUPPORTED_CONTENT_TYPE"),
            (200, {"Content-Type": "text/plain"}, b"x" * 1025, "RESPONSE_TOO_LARGE"),
        ]
        for status, headers, body, expected_code in cases:
            with self.subTest(expected_code=expected_code):
                fetcher = OfficialModelSourceFetcher(
                    allowed_hosts={"provider.example"},
                    max_response_bytes=1024,
                    transport=lambda url, request_headers, timeout: (status, headers, body),
                    clock=lambda: self.now,
                )
                observation = fetcher(self.source, None)
                self.assertEqual(observation.outcome, ObservationOutcome.FAILED)
                self.assertEqual(observation.failure_code, expected_code)

    def test_invalid_fetcher_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            OfficialModelSourceFetcher(allowed_hosts=set())
        with self.assertRaises(ValueError):
            OfficialModelSourceFetcher(
                allowed_hosts={"provider.example"}, timeout_seconds=0
            )


class OfficialModelSourceSeedTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.registry = SQLiteModelResearchSourceRegistry(self.db)

    def tearDown(self):
        self.db.close()

    def test_official_source_seed_is_idempotent_and_does_not_overwrite_manual_changes(self):
        first = seed_official_model_research_sources(self.registry, actor_id="OWNER")
        second = seed_official_model_research_sources(self.registry, actor_id="OWNER")
        self.assertEqual(len(first), 6)
        self.assertEqual(len(second), 6)
        self.assertEqual(
            {item.source.provider_id for item in first},
            {"google", "openai", "anthropic"},
        )
        self.assertEqual(
            {item.source.source_kind for item in first},
            {"model_catalog", "pricing"},
        )
        self.assertTrue(all(item.version == 1 for item in second))

        source = first[0].source
        modified = ModelResearchSource(
            source_id=source.source_id,
            provider_id=source.provider_id,
            label="Manually edited source",
            url=source.url,
            publisher=source.publisher,
            source_kind=source.source_kind,
            check_interval_seconds=source.check_interval_seconds,
            freshness_ttl_seconds=source.freshness_ttl_seconds,
            enabled=source.enabled,
        )
        self.registry.save_source(
            modified, actor_id="OWNER", change_reason="manual review",
            expected_version=1,
        )
        from ai_group_platform.model_research_sources import ModelResearchSourceConflict
        with self.assertRaises(ModelResearchSourceConflict):
            seed_official_model_research_sources(self.registry, actor_id="OWNER")


if __name__ == "__main__":
    unittest.main()
