"""Tests for idempotent TIA reconciliation audit outbox delivery."""
import json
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

    def audit_outbox_health(self):
        pending = [row for row in self.rows if row["delivered_at"] is None]
        delivered = [row for row in self.rows if row["delivered_at"] is not None]
        oldest = min((row["created_at"] for row in pending), default=None)
        return (
            len(pending), len(delivered),
            datetime.fromisoformat(oldest) if oldest else None,
        )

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

    def test_reconciliation_batch_propagates_cancellation_and_keeps_event_pending(self):
        outbox = MemoryOutbox()
        outbox.cancel_ack_once = True
        foundation = InMemoryRegistryRepository()
        relay = ReconciliationOutboxRelay(
            outbox_store=outbox, foundation_repository=foundation,
        )
        with self.assertRaises(SimulatedCancellation):
            relay.relay_batch()
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(len(outbox.pending_audit_outbox()), 1)
        retry = relay.relay_batch()
        self.assertEqual(retry.delivered_count, 1)
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(retry.pending_count, 0)

    def test_reconciliation_batch_isolates_failed_event_and_reports_oldest_pending(self):
        outbox = MemoryOutbox()
        second = dict(outbox.rows[0])
        second.update(
            event_id="evt-002", case_id="case-002",
            created_at="2026-11-29T20:02:00+00:00",
        )
        outbox.rows.append(second)

        class FailsFirstAppend:
            def __init__(self):
                self.inner = InMemoryRegistryRepository()
                self.failed = False
            def append_audit(self, event):
                if event.event_id == "tia-reconciliation-outbox:evt-001" and not self.failed:
                    self.failed = True
                    raise RuntimeError("temporary Foundation outage")
                self.inner.append_audit(event)
            def list_audit_events(self, **filters):
                return self.inner.list_audit_events(**filters)

        foundation = FailsFirstAppend()
        relay = ReconciliationOutboxRelay(
            outbox_store=outbox, foundation_repository=foundation,
        )
        result = relay.relay_batch()
        self.assertEqual(result.attempted_count, 2)
        self.assertEqual(result.delivered_count, 1)
        self.assertEqual(result.failed_event_ids, ("evt-001",))
        self.assertEqual(result.pending_count, 1)
        self.assertEqual(result.delivered_total, 1)
        self.assertEqual(result.oldest_pending_at, datetime.fromisoformat("2026-11-29T20:00:00+00:00"))
        self.assertEqual(len(foundation.inner.audit_events), 1)

        retry = relay.relay_batch()
        self.assertEqual(retry.attempted_count, 1)
        self.assertEqual(retry.delivered_count, 1)
        self.assertEqual(retry.failed_event_ids, ())
        self.assertEqual(retry.pending_count, 0)
        self.assertEqual(retry.delivered_total, 2)
        self.assertEqual(len(foundation.inner.audit_events), 2)

    def test_provider_usage_batch_isolates_failed_event_and_retries_without_duplicate(self):
        base = {
            "group_id": "GRP-001", "company_id": "COMP-TIA", "business_id": "BUS-TIA",
            "actor_id": "tia.agent.discovery", "task_id": "TASK-BATCH",
            "correlation_id": "corr-batch", "provider_id": "search",
            "service_id": "company-search", "tool_id": "tia.provider.discovery:search@1",
            "idempotency_key": "attempt-batch", "payload_digest": "e" * 64,
            "provider_request_id": "request-batch", "provider_receipt_ref": "receipt-batch",
            "actual_units": "1", "actual_cost": "0", "cost_basis": "PROVIDER_ESTIMATE", "currency": "USD",
            "outcome": "usage_settled", "created_at": "2026-11-29T20:00:00+00:00",
        }
        class UsageOutbox:
            def __init__(self):
                self.rows = []
                for number in ("001", "002"):
                    self.rows.append({
                        **base, "event_id": f"provider-usage-{number}",
                        "reservation_id": f"reservation-{number}", "delivered_at": None,
                    })
            def pending_provider_usage_audit_outbox(self, *, limit=100):
                return tuple(dict(row) for row in self.rows if row["delivered_at"] is None)[:limit]
            def acknowledge_provider_usage_audit_outbox(self, event_id):
                for row in self.rows:
                    if row["event_id"] == event_id:
                        row["delivered_at"] = "2026-11-29T20:01:00+00:00"
                        return
            def provider_usage_audit_outbox_health(self):
                pending = [row for row in self.rows if row["delivered_at"] is None]
                delivered = [row for row in self.rows if row["delivered_at"] is not None]
                oldest = min((row["created_at"] for row in pending), default=None)
                return (
                    len(pending), len(delivered),
                    datetime.fromisoformat(oldest) if oldest else None,
                )

        class FailsFirstUsageAppend:
            def __init__(self):
                self.inner = InMemoryRegistryRepository()
                self.failed = False
            def append_audit(self, event):
                if event.resource_id == "reservation-001" and not self.failed:
                    self.failed = True
                    raise RuntimeError("temporary Foundation outage")
                self.inner.append_audit(event)
            def list_audit_events(self, **filters):
                return self.inner.list_audit_events(**filters)

        usage_outbox = UsageOutbox()
        foundation = FailsFirstUsageAppend()
        relay = ReconciliationOutboxRelay(
            outbox_store=MemoryOutbox(), foundation_repository=foundation,
        )
        result = relay.relay_provider_usage_batch(usage_outbox_store=usage_outbox)
        self.assertEqual(result.attempted_count, 2)
        self.assertEqual(result.delivered_count, 1)
        self.assertEqual(result.failed_event_ids, ("provider-usage-001",))
        self.assertEqual(result.pending_count, 1)
        self.assertEqual(result.delivered_total, 1)
        self.assertEqual(len(foundation.inner.audit_events), 1)

        retry = relay.relay_provider_usage_batch(usage_outbox_store=usage_outbox)
        self.assertEqual(retry.attempted_count, 1)
        self.assertEqual(retry.delivered_count, 1)
        self.assertEqual(retry.pending_count, 0)
        self.assertEqual(len(foundation.inner.audit_events), 2)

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
            "cost_basis": "PROVIDER_ESTIMATE", "currency": "USD", "outcome": "usage_settled",
        }
        settlement = guard.settle(
            "reservation-1", business_id="BUS-TIA", actual_units=1,
            actual_cost=Decimal("0"), settled_at=now, cost_basis="PROVIDER_ESTIMATE", audit_event=audit_event,
        )
        self.assertEqual(settlement.status.value, "SETTLED")
        self.assertEqual(settlement.actual_cost_basis, "PROVIDER_ESTIMATE")
        self.assertEqual(guard.pending_provider_usage_audit_outbox()[0]["cost_basis"], "PROVIDER_ESTIMATE")
        self.assertEqual(len(guard.pending_provider_usage_audit_outbox()), 1)
        pending_count, delivered_count, oldest_pending = guard.provider_usage_audit_outbox_health()
        self.assertEqual((pending_count, delivered_count), (1, 0))
        self.assertIsNotNone(oldest_pending)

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
        self.assertEqual(guard.provider_usage_audit_outbox_health(), (0, 1, None))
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
            "cost_basis": "PROVIDER_REPORTED", "currency": "USD", "outcome": "usage_settled",
        }
        guard.settle(
            "reservation-3", business_id="BUS-TIA", actual_units=1,
            actual_cost=Decimal("0"), settled_at=now, cost_basis="PROVIDER_REPORTED", audit_event=event,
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

    def test_provider_usage_outbox_health_is_payload_free_and_counts_pending_age(self):
        connection = sqlite3.connect(":memory:")
        guard = SQLiteProviderUsageGuard(connection)
        pending, delivered, oldest = guard.provider_usage_audit_outbox_health()
        self.assertEqual((pending, delivered, oldest), (0, 0, None))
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


    def test_reconciliation_append_committed_then_response_lost_is_confirmed_before_ack(self):
        outbox = MemoryOutbox()
        committed = InMemoryRegistryRepository()

        class CommitThenRaiseRepository:
            def __init__(self, wrapped):
                self.wrapped = wrapped
                self.raised = False

            def append_audit(self, event):
                self.wrapped.append_audit(event)
                if not self.raised:
                    self.raised = True
                    raise RuntimeError("simulated lost response after durable append")

            def list_audit_events(self, **filters):
                return self.wrapped.list_audit_events(**filters)

        foundation = CommitThenRaiseRepository(committed)
        relay = ReconciliationOutboxRelay(
            outbox_store=outbox, foundation_repository=foundation,
        )

        self.assertEqual(relay.relay_pending(), 1)
        self.assertEqual(len(committed.audit_events), 1)
        self.assertEqual(outbox.pending_audit_outbox(), ())
        self.assertEqual(
            committed.audit_events[0].event_id,
            "tia-reconciliation-outbox:evt-001",
        )
        self.assertEqual(relay.relay_pending(), 0)
        self.assertEqual(len(committed.audit_events), 1)

    def test_reconciliation_append_and_readback_unknown_outcome_stays_pending(self):
        outbox = MemoryOutbox()
        committed = InMemoryRegistryRepository()

        class CommitThenReadbackUnavailable:
            def append_audit(self, event):
                committed.append_audit(event)
                raise RuntimeError("simulated lost append response")

            def list_audit_events(self, **filters):
                raise RuntimeError("simulated read-back outage")

        relay = ReconciliationOutboxRelay(
            outbox_store=outbox,
            foundation_repository=CommitThenReadbackUnavailable(),
        )

        result = relay.relay_batch()
        self.assertEqual(result.attempted_count, 1)
        self.assertEqual(result.delivered_count, 0)
        self.assertEqual(result.failed_event_ids, ("evt-001",))
        self.assertEqual(result.pending_count, 1)
        self.assertEqual(len(committed.audit_events), 1)
        self.assertEqual(len(outbox.pending_audit_outbox()), 1)

        class ReadbackRestored:
            def append_audit(self, event):
                committed.append_audit(event)

            def list_audit_events(self, **filters):
                return committed.list_audit_events(**filters)

        relay.foundation_repository = ReadbackRestored()
        retry = relay.relay_batch()
        self.assertEqual(retry.delivered_count, 1)
        self.assertEqual(retry.pending_count, 0)
        self.assertEqual(len(committed.audit_events), 1)
        self.assertEqual(outbox.pending_audit_outbox(), ())


    def test_duplicate_same_id_foundation_readback_is_ambiguous_and_not_acknowledged(self):
        outbox = MemoryOutbox()
        committed = InMemoryRegistryRepository()
        expected = ReconciliationOutboxRelay._event(outbox.rows[0])
        committed.append_audit(expected)

        class DuplicateReadbackRepository:
            def append_audit(self, event):
                raise RuntimeError("simulated duplicate event ID")

            def list_audit_events(self, **filters):
                events = committed.list_audit_events(**filters)
                return (*events, replace(events[0], outcome="CONFLICT"))

        relay = ReconciliationOutboxRelay(
            outbox_store=outbox,
            foundation_repository=DuplicateReadbackRepository(),
        )

        result = relay.relay_batch()

        self.assertEqual(result.attempted_count, 1)
        self.assertEqual(result.delivered_count, 0)
        self.assertEqual(result.failed_event_ids, ("evt-001",))
        self.assertEqual(result.pending_count, 1)
        self.assertEqual(result.delivered_total, 0)
        self.assertEqual(len(outbox.pending_audit_outbox()), 1)
        self.assertEqual(len(committed.audit_events), 1)


    @staticmethod
    def _provider_usage_fixture():
        return {
            "event_id": "provider-usage-v2-test-001",
            "reservation_id": "reservation-v2-test-001",
            "group_id": "GRP-001",
            "company_id": "COMP-TIA",
            "business_id": "BUS-TIA",
            "actor_id": "tia.agent.discovery",
            "task_id": "TASK-V2-001",
            "correlation_id": "corr-v2-001",
            "provider_id": "search",
            "service_id": "company-search",
            "tool_id": "tia.provider.discovery:search@1",
            "idempotency_key": "attempt-v2-001",
            "payload_digest": "a" * 64,
            "provider_request_id": "opaque-provider-request-token",
            "provider_receipt_ref": "opaque-provider-receipt-token",
            "actual_units": "3",
            "actual_cost": "0.75",
            "cost_basis": "PROVIDER_ESTIMATE",
            "currency": "USD",
            "outcome": "usage_settled",
            "created_at": "2026-12-12T12:00:00+00:00",
            "delivered_at": None,
        }

    @staticmethod
    def _provider_usage_store(entry, *, fail_ack_once=False):
        class UsageOutbox:
            def __init__(self, row, fail):
                self.rows = [dict(row)]
                self.fail_ack_once = fail

            def pending_provider_usage_audit_outbox(self, *, limit=100):
                return tuple(dict(row) for row in self.rows if row["delivered_at"] is None)[:limit]

            def acknowledge_provider_usage_audit_outbox(self, event_id):
                if self.fail_ack_once:
                    self.fail_ack_once = False
                    raise RuntimeError("simulated acknowledgement interruption")
                for row in self.rows:
                    if row["event_id"] == event_id:
                        row["delivered_at"] = "2026-12-12T12:01:00+00:00"
                        return

            def provider_usage_audit_outbox_health(self):
                pending = [row for row in self.rows if row["delivered_at"] is None]
                delivered = [row for row in self.rows if row["delivered_at"] is not None]
                oldest = min((row["created_at"] for row in pending), default=None)
                return (
                    len(pending), len(delivered),
                    datetime.fromisoformat(oldest) if oldest else None,
                )

        return UsageOutbox(entry, fail_ack_once)

    def test_provider_usage_v2_event_uses_receipt_digest_without_raw_provider_tokens(self):
        entry = self._provider_usage_fixture()
        event = ReconciliationOutboxRelay._provider_usage_event(entry)
        reason = json.loads(event.reason)

        self.assertEqual(reason["schema"], "tia.provider_usage.audit.v3")
        self.assertEqual(reason["source_event_id"], entry["event_id"])
        self.assertEqual(reason["attempt_id"], entry["idempotency_key"])
        self.assertEqual(reason["cost_basis"], entry["cost_basis"])
        self.assertEqual(reason["receipt_evidence_digest"],
                         ReconciliationOutboxRelay._provider_usage_receipt_digest(entry))
        self.assertEqual(len(reason["receipt_evidence_digest"]), 64)
        self.assertNotIn(entry["provider_request_id"], event.reason)
        self.assertNotIn(entry["provider_receipt_ref"], event.reason)
        self.assertEqual(event.event_id, f"tia-provider-usage-outbox:{entry['event_id']}")
        self.assertEqual(event.resource_id, entry["reservation_id"])
        self.assertEqual(event.scope_key, f"business:{entry['business_id']}")

    def test_provider_usage_relay_confirms_exact_prior_v2_event_after_basis_upgrade(self):
        entry = self._provider_usage_fixture()
        usage_outbox = self._provider_usage_store(entry)
        foundation = InMemoryRegistryRepository()
        prior_v2 = ReconciliationOutboxRelay._provider_usage_event_legacy_v2(entry)
        foundation.append_audit(prior_v2)
        relay = ReconciliationOutboxRelay(
            outbox_store=MemoryOutbox(), foundation_repository=foundation,
        )
        self.assertEqual(relay.relay_provider_usage_pending(usage_outbox_store=usage_outbox), 1)
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(foundation.audit_events[0], prior_v2)
        self.assertEqual(usage_outbox.pending_provider_usage_audit_outbox(), ())

    def test_provider_usage_relay_confirms_exact_legacy_event_without_rewriting_it(self):
        entry = self._provider_usage_fixture()
        usage_outbox = self._provider_usage_store(entry)
        foundation = InMemoryRegistryRepository()
        legacy_event = ReconciliationOutboxRelay._provider_usage_event_legacy(entry)
        foundation.append_audit(legacy_event)
        relay = ReconciliationOutboxRelay(
            outbox_store=MemoryOutbox(), foundation_repository=foundation,
        )

        self.assertEqual(relay.relay_provider_usage_pending(usage_outbox_store=usage_outbox), 1)
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(foundation.audit_events[0], legacy_event)
        self.assertEqual(usage_outbox.pending_provider_usage_audit_outbox(), ())

    def test_provider_usage_relay_confirms_v2_after_append_then_ack_interruption(self):
        entry = self._provider_usage_fixture()
        usage_outbox = self._provider_usage_store(entry, fail_ack_once=True)
        foundation = InMemoryRegistryRepository()
        relay = ReconciliationOutboxRelay(
            outbox_store=MemoryOutbox(), foundation_repository=foundation,
        )

        with self.assertRaisesRegex(RuntimeError, "acknowledgement interruption"):
            relay.relay_provider_usage_pending(usage_outbox_store=usage_outbox)
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(len(usage_outbox.pending_provider_usage_audit_outbox()), 1)

        self.assertEqual(relay.relay_provider_usage_pending(usage_outbox_store=usage_outbox), 1)
        self.assertEqual(len(foundation.audit_events), 1)
        reason = json.loads(foundation.audit_events[0].reason)
        self.assertEqual(reason["schema"], "tia.provider_usage.audit.v3")
        self.assertNotIn(entry["provider_request_id"], foundation.audit_events[0].reason)
        self.assertNotIn(entry["provider_receipt_ref"], foundation.audit_events[0].reason)
        self.assertEqual(usage_outbox.pending_provider_usage_audit_outbox(), ())

    def test_provider_usage_relay_keeps_conflicting_existing_event_pending(self):
        entry = self._provider_usage_fixture()
        usage_outbox = self._provider_usage_store(entry)
        foundation = InMemoryRegistryRepository()
        legacy_event = ReconciliationOutboxRelay._provider_usage_event_legacy(entry)
        foundation.append_audit(replace(legacy_event, reason="conflicting immutable content"))
        relay = ReconciliationOutboxRelay(
            outbox_store=MemoryOutbox(), foundation_repository=foundation,
        )

        result = relay.relay_provider_usage_batch(usage_outbox_store=usage_outbox)
        self.assertEqual(result.attempted_count, 1)
        self.assertEqual(result.delivered_count, 0)
        self.assertEqual(result.failed_event_ids, (entry["event_id"],))
        self.assertEqual(result.pending_count, 1)
        self.assertEqual(len(foundation.audit_events), 1)
        self.assertEqual(len(usage_outbox.pending_provider_usage_audit_outbox()), 1)


if __name__ == "__main__":
    unittest.main()
