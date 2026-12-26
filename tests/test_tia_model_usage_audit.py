import sqlite3
import unittest
import tempfile
from datetime import datetime, timedelta, timezone

from group_foundation.errors import DuplicateRecordError
from group_foundation.repository import AuditEvent, InMemoryRegistryRepository
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from tia.agents.model_usage_governance import ModelUsagePolicy, SQLiteModelUsageGuard
from tia.agents.model_usage_audit import (
    ModelUsageAuditRelayError,
    SQLiteModelUsageAuditOutboxRelay,
)


class ActorResolver:
    def resolve_actor_id(self, *, actor_role_id, scope):
        if scope.business_id != "BUSINESS-A" or actor_role_id != "researcher":
            raise ValueError("scope/role mismatch")
        return "workload-actor-1"


class AppendThenRaiseRepository(InMemoryRegistryRepository):
    def __init__(self):
        super().__init__()
        self.raise_after_append = True

    def append_audit(self, event):
        super().append_audit(event)
        if self.raise_after_append:
            self.raise_after_append = False
            raise RuntimeError("simulated acknowledgement loss after Foundation commit")


class FailingRepository(InMemoryRegistryRepository):
    def append_audit(self, event):
        raise RuntimeError("Foundation unavailable")


class ModelUsageAuditOutboxTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.guard = SQLiteModelUsageGuard(self.db)
        self.now = datetime.now(timezone.utc)
        self.guard.add_policy(ModelUsagePolicy(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            window_start=self.now - timedelta(minutes=1),
            window_end=self.now + timedelta(hours=1), invocation_limit=3,
        ))

    def tearDown(self):
        self.db.close()

    def reserve(self):
        return self.guard.reserve(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier="local", task_id="TASK-A", correlation_id="corr-A",
            idempotency_key="attempt-A", reservation_id="reservation-A",
            occurred_at=self.now, actor_role_id="researcher",
            target_id="target-local", contract_version="contract-v1",
        )

    def test_snapshot_reports_oldest_pending_delivery_age_for_monitoring(self):
        self.reserve()
        relay = SQLiteModelUsageAuditOutboxRelay(
            self.db, InMemoryRegistryRepository(), ActorResolver(),
        )

        observed_at = self.now + timedelta(minutes=5, seconds=12)
        snapshot = relay.snapshot(observed_at=observed_at)

        self.assertEqual(snapshot.pending_count, 1)
        self.assertEqual(snapshot.delivered_count, 0)
        self.assertIsNotNone(snapshot.oldest_pending_at)
        self.assertLessEqual(snapshot.oldest_pending_at, observed_at)
        expected_age = (observed_at - snapshot.oldest_pending_at).total_seconds()
        self.assertAlmostEqual(snapshot.oldest_pending_age_seconds, expected_age, places=6)
        self.assertAlmostEqual(snapshot.oldest_pending_age_seconds, 312.0, places=3)

        delivered = relay.relay_batch(limit=10)
        self.assertEqual(delivered.delivered_count, 1)
        healthy = relay.snapshot(observed_at=observed_at)
        self.assertEqual(healthy.pending_count, 0)
        self.assertIsNone(healthy.oldest_pending_at)
        self.assertIsNone(healthy.oldest_pending_age_seconds)

    def test_witness_required_outcomes_are_visible_but_not_relayed(self):
        self.reserve()
        self.guard.reserve(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier="local", task_id="TASK-COUNTED", correlation_id="corr-counted",
            idempotency_key="attempt-counted", reservation_id="reservation-counted",
            occurred_at=self.now, actor_role_id="researcher",
            target_id="target-local", contract_version="contract-v1",
        )
        self.guard.count_invocation("reservation-counted", business_id="BUSINESS-A")
        self.guard.reserve(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier="local", task_id="TASK-UNCERTAIN", correlation_id="corr-uncertain",
            idempotency_key="attempt-uncertain", reservation_id="reservation-uncertain",
            occurred_at=self.now, actor_role_id="researcher",
            target_id="target-local", contract_version="contract-v1",
        )
        self.guard.mark_outcome_uncertain(
            "reservation-uncertain", business_id="BUSINESS-A",
            failure_code="PROVIDER_TIMEOUT",
        )

        repository = InMemoryRegistryRepository()
        relay = SQLiteModelUsageAuditOutboxRelay(self.db, repository, ActorResolver())
        eligible = relay.pending()
        witness = relay.witness_required()
        self.assertEqual(len(eligible), 3)
        self.assertEqual({item.event_type for item in eligible}, {"reservation_created"})
        self.assertEqual(len(witness), 2)
        self.assertEqual(
            {item.event_type for item in witness},
            {"invocation_counted", "invocation_outcome_uncertain"},
        )

        batch = relay.relay_batch(limit=10)
        self.assertEqual(batch.attempted_count, 3)
        self.assertEqual(batch.delivered_count, 3)
        self.assertEqual(batch.pending_count, 2)
        snapshot = relay.snapshot()
        self.assertEqual(snapshot.pending_count, 2)
        self.assertEqual(snapshot.witness_required_count, 2)

        counted = next(item for item in witness if item.event_type == "invocation_counted")
        with self.assertRaisesRegex(ModelUsageAuditRelayError, "EC-10 witness"):
            relay.relay_one(counted.outbox_id)
        for item in witness:
            state = self.db.execute(
                "SELECT delivery_state,foundation_event_id FROM tia_model_usage_audit_outbox WHERE outbox_id=?",
                (item.outbox_id,),
            ).fetchone()
            self.assertEqual(state["delivery_state"], "PENDING")
            self.assertIsNone(state["foundation_event_id"])
            events = repository.list_audit_events(
                resource_type="tia_model_usage", resource_id=item.reservation_id,
            )
            self.assertEqual(
                [event.action for event in events],
                ["tia.model_usage.reservation_created"],
            )
            self.assertNotIn(
                f"tia.model_usage.{item.event_type}",
                [event.action for event in events],
            )

    def test_snapshot_requires_timezone_aware_observation_time(self):
        relay = SQLiteModelUsageAuditOutboxRelay(
            self.db, InMemoryRegistryRepository(), ActorResolver(),
        )
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            relay.snapshot(observed_at=datetime(2026, 12, 14, 12, 0, 0))

    def test_reservation_and_payload_free_outbox_are_committed_together(self):
        item = self.reserve()
        row = self.db.execute(
            "SELECT * FROM tia_model_usage_audit_outbox WHERE reservation_id=?",
            (item.reservation_id,),
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["delivery_state"], "PENDING")
        self.assertEqual(row["actor_role_id"], "researcher")
        self.assertEqual(row["target_id"], "target-local")
        self.assertEqual(row["contract_version"], "contract-v1")
        self.assertNotIn("payload", row.keys())
        self.assertNotIn("tokens", row.keys())
        self.assertNotIn("cost", row.keys())
        self.guard.count_invocation(item.reservation_id, business_id="BUSINESS-A")
        self.assertEqual(
            self.db.execute(
                "SELECT event_type FROM tia_model_usage_audit_outbox ORDER BY rowid"
            ).fetchall(),
            self.db.execute(
                "SELECT event_type FROM tia_model_usage_events ORDER BY rowid"
            ).fetchall(),
        )

    def test_outbox_insert_failure_rolls_back_reservation_and_lifecycle_event(self):
        self.db.execute("""
            CREATE TRIGGER reject_model_usage_outbox
            BEFORE INSERT ON tia_model_usage_audit_outbox
            BEGIN SELECT RAISE(ABORT, 'outbox unavailable'); END
        """)
        with self.assertRaises(sqlite3.IntegrityError):
            self.reserve()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM tia_model_usage_reservations").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM tia_model_usage_events").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM tia_model_usage_audit_outbox").fetchone()[0], 0)

    def test_worker_bound_outbox_uses_exact_worker_actor_resolver(self):
        self.guard.reserve(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier="local", task_id="TASK-WORKER", correlation_id="corr-worker",
            idempotency_key="model-attempt-worker", reservation_id="reservation-worker",
            occurred_at=self.now, actor_role_id="researcher", target_id="target-local",
            contract_version="contract-v1", worker_id="EMP-PRIMARY", task_attempt_id="claim-9",
        )

        class ExactWorkerResolver:
            def resolve_actor_id(self, *, actor_role_id, scope):
                raise AssertionError("worker-bound events must not use role-only resolution")

            def resolve_actor_id_for_worker(self, *, worker_id, actor_role_id, scope):
                if (worker_id, actor_role_id, scope.business_id) != ("EMP-PRIMARY", "researcher", "BUSINESS-A"):
                    raise ValueError("worker scope mismatch")
                return worker_id

        relay = SQLiteModelUsageAuditOutboxRelay(
            self.db, InMemoryRegistryRepository(), ExactWorkerResolver(),
        )
        item = relay.pending()[0]
        self.assertEqual(item.worker_id, "EMP-PRIMARY")
        self.assertEqual(item.task_attempt_id, "claim-9")
        self.assertTrue(relay.relay_one(item.outbox_id))
        event = relay.repository.audit_events[0]
        self.assertEqual(event.actor_id, "EMP-PRIMARY")
        self.assertIn("worker_id=EMP-PRIMARY", event.reason)
        self.assertIn("task_attempt_id=claim-9", event.reason)

    def test_foundation_append_then_transport_error_is_confirmed_without_duplicate(self):
        self.reserve()
        repo = AppendThenRaiseRepository()
        relay = SQLiteModelUsageAuditOutboxRelay(self.db, repo, ActorResolver())
        item = relay.pending()[0]
        self.assertTrue(relay.relay_one(item.outbox_id))
        self.assertEqual(len(repo.audit_events), 1)
        self.assertEqual(repo.audit_events[0].action, "tia.model_usage.reservation_created")
        self.assertEqual(repo.audit_events[0].scope_key, "business:BUSINESS-A")
        self.assertEqual(relay.pending(), ())
        self.assertFalse(relay.relay_one(item.outbox_id))
        self.assertEqual(len(repo.audit_events), 1)

    def test_foundation_unavailable_leaves_outbox_pending(self):
        self.reserve()
        relay = SQLiteModelUsageAuditOutboxRelay(self.db, FailingRepository(), ActorResolver())
        with self.assertRaises(RuntimeError):
            relay.relay_pending()
        self.assertEqual(len(relay.pending()), 1)

    def test_incomplete_foundation_read_does_not_acknowledge_existing_event(self):
        self.reserve()
        foundation = InMemoryRegistryRepository()
        initial_relay = SQLiteModelUsageAuditOutboxRelay(
            self.db, foundation, ActorResolver(),
        )
        item = initial_relay.pending()[0]

        # Seed the committed Foundation event, then model a lost source ack.
        self.assertTrue(initial_relay.relay_one(item.outbox_id))
        self.db.execute(
            """UPDATE tia_model_usage_audit_outbox
               SET delivery_state='PENDING', delivered_at=NULL, foundation_event_id=NULL
               WHERE outbox_id=?""",
            (item.outbox_id,),
        )
        self.db.commit()

        class IncompleteReadRepository:
            def __init__(self, wrapped):
                self.wrapped = wrapped
                self.append_calls = 0

            def append_audit(self, event):
                self.append_calls += 1
                self.wrapped.append_audit(event)

            def list_audit_events(self, **filters):
                # Simulate a stale/incomplete read model that cannot see the
                # already committed event. Absence is not delivery proof.
                return ()

        incomplete = IncompleteReadRepository(foundation)
        retry_relay = SQLiteModelUsageAuditOutboxRelay(
            self.db, incomplete, ActorResolver(),
        )

        # The append adapter detects the duplicate deterministic ID. The relay
        # must propagate the unresolved outcome and leave the source pending.
        with self.assertRaisesRegex(DuplicateRecordError, "Audit event already exists"):
            retry_relay.relay_one(item.outbox_id)

        self.assertEqual(incomplete.append_calls, 1)
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(len(retry_relay.pending()), 1)
        state = self.db.execute(
            "SELECT delivery_state FROM tia_model_usage_audit_outbox WHERE outbox_id=?",
            (item.outbox_id,),
        ).fetchone()[0]
        self.assertEqual(state, "PENDING")

    def test_ambiguous_duplicate_foundation_read_is_not_acknowledged(self):
        self.reserve()
        foundation = InMemoryRegistryRepository()
        initial_relay = SQLiteModelUsageAuditOutboxRelay(
            self.db, foundation, ActorResolver(),
        )
        item = initial_relay.pending()[0]

        # First delivery commits the event. Re-open the source row as PENDING
        # to model a lost acknowledgement, then make the read adapter return
        # duplicate rows for the same immutable event ID.
        self.assertTrue(initial_relay.relay_one(item.outbox_id))
        self.db.execute(
            """UPDATE tia_model_usage_audit_outbox
               SET delivery_state='PENDING', delivered_at=NULL, foundation_event_id=NULL
               WHERE outbox_id=?""",
            (item.outbox_id,),
        )
        self.db.commit()

        class DuplicateReadRepository:
            def __init__(self, wrapped):
                self.wrapped = wrapped
                self.append_calls = 0

            def append_audit(self, event):
                self.append_calls += 1
                self.wrapped.append_audit(event)

            def list_audit_events(self, **filters):
                events = self.wrapped.list_audit_events(**filters)
                return events + events if events else events

        ambiguous = DuplicateReadRepository(foundation)
        retry_relay = SQLiteModelUsageAuditOutboxRelay(
            self.db, ambiguous, ActorResolver(),
        )

        with self.assertRaisesRegex(
            ModelUsageAuditRelayError, "different immutable content",
        ):
            retry_relay.relay_one(item.outbox_id)

        self.assertEqual(ambiguous.append_calls, 0)
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(len(retry_relay.pending()), 1)
        state = self.db.execute(
            "SELECT delivery_state FROM tia_model_usage_audit_outbox WHERE outbox_id=?",
            (item.outbox_id,),
        ).fetchone()[0]
        self.assertEqual(state, "PENDING")

    def test_conflicting_existing_foundation_event_id_is_not_acknowledged(self):
        self.reserve()
        repository = InMemoryRegistryRepository()
        relay = SQLiteModelUsageAuditOutboxRelay(self.db, repository, ActorResolver())
        item = relay.pending()[0]

        # Model-usage must reject a deterministic event ID whose immutable
        # content differs, rather than treating ID equality as delivery proof.
        repository.append_audit(AuditEvent(
            event_id=item.outbox_id,
            actor_id="workload-actor-1",
            action=f"tia.model_usage.{item.event_type}",
            resource_type="tia_model_usage",
            resource_id=item.reservation_id,
            scope_key=f"business:{item.business_id}",
            outcome="CONFLICTING_OUTCOME",
            reason=relay._reason(item),
            occurred_at=item.event_time.isoformat(),
            correlation_id=item.correlation_id,
        ))

        with self.assertRaisesRegex(
            ModelUsageAuditRelayError, "different immutable content",
        ):
            relay.relay_one(item.outbox_id)

        self.assertEqual(len(repository.audit_events), 1)
        self.assertEqual(len(relay.pending()), 1)
        state = self.db.execute(
            "SELECT delivery_state FROM tia_model_usage_audit_outbox WHERE outbox_id=?",
            (item.outbox_id,),
        ).fetchone()[0]
        self.assertEqual(state, "PENDING")

    def test_ack_failure_replays_by_confirming_existing_foundation_event(self):
        self.reserve()
        repo = InMemoryRegistryRepository()
        relay = SQLiteModelUsageAuditOutboxRelay(self.db, repo, ActorResolver())
        item = relay.pending()[0]
        self.db.execute("""
            CREATE TRIGGER reject_model_usage_ack
            BEFORE UPDATE OF delivery_state ON tia_model_usage_audit_outbox
            BEGIN SELECT RAISE(ABORT, 'ack unavailable'); END
        """)
        with self.assertRaises(sqlite3.IntegrityError):
            relay.relay_one(item.outbox_id)
        self.assertEqual(len(repo.audit_events), 1)
        self.assertEqual(len(relay.pending()), 1)
        actor_id = self.db.execute(
            "SELECT foundation_actor_id FROM tia_model_usage_audit_outbox WHERE outbox_id=?",
            (item.outbox_id,),
        ).fetchone()[0]
        self.assertEqual(actor_id, "workload-actor-1")

        class RotatedActorResolver:
            def resolve_actor_id(self, *, actor_role_id, scope):
                raise AssertionError("persisted actor identity must be reused on replay")

        relay.actor_resolver = RotatedActorResolver()
        self.db.execute("DROP TRIGGER reject_model_usage_ack")
        self.assertTrue(relay.relay_one(item.outbox_id))
        self.assertEqual(len(repo.audit_events), 1)
        self.assertEqual(relay.pending(), ())

    def test_sqlite_foundation_append_is_committed_before_outbox_ack(self):
        self.reserve()
        foundation_db = sqlite3.connect(":memory:")
        try:
            repository = SQLiteRegistryRepository(connection=foundation_db)
            relay = SQLiteModelUsageAuditOutboxRelay(self.db, repository, ActorResolver())
            self.assertEqual(relay.relay_pending(), 1)
            self.assertFalse(foundation_db.in_transaction)
            events = repository.list_audit_events(
                resource_type="tia_model_usage", resource_id="reservation-A",
            )
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0].actor_id, "workload-actor-1")
            self.assertEqual(relay.pending(), ())
        finally:
            foundation_db.close()

    def test_sqlite_foundation_commit_cancellation_rolls_back_and_keeps_source_pending(self):
        class SimulatedCancellation(BaseException):
            pass

        class InterruptibleConnection(sqlite3.Connection):
            fail_commit = False

            def execute(self, sql, parameters=()):
                if self.fail_commit and sql.strip().upper() == "COMMIT":
                    raise SimulatedCancellation("cancel Foundation audit commit")
                return super().execute(sql, parameters)

            def commit(self):
                if self.fail_commit:
                    raise SimulatedCancellation("cancel Foundation audit commit")
                return super().commit()

        self.reserve()
        foundation_db = sqlite3.connect(":memory:", factory=InterruptibleConnection)
        try:
            repository = SQLiteRegistryRepository(connection=foundation_db)
            relay = SQLiteModelUsageAuditOutboxRelay(
                self.db, repository, ActorResolver(),
            )
            item = relay.pending()[0]
            foundation_db.fail_commit = True

            with self.assertRaises(SimulatedCancellation):
                relay.relay_one(item.outbox_id)

            self.assertFalse(foundation_db.in_transaction)
            self.assertEqual(1, len(relay.pending()))
            self.assertEqual((), repository.list_audit_events(
                resource_type="tia_model_usage", resource_id=item.reservation_id,
            ))

            foundation_db.fail_commit = False
            self.assertTrue(relay.relay_one(item.outbox_id))
            self.assertFalse(foundation_db.in_transaction)
            self.assertEqual((), relay.pending())
            events = repository.list_audit_events(
                resource_type="tia_model_usage", resource_id=item.reservation_id,
            )
            self.assertEqual(1, len(events))
            self.assertEqual(events[0].event_id, item.outbox_id)
        finally:
            foundation_db.close()

    def test_outbox_and_foundation_delivery_survive_database_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            usage_path = directory + "/model-usage.sqlite3"
            foundation_path = directory + "/foundation.sqlite3"
            usage_db = sqlite3.connect(usage_path, timeout=10)
            guard = SQLiteModelUsageGuard(usage_db)
            now = datetime.now(timezone.utc)
            guard.add_policy(ModelUsagePolicy(
                policy_id="POLICY-RESTART", group_id="GROUP-A", company_id="COMPANY-A",
                business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                window_start=now - timedelta(minutes=1), window_end=now + timedelta(hours=1),
                invocation_limit=3,
            ))
            reservation = guard.reserve(
                policy_id="POLICY-RESTART", group_id="GROUP-A", company_id="COMPANY-A",
                business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                target_tier="local", task_id="TASK-RESTART", correlation_id="corr-restart",
                idempotency_key="attempt-restart", reservation_id="reservation-restart",
                occurred_at=now, actor_role_id="researcher",
                target_id="target-local", contract_version="contract-v1",
            )
            usage_db.close()

            restarted_usage_db = sqlite3.connect(usage_path, timeout=10)
            restarted_guard = SQLiteModelUsageGuard(restarted_usage_db)
            foundation_db = sqlite3.connect(foundation_path, timeout=10)
            foundation_repository = SQLiteRegistryRepository(connection=foundation_db)
            relay = SQLiteModelUsageAuditOutboxRelay(
                restarted_usage_db, foundation_repository, ActorResolver(),
            )
            before = relay.snapshot()
            self.assertEqual(before.pending_count, 1)
            self.assertEqual(before.delivered_count, 0)
            self.assertIsNotNone(before.oldest_pending_at)
            outbox_id = relay.pending()[0].outbox_id
            self.assertEqual(relay.relay_pending(), 1)
            after = relay.snapshot()
            self.assertEqual(after.pending_count, 0)
            self.assertEqual(after.delivered_count, 1)
            foundation_db.close()
            restarted_usage_db.close()

            final_usage_db = sqlite3.connect(usage_path, timeout=10)
            SQLiteModelUsageGuard(final_usage_db)
            final_foundation_db = sqlite3.connect(foundation_path, timeout=10)
            final_repository = SQLiteRegistryRepository(connection=final_foundation_db)
            final_relay = SQLiteModelUsageAuditOutboxRelay(
                final_usage_db, final_repository, ActorResolver(),
            )
            self.assertEqual(final_relay.snapshot().pending_count, 0)
            self.assertEqual(final_relay.snapshot().delivered_count, 1)
            self.assertFalse(final_relay.relay_one(outbox_id))
            events = final_repository.list_audit_events(
                resource_type="tia_model_usage", resource_id=reservation.reservation_id,
            )
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0].event_id, outbox_id)
            final_foundation_db.close()
            final_usage_db.close()

    def test_bounded_relay_batch_continues_after_one_event_failure(self):
        first = self.guard.reserve(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier="local", task_id="TASK-BAD", correlation_id="corr-BAD",
            idempotency_key="attempt-BAD", reservation_id="reservation-BAD",
            occurred_at=self.now, actor_role_id="bad-role",
            target_id="target-local", contract_version="contract-v1",
        )
        second = self.guard.reserve(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier="local", task_id="TASK-GOOD", correlation_id="corr-GOOD",
            idempotency_key="attempt-GOOD", reservation_id="reservation-GOOD",
            occurred_at=self.now, actor_role_id="researcher",
            target_id="target-local", contract_version="contract-v1",
        )
        relay = SQLiteModelUsageAuditOutboxRelay(
            self.db, InMemoryRegistryRepository(), ActorResolver(),
        )
        batch = relay.relay_batch(limit=2)
        rows = relay.pending(limit=10)
        self.assertEqual(batch.attempted_count, 2)
        self.assertEqual(batch.delivered_count, 1)
        self.assertEqual(len(batch.failed_outbox_ids), 1)
        self.assertEqual(batch.pending_count, 1)
        self.assertIsNotNone(batch.oldest_pending_at)
        self.assertEqual(rows[0].reservation_id, first.reservation_id)
        self.assertEqual(batch.failed_outbox_ids[0], rows[0].outbox_id)
        self.assertEqual(
            self.db.execute(
                "SELECT delivery_state FROM tia_model_usage_audit_outbox WHERE reservation_id=?",
                (second.reservation_id,),
            ).fetchone()[0],
            "DELIVERED",
        )

    def test_bounded_relay_batch_respects_limit_and_returns_payload_free_health(self):
        for index in range(3):
            self.guard.reserve(
                policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
                business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                target_tier="local", task_id=f"TASK-{index}", correlation_id=f"corr-{index}",
                idempotency_key=f"attempt-{index}", reservation_id=f"reservation-{index}",
                occurred_at=self.now, actor_role_id="researcher",
                target_id="target-local", contract_version="contract-v1",
            )
        relay = SQLiteModelUsageAuditOutboxRelay(
            self.db, InMemoryRegistryRepository(), ActorResolver(),
        )
        result = relay.relay_batch(limit=2)
        self.assertEqual(result.attempted_count, 2)
        self.assertEqual(result.delivered_count, 2)
        self.assertEqual(result.failed_outbox_ids, ())
        self.assertEqual(result.pending_count, 1)
        self.assertIsNotNone(result.oldest_pending_at)
        self.assertFalse(hasattr(result, "error"))
        with self.assertRaises(ValueError):
            relay.relay_batch(limit=1001)

    def test_actor_identity_must_resolve_for_exact_role_and_business_scope(self):
        self.reserve()

        class DenyingResolver:
            def resolve_actor_id(self, *, actor_role_id, scope):
                return ""

        relay = SQLiteModelUsageAuditOutboxRelay(
            self.db, InMemoryRegistryRepository(), DenyingResolver(),
        )
        with self.assertRaises(ModelUsageAuditRelayError):
            relay.relay_pending()
        self.assertEqual(len(relay.pending()), 1)


    def test_sqlite_foundation_commit_then_lost_response_is_confirmed_before_ack(self):
        self.reserve()
        with tempfile.TemporaryDirectory() as directory:
            foundation_path = directory + "/foundation.sqlite3"
            foundation_db = sqlite3.connect(foundation_path)
            base_repository = SQLiteRegistryRepository(connection=foundation_db)

            class CommitThenRaiseRepository:
                def __init__(self, wrapped):
                    self.wrapped = wrapped
                    self.connection = wrapped.connection
                    self.raised = False

                def append_audit(self, event):
                    self.wrapped.append_audit(event)
                    self.connection.commit()
                    if not self.raised:
                        self.raised = True
                        raise RuntimeError("simulated lost response after durable commit")

                def list_audit_events(self, **filters):
                    return self.wrapped.list_audit_events(**filters)

            uncertain_repository = CommitThenRaiseRepository(base_repository)
            relay = SQLiteModelUsageAuditOutboxRelay(
                self.db, uncertain_repository, ActorResolver(),
            )
            item = relay.pending()[0]

            # The Foundation write is durable, but its success response is lost.
            # Relay must confirm exact immutable content before acknowledging
            # the source outbox, rather than appending a second event.
            self.assertTrue(relay.relay_one(item.outbox_id))
            self.assertFalse(foundation_db.in_transaction)
            self.assertEqual(relay.pending(), ())
            events = base_repository.list_audit_events(
                resource_type="tia_model_usage", resource_id=item.reservation_id,
            )
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0].event_id, item.outbox_id)
            self.assertEqual(events[0].actor_id, "workload-actor-1")

            foundation_db.close()
            reopened_foundation_db = sqlite3.connect(foundation_path)
            try:
                reopened_repository = SQLiteRegistryRepository(
                    connection=reopened_foundation_db,
                )
                persisted = reopened_repository.list_audit_events(
                    resource_type="tia_model_usage", resource_id=item.reservation_id,
                )
                self.assertEqual(len(persisted), 1)
                self.assertEqual(persisted[0].event_id, item.outbox_id)
                self.assertFalse(relay.relay_one(item.outbox_id))
                self.assertEqual(len(persisted), 1)
            finally:
                reopened_foundation_db.close()


    def test_ack_rejects_caller_transaction_without_rolling_it_back_or_losing_event(self):
        self.reserve()
        foundation = InMemoryRegistryRepository()
        source_db = self.db

        class BeginCallerTransactionAfterAppend:
            def __init__(self, wrapped):
                self.wrapped = wrapped
                self.started = False

            def append_audit(self, event):
                self.wrapped.append_audit(event)
                if not self.started:
                    self.started = True
                    source_db.execute("BEGIN IMMEDIATE")

            def list_audit_events(self, **filters):
                return self.wrapped.list_audit_events(**filters)

        repository = BeginCallerTransactionAfterAppend(foundation)
        relay = SQLiteModelUsageAuditOutboxRelay(
            source_db, repository, ActorResolver(),
        )
        item = relay.pending()[0]

        # The Foundation event is appended first. A caller-owned source
        # transaction then appears before acknowledgement; the relay must
        # reject its own BEGIN without rolling back that caller transaction.
        with self.assertRaises(sqlite3.OperationalError):
            relay.relay_one(item.outbox_id)

        self.assertTrue(source_db.in_transaction)
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(len(relay.pending()), 1)
        source_db.rollback()
        self.assertFalse(source_db.in_transaction)

        # Retry confirms the exact immutable Foundation event and only then
        # acknowledges the source outbox; it must not append a duplicate.
        self.assertTrue(relay.relay_one(item.outbox_id))
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(relay.pending(), ())
        self.assertFalse(source_db.in_transaction)



    def test_foundation_read_exception_fails_closed_before_append(self):
        self.reserve()
        foundation = InMemoryRegistryRepository()

        class ReadFailureRepository:
            def __init__(self, wrapped):
                self.wrapped = wrapped
                self.append_calls = 0
                self.read_calls = 0

            def append_audit(self, event):
                self.append_calls += 1
                self.wrapped.append_audit(event)

            def list_audit_events(self, **filters):
                self.read_calls += 1
                raise RuntimeError("Foundation audit read unavailable")

        repository = ReadFailureRepository(foundation)
        relay = SQLiteModelUsageAuditOutboxRelay(
            self.db, repository, ActorResolver(),
        )
        item = relay.pending()[0]

        # The initial idempotency preflight read is part of the safety gate.
        # If Foundation cannot answer it, the relay must neither append nor ack.
        with self.assertRaisesRegex(RuntimeError, "Foundation audit read unavailable"):
            relay.relay_one(item.outbox_id)

        self.assertEqual(repository.read_calls, 1)
        self.assertEqual(repository.append_calls, 0)
        self.assertEqual(foundation.audit_events, [])
        self.assertEqual(len(relay.pending()), 1)
        self.assertEqual(relay.snapshot().pending_count, 1)


    def test_commit_then_lost_response_and_verification_read_failure_stays_pending_until_retry(self):
        self.reserve()
        with tempfile.TemporaryDirectory() as directory:
            foundation_path = directory + "/foundation.sqlite3"
            foundation_db = sqlite3.connect(foundation_path)
            base_repository = SQLiteRegistryRepository(connection=foundation_db)

            class CommitThenRaiseAndFailVerificationRead:
                def __init__(self, wrapped):
                    self.wrapped = wrapped
                    self.connection = wrapped.connection
                    self.append_calls = 0
                    self.read_calls = 0

                def append_audit(self, event):
                    self.append_calls += 1
                    self.wrapped.append_audit(event)
                    # Simulate the Foundation commit succeeding while its
                    # acknowledgement is lost to the caller.
                    self.connection.commit()
                    raise RuntimeError("simulated lost response after Foundation commit")

                def list_audit_events(self, **filters):
                    self.read_calls += 1
                    if self.read_calls == 2:
                        # The preflight found no event; the post-append
                        # confirmation read is unavailable/ambiguous.
                        raise RuntimeError("Foundation confirmation read unavailable")
                    return self.wrapped.list_audit_events(**filters)

            repository = CommitThenRaiseAndFailVerificationRead(base_repository)
            relay = SQLiteModelUsageAuditOutboxRelay(
                self.db, repository, ActorResolver(),
            )
            item = relay.pending()[0]

            with self.assertRaisesRegex(RuntimeError, "Foundation confirmation read unavailable"):
                relay.relay_one(item.outbox_id)

            # The Foundation event committed, but the failed verification
            # read means the source outbox must not be acknowledged.
            self.assertEqual(repository.read_calls, 2)
            self.assertEqual(repository.append_calls, 1)
            self.assertTrue(relay.pending())
            self.assertEqual(relay.pending()[0].outbox_id, item.outbox_id)
            self.assertEqual(relay.snapshot().pending_count, 1)
            self.assertEqual(relay.snapshot().delivered_count, 0)

            # On retry, the exact committed event is confirmed. No second
            # append is allowed, and only then may the source row be acked.
            self.assertTrue(relay.relay_one(item.outbox_id))
            self.assertEqual(repository.append_calls, 1)
            self.assertEqual(repository.read_calls, 3)
            self.assertEqual(relay.pending(), ())
            self.assertEqual(relay.snapshot().pending_count, 0)
            self.assertEqual(relay.snapshot().delivered_count, 1)

            persisted = base_repository.list_audit_events(
                resource_type="tia_model_usage", resource_id=item.reservation_id,
            )
            self.assertEqual(len(persisted), 1)
            self.assertEqual(persisted[0].event_id, item.outbox_id)
            self.assertEqual(persisted[0].actor_id, "workload-actor-1")
            foundation_db.close()



    def test_source_ack_commit_then_lost_response_is_confirmed_on_retry(self):
        class CommitThenRaiseConnection(sqlite3.Connection):
            commit_calls = 0
            raise_after_commit_call = None

            def commit(self):
                super().commit()
                self.commit_calls += 1
                if self.commit_calls == self.raise_after_commit_call:
                    raise RuntimeError("simulated lost source acknowledgement after commit")

        source_db = sqlite3.connect(":memory:", factory=CommitThenRaiseConnection)
        try:
            guard = SQLiteModelUsageGuard(source_db)
            guard.add_policy(ModelUsagePolicy(
                policy_id="POLICY-ACK-UNKNOWN", group_id="GROUP-A", company_id="COMPANY-A",
                business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                window_start=self.now - timedelta(minutes=1),
                window_end=self.now + timedelta(hours=1), invocation_limit=3,
            ))
            reservation = guard.reserve(
                policy_id="POLICY-ACK-UNKNOWN", group_id="GROUP-A", company_id="COMPANY-A",
                business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                target_tier="local", task_id="TASK-ACK-UNKNOWN", correlation_id="corr-ACK-UNKNOWN",
                idempotency_key="attempt-ACK-UNKNOWN", reservation_id="reservation-ACK-UNKNOWN",
                occurred_at=self.now, actor_role_id="researcher",
                target_id="target-local", contract_version="contract-v1",
            )
            # The first relay commit freezes the resolved actor; the second
            # commits the DELIVERED acknowledgement and then loses its response.
            source_db.commit_calls = 0
            source_db.raise_after_commit_call = 2

            foundation = InMemoryRegistryRepository()
            relay = SQLiteModelUsageAuditOutboxRelay(
                source_db, foundation, ActorResolver(),
            )
            item = relay.pending()[0]

            with self.assertRaisesRegex(RuntimeError, "lost source acknowledgement after commit"):
                relay.relay_one(item.outbox_id)

            # The method reports an unknown outcome, but SQLite committed the
            # acknowledgement. The source row is delivered, not pending.
            self.assertFalse(source_db.in_transaction)
            self.assertEqual(relay.pending(), ())
            self.assertEqual(relay.snapshot().pending_count, 0)
            self.assertEqual(relay.snapshot().delivered_count, 1)
            self.assertEqual(len(foundation.audit_events), 1)
            self.assertEqual(foundation.audit_events[0].event_id, item.outbox_id)

            # A retry observes DELIVERED and returns without a second append.
            self.assertFalse(relay.relay_one(item.outbox_id))
            self.assertEqual(len(foundation.audit_events), 1)
            state = source_db.execute(
                "SELECT delivery_state,foundation_event_id FROM tia_model_usage_audit_outbox WHERE outbox_id=?",
                (item.outbox_id,),
            ).fetchone()
            self.assertEqual(state["delivery_state"], "DELIVERED")
            self.assertEqual(state["foundation_event_id"], item.outbox_id)
            self.assertEqual(reservation.reservation_id, item.reservation_id)
        finally:
            source_db.close()



    def test_source_ack_commit_failure_rolls_back_and_retry_confirms_foundation_event(self):
        class InterruptibleConnection(sqlite3.Connection):
            commit_calls = 0
            fail_before_commit_call = None

            def commit(self):
                self.commit_calls += 1
                if self.commit_calls == self.fail_before_commit_call:
                    raise RuntimeError("simulated source acknowledgement commit failure")
                return super().commit()

        source_db = sqlite3.connect(":memory:", factory=InterruptibleConnection)
        try:
            guard = SQLiteModelUsageGuard(source_db)
            guard.add_policy(ModelUsagePolicy(
                policy_id="POLICY-ACK-ROLLBACK", group_id="GROUP-A", company_id="COMPANY-A",
                business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                window_start=self.now - timedelta(minutes=1),
                window_end=self.now + timedelta(hours=1), invocation_limit=3,
            ))
            guard.reserve(
                policy_id="POLICY-ACK-ROLLBACK", group_id="GROUP-A", company_id="COMPANY-A",
                business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                target_tier="local", task_id="TASK-ACK-ROLLBACK", correlation_id="corr-ACK-ROLLBACK",
                idempotency_key="attempt-ACK-ROLLBACK", reservation_id="reservation-ACK-ROLLBACK",
                occurred_at=self.now, actor_role_id="researcher",
                target_id="target-local", contract_version="contract-v1",
            )
            source_db.commit_calls = 0
            # Actor identity persistence commits first; the source outbox
            # acknowledgement's commit is then interrupted before durability.
            source_db.fail_before_commit_call = 2

            foundation = InMemoryRegistryRepository()
            relay = SQLiteModelUsageAuditOutboxRelay(
                source_db, foundation, ActorResolver(),
            )
            item = relay.pending()[0]

            with self.assertRaisesRegex(RuntimeError, "source acknowledgement commit failure"):
                relay.relay_one(item.outbox_id)

            self.assertFalse(source_db.in_transaction)
            self.assertEqual(len(foundation.audit_events), 1)
            self.assertEqual(relay.pending()[0].outbox_id, item.outbox_id)
            self.assertEqual(relay.snapshot().pending_count, 1)
            self.assertEqual(relay.snapshot().delivered_count, 0)
            state = source_db.execute(
                "SELECT delivery_state,foundation_event_id FROM tia_model_usage_audit_outbox WHERE outbox_id=?",
                (item.outbox_id,),
            ).fetchone()
            self.assertEqual(state["delivery_state"], "PENDING")
            self.assertIsNone(state["foundation_event_id"])

            # Retry must confirm the existing Foundation event, not append it
            # again, before committing the source acknowledgement.
            source_db.fail_before_commit_call = None
            self.assertTrue(relay.relay_one(item.outbox_id))
            self.assertEqual(len(foundation.audit_events), 1)
            self.assertEqual(relay.pending(), ())
            self.assertEqual(relay.snapshot().delivered_count, 1)
            self.assertEqual(foundation.audit_events[0].event_id, item.outbox_id)
        finally:
            source_db.close()


    def test_relay_batch_isolates_failures_and_retries_only_pending_rows(self):
        reservations = []
        for index in range(3):
            reservations.append(self.guard.reserve(
                policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
                business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                target_tier="local", task_id=f"TASK-BATCH-{index}",
                correlation_id=f"corr-BATCH-{index}", idempotency_key=f"attempt-BATCH-{index}",
                reservation_id=f"reservation-BATCH-{index}",
                occurred_at=self.now + timedelta(seconds=index), actor_role_id="researcher",
                target_id="target-local", contract_version="contract-v1",
            ))

        failed_id = self.db.execute(
            "SELECT outbox_id FROM tia_model_usage_audit_outbox WHERE reservation_id=?",
            ("reservation-BATCH-0",),
        ).fetchone()[0]

        class FailOneAppendOnceRepository(InMemoryRegistryRepository):
            def __init__(self):
                super().__init__()
                self.failed_once = False
                self.append_attempts = []

            def append_audit(self, event):
                self.append_attempts.append(event.event_id)
                if event.event_id == failed_id and not self.failed_once:
                    self.failed_once = True
                    raise RuntimeError("simulated per-event Foundation outage")
                return super().append_audit(event)

        repository = FailOneAppendOnceRepository()
        relay = SQLiteModelUsageAuditOutboxRelay(self.db, repository, ActorResolver())

        result = relay.relay_batch(limit=3)

        self.assertEqual(result.attempted_count, 3)
        self.assertEqual(result.delivered_count, 2)
        self.assertEqual(result.failed_outbox_ids, (failed_id,))
        self.assertEqual(result.pending_count, 1)
        self.assertEqual(len(repository.audit_events), 2)
        self.assertEqual(set(repository.append_attempts), {
            failed_id,
            self.db.execute(
                "SELECT outbox_id FROM tia_model_usage_audit_outbox WHERE reservation_id=?",
                ("reservation-BATCH-1",),
            ).fetchone()[0],
            self.db.execute(
                "SELECT outbox_id FROM tia_model_usage_audit_outbox WHERE reservation_id=?",
                ("reservation-BATCH-2",),
            ).fetchone()[0],
        })

        states = self.db.execute(
            "SELECT reservation_id,delivery_state FROM tia_model_usage_audit_outbox ORDER BY event_time"
        ).fetchall()
        self.assertEqual(
            [(row["reservation_id"], row["delivery_state"]) for row in states],
            [
                ("reservation-BATCH-0", "PENDING"),
                ("reservation-BATCH-1", "DELIVERED"),
                ("reservation-BATCH-2", "DELIVERED"),
            ],
        )

        retry = relay.relay_batch(limit=3)

        self.assertEqual(retry.attempted_count, 1)
        self.assertEqual(retry.delivered_count, 1)
        self.assertEqual(retry.failed_outbox_ids, ())
        self.assertEqual(retry.pending_count, 0)
        self.assertEqual(len(repository.audit_events), 3)
        self.assertEqual(len({event.event_id for event in repository.audit_events}), 3)
        self.assertEqual(repository.append_attempts.count(failed_id), 2)
        self.assertEqual(relay.snapshot().pending_count, 0)
        self.assertEqual(relay.snapshot().delivered_count, 3)


if __name__ == "__main__":
    unittest.main()
