import sqlite3
import unittest
from datetime import datetime, timedelta, timezone

from ai_group_platform.model_research_sources import (
    ModelResearchObservation,
    ModelResearchSource,
    ModelResearchSourceConflict,
    ModelResearchSourceNotFound,
    ObservationOutcome,
    SourceFreshnessStatus,
    SQLiteModelResearchSourceRegistry,
)


class ModelResearchSourceRegistryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.registry = SQLiteModelResearchSourceRegistry(self.db)
        self.now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
        self.source = ModelResearchSource(
            source_id="google-model-catalog",
            provider_id="google",
            label="Official model catalogue",
            url="https://ai.google.dev/gemini-api/docs/models",
            publisher="Google",
            source_kind="model_catalog",
            check_interval_seconds=3600,
            freshness_ttl_seconds=86400,
        )

    def tearDown(self):
        self.db.close()

    def test_constructor_rejects_active_caller_transaction_without_mutation(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute(
                "CREATE TABLE constructor_guard_sentinel (value TEXT PRIMARY KEY)"
            )
            connection.commit()
            original_row_factory = connection.row_factory
            connection.execute("BEGIN")
            connection.execute(
                "INSERT INTO constructor_guard_sentinel (value) VALUES (?)",
                ("preserve-me",),
            )

            with self.assertRaisesRegex(RuntimeError, "idle connection"):
                SQLiteModelResearchSourceRegistry(connection)

            self.assertTrue(connection.in_transaction)
            self.assertIs(connection.row_factory, original_row_factory)
            self.assertEqual(
                "preserve-me",
                connection.execute(
                    "SELECT value FROM constructor_guard_sentinel"
                ).fetchone()[0],
            )
            for table in (
                "ai_model_research_source_versions",
                "ai_model_research_source_heads",
                "ai_model_research_observations",
            ):
                self.assertIsNone(connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                    (table,),
                ).fetchone())
            self.assertIsNone(connection.execute(
                "SELECT name FROM sqlite_master WHERE type='index' "
                "AND name='idx_model_research_observations_source_time'"
            ).fetchone())

            connection.rollback()
            self.assertIsNone(connection.execute(
                "SELECT value FROM constructor_guard_sentinel"
            ).fetchone())
        finally:
            connection.close()

    def register(self):
        return self.registry.save_source(
            self.source, actor_id="OWNER", change_reason="initial source registration",
            expected_version=0,
        )

    def test_source_definition_is_versioned_and_unknowns_are_not_inferred(self):
        first = self.register()
        self.assertEqual(first.version, 1)
        self.assertEqual(first.source.url, self.source.url)
        changed = ModelResearchSource(
            source_id=self.source.source_id,
            provider_id=self.source.provider_id,
            label="Official Gemini model catalogue",
            url=self.source.url,
            publisher=self.source.publisher,
            source_kind=self.source.source_kind,
            check_interval_seconds=self.source.check_interval_seconds,
            freshness_ttl_seconds=self.source.freshness_ttl_seconds,
        )
        second = self.registry.save_source(
            changed, actor_id="OWNER", change_reason="clarify source label",
            expected_version=1,
        )
        self.assertEqual(second.version, 2)
        self.assertEqual(self.registry.get_source_version(self.source.source_id, 1).source.label,
                         "Official model catalogue")
        with self.assertRaises(ModelResearchSourceConflict):
            self.registry.save_source(
                changed, actor_id="OWNER", change_reason="stale update", expected_version=1
            )

    def test_source_url_and_schedule_policy_are_validated(self):
        with self.assertRaises(ValueError):
            ModelResearchSource(
                "bad", "provider", "label", "http://example.com", "publisher",
                "model_catalog", 3600, 86400,
            )
        with self.assertRaises(ValueError):
            ModelResearchSource(
                "bad-port", "provider", "label", "https://example.com:8443", "publisher",
                "model_catalog", 3600, 86400,
            )
        with self.assertRaises(ValueError):
            ModelResearchSource(
                "bad-kind", "provider", "label", "https://example.com", "publisher",
                "social", 3600, 86400,
            )
        with self.assertRaises(ValueError):
            ModelResearchSource(
                "too-fast", "provider", "label", "https://example.com", "publisher",
                "pricing", 30, 86400,
            )

    def test_freshness_tracks_latest_success_and_failed_attempt_separately(self):
        self.register()
        self.assertEqual(
            self.registry.freshness(self.source.source_id, now=self.now).status,
            SourceFreshnessStatus.NEVER_CHECKED,
        )
        success = ModelResearchObservation(
            observation_id="obs-success",
            source_id=self.source.source_id,
            checked_at=self.now,
            retrieved_at=self.now + timedelta(seconds=2),
            outcome=ObservationOutcome.SUCCESS,
            http_status=200,
            etag='"rev-1"',
            content_sha256="a" * 64,
            source_revision="rev-1",
            facts={"models_seen": 3, "pricing_changed": False},
        )
        self.registry.record_observation(success)
        fresh = self.registry.freshness(
            self.source.source_id, now=self.now + timedelta(hours=1)
        )
        self.assertEqual(fresh.status, SourceFreshnessStatus.FRESH)
        self.assertEqual(fresh.latest_success.observation_id, "obs-success")

        failed = ModelResearchObservation(
            observation_id="obs-failed",
            source_id=self.source.source_id,
            checked_at=self.now + timedelta(hours=2),
            retrieved_at=self.now + timedelta(hours=2, seconds=1),
            outcome=ObservationOutcome.FAILED,
            http_status=503,
            failure_code="UPSTREAM_UNAVAILABLE",
        )
        self.registry.record_observation(failed)
        after_failure = self.registry.freshness(
            self.source.source_id, now=self.now + timedelta(hours=3)
        )
        self.assertEqual(after_failure.status, SourceFreshnessStatus.CHECK_FAILED)
        self.assertEqual(after_failure.latest_success.observation_id, "obs-success")
        self.assertEqual(after_failure.latest_attempt.observation_id, "obs-failed")

    def test_stale_not_modified_and_disabled_states(self):
        self.register()
        baseline = ModelResearchObservation(
            observation_id="obs-baseline",
            source_id=self.source.source_id,
            checked_at=self.now,
            retrieved_at=self.now + timedelta(seconds=1),
            outcome=ObservationOutcome.SUCCESS,
            http_status=200,
            etag='"unchanged"',
            content_sha256="b" * 64,
        )
        self.registry.record_observation(baseline)
        observed = ModelResearchObservation(
            observation_id="obs-304",
            source_id=self.source.source_id,
            checked_at=self.now + timedelta(hours=1),
            retrieved_at=self.now + timedelta(hours=1, seconds=1),
            outcome=ObservationOutcome.NOT_MODIFIED,
            http_status=304,
            etag='"unchanged"',
        )
        self.registry.record_observation(observed)
        stale = self.registry.freshness(
            self.source.source_id, now=self.now + timedelta(days=2)
        )
        self.assertEqual(stale.status, SourceFreshnessStatus.STALE)
        disabled_source = ModelResearchSource(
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
        self.registry.save_source(
            disabled_source, actor_id="OWNER", change_reason="pause source monitoring",
            expected_version=1,
        )
        self.assertEqual(
            self.registry.freshness(self.source.source_id, now=self.now).status,
            SourceFreshnessStatus.DISABLED,
        )

    def test_record_observation_joins_caller_transaction_without_committing(self):
        self.register()
        self.db.execute(
            "CREATE TABLE observation_guard_sentinel (value TEXT PRIMARY KEY)"
        )
        self.db.commit()
        self.db.execute("BEGIN")
        self.db.execute(
            "INSERT INTO observation_guard_sentinel (value) VALUES (?)",
            ("caller-owned",),
        )
        observation = ModelResearchObservation(
            observation_id="obs-caller-owned",
            source_id=self.source.source_id,
            checked_at=self.now,
            retrieved_at=self.now + timedelta(seconds=1),
            outcome=ObservationOutcome.SUCCESS,
            http_status=200,
        )

        self.registry.record_observation(observation)

        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            "caller-owned",
            self.db.execute(
                "SELECT value FROM observation_guard_sentinel"
            ).fetchone()["value"],
        )
        self.assertEqual(
            "obs-caller-owned",
            self.db.execute(
                "SELECT observation_id FROM ai_model_research_observations"
            ).fetchone()["observation_id"],
        )
        self.db.rollback()
        self.assertIsNone(self.db.execute(
            "SELECT value FROM observation_guard_sentinel"
        ).fetchone())
        with self.assertRaises(ModelResearchSourceNotFound):
            self.registry.get_observation("obs-caller-owned")

    def test_observations_are_append_only_and_validate_provenance(self):
        self.register()
        observation = ModelResearchObservation(
            observation_id="obs-1", source_id=self.source.source_id,
            checked_at=self.now, retrieved_at=self.now + timedelta(seconds=1),
            outcome=ObservationOutcome.SUCCESS, http_status=200,
            facts={"model_id": "verified-model-id"},
        )
        self.registry.record_observation(observation)
        self.assertEqual(self.registry.get_observation("obs-1"), observation)
        with self.assertRaises(sqlite3.IntegrityError):
            self.registry.record_observation(observation)
        with self.assertRaises(ModelResearchSourceNotFound):
            self.registry.record_observation(ModelResearchObservation(
                observation_id="obs-missing", source_id="missing-source",
                checked_at=self.now, retrieved_at=self.now + timedelta(seconds=1),
                outcome=ObservationOutcome.SUCCESS, http_status=200,
            ))
        with self.assertRaises(ValueError):
            ModelResearchObservation(
                observation_id="bad-time", source_id=self.source.source_id,
                checked_at=self.now + timedelta(seconds=2), retrieved_at=self.now,
                outcome=ObservationOutcome.SUCCESS, http_status=200,
            )
        with self.assertRaises(ValueError):
            ModelResearchObservation(
                observation_id="bad-failure", source_id=self.source.source_id,
                checked_at=self.now, retrieved_at=self.now + timedelta(seconds=1),
                outcome=ObservationOutcome.FAILED,
            )
        with self.assertRaises(ValueError):
            ModelResearchObservation(
                observation_id="bad-304", source_id=self.source.source_id,
                checked_at=self.now, retrieved_at=self.now + timedelta(seconds=1),
                outcome=ObservationOutcome.NOT_MODIFIED, http_status=304,
            )


if __name__ == "__main__":
    unittest.main()
