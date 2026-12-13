"""PostgreSQL governed task-claim integration contract tests.

Uses a small transaction-aware capability test double to isolate task-store
orchestration. Foundation identity and capability repository conformance are
covered by their own PostgreSQL test modules.
"""
import os
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from pathlib import Path
import unittest

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.models import Scope
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.postgres_task_store import PostgreSQLAgentTaskStore
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy


DSN = os.environ.get("TIA_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLGovernedTaskClaimTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DSN)
        for name in ("tia_agent_task_attempt_events", "tia_agent_tasks", "group_agent_task_reservations"):
            cls.connection.execute(f"DROP TABLE IF EXISTS {name} CASCADE")
        cls.connection.execute(Path("db/migrations/tia/0013_create_tia_agent_tasks.sql").read_text())
        cls.connection.execute("""CREATE TABLE group_agent_task_reservations (
            task_id TEXT PRIMARY KEY, employee_id TEXT NOT NULL, group_id TEXT NOT NULL,
            status TEXT NOT NULL, updated_at TEXT NOT NULL
        )""")
        cls.connection.commit()
        cls.store = PostgreSQLAgentTaskStore(cls.connection, lease_seconds=20, max_attempts=2)
        cls.now = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)

    @classmethod
    def tearDownClass(cls):
        cls.connection.execute("DROP TABLE IF EXISTS group_agent_task_reservations CASCADE")
        cls.connection.execute("DROP TABLE IF EXISTS tia_agent_task_attempt_events CASCADE")
        cls.connection.execute("DROP TABLE IF EXISTS tia_agent_tasks CASCADE")
        cls.connection.execute("DROP FUNCTION IF EXISTS tia_reject_agent_attempt_event_mutation()")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        self.connection.execute("TRUNCATE group_agent_task_reservations,tia_agent_task_attempt_events,tia_agent_tasks CASCADE")
        self.connection.commit()
        self.store.configure_workforce_candidate_resolution(None, required=False)

    def _task(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-1",
            allowed_alternate_worker_ids=(), allowed_role_ids=("tia.agent.discovery",),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        return AgentTaskEnvelope(
            task_id="PG-GOV-TASK-1", role_id="tia.agent.discovery",
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-1"),
            correlation_id="pg-governed-corr", request_id="PG-GOV-REQ-1",
            input_contract="DiscoveryProfile", input_payload={"product": "fish oil"},
            expected_output_contract="SourcedCandidateSet", idempotency_key="pg-governed-1",
            created_at=self.now, deadline_at=self.now + timedelta(minutes=5),
            requested_capabilities=("approved_source.search",), execution_policy=policy,
        )

    def _resolver(self, connection=None):
        connection = connection or self.connection

        class CapabilityPort:
            def __init__(self, conn):
                self.connection = conn

            def reserve_task_slot(self, *, employee_id, task_id, scope, updated_at):
                self.connection.execute(
                    """INSERT INTO group_agent_task_reservations
                       (task_id,employee_id,group_id,status,updated_at)
                       VALUES (%s,%s,%s,'reserved',%s)
                       ON CONFLICT(task_id) DO UPDATE SET employee_id=EXCLUDED.employee_id,
                         group_id=EXCLUDED.group_id,status='reserved',updated_at=EXCLUDED.updated_at""",
                    (task_id, employee_id, scope.group_id, updated_at),
                )
                return True

            def release_task_slot(self, task_id, *, updated_at):
                self.connection.execute(
                    """UPDATE group_agent_task_reservations SET status='released',updated_at=%s
                       WHERE task_id=%s AND status='reserved'""", (updated_at, task_id),
                )

        class Resolver:
            def __init__(self, conn):
                self.profile_repository = CapabilityPort(conn)
                self.foundation_workforce_port = SimpleNamespace(connection=conn)

            def resolve(self, task, *, policy):
                return SimpleNamespace(
                    eligible_candidates=(SimpleNamespace(worker_id=policy.primary_worker_id),),
                    rejected_candidates=(),
                )

        return Resolver(connection)

    def test_claim_reserves_slot_and_records_worker_attempt_and_fence(self):
        task = self._task()
        self.store.configure_workforce_candidate_resolution(self._resolver(), required=True)
        self.assertTrue(self.store.enqueue(task, now=self.now))
        lease = self.store.claim(now=self.now, worker_id="EMP-1")[0]
        self.assertEqual((lease.worker_id, lease.attempts, lease.fencing_generation), ("EMP-1", 1, 1))
        self.assertTrue(lease.attempt_id)
        stored = self.store.get(task.task_id)
        self.assertEqual(stored.selected_worker_id, "EMP-1")
        self.assertEqual(stored.last_attempt_id, lease.attempt_id)
        self.assertTrue(self.store.is_attempt_current(task.task_id, "EMP-1", lease.attempt_id, 1, now=self.now))
        reservation = self.connection.execute(
            "SELECT employee_id,group_id,status FROM group_agent_task_reservations WHERE task_id=%s",
            (task.task_id,),
        ).fetchone()
        self.assertEqual(reservation, ("EMP-1", "GROUP-1", "reserved"))

    def test_retry_releases_exact_slot_and_invalidates_old_attempt(self):
        task = self._task()
        self.store.configure_workforce_candidate_resolution(self._resolver(), required=True)
        self.store.enqueue(task, now=self.now)
        lease = self.store.claim(now=self.now, worker_id="EMP-1")[0]
        self.store.retry(task.task_id, lease.claim_token, error_code="SAFE_PRE_ENTRY_RETRY",
                         now=self.now + timedelta(seconds=1), fencing_generation=1)
        self.assertFalse(self.store.is_attempt_current(task.task_id, "EMP-1", lease.attempt_id, 1,
                                                        now=self.now + timedelta(seconds=2)))
        status = self.connection.execute(
            "SELECT status FROM group_agent_task_reservations WHERE task_id=%s", (task.task_id,),
        ).fetchone()[0]
        self.assertEqual(status, "released")

    def test_mixed_connection_resolver_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "capability repository"):
            self.store.configure_workforce_candidate_resolution(self._resolver(object()), required=True)

    def test_policy_bound_enqueue_does_not_claim_without_configured_resolver(self):
        task = self._task()
        self.assertTrue(self.store.enqueue(task, now=self.now))
        with self.assertRaisesRegex(Exception, "resolver"):
            self.store.claim(now=self.now, worker_id="EMP-1")


if __name__ == "__main__":
    unittest.main()
