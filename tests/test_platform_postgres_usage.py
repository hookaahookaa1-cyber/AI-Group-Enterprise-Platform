"""PostgreSQL 17 conformance for the shared provider usage quota/spend guard."""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
import threading
import unittest

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.usage import (
    PaidUsageNotApproved, ProviderUsagePolicy, UsageBudgetExceeded,
    UsageQuotaExceeded, UsageReservationAlreadyExists, UsageReservationStatus,
    UsageSettlementExceeded, UsageIdempotencyConflict,
)
from ai_group_platform.postgres_usage import PostgreSQLProviderUsageGuard
from group_foundation.repository import InMemoryRegistryRepository
from tia.agents.reconciliation_outbox import ReconciliationOutboxRelay


DSN = os.environ.get("AI_GROUP_POSTGRES_DSN") or os.environ.get("TIA_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable AI_GROUP_POSTGRES_DSN")
class PostgreSQLProviderUsageGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DSN)
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS provider_usage_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS provider_usage_reservations CASCADE")
            cur.execute("DROP TABLE IF EXISTS provider_usage_policies CASCADE")
            cur.execute(Path("db/migrations/platform/0001_create_provider_usage.sql").read_text())
            cur.execute(Path("db/migrations/platform/0004_add_provider_usage_cost_basis.sql").read_text())
        cls.connection.commit()

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS provider_usage_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS provider_usage_reservations CASCADE")
            cur.execute("DROP TABLE IF EXISTS provider_usage_policies CASCADE")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("TRUNCATE provider_usage_audit_outbox,provider_usage_reservations,provider_usage_policies CASCADE")
        self.connection.commit()
        self.start = datetime.now(timezone.utc) - timedelta(minutes=1)
        self.end = self.start + timedelta(hours=2)
        self.now = self.start + timedelta(minutes=2)
        self.guard = PostgreSQLProviderUsageGuard(self.connection)
        self.policy = ProviderUsagePolicy(
            policy_id="POLICY-FREE", business_id="BUS-A", provider_id="SEARCH",
            service_id="company-search", window_start=self.start, window_end=self.end,
            unit_limit=5, spend_limit=Decimal("0.00"),
        )
        self.guard.add_policy(self.policy)

    def paid_policy(self, *, policy_id="POLICY-PAID", spend_limit="1.00", unit_limit=10):
        return ProviderUsagePolicy(
            policy_id=policy_id, business_id="BUS-A", provider_id="AI",
            service_id="classification", window_start=self.start, window_end=self.end,
            unit_limit=unit_limit, spend_limit=Decimal(spend_limit), currency="USD",
            paid_usage_approved=True, approval_reference="OWNER-APPROVAL",
        )

    def audit(self, reservation_id, *, event_kind="reserved"):
        base = {
            "group_id": "GROUP-A", "company_id": "COMPANY-A", "business_id": "BUS-A",
            "actor_id": "actor-a", "task_id": "task-a", "correlation_id": "corr-a",
            "provider_id": "SEARCH", "service_id": "company-search", "tool_id": "search-tool",
            "idempotency_key": f"idem-{reservation_id}", "payload_digest": "digest-a", "currency": "USD", "cost_basis": "PROVIDER_REPORTED",
        }
        if event_kind == "reserved":
            return {"event_id": f"provider-usage-reserved:{reservation_id}", **base}
        if event_kind == "settled":
            return {
                "event_id": f"provider-usage-settled:{reservation_id}", **base,
                "provider_request_id": "request-a", "provider_receipt_ref": "receipt-a",
                "outcome": "usage_settled",
            }
        return {"event_id": f"provider-usage-not-invoked:{reservation_id}", **base}

    def reserve(self, *, key="idem-1", reservation="RSV-1", units=1, cost="0", policy="POLICY-FREE",
                audit_event=None, guard=None):
        return (guard or self.guard).reserve(
            policy_id=policy, business_id="BUS-A", idempotency_key=key, units=units,
            reserved_cost=Decimal(cost), currency="USD", occurred_at=self.now,
            reservation_id=reservation, audit_event=audit_event,
        )

    def test_free_reserve_settle_and_decimal_snapshot(self):
        item = self.reserve(units=2, key="search-1", reservation="RSV-FREE")
        settled = self.guard.settle(
            item.reservation_id, business_id="BUS-A", actual_units=2,
            actual_cost=Decimal("0"), settled_at=self.now+timedelta(seconds=1),
        )
        self.assertEqual(settled.status, UsageReservationStatus.SETTLED)
        snapshot = self.guard.snapshot("POLICY-FREE", business_id="BUS-A")
        self.assertEqual((snapshot.units_committed, snapshot.units_remaining), (2, 3))
        self.assertEqual(snapshot.spend_committed, Decimal("0"))

    def test_provider_estimate_cost_basis_survives_postgres_settlement_and_readback(self):
        policy = self.paid_policy(policy_id="POLICY-ESTIMATE", spend_limit="1.00")
        self.guard.add_policy(policy)
        approved_guard = PostgreSQLProviderUsageGuard(self.connection, approval_verifier=lambda item: True)
        item = self.reserve(
            key="search-estimate", reservation="RSV-ESTIMATE", units=1, cost="0.02",
            policy=policy.policy_id, guard=approved_guard,
        )
        settled = approved_guard.settle(
            item.reservation_id, business_id="BUS-A", actual_units=1,
            actual_cost=Decimal("0.015"), settled_at=self.now,
            cost_basis="PROVIDER_ESTIMATE",
        )
        self.assertEqual(settled.actual_cost_basis, "PROVIDER_ESTIMATE")
        stored = approved_guard.get_reservation(item.reservation_id, business_id="BUS-A")
        self.assertEqual(stored.actual_cost_basis, "PROVIDER_ESTIMATE")

    def test_paid_usage_fails_closed_without_owner_verifier(self):
        self.guard.add_policy(self.paid_policy())
        with self.assertRaises(PaidUsageNotApproved):
            self.reserve(key="paid", reservation="RSV-PAID", units=1, cost="0.01", policy="POLICY-PAID")

    def test_paid_usage_requires_and_accepts_explicit_verifier(self):
        self.guard.add_policy(self.paid_policy())
        guard = PostgreSQLProviderUsageGuard(self.connection, approval_verifier=lambda policy: True)
        item = self.reserve(
            key="paid-approved", reservation="RSV-PAID-OK", units=2, cost="0.10",
            policy="POLICY-PAID", guard=guard,
        )
        self.assertEqual(item.reserved_cost, Decimal("0.10"))

    def test_quota_and_budget_are_enforced(self):
        self.reserve(key="four", reservation="RSV-FOUR", units=4)
        with self.assertRaises(UsageQuotaExceeded):
            self.reserve(key="overflow", reservation="RSV-OVER", units=2)
        self.guard.add_policy(self.paid_policy(policy_id="POLICY-BUDGET", spend_limit="0.15"))
        paid = PostgreSQLProviderUsageGuard(self.connection, approval_verifier=lambda policy: True)
        self.reserve(key="paid-one", reservation="RSV-P1", units=1, cost="0.10", policy="POLICY-BUDGET", guard=paid)
        with self.assertRaises(UsageBudgetExceeded):
            self.reserve(key="paid-two", reservation="RSV-P2", units=1, cost="0.10", policy="POLICY-BUDGET", guard=paid)

    def test_idempotency_and_existing_reservation_rejection(self):
        first = self.reserve(key="same", reservation="RSV-IDEM", units=2)
        self.assertEqual(self.reserve(key="same", reservation="unused", units=2), first)
        with self.assertRaises(UsageReservationAlreadyExists):
            self.guard.reserve(
                policy_id="POLICY-FREE", business_id="BUS-A", idempotency_key="same",
                units=2, reserved_cost=Decimal("0"), currency="USD",
                occurred_at=self.now, reservation_id="RSV-REPLAY", reject_existing=True,
            )
        with self.assertRaises(UsageIdempotencyConflict):
            self.reserve(key="same", reservation="RSV-CONFLICT", units=3)

    def test_settlement_overrun_commits_reconciliation_required_before_raise(self):
        item = self.reserve(key="overrun", reservation="RSV-OVERRUN", units=1)
        with self.assertRaises(UsageSettlementExceeded):
            self.guard.settle(
                item.reservation_id, business_id="BUS-A", actual_units=2,
                actual_cost=Decimal("0"), settled_at=self.now,
            )
        stored = self.guard.get_reservation(item.reservation_id, business_id="BUS-A")
        self.assertEqual(stored.status, UsageReservationStatus.RECONCILIATION_REQUIRED)
        self.assertEqual(stored.actual_units, 2)

    def test_exact_usage_settlement_outbox_readback_is_business_scoped(self):
        reservation = self.reserve(
            key="idem-RSV-OUTBOX-READBACK", reservation="RSV-OUTBOX-READBACK",
            audit_event=self.audit("RSV-OUTBOX-READBACK"),
        )
        settlement_event = self.audit("RSV-OUTBOX-READBACK", event_kind="settled")
        self.guard.settle(
            reservation.reservation_id, business_id="BUS-A", actual_units=1,
            actual_cost=Decimal("0"), settled_at=self.now, cost_basis="PROVIDER_REPORTED",
            audit_event=settlement_event,
        )
        stored = self.guard.get_provider_usage_audit_outbox_event(
            settlement_event["event_id"], business_id="BUS-A",
        )
        self.assertIsNotNone(stored)
        self.assertEqual(stored["reservation_id"], reservation.reservation_id)
        self.assertEqual(stored["provider_request_id"], "request-a")
        self.assertIsNone(self.guard.get_provider_usage_audit_outbox_event(
            settlement_event["event_id"], business_id="BUS-OTHER",
        ))

    def test_atomic_reservation_and_settlement_outbox_ack(self):
        reservation = self.reserve(
            key="idem-RSV-AUDIT", reservation="RSV-AUDIT",
            audit_event=self.audit("RSV-AUDIT"),
        )
        self.guard.settle(
            reservation.reservation_id, business_id="BUS-A", actual_units=1,
            actual_cost=Decimal("0"), settled_at=self.now, cost_basis="PROVIDER_REPORTED",
            audit_event=self.audit("RSV-AUDIT", event_kind="settled"),
        )
        pending = self.guard.pending_provider_usage_audit_outbox()
        self.assertEqual(len(pending), 2)
        settlement_row = next(row for row in pending if row["outcome"] == "usage_settled")
        self.assertEqual(settlement_row["cost_basis"], "PROVIDER_REPORTED")
        self.assertEqual(self.guard.provider_usage_audit_outbox_health()[:2], (2, 0))
        self.guard.acknowledge_provider_usage_audit_outbox(pending[0]["event_id"])
        self.assertEqual(self.guard.provider_usage_audit_outbox_health()[:2], (1, 1))

    def test_postgres_provider_usage_outbox_relays_exact_foundation_events(self):
        reservation = self.reserve(
            key="idem-RSV-RELAY", reservation="RSV-RELAY",
            audit_event=self.audit("RSV-RELAY"),
        )
        self.guard.settle(
            reservation.reservation_id, business_id="BUS-A", actual_units=1,
            actual_cost=Decimal("0"), settled_at=self.now, cost_basis="PROVIDER_REPORTED",
            audit_event=self.audit("RSV-RELAY", event_kind="settled"),
        )
        foundation = InMemoryRegistryRepository()
        relay = ReconciliationOutboxRelay(
            outbox_store=None, foundation_repository=foundation,
        )
        result = relay.relay_provider_usage_batch(usage_outbox_store=self.guard)
        self.assertEqual((result.attempted_count, result.delivered_count), (2, 2))
        self.assertEqual((result.pending_count, result.delivered_total), (0, 2))
        events = foundation.list_audit_events(
            resource_type="tia_provider_usage", resource_id="RSV-RELAY",
        )
        self.assertEqual(
            {event.action for event in events},
            {"tia.provider_usage.reservation_recorded", "tia.provider_usage.settled"},
        )
        replay = relay.relay_provider_usage_batch(usage_outbox_store=self.guard)
        self.assertEqual((replay.attempted_count, replay.delivered_count), (0, 0))
        self.assertEqual(replay.delivered_total, 2)

    def test_pre_invocation_release_requires_original_audit_and_releases_quota(self):
        audit = self.audit("RSV-RELEASE")
        item = self.reserve(key="idem-RSV-RELEASE", reservation="RSV-RELEASE", units=5, audit_event=audit)
        released = self.guard.release_before_invocation(
            item.reservation_id, business_id="BUS-A", audit_event=self.audit("RSV-RELEASE", event_kind="not_invoked"),
        )
        self.assertEqual(released.status, UsageReservationStatus.RELEASED)
        self.assertEqual(self.guard.snapshot("POLICY-FREE", business_id="BUS-A").units_committed, 0)

    def test_concurrent_reservations_are_serialized_by_policy_row(self):
        with self.connection.cursor() as cur:
            cur.execute("UPDATE provider_usage_policies SET unit_limit=1 WHERE policy_id='POLICY-FREE'")
        self.connection.commit()
        barrier = threading.Barrier(2)

        def run(suffix):
            connection = psycopg.connect(DSN)
            try:
                guard = PostgreSQLProviderUsageGuard(connection)
                barrier.wait()
                try:
                    return guard.reserve(
                        policy_id="POLICY-FREE", business_id="BUS-A", idempotency_key=f"parallel-{suffix}",
                        units=1, reserved_cost=Decimal("0"), currency="USD",
                        occurred_at=self.now, reservation_id=f"RSV-PAR-{suffix}",
                    )
                except UsageQuotaExceeded:
                    return None
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = tuple(pool.map(run, ("a", "b")))
        self.assertEqual(sum(item is not None for item in results), 1)
        self.assertEqual(self.guard.snapshot("POLICY-FREE", business_id="BUS-A").units_committed, 1)


    def test_settlement_rolls_back_when_post_update_readback_fails(self):
        class FailAfterSettlementUpdateCursor:
            def __init__(self, cursor, owner):
                self._cursor = cursor
                self._owner = owner

            def execute(self, query, params=None):
                normalized = " ".join(query.split()).upper()
                if self._owner.updated and normalized.startswith("SELECT"):
                    self._owner.updated = False
                    raise RuntimeError("injected settlement readback failure")
                result = self._cursor.execute(query, params)
                if (
                    "UPDATE PROVIDER_USAGE_RESERVATIONS" in normalized
                    and "SET STATUS='SETTLED'" in normalized
                ):
                    self._owner.updated = True
                return result

            def __enter__(self):
                self._cursor.__enter__()
                return self

            def __exit__(self, exc_type, exc, traceback):
                return self._cursor.__exit__(exc_type, exc, traceback)

            def __getattr__(self, name):
                return getattr(self._cursor, name)

        class FailAfterSettlementUpdateConnection:
            def __init__(self, connection):
                self._connection = connection
                self.updated = False

            def transaction(self):
                return self._connection.transaction()

            def cursor(self, *args, **kwargs):
                return FailAfterSettlementUpdateCursor(
                    self._connection.cursor(*args, **kwargs), self,
                )

            def __getattr__(self, name):
                return getattr(self._connection, name)

        reservation = self.reserve(
            key="idem-settlement-rollback", reservation="RSV-SETTLEMENT-ROLLBACK", units=1,
        )
        original_connection = self.guard._connection
        self.guard._connection = FailAfterSettlementUpdateConnection(original_connection)
        try:
            with self.assertRaisesRegex(RuntimeError, "injected settlement readback failure"):
                self.guard.settle(
                    reservation.reservation_id, business_id="BUS-A",
                    actual_units=1, actual_cost=Decimal("0"),
                    settled_at=self.now, cost_basis="ZERO_COST",
                )
        finally:
            self.guard._connection = original_connection

        persisted = self.guard.get_reservation(
            reservation.reservation_id, business_id="BUS-A",
        )
        self.assertEqual(persisted.status, UsageReservationStatus.RESERVED)
        settled = self.guard.settle(
            reservation.reservation_id, business_id="BUS-A",
            actual_units=1, actual_cost=Decimal("0"),
            settled_at=self.now, cost_basis="ZERO_COST",
        )
        self.assertEqual(settled.status, UsageReservationStatus.SETTLED)

    def test_concurrent_duplicate_execution_invokes_provider_once(self):
        from ai_group_platform.provider_execution import GovernedProviderExecutor

        started = threading.Event()
        release = threading.Event()
        calls_lock = threading.Lock()
        provider_calls = 0
        duplicate_calls = 0
        idempotency_key = "tia-search-execution-concurrent-duplicate"
        reservation_id = "RSV-CONCURRENT-DUPLICATE"

        def operation():
            nonlocal provider_calls
            with calls_lock:
                provider_calls += 1
            started.set()
            if not release.wait(timeout=10):
                raise TimeoutError("provider test operation was not released")
            return "provider-result"

        def duplicate_operation():
            nonlocal duplicate_calls
            with calls_lock:
                duplicate_calls += 1
            return "duplicate-provider-result"

        first_executor = GovernedProviderExecutor(self.guard)
        first_args = dict(
            policy_id=self.policy.policy_id, business_id=self.policy.business_id,
            provider_id=self.policy.provider_id, service_id=self.policy.service_id,
            idempotency_key=idempotency_key, units=1,
            reserved_cost=Decimal("0"), currency="USD", occurred_at=self.now,
            reservation_id=reservation_id,
            usage_meter=lambda _result: (1, Decimal("0")),
        )
        with psycopg.connect(DSN) as second_connection:
            second_guard = PostgreSQLProviderUsageGuard(second_connection)
            second_executor = GovernedProviderExecutor(second_guard)
            with ThreadPoolExecutor(max_workers=1) as pool:
                first = pool.submit(
                    first_executor.execute, **first_args, operation=operation,
                )
                self.assertTrue(started.wait(timeout=10))
                try:
                    with self.assertRaises(UsageReservationAlreadyExists):
                        second_executor.execute(
                            **first_args, operation=duplicate_operation,
                        )
                finally:
                    release.set()
                receipt = first.result(timeout=10)

        self.assertEqual(provider_calls, 1)
        self.assertEqual(duplicate_calls, 0)
        self.assertEqual(receipt.reservation.reservation_id, reservation_id)
        self.assertEqual(receipt.settlement.status, UsageReservationStatus.SETTLED)
        persisted = self.guard.get_reservation(reservation_id, business_id="BUS-A")
        self.assertEqual(persisted.status, UsageReservationStatus.SETTLED)
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM provider_usage_reservations "
                "WHERE business_id=%s AND idempotency_key=%s",
                ("BUS-A", idempotency_key),
            )
            self.assertEqual(cur.fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
