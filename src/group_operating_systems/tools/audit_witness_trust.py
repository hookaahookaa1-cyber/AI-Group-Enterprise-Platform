"""Reference trust-policy validation for History-Proof keys and epochs.

The caller supplies the independently pinned root public key. This module does
not provision, store, rotate, or custody root private keys.
"""
from __future__ import annotations

import base64
import re
from dataclasses import dataclass
from datetime import datetime, timezone

from group_operating_systems.tools.audit_witness_history import HistoryProofError, TrustedCheckpoint
from group_operating_systems.tools.audit_witness_proof import (
    ProofDomain,
    ProofVerificationError,
    ed25519_key_id,
    verify_record,
)


_PROFILE_SIGNATURE = "ed25519-v1"
_HEX_256 = re.compile(r"^[0-9a-f]{64}$")
_UTC_RFC3339 = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")


class TrustPolicyError(ValueError):
    """Trust delegation, revocation, or epoch-transition evidence is invalid."""


@dataclass(frozen=True, slots=True)
class KeyDelegation:
    schema_version: int
    key_id: str
    public_key_b64url: str
    group_id: str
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
            "schema_version": self.schema_version,
            "key_id": self.key_id,
            "public_key_b64url": self.public_key_b64url,
            "group_id": self.group_id,
            "stream_id": self.stream_id,
            "epoch": self.epoch,
            "purpose": self.purpose,
            "valid_from_sequence": self.valid_from_sequence,
            "valid_through_sequence": self.valid_through_sequence,
            "issued_at": self.issued_at,
            "root_key_id": self.root_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


@dataclass(frozen=True, slots=True)
class KeyRevocation:
    schema_version: int
    key_id: str
    group_id: str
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
            "schema_version": self.schema_version,
            "key_id": self.key_id,
            "group_id": self.group_id,
            "stream_id": self.stream_id,
            "epoch": self.epoch,
            "effective_sequence": self.effective_sequence,
            "compromise_boundary_known": self.compromise_boundary_known,
            "reason_code": self.reason_code,
            "authority_id": self.authority_id,
            "issued_at": self.issued_at,
            "root_key_id": self.root_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


@dataclass(frozen=True, slots=True)
class EpochTransition:
    schema_version: int
    transition_id: str
    group_id: str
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
            "schema_version": self.schema_version,
            "transition_id": self.transition_id,
            "group_id": self.group_id,
            "stream_id": self.stream_id,
            "prior_epoch": self.prior_epoch,
            "new_epoch": self.new_epoch,
            "prior_checkpoint_id": self.prior_checkpoint_id,
            "prior_sequence": self.prior_sequence,
            "prior_hash": self.prior_hash,
            "new_epoch_start_sequence": self.new_epoch_start_sequence,
            "new_epoch_start_hash": self.new_epoch_start_hash,
            "reason_code": self.reason_code,
            "authority_id": self.authority_id,
            "effective_at": self.effective_at,
            "root_key_id": self.root_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


def _nonempty(value: str, field: str) -> None:
    if not isinstance(value, str) or not value:
        raise TrustPolicyError(f"{field} must be a non-empty string")


def _positive(value: int, field: str, *, allow_zero: bool = False) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < (0 if allow_zero else 1):
        raise TrustPolicyError(f"{field} must be a {'non-negative' if allow_zero else 'positive'} integer")


def _hash(value: str, field: str, *, allow_empty: bool = False) -> None:
    if allow_empty and value == "":
        return
    if not isinstance(value, str) or not _HEX_256.fullmatch(value):
        raise TrustPolicyError(f"{field} must be a lowercase SHA-256 hex digest")


def _utc_timestamp(value: str, field: str) -> None:
    if not isinstance(value, str) or not _UTC_RFC3339.fullmatch(value):
        raise TrustPolicyError(f"{field} must be a UTC RFC 3339 timestamp ending in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise TrustPolicyError(f"{field} must be a valid UTC RFC 3339 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise TrustPolicyError(f"{field} must be normalized to UTC")


def _root_key_id(root_public_key: object, expected_root_key_id: str) -> None:
    _nonempty(expected_root_key_id, "expected_root_key_id")
    if ed25519_key_id(root_public_key) != expected_root_key_id:
        raise TrustPolicyError("pinned root public key does not match the configured root key ID")


def _verify_root_signature(
    body: dict[str, object],
    signature: bytes,
    domain: ProofDomain,
    root_public_key: object,
) -> None:
    if not isinstance(signature, bytes) or len(signature) != 64:
        raise TrustPolicyError("root Ed25519 signature must contain exactly 64 bytes")
    try:
        verify_record(root_public_key, body, signature, domain)
    except ProofVerificationError as exc:
        raise TrustPolicyError("root signature verification failed") from exc


def verify_key_delegation(
    delegation: KeyDelegation,
    root_public_key: object,
    *,
    expected_root_key_id: str,
):
    if isinstance(delegation.schema_version, bool) or not isinstance(delegation.schema_version, int) or delegation.schema_version != 1:
        raise TrustPolicyError("unsupported key delegation schema version")
    for field in ("key_id", "public_key_b64url", "group_id", "stream_id", "purpose", "root_key_id"):
        _nonempty(getattr(delegation, field), field)
    _positive(delegation.epoch, "delegation.epoch")
    _positive(delegation.valid_from_sequence, "valid_from_sequence")
    if delegation.valid_through_sequence is not None:
        _positive(delegation.valid_through_sequence, "valid_through_sequence")
        if delegation.valid_through_sequence < delegation.valid_from_sequence:
            raise TrustPolicyError("delegation sequence range is inverted")
    _utc_timestamp(delegation.issued_at, "delegation.issued_at")
    if delegation.signature_algorithm != _PROFILE_SIGNATURE:
        raise TrustPolicyError("delegation signature algorithm is not supported")
    _root_key_id(root_public_key, expected_root_key_id)
    if delegation.root_key_id != expected_root_key_id:
        raise TrustPolicyError("delegation is not issued by the configured trust root")
    try:
        raw_public_key = base64.b64decode(
            delegation.public_key_b64url + "=" * (-len(delegation.public_key_b64url) % 4),
            altchars=b"-_",
            validate=True,
        )
        if len(raw_public_key) != 32:
            raise ValueError("wrong Ed25519 public key length")
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        delegated_public_key = Ed25519PublicKey.from_public_bytes(raw_public_key)
    except (ValueError, TypeError) as exc:
        raise TrustPolicyError("delegated Ed25519 public key encoding is invalid") from exc
    if ed25519_key_id(delegated_public_key) != delegation.key_id:
        raise TrustPolicyError("delegated key ID does not match its public key")
    _verify_root_signature(delegation.body(), delegation.signature, ProofDomain.KEY_DELEGATION, root_public_key)
    return delegated_public_key


def verify_key_revocation(
    revocation: KeyRevocation,
    root_public_key: object,
    *,
    expected_root_key_id: str,
) -> None:
    if isinstance(revocation.schema_version, bool) or not isinstance(revocation.schema_version, int) or revocation.schema_version != 1:
        raise TrustPolicyError("unsupported key revocation schema version")
    for field in ("key_id", "group_id", "stream_id", "reason_code", "authority_id", "root_key_id"):
        _nonempty(getattr(revocation, field), field)
    _positive(revocation.epoch, "revocation.epoch")
    if not isinstance(revocation.compromise_boundary_known, bool):
        raise TrustPolicyError("compromise_boundary_known must be a boolean")
    if revocation.compromise_boundary_known:
        _positive(revocation.effective_sequence, "effective_sequence")
    elif revocation.effective_sequence is not None:
        raise TrustPolicyError("unknown compromise boundary must not carry an effective sequence")
    _utc_timestamp(revocation.issued_at, "revocation.issued_at")
    if revocation.signature_algorithm != _PROFILE_SIGNATURE:
        raise TrustPolicyError("revocation signature algorithm is not supported")
    _root_key_id(root_public_key, expected_root_key_id)
    if revocation.root_key_id != expected_root_key_id:
        raise TrustPolicyError("revocation is not issued by the configured trust root")
    _verify_root_signature(revocation.body(), revocation.signature, ProofDomain.KEY_REVOCATION, root_public_key)


def resolve_delegated_key(
    delegations: tuple[KeyDelegation, ...],
    revocations: tuple[KeyRevocation, ...],
    root_public_key: object,
    *,
    expected_root_key_id: str,
    group_id: str,
    stream_id: str,
    epoch: int,
    sequence: int,
    purpose: str,
):
    """Resolve exactly one trusted key for an exact scope, purpose and sequence."""
    _nonempty(group_id, "group_id")
    _nonempty(stream_id, "stream_id")
    _nonempty(purpose, "purpose")
    _positive(epoch, "epoch")
    _positive(sequence, "sequence")
    verified = [
        (delegation, verify_key_delegation(
            delegation, root_public_key, expected_root_key_id=expected_root_key_id
        ))
        for delegation in delegations
    ]
    candidates = [
        (delegation, public_key)
        for delegation, public_key in verified
        if delegation.group_id == group_id
        and delegation.stream_id == stream_id
        and delegation.epoch == epoch
        and delegation.purpose == purpose
        and delegation.valid_from_sequence <= sequence
        and (
            delegation.valid_through_sequence is None
            or sequence <= delegation.valid_through_sequence
        )
    ]
    if len(candidates) != 1:
        raise TrustPolicyError("trust policy must resolve exactly one active delegated key")
    selected, selected_public_key = candidates[0]

    for revocation in revocations:
        verify_key_revocation(
            revocation, root_public_key, expected_root_key_id=expected_root_key_id
        )
        if (
            revocation.key_id == selected.key_id
            and revocation.group_id == group_id
            and revocation.stream_id == stream_id
            and revocation.epoch == epoch
        ):
            if not revocation.compromise_boundary_known or sequence >= revocation.effective_sequence:
                raise TrustPolicyError("delegated key is revoked for the requested sequence")

    return selected_public_key


def verify_epoch_transition(
    transition: EpochTransition,
    root_public_key: object,
    *,
    expected_root_key_id: str,
    trusted_prior_checkpoint: TrustedCheckpoint,
) -> TrustedCheckpoint:
    if isinstance(transition.schema_version, bool) or not isinstance(transition.schema_version, int) or transition.schema_version != 1:
        raise TrustPolicyError("unsupported epoch transition schema version")
    for field in (
        "transition_id", "group_id", "stream_id", "prior_checkpoint_id",
        "reason_code", "authority_id", "root_key_id",
    ):
        _nonempty(getattr(transition, field), field)
    _positive(transition.prior_epoch, "prior_epoch")
    _positive(transition.new_epoch, "new_epoch")
    _positive(transition.prior_sequence, "prior_sequence", allow_zero=True)
    _positive(transition.new_epoch_start_sequence, "new_epoch_start_sequence", allow_zero=True)
    _hash(transition.prior_hash, "prior_hash", allow_empty=transition.prior_sequence == 0)
    _hash(transition.new_epoch_start_hash, "new_epoch_start_hash", allow_empty=transition.new_epoch_start_sequence == 0 and transition.prior_hash == "")
    _utc_timestamp(transition.effective_at, "effective_at")
    if transition.signature_algorithm != _PROFILE_SIGNATURE:
        raise TrustPolicyError("epoch transition signature algorithm is not supported")
    _root_key_id(root_public_key, expected_root_key_id)
    if transition.root_key_id != expected_root_key_id:
        raise TrustPolicyError("epoch transition is not authorized by the configured trust root")
    if (
        transition.group_id != trusted_prior_checkpoint.group_id
        or transition.stream_id != trusted_prior_checkpoint.stream_id
        or transition.prior_epoch != trusted_prior_checkpoint.epoch
        or transition.prior_checkpoint_id != trusted_prior_checkpoint.checkpoint_id
        or transition.prior_sequence != trusted_prior_checkpoint.sequence
        or transition.prior_hash != trusted_prior_checkpoint.event_hash
    ):
        raise TrustPolicyError("epoch transition does not bind the exact prior trusted checkpoint")
    if transition.new_epoch != transition.prior_epoch + 1:
        raise TrustPolicyError("epoch transition must advance exactly one epoch")
    if transition.new_epoch_start_sequence != 0:
        raise TrustPolicyError("new epoch must begin from its explicit sequence-zero transition checkpoint")
    if transition.new_epoch_start_hash != transition.prior_hash:
        raise TrustPolicyError("new epoch start hash must carry the prior epoch's final hash")
    _verify_root_signature(
        transition.body(), transition.signature, ProofDomain.EPOCH_TRANSITION, root_public_key
    )
    return TrustedCheckpoint(
        checkpoint_id=transition.transition_id,
        group_id=transition.group_id,
        stream_id=transition.stream_id,
        epoch=transition.new_epoch,
        sequence=transition.new_epoch_start_sequence,
        event_hash=transition.new_epoch_start_hash,
    )
