"""SQLite/PostgreSQL contract tests for payload-free Research Run Coverage."""
import json
import os
from dataclasses import replace
import sqlite3
import unittest
from datetime import datetime, timezone
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")
try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from group_foundation.models import Scope
from tia.postgres_migrations import TIA_BUSINESS_POSTGRES_MIGRATION_PLAN
from tia.discovery.research_run_coverage import (
    TIAResearchProviderAttempt,
    TIAResearchRunAttemptEvent,
    TIAResearchRunCoverage,
    TIAResearchRunCoverageConflict,
    TIAResearchRunCoverageNotFound,
    TIA_RESEARCH_RUN_COVERAGE_POSTGRES_MIGRATIONS,
    SQLiteTIAResearchRunCoverageRepository,
    PostgreSQLTIAResearchRunCoverageRepository,
    idempotency_digest,
)


def coverage(*, run_id="TRUN-1", business_id="BUS-A", idempotency_key="key-1",
             completed=("q1",), incomplete=("q2",), retryable=None):
    retryable = tuple(incomplete) if retryable is None else retryable
    attempt = TIAResearchProviderAttempt(
        provider_id="youcom.web", provider_version="v1", service_id="web_search",
        usage_reservation_id="usage-1",
        attempted_query_ids=("q1", "q2"), completed_query_ids=completed,
        incomplete_query_ids=incomplete, not_started_query_ids=(),
        retryable_query_ids=retryable,
    )
    return TIAResearchRunCoverage(
        run_id=run_id, scope=Scope("GRP-1", "CO-1", business_id),
        request_id="REQ-1", request_version=3, plan_digest="plan-sha256",
        payload_digest="payload-sha256",
        idempotency_key_sha256=idempotency_digest(idempotency_key),
        planned_query_ids=("q1", "q2"), attempted_query_ids=("q1", "q2"),
        completed_query_ids=completed, incomplete_query_ids=incomplete,
        not_started_query_ids=(), provider_attempts=(attempt,),
        run_status="PARTIAL", created_at="2026-12-29T00:00:00Z",
        retryable_query_ids=retryable,
    )


def attempt_event(*, event_id="TRAE-1", run_id="TRUN-1", business_id="BUS-A",
                  event_type="STARTED", provider_id="youcom.web", prior_run_id=None,
                  usage_reservation_id=None):
    return TIAResearchRunAttemptEvent(
        event_id=event_id, run_id=run_id,
        scope=Scope("GRP-1", "CO-1", business_id),
        request_id="REQ-1", request_version=3,
        plan_digest="plan-sha256", payload_digest="payload-sha256",
        idempotency_key_sha256=idempotency_digest("key-1"),
        planned_query_ids=("q1", "q2"),
        event_type=event_type, provider_id=provider_id,
        provider_version="v1", service_id="web_search",
        occurred_at="2026-12-31T00:00:00Z",
        reason_code=(
            None if event_type == "STARTED"
            else "provider_execution_raised" if event_type == "UNKNOWN"
            else "provider_execution_finalized"
        ),
        prior_run_id=prior_run_id,
        usage_reservation_id=usage_reservation_id,
    )


class ResearchRunCoverageConformanceMixin:
    def test_round_trip_preserves_only_operational_metadata(self):
        item = coverage()
        stored = self.repository.add(item)
        self.assertEqual(stored, item)
        self.assertEqual(
            self.repository.get_for_business(item.run_id, business_id="BUS-A"), item,
        )
        if isinstance(self.repository, SQLiteTIAResearchRunCoverageRepository):
            raw = self.connection.execute(
                "SELECT record_json FROM tia_research_run_coverage WHERE run_id=?",
                (item.run_id,),
            ).fetchone()[0]
        else:
            raw = self.connection.execute(
                "SELECT record_json FROM tia_research_run_coverage WHERE run_id=%s",
                (item.run_id,),
            ).fetchone()[0]
        serialized = json.dumps(raw) if not isinstance(raw, str) else raw
        self.assertNotIn("query_text", serialized)
        self.assertNotIn("snippet", serialized)
        self.assertNotIn("https://", serialized)

    def test_exact_business_scope_and_idempotent_replay(self):
        item = coverage()
        self.repository.add(item)
        with self.assertRaises(TIAResearchRunCoverageNotFound):
            self.repository.get_for_business(item.run_id, business_id="BUS-B")
        replay = coverage(run_id="TRUN-REPLAY")
        self.assertEqual(self.repository.add(replay).run_id, item.run_id)

    def test_same_idempotency_key_with_changed_coverage_is_rejected(self):
        self.repository.add(coverage())
        changed = coverage(run_id="TRUN-CHANGED", completed=("q1",), incomplete=())
        with self.assertRaises(TIAResearchRunCoverageConflict):
            self.repository.add(changed)

    def test_list_for_business_is_request_scoped_ordered_and_bounded(self):
        older = coverage(run_id="TRUN-OLDER", idempotency_key="older")
        newer = replace(
            coverage(run_id="TRUN-NEWER", idempotency_key="newer"),
            created_at="2026-12-30T00:00:00Z",
        )
        other_business = coverage(run_id="TRUN-OTHER", business_id="BUS-B", idempotency_key="other")
        self.repository.add(older)
        self.repository.add(newer)
        self.repository.add(other_business)
        self.assertEqual(
            tuple(item.run_id for item in self.repository.list_for_business(
                "REQ-1", business_id="BUS-A", limit=1,
            )),
            ("TRUN-NEWER",),
        )
        self.assertEqual(
            tuple(item.run_id for item in self.repository.list_for_business(
                "REQ-1", business_id="BUS-A", limit=20,
            )),
            ("TRUN-NEWER", "TRUN-OLDER"),
        )
        self.assertEqual(
            self.repository.list_for_business("REQ-1", business_id="BUS-C"), (),
        )
        with self.assertRaises(ValueError):
            self.repository.list_for_business("REQ-1", business_id="BUS-A", limit=201)

    def test_retryable_query_outcome_round_trips_as_explicit_metadata(self):
        item = coverage(retryable=("q2",))
        stored = self.repository.add(item)
        self.assertEqual(stored.retryable_query_ids, ("q2",))
        self.assertEqual(stored.provider_attempts[0].retryable_query_ids, ("q2",))

    def test_retryable_query_must_be_incomplete(self):
        item = coverage(retryable=())
        with self.assertRaises(ValueError):
            TIAResearchRunCoverage(
                run_id="TRUN-RETRY-BAD", scope=item.scope, request_id=item.request_id,
                request_version=item.request_version, plan_digest=item.plan_digest,
                payload_digest=item.payload_digest,
                idempotency_key_sha256=idempotency_digest("retry-bad"),
                planned_query_ids=item.planned_query_ids, attempted_query_ids=item.attempted_query_ids,
                completed_query_ids=item.completed_query_ids, incomplete_query_ids=item.incomplete_query_ids,
                not_started_query_ids=item.not_started_query_ids, provider_attempts=item.provider_attempts,
                run_status=item.run_status, created_at=item.created_at,
                retryable_query_ids=("q1",),
            )

    def test_attempt_lifecycle_events_are_append_only_and_business_scoped(self):
        started = attempt_event()
        finalized = attempt_event(
            event_id="TRAE-2", event_type="FINALIZED", prior_run_id="TRUN-PARENT",
        )
        self.repository.append_attempt_event(started)
        self.repository.append_attempt_event(finalized)
        events = self.repository.list_attempt_events_for_business(
            "TRUN-1", business_id="BUS-A",
        )
        self.assertEqual(tuple(item.event_type for item in events), ("STARTED", "FINALIZED"))
        self.assertEqual(events[0].planned_query_ids, ("q1", "q2"))
        self.assertEqual(events[1].prior_run_id, "TRUN-PARENT")
        with self.assertRaises(Exception):
            self.repository.connection.execute(
                "UPDATE tia_research_run_attempt_events SET record_json='{}' WHERE event_id='TRAE-1'"
            )
        with self.assertRaises(Exception):
            self.repository.connection.execute(
                "DELETE FROM tia_research_run_attempt_events WHERE event_id='TRAE-1'"
            )
        self.assertEqual(
            self.repository.list_attempt_events_for_business(
                "TRUN-1", business_id="BUS-OTHER",
            ),
            (),
        )
        self.assertEqual(
            tuple(item.event_type for item in self.repository.list_attempt_events_for_request(
                "REQ-1", business_id="BUS-A",
            )),
            ("STARTED", "FINALIZED"),
        )
        self.assertEqual(
            self.repository.list_attempt_events_for_request("REQ-1", business_id="BUS-OTHER"),
            (),
        )

    def test_unknown_attempt_preserves_reserved_usage_and_parent_lineage(self):
        event = attempt_event(
            event_id="TRAE-UNKNOWN", event_type="UNKNOWN",
            prior_run_id="TRUN-PARENT",
            usage_reservation_id="research-search-reservation-unknown",
        )
        self.repository.append_attempt_event(event)
        stored = self.repository.list_attempt_events_for_business(
            "TRUN-1", business_id="BUS-A",
        )
        self.assertEqual(stored[-1].event_type, "UNKNOWN")
        self.assertEqual(stored[-1].prior_run_id, "TRUN-PARENT")
        self.assertEqual(
            stored[-1].usage_reservation_id,
            "research-search-reservation-unknown",
        )

    def test_not_started_attempt_preserves_released_reservation_link(self):
        event = attempt_event(
            event_id="TRAE-NOT-STARTED", event_type="NOT_STARTED",
            usage_reservation_id="released-reservation-1",
        )
        self.repository.append_attempt_event(event)
        stored = self.repository.list_attempt_events_for_business(
            "TRUN-1", business_id="BUS-A",
        )
        self.assertEqual(stored[-1].event_type, "NOT_STARTED")
        self.assertEqual(stored[-1].usage_reservation_id, "released-reservation-1")

    def test_not_started_append_commit_acknowledgement_loss_is_recovered_from_durable_history(self):
        self.connection.commit()
        started = attempt_event(
            event_id="TRAE-NOT-STARTED-ACK-STARTED", run_id="TRUN-NOT-STARTED-ACK",
            event_type="STARTED", prior_run_id="TRUN-PARENT",
            usage_reservation_id="released-reservation-ack",
        )
        released = attempt_event(
            event_id="TRAE-NOT-STARTED-ACK-RELEASED", run_id="TRUN-NOT-STARTED-ACK",
            event_type="NOT_STARTED", prior_run_id="TRUN-PARENT",
            usage_reservation_id="released-reservation-ack",
        )
        self.repository.append_attempt_event(started)
        self.connection.commit()
        with self.assertRaisesRegex(RuntimeError, "NOT_STARTED commit acknowledgement lost"):
            self.connection.execute("BEGIN")
            self.repository.append_attempt_event(released)
            self.connection.commit()
            raise RuntimeError("NOT_STARTED commit acknowledgement lost")
        repository = type(self.repository)(self.connection)
        recovered = repository.list_attempt_events_for_business(
            "TRUN-NOT-STARTED-ACK", business_id="BUS-A",
        )
        self.assertEqual(tuple(item.event_type for item in recovered), ("STARTED", "NOT_STARTED"))
        self.assertEqual(recovered[-1].usage_reservation_id, "released-reservation-ack")
        self.assertEqual(recovered[-1].prior_run_id, "TRUN-PARENT")

    def test_rolled_back_not_started_append_leaves_started_intent_unresolved(self):
        self.connection.commit()
        started = attempt_event(
            event_id="TRAE-NOT-STARTED-ROLLBACK-STARTED", run_id="TRUN-NOT-STARTED-ROLLBACK",
            event_type="STARTED", prior_run_id="TRUN-PARENT",
            usage_reservation_id="released-reservation-rollback",
        )
        released = attempt_event(
            event_id="TRAE-NOT-STARTED-ROLLBACK-RELEASED", run_id="TRUN-NOT-STARTED-ROLLBACK",
            event_type="NOT_STARTED", prior_run_id="TRUN-PARENT",
            usage_reservation_id="released-reservation-rollback",
        )
        self.repository.append_attempt_event(started)
        self.connection.commit()
        self.connection.execute("BEGIN")
        self.repository.append_attempt_event(released)
        self.connection.rollback()
        repository = type(self.repository)(self.connection)
        recovered = repository.list_attempt_events_for_business(
            "TRUN-NOT-STARTED-ROLLBACK", business_id="BUS-A",
        )
        self.assertEqual(tuple(item.event_type for item in recovered), ("STARTED",))
        self.assertEqual(recovered[0].usage_reservation_id, "released-reservation-rollback")

    def test_unknown_attempt_event_is_distinct_from_finalized_failure(self):
        self.repository.append_attempt_event(
            attempt_event(event_type="UNKNOWN", event_id="TRAE-UNKNOWN"),
        )
        events = self.repository.list_attempt_events_for_business(
            "TRUN-1", business_id="BUS-A",
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].event_type, "UNKNOWN")
        self.assertEqual(events[0].reason_code, "provider_execution_raised")

    def test_invalid_overlap_is_rejected_before_storage(self):
        item = coverage()
        with self.assertRaises(ValueError):
            TIAResearchRunCoverage(
                run_id="TRUN-BAD", scope=item.scope, request_id=item.request_id,
                request_version=item.request_version, plan_digest=item.plan_digest,
                payload_digest=item.payload_digest,
                idempotency_key_sha256=idempotency_digest("key-bad"),
                planned_query_ids=("q1", "q2"), attempted_query_ids=("q1", "q2"),
                completed_query_ids=("q1",), incomplete_query_ids=("q1", "q2"),
                not_started_query_ids=(), provider_attempts=item.provider_attempts,
                run_status="PARTIAL", created_at=item.created_at,
            )


    def test_committed_child_coverage_survives_lost_commit_acknowledgement(self):
        # STARTED is durable before provider I/O. Coverage + FINALIZED share
        # the finalization transaction; the simulated acknowledgement is lost
        # only after the database has committed it.
        self.connection.commit()
        parent_started = attempt_event(
            event_id="TRAE-ACK-PARENT-STARTED", run_id="TRUN-PARENT",
            event_type="STARTED",
        )
        self.repository.append_attempt_event(parent_started)
        self.connection.commit()

        child = replace(
            coverage(run_id="TRUN-ACK-CHILD", idempotency_key="ack-child"),
            prior_run_id="TRUN-PARENT",
        )
        child_finalized = replace(
            attempt_event(
                event_id="TRAE-ACK-CHILD-FINAL", run_id=child.run_id,
                event_type="FINALIZED", provider_id="exa.search",
                prior_run_id="TRUN-PARENT",
            ),
            plan_digest=child.plan_digest,
            payload_digest="subset-payload-digest",
            idempotency_key_sha256=child.idempotency_key_sha256,
            planned_query_ids=("q2",),
        )

        with self.assertRaisesRegex(RuntimeError, "commit acknowledgement lost"):
            self.connection.execute("BEGIN")
            self.repository.add(child)
            self.repository.append_attempt_event(child_finalized)
            self.connection.commit()
            raise RuntimeError("commit acknowledgement lost")

        # Reconstruct the adapter after the lost acknowledgement: durable
        # read-back, not the caller's return value, is authoritative.
        repository = type(self.repository)(self.connection)
        recovered = repository.get_for_business(child.run_id, business_id="BUS-A")
        self.assertEqual(recovered, child)
        events = repository.list_attempt_events_for_business(
            child.run_id, business_id="BUS-A",
        )
        self.assertEqual(tuple(item.event_type for item in events), ("FINALIZED",))
        self.assertEqual(events[0].prior_run_id, "TRUN-PARENT")

    def test_rolled_back_child_finalization_keeps_only_started_intent(self):
        self.connection.commit()
        started = attempt_event(
            event_id="TRAE-ROLLBACK-CHILD-STARTED", run_id="TRUN-ROLLBACK-CHILD",
            event_type="STARTED", provider_id="exa.search",
            prior_run_id="TRUN-PARENT",
        )
        self.repository.append_attempt_event(started)
        self.connection.commit()

        child = replace(
            coverage(run_id="TRUN-ROLLBACK-CHILD", idempotency_key="rollback-child"),
            prior_run_id="TRUN-PARENT",
        )
        finalized = replace(
            attempt_event(
                event_id="TRAE-ROLLBACK-CHILD-FINAL", run_id=child.run_id,
                event_type="FINALIZED", provider_id="exa.search",
                prior_run_id="TRUN-PARENT",
            ),
            plan_digest=child.plan_digest,
            payload_digest="subset-payload-digest",
            idempotency_key_sha256=child.idempotency_key_sha256,
            planned_query_ids=("q2",),
        )
        self.connection.execute("BEGIN")
        self.repository.add(child)
        self.repository.append_attempt_event(finalized)
        self.connection.rollback()

        repository = type(self.repository)(self.connection)
        with self.assertRaises(TIAResearchRunCoverageNotFound):
            repository.get_for_business(child.run_id, business_id="BUS-A")
        events = repository.list_attempt_events_for_business(
            child.run_id, business_id="BUS-A",
        )
        self.assertEqual(tuple(item.event_type for item in events), ("STARTED",))
        self.assertEqual(events[0].prior_run_id, "TRUN-PARENT")


class ResearchRunCoverageMigrationOrderTests(unittest.TestCase):
    def test_coverage_table_migration_precedes_business_rls_migration(self):
        components = [component for component, _ in TIA_BUSINESS_POSTGRES_MIGRATION_PLAN]
        self.assertLess(
            components.index("tia.research-run-coverage"),
            components.index("tia.business-security"),
        )

class SQLiteResearchRunCoverageTests(ResearchRunCoverageConformanceMixin, unittest.TestCase):
    def test_existing_attempt_table_migrates_without_losing_immutable_rows(self):
        connection = sqlite3.connect(":memory:")
        connection.execute("""
            CREATE TABLE tia_research_run_attempt_events (
                event_sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT NOT NULL UNIQUE,
                run_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                request_version INTEGER NOT NULL,
                event_type TEXT NOT NULL CHECK (event_type IN ('STARTED', 'FINALIZED', 'UNKNOWN')),
                provider_id TEXT NOT NULL,
                provider_version TEXT NOT NULL,
                service_id TEXT NOT NULL,
                record_json TEXT NOT NULL,
                occurred_at TEXT NOT NULL
            )
        """)
        connection.execute("""
            INSERT INTO tia_research_run_attempt_events
                (event_id, run_id, group_id, company_id, business_id, request_id,
                 request_version, event_type, provider_id, provider_version,
                 service_id, record_json, occurred_at)
            VALUES ('TRAE-LEGACY', 'TRUN-LEGACY', 'GRP-1', 'CO-1', 'BUS-A',
                    'REQ-1', 3, 'STARTED', 'youcom.web', 'v1',
                    'web_search', '{}', '2026-12-31T00:00:00Z')
        """)
        connection.execute("""
            CREATE TRIGGER trg_tia_research_run_attempt_events_no_update
            BEFORE UPDATE ON tia_research_run_attempt_events
            BEGIN SELECT RAISE(ABORT, 'append-only'); END
        """)
        connection.execute("""
            CREATE TRIGGER trg_tia_research_run_attempt_events_no_delete
            BEFORE DELETE ON tia_research_run_attempt_events
            BEGIN SELECT RAISE(ABORT, 'append-only'); END
        """)
        connection.commit()
        repository = SQLiteTIAResearchRunCoverageRepository(connection)
        legacy = connection.execute(
            "SELECT event_id, event_type FROM tia_research_run_attempt_events"
        ).fetchall()
        self.assertEqual(legacy, [("TRAE-LEGACY", "STARTED")])
        connection.execute("""
            INSERT INTO tia_research_run_attempt_events
                (event_id, run_id, group_id, company_id, business_id, request_id,
                 request_version, event_type, provider_id, provider_version,
                 service_id, record_json, occurred_at)
            VALUES ('TRAE-NOT-STARTED-MIGRATED', 'TRUN-LEGACY', 'GRP-1', 'CO-1',
                    'BUS-A', 'REQ-1', 3, 'NOT_STARTED', 'youcom.web', 'v1',
                    'web_search', '{}', '2027-01-01T00:00:00Z')
        """)
        with self.assertRaises(Exception):
            connection.execute(
                "UPDATE tia_research_run_attempt_events SET event_type='UNKNOWN' WHERE event_id='TRAE-LEGACY'"
            )
        self.assertEqual(
            connection.execute(
                "SELECT COUNT(*) FROM tia_research_run_attempt_events WHERE event_type='NOT_STARTED'"
            ).fetchone()[0],
            1,
        )
        connection.close()

    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteTIAResearchRunCoverageRepository(self.connection)

    def tearDown(self):
        self.connection.close()


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLResearchRunCoverageTests(ResearchRunCoverageConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_run_coverage_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.research-run-coverage", TIA_RESEARCH_RUN_COVERAGE_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLTIAResearchRunCoverageRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')


if __name__ == "__main__":
    unittest.main()
