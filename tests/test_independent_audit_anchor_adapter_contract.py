"""Provider-neutral conformance contract for independent audit-anchor adapters.

The in-memory backend and HMAC receipt signer are deterministic test fakes.
They specify required semantics; they are not production storage or cryptography.
"""
import hashlib
import hmac
import json
import threading
import unittest
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4


class AnchorConflict(Exception):
    pass


class AnchorReceiptRejected(Exception):
    pass


class AnchorHistoryRejected(Exception):
    pass


@dataclass(frozen=True)
class Checkpoint:
    schema_version: int
    group_id: str
    company_id: str
    business_id: str
    stream_id: str
    stream_epoch: str
    sequence: int
    event_hash: str
    previous_anchor_ref: str | None
    idempotency_key: str


@dataclass(frozen=True)
class FakeReceipt:
    anchor_ref: str
    checkpoint_digest: str
    key_id: str
    anchored_at: str
    stream_id: str
    stream_epoch: str
    sequence: int
    previous_anchor_ref: str | None
    signature: str


class FakeReceiptKey:
    def __init__(self, key_id, secret, state="active"):
        self.key_id = key_id
        self.secret = secret.encode()
        self.state = state


class FakeReceiptKeyRing:
    """Test-only HMAC receipt signer. Never use for production credentials."""

    def __init__(self):
        self.keys = {"receipt-test-key-1": FakeReceiptKey("receipt-test-key-1", "fake-anchor-secret")}
        self.active_key_id = "receipt-test-key-1"

    @staticmethod
    def canonical(checkpoint):
        return json.dumps(checkpoint.__dict__, sort_keys=True, separators=(",", ":"))

    def rotate(self, key_id, secret):
        if key_id in self.keys:
            raise ValueError("key ID must be unique")
        self.keys[self.active_key_id].state = "verify_only"
        self.keys[key_id] = FakeReceiptKey(key_id, secret)
        self.active_key_id = key_id

    def sign(self, checkpoint, anchor_ref, anchored_at):
        key = self.keys[self.active_key_id]
        digest = hashlib.sha256(self.canonical(checkpoint).encode()).hexdigest()
        fields = (anchor_ref, digest, key.key_id, anchored_at, checkpoint.stream_id,
                  checkpoint.stream_epoch, str(checkpoint.sequence), checkpoint.previous_anchor_ref or "")
        material = "|".join(fields).encode()
        signature = hmac.new(key.secret, material, hashlib.sha256).hexdigest()
        return FakeReceipt(anchor_ref, digest, key.key_id, anchored_at, checkpoint.stream_id,
                           checkpoint.stream_epoch, checkpoint.sequence, checkpoint.previous_anchor_ref, signature)

    def verify(self, checkpoint, receipt):
        key = self.keys.get(receipt.key_id)
        if key is None or key.state == "revoked":
            raise AnchorReceiptRejected("unknown or revoked receipt key")
        if key.state not in ("active", "verify_only"):
            raise AnchorReceiptRejected("receipt key is not trusted for verification")
        if (receipt.stream_id, receipt.stream_epoch, receipt.sequence, receipt.previous_anchor_ref) != (checkpoint.stream_id, checkpoint.stream_epoch, checkpoint.sequence, checkpoint.previous_anchor_ref):
            raise AnchorReceiptRejected("receipt stream/sequence binding mismatch")
        digest = hashlib.sha256(self.canonical(checkpoint).encode()).hexdigest()
        if not hmac.compare_digest(digest, receipt.checkpoint_digest):
            raise AnchorReceiptRejected("checkpoint digest mismatch")
        fields = (receipt.anchor_ref, digest, receipt.key_id, receipt.anchored_at, receipt.stream_id,
                  receipt.stream_epoch, str(receipt.sequence), receipt.previous_anchor_ref or "")
        material = "|".join(fields).encode()
        expected = hmac.new(key.secret, material, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, receipt.signature):
            raise AnchorReceiptRejected("receipt signature mismatch")
        return True


class FakeIndependentAnchorAdapter:
    """Append-only in-memory test adapter with idempotent, monotonic semantics."""

    def __init__(self, key_ring=None, clock=None):
        self.key_ring = key_ring or FakeReceiptKeyRing()
        self.clock = clock or (lambda: datetime(2026, 11, 30, 12, tzinfo=timezone.utc))
        self._records = {}
        self._checkpoint_records = {}
        self._idempotency = {}
        self._lock = threading.Lock()
        self.fail_after_commit_once = False

    @staticmethod
    def _stream_key(checkpoint):
        return (checkpoint.group_id, checkpoint.company_id, checkpoint.business_id,
                checkpoint.stream_id, checkpoint.stream_epoch)

    def append_checkpoint(self, checkpoint):
        if not checkpoint.idempotency_key:
            raise ValueError("idempotency key is required")
        stream = self._stream_key(checkpoint)
        canonical = self.key_ring.canonical(checkpoint)
        request_digest = hashlib.sha256(canonical.encode()).hexdigest()
        with self._lock:
            idem_key = (stream, checkpoint.idempotency_key)
            previous_request = self._idempotency.get(idem_key)
            if previous_request is not None:
                old_digest, old_receipt = previous_request
                if old_digest != request_digest:
                    raise AnchorConflict("idempotency key reused with different checkpoint")
                return old_receipt

            history = self._records.setdefault(stream, {})
            checkpoint_history = self._checkpoint_records.setdefault(stream, {})
            latest_sequence = max(history, default=0)
            if checkpoint.sequence != latest_sequence + 1:
                raise AnchorConflict("checkpoint sequence is not the next sequence")
            expected_previous = history[latest_sequence].anchor_ref if latest_sequence else None
            if checkpoint.previous_anchor_ref != expected_previous:
                raise AnchorConflict("previous anchor reference mismatch")
            if len(checkpoint.event_hash) != 64 or any(ch not in "0123456789abcdef" for ch in checkpoint.event_hash):
                raise ValueError("event hash must be lowercase SHA-256 hex")

            now = self.clock().astimezone(timezone.utc).isoformat()
            receipt = self.key_ring.sign(checkpoint, uuid4().hex, now)
            history[checkpoint.sequence] = receipt
            checkpoint_history[checkpoint.sequence] = checkpoint
            self._idempotency[idem_key] = (request_digest, receipt)
            fail_after_commit = self.fail_after_commit_once
            self.fail_after_commit_once = False

        if fail_after_commit:
            raise TimeoutError("simulated timeout after durable append")
        return receipt

    def verify_history(self, *, group_id, company_id, business_id, stream_id, stream_epoch,
                       trusted_sequence=0, trusted_anchor_ref=None):
        stream = (group_id, company_id, business_id, stream_id, stream_epoch)
        receipts = self._records.get(stream, {})
        checkpoints = self._checkpoint_records.get(stream, {})
        if sorted(receipts) != list(range(1, len(receipts) + 1)):
            raise AnchorHistoryRejected("anchor history has a gap or reordered sequence")
        previous_ref = None
        for sequence in sorted(receipts):
            checkpoint = checkpoints.get(sequence)
            receipt = receipts[sequence]
            if checkpoint is None:
                raise AnchorHistoryRejected("checkpoint metadata is missing")
            if checkpoint.previous_anchor_ref != previous_ref:
                raise AnchorHistoryRejected("checkpoint chain linkage mismatch")
            try:
                self.key_ring.verify(checkpoint, receipt)
            except AnchorReceiptRejected as exc:
                raise AnchorHistoryRejected(str(exc)) from exc
            previous_ref = receipt.anchor_ref
        latest_sequence = max(receipts, default=0)
        if latest_sequence < trusted_sequence:
            raise AnchorHistoryRejected("anchor history is behind trusted high-water mark")
        if trusted_sequence:
            trusted = receipts.get(trusted_sequence)
            if trusted is None or trusted.anchor_ref != trusted_anchor_ref:
                raise AnchorHistoryRejected("trusted checkpoint is missing or replaced")
        return latest_sequence, previous_ref

    def read_checkpoint(self, checkpoint):
        stream = self._stream_key(checkpoint)
        return self._records.get(stream, {}).get(checkpoint.sequence)

    def read_latest_checkpoint(self, *, group_id, company_id, business_id, stream_id, stream_epoch):
        stream = (group_id, company_id, business_id, stream_id, stream_epoch)
        history = self._records.get(stream, {})
        return history[max(history)] if history else None

    def list_checkpoint_history(self, *, group_id, company_id, business_id, stream_id,
                                stream_epoch, after_sequence=0, limit=100):
        stream = (group_id, company_id, business_id, stream_id, stream_epoch)
        history = self._records.get(stream, {})
        return tuple(history[n] for n in sorted(history) if n > after_sequence)[:limit]


class IndependentAuditAnchorAdapterContractTests(unittest.TestCase):
    def setUp(self):
        self.clock_value = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
        self.adapter = FakeIndependentAnchorAdapter(clock=lambda: self.clock_value)
        self.scope = dict(group_id="G-TIA", company_id="C-TIA", business_id="B-TRADE",
                          stream_id="group-tool-audit", stream_epoch="epoch-1")

    def checkpoint(self, sequence, previous=None, *, idem=None, event_hash=None, **scope):
        return Checkpoint(
            schema_version=1, **(self.scope | scope), sequence=sequence,
            event_hash=event_hash or hashlib.sha256(f"event-{sequence}".encode()).hexdigest(),
            previous_anchor_ref=previous, idempotency_key=idem or f"idem-{sequence}",
        )

    def test_append_readback_and_receipt_verification_bind_exact_checkpoint(self):
        cp = self.checkpoint(1)
        receipt = self.adapter.append_checkpoint(cp)
        self.assertEqual(receipt, self.adapter.read_checkpoint(cp))
        self.assertTrue(self.adapter.key_ring.verify(cp, receipt))
        self.assertEqual(receipt, self.adapter.read_latest_checkpoint(**self.scope))

    def test_prior_checkpoint_history_is_preserved_after_later_appends(self):
        first = self.adapter.append_checkpoint(self.checkpoint(1))
        self.adapter.append_checkpoint(self.checkpoint(2, first.anchor_ref))
        history = self.adapter.list_checkpoint_history(**self.scope)
        self.assertEqual((first,), history[:1])
        self.assertEqual((1, 2), tuple(
            next(n for n, r in enumerate(history, 1) if r.anchor_ref == item.anchor_ref)
            for item in history
        ))

    def test_sequence_gaps_and_reordered_checkpoints_are_rejected(self):
        with self.assertRaises(AnchorConflict):
            self.adapter.append_checkpoint(self.checkpoint(2))
        first = self.adapter.append_checkpoint(self.checkpoint(1))
        with self.assertRaises(AnchorConflict):
            self.adapter.append_checkpoint(self.checkpoint(1, idem="different-idem"))
        with self.assertRaises(AnchorConflict):
            self.adapter.append_checkpoint(self.checkpoint(3, first.anchor_ref))

    def test_idempotent_retry_returns_original_receipt_without_duplicate_history(self):
        cp = self.checkpoint(1)
        first = self.adapter.append_checkpoint(cp)
        replay = self.adapter.append_checkpoint(cp)
        self.assertEqual(first, replay)
        self.assertEqual(1, len(self.adapter.list_checkpoint_history(**self.scope)))

    def test_same_idempotency_key_with_different_payload_is_rejected(self):
        first = self.checkpoint(1)
        self.adapter.append_checkpoint(first)
        conflicting = self.checkpoint(1, idem=first.idempotency_key,
                                       event_hash=hashlib.sha256(b"different").hexdigest())
        with self.assertRaises(AnchorConflict):
            self.adapter.append_checkpoint(conflicting)

    def test_timeout_after_commit_is_resolved_by_idempotent_retry(self):
        cp = self.checkpoint(1)
        self.adapter.fail_after_commit_once = True
        with self.assertRaises(TimeoutError):
            self.adapter.append_checkpoint(cp)
        recovered = self.adapter.append_checkpoint(cp)
        self.assertEqual(recovered, self.adapter.read_checkpoint(cp))
        self.assertEqual(1, len(self.adapter.list_checkpoint_history(**self.scope)))

    def test_concurrent_writers_accept_only_one_checkpoint_for_same_sequence(self):
        barrier = threading.Barrier(3)
        results, errors = [], []
        def writer():
            cp = self.checkpoint(1, idem="concurrent-same-sequence")
            barrier.wait()
            try:
                results.append(self.adapter.append_checkpoint(cp))
            except Exception as exc:
                errors.append(exc)
        threads = [threading.Thread(target=writer) for _ in range(2)]
        for thread in threads:
            thread.start()
        barrier.wait()
        for thread in threads:
            thread.join()
        self.assertEqual(2, len(results))
        self.assertEqual(results[0], results[1])
        self.assertEqual([], errors)
        self.assertEqual(1, len(self.adapter.list_checkpoint_history(**self.scope)))

    def test_receipt_tampering_wrong_key_and_revoked_key_fail_closed(self):
        cp = self.checkpoint(1)
        receipt = self.adapter.append_checkpoint(cp)
        tampered = FakeReceipt(receipt.anchor_ref, "0" * 64, receipt.key_id,
                               receipt.anchored_at, receipt.stream_id, receipt.stream_epoch,
                               receipt.sequence, receipt.previous_anchor_ref, receipt.signature)
        with self.assertRaises(AnchorReceiptRejected):
            self.adapter.key_ring.verify(cp, tampered)
        wrong_key = FakeReceipt(receipt.anchor_ref, receipt.checkpoint_digest,
                                "unknown-key", receipt.anchored_at, receipt.stream_id,
                                receipt.stream_epoch, receipt.sequence,
                                receipt.previous_anchor_ref, receipt.signature)
        with self.assertRaises(AnchorReceiptRejected):
            self.adapter.key_ring.verify(cp, wrong_key)
        self.adapter.key_ring.keys[receipt.key_id].state = "revoked"
        with self.assertRaises(AnchorReceiptRejected):
            self.adapter.key_ring.verify(cp, receipt)

    def test_scope_and_stream_epoch_are_isolated(self):
        cp = self.checkpoint(1)
        receipt = self.adapter.append_checkpoint(cp)
        other_scope = self.checkpoint(1, stream_epoch="epoch-2")
        other_receipt = self.adapter.append_checkpoint(other_scope)
        self.assertNotEqual(receipt.anchor_ref, other_receipt.anchor_ref)
        self.assertEqual(receipt, self.adapter.read_checkpoint(cp))
        self.assertEqual(other_receipt, self.adapter.read_checkpoint(other_scope))


    def test_history_verifier_detects_truncated_or_missing_anchor_history(self):
        first = self.adapter.append_checkpoint(self.checkpoint(1))
        second = self.adapter.append_checkpoint(self.checkpoint(2, first.anchor_ref))
        self.assertEqual(2, self.adapter.verify_history(**self.scope, trusted_sequence=2, trusted_anchor_ref=second.anchor_ref)[0])
        del self.adapter._records[tuple(self.scope.values())][1]
        with self.assertRaises(AnchorHistoryRejected):
            self.adapter.verify_history(**self.scope, trusted_sequence=2, trusted_anchor_ref=second.anchor_ref)

    def test_history_verifier_detects_rollback_below_external_high_water_mark(self):
        first = self.adapter.append_checkpoint(self.checkpoint(1))
        self.adapter.append_checkpoint(self.checkpoint(2, first.anchor_ref))
        del self.adapter._records[tuple(self.scope.values())][2]
        del self.adapter._checkpoint_records[tuple(self.scope.values())][2]
        with self.assertRaises(AnchorHistoryRejected):
            self.adapter.verify_history(**self.scope, trusted_sequence=2, trusted_anchor_ref="trusted-seq-2")

    def test_history_verifier_detects_replaced_checkpoint_at_trusted_sequence(self):
        first = self.adapter.append_checkpoint(self.checkpoint(1))
        self.adapter.append_checkpoint(self.checkpoint(2, first.anchor_ref))
        self.adapter._records[tuple(self.scope.values())][2] = first
        with self.assertRaises(AnchorHistoryRejected):
            self.adapter.verify_history(**self.scope, trusted_sequence=2, trusted_anchor_ref=first.anchor_ref)

    def test_receipt_key_rotation_keeps_old_key_verify_only_then_revokes(self):
        cp1 = self.checkpoint(1)
        receipt1 = self.adapter.append_checkpoint(cp1)
        old_key_id = receipt1.key_id
        self.adapter.key_ring.rotate("receipt-test-key-2", "second-fake-secret")
        cp2 = self.checkpoint(2, receipt1.anchor_ref)
        receipt2 = self.adapter.append_checkpoint(cp2)
        self.assertNotEqual(receipt1.key_id, receipt2.key_id)
        self.assertTrue(self.adapter.key_ring.verify(cp1, receipt1))
        self.assertTrue(self.adapter.key_ring.verify(cp2, receipt2))
        self.adapter.key_ring.keys[old_key_id].state = "revoked"
        with self.assertRaises(AnchorReceiptRejected):
            self.adapter.key_ring.verify(cp1, receipt1)

    def test_receipt_sequence_metadata_cannot_be_rewritten(self):
        cp = self.checkpoint(1)
        receipt = self.adapter.append_checkpoint(cp)
        tampered = FakeReceipt(receipt.anchor_ref, receipt.checkpoint_digest, receipt.key_id, receipt.anchored_at, receipt.stream_id, receipt.stream_epoch, 2, receipt.previous_anchor_ref, receipt.signature)
        with self.assertRaises(AnchorReceiptRejected):
            self.adapter.key_ring.verify(cp, tampered)

if __name__ == "__main__":
    unittest.main()
