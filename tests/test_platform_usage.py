import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from ai_group_platform.usage import (
    PaidUsageNotApproved,
    ProviderUsagePolicy,
    SQLiteProviderUsageGuard,
    UsageBudgetExceeded,
    UsageControlError,
    UsageIdempotencyConflict,
    UsagePolicyNotFound,
    UsageQuotaExceeded,
    UsageReservationNotFound,
    UsageReservationAlreadyExists,
    UsageSettlementExceeded,
    UsageReservationStatus,
)


class ProviderUsageGuardTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.guard = SQLiteProviderUsageGuard(self.connection, approval_verifier=lambda policy: True)
        self.start = datetime(2026, 11, 27, 0, 0, tzinfo=timezone.utc)
        self.end = self.start + timedelta(days=1)
        self.now = self.start + timedelta(hours=2)
        self.free_policy = ProviderUsagePolicy(
            policy_id="POLICY-SEARCH-FREE",
            business_id="BUS-001",
            provider_id="SEARCH-01",
            service_id="company-search",
            window_start=self.start,
            window_end=self.end,
            unit_limit=5,
            spend_limit=Decimal("0"),
        )
        self.guard.add_policy(self.free_policy)

    def tearDown(self):
        self.connection.close()

    def paid_policy(self, *, policy_id="POLICY-AI-PAID", business_id="BUS-001",
                    unit_limit=10, spend_limit="10.00"):
        return ProviderUsagePolicy(
            policy_id=policy_id,
            business_id=business_id,
            provider_id="AI-01",
            service_id="classification",
            window_start=self.start,
            window_end=self.end,
            unit_limit=unit_limit,
            spend_limit=Decimal(spend_limit),
            currency="USD",
            paid_usage_approved=True,
            approval_reference="OWNER-APPROVAL-001",
        )

    def reserve(self, *, policy_id="POLICY-SEARCH-FREE", business_id="BUS-001",
                key="job-001", units=1, cost="0", currency="USD", reservation_id="RSV-001"):
        return self.guard.reserve(
            policy_id=policy_id,
            business_id=business_id,
            idempotency_key=key,
            units=units,
            reserved_cost=Decimal(cost),
            currency=currency,
            occurred_at=self.now,
            reservation_id=reservation_id,
        )

    def test_exact_usage_settlement_outbox_readback_is_business_scoped(self):
        reservation = self.guard.reserve(
            policy_id=self.free_policy.policy_id, business_id=self.free_policy.business_id,
            idempotency_key="idem-outbox-readback", units=1, reserved_cost=Decimal("0"),
            currency="USD", occurred_at=self.now, reservation_id="RSV-OUTBOX-READBACK",
            audit_event={
                "event_id": "provider-usage-reserved:RSV-OUTBOX-READBACK",
                "group_id": "GROUP-1", "company_id": "COMPANY-1", "business_id": "BUS-001",
                "actor_id": "actor-1", "task_id": "task-1", "correlation_id": "corr-1",
                "provider_id": "SEARCH-01", "service_id": "company-search",
                "tool_id": "search-tool", "idempotency_key": "idem-outbox-readback",
                "payload_digest": "digest-1", "currency": "USD",
            },
        )
        settlement_event = {
            "event_id": "provider-usage-settled:RSV-OUTBOX-READBACK",
            "group_id": "GROUP-1", "company_id": "COMPANY-1", "business_id": "BUS-001",
            "actor_id": "actor-1", "task_id": "task-1", "correlation_id": "corr-1",
            "provider_id": "SEARCH-01", "service_id": "company-search",
            "tool_id": "search-tool", "idempotency_key": reservation.idempotency_key,
            "payload_digest": "digest-1", "provider_request_id": "provider-request-1",
            "provider_receipt_ref": "receipt-1", "actual_units": "1",
            "actual_cost": "0", "cost_basis": "ZERO_COST", "currency": "USD",
            "outcome": "usage_settled",
        }
        self.guard.settle(
            reservation.reservation_id, business_id="BUS-001", actual_units=1,
            actual_cost=Decimal("0"), settled_at=self.now, cost_basis="ZERO_COST",
            audit_event=settlement_event,
        )
        stored = self.guard.get_provider_usage_audit_outbox_event(
            settlement_event["event_id"], business_id="BUS-001",
        )
        self.assertIsNotNone(stored)
        self.assertEqual(stored["reservation_id"], reservation.reservation_id)
        self.assertEqual(stored["provider_receipt_ref"], "receipt-1")
        self.assertIsNone(self.guard.get_provider_usage_audit_outbox_event(
            settlement_event["event_id"], business_id="BUS-OTHER",
        ))

    def test_free_tier_reservation_and_settlement_update_snapshot(self):
        item = self.reserve(units=2, key="search:job:1", reservation_id="RSV-FREE-001")
        self.assertEqual(item.status, UsageReservationStatus.RESERVED)
        settled = self.guard.settle(
            item.reservation_id,
            business_id="BUS-001",
            actual_units=2,
            actual_cost=Decimal("0"),
            settled_at=self.now + timedelta(minutes=1),
        )
        self.assertEqual(settled.status, UsageReservationStatus.SETTLED)
        snapshot = self.guard.snapshot("POLICY-SEARCH-FREE", business_id="BUS-001")
        self.assertEqual(snapshot.units_committed, 2)
        self.assertEqual(snapshot.units_remaining, 3)
        self.assertEqual(snapshot.spend_committed, Decimal("0"))
        self.assertEqual(snapshot.spend_remaining, Decimal("0"))

    def test_paid_usage_is_denied_without_explicit_approval(self):
        policy = ProviderUsagePolicy(
            policy_id="POLICY-NO-PAID",
            business_id="BUS-001",
            provider_id="AI-01",
            service_id="summarization",
            window_start=self.start,
            window_end=self.end,
            unit_limit=10,
            spend_limit=Decimal("10"),
        )
        self.guard.add_policy(policy)
        with self.assertRaises(PaidUsageNotApproved):
            self.reserve(
                policy_id=policy.policy_id,
                key="paid:attempt:1",
                units=1,
                cost="0.01",
                reservation_id="RSV-DENIED-001",
            )

    def test_paid_policy_requires_approval_reference(self):
        with self.assertRaises(ValueError):
            ProviderUsagePolicy(
                policy_id="POLICY-INVALID-PAID",
                business_id="BUS-001",
                provider_id="AI-01",
                service_id="summarization",
                window_start=self.start,
                window_end=self.end,
                unit_limit=10,
                spend_limit=Decimal("10"),
                paid_usage_approved=True,
            )

    def test_paid_usage_fails_closed_without_foundation_verifier(self):
        guard = SQLiteProviderUsageGuard(self.connection)
        policy = self.paid_policy(policy_id="POLICY-UNVERIFIED")
        guard.add_policy(policy)
        with self.assertRaises(PaidUsageNotApproved):
            guard.reserve(
                policy_id=policy.policy_id, business_id="BUS-001",
                idempotency_key="paid:no-verifier", units=1,
                reserved_cost=Decimal("0.01"), currency="USD",
                occurred_at=self.now, reservation_id="RSV-NO-VERIFIER",
            )

    def test_approved_paid_usage_is_bounded_and_decimal_exact(self):
        policy = self.paid_policy(spend_limit="0.30")
        self.guard.add_policy(policy)
        item = self.reserve(
            policy_id=policy.policy_id,
            key="ai:job:1",
            units=2,
            cost="0.10",
            reservation_id="RSV-PAID-001",
        )
        self.guard.settle(
            item.reservation_id,
            business_id="BUS-001",
            actual_units=2,
            actual_cost=Decimal("0.07"),
            settled_at=self.now + timedelta(minutes=1),
        )
        second = self.reserve(
            policy_id=policy.policy_id,
            key="ai:job:2",
            units=2,
            cost="0.20",
            reservation_id="RSV-PAID-002",
        )
        snapshot = self.guard.snapshot(policy.policy_id, business_id="BUS-001")
        self.assertEqual(snapshot.spend_committed, Decimal("0.27"))
        self.assertEqual(snapshot.spend_remaining, Decimal("0.03"))
        self.assertEqual(second.reserved_cost, Decimal("0.20"))
        with self.assertRaises(UsageBudgetExceeded):
            self.reserve(
                policy_id=policy.policy_id,
                key="ai:job:3",
                units=1,
                cost="0.04",
                reservation_id="RSV-PAID-003",
            )

    def test_provider_estimate_cost_basis_survives_sqlite_settlement_and_readback(self):
        policy = self.paid_policy(policy_id="POLICY-ESTIMATE", spend_limit="1.00")
        self.guard.add_policy(policy)
        item = self.reserve(
            policy_id=policy.policy_id, key="search:estimated-cost",
            reservation_id="RSV-ESTIMATE-001", cost="0.02",
        )
        settled = self.guard.settle(
            item.reservation_id, business_id="BUS-001", actual_units=1,
            actual_cost=Decimal("0.015"), settled_at=self.now,
            cost_basis="PROVIDER_ESTIMATE",
        )
        self.assertEqual(settled.actual_cost, Decimal("0.015"))
        self.assertEqual(settled.actual_cost_basis, "PROVIDER_ESTIMATE")
        stored = self.guard.get_reservation(item.reservation_id, business_id="BUS-001")
        self.assertEqual(stored.actual_cost_basis, "PROVIDER_ESTIMATE")

    def test_unit_quota_is_enforced_before_new_reservation(self):
        self.reserve(units=4, key="search:large", reservation_id="RSV-QUOTA-001")
        with self.assertRaises(UsageQuotaExceeded):
            self.reserve(units=2, key="search:overflow", reservation_id="RSV-QUOTA-002")

    def test_reservation_is_idempotent_and_payload_conflicts_are_rejected(self):
        first = self.reserve(key="same-job", units=2, reservation_id="RSV-IDEMPOTENT-001")
        again = self.reserve(key="same-job", units=2, reservation_id="RSV-IDEMPOTENT-999")
        self.assertEqual(again, first)
        with self.assertRaises(UsageReservationAlreadyExists):
            self.guard.reserve(
                policy_id="POLICY-SEARCH-FREE", business_id="BUS-001",
                idempotency_key="same-job", units=2, reserved_cost=Decimal("0"),
                currency="USD", occurred_at=self.now,
                reservation_id="RSV-IDEMPOTENT-REPLAY", reject_existing=True,
            )
        with self.assertRaises(UsageIdempotencyConflict):
            self.reserve(key="same-job", units=3, reservation_id="RSV-IDEMPOTENT-002")

    def test_release_returns_reserved_quota_and_cannot_release_settled_usage(self):
        item = self.reserve(units=5, key="search:release", reservation_id="RSV-RELEASE-001")
        self.assertTrue(self.guard.release(item.reservation_id, business_id="BUS-001"))
        self.assertFalse(self.guard.release(item.reservation_id, business_id="BUS-001"))
        self.assertEqual(
            self.guard.snapshot("POLICY-SEARCH-FREE", business_id="BUS-001").units_committed,
            0,
        )
        settled = self.reserve(key="search:settle", reservation_id="RSV-SETTLE-001")
        self.guard.settle(
            settled.reservation_id,
            business_id="BUS-001",
            actual_units=1,
            actual_cost=Decimal("0"),
            settled_at=self.now,
        )
        self.assertFalse(self.guard.release(settled.reservation_id, business_id="BUS-001"))

    def test_settlement_cannot_exceed_reserved_units_or_cost(self):
        item = self.reserve(units=2, key="search:settle-limit", reservation_id="RSV-LIMIT-001")
        with self.assertRaises(UsageSettlementExceeded):
            self.guard.settle(
                item.reservation_id,
                business_id="BUS-001",
                actual_units=3,
                actual_cost=Decimal("0"),
                settled_at=self.now,
            )
        overrun = self.guard.get_reservation(item.reservation_id, business_id="BUS-001")
        self.assertEqual(overrun.status, UsageReservationStatus.RECONCILIATION_REQUIRED)
        self.assertEqual(overrun.actual_units, 3)
        snapshot = self.guard.snapshot("POLICY-SEARCH-FREE", business_id="BUS-001")
        self.assertEqual(snapshot.units_committed, 3)
        self.assertEqual(snapshot.units_remaining, 2)

    def test_business_scope_isolation_applies_to_policy_and_reservation_reads(self):
        item = self.reserve(key="search:private", reservation_id="RSV-SCOPE-001")
        with self.assertRaises(UsagePolicyNotFound):
            self.guard.get_policy("POLICY-SEARCH-FREE", business_id="BUS-OTHER")
        with self.assertRaises(UsageReservationNotFound):
            self.guard.get_reservation(item.reservation_id, business_id="BUS-OTHER")
        with self.assertRaises(UsageReservationNotFound):
            self.guard.release(item.reservation_id, business_id="BUS-OTHER")

    def test_inactive_and_out_of_window_policies_fail_closed(self):
        inactive = ProviderUsagePolicy(
            policy_id="POLICY-INACTIVE",
            business_id="BUS-001",
            provider_id="SEARCH-02",
            service_id="company-search",
            window_start=self.start,
            window_end=self.end,
            unit_limit=5,
            spend_limit=Decimal("0"),
            active=False,
        )
        self.guard.add_policy(inactive)
        with self.assertRaises(UsageControlError):
            self.reserve(policy_id=inactive.policy_id, key="inactive", reservation_id="RSV-INACTIVE")
        with self.assertRaises(UsageControlError):
            self.guard.reserve(
                policy_id="POLICY-SEARCH-FREE",
                business_id="BUS-001",
                idempotency_key="outside-window",
                units=1,
                reserved_cost=Decimal("0"),
                currency="USD",
                occurred_at=self.end,
                reservation_id="RSV-OUTSIDE",
            )

    def test_currency_must_match_policy(self):
        with self.assertRaises(UsageControlError):
            self.reserve(currency="EUR", key="wrong-currency", reservation_id="RSV-CURRENCY")


    def test_policy_and_reservation_survive_database_reopen(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "usage.sqlite"
            first_connection = sqlite3.connect(database_path)
            first_guard = SQLiteProviderUsageGuard(first_connection, approval_verifier=lambda policy: True)
            policy = self.paid_policy(policy_id="POLICY-PERSISTED", spend_limit="1.00")
            first_guard.add_policy(policy)
            reservation = first_guard.reserve(
                policy_id=policy.policy_id,
                business_id="BUS-001",
                idempotency_key="persisted:job",
                units=2,
                reserved_cost=Decimal("0.25"),
                currency="USD",
                occurred_at=self.now,
                reservation_id="RSV-PERSISTED",
            )
            first_connection.close()

            reopened_connection = sqlite3.connect(database_path)
            reopened_guard = SQLiteProviderUsageGuard(reopened_connection, approval_verifier=lambda policy: True)
            self.assertEqual(
                reopened_guard.get_policy(policy.policy_id, business_id="BUS-001"),
                policy,
            )
            self.assertEqual(
                reopened_guard.get_reservation(reservation.reservation_id, business_id="BUS-001"),
                reservation,
            )
            self.assertEqual(
                reopened_guard.snapshot(policy.policy_id, business_id="BUS-001").spend_committed,
                Decimal("0.25"),
            )
            reopened_connection.close()


    def test_usage_audit_outbox_acknowledgement_owns_and_commits_transaction(self):
        self.connection.execute(
            """INSERT INTO provider_usage_audit_outbox
               (event_id,reservation_id,group_id,company_id,business_id,actor_id,task_id,
                correlation_id,provider_id,service_id,tool_id,idempotency_key,payload_digest,
                provider_request_id,provider_receipt_ref,actual_units,actual_cost,currency,
                outcome,created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("ack-usage-1","RSV-ACK","GRP","COMP","BUS-001","actor","task",
             "corr","provider","service","tool","idem","digest","request",
             "receipt",1,"0","USD","usage_settled",self.now.isoformat()),
        )
        self.guard.acknowledge_provider_usage_audit_outbox("ack-usage-1")
        self.assertFalse(self.connection.in_transaction)
        self.assertEqual(self.guard.pending_provider_usage_audit_outbox(), ())
        delivered = self.connection.execute(
            "SELECT delivered_at FROM provider_usage_audit_outbox WHERE event_id=?",
            ("ack-usage-1",),
        ).fetchone()["delivered_at"]
        self.assertIsNotNone(delivered)

    def test_usage_audit_outbox_acknowledgement_rejects_caller_transaction(self):
        self.connection.execute(
            """INSERT INTO provider_usage_audit_outbox
               (event_id,reservation_id,group_id,company_id,business_id,actor_id,task_id,
                correlation_id,provider_id,service_id,tool_id,idempotency_key,payload_digest,
                provider_request_id,provider_receipt_ref,actual_units,actual_cost,currency,
                outcome,created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("ack-usage-2","RSV-ACK","GRP","COMP","BUS-001","actor","task",
             "corr","provider","service","tool","idem","digest","request",
             "receipt",1,"0","USD","usage_settled",self.now.isoformat()),
        )
        self.connection.commit()
        self.connection.execute("BEGIN")
        with self.assertRaisesRegex(RuntimeError, "active transaction"):
            self.guard.acknowledge_provider_usage_audit_outbox("ack-usage-2")
        self.assertTrue(self.connection.in_transaction)
        self.connection.rollback()
        self.assertIsNone(self.connection.execute(
            "SELECT delivered_at FROM provider_usage_audit_outbox WHERE event_id=?",
            ("ack-usage-2",),
        ).fetchone()["delivered_at"])

    def test_usage_audit_outbox_acknowledgement_rolls_back_on_update_failure(self):
        self.connection.execute(
            """INSERT INTO provider_usage_audit_outbox
               (event_id,reservation_id,group_id,company_id,business_id,actor_id,task_id,
                correlation_id,provider_id,service_id,tool_id,idempotency_key,payload_digest,
                provider_request_id,provider_receipt_ref,actual_units,actual_cost,currency,
                outcome,created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("ack-usage-3","RSV-ACK","GRP","COMP","BUS-001","actor","task",
             "corr","provider","service","tool","idem","digest","request",
             "receipt",1,"0","USD","usage_settled",self.now.isoformat()),
        )
        self.connection.execute(
            """CREATE TRIGGER reject_usage_ack BEFORE UPDATE OF delivered_at
               ON provider_usage_audit_outbox
               BEGIN SELECT RAISE(ABORT, 'simulated acknowledgement failure'); END"""
        )
        self.connection.commit()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "simulated acknowledgement failure"):
            self.guard.acknowledge_provider_usage_audit_outbox("ack-usage-3")
        self.assertFalse(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT delivered_at FROM provider_usage_audit_outbox WHERE event_id=?",
            ("ack-usage-3",),
        ).fetchone()["delivered_at"])

if __name__ == "__main__":
    unittest.main()
