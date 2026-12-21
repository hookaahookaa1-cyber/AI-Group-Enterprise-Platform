"""Disposable PostgreSQL conformance for Business-scoped model usage reservations."""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import threading
import unittest

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from tia.agents.model_usage_governance import (
    ModelUsageControlError, ModelUsageDuplicateAttempt, ModelUsagePolicy,
    ModelUsageQuotaExceeded, ModelUsageReservationStatus,
)
from tia.agents.postgres_model_invocation_ledger import PostgreSQLModelInvocationLedger
from tia.agents.model_provider_registry import RoutedLLMRoleExecutor, _TargetBoundAdapter
from tia.agents.postgres_model_usage_governance import PostgreSQLModelUsageGuard


DSN = os.environ.get("TIA_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLModelUsageGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DSN)
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_reservations CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_policies CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_model_usage_event_mutation()")
            cur.execute(Path("db/migrations/tia/0015_create_tia_model_usage_guard.sql").read_text())
        cls.connection.commit()
        cls.guard = PostgreSQLModelUsageGuard(cls.connection)

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_reservations CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_policies CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_model_usage_event_mutation()")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("TRUNCATE tia_model_usage_audit_outbox,tia_model_usage_events,"
                        "tia_model_usage_reservations,tia_model_usage_policies CASCADE")
        self.connection.commit()
        self.now = datetime.now(timezone.utc)
        self.policy = ModelUsagePolicy(
            policy_id="POLICY-A", group_id="GROUP-1", company_id="COMPANY-1",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            window_start=self.now-timedelta(minutes=1), window_end=self.now+timedelta(hours=1),
            invocation_limit=2,
        )
        self.guard.add_policy(self.policy)

    def reserve(self, *, key="attempt-1", reservation="reservation-1", tier="local", guard=None):
        return (guard or self.guard).reserve(
            policy_id="POLICY-A", group_id="GROUP-1", company_id="COMPANY-1",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier=tier, task_id="TASK-1", correlation_id="corr-1",
            idempotency_key=key, reservation_id=reservation, occurred_at=self.now,
            actor_role_id="researcher", target_id="local-target", contract_version="v1",
        )

    def test_reservation_lifecycle_outbox_and_scope(self):
        item = self.reserve()
        self.assertEqual(item.status, ModelUsageReservationStatus.RESERVED)
        with self.connection.cursor() as cur:
            cur.execute("SELECT event_type,lifecycle_status,delivery_state FROM tia_model_usage_audit_outbox")
            self.assertEqual(cur.fetchone(), ("reservation_created", "RESERVED", "PENDING"))
        counted = self.guard.count_invocation(
            item.reservation_id, business_id="BUSINESS-A", provider_request_id="local-req-1",
        )
        self.assertEqual(counted.status, ModelUsageReservationStatus.COUNTED)
        snapshot = self.guard.snapshot("POLICY-A", business_id="BUSINESS-A")
        self.assertEqual((snapshot.invocations_committed, snapshot.invocations_remaining), (1, 1))
        self.assertEqual(
            [e["event_type"] for e in self.guard.list_events(item.reservation_id)],
            ["reservation_created", "invocation_counted"],
        )
        with self.assertRaises(Exception):
            self.guard.get_reservation(item.reservation_id, business_id="BUSINESS-OTHER")

    def test_uncertain_consumes_quota_and_paid_tier_is_rejected(self):
        item = self.reserve()
        uncertain = self.guard.mark_outcome_uncertain(
            item.reservation_id, business_id="BUSINESS-A", failure_code="PROVIDER_TIMEOUT",
        )
        self.assertEqual(uncertain.status, ModelUsageReservationStatus.OUTCOME_UNCERTAIN)
        self.assertEqual(self.guard.snapshot("POLICY-A", business_id="BUSINESS-A").invocations_remaining, 1)
        with self.assertRaises(ModelUsageControlError):
            self.reserve(key="paid-key", reservation="paid-res", tier="paid")

    def test_exact_identity_release_and_duplicate_attempt(self):
        item = self.reserve()
        with self.assertRaises(ModelUsageControlError):
            self.guard.release_before_invocation(
                item.reservation_id, group_id="GROUP-OTHER", company_id=item.company_id,
                business_id=item.business_id, provider_id=item.provider_id, model_id=item.model_id,
                task_id=item.task_id, correlation_id=item.correlation_id,
                idempotency_key=item.idempotency_key, reason_code="PRECALL_FAILURE",
            )
        released = self.guard.release_before_invocation(
            item.reservation_id, group_id=item.group_id, company_id=item.company_id,
            business_id=item.business_id, provider_id=item.provider_id, model_id=item.model_id,
            task_id=item.task_id, correlation_id=item.correlation_id,
            idempotency_key=item.idempotency_key, reason_code="PRECALL_FAILURE",
        )
        self.assertEqual(released.status, ModelUsageReservationStatus.RELEASED)
        with self.assertRaises(ModelUsageDuplicateAttempt):
            self.reserve(key="attempt-1", reservation="reservation-duplicate")

    def test_quota_is_serialized_per_policy_across_connections(self):
        # Replace the policy with a one-invocation limit.
        with self.connection.cursor() as cur:
            cur.execute("UPDATE tia_model_usage_policies SET invocation_limit=1 WHERE policy_id='POLICY-A'")
        self.connection.commit()
        barrier = threading.Barrier(2)

        def run(suffix):
            connection = psycopg.connect(DSN)
            try:
                guard = PostgreSQLModelUsageGuard(connection)
                barrier.wait()
                try:
                    return self.reserve(
                        key=f"parallel-{suffix}", reservation=f"parallel-res-{suffix}", guard=guard,
                    )
                except ModelUsageQuotaExceeded:
                    return None
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = tuple(pool.map(run, ("a", "b")))
        self.assertEqual(sum(item is not None for item in results), 1)
        self.assertEqual(self.guard.snapshot("POLICY-A", business_id="BUSINESS-A").invocations_committed, 1)

    def test_routed_executor_accepts_postgres_guard_on_exact_invocation_connection(self):
        ledger = PostgreSQLModelInvocationLedger(self.connection)
        executor = RoutedLLMRoleExecutor(
            router=object(), registry=object(), validator=object(), prompts=object(),
            invocation_ledger=ledger, model_usage_guard=self.guard,
            model_usage_policy_ids={},
        )
        self.assertIs(executor.model_usage_guard, self.guard)
        self.assertIs(ledger.connection, self.guard.connection)

        other_connection = psycopg.connect(DSN)
        try:
            other_guard = PostgreSQLModelUsageGuard(other_connection)
            with self.assertRaisesRegex(ValueError, "exact database connection"):
                RoutedLLMRoleExecutor(
                    router=object(), registry=object(), validator=object(), prompts=object(),
                    invocation_ledger=ledger, model_usage_guard=other_guard,
                    model_usage_policy_ids={},
                )
        finally:
            other_connection.close()

    def test_target_bound_adapter_uses_postgres_guard_for_release_and_unknown_outcome(self):
        ledger = PostgreSQLModelInvocationLedger(self.connection)
        identity = {
            "policy_id": "POLICY-A",
            "group_id": "GROUP-1",
            "company_id": "COMPANY-1",
            "business_id": "BUSINESS-A",
            "provider_id": "local-runtime",
            "model_id": "model-small",
            "target_tier": "local",
            "task_id": "TASK-1",
            "correlation_id": "corr-1",
            "actor_role_id": "researcher",
            "target_id": "local-target",
            "contract_version": "v1",
        }

        pre_entry = _TargetBoundAdapter(
            object(), object(), ledger=ledger, attempt_id="attempt-pre-entry",
            task_idempotency_key="task-key-pre-entry", pending_tasks=set(),
            model_usage_guard=self.guard, model_usage_identity=identity,
        )
        pre_entry._reserve_model_usage()
        reserved = self.guard.get_reservation(
            "attempt-pre-entry", business_id="BUSINESS-A",
        )
        self.assertEqual(reserved.status, ModelUsageReservationStatus.RESERVED)
        self.assertIsNone(pre_entry._finish_model_usage(
            confirmed_not_executed=True, failure_code="ADAPTER_NOT_ENTERED",
        ))
        released = self.guard.get_reservation(
            "attempt-pre-entry", business_id="BUSINESS-A",
        )
        self.assertEqual(released.status, ModelUsageReservationStatus.RELEASED)

        uncertain = _TargetBoundAdapter(
            object(), object(), ledger=ledger, attempt_id="attempt-uncertain",
            task_idempotency_key="task-key-uncertain", pending_tasks=set(),
            model_usage_guard=self.guard, model_usage_identity=identity,
        )
        uncertain._reserve_model_usage()
        self.assertIsNone(uncertain._finish_model_usage(
            confirmed_not_executed=False, failure_code="PROVIDER_TIMEOUT",
            provider_request_id="provider-request-uncertain",
        ))
        stored = self.guard.get_reservation(
            "attempt-uncertain", business_id="BUSINESS-A",
        )
        self.assertEqual(stored.status, ModelUsageReservationStatus.OUTCOME_UNCERTAIN)
        self.assertEqual(stored.provider_request_id, "provider-request-uncertain")
        self.assertEqual(
            self.guard.snapshot("POLICY-A", business_id="BUSINESS-A").invocations_committed,
            1,
        )

    def test_event_history_is_append_only(self):
        item = self.reserve()
        with self.assertRaises(psycopg.errors.RaiseException):
            with self.connection.cursor() as cur:
                cur.execute(
                    "UPDATE tia_model_usage_events SET event_type='rewritten' WHERE reservation_id=%s",
                    (item.reservation_id,),
                )
            self.connection.commit()
        self.connection.rollback()


if __name__ == "__main__":
    unittest.main()
