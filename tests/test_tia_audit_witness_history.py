from __future__ import annotations

import hashlib
import unittest
from dataclasses import replace

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from tia.agents.audit_witness_history import (
    TIACommittedWitnessEntry,
    TIAWitnessFinalReceipt,
    TIAWitnessHistoryManifest,
    TIAWitnessHistoryPage,
    TIAWitnessHistoryProofError,
    TIAWitnessTrustedCheckpoint,
    verify_final_receipt,
    verify_history,
)
from tia.agents.audit_witness_proof import (
    TIAProofDomain,
    ed25519_key_id,
    sha256_digest,
    sign_record,
)


class TIAWitnessHistoryProofTests(unittest.TestCase):
    def setUp(self):
        self.private = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        self.public = self.private.public_key()
        self.key_id = ed25519_key_id(self.public)
        self.checkpoint = TIAWitnessTrustedCheckpoint(
            checkpoint_id="TIA-CHK-GENESIS", scope_ref="business:BUS-1",
            stream_id="tia.ec08.tool-invoke.v1", epoch=1,
            sequence=0, event_hash="0" * 64,
        )
        self.manifest, self.pages, self.entries = self.build_package()

    def build_package(self):
        manifest_id = "TIA-MANIFEST-1"
        entries = []
        previous = self.checkpoint.event_hash
        for sequence in (1, 2):
            event_id = f"tia.tool.invoke:v1:EVENT-{sequence}"
            event_hash = hashlib.sha256(f"event-{sequence}".encode()).hexdigest()
            entry = TIACommittedWitnessEntry(
                intent_id=f"tia.ec08.witness:v1:{event_id}",
                event_id=event_id, scope_ref=self.checkpoint.scope_ref,
                stream_id=self.checkpoint.stream_id, epoch=1, sequence=sequence,
                previous_hash=previous, event_hash=event_hash,
                envelope_digest=hashlib.sha256(f"envelope-{sequence}".encode()).hexdigest(),
                state="COMMITTED", witness_version=2, manifest_id=manifest_id,
            )
            entries.append(entry)
            previous = event_hash

        genesis_page_digest = sha256_digest({
            "manifest_id": manifest_id,
            "start_checkpoint_id": self.checkpoint.checkpoint_id,
            "start_sequence": self.checkpoint.sequence,
            "start_hash": self.checkpoint.event_hash,
        }, TIAProofDomain.PAGE).hex()
        page1 = TIAWitnessHistoryPage(
            manifest_id=manifest_id, scope_ref=self.checkpoint.scope_ref,
            stream_id=self.checkpoint.stream_id, epoch=1, page_number=1,
            page_id="PAGE-1", first_sequence=1, last_sequence=1, entry_count=1,
            previous_page_digest=genesis_page_digest, entries=(entries[0],),
            next_cursor="CURSOR-2", end_of_range=False,
        )
        page1_digest = sha256_digest(page1.body(), TIAProofDomain.PAGE).hex()
        page2 = TIAWitnessHistoryPage(
            manifest_id=manifest_id, scope_ref=self.checkpoint.scope_ref,
            stream_id=self.checkpoint.stream_id, epoch=1, page_number=2,
            page_id="PAGE-2", first_sequence=2, last_sequence=2, entry_count=1,
            previous_page_digest=page1_digest, entries=(entries[1],),
            next_cursor=None, end_of_range=True,
        )
        root = sha256_digest(page2.body(), TIAProofDomain.PAGE).hex()
        unsigned = TIAWitnessHistoryManifest(
            schema_version=1, witness_protocol_version=1,
            manifest_id=manifest_id, scope_ref=self.checkpoint.scope_ref,
            stream_id=self.checkpoint.stream_id, epoch=1,
            start_checkpoint_id=self.checkpoint.checkpoint_id,
            start_sequence=0, start_hash=self.checkpoint.event_hash,
            first_sequence=1, last_sequence=2, record_count=2, page_count=2,
            final_head_sequence=2, final_event_hash=entries[-1].event_hash,
            canonicalization_profile="rfc8785-jcs-v1",
            hash_profile="sha256-domain-separated-v1",
            ordered_history_root=root, previous_manifest_digest=None,
            issued_at="2026-12-22T15:00:00Z", signing_key_id=self.key_id,
            signature_algorithm="ed25519-v1", signature=b"",
        )
        manifest = replace(
            unsigned,
            signature=sign_record(self.private, unsigned.body(), TIAProofDomain.MANIFEST),
        )
        return manifest, (page1, page2), tuple(entries)

    def verify(self, manifest=None, pages=None, checkpoint=None):
        return verify_history(
            manifest or self.manifest, self.pages if pages is None else pages,
            self.public, expected_signing_key_id=self.key_id,
            trusted_start=checkpoint or self.checkpoint,
        )

    def test_signed_manifest_and_multi_page_history_verify(self):
        result = self.verify()
        self.assertTrue(result.authenticated)
        self.assertTrue(result.completeness_attested)
        self.assertFalse(result.anti_rollback_protected)
        self.assertEqual(result.record_count, 2)
        self.assertEqual(result.page_count, 2)
        self.assertEqual(result.last_sequence, 2)
        self.assertEqual(result.terminal_event_hash, self.entries[-1].event_hash)

    def test_manifest_signature_tampering_is_rejected(self):
        altered = replace(self.manifest, final_event_hash="f" * 64)
        with self.assertRaises(TIAWitnessHistoryProofError):
            self.verify(manifest=altered)

    def test_manifest_must_bind_exact_trusted_start_checkpoint(self):
        wrong = replace(self.checkpoint, checkpoint_id="OTHER-CHECKPOINT")
        with self.assertRaisesRegex(TIAWitnessHistoryProofError, "exact caller-trusted"):
            self.verify(checkpoint=wrong)

    def test_missing_or_reordered_page_is_rejected(self):
        with self.assertRaisesRegex(TIAWitnessHistoryProofError, "page enumeration count"):
            self.verify(pages=self.pages[:1])
        with self.assertRaises(TIAWitnessHistoryProofError):
            self.verify(pages=tuple(reversed(self.pages)))

    def test_page_tampering_or_cursor_mismatch_is_rejected(self):
        changed = replace(self.pages[0], next_cursor="WRONG-CURSOR")
        with self.assertRaises(TIAWitnessHistoryProofError):
            self.verify(pages=(changed, self.pages[1]))
        changed = replace(self.pages[1], entries=(replace(self.entries[1], event_hash="a" * 64),))
        with self.assertRaises(TIAWitnessHistoryProofError):
            self.verify(pages=(self.pages[0], changed))

    def test_entry_gap_duplicate_or_wrong_scope_is_rejected(self):
        duplicate = replace(self.pages[1], entries=(self.entries[0],))
        with self.assertRaises(TIAWitnessHistoryProofError):
            self.verify(pages=(self.pages[0], duplicate))
        wrong_scope_entry = replace(self.entries[1], scope_ref="business:BUS-2")
        wrong_scope_page = replace(self.pages[1], entries=(wrong_scope_entry,))
        with self.assertRaises(TIAWitnessHistoryProofError):
            self.verify(pages=(self.pages[0], wrong_scope_page))

    def test_untrusted_signing_key_is_rejected(self):
        other = Ed25519PrivateKey.from_private_bytes(bytes(reversed(range(32))))
        with self.assertRaises(TIAWitnessHistoryProofError):
            verify_history(
                self.manifest, self.pages, other.public_key(),
                expected_signing_key_id=self.key_id, trusted_start=self.checkpoint,
            )

    def test_signed_final_receipt_binds_exact_entry_and_checkpoint(self):
        entry = self.entries[-1]
        unsigned = TIAWitnessFinalReceipt(
            schema_version=1, intent_id=entry.intent_id, event_id=entry.event_id,
            scope_ref=entry.scope_ref, stream_id=entry.stream_id, epoch=entry.epoch,
            sequence=entry.sequence, previous_hash=entry.previous_hash,
            event_hash=entry.event_hash, state="COMMITTED",
            witness_version=entry.witness_version, manifest_id=entry.manifest_id,
            checkpoint_id="TIA-CHK-2", issued_at="2026-12-22T15:01:00Z",
            signing_key_id=self.key_id, signature_algorithm="ed25519-v1",
            signature=b"",
        )
        receipt = replace(
            unsigned,
            signature=sign_record(self.private, unsigned.body(), TIAProofDomain.RECEIPT),
        )
        verify_final_receipt(
            receipt, self.public, expected_signing_key_id=self.key_id,
            expected_entry=entry, expected_checkpoint_id="TIA-CHK-2",
        )
        with self.assertRaises(TIAWitnessHistoryProofError):
            verify_final_receipt(
                replace(receipt, checkpoint_id="OTHER"),
                self.public, expected_signing_key_id=self.key_id,
                expected_entry=entry, expected_checkpoint_id="TIA-CHK-2",
            )


if __name__ == "__main__":
    unittest.main()
