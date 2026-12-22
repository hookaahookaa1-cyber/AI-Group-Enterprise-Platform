"""TIA EC-08 root-signed key delegation, revocation and epoch-transition policy.

The caller supplies an independently pinned root public key. This module does
not provision, persist or custody root/delegated private keys or checkpoints.
"""
from __future__ import annotations

import base64
import re
from dataclasses import dataclass
from datetime import datetime, timezone

from .audit_witness_history import TIAWitnessTrustedCheckpoint
from .audit_witness_proof import (
    TIAProofDomain,
    TIAProofVerificationError,
    ed25519_key_id,
    verify_record,
)


_SIGNATURE = "ed25519-v1"
_HEX_256 = re.compile(r"^[0-9a-f]{64}$")
_UTC = re.compile(r"^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(?:\\.\\d+)?Z$")
_ALLOWED_PURPOSES = frozenset({
    "tia-ec08-history-signing",
    "tia-ec08-checkpoint-signing",
})


class TIAWitnessTrustPolicyError(ValueError):
    """TIA witness delegation, revocation or epoch-transition evidence is invalid."""


@dataclass(frozen=True, slots=True)
class TIAWitnessKeyDelegation:
    schema_version: int
    key_id: str
    public_key_b64url: str
    scope_ref: str
    stream_id: str
    epoch: int
    purpose: str
    valid_from_sequence: int
    valid_through_sequence: int | None
    issued_at: str
    root_key_id: str
    signature_algorithm: str
    signature: bytes

    def body(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version, "key_id": self.key_id,
            "public_key_b64url": self.public_key_b64url, "scope_ref": self.scope_ref,
            "stream_id": self.stream_id, "epoch": self.epoch, "purpose": self.purpose,
            "valid_from_sequence": self.valid_from_sequence,
            "valid_through_sequence": self.valid_through_sequence,
            "issued_at": self.issued_at, "root_key_id": self.root_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


@dataclass(frozen=True, slots=True)
class TIAWitnessKeyRevocation:
    schema_version: int
    key_id: str
    scope_ref: str
    stream_id: str
    epoch: int
    effective_sequence: int | None
    compromise_boundary_known: bool
    reason_code: str
    authority_id: str
    issued_at: str
    root_key_id: str
    signature_algorithm: str
    signature: bytes

    def body(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version, "key_id": self.key_id,
            "scope_ref": self.scope_ref, "stream_id": self.stream_id,
            "epoch": self.epoch, "effective_sequence": self.effective_sequence,
            "compromise_boundary_known": self.compromise_boundary_known,
            "reason_code": self.reason_code, "authority_id": self.authority_id,
            "issued_at": self.issued_at, "root_key_id": self.root_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


@dataclass(frozen=True, slots=True)
class TIAWitnessEpochTransition:
    schema_version: int
    transition_id: str
    scope_ref: str
    stream_id: str
    prior_epoch: int
    new_epoch: int
    prior_checkpoint_id: str
    prior_sequence: int
    prior_hash: str
    new_epoch_start_sequence: int
    new_epoch_start_hash: str
    reason_code: str
    authority_id: str
    effective_at: str
    root_key_id: str
    signature_algorithm: str
    signature: bytes

    def body(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version, "transition_id": self.transition_id,
            "scope_ref": self.scope_ref, "stream_id": self.stream_id,
            "prior_epoch": self.prior_epoch, "new_epoch": self.new_epoch,
            "prior_checkpoint_id": self.prior_checkpoint_id,
            "prior_sequence": self.prior_sequence, "prior_hash": self.prior_hash,
            "new_epoch_start_sequence": self.new_epoch_start_sequence,
            "new_epoch_start_hash": self.new_epoch_start_hash,
            "reason_code": self.reason_code, "authority_id": self.authority_id,
            "effective_at": self.effective_at, "root_key_id": self.root_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


def _nonempty(value: object, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise TIAWitnessTrustPolicyError(f"{field} must be a non-empty string")


def _positive(value: object, field: str, *, zero: bool = False) -> None:
    if type(value) is not int or value < (0 if zero else 1):
        raise TIAWitnessTrustPolicyError(f"{field} must be a {'non-negative' if zero else 'positive'} integer")


def _hash(value: object, field: str, *, empty: bool = False) -> None:
    if empty and value == "":
        return
    if not isinstance(value, str) or not _HEX_256.fullmatch(value):
        raise TIAWitnessTrustPolicyError(f"{field} must be lowercase SHA-256 hex")


def _utc(value: object, field: str) -> None:
    if not isinstance(value, str) or not _UTC.fullmatch(value):
        raise TIAWitnessTrustPolicyError(f"{field} must be UTC RFC 3339 ending in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise TIAWitnessTrustPolicyError(f"{field} is not a valid UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise TIAWitnessTrustPolicyError(f"{field} must be normalized to UTC")


def _root(root_public_key: object, expected_root_key_id: str) -> None:
    _nonempty(expected_root_key_id, "expected_root_key_id")
    if ed25519_key_id(root_public_key) != expected_root_key_id:
        raise TIAWitnessTrustPolicyError("pinned TIA root public key does not match configured root key ID")


def _verify_root(body: dict[str, object], signature: bytes, domain: TIAProofDomain, root_public_key: object) -> None:
    if not isinstance(signature, bytes) or len(signature) != 64:
        raise TIAWitnessTrustPolicyError("root Ed25519 signature must contain exactly 64 bytes")
    try:
        verify_record(root_public_key, body, signature, domain)
    except TIAProofVerificationError as exc:
        raise TIAWitnessTrustPolicyError("TIA root signature verification failed") from exc


def verify_key_delegation(
    delegation: TIAWitnessKeyDelegation,
    root_public_key: object,
    *,
    expected_root_key_id: str,
):
    if type(delegation.schema_version) is not int or delegation.schema_version != 1:
        raise TIAWitnessTrustPolicyError("unsupported TIA key delegation schema")
    for field in ("key_id", "public_key_b64url", "scope_ref", "stream_id", "purpose", "root_key_id"):
        _nonempty(getattr(delegation, field), field)
    _positive(delegation.epoch, "epoch")
    _positive(delegation.valid_from_sequence, "valid_from_sequence")
    if delegation.valid_through_sequence is not None:
        _positive(delegation.valid_through_sequence, "valid_through_sequence")
        if delegation.valid_through_sequence < delegation.valid_from_sequence:
            raise TIAWitnessTrustPolicyError("delegation sequence range is inverted")
    _utc(delegation.issued_at, "issued_at")
    if delegation.purpose not in _ALLOWED_PURPOSES:
        raise TIAWitnessTrustPolicyError("delegation purpose is not in the exact TIA allowlist")
    if delegation.signature_algorithm != _SIGNATURE:
        raise TIAWitnessTrustPolicyError("unsupported TIA delegation signature algorithm")
    _root(root_public_key, expected_root_key_id)
    if delegation.root_key_id != expected_root_key_id:
        raise TIAWitnessTrustPolicyError("delegation is not issued by the configured TIA root")
    try:
        encoded = delegation.public_key_b64url
        raw = base64.b64decode(encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True)
        if len(raw) != 32:
            raise ValueError("wrong Ed25519 public key length")
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        public_key = Ed25519PublicKey.from_public_bytes(raw)
    except (ValueError, TypeError) as exc:
        raise TIAWitnessTrustPolicyError("delegated TIA Ed25519 public key encoding is invalid") from exc
    if ed25519_key_id(public_key) != delegation.key_id:
        raise TIAWitnessTrustPolicyError("delegated key ID does not match its public key")
    _verify_root(delegation.body(), delegation.signature, TIAProofDomain.KEY_DELEGATION, root_public_key)
    return public_key


def verify_key_revocation(
    revocation: TIAWitnessKeyRevocation,
    root_public_key: object,
    *,
    expected_root_key_id: str,
) -> None:
    if type(revocation.schema_version) is not int or revocation.schema_version != 1:
        raise TIAWitnessTrustPolicyError("unsupported TIA key revocation schema")
    for field in ("key_id", "scope_ref", "stream_id", "reason_code", "authority_id", "root_key_id"):
        _nonempty(getattr(revocation, field), field)
    _positive(revocation.epoch, "epoch")
    if not isinstance(revocation.compromise_boundary_known, bool):
        raise TIAWitnessTrustPolicyError("compromise_boundary_known must be boolean")
    if revocation.compromise_boundary_known:
        _positive(revocation.effective_sequence, "effective_sequence")
    elif revocation.effective_sequence is not None:
        raise TIAWitnessTrustPolicyError("unknown compromise boundary cannot carry effective_sequence")
    _utc(revocation.issued_at, "issued_at")
    if revocation.signature_algorithm != _SIGNATURE:
        raise TIAWitnessTrustPolicyError("unsupported TIA revocation signature algorithm")
    _root(root_public_key, expected_root_key_id)
    if revocation.root_key_id != expected_root_key_id:
        raise TIAWitnessTrustPolicyError("revocation is not issued by configured TIA root")
    _verify_root(revocation.body(), revocation.signature, TIAProofDomain.KEY_REVOCATION, root_public_key)


def resolve_delegated_key(
    delegations: tuple[TIAWitnessKeyDelegation, ...],
    revocations: tuple[TIAWitnessKeyRevocation, ...],
    root_public_key: object,
    *,
    expected_root_key_id: str,
    scope_ref: str,
    stream_id: str,
    epoch: int,
    sequence: int,
    purpose: str,
):
    _nonempty(scope_ref, "scope_ref")
    _nonempty(stream_id, "stream_id")
    _positive(epoch, "epoch")
    _positive(sequence, "sequence")
    if purpose not in _ALLOWED_PURPOSES:
        raise TIAWitnessTrustPolicyError("requested purpose is not in the exact TIA allowlist")
    verified = [
        (item, verify_key_delegation(item, root_public_key, expected_root_key_id=expected_root_key_id))
        for item in delegations
    ]
    candidates = [
        (item, key) for item, key in verified
        if item.scope_ref == scope_ref and item.stream_id == stream_id
        and item.epoch == epoch and item.purpose == purpose
        and item.valid_from_sequence <= sequence
        and (item.valid_through_sequence is None or sequence <= item.valid_through_sequence)
    ]
    if len(candidates) != 1:
        raise TIAWitnessTrustPolicyError("exactly one active TIA key delegation must match scope/purpose/sequence")
    selected, public_key = candidates[0]
    for item in revocations:
        verify_key_revocation(item, root_public_key, expected_root_key_id=expected_root_key_id)
        if (
            item.key_id == selected.key_id and item.scope_ref == scope_ref
            and item.stream_id == stream_id and item.epoch == epoch
        ):
            if not item.compromise_boundary_known or sequence >= item.effective_sequence:
                raise TIAWitnessTrustPolicyError("TIA delegated key is revoked for requested sequence")
    return public_key


def verify_epoch_transition(
    transition: TIAWitnessEpochTransition,
    root_public_key: object,
    *,
    expected_root_key_id: str,
    trusted_prior_checkpoint: TIAWitnessTrustedCheckpoint,
) -> TIAWitnessTrustedCheckpoint:
    if type(transition.schema_version) is not int or transition.schema_version != 1:
        raise TIAWitnessTrustPolicyError("unsupported TIA epoch transition schema")
    for field in (
        "transition_id", "scope_ref", "stream_id", "prior_checkpoint_id",
        "reason_code", "authority_id", "root_key_id",
    ):
        _nonempty(getattr(transition, field), field)
    _positive(transition.prior_epoch, "prior_epoch")
    _positive(transition.new_epoch, "new_epoch")
    _positive(transition.prior_sequence, "prior_sequence", zero=True)
    _positive(transition.new_epoch_start_sequence, "new_epoch_start_sequence", zero=True)
    _hash(transition.prior_hash, "prior_hash")
    _hash(transition.new_epoch_start_hash, "new_epoch_start_hash")
    _utc(transition.effective_at, "effective_at")
    if transition.signature_algorithm != _SIGNATURE:
        raise TIAWitnessTrustPolicyError("unsupported TIA epoch transition signature algorithm")
    _root(root_public_key, expected_root_key_id)
    if transition.root_key_id != expected_root_key_id:
        raise TIAWitnessTrustPolicyError("epoch transition is not authorized by configured TIA root")
    if (
        transition.scope_ref != trusted_prior_checkpoint.scope_ref
        or transition.stream_id != trusted_prior_checkpoint.stream_id
        or transition.prior_epoch != trusted_prior_checkpoint.epoch
        or transition.prior_checkpoint_id != trusted_prior_checkpoint.checkpoint_id
        or transition.prior_sequence != trusted_prior_checkpoint.sequence
        or transition.prior_hash != trusted_prior_checkpoint.event_hash
    ):
        raise TIAWitnessTrustPolicyError("epoch transition does not bind exact prior trusted checkpoint")
    if transition.new_epoch != transition.prior_epoch + 1:
        raise TIAWitnessTrustPolicyError("TIA epoch transition must advance exactly one epoch")
    if transition.new_epoch_start_sequence != 0 or transition.new_epoch_start_hash != transition.prior_hash:
        raise TIAWitnessTrustPolicyError("new TIA epoch must start at sequence zero carrying prior terminal hash")
    _verify_root(transition.body(), transition.signature, TIAProofDomain.EPOCH_TRANSITION, root_public_key)
    return TIAWitnessTrustedCheckpoint(
        checkpoint_id=transition.transition_id, scope_ref=transition.scope_ref,
        stream_id=transition.stream_id, epoch=transition.new_epoch,
        sequence=0, event_hash=transition.new_epoch_start_hash,
    )
