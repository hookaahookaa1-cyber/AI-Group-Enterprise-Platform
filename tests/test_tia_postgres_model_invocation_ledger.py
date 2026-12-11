"""Disposable PostgreSQL conformance for the model invocation lifecycle ledger."""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import threading
import unittest

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from tia.agents.model_invocation_ledger import ModelInvocationReconciliationRequired
from tia.agents.postgres_model_invocation_ledger import PostgreSQLModelInvocationLedger


DSN = os.environ.get("TIA_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLModelInvocationLedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DSN)
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_model_invocation_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_invocations CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_model_invocation_event_mutation()")
            cur.execute(Path("db/migrations/tia/0014_create_tia_model_invocations.sql").read_text())
        cls.connection.commit()
        cls.ledger = PostgreSQLModelInvocationLedger(cls.connection)

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_model_invocation_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_invocations CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_model_invocation_event_mutation()")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("TRUNCATE tia_model_invocation_events,tia_model_invocations RESTART IDENTITY CASCADE")
        self.connection.commit()

    def create(self, ledger=None, *, task_id="task-1", key="stable-key"):
        return (ledger or self.ledger).create_attempt(
            task_id=task_id, task_idempotency_key=key, provider_id="provider-a",
            model_id="model-a", contract_version="1.0.0", target_id="target-a",
            correlation_id="correlation-1",
        )

    def test_lifecycle_history_and_no_blind_retry(self):
        attempt = self.create()
        self.ledger.mark_execution_started(attempt.attempt_id)
        self.ledger.mark_completed(attempt.attempt_id, provider_request_id="provider-request-1")
        stored = self.ledger.get_attempt(attempt.attempt_id)
        self.assertEqual(stored.status, "completed")
        self.assertEqual(stored.provider_request_id, "provider-request-1")
        self.assertEqual(stored.reconciliation_state, "required")
        self.assertEqual(
            [item["event_type"] for item in self.ledger.list_events(attempt.attempt_id)],
            ["attempt_created", "execution_started", "reconciliation_required",
             "completed", "reconciliation_required"],
        )
        with self.assertRaises(ModelInvocationReconciliationRequired):
            self.create()

    def test_confirmed_pre_execution_failure_allows_new_attempt(self):
        first = self.create()
        self.ledger.mark_pre_execution_failure(first.attempt_id, failure_code="READINESS_FAILED")
        second = self.create()
        self.assertNotEqual(first.attempt_id, second.attempt_id)
        self.assertEqual(len(self.ledger.list_attempts(task_id="task-1", task_idempotency_key="stable-key")), 2)

    def test_uncertain_outcome_blocks_retry(self):
        attempt = self.create()
        self.ledger.mark_execution_started(attempt.attempt_id)
        self.ledger.mark_outcome_uncertain(attempt.attempt_id, failure_code="PROVIDER_TIMEOUT")
        with self.assertRaises(ModelInvocationReconciliationRequired):
            self.create()

    def test_append_only_history(self):
        attempt = self.create()
        event_id = self.ledger.list_events(attempt.attempt_id)
        self.assertEqual(len(event_id), 1)
        with self.assertRaises(psycopg.errors.RaiseException):
            with self.connection.cursor() as cur:
                cur.execute(
                    "UPDATE tia_model_invocation_events SET event_type='rewritten' WHERE attempt_id=%s",
                    (attempt.attempt_id,),
                )
            self.connection.commit()
        self.connection.rollback()

    def test_concurrent_first_attempts_are_serialized(self):
        barrier = threading.Barrier(2)
        def create_on_new_connection(_):
            connection = psycopg.connect(DSN)
            try:
                ledger = PostgreSQLModelInvocationLedger(connection)
                barrier.wait()
                try:
                    return ledger.create_attempt(
                        task_id="concurrent-task", task_idempotency_key="same-key",
                        provider_id="provider-a", model_id="model-a",
                        contract_version="1.0.0", target_id="target-a",
                        correlation_id="correlation-1",
                    ).attempt_id
                except ModelInvocationReconciliationRequired:
                    return None
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            attempts = tuple(pool.map(create_on_new_connection, range(2)))
        self.assertEqual(sum(item is not None for item in attempts), 1)
        self.assertEqual(len(self.ledger.list_attempts(task_id="concurrent-task", task_idempotency_key="same-key")), 1)


if __name__ == "__main__":
    unittest.main()
