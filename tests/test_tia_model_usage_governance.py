import sqlite3
import unittest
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
                model="model-small", tier="local", policy="POLICY-BUS-A"):
        return self.guard.reserve(
            policy_id=policy, group_id=group, company_id=company, business_id=business,
            provider_id=provider, model_id=model, target_tier=tier, task_id="TASK-1",
            correlation_id="corr-1", idempotency_key=key, reservation_id=reservation,
            occurred_at=self.now,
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

    def test_policy_window_and_inactive_policy_fail_closed(self):
        with self.assertRaises(ModelUsageControlError):
            self.guard.reserve(
                policy_id="POLICY-BUS-A", group_id="GROUP-1", company_id="COMPANY-1",
                business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
                target_tier="local", task_id="TASK-2", correlation_id="corr-2",
                idempotency_key="outside-window", reservation_id="outside-window",
                occurred_at=self.now + timedelta(days=2),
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
