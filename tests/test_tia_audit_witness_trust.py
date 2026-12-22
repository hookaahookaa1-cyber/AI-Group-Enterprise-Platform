from __future__ import annotations

import base64
import unittest
from dataclasses import replace

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from tia.agents.audit_witness_history import TIAWitnessTrustedCheckpoint
from tia.agents.audit_witness_proof import TIAProofDomain, ed25519_key_id, sign_record
from tia.agents.audit_witness_trust import (
    TIAWitnessEpochTransition,
    TIAWitnessKeyDelegation,
    TIAWitnessKeyRevocation,
    TIAWitnessTrustPolicyError,
    resolve_delegated_key,
    verify_epoch_transition,
)


class TIAWitnessTrustPolicyTests(unittest.TestCase):
    def setUp(self):
        self.root = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        self.root_public = self.root.public_key()
        self.root_id = ed25519_key_id(self.root_public)
        self.signer = Ed25519PrivateKey.from_private_bytes(bytes(reversed(range(32))))
        self.signer_public = self.signer.public_key()
        self.signer_id = ed25519_key_id(self.signer_public)
        self.scope = "business:BUS-1"
        self.stream = "tia.ec08.tool-invoke.v1"

    def signed_delegation(self, **changes):
        raw = self.signer_public.public_bytes(Encoding.Raw, PublicFormat.Raw)
        encoded = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
        unsigned = TIAWitnessKeyDelegation(
            schema_version=1, key_id=self.signer_id, public_key_b64url=encoded,
            scope_ref=self.scope, stream_id=self.stream, epoch=1,
            purpose="tia-ec08-history-signing", valid_from_sequence=1,
            valid_through_sequence=100, issued_at="2026-12-22T15:00:00Z",
            root_key_id=self.root_id, signature_algorithm="ed25519-v1", signature=b"",
        )
        unsigned = replace(unsigned, **changes)
        return replace(
            unsigned,
            signature=sign_record(self.root, unsigned.body(), TIAProofDomain.KEY_DELEGATION),
        )

    def signed_revocation(self, **changes):
        unsigned = TIAWitnessKeyRevocation(
            schema_version=1, key_id=self.signer_id, scope_ref=self.scope,
            stream_id=self.stream, epoch=1, effective_sequence=50,
            compromise_boundary_known=True, reason_code="KEY_ROTATION",
            authority_id="TIA-ROOT-AUTHORITY", issued_at="2026-12-22T15:00:00Z",
            root_key_id=self.root_id, signature_algorithm="ed25519-v1", signature=b"",
        )
        unsigned = replace(unsigned, **changes)
        return replace(
            unsigned,
            signature=sign_record(self.root, unsigned.body(), TIAProofDomain.KEY_REVOCATION),
        )

    def resolve(self, *, sequence=25, delegations=None, revocations=(), purpose="tia-ec08-history-signing"):
        return resolve_delegated_key(
            (self.signed_delegation(),) if delegations is None else delegations,
            revocations, self.root_public, expected_root_key_id=self.root_id,
            scope_ref=self.scope, stream_id=self.stream, epoch=1,
            sequence=sequence, purpose=purpose,
        )

    def test_root_signed_delegation_resolves_exact_scope_purpose_and_sequence(self):
        key = self.resolve()
        self.assertEqual(ed25519_key_id(key), self.signer_id)

    def test_scope_stream_epoch_purpose_and_sequence_mismatch_fail_closed(self):
        delegation = self.signed_delegation()
        for kwargs in (
            {"scope_ref": "business:BUS-2"},
            {"stream_id": "other-stream"},
            {"epoch": 2},
            {"purpose": "group-tool-audit"},
            {"valid_from_sequence": 26},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(TIAWitnessTrustPolicyError):
                    self.resolve(delegations=(replace(
                        delegation,
                        signature=sign_record(
                            self.root,
                            replace(delegation, **kwargs, signature=b"").body(),
                            TIAProofDomain.KEY_DELEGATION,
                        ),
                        **kwargs,
                    ),))

    def test_invalid_root_signature_is_rejected(self):
        delegation = self.signed_delegation()
        altered = replace(delegation, valid_through_sequence=99)
        with self.assertRaises(TIAWitnessTrustPolicyError):
            self.resolve(delegations=(altered,))

    def test_overlapping_delegations_are_ambiguous(self):
        first = self.signed_delegation()
        second_signer = Ed25519PrivateKey.from_private_bytes(b"z" * 32)
        second_public = second_signer.public_key()
        raw = second_public.public_bytes(Encoding.Raw, PublicFormat.Raw)
        encoded = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
        unsigned = replace(
            first, key_id=ed25519_key_id(second_public), public_key_b64url=encoded,
            signature=b"",
        )
        second = replace(
            unsigned,
            signature=sign_record(self.root, unsigned.body(), TIAProofDomain.KEY_DELEGATION),
        )
        with self.assertRaisesRegex(TIAWitnessTrustPolicyError, "exactly one"):
            self.resolve(delegations=(first, second))

    def test_known_revocation_boundary_allows_prior_and_blocks_boundary_onward(self):
        revocation = self.signed_revocation()
        self.assertEqual(ed25519_key_id(self.resolve(sequence=49, revocations=(revocation,))), self.signer_id)
        with self.assertRaisesRegex(TIAWitnessTrustPolicyError, "revoked"):
            self.resolve(sequence=50, revocations=(revocation,))

    def test_unknown_compromise_boundary_revokes_all_sequences(self):
        revocation = self.signed_revocation(
            effective_sequence=None, compromise_boundary_known=False,
        )
        with self.assertRaisesRegex(TIAWitnessTrustPolicyError, "revoked"):
            self.resolve(sequence=1, revocations=(revocation,))

    def test_wrong_root_key_id_is_rejected(self):
        with self.assertRaises(TIAWitnessTrustPolicyError):
            resolve_delegated_key(
                (self.signed_delegation(),), (), self.root_public,
                expected_root_key_id="ed25519-sha256:" + "0" * 64,
                scope_ref=self.scope, stream_id=self.stream, epoch=1,
                sequence=25, purpose="tia-ec08-history-signing",
            )

    def test_root_signed_epoch_transition_binds_exact_prior_checkpoint(self):
        prior = TIAWitnessTrustedCheckpoint(
            checkpoint_id="CHK-1", scope_ref=self.scope, stream_id=self.stream,
            epoch=1, sequence=10, event_hash="a" * 64,
        )
        unsigned = TIAWitnessEpochTransition(
            schema_version=1, transition_id="TRANSITION-2",
            scope_ref=self.scope, stream_id=self.stream,
            prior_epoch=1, new_epoch=2, prior_checkpoint_id="CHK-1",
            prior_sequence=10, prior_hash="a" * 64,
            new_epoch_start_sequence=0, new_epoch_start_hash="a" * 64,
            reason_code="WITNESS_KEY_EPOCH_ROTATION", authority_id="TIA-ROOT-AUTHORITY",
            effective_at="2026-12-22T15:10:00Z", root_key_id=self.root_id,
            signature_algorithm="ed25519-v1", signature=b"",
        )
        transition = replace(
            unsigned,
            signature=sign_record(self.root, unsigned.body(), TIAProofDomain.EPOCH_TRANSITION),
        )
        next_checkpoint = verify_epoch_transition(
            transition, self.root_public, expected_root_key_id=self.root_id,
            trusted_prior_checkpoint=prior,
        )
        self.assertEqual(next_checkpoint.epoch, 2)
        self.assertEqual(next_checkpoint.sequence, 0)
        self.assertEqual(next_checkpoint.event_hash, prior.event_hash)

    def test_epoch_transition_rejects_skips_and_wrong_prior_checkpoint(self):
        prior = TIAWitnessTrustedCheckpoint(
            checkpoint_id="CHK-1", scope_ref=self.scope, stream_id=self.stream,
            epoch=1, sequence=10, event_hash="a" * 64,
        )
        unsigned = TIAWitnessEpochTransition(
            schema_version=1, transition_id="TRANSITION-3",
            scope_ref=self.scope, stream_id=self.stream,
            prior_epoch=1, new_epoch=3, prior_checkpoint_id="CHK-1",
            prior_sequence=10, prior_hash="a" * 64,
            new_epoch_start_sequence=0, new_epoch_start_hash="a" * 64,
            reason_code="RESET", authority_id="TIA-ROOT-AUTHORITY",
            effective_at="2026-12-22T15:10:00Z", root_key_id=self.root_id,
            signature_algorithm="ed25519-v1", signature=b"",
        )
        transition = replace(
            unsigned,
            signature=sign_record(self.root, unsigned.body(), TIAProofDomain.EPOCH_TRANSITION),
        )
        with self.assertRaisesRegex(TIAWitnessTrustPolicyError, "exactly one"):
            verify_epoch_transition(
                transition, self.root_public, expected_root_key_id=self.root_id,
                trusted_prior_checkpoint=prior,
            )


if __name__ == "__main__":
    unittest.main()
