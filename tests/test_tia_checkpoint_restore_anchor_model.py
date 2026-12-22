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


@dataclass(frozen=True)
class HistorySliceModel:
    """Synthetic signed-range result; completeness is checked against a trusted anchor."""
    first_sequence: int
    entries: tuple[tuple[int, str], ...]
    reported_head: Head

    def verify_complete_against(self, trusted: Head) -> None:
        if self.reported_head != trusted:
            raise RestoreConflict("history head differs from independently trusted anchor")
        expected = self.first_sequence
        for sequence, _event_hash in self.entries:
            if sequence != expected:
                raise RestoreConflict("authenticated history contains an omitted suffix or sequence gap")
            expected += 1
        if expected - 1 != trusted.sequence:
            raise RestoreConflict("authenticated history does not reach trusted anchor sequence")
        if not self.entries or self.entries[-1][1] != trusted.event_hash:
            raise RestoreConflict("authenticated history terminal hash differs from trusted anchor")


class TrustStateUnknown(RestoreUnknown):
    """Revocation/trust source is unavailable or too stale to authorize new state."""


@dataclass(frozen=True)
class TrustStateSnapshotModel:
    version: int
    revoked_key_ids: frozenset[str]
    available: bool = True

    def require_fresh_key(self, key_id: str, *, minimum_version: int) -> None:
        if not self.available or self.version < minimum_version:
            raise TrustStateUnknown("revocation state is unavailable or stale")
        if key_id in self.revoked_key_ids:
            raise RestoreConflict("checkpoint signing key is revoked")


class ReadBackModel:
    """Synthetic primary/replica read model; replica reads are never authoritative."""
    def __init__(self, primary: Head, replica: Head):
        self.primary = primary
        self.replica = replica

    def require_exact_primary_readback(self, candidate: Head, *, source: str) -> Head:
        if source != "primary":
            raise RestoreUnknown("non-primary read-back cannot establish COMMITTED")
        if self.primary != candidate:
            raise RestoreUnknown("authoritative primary read-back does not match candidate")
        return self.primary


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


    def test_cp19_authenticated_history_omitted_suffix_is_rejected(self):
        # The reported local head looks current, but sequence 8 is omitted.
        truncated = HistorySliceModel(
            first_sequence=5,
            entries=((5, "x" * 64), (6, "y" * 64), (7, "z" * 64), (9, self.current.event_hash)),
            reported_head=self.current,
        )
        with self.assertRaisesRegex(RestoreConflict, "omitted suffix"):
            truncated.verify_complete_against(self.current)

    def test_cp20_unavailable_or_stale_revocation_state_blocks_checkpoint(self):
        unavailable = TrustStateSnapshotModel(version=9, revoked_key_ids=frozenset(), available=False)
        stale = TrustStateSnapshotModel(version=4, revoked_key_ids=frozenset())
        for snapshot in (unavailable, stale):
            with self.subTest(snapshot=snapshot), self.assertRaises(TrustStateUnknown):
                snapshot.require_fresh_key("history-key-1", minimum_version=9)

    def test_cp20_revoked_key_cannot_authorize_checkpoint(self):
        revoked = TrustStateSnapshotModel(version=9, revoked_key_ids=frozenset({"history-key-1"}))
        with self.assertRaisesRegex(RestoreConflict, "revoked"):
            revoked.require_fresh_key("history-key-1", minimum_version=9)

    def test_cp22_stale_replica_read_cannot_establish_commit(self):
        candidate = self.current
        stale = ReadBackModel(primary=self.old, replica=self.old)
        with self.assertRaisesRegex(RestoreUnknown, "non-primary"):
            stale.require_exact_primary_readback(candidate, source="replica")
        with self.assertRaisesRegex(RestoreUnknown, "does not match"):
            stale.require_exact_primary_readback(candidate, source="primary")

        # Only an exact authoritative primary read-back may establish COMMITTED.
        stale.primary = candidate
        self.assertEqual(stale.require_exact_primary_readback(candidate, source="primary"), candidate)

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
