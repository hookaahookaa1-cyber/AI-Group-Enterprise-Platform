from __future__ import annotations
import threading
import unittest
from dataclasses import replace
from tia.agents.audit_witness_history import TIAWitnessTrustedCheckpoint
from tia.agents.audit_witness_checkpoint import InMemoryTIAWitnessCheckpointStore, TIAWitnessCheckpointAttestation, TIAWitnessCheckpointConflict
from dataclasses import dataclass

@dataclass
class _FaultPlan:
    fail_next_read: bool = False
    lose_next_checkpoint_ack: bool = False
    fail_next_checkpoint_before_commit: bool = False
    lose_next_epoch_ack: bool = False
    fail_next_epoch_before_commit: bool = False

class TIAWitnessCheckpointFaultHarness:
    def __init__(self, inner):
        self.inner = inner
        self.faults = _FaultPlan()

    def read_checkpoint(self, scope_ref, stream_id):
        if self.faults.fail_next_read:
            self.faults.fail_next_read = False
            raise ConnectionError("injected authoritative read failure")
        return self.inner.read_checkpoint(scope_ref, stream_id)

    def advance_checkpoint(self, *, expected, candidate):
        if self.faults.fail_next_checkpoint_before_commit:
            self.faults.fail_next_checkpoint_before_commit = False
            raise ConnectionError("injected failure before commit")
        result = self.inner.advance_checkpoint(expected=expected, candidate=candidate)
        if self.faults.lose_next_checkpoint_ack:
            self.faults.lose_next_checkpoint_ack = False
            raise TimeoutError("injected lost acknowledgement after commit")
        return result

    def advance_epoch(self, *, expected, transition, target):
        if self.faults.fail_next_epoch_before_commit:
            self.faults.fail_next_epoch_before_commit = False
            raise ConnectionError("injected epoch failure before commit")
        result = self.inner.advance_epoch(expected=expected, transition=transition, target=target)
        if self.faults.lose_next_epoch_ack:
            self.faults.lose_next_epoch_ack = False
            raise TimeoutError("injected lost epoch acknowledgement after commit")
        return result

    def __getattr__(self, name):
        return getattr(self.inner, name)

def checkpoint(checkpoint_id="CHK-1", sequence=1, event_hash="a" * 64):
    return TIAWitnessTrustedCheckpoint(checkpoint_id=checkpoint_id, scope_ref="business:BUS-1", stream_id="tia.ec08.tool-invoke.v1", epoch=1, sequence=sequence, event_hash=event_hash)

def candidate(expected, checkpoint_id, event_hash):
    return TIAWitnessCheckpointAttestation(schema_version=1, checkpoint_id=checkpoint_id, scope_ref=expected.scope_ref, stream_id=expected.stream_id, epoch=expected.epoch, sequence=expected.sequence + 1, event_hash=event_hash, manifest_digest="b" * 64, previous_checkpoint_id=expected.checkpoint_id, previous_sequence=expected.sequence, previous_hash=expected.event_hash, issued_at="2026-12-22T15:00:00Z", signing_key_id="test-key", signature_algorithm="ed25519-v1", signature=b"x" * 64)

class TIAWitnessCheckpointFaultHarnessTests(unittest.TestCase):
    def setUp(self):
        self.genesis = checkpoint()
        self.inner = InMemoryTIAWitnessCheckpointStore(self.genesis)
        self.store = TIAWitnessCheckpointFaultHarness(self.inner)

    def test_lost_ack_is_distinguishable_from_failure_before_commit(self):
        item = candidate(self.genesis, "CHK-2", "c" * 64)
        self.store.faults.lose_next_checkpoint_ack = True
        with self.assertRaises(TimeoutError):
            self.store.advance_checkpoint(expected=self.genesis, candidate=item)
        self.assertEqual(self.store.read_checkpoint(self.genesis.scope_ref, self.genesis.stream_id), item.trusted_checkpoint())
        self.assertEqual(self.store.advance_checkpoint(expected=self.genesis, candidate=item), item)

    def test_failure_before_commit_leaves_prior_head_unchanged(self):
        item = candidate(self.genesis, "CHK-2", "c" * 64)
        self.store.faults.fail_next_checkpoint_before_commit = True
        with self.assertRaises(ConnectionError):
            self.store.advance_checkpoint(expected=self.genesis, candidate=item)
        self.assertEqual(self.store.read_checkpoint(self.genesis.scope_ref, self.genesis.stream_id), self.genesis)

    def test_unavailable_read_is_one_shot_and_does_not_mutate(self):
        self.store.faults.fail_next_read = True
        with self.assertRaises(ConnectionError):
            self.store.read_checkpoint(self.genesis.scope_ref, self.genesis.stream_id)
        self.assertEqual(self.store.read_checkpoint(self.genesis.scope_ref, self.genesis.stream_id), self.genesis)

    def test_concurrent_distinct_successors_have_exactly_one_winner(self):
        items = (candidate(self.genesis, "CHK-A", "c" * 64), candidate(self.genesis, "CHK-B", "d" * 64))
        barrier, outcomes, lock = threading.Barrier(2), [], threading.Lock()
        def advance(item):
            barrier.wait()
            try:
                result = self.store.advance_checkpoint(expected=self.genesis, candidate=item)
                outcome = ("committed", result.checkpoint_id)
            except TIAWitnessCheckpointConflict:
                outcome = ("conflict", item.checkpoint_id)
            with lock:
                outcomes.append(outcome)
        threads = [threading.Thread(target=advance, args=(item,)) for item in items]
        for thread in threads: thread.start()
        for thread in threads: thread.join(timeout=5)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(sum(kind == "committed" for kind, _ in outcomes), 1)
        self.assertEqual(sum(kind == "conflict" for kind, _ in outcomes), 1)


    def test_epoch_transition_lost_ack_retains_exact_target(self):
        from types import SimpleNamespace
        expected = self.genesis
        transition = SimpleNamespace(
            transition_id="EPOCH-2", scope_ref=expected.scope_ref,
            stream_id=expected.stream_id, prior_epoch=expected.epoch,
            prior_checkpoint_id=expected.checkpoint_id,
            prior_sequence=expected.sequence, prior_hash=expected.event_hash,
        )
        target = TIAWitnessTrustedCheckpoint(
            checkpoint_id=transition.transition_id,
            scope_ref=expected.scope_ref, stream_id=expected.stream_id,
            epoch=expected.epoch + 1, sequence=0, event_hash=expected.event_hash,
        )
        self.store.faults.lose_next_epoch_ack = True
        with self.assertRaises(TimeoutError):
            self.store.advance_epoch(expected=expected, transition=transition, target=target)
        self.assertEqual(self.store.read_checkpoint(expected.scope_ref, expected.stream_id), target)
        self.assertEqual(self.store.advance_epoch(expected=expected, transition=transition, target=target), target)

    def test_epoch_failure_before_commit_preserves_prior_head(self):
        from types import SimpleNamespace
        expected = self.genesis
        transition = SimpleNamespace(
            transition_id="EPOCH-2", scope_ref=expected.scope_ref,
            stream_id=expected.stream_id, prior_epoch=expected.epoch,
            prior_checkpoint_id=expected.checkpoint_id,
            prior_sequence=expected.sequence, prior_hash=expected.event_hash,
        )
        target = TIAWitnessTrustedCheckpoint(
            checkpoint_id=transition.transition_id,
            scope_ref=expected.scope_ref, stream_id=expected.stream_id,
            epoch=expected.epoch + 1, sequence=0, event_hash=expected.event_hash,
        )
        self.store.faults.fail_next_epoch_before_commit = True
        with self.assertRaises(ConnectionError):
            self.store.advance_epoch(expected=expected, transition=transition, target=target)
        self.assertEqual(self.store.read_checkpoint(expected.scope_ref, expected.stream_id), expected)

    def test_same_identity_with_changed_content_is_conflict(self):
        original = candidate(self.genesis, "CHK-2", "c" * 64)
        self.store.advance_checkpoint(expected=self.genesis, candidate=original)
        with self.assertRaises(TIAWitnessCheckpointConflict):
            self.store.advance_checkpoint(expected=self.genesis, candidate=replace(original, event_hash="d" * 64))


    def test_concurrent_distinct_epoch_transitions_have_exactly_one_winner(self):
        from types import SimpleNamespace

        expected = self.genesis
        transitions = (
            SimpleNamespace(
                transition_id="EPOCH-A", scope_ref=expected.scope_ref,
                stream_id=expected.stream_id, prior_epoch=expected.epoch,
                prior_checkpoint_id=expected.checkpoint_id,
                prior_sequence=expected.sequence, prior_hash=expected.event_hash,
                reason_code="KEY_ROTATION",
            ),
            SimpleNamespace(
                transition_id="EPOCH-B", scope_ref=expected.scope_ref,
                stream_id=expected.stream_id, prior_epoch=expected.epoch,
                prior_checkpoint_id=expected.checkpoint_id,
                prior_sequence=expected.sequence, prior_hash=expected.event_hash,
                reason_code="KEY_ROTATION",
            ),
        )
        targets = tuple(
            TIAWitnessTrustedCheckpoint(
                checkpoint_id=transition.transition_id,
                scope_ref=expected.scope_ref, stream_id=expected.stream_id,
                epoch=expected.epoch + 1, sequence=0,
                event_hash=expected.event_hash,
            )
            for transition in transitions
        )
        barrier, outcomes, lock = threading.Barrier(2), [], threading.Lock()

        def advance(transition, target):
            barrier.wait()
            try:
                result = self.store.advance_epoch(
                    expected=expected, transition=transition, target=target,
                )
                outcome = ("committed", result.checkpoint_id)
            except TIAWitnessCheckpointConflict:
                outcome = ("conflict", transition.transition_id)
            with lock:
                outcomes.append(outcome)

        threads = [
            threading.Thread(target=advance, args=pair)
            for pair in zip(transitions, targets)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=5)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(sum(kind == "committed" for kind, _ in outcomes), 1)
        self.assertEqual(sum(kind == "conflict" for kind, _ in outcomes), 1)
        winner = next(value for kind, value in outcomes if kind == "committed")
        self.assertEqual(
            self.store.read_checkpoint(expected.scope_ref, expected.stream_id),
            next(target for target in targets if target.checkpoint_id == winner),
        )

    def test_epoch_transition_identity_with_changed_content_is_conflict(self):
        from types import SimpleNamespace

        expected = self.genesis
        transition = SimpleNamespace(
            transition_id="EPOCH-STABLE", scope_ref=expected.scope_ref,
            stream_id=expected.stream_id, prior_epoch=expected.epoch,
            prior_checkpoint_id=expected.checkpoint_id,
            prior_sequence=expected.sequence, prior_hash=expected.event_hash,
            reason_code="KEY_ROTATION",
        )
        target = TIAWitnessTrustedCheckpoint(
            checkpoint_id=transition.transition_id,
            scope_ref=expected.scope_ref, stream_id=expected.stream_id,
            epoch=expected.epoch + 1, sequence=0, event_hash=expected.event_hash,
        )
        self.store.advance_epoch(expected=expected, transition=transition, target=target)
        altered = SimpleNamespace(
            transition_id=transition.transition_id, scope_ref=transition.scope_ref,
            stream_id=transition.stream_id, prior_epoch=transition.prior_epoch,
            prior_checkpoint_id=transition.prior_checkpoint_id,
            prior_sequence=transition.prior_sequence, prior_hash=transition.prior_hash,
            reason_code="EMERGENCY_RECOVERY",
        )
        with self.assertRaises(TIAWitnessCheckpointConflict):
            self.store.advance_epoch(expected=expected, transition=altered, target=target)
        self.assertEqual(
            self.store.read_checkpoint(expected.scope_ref, expected.stream_id), target,
        )

if __name__ == "__main__":
    unittest.main()
