"""Disposable PostgreSQL conformance for the provider-neutral TIA task store."""
import asyncio
import os
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from contextlib import contextmanager
from pathlib import Path
import unittest

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.models import Scope
from tia.agents.contracts import AgentTaskEnvelope, AgentTaskResult, AgentTaskStatus
from tia.agents.task_store import AgentTaskConflict, AgentTaskLeaseError, StoredTaskState
from tia.agents.postgres_task_store import PostgreSQLAgentTaskStore
from tia.agents.worker import TIAAgentTaskWorker
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from dataclasses import replace


DSN = os.environ.get("TIA_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLAgentTaskStoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DSN)
        for name in ("tia_agent_claim_supervisors", "tia_agent_claim_intents", "tia_agent_task_attempt_events", "tia_agent_tasks"):
            with cls.connection.cursor() as cur:
                cur.execute(f"DROP TABLE IF EXISTS {name} CASCADE")
        with cls.connection.cursor() as cur:
            cur.execute(Path("db/migrations/tia/0013_create_tia_agent_tasks.sql").read_text())
            cur.execute(Path("db/migrations/tia/0017_create_tia_agent_claim_intents.sql").read_text())
            cur.execute(Path("db/migrations/tia/0018_create_tia_agent_claim_supervisors.sql").read_text())
            cur.execute("""CREATE TABLE group_agent_task_reservations (
                task_id TEXT PRIMARY KEY, employee_id TEXT NOT NULL, group_id TEXT NOT NULL,
                status TEXT NOT NULL, updated_at TEXT NOT NULL
            )""")
        cls.connection.commit()
        cls.store = PostgreSQLAgentTaskStore(cls.connection, lease_seconds=20, max_attempts=2)
        cls.now = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
        cls.task = AgentTaskEnvelope(
            task_id="PG-TASK-1", role_id="tia.agent.discovery",
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-1"),
            correlation_id="pg-corr-1", request_id="PG-REQ-1",
            input_contract="DiscoveryProfile", input_payload={"product": "fish oil"},
            expected_output_contract="SourcedCandidateSet", idempotency_key="pg-discover-1",
            created_at=cls.now, deadline_at=cls.now + timedelta(minutes=5),
            requested_capabilities=("approved_source.search",),
        )

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_agent_claim_supervisors CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_agent_claim_intents CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_agent_task_attempt_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_agent_tasks CASCADE")
            cur.execute("DROP TABLE IF EXISTS group_agent_task_reservations CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_agent_attempt_event_mutation()")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("TRUNCATE group_agent_task_reservations,tia_agent_claim_supervisors,tia_agent_claim_intents,tia_agent_task_attempt_events,tia_agent_tasks CASCADE")
        self.connection.commit()
        self.store.configure_workforce_candidate_resolution(None, required=False)

    def _result(self, task=None):
        task = task or self.task
        return AgentTaskResult(
            task_id=task.task_id, role_id=task.role_id, scope=task.scope,
            correlation_id=task.correlation_id, status=AgentTaskStatus.SUCCEEDED,
            output_contract=task.expected_output_contract, output_payload={"candidates": []},
            evidence_ids=("EVID-1",), warnings=(), started_at=self.now,
            finished_at=self.now + timedelta(seconds=1), usage_metadata={"input_tokens": 4},
        )

    def test_worker_supervisor_claim_intent_acknowledges_before_postgres_execution(self):
        self.now = datetime.now(timezone.utc)
        task = replace(
            self.task,
            task_id="PG-WORKER-SUPERVISOR-TASK",
            idempotency_key="pg-worker-supervisor-task",
            created_at=self.now,
            deadline_at=self.now + timedelta(minutes=5),
        )
        policy = AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id="EMP-SUPERVISOR",
            allowed_alternate_worker_ids=(),
            allowed_role_ids=(task.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        task = replace(task, execution_policy=policy)

        class CapabilityPort:
            def __init__(inner_self, connection):
                inner_self.connection = connection

            def reserve_task_slot(inner_self, *, employee_id, task_id, scope, updated_at):
                inner_self.connection.execute(
                    """INSERT INTO group_agent_task_reservations
                       (task_id,employee_id,group_id,status,updated_at)
                       VALUES (%s,%s,%s,'reserved',%s)
                       ON CONFLICT(task_id) DO UPDATE SET employee_id=EXCLUDED.employee_id,
                         group_id=EXCLUDED.group_id,status='reserved',updated_at=EXCLUDED.updated_at""",
                    (task_id, employee_id, scope.group_id, updated_at),
                )
                return True

            def release_task_slot(inner_self, task_id, *, updated_at):
                inner_self.connection.execute(
                    """UPDATE group_agent_task_reservations SET status='released',updated_at=%s
                       WHERE task_id=%s AND status='reserved'""",
                    (updated_at, task_id),
                )

        class Resolver:
            def __init__(inner_self, connection):
                inner_self.profile_repository = CapabilityPort(connection)
                inner_self.foundation_workforce_port = SimpleNamespace(connection=connection)

            def resolve(inner_self, requested_task, *, policy):
                return SimpleNamespace(
                    eligible_candidates=(SimpleNamespace(worker_id=policy.primary_worker_id),),
                    rejected_candidates=(),
                )

        self.store.configure_workforce_candidate_resolution(Resolver(self.connection), required=True)
        self.store.enqueue(task, now=self.now)

        class Authorizer:
            async def authorize(self, requested_task, role):
                raise AssertionError("policy-bound tasks require worker-specific authorization")

            async def authorize_for_worker(inner_self, requested_task, role, worker_id):
                if worker_id != "EMP-SUPERVISOR":
                    raise AssertionError("worker authorization must use the exact assigned employee")
                return frozenset(requested_task.requested_capabilities)

        class Executor:
            async def run(inner_self, context):
                # The worker must durably acknowledge the exact claim receipt
                # before it enters task execution.
                with psycopg.connect(DSN) as observer:
                    intent = observer.execute(
                        """SELECT i.state,i.task_id,i.claim_token,s.current_claim_intent_id,i.worker_id
                           FROM tia_agent_claim_intents i
                           JOIN tia_agent_claim_supervisors s
                             ON s.current_claim_intent_id=i.claim_intent_id
                           WHERE s.supervisor_id=%s""",
                        ("supervisor-postgres-worker-integration",),
                    ).fetchone()
                self.assertIsNotNone(intent)
                self.assertEqual(intent[0], "ACKNOWLEDGED")
                self.assertEqual(intent[1], task.task_id)
                self.assertIsNone(intent[2])
                self.assertTrue(intent[3])
                self.assertEqual(intent[4], "EMP-SUPERVISOR")
                self.assertEqual(context.worker_id, "EMP-SUPERVISOR")
                self.assertTrue(context.attempt_id)
                self.assertTrue(context.lease_validator.is_attempt_current(
                    task.task_id, context.worker_id, context.attempt_id,
                    context.fencing_generation,
                ))
                started = datetime.now(timezone.utc)
                return AgentTaskResult(
                    task_id=context.task.task_id,
                    role_id=context.task.role_id,
                    scope=context.task.scope,
                    correlation_id=context.task.correlation_id,
                    status=AgentTaskStatus.SUCCEEDED,
                    output_contract=context.task.expected_output_contract,
                    output_payload={"candidates": []},
                    evidence_ids=(), warnings=(),
                    started_at=started,
                    finished_at=started + timedelta(milliseconds=1),
                )

        worker = TIAAgentTaskWorker(
            self.store, authorizer=Authorizer(), executor=Executor(),
            clock=lambda: self.now + timedelta(seconds=1),
        )
        result = asyncio.run(worker.run_once(
            worker_id="EMP-SUPERVISOR",
            supervisor_id="supervisor-postgres-worker-integration",
            now=self.now,
        ))

        self.assertEqual(result.claimed, 1)
        self.assertEqual(
            result.succeeded + result.completed_other, 1,
            msg=f"worker result={result!r}; stored task={self.store.get(task.task_id)!r}",
        )
        self.assertEqual(result.needs_review, 0)
        self.assertEqual(self.store.get(task.task_id).state, StoredTaskState.SUCCEEDED)
        events = self.store.list_attempt_events(task.task_id)
        self.assertEqual([event.event_type for event in events], ["claimed", "completed"])
        intent = self.connection.execute(
            """SELECT i.state,i.task_id,i.claim_token,s.current_claim_intent_id
               FROM tia_agent_claim_intents i
               JOIN tia_agent_claim_supervisors s
                 ON s.current_claim_intent_id=i.claim_intent_id
               WHERE s.supervisor_id=%s""",
            ("supervisor-postgres-worker-integration",),
        ).fetchone()
        self.assertEqual(intent[0], "ACKNOWLEDGED")
        self.assertEqual(intent[1], task.task_id)
        self.assertIsNone(intent[2])

    def test_standalone_reads_close_transactions_and_join_caller_unit_of_work(self):
        self.store.enqueue(self.task, now=self.now)
        stored = self.store.get(self.task.task_id)
        self.assertIsNotNone(stored)
        self.assertEqual(self.connection.info.transaction_status.name, "IDLE")

        leases = self.store.claim(now=self.now)
        self.assertEqual(len(leases), 1)
        events = self.store.list_attempt_events(self.task.task_id)
        self.assertTrue(events)
        self.assertEqual(self.connection.info.transaction_status.name, "IDLE")

        with self.connection.transaction():
            self.assertIsNotNone(self.store.get(self.task.task_id))
            self.assertEqual(self.connection.info.transaction_status.name, "INTRANS")
            self.assertTrue(self.store.list_attempt_events(self.task.task_id))
            self.assertEqual(self.connection.info.transaction_status.name, "INTRANS")
        self.assertEqual(self.connection.info.transaction_status.name, "IDLE")

    def test_enqueue_idempotency_and_conflict(self):
        self.assertTrue(self.store.enqueue(self.task, now=self.now))
        self.assertFalse(self.store.enqueue(self.task, now=self.now))
        changed = replace(self.task, task_id="PG-TASK-2", input_payload={"product": "other"})
        with self.assertRaises(AgentTaskConflict):
            self.store.enqueue(changed, now=self.now)

    def test_claim_complete_and_append_only_attempt_history(self):
        self.store.enqueue(self.task, now=self.now)
        lease = self.store.claim(now=self.now)[0]
        self.assertEqual(lease.fencing_generation, 1)
        self.assertTrue(self.store.is_lease_current(self.task.task_id, 1, now=self.now))
        self.store.complete(self.task.task_id, lease.claim_token, self._result(),
                            now=self.now + timedelta(seconds=2), fencing_generation=1)
        stored = self.store.get(self.task.task_id)
        self.assertEqual(stored.state, StoredTaskState.SUCCEEDED)
        self.assertEqual(stored.result.usage_metadata["input_tokens"], 4)
        events = self.store.list_attempt_events(self.task.task_id)
        self.assertEqual([event.event_type for event in events], ["claimed", "completed"])
        with self.assertRaises(psycopg.errors.RaiseException):
            with self.connection.cursor() as cur:
                cur.execute(
                    "UPDATE tia_agent_task_attempt_events SET event_type='rewritten' WHERE event_id=%s",
                    (events[0].event_id,),
                )
            self.connection.commit()
        self.connection.rollback()

    def test_retry_increments_fence_and_rejects_stale_claim(self):
        self.store.enqueue(self.task, now=self.now)
        first = self.store.claim(now=self.now)[0]
        state = self.store.retry(self.task.task_id, first.claim_token,
                                 error_code="SAFE_PRE_ENTRY_RETRY",
                                 now=self.now + timedelta(seconds=1),
                                 fencing_generation=first.fencing_generation)
        self.assertEqual(state, StoredTaskState.PENDING)
        second = self.store.claim(now=self.now + timedelta(seconds=2))[0]
        self.assertEqual(second.fencing_generation, 2)
        self.assertFalse(self.store.is_lease_current(self.task.task_id, 1, now=self.now + timedelta(seconds=2)))
        with self.assertRaises(AgentTaskLeaseError):
            self.store.renew(self.task.task_id, second.claim_token,
                             now=self.now + timedelta(seconds=3), fencing_generation=1)

    def test_claim_commit_ack_loss_preserves_unknown_lease_without_replay(self):
        self.store.enqueue(self.task, now=self.now)

        class LostAckConnection:
            def __init__(self, connection):
                self._connection = connection
                self.info = connection.info

            def cursor(self, *args, **kwargs):
                return self._connection.cursor(*args, **kwargs)

            @contextmanager
            def transaction(self):
                with self._connection.transaction():
                    yield
                raise psycopg.OperationalError(
                    "simulated lost task-claim COMMIT acknowledgement"
                )

        proxy = LostAckConnection(self.connection)
        uncertain_store = PostgreSQLAgentTaskStore(
            proxy, lease_seconds=20, max_attempts=2,
        )
        with self.assertRaisesRegex(
            psycopg.OperationalError, "lost task-claim COMMIT acknowledgement",
        ):
            uncertain_store.claim(now=self.now)

        # The lease and claimed event committed, but the caller received no lease.
        self.assertEqual(0, self.connection.info.transaction_status)
        row = self.connection.execute(
            """SELECT state,attempts,claim_token,lease_expires_at,last_attempt_id
               FROM tia_agent_tasks WHERE task_id=%s""",
            (self.task.task_id,),
        ).fetchone()
        self.assertEqual(row[0], StoredTaskState.IN_PROGRESS.value)
        self.assertEqual(row[1], 1)
        self.assertTrue(row[2])
        self.assertEqual(row[3], self.now + timedelta(seconds=20))
        self.assertTrue(row[4])
        claimed = self.connection.execute(
            """SELECT attempt_id,event_type FROM tia_agent_task_attempt_events
               WHERE task_id=%s""",
            (self.task.task_id,),
        ).fetchall()
        self.assertEqual(len(claimed), 1)
        self.assertEqual(claimed[0][0], row[4])
        self.assertEqual(claimed[0][1], "claimed")
        # End the read-back transaction before exercising a new store UoW.
        self.connection.commit()

        # Expiry is classified UNKNOWN and moved to review, never reissued.
        leases = self.store.claim(now=self.now + timedelta(seconds=21))
        self.assertEqual(leases, ())
        # The claim transaction itself must leave the shared connection idle.
        self.assertEqual(0, self.connection.info.transaction_status)
        stored = self.store.get(self.task.task_id)
        self.assertEqual(stored.state, StoredTaskState.NEEDS_REVIEW)
        self.assertEqual(stored.last_error, "LEASE_EXPIRED_OUTCOME_UNKNOWN")
        events = self.store.list_attempt_events(self.task.task_id)
        self.assertEqual(
            [event.event_type for event in events],
            ["claimed", "lease_expired_outcome_unknown"],
        )

    def test_claim_intent_recovers_exact_lease_after_commit_ack_loss(self):
        self.store.enqueue(self.task, now=self.now)
        self.assertEqual(
            self.store.prepare_claim_intent("claim-intent-001", now=self.now),
            "PENDING",
        )

        class LostAckConnection:
            def __init__(self, connection):
                self._connection = connection
                self.info = connection.info

            def cursor(self, *args, **kwargs):
                return self._connection.cursor(*args, **kwargs)

            @contextmanager
            def transaction(self):
                with self._connection.transaction():
                    yield
                raise psycopg.OperationalError("simulated claim-intent COMMIT acknowledgement loss")

        uncertain = PostgreSQLAgentTaskStore(
            LostAckConnection(self.connection), lease_seconds=20, max_attempts=2,
        )
        with self.assertRaisesRegex(psycopg.OperationalError, "claim-intent COMMIT acknowledgement"):
            uncertain.claim(now=self.now, claim_intent_id="claim-intent-001")

        self.assertEqual(0, self.connection.info.transaction_status)
        receipt = self.connection.execute(
            """SELECT state,task_id,attempt_id,fencing_generation
               FROM tia_agent_claim_intents WHERE claim_intent_id=%s""",
            ("claim-intent-001",),
        ).fetchone()
        self.assertEqual(receipt[0], "CLAIMED")
        self.assertEqual(receipt[1], self.task.task_id)
        self.assertTrue(receipt[2])
        self.assertEqual(receipt[3], 1)
        self.connection.commit()

        recovered = self.store.claim(now=self.now + timedelta(seconds=1),
                                     claim_intent_id="claim-intent-001")
        self.assertEqual(len(recovered), 1)
        self.assertEqual(recovered[0].task.task_id, self.task.task_id)
        self.assertEqual(recovered[0].attempt_id, receipt[2])
        self.assertEqual(recovered[0].fencing_generation, receipt[3])
        self.assertTrue(recovered[0].claim_token)
        self.assertEqual(
            len([e for e in self.store.list_attempt_events(self.task.task_id) if e.event_type == "claimed"]),
            1,
        )

        self.assertTrue(self.store.acknowledge_claim_intent(
            "claim-intent-001", now=self.now + timedelta(seconds=1),
        ))
        self.assertIsNone(self.connection.execute(
            "SELECT claim_token FROM tia_agent_claim_intents WHERE claim_intent_id=%s",
            ("claim-intent-001",),
        ).fetchone()[0])
        with self.assertRaises(AgentTaskLeaseError):
            self.store.acknowledge_claim_intent(
                "claim-intent-001", now=self.now + timedelta(seconds=2),
            )

        # The normal expiry sweep quarantines the task; it never makes it claimable again.
        self.assertEqual(
            self.store.claim(now=self.now + timedelta(seconds=22)),
            (),
        )
        with self.assertRaisesRegex(AgentTaskLeaseError, "already acknowledged"):
            self.store.claim(now=self.now + timedelta(seconds=22),
                             claim_intent_id="claim-intent-001")
        self.assertEqual(
            self.store.get(self.task.task_id).state,
            StoredTaskState.NEEDS_REVIEW,
        )

    def test_supervisor_cursor_survives_creation_ack_loss_and_claim_ack_loss(self):
        class LostAckConnection:
            def __init__(self, connection):
                self._connection = connection
                self.info = connection.info

            def cursor(self, *args, **kwargs):
                return self._connection.cursor(*args, **kwargs)

            @contextmanager
            def transaction(self):
                with self._connection.transaction():
                    yield
                raise psycopg.OperationalError("simulated supervisor cursor COMMIT acknowledgement loss")

        uncertain = PostgreSQLAgentTaskStore(
            LostAckConnection(self.connection), lease_seconds=20, max_attempts=2,
        )
        with self.assertRaisesRegex(psycopg.OperationalError, "supervisor cursor COMMIT acknowledgement"):
            uncertain.get_or_create_supervisor_claim_intent(
                "supervisor-a", worker_id=None, now=self.now,
            )
        first = self.store.get_or_create_supervisor_claim_intent(
            "supervisor-a", worker_id=None, now=self.now,
        )
        self.assertEqual(
            self.store.get_or_create_supervisor_claim_intent(
                "supervisor-a", worker_id=None, now=self.now,
            ),
            first,
        )

        self.store.enqueue(self.task, now=self.now)
        claim_uncertain = PostgreSQLAgentTaskStore(
            LostAckConnection(self.connection), lease_seconds=20, max_attempts=2,
        )
        with self.assertRaisesRegex(psycopg.OperationalError, "supervisor cursor COMMIT acknowledgement"):
            claim_uncertain.claim(now=self.now, claim_intent_id=first)
        recovered_id = self.store.get_or_create_supervisor_claim_intent(
            "supervisor-a", worker_id=None, now=self.now + timedelta(seconds=1),
        )
        self.assertEqual(recovered_id, first)
        lease = self.store.claim(
            now=self.now + timedelta(seconds=1), claim_intent_id=recovered_id,
        )[0]
        self.assertTrue(self.store.acknowledge_claim_intent(
            recovered_id, now=self.now + timedelta(seconds=1),
        ))

        next_id = self.store.get_or_create_supervisor_claim_intent(
            "supervisor-a", worker_id=None, now=self.now + timedelta(seconds=2),
        )
        self.assertNotEqual(next_id, first)
        states = dict(self.connection.execute(
            "SELECT claim_intent_id,state FROM tia_agent_claim_intents"
        ).fetchall())
        self.assertEqual(states[first], "ACKNOWLEDGED")
        self.assertEqual(states[next_id], "PENDING")

    def test_supervisor_identity_is_bound_to_exact_worker(self):
        self.store.get_or_create_supervisor_claim_intent(
            "supervisor-bound", worker_id="EMP-001", now=self.now,
        )
        with self.assertRaises(AgentTaskConflict):
            self.store.get_or_create_supervisor_claim_intent(
                "supervisor-bound", worker_id="EMP-002", now=self.now,
            )

    def test_claim_intent_id_cannot_be_rebound_to_another_worker(self):
        self.store.prepare_claim_intent("claim-intent-worker", worker_id="EMP-1", now=self.now)
        with self.assertRaises(AgentTaskConflict):
            self.store.prepare_claim_intent("claim-intent-worker", worker_id="EMP-2", now=self.now)

    def test_expired_lease_moves_to_review_not_pending(self):
        self.store.enqueue(self.task, now=self.now)
        self.store.claim(now=self.now)
        leases = self.store.claim(now=self.now + timedelta(seconds=21))
        self.assertEqual(leases, ())
        stored = self.store.get(self.task.task_id)
        self.assertEqual(stored.state, StoredTaskState.NEEDS_REVIEW)
        self.assertEqual(stored.last_error, "LEASE_EXPIRED_OUTCOME_UNKNOWN")

    def test_governed_workforce_task_enqueues_but_claim_fails_closed_without_resolver(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-1",
            allowed_alternate_worker_ids=(), allowed_role_ids=(self.task.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        task = replace(self.task, task_id="PG-TASK-GOVERNED", idempotency_key="pg-governed-key",
                       execution_policy=policy)
        self.assertTrue(self.store.enqueue(task, now=self.now))
        with self.assertRaisesRegex(Exception, "resolver"):
            self.store.claim(now=self.now, worker_id="EMP-1")


if __name__ == "__main__":
    unittest.main()
