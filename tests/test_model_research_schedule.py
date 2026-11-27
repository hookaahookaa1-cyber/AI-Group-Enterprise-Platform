import sqlite3
import unittest
from datetime import datetime, timedelta, timezone

from ai_group_platform.contracts import EventContractRegistry
from ai_group_platform.events import SQLiteEventOutbox
from ai_group_platform.inbox import SQLiteConsumerInbox
from ai_group_platform.consumer_uow import SQLiteConsumerUnitOfWorkFactory
from ai_group_platform.model_research_schedule import (
    MODEL_RESEARCH_SOURCE_CHECK_EVENT,
    ModelResearchSourceCheckHandler,
    create_model_research_source_schedule,
    register_model_research_event_contract,
)
from ai_group_platform.model_research_sources import (
    ModelResearchObservation,
    ModelResearchSource,
    ObservationOutcome,
    SQLiteModelResearchSourceRegistry,
)
from ai_group_platform.publisher import ContractAwarePublisher
from ai_group_platform.scheduler import SQLiteRecurringScheduler
from ai_group_platform.worker import EventWorker


class ModelResearchScheduleTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.outbox = SQLiteEventOutbox(self.db)
        self.contracts = EventContractRegistry()
        register_model_research_event_contract(self.contracts)
        self.publisher = ContractAwarePublisher(self.contracts, self.outbox)
        self.scheduler = SQLiteRecurringScheduler(self.publisher)
        self.registry = SQLiteModelResearchSourceRegistry(self.db)
        self.now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
        self.source = ModelResearchSource(
            source_id="official-provider-models",
            provider_id="provider-a",
            label="Official model catalogue",
            url="https://provider.example/docs/models",
            publisher="Provider A",
            source_kind="model_catalog",
            check_interval_seconds=3600,
            freshness_ttl_seconds=86400,
        )
        self.registry.save_source(
            self.source, actor_id="OWNER", change_reason="register official source",
            expected_version=0,
        )

    def tearDown(self):
        self.db.close()

    def test_scheduled_check_runs_through_outbox_worker_and_inbox_atomically(self):
        schedule = create_model_research_source_schedule(
            self.scheduler, self.source, business_id="AI-GROUP",
            next_run_at=self.now, correlation_id="corr-model-research",
        )
        self.assertEqual(schedule.event_type, MODEL_RESEARCH_SOURCE_CHECK_EVENT)
        tick = self.scheduler.tick(now=self.now)
        self.assertEqual(tick.events_published, 1)

        checked = []

        def checker(source, previous_success):
            checked.append((source.source_id, previous_success))
            return ModelResearchObservation(
                observation_id="observation-1",
                source_id=source.source_id,
                checked_at=self.now,
                retrieved_at=self.now + timedelta(seconds=2),
                outcome=ObservationOutcome.SUCCESS,
                http_status=200,
                etag='"v1"',
                content_sha256="c" * 64,
                source_revision="v1",
                facts={"model_count": 4},
            )

        handler = ModelResearchSourceCheckHandler(checker)
        unit_of_work_factory = SQLiteConsumerUnitOfWorkFactory(
            self.db, repositories={"model_research_sources": self.registry}
        )
        worker = EventWorker(
            "model-research-worker", self.outbox,
            SQLiteConsumerInbox(self.db, unit_of_work_factory=unit_of_work_factory),
            {MODEL_RESEARCH_SOURCE_CHECK_EVENT: handler},
        )
        result = worker.run_once(now=self.now)
        self.assertEqual((result.claimed, result.acknowledged, result.retried), (1, 1, 0))
        self.assertEqual(checked, [(self.source.source_id, None)])
        self.assertEqual(
            self.registry.get_observation("observation-1").source_revision, "v1"
        )
        self.assertTrue(self.db.execute(
            "SELECT 1 FROM platform_consumer_inbox WHERE consumer_name=?",
            ("model-research-worker",),
        ).fetchone())

    def test_disabled_sources_cannot_be_scheduled_and_contract_registration_is_explicit(self):
        disabled = ModelResearchSource(
            source_id="disabled-source",
            provider_id="provider-a",
            label="Paused source",
            url="https://provider.example/docs/paused",
            publisher="Provider A",
            source_kind="policy",
            check_interval_seconds=3600,
            freshness_ttl_seconds=86400,
            enabled=False,
        )
        with self.assertRaises(ValueError):
            create_model_research_source_schedule(
                self.scheduler, disabled, business_id="AI-GROUP",
                next_run_at=self.now, correlation_id="corr-disabled",
            )
        with self.assertRaises(ValueError):
            register_model_research_event_contract(self.contracts)


if __name__ == "__main__":
    unittest.main()


    def test_platform_runtime_composes_source_registry_checker_and_bounded_cycle(self):
        from ai_group_platform.runtime import PlatformRuntime

        db = sqlite3.connect(":memory:")
        try:
            runtime = PlatformRuntime(
                db, consumer_name="runtime-model-research",
                contracts=EventContractRegistry(), handlers={},
            )
            calls = []

            def checker(source, previous_success):
                calls.append((source.source_id, previous_success))
                return ModelResearchObservation(
                    observation_id="runtime-observation",
                    source_id=source.source_id,
                    checked_at=self.now,
                    retrieved_at=self.now + timedelta(seconds=1),
                    outcome=ObservationOutcome.SUCCESS,
                    http_status=200,
                    content_sha256="d" * 64,
                    facts={"checked_by": "injected-test-checker"},
                )

            runtime.configure_model_research(checker)
            runtime.model_research_sources.save_source(
                self.source, actor_id="OWNER", change_reason="runtime integration",
                expected_version=0,
            )
            runtime.schedule_model_research_source(
                self.source, business_id="AI-GROUP", next_run_at=self.now,
                correlation_id="corr-runtime-research",
            )
            scheduled, delivered = runtime.run_model_research_cycle(now=self.now)
            self.assertEqual(scheduled.events_published, 1)
            self.assertEqual(delivered.acknowledged, 1)
            self.assertEqual(calls, [(self.source.source_id, None)])
            self.assertEqual(
                runtime.model_research_sources.get_observation(
                    "runtime-observation"
                ).facts["checked_by"],
                "injected-test-checker",
            )
            with self.assertRaises(ValueError):
                runtime.configure_model_research(checker)
        finally:
            db.close()


    def test_official_research_bootstrap_seeds_six_sources_and_runs_only_when_invoked(self):
        from ai_group_platform.model_research_fetcher import OfficialModelSourceFetcher
        from ai_group_platform.runtime import PlatformRuntime
        from ai_group_platform.model_research_sources import SourceFreshnessStatus

        db = sqlite3.connect(":memory:")
        try:
            runtime = PlatformRuntime(
                db, consumer_name="official-model-research",
                contracts=EventContractRegistry(), handlers={},
            )
            requested = []

            def transport(url, headers, timeout):
                requested.append(url)
                return 200, {
                    "Content-Type": "text/html; charset=utf-8",
                    "ETag": '"verified-source-v1"',
                }, b"official public documentation"

            fetcher = OfficialModelSourceFetcher(
                allowed_hosts={
                    "aistudio.google.com", "developers.openai.com",
                    "platform.openai.com", "platform.claude.com",
                },
                transport=transport,
                clock=lambda: self.now,
            )
            sources, schedules = runtime.configure_official_model_research(
                actor_id="OWNER", business_id="AI-GROUP",
                first_run_at=self.now, fetcher=fetcher,
            )
            self.assertEqual(len(sources), 6)
            self.assertEqual(len(schedules), 6)
            self.assertEqual(requested, [])

            scheduled, delivered = runtime.run_model_research_cycle(now=self.now)
            self.assertEqual(scheduled.events_published, 6)
            self.assertEqual(delivered.acknowledged, 6)
            self.assertEqual(len(requested), 6)
            for source in sources:
                freshness = runtime.model_research_sources.freshness(
                    source.source.source_id, now=self.now
                )
                self.assertEqual(freshness.status, SourceFreshnessStatus.FRESH)
                self.assertEqual(freshness.latest_success.http_status, 200)
        finally:
            db.close()

    def test_source_schedule_creation_is_idempotent_and_does_not_reset_next_run(self):
        schedule = create_model_research_source_schedule(
            self.scheduler, self.source, business_id="AI-GROUP",
            next_run_at=self.now, correlation_id="corr-idempotent",
        )
        self.scheduler.tick(now=self.now)
        before = self.db.execute(
            "SELECT next_run_at FROM platform_recurring_schedules WHERE schedule_id=?",
            (schedule.schedule_id,),
        ).fetchone()["next_run_at"]

        repeated = create_model_research_source_schedule(
            self.scheduler, self.source, business_id="AI-GROUP",
            next_run_at=self.now, correlation_id="corr-idempotent",
        )
        after = self.db.execute(
            "SELECT next_run_at FROM platform_recurring_schedules WHERE schedule_id=?",
            (schedule.schedule_id,),
        ).fetchone()["next_run_at"]
        self.assertEqual(repeated.schedule_id, schedule.schedule_id)
        self.assertEqual(after, before)
        self.assertEqual(
            self.db.execute(
                "SELECT COUNT(*) FROM platform_recurring_schedules WHERE schedule_id=?",
                (schedule.schedule_id,),
            ).fetchone()[0],
            1,
        )
