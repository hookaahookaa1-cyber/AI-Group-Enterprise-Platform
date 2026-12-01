import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime, timedelta, timezone

from tia.agents.model_usage_governance import (
    ModelUsageControlError,
    ModelUsageDuplicateAttempt,
    ModelUsagePolicy,
    ModelUsageQuotaExceeded,
    ModelUsageReservationStatus,
    SQLiteModelUsageGuard,
)


class SQLiteModelUsageGuardTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.guard = SQLiteModelUsageGuard(self.connection)
        self.now = datetime.now(timezone.utc)
        self.policy = ModelUsagePolicy(
            policy_id="POLICY-BUS-A",
            group_id="GROUP-1",
            company_id="COMPANY-1",
            business_id="BUSINESS-A",
            provider_id="local-runtime",
            model_id="model-small",
            window_start=self.now - timedelta(minutes=1),
            window_end=self.now + timedelta(hours=1),
            invocation_limit=2,
        )
        self.guard.add_policy(self.policy)

    def tearDown(self):
        self.connection.close()

    def reserve(self, *, key="attempt-1", reservation="reservation-1", business="BUSINESS-A",
                group="GROUP-1", company="COMPANY-1", provider="local-runtime",
                model="model-small", tier="local", policy="POLICY-BUS-A",
                worker_id=None, worker_attempt_id=None):
        return self.guard.reserve(
            policy_id=policy, group_id=group, company_id=company, business_id=business,
            provider_id=provider, model_id=model, target_tier=tier, task_id="TASK-1",
            correlation_id="corr-1", idempotency_key=key, reservation_id=reservation,
            occurred_at=self.now, actor_role_id="researcher", target_id="local-target", contract_version="v1",
            worker_id=worker_id, worker_attempt_id=worker_attempt_id,
        )

    def release(self, item, **overrides):
        values = {
            "group_id": item.group_id, "company_id": item.company_id,
            "business_id": item.business_id, "provider_id": item.provider_id,
            "model_id": item.model_id, "task_id": item.task_id,
            "correlation_id": item.correlation_id, "idempotency_key": item.idempotency_key,
            "reason_code": "LEDGER_START_FAILED",
        }
        values.update(overrides)
        return self.guard.release_before_invocation(
            item.reservation_id, **values,
        )

    def test_reservation_is_business_scoped_and_consumes_one_invocation(self):
        item = self.reserve()
        self.assertEqual(item.status, ModelUsageReservationStatus.RESERVED)
        counted = self.guard.count_invocation(
            item.reservation_id, business_id="BUSINESS-A", provider_request_id="local-call-1",
        )
        self.assertEqual(counted.status, ModelUsageReservationStatus.COUNTED)
        snapshot = self.guard.snapshot("POLICY-BUS-A", business_id="BUSINESS-A")
        self.assertEqual(snapshot.invocations_committed, 1)
        self.assertEqual(snapshot.invocations_remaining, 1)
        self.assertEqual(
            [event["event_type"] for event in self.guard.list_events(item.reservation_id)],
            ["reservation_created", "invocation_counted"],
        )

    def test_unknown_outcome_consumes_quota_and_cannot_be_released(self):
        item = self.reserve()
        uncertain = self.guard.mark_outcome_uncertain(
            item.reservation_id, business_id="BUSINESS-A", failure_code="MODEL_TIMEOUT",
        )
        self.assertEqual(uncertain.status, ModelUsageReservationStatus.OUTCOME_UNCERTAIN)
        with self.assertRaises(ModelUsageControlError):
            self.release(uncertain)
        self.assertEqual(
            self.guard.snapshot("POLICY-BUS-A", business_id="BUSINESS-A").invocations_remaining, 1,
        )

    def test_pre_invocation_release_requires_exact_identity(self):
        item = self.reserve()
        with self.assertRaises(ModelUsageControlError):
            self.release(item, model_id="different-model")
        self.assertEqual(
            self.guard.get_reservation(item.reservation_id, business_id="BUSINESS-A").status,
            ModelUsageReservationStatus.RESERVED,
        )
        released = self.release(item)
        self.assertEqual(released.status, ModelUsageReservationStatus.RELEASED)
        self.assertEqual(
            self.guard.snapshot("POLICY-BUS-A", business_id="BUSINESS-A").invocations_committed, 0,
        )

    def test_duplicate_attempt_is_rejected_even_after_counted(self):
        item = self.reserve()
        self.guard.count_invocation(item.reservation_id, business_id="BUSINESS-A")
        with self.assertRaises(ModelUsageDuplicateAttempt):
            self.reserve(key="attempt-1", reservation="reservation-duplicate")

    def test_quota_exhaustion_fails_closed(self):
        first = self.reserve()
        self.guard.count_invocation(first.reservation_id, business_id="BUSINESS-A")
        second = self.reserve(key="attempt-2", reservation="reservation-2")
        self.assertEqual(second.status, ModelUsageReservationStatus.RESERVED)
        with self.assertRaises(ModelUsageQuotaExceeded):
            self.reserve(key="attempt-3", reservation="reservation-3")

    def test_wrong_group_company_business_provider_or_model_is_rejected(self):
        cases = (
            {"group": "GROUP-OTHER"},
            {"company": "COMPANY-OTHER"},
            {"business": "BUSINESS-OTHER"},
            {"provider": "other-provider"},
            {"model": "other-model"},
        )
        for index, change in enumerate(cases):
            with self.subTest(change=change):
                with self.assertRaises(ModelUsageControlError):
                    self.reserve(key=f"bad-{index}", reservation=f"bad-res-{index}", **change)

    def test_paid_tier_is_rejected_before_reservation(self):
        with self.assertRaises(ModelUsageControlError):
            self.reserve(tier="paid")
        self.assertEqual(
            self.guard.snapshot("POLICY-BUS-A", business_id="BUSINESS-A").invocations_committed, 0,
        )

    def test_reservation_and_usage_state_survive_database_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "model-usage.sqlite"
            connection = sqlite3.connect(database)
            guard = SQLiteModelUsageGuard(connection)
            guard.add_policy(self.policy)
            item = guard.reserve(
                policy_id="POLICY-BUS-A", group_id="GROUP-1", company_id="COMPANY-1",
                business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                target_tier="local", task_id="TASK-PERSIST", correlation_id="corr-persist",
                idempotency_key="attempt-persist", reservation_id="reservation-persist",
                occurred_at=self.now, actor_role_id="researcher", target_id="local-target", contract_version="v1",
            )
            guard.mark_outcome_uncertain(
                item.reservation_id, business_id="BUSINESS-A", failure_code="PROCESS_INTERRUPTED",
            )
            connection.close()

            reopened = sqlite3.connect(database)
            reopened_guard = SQLiteModelUsageGuard(reopened)
            stored = reopened_guard.get_reservation(
                "reservation-persist", business_id="BUSINESS-A",
            )
            self.assertEqual(stored.status, ModelUsageReservationStatus.OUTCOME_UNCERTAIN)
            self.assertEqual(
                reopened_guard.snapshot("POLICY-BUS-A", business_id="BUSINESS-A").invocations_committed, 1,
            )
            reopened.close()

    def test_concurrent_reservations_cannot_exceed_business_quota(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "model-usage-concurrent.sqlite"
            first_connection = sqlite3.connect(database, timeout=10, check_same_thread=False)
            first_guard = SQLiteModelUsageGuard(first_connection)
            first_guard.add_policy(ModelUsagePolicy(
                policy_id="POLICY-CONCURRENT", group_id="GROUP-1", company_id="COMPANY-1",
                business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                window_start=self.now - timedelta(minutes=1), window_end=self.now + timedelta(hours=1),
                invocation_limit=1,
            ))
            second_connection = sqlite3.connect(database, timeout=10, check_same_thread=False)
            second_guard = SQLiteModelUsageGuard(second_connection)

            def reserve(guard, suffix):
                return guard.reserve(
                    policy_id="POLICY-CONCURRENT", group_id="GROUP-1", company_id="COMPANY-1",
                    business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                    target_tier="local", task_id=f"TASK-{suffix}", correlation_id=f"corr-{suffix}",
                    idempotency_key=f"attempt-{suffix}", reservation_id=f"reservation-{suffix}",
                    occurred_at=self.now, actor_role_id="researcher", target_id="local-target", contract_version="v1",
                )

            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = (pool.submit(reserve, first_guard, "A"), pool.submit(reserve, second_guard, "B"))
                outcomes = []
                for future in futures:
                    try:
                        outcomes.append(future.result())
                    except ModelUsageQuotaExceeded:
                        outcomes.append("quota_exceeded")
            self.assertEqual(sum(item != "quota_exceeded" for item in outcomes), 1)
            self.assertEqual(
                first_guard.snapshot("POLICY-CONCURRENT", business_id="BUSINESS-A").invocations_committed, 1,
            )
            first_connection.close()
            second_connection.close()

    def test_worker_identity_and_attempt_must_be_persisted_together(self):
        with self.assertRaises(ValueError):
            self.reserve(worker_id="EMP-1")
        item = self.reserve(
            key="worker-attempt", reservation="worker-reservation",
            worker_id="EMP-1", worker_attempt_id="task-attempt-1",
        )
        self.assertEqual(item.worker_id, "EMP-1")
        self.assertEqual(item.worker_attempt_id, "task-attempt-1")
        row = self.connection.execute(
            "SELECT worker_id,worker_attempt_id FROM tia_model_usage_audit_outbox WHERE reservation_id=?",
            (item.reservation_id,),
        ).fetchone()
        self.assertEqual(tuple(row), ("EMP-1", "task-attempt-1"))

    def test_legacy_usage_schema_migrates_worker_identity_columns(self):
        legacy = sqlite3.connect(":memory:")
        legacy.execute("""CREATE TABLE tia_model_usage_reservations (
            reservation_id TEXT PRIMARY KEY, policy_id TEXT NOT NULL,
            group_id TEXT NOT NULL, company_id TEXT NOT NULL, business_id TEXT NOT NULL,
            provider_id TEXT NOT NULL, model_id TEXT NOT NULL, task_id TEXT NOT NULL,
            correlation_id TEXT NOT NULL, idempotency_key TEXT NOT NULL,
            status TEXT NOT NULL, created_at TEXT NOT NULL,
            provider_request_id TEXT, failure_code TEXT,
            actor_role_id TEXT NOT NULL DEFAULT '', target_id TEXT NOT NULL DEFAULT '',
            contract_version TEXT NOT NULL DEFAULT '',
            UNIQUE(business_id, idempotency_key)
        )""")
        legacy.execute("""CREATE TABLE tia_model_usage_audit_outbox (
            outbox_id TEXT PRIMARY KEY, source_event_id TEXT NOT NULL UNIQUE,
            reservation_id TEXT NOT NULL, event_type TEXT NOT NULL, event_time TEXT NOT NULL,
            group_id TEXT NOT NULL, company_id TEXT NOT NULL, business_id TEXT NOT NULL,
            provider_id TEXT NOT NULL, model_id TEXT NOT NULL, task_id TEXT NOT NULL,
            correlation_id TEXT NOT NULL, idempotency_key TEXT NOT NULL,
            actor_role_id TEXT NOT NULL, target_id TEXT NOT NULL, contract_version TEXT NOT NULL,
            lifecycle_status TEXT NOT NULL, failure_code TEXT,
            delivery_state TEXT NOT NULL DEFAULT 'PENDING',
            delivered_at TEXT, foundation_event_id TEXT, foundation_actor_id TEXT
        )""")
        guard = SQLiteModelUsageGuard(legacy)
        reservation_columns = {row[1] for row in legacy.execute("PRAGMA table_info(tia_model_usage_reservations)")}
        outbox_columns = {row[1] for row in legacy.execute("PRAGMA table_info(tia_model_usage_audit_outbox)")}
        self.assertIn("worker_id", reservation_columns)
        self.assertIn("worker_attempt_id", reservation_columns)
        self.assertIn("worker_id", outbox_columns)
        self.assertIn("worker_attempt_id", outbox_columns)
        guard.add_policy(self.policy)
        item = guard.reserve(
            policy_id=self.policy.policy_id, group_id=self.policy.group_id,
            company_id=self.policy.company_id, business_id=self.policy.business_id,
            provider_id=self.policy.provider_id, model_id=self.policy.model_id,
            target_tier="local", task_id="TASK-MIGRATED", correlation_id="corr-migrated",
            idempotency_key="attempt-migrated", reservation_id="reservation-migrated",
            occurred_at=self.now, actor_role_id="researcher", target_id="target-local",
            contract_version="v1", worker_id="EMP-1", worker_attempt_id="attempt-worker-1",
        )
        self.assertEqual(item.worker_id, "EMP-1")
        self.assertEqual(item.worker_attempt_id, "attempt-worker-1")
        legacy.close()

    def test_policy_window_and_inactive_policy_fail_closed(self):
        with self.assertRaises(ModelUsageControlError):
            self.guard.reserve(
                policy_id="POLICY-BUS-A", group_id="GROUP-1", company_id="COMPANY-1",
                business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                target_tier="local", task_id="TASK-2", correlation_id="corr-2",
                idempotency_key="outside-window", reservation_id="outside-window",
                occurred_at=self.now + timedelta(days=2), actor_role_id="researcher", target_id="local-target", contract_version="v1",
            )
        inactive = ModelUsagePolicy(
            policy_id="POLICY-INACTIVE", group_id="GROUP-1", company_id="COMPANY-1",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            window_start=self.now - timedelta(minutes=1), window_end=self.now + timedelta(hours=1),
            invocation_limit=1, active=False,
        )
        self.guard.add_policy(inactive)
        with self.assertRaises(ModelUsageControlError):
            self.reserve(key="inactive", reservation="inactive-res", policy="POLICY-INACTIVE")


if __name__ == "__main__":
    unittest.main()
