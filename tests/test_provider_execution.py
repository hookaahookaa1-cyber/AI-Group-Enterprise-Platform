import asyncio
import sqlite3
import unittest
from types import SimpleNamespace
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from ai_group_platform.provider_execution import (
    GovernedProviderExecutor, ProviderAccountingFailed, ProviderOperationFailed,
)
from group_foundation.models import ApprovalRequestStatus, AuthorityRuleStatus, PermissionStatus
from group_foundation.usage_approval import FoundationProviderUsageApprovalVerifier
from ai_group_platform.usage import (
    PaidUsageNotApproved, ProviderUsagePolicy, SQLiteProviderUsageGuard,
    UsageControlError, UsageReservationStatus, UsageReservationAlreadyExists,
)


class UsageGuardPortProxy:
    """Non-SQLite wrapper proving the executor depends on the port, not the adapter."""

    def __init__(self, delegate):
        self.delegate = delegate

    def get_policy(self, policy_id, *, business_id):
        return self.delegate.get_policy(policy_id, business_id=business_id)

    def reserve(self, **kwargs):
        return self.delegate.reserve(**kwargs)

    def settle(self, reservation_id, **kwargs):
        return self.delegate.settle(reservation_id, **kwargs)


class GovernedProviderExecutionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
        self.guard = SQLiteProviderUsageGuard(self.db, approval_verifier=lambda policy: True)
        self.executor = GovernedProviderExecutor(self.guard)
        self.policy = ProviderUsagePolicy(
            policy_id="POLICY-SEARCH", business_id="BUS-001",
            provider_id="SEARCH-01", service_id="company-search",
            window_start=self.now - timedelta(hours=1),
            window_end=self.now + timedelta(hours=1), unit_limit=10,
            spend_limit=Decimal("1.00"), paid_usage_approved=True,
            approval_reference="TEST-OWNER-APPROVAL",
        )
        self.guard.add_policy(self.policy)

    def tearDown(self):
        self.db.close()

    def execute(self, **overrides):
        values = dict(
            policy_id=self.policy.policy_id, business_id="BUS-001",
            provider_id="SEARCH-01", service_id="company-search",
            idempotency_key="provider-job-1", units=2,
            reserved_cost=Decimal("0.20"), currency="USD",
            occurred_at=self.now, reservation_id="RSV-001",
            operation=lambda: {"items": 2},
            usage_meter=lambda result: (2, Decimal("0.15")),
            settled_at=self.now + timedelta(seconds=1),
        )
        values.update(overrides)
        return self.executor.execute(**values)

    def test_executor_accepts_any_implementation_of_the_usage_guard_port(self):
        executor = GovernedProviderExecutor(UsageGuardPortProxy(self.guard))
        receipt = executor.execute(
            policy_id=self.policy.policy_id, business_id="BUS-001",
            provider_id="SEARCH-01", service_id="company-search",
            idempotency_key="provider-job-port", units=2,
            reserved_cost=Decimal("0.20"), currency="USD",
            occurred_at=self.now, reservation_id="RSV-PORT",
            operation=lambda: {"items": 1},
            usage_meter=lambda result: (1, Decimal("0.10")),
            settled_at=self.now + timedelta(seconds=1),
        )
        self.assertEqual(receipt.settlement.status, UsageReservationStatus.SETTLED)

    def test_provider_call_is_reserved_first_then_settled_from_explicit_metering(self):
        receipt = self.execute()
        self.assertEqual(receipt.result, {"items": 2})
        self.assertEqual(receipt.reservation.status, UsageReservationStatus.RESERVED)
        self.assertEqual(receipt.settlement.status, UsageReservationStatus.SETTLED)
        self.assertEqual(receipt.settlement.actual_cost, Decimal("0.15"))

    def test_async_provider_call_is_reserved_before_await_and_settled_from_receipt(self):
        events = []

        async def operation():
            events.append("provider_called")
            return {"request_id": "receipt-1"}

        receipt = asyncio.run(self.executor.execute_async(
            policy_id=self.policy.policy_id, business_id="BUS-001",
            provider_id="SEARCH-01", service_id="company-search",
            idempotency_key="async-provider-job", units=2,
            reserved_cost=Decimal("0.20"), currency="USD",
            occurred_at=self.now, reservation_id="RSV-ASYNC",
            operation=operation,
            usage_meter=lambda result: (2, Decimal("0.12")),
            settled_at=self.now + timedelta(seconds=1),
        ))
        self.assertEqual(events, ["provider_called"])
        self.assertEqual(receipt.settlement.status, UsageReservationStatus.SETTLED)
        self.assertEqual(receipt.settlement.actual_cost, Decimal("0.12"))

    def test_async_provider_timeout_retains_reservation_for_reconciliation(self):
        async def operation():
            raise TimeoutError("remote outcome is ambiguous")

        with self.assertRaises(ProviderOperationFailed) as raised:
            asyncio.run(self.executor.execute_async(
                policy_id=self.policy.policy_id, business_id="BUS-001",
                provider_id="SEARCH-01", service_id="company-search",
                idempotency_key="async-timeout", units=1,
                reserved_cost=Decimal("0.10"), currency="USD",
                occurred_at=self.now, reservation_id="RSV-ASYNC-TIMEOUT",
                operation=operation,
                usage_meter=lambda result: (1, Decimal("0.10")),
            ))
        reservation = self.guard.get_reservation(
            raised.exception.reservation_id, business_id="BUS-001",
        )
        self.assertEqual(reservation.status, UsageReservationStatus.RESERVED)

    def test_async_cancellation_retains_reservation_for_reconciliation(self):
        async def operation():
            raise asyncio.CancelledError()

        with self.assertRaises(ProviderOperationFailed) as raised:
            asyncio.run(self.executor.execute_async(
                policy_id=self.policy.policy_id, business_id="BUS-001",
                provider_id="SEARCH-01", service_id="company-search",
                idempotency_key="async-cancelled", units=1,
                reserved_cost=Decimal("0.10"), currency="USD",
                occurred_at=self.now, reservation_id="RSV-ASYNC-CANCEL",
                operation=operation,
                usage_meter=lambda result: (1, Decimal("0.10")),
            ))
        reservation = self.guard.get_reservation(
            raised.exception.reservation_id, business_id="BUS-001",
        )
        self.assertEqual(reservation.status, UsageReservationStatus.RESERVED)

    def test_policy_provider_or_service_mismatch_blocks_before_provider_call(self):
        called = []
        with self.assertRaises(UsageControlError):
            self.execute(provider_id="OTHER", operation=lambda: called.append(True))
        self.assertEqual(called, [])

    def test_ambiguous_provider_failure_retains_reservation_for_reconciliation(self):
        with self.assertRaises(ProviderOperationFailed) as raised:
            self.execute(operation=lambda: (_ for _ in ()).throw(TimeoutError("unknown outcome")))
        item = self.guard.get_reservation(raised.exception.reservation_id, business_id="BUS-001")
        self.assertEqual(item.status, UsageReservationStatus.RESERVED)

    def test_meter_failure_retains_reservation_for_reconciliation(self):
        with self.assertRaises(ProviderAccountingFailed) as raised:
            self.execute(usage_meter=lambda result: (_ for _ in ()).throw(RuntimeError("meter unavailable")))
        item = self.guard.get_reservation(raised.exception.reservation_id, business_id="BUS-001")
        self.assertEqual(item.status, UsageReservationStatus.RESERVED)

    def test_usage_overrun_is_recorded_and_blocks_future_reservations(self):
        with self.assertRaises(ProviderAccountingFailed) as raised:
            self.execute(usage_meter=lambda result: (2, Decimal("0.50")))
        item = self.guard.get_reservation(raised.exception.reservation_id, business_id="BUS-001")
        self.assertEqual(item.status, UsageReservationStatus.RECONCILIATION_REQUIRED)
        self.assertEqual(item.actual_cost, Decimal("0.50"))
        snapshot = self.guard.snapshot(self.policy.policy_id, business_id="BUS-001")
        self.assertEqual(snapshot.spend_committed, Decimal("0.50"))
        with self.assertRaises(UsageControlError):
            self.guard.reserve(
                policy_id=self.policy.policy_id, business_id="BUS-001",
                idempotency_key="after-overrun", units=1,
                reserved_cost=Decimal("0.60"), currency="USD",
                occurred_at=self.now, reservation_id="RSV-AFTER-OVERRUN",
            )

    def test_provider_operation_is_never_replayed_for_existing_idempotency_key(self):
        self.execute()
        called = []
        with self.assertRaises(UsageReservationAlreadyExists):
            self.execute(operation=lambda: called.append(True))
        self.assertEqual(called, [])

    def test_foundation_verifier_rechecks_owner_review_business_and_permission(self):
        action = "provider_usage:AI-01:classification"
        request = SimpleNamespace(
            status=ApprovalRequestStatus.APPROVED,
            approver_id="OWNER",
            scope_key="business:BUS-001",
            action=action,
            reviewer_outcome="approved",
            reviewer_id="REVIEWER",
            preparer_id="PREPARER",
        )
        approval = SimpleNamespace(
            action=action, scope_key="business:BUS-001",
            approver_id="OWNER", approved=True,
            preparer_id="PREPARER", reviewer_id="REVIEWER",
        )
        permission = SimpleNamespace(status=PermissionStatus.ACTIVE, owner_reserved=True)
        authority = SimpleNamespace(
            action=action, scope_key="business:BUS-001",
            status=AuthorityRuleStatus.ACTIVE, approver_type="OWNER_ONLY",
            independent_review_required=True,
        )
        repository = SimpleNamespace(
            approval_requests={"APR-FOUNDATION": request},
            approvals={"approval:APR-FOUNDATION": approval},
            permission_catalog={action: permission},
            authority_rules={"RULE-1": authority},
            identities={},
        )
        verifier = FoundationProviderUsageApprovalVerifier(repository, owner_id="OWNER")
        policy = ProviderUsagePolicy(
            policy_id="POLICY-FOUNDATION", business_id="BUS-001",
            provider_id="AI-01", service_id="classification",
            window_start=self.now - timedelta(hours=1),
            window_end=self.now + timedelta(hours=1), unit_limit=5,
            spend_limit=Decimal("1.00"), paid_usage_approved=True,
            approval_reference="APR-FOUNDATION",
        )
        self.assertTrue(verifier(policy))
        request.scope_key = "business:OTHER"
        self.assertFalse(verifier(policy))

    def test_paid_provider_is_not_called_without_foundation_approval_verifier(self):
        paid_guard = SQLiteProviderUsageGuard(self.db)
        paid_policy = ProviderUsagePolicy(
            policy_id="POLICY-PAID", business_id="BUS-001",
            provider_id="AI-01", service_id="classification",
            window_start=self.now - timedelta(hours=1),
            window_end=self.now + timedelta(hours=1), unit_limit=5,
            spend_limit=Decimal("1.00"), paid_usage_approved=True,
            approval_reference="APR-1",
        )
        paid_guard.add_policy(paid_policy)
        executor = GovernedProviderExecutor(paid_guard)
        called = []
        with self.assertRaises(PaidUsageNotApproved):
            executor.execute(
                policy_id=paid_policy.policy_id, business_id="BUS-001",
                provider_id="AI-01", service_id="classification",
                idempotency_key="paid-attempt", units=1,
                reserved_cost=Decimal("0.10"), currency="USD",
                occurred_at=self.now, reservation_id="RSV-PAID",
                operation=lambda: called.append(True),
                usage_meter=lambda result: (1, Decimal("0.10")),
            )
        self.assertEqual(called, [])


if __name__ == "__main__":
    unittest.main()
