import hashlib
import unittest
from dataclasses import replace

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from group_operating_systems.tools.audit_witness_history import (
    CommittedHistoryEntry,
    FinalReceipt,
    HistoryManifest,
    HistoryPage,
    HistoryProofError,
    TrustedCheckpoint,
    verify_final_receipt,
    verify_history_export,
)
from group_operating_systems.tools.audit_witness_proof import ProofDomain, sha256_digest, sign_record


class AuditWitnessHistoryRecordTests(unittest.TestCase):
    def setUp(self):
        self.private_key = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        self.public_key = self.private_key.public_key()
        self.key_id = "witness-key-1"
        self.manifest_id = "manifest-1"
        self.checkpoint = TrustedCheckpoint(
            checkpoint_id="checkpoint-0",
            group_id="G-1",
            stream_id="S-1",
            epoch=1,
            sequence=0,
            event_hash="",
        )
        self.entries = []
        previous_hash = self.checkpoint.event_hash
        for sequence in range(1, 4):
            event_hash = hashlib.sha256(f"event-{sequence}".encode()).hexdigest()
            envelope_digest = hashlib.sha256(f"envelope-{sequence}".encode()).hexdigest()
            self.entries.append(CommittedHistoryEntry(
                intent_id=f"intent-{sequence}",
                event_id=f"event-{sequence}",
                group_id="G-1",
                company_id="C-1",
                business_id="B-1",
                stream_id="S-1",
                epoch=1,
                sequence=sequence,
                previous_hash=previous_hash,
                event_hash=event_hash,
                envelope_digest=envelope_digest,
                state="COMMITTED",
                witness_version=2,
                manifest_id=self.manifest_id,
            ))
            previous_hash = event_hash

        genesis = sha256_digest({
            "manifest_id": self.manifest_id,
            "start_checkpoint_id": self.checkpoint.checkpoint_id,
            "start_sequence": self.checkpoint.sequence,
            "start_hash": self.checkpoint.event_hash,
        }, ProofDomain.PAGE).hex()
        page1 = HistoryPage(
            manifest_id=self.manifest_id,
            group_id="G-1",
            stream_id="S-1",
            epoch=1,
            page_number=0,
            page_id="page-0",
            first_sequence=1,
            last_sequence=2,
            entry_count=2,
            previous_page_digest=genesis,
            entries=tuple(self.entries[:2]),
            next_cursor="opaque-cursor-for-page-1",
            end_of_range=False,
        )
        page1_digest = sha256_digest(page1.body(), ProofDomain.PAGE).hex()
        page2 = HistoryPage(
            manifest_id=self.manifest_id,
            group_id="G-1",
            stream_id="S-1",
            epoch=1,
            page_number=1,
            page_id="page-1",
            first_sequence=3,
            last_sequence=3,
            entry_count=1,
            previous_page_digest=page1_digest,
            entries=(self.entries[2],),
            next_cursor=None,
            end_of_range=True,
        )
        self.pages = (page1, page2)
        root = sha256_digest(page2.body(), ProofDomain.PAGE).hex()
        unsigned = HistoryManifest(
            schema_version=1,
            witness_protocol_version=1,
            manifest_id=self.manifest_id,
            group_id="G-1",
            stream_id="S-1",
            epoch=1,
            start_checkpoint_id=self.checkpoint.checkpoint_id,
            start_sequence=0,
            start_hash="",
            first_sequence=1,
            last_sequence=3,
            record_count=3,
            page_count=2,
            final_head_sequence=3,
            final_event_hash=self.entries[-1].event_hash,
            canonicalization_profile="rfc8785-jcs-v1",
            hash_profile="sha256-domain-separated-v1",
            ordered_history_root=root,
            previous_manifest_digest=None,
            issued_at="2026-12-04T02:00:00Z",
            signing_key_id=self.key_id,
            signature_algorithm="ed25519-v1",
            signature=bytes(64),
        )
        self.manifest = replace(
            unsigned,
            signature=sign_record(self.private_key, unsigned.body(), ProofDomain.MANIFEST),
        )

    def test_complete_history_export_verifies(self):
        verified = verify_history_export(
            self.manifest,
            self.pages,
            self.public_key,
            self.checkpoint,
            expected_signing_key_id=self.key_id,
        )
        self.assertEqual((verified.first_sequence, verified.last_sequence), (1, 3))
        self.assertEqual(verified.record_count, 3)
        self.assertEqual(verified.page_count, 2)
        self.assertEqual(verified.terminal_event_hash, self.entries[-1].event_hash)

    def test_missing_page_is_rejected(self):
        with self.assertRaises(HistoryProofError):
            verify_history_export(
                self.manifest, self.pages[:1], self.public_key, self.checkpoint,
                expected_signing_key_id=self.key_id,
            )

    def test_reordered_pages_are_rejected(self):
        with self.assertRaises(HistoryProofError):
            verify_history_export(
                self.manifest, tuple(reversed(self.pages)), self.public_key, self.checkpoint,
                expected_signing_key_id=self.key_id,
            )

    def test_wrong_start_checkpoint_is_rejected(self):
        wrong = replace(self.checkpoint, event_hash="a" * 64)
        with self.assertRaises(HistoryProofError):
            verify_history_export(
                self.manifest, self.pages, self.public_key, wrong,
                expected_signing_key_id=self.key_id,
            )

    def test_wrong_signing_key_id_is_rejected_before_signature_acceptance(self):
        with self.assertRaises(HistoryProofError):
            verify_history_export(
                self.manifest, self.pages, self.public_key, self.checkpoint,
                expected_signing_key_id="different-key",
            )

    def test_manifest_signature_tampering_is_rejected(self):
        tampered = replace(self.manifest, final_event_hash="f" * 64)
        with self.assertRaises(HistoryProofError):
            verify_history_export(
                tampered, self.pages, self.public_key, self.checkpoint,
                expected_signing_key_id=self.key_id,
            )

    def test_broken_page_digest_chain_is_rejected(self):
        broken = replace(self.pages[1], previous_page_digest="a" * 64)
        with self.assertRaises(HistoryProofError):
            verify_history_export(
                self.manifest, (self.pages[0], broken), self.public_key, self.checkpoint,
                expected_signing_key_id=self.key_id,
            )

    def test_page_range_and_entry_count_mismatch_is_rejected(self):
        broken = replace(self.pages[1], entry_count=2)
        with self.assertRaises(HistoryProofError):
            verify_history_export(
                self.manifest, (self.pages[0], broken), self.public_key, self.checkpoint,
                expected_signing_key_id=self.key_id,
            )

    def test_broken_event_previous_hash_link_is_rejected(self):
        changed = replace(self.entries[1], previous_hash="a" * 64)
        first_page = replace(self.pages[0], entries=(self.entries[0], changed))
        first_digest = sha256_digest(first_page.body(), ProofDomain.PAGE).hex()
        second_page = replace(self.pages[1], previous_page_digest=first_digest)
        root = sha256_digest(second_page.body(), ProofDomain.PAGE).hex()
        unsigned = replace(self.manifest, ordered_history_root=root, signature=bytes(64))
        resigned = replace(
            unsigned,
            signature=sign_record(self.private_key, unsigned.body(), ProofDomain.MANIFEST),
        )
        with self.assertRaises(HistoryProofError):
            verify_history_export(
                resigned, (first_page, second_page), self.public_key, self.checkpoint,
                expected_signing_key_id=self.key_id,
            )

    def test_duplicate_event_identity_is_rejected(self):
        duplicate = replace(self.entries[1], event_id=self.entries[0].event_id)
        first_page = replace(self.pages[0], entries=(self.entries[0], duplicate))
        first_digest = sha256_digest(first_page.body(), ProofDomain.PAGE).hex()
        second_page = replace(self.pages[1], previous_page_digest=first_digest)
        root = sha256_digest(second_page.body(), ProofDomain.PAGE).hex()
        unsigned = replace(self.manifest, ordered_history_root=root, signature=bytes(64))
        resigned = replace(
            unsigned,
            signature=sign_record(self.private_key, unsigned.body(), ProofDomain.MANIFEST),
        )
        with self.assertRaises(HistoryProofError):
            verify_history_export(
                resigned, (first_page, second_page), self.public_key, self.checkpoint,
                expected_signing_key_id=self.key_id,
            )

    def test_final_receipt_verifies_exact_entry_and_checkpoint(self):
        entry = self.entries[0]
        unsigned = FinalReceipt(
            schema_version=1,
            intent_id=entry.intent_id,
            event_id=entry.event_id,
            group_id=entry.group_id,
            company_id=entry.company_id,
            business_id=entry.business_id,
            stream_id=entry.stream_id,
            epoch=entry.epoch,
            sequence=entry.sequence,
            previous_hash=entry.previous_hash,
            event_hash=entry.event_hash,
            state="COMMITTED",
            witness_version=entry.witness_version,
            manifest_id=entry.manifest_id,
            checkpoint_id=self.checkpoint.checkpoint_id,
            issued_at="2026-12-04T02:00:00Z",
            signing_key_id=self.key_id,
            signature_algorithm="ed25519-v1",
            signature=bytes(64),
        )
        receipt = replace(
            unsigned,
            signature=sign_record(self.private_key, unsigned.body(), ProofDomain.RECEIPT),
        )
        verify_final_receipt(
            receipt,
            self.public_key,
            expected_entry=entry,
            expected_checkpoint_id=self.checkpoint.checkpoint_id,
            expected_signing_key_id=self.key_id,
        )

    def test_final_receipt_wrong_checkpoint_is_rejected(self):
        entry = self.entries[0]
        unsigned = FinalReceipt(
            schema_version=1, intent_id=entry.intent_id, event_id=entry.event_id,
            group_id=entry.group_id, company_id=entry.company_id, business_id=entry.business_id,
            stream_id=entry.stream_id, epoch=entry.epoch, sequence=entry.sequence,
            previous_hash=entry.previous_hash, event_hash=entry.event_hash, state="COMMITTED",
            witness_version=entry.witness_version, manifest_id=entry.manifest_id,
            checkpoint_id="wrong-checkpoint", issued_at="2026-12-04T02:00:00Z",
            signing_key_id=self.key_id, signature_algorithm="ed25519-v1", signature=bytes(64),
        )
        receipt = replace(unsigned, signature=sign_record(self.private_key, unsigned.body(), ProofDomain.RECEIPT))
        with self.assertRaises(HistoryProofError):
            verify_final_receipt(
                receipt, self.public_key, expected_entry=entry,
                expected_checkpoint_id=self.checkpoint.checkpoint_id,
                expected_signing_key_id=self.key_id,
            )

    def test_final_receipt_wrong_key_id_is_rejected(self):
        entry = self.entries[0]
        unsigned = FinalReceipt(
            schema_version=1, intent_id=entry.intent_id, event_id=entry.event_id,
            group_id=entry.group_id, company_id=entry.company_id, business_id=entry.business_id,
            stream_id=entry.stream_id, epoch=entry.epoch, sequence=entry.sequence,
            previous_hash=entry.previous_hash, event_hash=entry.event_hash, state="COMMITTED",
            witness_version=entry.witness_version, manifest_id=entry.manifest_id,
            checkpoint_id=self.checkpoint.checkpoint_id, issued_at="2026-12-04T02:00:00Z",
            signing_key_id=self.key_id, signature_algorithm="ed25519-v1", signature=bytes(64),
        )
        receipt = replace(unsigned, signature=sign_record(self.private_key, unsigned.body(), ProofDomain.RECEIPT))
        with self.assertRaises(HistoryProofError):
            verify_final_receipt(
                receipt, self.public_key, expected_entry=entry,
                expected_checkpoint_id=self.checkpoint.checkpoint_id,
                expected_signing_key_id="different-key",
            )

    def test_non_utc_or_non_rfc3339_timestamp_is_rejected(self):
        bad = replace(self.manifest, issued_at="2026-12-04 02:00:00Z")
        with self.assertRaises(HistoryProofError):
            verify_history_export(
                bad, self.pages, self.public_key, self.checkpoint,
                expected_signing_key_id=self.key_id,
            )


    def test_read_only_loader_retrieves_and_verifies_manifest_pinned_pages(self):
        from group_operating_systems.tools.audit_witness_history import load_and_verify_history
        class Reader:
            def read_manifest(inner, manifest_id): return self.manifest
            def read_trusted_checkpoint(inner, checkpoint_id): return self.checkpoint
            def read_history_page(inner, manifest_id, cursor):
                return self.pages[0] if cursor is None else self.pages[1]
        loaded = load_and_verify_history(Reader(), self.manifest_id, self.public_key, expected_signing_key_id=self.key_id)
        self.assertEqual(len(loaded.pages), 2)
        self.assertEqual(loaded.verified.record_count, 3)

    def test_read_only_loader_fails_closed_when_a_page_is_missing(self):
        from group_operating_systems.tools.audit_witness_history import load_and_verify_history
        class Reader:
            def read_manifest(inner, manifest_id): return self.manifest
            def read_trusted_checkpoint(inner, checkpoint_id): return self.checkpoint
            def read_history_page(inner, manifest_id, cursor):
                return self.pages[0] if cursor is None else None
        with self.assertRaises(HistoryProofError):
            load_and_verify_history(Reader(), self.manifest_id, self.public_key, expected_signing_key_id=self.key_id)

    def test_read_only_loader_rejects_repeated_cursor(self):
        from group_operating_systems.tools.audit_witness_history import load_and_verify_history
        repeated = replace(self.pages[0], next_cursor="same-cursor")
        class Reader:
            def read_manifest(inner, manifest_id): return self.manifest
            def read_trusted_checkpoint(inner, checkpoint_id): return self.checkpoint
            def read_history_page(inner, manifest_id, cursor): return repeated
        with self.assertRaises(HistoryProofError):
            load_and_verify_history(Reader(), self.manifest_id, self.public_key, expected_signing_key_id=self.key_id)

    def test_read_only_loader_rejects_wrong_manifest_from_provider(self):
        from group_operating_systems.tools.audit_witness_history import load_and_verify_history
        class Reader:
            def read_manifest(inner, manifest_id): return replace(self.manifest, manifest_id="other-manifest")
            def read_trusted_checkpoint(inner, checkpoint_id): return self.checkpoint
            def read_history_page(inner, manifest_id, cursor): return self.pages[0]
        with self.assertRaises(HistoryProofError):
            load_and_verify_history(Reader(), self.manifest_id, self.public_key, expected_signing_key_id=self.key_id)


if __name__ == "__main__":
    unittest.main()
