import base64
import hashlib
import unittest
from dataclasses import replace

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from group_operating_systems.tools.audit_witness_history import TrustedCheckpoint
from group_operating_systems.tools.audit_witness_proof import (
    ProofDomain,
    ed25519_key_id,
    sign_record,
)
from group_operating_systems.tools.audit_witness_trust import (
    EpochTransition,
    KeyDelegation,
    KeyRevocation,
    TrustPolicyError,
    resolve_delegated_key,
    verify_epoch_transition,
    verify_key_delegation,
    verify_key_revocation,
)


class AuditWitnessTrustPolicyTests(unittest.TestCase):
    def setUp(self):
        self.root_private = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        self.root_public = self.root_private.public_key()
        self.root_key_id = ed25519_key_id(self.root_public)
        self.signing_private = Ed25519PrivateKey.from_private_bytes(bytes(range(1, 33)))
        self.signing_public = self.signing_private.public_key()
        self.signing_key_id = ed25519_key_id(self.signing_public)
        self.public_key_b64url = base64.urlsafe_b64encode(
            self.signing_public.public_bytes(Encoding.Raw, PublicFormat.Raw)
        ).rstrip(b"=").decode("ascii")

    def delegation(self, **changes):
        unsigned = KeyDelegation(
            schema_version=1,
            key_id=self.signing_key_id,
            public_key_b64url=self.public_key_b64url,
            group_id="G-1",
            stream_id="S-1",
            epoch=1,
            purpose="history-proof-signing",
            valid_from_sequence=1,
            valid_through_sequence=10,
            issued_at="2026-12-04T02:00:00Z",
            root_key_id=self.root_key_id,
            signature_algorithm="ed25519-v1",
            signature=bytes(64),
        )
        unsigned = replace(unsigned, **changes)
        return replace(
            unsigned,
            signature=sign_record(self.root_private, unsigned.body(), ProofDomain.KEY_DELEGATION),
        )

    def revocation(self, **changes):
        unsigned = KeyRevocation(
            schema_version=1,
            key_id=self.signing_key_id,
            group_id="G-1",
            stream_id="S-1",
            epoch=1,
            effective_sequence=5,
            compromise_boundary_known=True,
            reason_code="KEY_ROTATION",
            authority_id="root-operator",
            issued_at="2026-12-04T02:00:00Z",
            root_key_id=self.root_key_id,
            signature_algorithm="ed25519-v1",
            signature=bytes(64),
        )
        unsigned = replace(unsigned, **changes)
        return replace(
            unsigned,
            signature=sign_record(self.root_private, unsigned.body(), ProofDomain.KEY_REVOCATION),
        )

    def test_delegated_key_id_is_derived_from_exact_public_key(self):
        delegation = self.delegation()
        public_key = verify_key_delegation(
            delegation, self.root_public, expected_root_key_id=self.root_key_id
        )
        self.assertEqual(ed25519_key_id(public_key), delegation.key_id)

    def test_resolver_selects_exact_scope_purpose_epoch_and_sequence(self):
        delegation = self.delegation()
        resolved = resolve_delegated_key(
            (delegation,), (), self.root_public,
            expected_root_key_id=self.root_key_id,
            group_id="G-1", stream_id="S-1", epoch=1, sequence=4,
            purpose="history-proof-signing",
        )
        self.assertEqual(
            resolved.public_bytes(Encoding.Raw, PublicFormat.Raw),
            self.signing_public.public_bytes(Encoding.Raw, PublicFormat.Raw),
        )

    def test_wrong_scope_or_purpose_fails_closed(self):
        delegation = self.delegation()
        with self.assertRaises(TrustPolicyError):
            resolve_delegated_key(
                (delegation,), (), self.root_public,
                expected_root_key_id=self.root_key_id,
                group_id="G-2", stream_id="S-1", epoch=1, sequence=4,
                purpose="history-proof-signing",
            )

    def test_sequence_outside_delegation_window_fails_closed(self):
        delegation = self.delegation()
        with self.assertRaises(TrustPolicyError):
            resolve_delegated_key(
                (delegation,), (), self.root_public,
                expected_root_key_id=self.root_key_id,
                group_id="G-1", stream_id="S-1", epoch=1, sequence=11,
                purpose="history-proof-signing",
            )

    def test_overlapping_active_delegations_are_rejected_as_ambiguous(self):
        first = self.delegation()
        second_private = Ed25519PrivateKey.from_private_bytes(bytes(range(2, 34)))
        second_public = second_private.public_key()
        second_b64 = base64.urlsafe_b64encode(
            second_public.public_bytes(Encoding.Raw, PublicFormat.Raw)
        ).rstrip(b"=").decode("ascii")
        second_unsigned = replace(
            first,
            key_id=ed25519_key_id(second_public),
            public_key_b64url=second_b64,
            signature=bytes(64),
        )
        second = replace(
            second_unsigned,
            signature=sign_record(self.root_private, second_unsigned.body(), ProofDomain.KEY_DELEGATION),
        )
        with self.assertRaises(TrustPolicyError):
            resolve_delegated_key(
                (first, second), (), self.root_public,
                expected_root_key_id=self.root_key_id,
                group_id="G-1", stream_id="S-1", epoch=1, sequence=4,
                purpose="history-proof-signing",
            )

    def test_root_key_id_mismatch_is_rejected(self):
        with self.assertRaises(TrustPolicyError):
            verify_key_delegation(
                self.delegation(), self.root_public, expected_root_key_id="wrong-root"
            )

    def test_delegation_signature_tampering_is_rejected(self):
        delegation = self.delegation()
        tampered = replace(delegation, purpose="receipt-only")
        with self.assertRaises(TrustPolicyError):
            verify_key_delegation(
                tampered, self.root_public, expected_root_key_id=self.root_key_id
            )

    def test_revocation_applies_from_its_effective_sequence(self):
        delegation = self.delegation()
        revocation = self.revocation()
        before = resolve_delegated_key(
            (delegation,), (revocation,), self.root_public,
            expected_root_key_id=self.root_key_id,
            group_id="G-1", stream_id="S-1", epoch=1, sequence=4,
            purpose="history-proof-signing",
        )
        self.assertEqual(ed25519_key_id(before), self.signing_key_id)
        with self.assertRaises(TrustPolicyError):
            resolve_delegated_key(
                (delegation,), (revocation,), self.root_public,
                expected_root_key_id=self.root_key_id,
                group_id="G-1", stream_id="S-1", epoch=1, sequence=5,
                purpose="history-proof-signing",
            )

    def test_unknown_compromise_boundary_revokes_key_for_all_sequences(self):
        delegation = self.delegation()
        revocation = self.revocation(
            effective_sequence=None,
            compromise_boundary_known=False,
        )
        with self.assertRaises(TrustPolicyError):
            resolve_delegated_key(
                (delegation,), (revocation,), self.root_public,
                expected_root_key_id=self.root_key_id,
                group_id="G-1", stream_id="S-1", epoch=1, sequence=2,
                purpose="history-proof-signing",
            )

    def test_revocation_with_inconsistent_unknown_boundary_is_rejected(self):
        revocation = self.revocation(
            effective_sequence=5,
            compromise_boundary_known=False,
        )
        with self.assertRaises(TrustPolicyError):
            verify_key_revocation(
                revocation, self.root_public, expected_root_key_id=self.root_key_id
            )

    def test_revocation_signature_tampering_is_rejected(self):
        revocation = self.revocation()
        tampered = replace(revocation, reason_code="OTHER")
        with self.assertRaises(TrustPolicyError):
            verify_key_revocation(
                tampered, self.root_public, expected_root_key_id=self.root_key_id
            )

    def transition(self, checkpoint, **changes):
        unsigned = EpochTransition(
            schema_version=1,
            transition_id="transition-1",
            group_id=checkpoint.group_id,
            stream_id=checkpoint.stream_id,
            prior_epoch=checkpoint.epoch,
            new_epoch=checkpoint.epoch + 1,
            prior_checkpoint_id=checkpoint.checkpoint_id,
            prior_sequence=checkpoint.sequence,
            prior_hash=checkpoint.event_hash,
            new_epoch_start_sequence=0,
            new_epoch_start_hash=checkpoint.event_hash,
            reason_code="EPOCH_ROTATION",
            authority_id="root-operator",
            effective_at="2026-12-04T02:00:00Z",
            root_key_id=self.root_key_id,
            signature_algorithm="ed25519-v1",
            signature=bytes(64),
        )
        unsigned = replace(unsigned, **changes)
        return replace(
            unsigned,
            signature=sign_record(self.root_private, unsigned.body(), ProofDomain.EPOCH_TRANSITION),
        )

    def test_epoch_transition_returns_checkpoint_bound_to_prior_epoch(self):
        prior_hash = hashlib.sha256(b"prior-head").hexdigest()
        prior = TrustedCheckpoint("checkpoint-9", "G-1", "S-1", 1, 9, prior_hash)
        transition = self.transition(prior)
        new_checkpoint = verify_epoch_transition(
            transition, self.root_public,
            expected_root_key_id=self.root_key_id,
            trusted_prior_checkpoint=prior,
        )
        self.assertEqual(
            (new_checkpoint.checkpoint_id, new_checkpoint.epoch, new_checkpoint.sequence),
            ("transition-1", 2, 0),
        )
        self.assertEqual(new_checkpoint.event_hash, prior_hash)

    def test_epoch_transition_requires_exact_prior_checkpoint(self):
        prior = TrustedCheckpoint("checkpoint-9", "G-1", "S-1", 1, 9, hashlib.sha256(b"prior").hexdigest())
        transition = self.transition(prior)
        wrong = replace(prior, sequence=8)
        with self.assertRaises(TrustPolicyError):
            verify_epoch_transition(
                transition, self.root_public,
                expected_root_key_id=self.root_key_id,
                trusted_prior_checkpoint=wrong,
            )

    def test_epoch_transition_cannot_skip_epoch_numbers(self):
        prior = TrustedCheckpoint("checkpoint-9", "G-1", "S-1", 1, 9, hashlib.sha256(b"prior").hexdigest())
        transition = self.transition(prior, new_epoch=3)
        with self.assertRaises(TrustPolicyError):
            verify_epoch_transition(
                transition, self.root_public,
                expected_root_key_id=self.root_key_id,
                trusted_prior_checkpoint=prior,
            )

    def test_epoch_transition_signature_tampering_is_rejected(self):
        prior = TrustedCheckpoint("checkpoint-9", "G-1", "S-1", 1, 9, hashlib.sha256(b"prior").hexdigest())
        transition = self.transition(prior)
        tampered = replace(transition, authority_id="different-authority")
        with self.assertRaises(TrustPolicyError):
            verify_epoch_transition(
                tampered, self.root_public,
                expected_root_key_id=self.root_key_id,
                trusted_prior_checkpoint=prior,
            )


if __name__ == "__main__":
    unittest.main()
