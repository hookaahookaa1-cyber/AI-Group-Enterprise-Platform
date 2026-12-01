import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tia.agents.model_invocation_ledger import (
    ModelInvocationReconciliationRequired,
    SQLiteModelInvocationLedger,
)


class ModelInvocationLedgerTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.ledger = SQLiteModelInvocationLedger(self.db)

    def tearDown(self):
        self.db.close()

    def create(self):
        return self.ledger.create_attempt(
            task_id="task-1",
            task_idempotency_key="stable-task-key",
            provider_id="provider-a",
            model_id="model-a",
            contract_version="1.0.0",
            target_id="target-a",
            correlation_id="correlation-1",
        )

    def test_completed_attempt_and_lifecycle_survive_ledger_reload(self):
        attempt = self.create()
        self.ledger.mark_execution_started(attempt.attempt_id)
        self.ledger.mark_completed(
            attempt.attempt_id, provider_request_id="provider-request-1",
        )

        restarted = SQLiteModelInvocationLedger(self.db)
        stored = restarted.get_attempt(attempt.attempt_id)
        self.assertEqual(stored.attempt_id, attempt.attempt_id)
        self.assertEqual(stored.task_idempotency_key, "stable-task-key")
        self.assertEqual(stored.provider_id, "provider-a")
        self.assertEqual(stored.model_id, "model-a")
        self.assertEqual(stored.contract_version, "1.0.0")
        self.assertEqual(stored.correlation_id, "correlation-1")
        self.assertEqual(stored.provider_request_id, "provider-request-1")
        self.assertEqual(stored.status, "completed")
        self.assertEqual(stored.reconciliation_state, "required")
        self.assertEqual(
            [event["event_type"] for event in restarted.list_events(attempt.attempt_id)],
            [
                "attempt_created", "execution_started", "reconciliation_required",
                "completed", "reconciliation_required",
            ],
        )
        with self.assertRaises(ModelInvocationReconciliationRequired):
            restarted.create_attempt(
                task_id="task-1", task_idempotency_key="stable-task-key",
                provider_id="provider-a", model_id="model-a",
                contract_version="1.0.0", target_id="target-a",
                correlation_id="correlation-1",
            )

    def test_confirmed_not_started_retry_gets_new_attempt_and_same_task_key(self):
        first = self.create()
        self.ledger.mark_pre_execution_failure(
            first.attempt_id, failure_code="READINESS_FAILED",
        )
        second = self.create()
        self.assertNotEqual(first.attempt_id, second.attempt_id)
        self.assertEqual(first.task_idempotency_key, second.task_idempotency_key)

    def test_uncertain_attempt_cannot_be_retried(self):
        attempt = self.create()
        self.ledger.mark_execution_started(attempt.attempt_id)
        self.ledger.mark_outcome_uncertain(
            attempt.attempt_id, failure_code="PROVIDER_TIMEOUT",
            provider_request_id="provider-request-uncertain",
        )
        with self.assertRaises(ModelInvocationReconciliationRequired):
            self.create()

    def test_concurrent_claims_cannot_create_duplicate_active_attempts(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model-ledger.sqlite3"
            first_db = sqlite3.connect(path, timeout=3, check_same_thread=False)
            second_db = sqlite3.connect(path, timeout=3, check_same_thread=False)
            first = SQLiteModelInvocationLedger(first_db)
            second = SQLiteModelInvocationLedger(second_db)
            barrier = threading.Barrier(2)

            def create(ledger):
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

            try:
                with ThreadPoolExecutor(max_workers=2) as pool:
                    attempts = tuple(pool.map(create, (first, second)))
                self.assertEqual(sum(attempt is not None for attempt in attempts), 1)
                self.assertEqual(len(first.list_attempts(
                    task_id="concurrent-task", task_idempotency_key="same-key",
                )), 1)
            finally:
                second_db.close()
                first_db.close()


if __name__ == "__main__":
    unittest.main()
