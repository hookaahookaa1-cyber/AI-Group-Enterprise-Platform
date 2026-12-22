from __future__ import annotations

import unittest
from dataclasses import replace

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from tia.agents.audit_witness_history import (
    TIAWitnessTrustedCheckpoint,
    VerifiedTIAWitnessHistory,
)
from tia.agents.audit_witness_proof import TIAProofDomain, ed25519_key_id, sign_record
from tia.agents.audit_witness_trust import TIAWitnessKeyDelegation
from tia.agents.audit_witness_checkpoint import (
    InMemoryTIAWitnessCheckpointStore,
    TIAWitnessCheckpointAttestation,
    TIAWitnessCheckpointConflict,
    TIAWitnessCheckpointCoordinator,
)


class TIAWitnessCheckpointCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.root = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        self.root_public = self.root.public_key()
        self.root_id = ed25519_key_id(self.root_public)
        self.signer = Ed25519PrivateKey.from_private_bytes(bytes(reversed(range(32))))
        self.signer_public = self.signer.public_key()
        self.signer_id = ed25519_key_id(self.signer_public)
        self.expected = TIAWitnessTrustedCheckpoint(
            checkpoint_id="TIA-CHK-1", scope_ref="business:BUS-1",
            stream_id="tia.ec08.tool-invoke.v1", epoch=1,
            sequence=1, event_hash="a" * 64,
        )
        self.history = VerifiedTIAWitnessHistory(
            scope_ref=self.expected.scope_ref, stream_id=self.expected.stream_id,
            epoch=1, start_checkpoint_id=self.expected.checkpoint_id,
            start_sequence=self.expected.sequence, start_hash=self.expected.event_hash,
            first_sequence=2, last_sequence=2, record_count=1, page_count=1,
            ordered_history_root="c" * 64, terminal_event_hash="f" * 64,
            manifest_digest="d" * 64, signing_key_id="history-key",
        )
        raw = self.signer_public.public_bytes(Encoding.Raw, PublicFormat.Raw)
        import base64
        encoded = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
        unsigned = TIAWitnessKeyDelegation(
            schema_version=1, key_id=self.signer_id, public_key_b64url=encoded,
            scope_ref=self.expected.scope_ref, stream_id=self.expected.stream_id,
            epoch=1, purpose="tia-ec08-checkpoint-signing",
            valid_from_sequence=2, valid_through_sequence=100,
            issued_at="2026-12-22T15:00:00Z", root_key_id=self.root_id,
            signature_algorithm="ed25519-v1", signature=b"",
        )
        self.delegation = replace(
            unsigned,
            signature=sign_record(self.root, unsigned.body(), TIAProofDomain.KEY_DELEGATION),
        )
        self.store = InMemoryTIAWitnessCheckpointStore(self.expected)
        self.coordinator = TIAWitnessCheckpointCoordinator(
            self.store, self.root_public, expected_root_key_id=self.root_id,
            delegations=(self.delegation,),
        )
        self.candidate = self.signed_candidate()

    def signed_candidate(self, **changes):
        unsigned = TIAWitnessCheckpointAttestation(
            schema_version=1, checkpoint_id="TIA-CHK-2",
            scope_ref=self.expected.scope_ref, stream_id=self.expected.stream_id,
            epoch=1, sequence=2, event_hash="f" * 64,
            manifest_digest=self.history.manifest_digest,
            previous_checkpoint_id=self.expected.checkpoint_id,
            previous_sequence=self.expected.sequence, previous_hash=self.expected.event_hash,
            issued_at="2026-12-22T15:05:00Z", signing_key_id=self.signer_id,
            signature_algorithm="ed25519-v1", signature=b"",
        )
        unsigned = replace(unsigned, **changes)
        return replace(
            unsigned,
            signature=sign_record(self.signer, unsigned.body(), TIAProofDomain.CHECKPOINT),
        )

    def test_verified_history_advances_checkpoint_with_exact_cas(self):
        result = self.coordinator.advance(self.expected, self.candidate, self.history)
        self.assertEqual(result, self.candidate)
        self.assertEqual(
            self.store.read_checkpoint(self.expected.scope_ref, self.expected.stream_id),
            self.candidate.trusted_checkpoint(),
        )

    def test_exact_replay_returns_same_checkpoint_attestation(self):
        first = self.coordinator.advance(self.expected, self.candidate, self.history)
        second = self.coordinator.advance(self.expected, self.candidate, self.history)
        self.assertEqual(first, second)

    def test_lost_cas_response_resolves_same_candidate_identity(self):
        self.store.lose_advance_response_once = True
        result = self.coordinator.advance(self.expected, self.candidate, self.history)
        self.assertEqual(result, self.candidate)
        self.assertEqual(
            self.store.read_checkpoint(self.expected.scope_ref, self.expected.stream_id),
            self.candidate.trusted_checkpoint(),
        )

    def test_stale_expected_checkpoint_is_rejected(self):
        self.coordinator.advance(self.expected, self.candidate, self.history)
        competing = self.signed_candidate(
            checkpoint_id="TIA-CHK-COMPETING", event_hash="e" * 64,
        )
        with self.assertRaises(TIAWitnessCheckpointConflict):
            self.coordinator.advance(self.expected, competing, self.history)

    def test_candidate_must_strictly_extend_verified_history_and_prior_head(self):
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
                candidate = self.signed_candidate(**changes)
                with self.assertRaises(TIAWitnessCheckpointConflict):
                    self.coordinator.advance(self.expected, candidate, self.history)

    def test_checkpoint_requires_authenticated_complete_history_report(self):
        untrusted = replace(self.history, authenticated=False)
        with self.assertRaises(TIAWitnessCheckpointConflict):
            self.coordinator.advance(self.expected, self.candidate, untrusted)
        incomplete = replace(self.history, completeness_attested=False)
        with self.assertRaises(TIAWitnessCheckpointConflict):
            self.coordinator.advance(self.expected, self.candidate, incomplete)

    def test_invalid_checkpoint_signature_is_rejected(self):
        altered = replace(self.candidate, signature=b"x" * 64)
        with self.assertRaises(TIAWitnessCheckpointConflict):
            self.coordinator.advance(self.expected, altered, self.history)

    def test_checkpoint_key_must_be_delegated_for_exact_checkpoint_purpose(self):
        wrong_purpose = replace(
            self.delegation, purpose="tia-ec08-history-signing", signature=b"",
        )
        wrong_purpose = replace(
            wrong_purpose,
            signature=sign_record(self.root, wrong_purpose.body(), TIAProofDomain.KEY_DELEGATION),
        )
        coordinator = TIAWitnessCheckpointCoordinator(
            self.store, self.root_public, expected_root_key_id=self.root_id,
            delegations=(wrong_purpose,),
        )
        with self.assertRaises(TIAWitnessCheckpointConflict):
            coordinator.advance(self.expected, self.candidate, self.history)

    def test_store_compare_and_set_rejects_rollback_and_same_sequence_fork(self):
        rollback = self.signed_candidate(
            checkpoint_id="TIA-ROLLBACK", sequence=1,
        )
        fork = self.signed_candidate(
            checkpoint_id="TIA-FORK", event_hash="b" * 64,
        )
        for candidate in (rollback, fork):
            with self.subTest(candidate=candidate.checkpoint_id):
                with self.assertRaises(TIAWitnessCheckpointConflict):
                    self.coordinator.advance(self.expected, candidate, self.history)


if __name__ == "__main__":
    unittest.main()
