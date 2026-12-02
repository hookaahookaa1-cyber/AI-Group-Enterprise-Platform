"""Tests for idempotent TIA reconciliation audit outbox delivery."""
import unittest
from dataclasses import replace

from group_foundation.repository import InMemoryRegistryRepository
from tia.agents.reconciliation_outbox import ReconciliationOutboxRelay
from ai_group_platform.usage import (
    ProviderUsagePolicy, SQLiteProviderUsageGuard,
)
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import sqlite3


class SimulatedCancellation(BaseException):
    pass


class MemoryOutbox:
    def __init__(self):
        self.rows = [{
            "event_id": "evt-001",
            "case_id": "case-001",
            "group_id": "GRP-001",
            "company_id": "COMP-TIA",
            "business_id": "BUS-TIA",
            "actor_role_id": "tia.agent.reconciliation_reviewer",
            "action": "SETTLE_CONFIRMED_RESULT",
            "outcome": "RESOLVED_SETTLED",
            "evidence_digest": "a" * 64,
            "created_at": "2026-11-29T20:00:00+00:00",
            "delivered_at": None,
        }]
        self.fail_ack_once = False
        self.cancel_ack_once = False

    def pending_audit_outbox(self, *, limit=100):
        return tuple(dict(row) for row in self.rows if row["delivered_at"] is None)[:limit]

    def acknowledge_audit_outbox(self, event_id):
        if self.cancel_ack_once:
            self.cancel_ack_once = False
            raise SimulatedCancellation("simulated cancellation before acknowledgement")
        if self.fail_ack_once:
            self.fail_ack_once = False
            raise RuntimeError("simulated process interruption before acknowledgement")
        for row in self.rows:
            if row["event_id"] == event_id:
                row["delivered_at"] = "2026-11-29T20:01:00+00:00"
                return


class ReconciliationOutboxRelayTests(unittest.TestCase):
    def test_relay_appends_payload_free_event_and_acknowledges(self):
        outbox = MemoryOutbox()
        foundation = InMemoryRegistryRepository()
        relay = ReconciliationOutboxRelay(
            outbox_store=outbox, foundation_repository=foundation,
        )

        self.assertEqual(relay.relay_pending(), 1)
        self.assertEqual(outbox.pending_audit_outbox(), ())
        events = foundation.list_audit_events(
            resource_type="tia_provider_reconciliation", resource_id="case-001",
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].event_id, "tia-reconciliation-outbox:evt-001")
        self.assertEqual(events[0].scope_key, "business:BUS-TIA")
        self.assertNotIn("payload", events[0].reason)
        self.assertNotIn("secret", events[0].reason)

    def test_retry_after_anchor_append_before_ack_is_idempotent(self):
        outbox = MemoryOutbox()
        outbox.fail_ack_once = True
        foundation = InMemoryRegistryRepository()
        relay = ReconciliationOutboxRelay(
            outbox_store=outbox, foundation_repository=foundation,
        )

        with self.assertRaisesRegex(RuntimeError, "process interruption"):
            relay.relay_pending()
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(len(outbox.pending_audit_outbox()), 1)

        self.assertEqual(relay.relay_pending(), 1)
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(outbox.pending_audit_outbox(), ())

    def test_cancellation_after_foundation_append_keeps_reconciliation_event_pending_for_retry(self):
        outbox = MemoryOutbox()
        outbox.cancel_ack_once = True
        foundation = InMemoryRegistryRepository()
        relay = ReconciliationOutboxRelay(
            outbox_store=outbox, foundation_repository=foundation,
        )

        with self.assertRaises(SimulatedCancellation):
            relay.relay_pending()
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(len(outbox.pending_audit_outbox()), 1)

        self.assertEqual(relay.relay_pending(), 1)
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(outbox.pending_audit_outbox(), ())

    def test_settlement_and_usage_audit_outbox_are_atomic_and_relayable(self):
        connection = sqlite3.connect(":memory:")
        guard = SQLiteProviderUsageGuard(connection)
        now = datetime.now(timezone.utc)
        guard.add_policy(ProviderUsagePolicy(
            policy_id="POLICY-1", business_id="BUS-TIA", provider_id="search",
            service_id="company-search", window_start=now - timedelta(minutes=1),
            window_end=now + timedelta(minutes=5), unit_limit=10,
            spend_limit=Decimal("0"), currency="USD",
        ))
        guard.reserve(
            policy_id="POLICY-1", business_id="BUS-TIA", idempotency_key="attempt-1",
            units=1, reserved_cost=Decimal("0"), currency="USD", occurred_at=now,
            reservation_id="reservation-1", reject_existing=True,
        )
        audit_event = {
            "event_id": "provider-usage-settled:reservation-1",
            "group_id": "GRP-001", "company_id": "COMP-TIA", "business_id": "BUS-TIA",
            "actor_id": "tia.agent.discovery", "task_id": "TASK-1",
            "correlation_id": "corr-1", "provider_id": "search",
            "service_id": "company-search", "tool_id": "tia.provider.discovery:search@1",
            "idempotency_key": "attempt-1", "payload_digest": "b" * 64,
            "provider_request_id": "request-1", "provider_receipt_ref": "receipt-1",
            "currency": "USD", "outcome": "usage_settled",
        }
        settlement = guard.settle(
            "reservation-1", business_id="BUS-TIA", actual_units=1,
            actual_cost=Decimal("0"), settled_at=now, audit_event=audit_event,
        )
        self.assertEqual(settlement.status.value, "SETTLED")
        self.assertEqual(len(guard.pending_provider_usage_audit_outbox()), 1)

        foundation = InMemoryRegistryRepository()
        relay = ReconciliationOutboxRelay(
            outbox_store=MemoryOutbox(), foundation_repository=foundation,
        )
        class FailAckStore:
            def __init__(self, wrapped):
                self.wrapped = wrapped
                self.fail = True
            def pending_provider_usage_audit_outbox(self, *, limit=100):
                return self.wrapped.pending_provider_usage_audit_outbox(limit=limit)
            def acknowledge_provider_usage_audit_outbox(self, event_id):
                if self.fail:
                    self.fail = False
                    raise SimulatedCancellation("ack cancellation")
                self.wrapped.acknowledge_provider_usage_audit_outbox(event_id)
        retry_store = FailAckStore(guard)
        with self.assertRaisesRegex(SimulatedCancellation, "ack cancellation"):
            relay.relay_provider_usage_pending(usage_outbox_store=retry_store)
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(len(retry_store.pending_provider_usage_audit_outbox()), 1)
        self.assertEqual(relay.relay_provider_usage_pending(usage_outbox_store=retry_store), 1)
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(retry_store.pending_provider_usage_audit_outbox(), ())
        self.assertEqual(
            guard.get_reservation("reservation-1", business_id="BUS-TIA").status.value,
            "SETTLED",
        )
        connection.close()

    def test_foundation_append_failure_keeps_settled_usage_event_pending(self):
        connection = sqlite3.connect(":memory:")
        guard = SQLiteProviderUsageGuard(connection)
        now = datetime.now(timezone.utc)
        guard.add_policy(ProviderUsagePolicy(
            policy_id="POLICY-3", business_id="BUS-TIA", provider_id="search",
            service_id="company-search", window_start=now - timedelta(minutes=1),
            window_end=now + timedelta(minutes=5), unit_limit=10,
            spend_limit=Decimal("0"), currency="USD",
        ))
        guard.reserve(
            policy_id="POLICY-3", business_id="BUS-TIA", idempotency_key="attempt-3",
            units=1, reserved_cost=Decimal("0"), currency="USD", occurred_at=now,
            reservation_id="reservation-3", reject_existing=True,
        )
        event = {
            "event_id": "provider-usage-settled:reservation-3",
            "group_id": "GRP-001", "company_id": "COMP-TIA", "business_id": "BUS-TIA",
            "actor_id": "tia.agent.discovery", "task_id": "TASK-3",
            "correlation_id": "corr-3", "provider_id": "search",
            "service_id": "company-search", "tool_id": "tia.provider.discovery:search@1",
            "idempotency_key": "attempt-3", "payload_digest": "c" * 64,
            "provider_request_id": "request-3", "provider_receipt_ref": "receipt-3",
            "currency": "USD", "outcome": "usage_settled",
        }
        guard.settle(
            "reservation-3", business_id="BUS-TIA", actual_units=1,
            actual_cost=Decimal("0"), settled_at=now, audit_event=event,
        )
        class FailsOnce:
            def __init__(self):
                self.inner = InMemoryRegistryRepository()
                self.fail = True
            def append_audit(self, audit_event):
                if self.fail:
                    self.fail = False
                    raise RuntimeError("Foundation temporarily unavailable")
                self.inner.append_audit(audit_event)
            def list_audit_events(self, **filters):
                return self.inner.list_audit_events(**filters)
        foundation = FailsOnce()
        relay = ReconciliationOutboxRelay(
            outbox_store=MemoryOutbox(), foundation_repository=foundation,
        )
        with self.assertRaisesRegex(RuntimeError, "not confirmed"):
            relay.relay_provider_usage_pending(usage_outbox_store=guard)
        self.assertEqual(
            guard.get_reservation("reservation-3", business_id="BUS-TIA").status.value,
            "SETTLED",
        )
        self.assertEqual(len(guard.pending_provider_usage_audit_outbox()), 1)
        self.assertEqual(relay.relay_provider_usage_pending(usage_outbox_store=guard), 1)
        self.assertEqual(len(foundation.inner.audit_events), 1)
        self.assertEqual(guard.pending_provider_usage_audit_outbox(), ())
        connection.close()

    def test_pre_invocation_release_relays_distinct_lifecycle_audit_events(self):
        connection = sqlite3.connect(":memory:")
        guard = SQLiteProviderUsageGuard(connection)
        now = datetime.now(timezone.utc)
        guard.add_policy(ProviderUsagePolicy(
            policy_id="POLICY-PRE", business_id="BUS-TIA", provider_id="search", service_id="company-search",
            window_start=now-timedelta(minutes=1), window_end=now+timedelta(minutes=5),
            unit_limit=10, spend_limit=Decimal("0"), currency="USD"))
        base = {"group_id":"GRP-001","company_id":"COMP-TIA","business_id":"BUS-TIA","actor_id":"tia.agent.discovery",
                "task_id":"TASK-PRE","correlation_id":"corr-pre","provider_id":"search","service_id":"company-search",
                "tool_id":"tia.provider.discovery:search@1","idempotency_key":"attempt-pre",
                "payload_digest":"d"*64,"currency":"USD"}
        guard.reserve(policy_id="POLICY-PRE",business_id="BUS-TIA",idempotency_key="attempt-pre",units=1,
                      reserved_cost=Decimal("0"),currency="USD",occurred_at=now,reservation_id="reservation-pre",
                      reject_existing=True,audit_event={**base,"event_id":"provider-usage-reserved:reservation-pre"})
        guard.release_before_invocation("reservation-pre",business_id="BUS-TIA",
            audit_event={**base,"event_id":"provider-usage-not-invoked:reservation-pre"})
        foundation=InMemoryRegistryRepository()
        relay=ReconciliationOutboxRelay(outbox_store=MemoryOutbox(),foundation_repository=foundation)
        self.assertEqual(relay.relay_provider_usage_pending(usage_outbox_store=guard),2)
        events=foundation.list_audit_events(resource_type="tia_provider_usage",resource_id="reservation-pre")
        self.assertEqual({event.action for event in events},{"tia.provider_usage.reservation_recorded","tia.provider_usage.released_before_invocation"})
        self.assertEqual(guard.pending_provider_usage_audit_outbox(),())
        connection.close()

    def test_invalid_settlement_audit_event_rolls_back_usage_settlement(self):
        connection = sqlite3.connect(":memory:")
        guard = SQLiteProviderUsageGuard(connection)
        now = datetime.now(timezone.utc)
        guard.add_policy(ProviderUsagePolicy(
            policy_id="POLICY-2", business_id="BUS-TIA", provider_id="search",
            service_id="company-search", window_start=now - timedelta(minutes=1),
            window_end=now + timedelta(minutes=5), unit_limit=10,
            spend_limit=Decimal("0"), currency="USD",
        ))
        guard.reserve(
            policy_id="POLICY-2", business_id="BUS-TIA", idempotency_key="attempt-2",
            units=1, reserved_cost=Decimal("0"), currency="USD", occurred_at=now,
            reservation_id="reservation-2", reject_existing=True,
        )
        with self.assertRaisesRegex(ValueError, "missing required immutable metadata"):
            guard.settle(
                "reservation-2", business_id="BUS-TIA", actual_units=1,
                actual_cost=Decimal("0"), settled_at=now, audit_event={"event_id": "bad"},
            )
        self.assertEqual(
            guard.get_reservation("reservation-2", business_id="BUS-TIA").status.value,
            "RESERVED",
        )
        self.assertEqual(guard.pending_provider_usage_audit_outbox(), ())
        connection.close()

    def test_conflicting_existing_event_is_not_acknowledged(self):
        outbox = MemoryOutbox()
        foundation = InMemoryRegistryRepository()
        expected = ReconciliationOutboxRelay._event(outbox.rows[0])
        foundation.append_audit(replace(expected, outcome="CONFLICT"))

        relay = ReconciliationOutboxRelay(
            outbox_store=outbox, foundation_repository=foundation,
        )
        with self.assertRaisesRegex(RuntimeError, "not confirmed"):
            relay.relay_pending()
        self.assertEqual(len(outbox.pending_audit_outbox()), 1)


if __name__ == "__main__":
    unittest.main()
