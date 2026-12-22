"""Synthetic restore/anchor fault model for TIA EC-08 provider conformance.

This module intentionally models the independent monotonic-anchor contract. It is
not a provider adapter, production implementation, or evidence of real restore
safety. Provider-level CP-14..CP-18 and CP-23/24 still require real infrastructure.
"""
from __future__ import annotations

import threading
import unittest
from dataclasses import dataclass


class RestoreConflict(RuntimeError):
    """A restored or divergent domain does not match the independent anchor."""


class RestoreUnknown(RuntimeError):
    """The anchor cannot be read, so recovery cannot establish trusted state."""


class AnchorRollbackRejected(RuntimeError):
    """The monotonic anchor refuses a lower generation."""


@dataclass(frozen=True)
class Head:
    scope_ref: str
    stream_id: str
    epoch: int
    checkpoint_id: str
    sequence: int
    event_hash: str
    generation: int


class MonotonicAnchorModel:
    """Synthetic independent anchor with monotonic generation CAS."""

    def __init__(self, head: Head):
        self._head = head
        self._lock = threading.RLock()
        self.available = True

    def read(self) -> Head:
        with self._lock:
            if not self.available:
                raise RestoreUnknown("anchor unavailable")
            return self._head

    def advance(self, *, expected_generation: int, candidate: Head) -> Head:
        with self._lock:
            if not self.available:
                raise RestoreUnknown("anchor unavailable")
            if self._head.generation != expected_generation:
                raise RestoreConflict("anchor generation CAS conflict")
            if candidate.generation != expected_generation + 1:
                raise RestoreConflict("anchor generation must increase exactly once")
            if (candidate.scope_ref, candidate.stream_id) != (self._head.scope_ref, self._head.stream_id):
                raise RestoreConflict("anchor trust domain cannot change")
            self._head = candidate
            return candidate

    def restore_snapshot(self, snapshot: Head) -> None:
        with self._lock:
            if snapshot.generation < self._head.generation:
                raise AnchorRollbackRejected("independent anchor generation cannot be rolled back")
            if snapshot.generation == self._head.generation and snapshot != self._head:
                raise AnchorRollbackRejected("anchor content cannot be rewritten at the same generation")
            self._head = snapshot


class RestorableDomainModel:
    """Synthetic history/checkpoint domain whose snapshots can be restored."""

    def __init__(self, head: Head):
        self.head = head

    def snapshot(self) -> Head:
        return self.head

    def restore(self, snapshot: Head) -> None:
        self.head = snapshot


class RestoreGuardModel:
    """Fail-closed reconciliation of history and checkpoint heads to anchor."""

    def __init__(self, anchor: MonotonicAnchorModel, history: RestorableDomainModel,
                 checkpoint: RestorableDomainModel):
        self.anchor = anchor
        self.history = history
        self.checkpoint = checkpoint

    def reconcile(self) -> Head:
        trusted = self.anchor.read()
        if self.history.head != trusted:
            raise RestoreConflict("witness history is behind or divergent from independent anchor")
        if self.checkpoint.head != trusted:
            raise RestoreConflict("checkpoint authority is behind or divergent from independent anchor")
        return trusted


class TIAEC08SyntheticRestoreAnchorTests(unittest.TestCase):
    def setUp(self):
        self.old = Head(
            "business:BUS-1", "tia.ec08.tool-invoke.v1", 1,
            "TIA-CHK-1", 4, "a" * 64, 7,
        )
        self.current = Head(
            "business:BUS-1", "tia.ec08.tool-invoke.v1", 1,
            "TIA-CHK-2", 9, "b" * 64, 8,
        )
        self.anchor = MonotonicAnchorModel(self.current)
        self.history = RestorableDomainModel(self.current)
        self.checkpoint = RestorableDomainModel(self.current)
        self.guard = RestoreGuardModel(self.anchor, self.history, self.checkpoint)

    def test_cp14_witness_history_restore_behind_anchor_is_blocked(self):
        self.history.restore(self.old)
        with self.assertRaisesRegex(RestoreConflict, "witness history"):
            self.guard.reconcile()

    def test_cp15_checkpoint_restore_behind_anchor_is_blocked(self):
        self.checkpoint.restore(self.old)
        with self.assertRaisesRegex(RestoreConflict, "checkpoint authority"):
            self.guard.reconcile()

    def test_cp16_joint_restore_behind_anchor_is_still_detected(self):
        self.history.restore(self.old)
        self.checkpoint.restore(self.old)
        with self.assertRaises(RestoreConflict):
            self.guard.reconcile()

    def test_cp17_anchor_unavailable_keeps_recovery_unknown(self):
        self.history.restore(self.old)
        self.checkpoint.restore(self.old)
        self.anchor.available = False
        with self.assertRaises(RestoreUnknown):
            self.guard.reconcile()

    def test_cp23_anchor_restore_credential_cannot_lower_or_rewrite_generation(self):
        with self.assertRaises(AnchorRollbackRejected):
            self.anchor.restore_snapshot(self.old)
        same_generation_fork = Head(
            self.current.scope_ref, self.current.stream_id, self.current.epoch,
            "TIA-CHK-ADMIN-REWRITE", self.current.sequence,
            "f" * 64, self.current.generation,
        )
        with self.assertRaises(AnchorRollbackRejected):
            self.anchor.restore_snapshot(same_generation_fork)
        self.assertEqual(self.anchor.read(), self.current)

    def test_anchor_generation_cas_has_one_winner_under_competing_successors(self):
        candidates = (
            Head(self.current.scope_ref, self.current.stream_id, 1, "TIA-CHK-A", 10, "c" * 64, 9),
            Head(self.current.scope_ref, self.current.stream_id, 1, "TIA-CHK-B", 10, "d" * 64, 9),
        )
        barrier = threading.Barrier(2)
        outcomes = []
        lock = threading.Lock()

        def advance(candidate):
            barrier.wait()
            try:
                self.anchor.advance(expected_generation=self.current.generation, candidate=candidate)
                result = "committed"
            except RestoreConflict:
                result = "conflict"
            with lock:
                outcomes.append(result)

        threads = [threading.Thread(target=advance, args=(candidate,)) for candidate in candidates]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=5)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertCountEqual(outcomes, ["committed", "conflict"])

    def test_cp18_divergent_heads_are_quarantined_not_selected(self):
        divergent = Head(
            self.current.scope_ref, self.current.stream_id, 1,
            "TIA-CHK-FORK", 9, "e" * 64, 8,
        )
        self.history.restore(divergent)
        with self.assertRaisesRegex(RestoreConflict, "witness history"):
            self.guard.reconcile()


if __name__ == "__main__":
    unittest.main()
