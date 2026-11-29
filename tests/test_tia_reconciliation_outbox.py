"""Tests for idempotent TIA reconciliation audit outbox delivery."""
import unittest

from group_foundation.errors import DuplicateRecordError
from group_foundation.repository import InMemoryRegistryRepository
from tia.agents.reconciliation_outbox import ReconciliationOutboxRelay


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

    def pending_audit_outbox(self, *, limit=100):
        return tuple(dict(row) for row in self.rows if row["delivered_at"] is None)[:limit]

    def acknowledge_audit_outbox(self, event_id):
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

    def test_conflicting_existing_event_is_not_acknowledged(self):
        outbox = MemoryOutbox()
        foundation = InMemoryRegistryRepository()
        expected = ReconciliationOutboxRelay._event(outbox.rows[0])
        from dataclasses import replace
        foundation.append_audit(replace(expected, outcome="CONFLICT"))

        relay = ReconciliationOutboxRelay(
            outbox_store=outbox, foundation_repository=foundation,
        )
        with self.assertRaisesRegex(RuntimeError, "not confirmed"):
            relay.relay_pending()
        self.assertEqual(len(outbox.pending_audit_outbox()), 1)


if __name__ == "__main__":
    unittest.main()
