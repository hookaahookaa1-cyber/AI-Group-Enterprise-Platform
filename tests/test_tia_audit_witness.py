from __future__ import annotations

import unittest
from dataclasses import replace

from group_foundation.audit_contract import (
    AppendDisposition,
    ExactEventDisposition,
    ExactEventLookupResult,
    FoundationAuditAppendReceipt,
    FoundationAuditEnvelopeV1,
)
from tia.agents.audit_witness import (
    InMemoryTIAAuditWitnessStore,
    TIAAuditWitnessConflict,
    TIAAuditWitnessCoordinator,
    TIAAuditWitnessHistoryVerifier,
    TIAAuditWitnessUnavailable,
)


class FoundationMemoryPort:
    def __init__(self, witness_store=None):
        self.events = {}
        self.calls = []
        self.lose_append_response_once = False
        self.witness_store = witness_store

    def read_exact(self, expected):
        self.calls.append(("read_exact", expected.source_event_id))
        stored = self.events.get(expected.identity)
        if stored is None:
            return ExactEventLookupResult(
                expected.identity, ExactEventDisposition.NOT_FOUND_COMPLETE,
            )
        disposition = (
            ExactEventDisposition.FOUND_MATCH
            if stored.canonical_immutable_content() == expected.canonical_immutable_content()
            else ExactEventDisposition.FOUND_CONFLICT
        )
        return ExactEventLookupResult(expected.identity, disposition, stored)

    def append(self, envelope, *, transaction_ref=None):
        self.calls.append(("append", envelope.source_event_id))
        if self.witness_store is not None:
            intent_id = f"tia.ec08.witness:v1:{envelope.source_event_id}"
            intent = self.witness_store.read_intent(intent_id)
            if intent is None or intent.state != "PREPARED":
                raise AssertionError("Foundation append must follow durable witness PREPARED")
        self.events[envelope.identity] = envelope
        receipt = FoundationAuditAppendReceipt.for_envelope(
            envelope, AppendDisposition.COMMITTED,
        )
        if self.lose_append_response_once:
            self.lose_append_response_once = False
            raise TimeoutError("simulated lost Foundation append response")
        return receipt


def event(event_id="tia.tool.invoke:v1:00000000-0000-5000-8000-000000000001"):
    return FoundationAuditEnvelopeV1(
        source_system="tia.tool_broker",
        source_event_id=event_id,
        producer_event_name="tia.tool.invoke",
        actor_ref="worker:WORKER-1",
        actor_kind="worker",
        scope_ref="business:BUS-1",
        resource_type="task",
        resource_id="TASK-1",
        outcome="started",
        occurred_at="2026-12-22T12:00:00.000000Z",
        correlation_id="CORR-1",
        policy_class_ref="D05-W1-FND061-001/WITNESS_REQUIRED/INTERNAL_WRITE",
        provenance_refs=("tool_id:TOOL-1", "attempt_id:ATTEMPT-1"),
    )


class TIAAuditWitnessCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.store = InMemoryTIAAuditWitnessStore()
        self.foundation = FoundationMemoryPort(self.store)
        self.coordinator = TIAAuditWitnessCoordinator(self.foundation, self.store)

    def test_prepare_foundation_exact_append_and_committed_receipt_order(self):
        receipt = self.coordinator.deliver(event())
        self.assertEqual(receipt.state, "COMMITTED")
        self.assertEqual(receipt.sequence, 1)
        self.assertEqual(receipt.stream_id, "tia.ec08.tool-invoke.v1")
        self.assertEqual(
            [call[0] for call in self.foundation.calls],
            ["read_exact", "append", "read_exact"],
        )
        intent = self.store.read_intent(receipt.intent_id)
        self.assertEqual(intent.state, "COMMITTED")
        self.assertEqual(self.store.read_head(receipt.stream_id), (1, receipt.event_hash))

    def test_lost_prepare_response_resolves_same_stable_intent(self):
        self.store.lose_prepare_response_once = True
        receipt = self.coordinator.deliver(event())
        self.assertEqual(receipt.state, "COMMITTED")
        self.assertEqual(len(self.store._intents), 1)
        self.assertEqual(self.foundation.events[event().identity].source_event_id, event().source_event_id)

    def test_lost_foundation_append_response_resolves_exact_primary_event(self):
        self.foundation.lose_append_response_once = True
        receipt = self.coordinator.deliver(event())
        self.assertEqual(receipt.state, "COMMITTED")
        self.assertEqual(
            [call[0] for call in self.foundation.calls],
            ["read_exact", "append", "read_exact"],
        )

    def test_lost_finalize_response_resolves_same_committed_intent(self):
        self.store.lose_finalize_response_once = True
        receipt = self.coordinator.deliver(event())
        self.assertEqual(receipt.state, "COMMITTED")
        self.assertEqual(self.store.read_intent(receipt.intent_id).state, "COMMITTED")

    def test_replay_returns_same_receipt_without_reappending_foundation(self):
        first = self.coordinator.deliver(event())
        append_count = sum(call[0] == "append" for call in self.foundation.calls)
        second = self.coordinator.deliver(event())
        self.assertEqual(first, second)
        self.assertEqual(
            sum(call[0] == "append" for call in self.foundation.calls), append_count,
        )

    def test_foundation_conflict_blocks_witness_commit(self):
        original = event()
        self.foundation.events[original.identity] = replace(original, outcome="completed")
        with self.assertRaises(TIAAuditWitnessConflict):
            self.coordinator.deliver(original)
        intent = self.store.read_intent(self.coordinator._intent_id(original))
        self.assertEqual(intent.state, "PREPARED")
        self.assertEqual(self.store.read_head(intent.stream_id)[0], 0)

    def test_committed_witness_without_exact_foundation_event_stays_blocked(self):
        original = event()
        receipt = self.coordinator.deliver(original)
        del self.foundation.events[original.identity]
        with self.assertRaises(TIAAuditWitnessUnavailable):
            self.coordinator.deliver(original)
        self.assertEqual(self.store.read_intent(receipt.intent_id).state, "COMMITTED")

    def test_foundation_unknown_absence_does_not_allow_append_or_finalize(self):
        class UnknownFoundation(FoundationMemoryPort):
            def read_exact(self, expected):
                return ExactEventLookupResult(expected.identity, ExactEventDisposition.UNKNOWN)

        foundation = UnknownFoundation(self.store)
        coordinator = TIAAuditWitnessCoordinator(foundation, self.store)
        with self.assertRaises(TIAAuditWitnessUnavailable):
            coordinator.deliver(event())
        self.assertEqual(foundation.calls, [])
        intent = self.store.read_intent(coordinator._intent_id(event()))
        self.assertEqual(intent.state, "PREPARED")

    def test_external_side_effect_is_accepted_only_with_exact_worker_policy(self):
        external = replace(
            event(),
            policy_class_ref="D05-W1-FND061-001/WITNESS_REQUIRED/EXTERNAL_SIDE_EFFECT",
        )
        receipt = self.coordinator.deliver(external)
        self.assertEqual(receipt.state, "COMMITTED")

    def test_malformed_witness_required_policy_is_rejected(self):
        malformed = replace(
            event(),
            policy_class_ref="D05-W1-FND061-001/WITNESS_REQUIRED/UNRECOGNIZED",
        )
        with self.assertRaisesRegex(ValueError, "exact D05 worker-attributed"):
            self.coordinator.deliver(malformed)

    def test_role_actor_cannot_use_witness_required_worker_disposition(self):
        role_actor = replace(event(), actor_kind="role", actor_ref="role:ROLE-1")
        with self.assertRaisesRegex(ValueError, "exact D05 worker-attributed"):
            self.coordinator.deliver(role_actor)

    def test_read_only_event_is_not_accepted_by_witness_coordinator(self):
        read_only = replace(
            event(),
            policy_class_ref="D05-W1-FND061-001/FOUNDATION_ONLY/READ_ONLY",
        )
        with self.assertRaisesRegex(ValueError, "WITNESS_REQUIRED"):
            self.coordinator.deliver(read_only)

    def test_history_verifier_accepts_complete_committed_chain(self):
        first = self.coordinator.deliver(event())
        second = self.coordinator.deliver(
            event("tia.tool.invoke:v1:00000000-0000-5000-8000-000000000002")
        )
        report = TIAAuditWitnessHistoryVerifier(self.store).verify()
        self.assertTrue(report.integrity_verified)
        self.assertFalse(report.authenticated)
        self.assertFalse(report.completeness_attested)
        self.assertFalse(report.anti_rollback_protected)
        self.assertEqual(report.committed_count, 2)
        self.assertEqual(report.head_sequence, second.sequence)
        self.assertEqual(report.head_hash, second.event_hash)
        self.assertEqual(report.unresolved_prepared_intent_ids, ())

    def test_history_verifier_reports_unresolved_prepared_tail_without_committing_it(self):
        self.store.lose_prepare_response_once = True
        with self.assertRaises(TIAAuditWitnessUnavailable):
            self.coordinator.deliver(event())
        report = TIAAuditWitnessHistoryVerifier(self.store).verify()
        self.assertEqual(report.committed_count, 0)
        self.assertEqual(report.head_sequence, 0)
        self.assertEqual(len(report.unresolved_prepared_intent_ids), 1)

    def test_history_verifier_rejects_missing_committed_record(self):
        self.coordinator.deliver(event())
        class IncompleteStore:
            def list_intents(inner, stream_id):
                return ()
            def read_head(inner, stream_id):
                return self.store.read_head(stream_id)
        with self.assertRaisesRegex(TIAAuditWitnessConflict, "incomplete"):
            TIAAuditWitnessHistoryVerifier(IncompleteStore()).verify()

    def test_history_verifier_rejects_mutated_envelope_or_hash(self):
        self.coordinator.deliver(event())
        class MutatedStore:
            def list_intents(inner, stream_id):
                item = self.store.list_intents(stream_id)[0]
                return (replace(item, envelope_json=item.envelope_json.replace('"started"', '"completed"')),)
            def read_head(inner, stream_id):
                return self.store.read_head(stream_id)
        with self.assertRaises(TIAAuditWitnessConflict):
            TIAAuditWitnessHistoryVerifier(MutatedStore()).verify()

    def test_history_verifier_rejects_head_rollback(self):
        self.coordinator.deliver(event())
        class RolledBackHeadStore:
            def list_intents(inner, stream_id):
                return self.store.list_intents(stream_id)
            def read_head(inner, stream_id):
                return (0, "0" * 64)
        with self.assertRaisesRegex(TIAAuditWitnessConflict, "incomplete"):
            TIAAuditWitnessHistoryVerifier(RolledBackHeadStore()).verify()

    def test_two_events_advance_one_tia_owned_hash_chain(self):
        first = self.coordinator.deliver(event())
        second_event = event("tia.tool.invoke:v1:00000000-0000-5000-8000-000000000002")
        second = self.coordinator.deliver(second_event)
        self.assertEqual((first.sequence, second.sequence), (1, 2))
        self.assertEqual(second.event_hash, self.store.read_head(second.stream_id)[1])
        self.assertEqual(len(self.store._intents), 2)


if __name__ == "__main__":
    unittest.main()
