from __future__ import annotations

import base64
import unittest
from dataclasses import replace

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from tia.agents.audit_witness_history import (
    TIACommittedWitnessEntry,
    TIAWitnessHistoryManifest,
    TIAWitnessHistoryPage,
    TIAWitnessTrustedCheckpoint,
)
from tia.agents.audit_witness_proof import (
    TIAProofDomain,
    ed25519_key_id,
    sha256_digest,
    sign_record,
)
from tia.agents.audit_witness_trust import (
    TIAWitnessEpochTransition,
    TIAWitnessKeyDelegation,
)
from tia.agents.audit_witness_checkpoint import (
    InMemoryTIAWitnessCheckpointStore,
    TIAWitnessCheckpointAttestation,
    TIAWitnessCheckpointConflict,
    TIAWitnessCheckpointCoordinator,
    TIAWitnessCheckpointUnavailable,
)


class TIAWitnessCheckpointCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.root = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        self.root_public = self.root.public_key()
        self.root_id = ed25519_key_id(self.root_public)
        self.history_signer = Ed25519PrivateKey.from_private_bytes(b"h" * 32)
        self.history_public = self.history_signer.public_key()
        self.history_key_id = ed25519_key_id(self.history_public)
        self.checkpoint_signer = Ed25519PrivateKey.from_private_bytes(bytes(reversed(range(32))))
        self.checkpoint_public = self.checkpoint_signer.public_key()
        self.checkpoint_key_id = ed25519_key_id(self.checkpoint_public)
        self.expected = TIAWitnessTrustedCheckpoint(
            checkpoint_id="TIA-CHK-1", scope_ref="business:BUS-1",
            stream_id="tia.ec08.tool-invoke.v1", epoch=1,
            sequence=1, event_hash="a" * 64,
        )
        self.manifest, self.pages = self.build_history()
        self.manifest_digest = sha256_digest(
            self.manifest.body(), TIAProofDomain.MANIFEST,
        ).hex()
        self.candidate = self.signed_candidate()
        self.delegations = (
            self.signed_delegation(self.history_signer, self.history_key_id, "tia-ec08-history-signing"),
            self.signed_delegation(self.checkpoint_signer, self.checkpoint_key_id, "tia-ec08-checkpoint-signing"),
        )
        self.store = InMemoryTIAWitnessCheckpointStore(self.expected)
        self.coordinator = TIAWitnessCheckpointCoordinator(
            self.store, self.root_public, expected_root_key_id=self.root_id,
            delegations=self.delegations,
        )

    def signed_delegation(self, private_key, key_id, purpose):
        raw = private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        encoded = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
        unsigned = TIAWitnessKeyDelegation(
            schema_version=1, key_id=key_id, public_key_b64url=encoded,
            scope_ref=self.expected.scope_ref, stream_id=self.expected.stream_id,
            epoch=1, purpose=purpose, valid_from_sequence=2,
            valid_through_sequence=100, issued_at="2026-12-22T15:00:00Z",
            root_key_id=self.root_id, signature_algorithm="ed25519-v1", signature=b"",
        )
        return replace(
            unsigned,
            signature=sign_record(self.root, unsigned.body(), TIAProofDomain.KEY_DELEGATION),
        )

    def build_history(self):
        manifest_id = "TIA-MANIFEST-2"
        entry = TIACommittedWitnessEntry(
            intent_id="tia.ec08.witness:v1:tia.tool.invoke:v1:EVENT-2",
            event_id="tia.tool.invoke:v1:EVENT-2",
            scope_ref=self.expected.scope_ref, stream_id=self.expected.stream_id,
            epoch=1, sequence=2, previous_hash=self.expected.event_hash,
            event_hash="f" * 64, envelope_digest="b" * 64,
            state="COMMITTED", witness_version=2, manifest_id=manifest_id,
        )
        genesis = sha256_digest({
            "manifest_id": manifest_id,
            "start_checkpoint_id": self.expected.checkpoint_id,
            "start_sequence": self.expected.sequence,
            "start_hash": self.expected.event_hash,
        }, TIAProofDomain.PAGE).hex()
        page = TIAWitnessHistoryPage(
            manifest_id=manifest_id, scope_ref=self.expected.scope_ref,
            stream_id=self.expected.stream_id, epoch=1, page_number=1,
            page_id="PAGE-2", first_sequence=2, last_sequence=2, entry_count=1,
            previous_page_digest=genesis, entries=(entry,),
            next_cursor=None, end_of_range=True,
        )
        root = sha256_digest(page.body(), TIAProofDomain.PAGE).hex()
        unsigned = TIAWitnessHistoryManifest(
            schema_version=1, witness_protocol_version=1,
            manifest_id=manifest_id, scope_ref=self.expected.scope_ref,
            stream_id=self.expected.stream_id, epoch=1,
            start_checkpoint_id=self.expected.checkpoint_id,
            start_sequence=self.expected.sequence, start_hash=self.expected.event_hash,
            first_sequence=2, last_sequence=2, record_count=1, page_count=1,
            final_head_sequence=2, final_event_hash=entry.event_hash,
            canonicalization_profile="rfc8785-jcs-v1",
            hash_profile="sha256-domain-separated-v1",
            ordered_history_root=root, previous_manifest_digest=None,
            issued_at="2026-12-22T15:00:00Z",
            signing_key_id=self.history_key_id,
            signature_algorithm="ed25519-v1", signature=b"",
        )
        manifest = replace(
            unsigned,
            signature=sign_record(
                self.history_signer, unsigned.body(), TIAProofDomain.MANIFEST,
            ),
        )
        return manifest, (page,)

    def signed_candidate(self, **changes):
        unsigned = TIAWitnessCheckpointAttestation(
            schema_version=1, checkpoint_id="TIA-CHK-2",
            scope_ref=self.expected.scope_ref, stream_id=self.expected.stream_id,
            epoch=1, sequence=2, event_hash="f" * 64,
            manifest_digest=getattr(self, "manifest_digest", "0" * 64),
            previous_checkpoint_id=self.expected.checkpoint_id,
            previous_sequence=self.expected.sequence, previous_hash=self.expected.event_hash,
            issued_at="2026-12-22T15:05:00Z", signing_key_id=self.checkpoint_key_id,
            signature_algorithm="ed25519-v1", signature=b"",
        )
        unsigned = replace(unsigned, **changes)
        return replace(
            unsigned,
            signature=sign_record(
                self.checkpoint_signer, unsigned.body(), TIAProofDomain.CHECKPOINT,
            ),
        )

    def advance(self, candidate=None, manifest=None, pages=None):
        return self.coordinator.advance(
            self.expected, candidate or self.candidate,
            manifest or self.manifest, self.pages if pages is None else pages,
        )

    def test_coordinator_verifies_signed_history_and_advances_exact_checkpoint(self):
        result = self.advance()
        self.assertEqual(result, self.candidate)
        self.assertEqual(
            self.store.read_checkpoint(self.expected.scope_ref, self.expected.stream_id),
            self.candidate.trusted_checkpoint(),
        )

    def test_exact_replay_returns_same_checkpoint_attestation(self):
        first = self.advance()
        second = self.advance()
        self.assertEqual(first, second)

    def test_lost_cas_response_resolves_same_candidate_identity(self):
        self.store.lose_advance_response_once = True
        result = self.advance()
        self.assertEqual(result, self.candidate)
        self.assertEqual(
            self.store.read_checkpoint(self.expected.scope_ref, self.expected.stream_id),
            self.candidate.trusted_checkpoint(),
        )

    def test_unsigned_or_tampered_history_cannot_advance_checkpoint(self):
        altered = replace(self.manifest, final_event_hash="e" * 64)
        with self.assertRaises(TIAWitnessCheckpointConflict):
            self.advance(manifest=altered)
        with self.assertRaises(TIAWitnessCheckpointConflict):
            self.advance(pages=())

    def test_candidate_must_bind_exact_verified_history_and_prior_head(self):
        for changes in (
            {"sequence": 1},
            {"sequence": 3},
            {"previous_checkpoint_id": "OTHER"},
            {"previous_hash": "b" * 64},
            {"manifest_digest": "e" * 64},
            {"scope_ref": "business:BUS-2"},
            {"event_hash": "e" * 64},
        ):
            with self.subTest(changes=changes):
                with self.assertRaises(TIAWitnessCheckpointConflict):
                    self.advance(candidate=self.signed_candidate(**changes))

    def test_checkpoint_signing_key_id_must_match_resolved_delegated_key(self):
        candidate = self.signed_candidate(signing_key_id="TIA-KEY-NOT-THE-VERIFIER")
        with self.assertRaises(TIAWitnessCheckpointConflict):
            self.advance(candidate=candidate)

    def test_post_cas_readback_failure_is_reported_as_unknown(self):
        class ReadbackFailureStore:
            def __init__(self, inner):
                self.inner = inner
                self.reads = 0

            def read_checkpoint(self, scope_ref, stream_id):
                self.reads += 1
                if self.reads == 2:
                    raise ConnectionError("read-after-write unavailable")
                return self.inner.read_checkpoint(scope_ref, stream_id)

            def advance_checkpoint(self, *, expected, candidate):
                return self.inner.advance_checkpoint(expected=expected, candidate=candidate)

            def advance_epoch(self, *, expected, transition, target):
                return self.inner.advance_epoch(
                    expected=expected, transition=transition, target=target,
                )

        store = ReadbackFailureStore(self.store)
        coordinator = TIAWitnessCheckpointCoordinator(
            store, self.root_public, expected_root_key_id=self.root_id,
            delegations=self.delegations,
        )
        with self.assertRaisesRegex(TIAWitnessCheckpointUnavailable, "exact read-back is unavailable"):
            coordinator.advance(self.expected, self.candidate, self.manifest, self.pages)

    def test_invalid_checkpoint_signature_is_rejected(self):
        with self.assertRaises(TIAWitnessCheckpointConflict):
            self.advance(candidate=replace(self.candidate, signature=b"x" * 64))

    def test_checkpoint_signing_key_must_be_delegated_for_exact_purpose(self):
        wrong = self.signed_delegation(
            self.checkpoint_signer, self.checkpoint_key_id, "tia-ec08-history-signing",
        )
        coordinator = TIAWitnessCheckpointCoordinator(
            self.store, self.root_public, expected_root_key_id=self.root_id,
            delegations=(self.delegations[0], wrong),
        )
        with self.assertRaises(TIAWitnessCheckpointConflict):
            coordinator.advance(self.expected, self.candidate, self.manifest, self.pages)

    def test_stale_expected_checkpoint_is_rejected_by_store_cas(self):
        self.advance()
        later = self.signed_candidate(
            checkpoint_id="TIA-CHK-3", sequence=3, event_hash="e" * 64,
        )
        with self.assertRaises(TIAWitnessCheckpointConflict):
            self.store.advance_checkpoint(expected=self.expected, candidate=later)

    def signed_epoch_transition(self, **changes):
        unsigned = TIAWitnessEpochTransition(
            schema_version=1, transition_id="TIA-EPOCH-2",
            scope_ref=self.expected.scope_ref, stream_id=self.expected.stream_id,
            prior_epoch=1, new_epoch=2,
            prior_checkpoint_id=self.expected.checkpoint_id,
            prior_sequence=self.expected.sequence, prior_hash=self.expected.event_hash,
            new_epoch_start_sequence=0, new_epoch_start_hash=self.expected.event_hash,
            reason_code="KEY_ROTATION", authority_id="TIA-ROOT-AUTHORITY",
            effective_at="2026-12-22T16:00:00Z", root_key_id=self.root_id,
            signature_algorithm="ed25519-v1", signature=b"",
        )
        unsigned = replace(unsigned, **changes)
        return replace(
            unsigned,
            signature=sign_record(
                self.root, unsigned.body(), TIAProofDomain.EPOCH_TRANSITION,
            ),
        )

    def test_root_signed_epoch_transition_advances_exact_checkpoint(self):
        transition = self.signed_epoch_transition()
        result = self.coordinator.advance_epoch(self.expected, transition)
        self.assertEqual(result.checkpoint_id, transition.transition_id)
        self.assertEqual(result.epoch, 2)
        self.assertEqual(result.sequence, 0)
        self.assertEqual(result.event_hash, self.expected.event_hash)
        self.assertEqual(
            self.store.read_checkpoint(self.expected.scope_ref, self.expected.stream_id),
            result,
        )

    def test_exact_epoch_transition_replay_is_idempotent(self):
        transition = self.signed_epoch_transition()
        first = self.coordinator.advance_epoch(self.expected, transition)
        second = self.coordinator.advance_epoch(self.expected, transition)
        self.assertEqual(first, second)

    def test_lost_epoch_transition_response_resolves_same_transition(self):
        self.store.lose_epoch_response_once = True
        transition = self.signed_epoch_transition()
        result = self.coordinator.advance_epoch(self.expected, transition)
        self.assertEqual(result.checkpoint_id, transition.transition_id)
        self.assertEqual(result.epoch, 2)

    def test_epoch_transition_requires_exact_root_signed_prior_checkpoint(self):
        for changes in (
            {"prior_checkpoint_id": "OTHER"},
            {"prior_sequence": 0},
            {"prior_hash": "b" * 64},
            {"new_epoch": 3},
            {"new_epoch_start_sequence": 1},
            {"new_epoch_start_hash": "b" * 64},
            {"root_key_id": "OTHER-ROOT"},
        ):
            with self.subTest(changes=changes):
                transition = self.signed_epoch_transition(**changes)
                with self.assertRaises(TIAWitnessCheckpointConflict):
                    self.coordinator.advance_epoch(self.expected, transition)

    def test_epoch_transition_signature_is_verified(self):
        transition = replace(self.signed_epoch_transition(), signature=b"x" * 64)
        with self.assertRaises(TIAWitnessCheckpointConflict):
            self.coordinator.advance_epoch(self.expected, transition)

    def test_store_rejects_rollback_and_same_sequence_fork(self):
        self.advance()
        current = self.candidate.trusted_checkpoint()
        rollback = self.signed_candidate(
            checkpoint_id="TIA-ROLLBACK", sequence=1,
        )
        fork = self.signed_candidate(
            checkpoint_id="TIA-FORK", sequence=2, event_hash="e" * 64,
        )
        for candidate in (rollback, fork):
            with self.subTest(candidate=candidate.checkpoint_id):
                with self.assertRaises(TIAWitnessCheckpointConflict):
                    self.store.advance_checkpoint(expected=current, candidate=candidate)


if __name__ == "__main__":
    unittest.main()
