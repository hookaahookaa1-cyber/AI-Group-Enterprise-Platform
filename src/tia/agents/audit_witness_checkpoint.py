"""TIA EC-08 signed checkpoint and monotonic compare-and-set reference contract.

The store protocol is provider-neutral. The included in-memory store is a
conformance double only and is not an independent anti-rollback authority.
"""
from __future__ import annotations

import re
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol

from .audit_witness_history import (
    TIAWitnessHistoryManifest,
    TIAWitnessHistoryPage,
    TIAWitnessHistoryProofError,
    TIAWitnessTrustedCheckpoint,
    verify_history,
)
from .audit_witness_proof import (
    TIAProofDomain,
    TIAProofVerificationError,
    ed25519_key_id,
    verify_record,
)
from .audit_witness_trust import (
    TIAWitnessEpochTransition,
    TIAWitnessKeyDelegation,
    TIAWitnessKeyRevocation,
    TIAWitnessTrustPolicyError,
    resolve_delegated_key,
    verify_epoch_transition,
)


_SIGNATURE = "ed25519-v1"
_HEX_256 = re.compile(r"^[0-9a-f]{64}$")
_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")


class TIAWitnessCheckpointError(RuntimeError):
    """Base class for TIA checkpoint failures."""


class TIAWitnessCheckpointConflict(TIAWitnessCheckpointError):
    """A stale, rollback, fork or immutable checkpoint conflict occurred."""


class TIAWitnessCheckpointUnavailable(TIAWitnessCheckpointError):
    """Checkpoint persistence or its unknown outcome cannot be resolved."""


@dataclass(frozen=True, slots=True)
class TIAWitnessCheckpointAttestation:
    schema_version: int
    checkpoint_id: str
    scope_ref: str
    stream_id: str
    epoch: int
    sequence: int
    event_hash: str
    manifest_digest: str
    previous_checkpoint_id: str
    previous_sequence: int
    previous_hash: str
    issued_at: str
    signing_key_id: str
    signature_algorithm: str
    signature: bytes

    def body(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version, "checkpoint_id": self.checkpoint_id,
            "scope_ref": self.scope_ref, "stream_id": self.stream_id,
            "epoch": self.epoch, "sequence": self.sequence,
            "event_hash": self.event_hash, "manifest_digest": self.manifest_digest,
            "previous_checkpoint_id": self.previous_checkpoint_id,
            "previous_sequence": self.previous_sequence, "previous_hash": self.previous_hash,
            "issued_at": self.issued_at, "signing_key_id": self.signing_key_id,
            "signature_algorithm": self.signature_algorithm,
        }

    def trusted_checkpoint(self) -> TIAWitnessTrustedCheckpoint:
        return TIAWitnessTrustedCheckpoint(
            checkpoint_id=self.checkpoint_id, scope_ref=self.scope_ref,
            stream_id=self.stream_id, epoch=self.epoch,
            sequence=self.sequence, event_hash=self.event_hash,
        )


class TIAWitnessCheckpointStore(Protocol):
    """Atomic trusted-head CAS port; production must be independently administered."""

    def read_checkpoint(self, scope_ref: str, stream_id: str) -> TIAWitnessTrustedCheckpoint: ...
    def advance_checkpoint(
        self, *, expected: TIAWitnessTrustedCheckpoint,
        candidate: TIAWitnessCheckpointAttestation,
    ) -> TIAWitnessCheckpointAttestation: ...
    def advance_epoch(
        self, *, expected: TIAWitnessTrustedCheckpoint,
        transition: TIAWitnessEpochTransition,
        target: TIAWitnessTrustedCheckpoint,
    ) -> TIAWitnessTrustedCheckpoint: ...


def _validate_attestation(candidate: TIAWitnessCheckpointAttestation) -> None:
    if type(candidate.schema_version) is not int or candidate.schema_version != 1:
        raise TIAWitnessCheckpointConflict("unsupported TIA checkpoint schema")
    for field in (
        "checkpoint_id", "scope_ref", "stream_id", "signing_key_id",
        "previous_checkpoint_id",
    ):
        value = getattr(candidate, field)
        if not isinstance(value, str) or not value.strip():
            raise TIAWitnessCheckpointConflict(f"{field} must be non-empty")
    for field, value, minimum in (
        ("epoch", candidate.epoch, 1), ("sequence", candidate.sequence, 1),
        ("previous_sequence", candidate.previous_sequence, 0),
    ):
        if type(value) is not int or value < minimum:
            raise TIAWitnessCheckpointConflict(f"{field} has an invalid integer value")
    for field, value in (
        ("event_hash", candidate.event_hash),
        ("manifest_digest", candidate.manifest_digest),
        ("previous_hash", candidate.previous_hash),
    ):
        if not isinstance(value, str) or not _HEX_256.fullmatch(value):
            raise TIAWitnessCheckpointConflict(f"{field} must be lowercase SHA-256 hex")
    if not isinstance(candidate.issued_at, str) or not _UTC.fullmatch(candidate.issued_at):
        raise TIAWitnessCheckpointConflict("issued_at must be UTC RFC 3339 ending in Z")
    try:
        parsed = datetime.fromisoformat(candidate.issued_at[:-1] + "+00:00")
    except ValueError as exc:
        raise TIAWitnessCheckpointConflict("issued_at is invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise TIAWitnessCheckpointConflict("issued_at must be normalized to UTC")
    if candidate.signature_algorithm != _SIGNATURE:
        raise TIAWitnessCheckpointConflict("unsupported TIA checkpoint signature algorithm")
    if not isinstance(candidate.signature, bytes) or len(candidate.signature) != 64:
        raise TIAWitnessCheckpointConflict("checkpoint Ed25519 signature must contain 64 bytes")


class InMemoryTIAWitnessCheckpointStore:
    """Test-only atomic CAS reference; not durable or independent anti-rollback custody."""

    def __init__(self, initial: TIAWitnessTrustedCheckpoint) -> None:
        if not isinstance(initial, TIAWitnessTrustedCheckpoint):
            raise TypeError("an explicit trusted genesis/current checkpoint is required")
        self._lock = threading.RLock()
        self._current = initial
        self._attestations: dict[str, TIAWitnessCheckpointAttestation] = {}
        self._transitions: dict[str, tuple[TIAWitnessEpochTransition, TIAWitnessTrustedCheckpoint]] = {}
        self.lose_advance_response_once = False
        self.lose_epoch_response_once = False

    def read_checkpoint(self, scope_ref: str, stream_id: str) -> TIAWitnessTrustedCheckpoint:
        with self._lock:
            if (scope_ref, stream_id) != (self._current.scope_ref, self._current.stream_id):
                raise TIAWitnessCheckpointConflict("checkpoint scope/stream does not match initialized trust domain")
            return self._current

    def advance_checkpoint(
        self, *, expected: TIAWitnessTrustedCheckpoint,
        candidate: TIAWitnessCheckpointAttestation,
    ) -> TIAWitnessCheckpointAttestation:
        with self._lock:
            target = candidate.trusted_checkpoint()
            existing = self._attestations.get(candidate.checkpoint_id)
            if existing is not None:
                if existing != candidate:
                    raise TIAWitnessCheckpointConflict("checkpoint ID is bound to different signed content")
                if self._current == target:
                    return existing
                raise TIAWitnessCheckpointConflict("previous checkpoint identity is no longer current")
            if self._current == target:
                raise TIAWitnessCheckpointConflict("current checkpoint has no matching retained attestation")
            if self._current != expected:
                raise TIAWitnessCheckpointConflict("trusted checkpoint compare-and-set failed")
            if (
                candidate.scope_ref != expected.scope_ref
                or candidate.stream_id != expected.stream_id
                or candidate.epoch != expected.epoch
                or candidate.previous_checkpoint_id != expected.checkpoint_id
                or candidate.previous_sequence != expected.sequence
                or candidate.previous_hash != expected.event_hash
                or candidate.sequence <= expected.sequence
            ):
                raise TIAWitnessCheckpointConflict("candidate is not a strict same-epoch extension of expected checkpoint")
            self._attestations[candidate.checkpoint_id] = candidate
            self._current = target
            if self.lose_advance_response_once:
                self.lose_advance_response_once = False
                raise TimeoutError("simulated lost checkpoint CAS response")
            return candidate

    def advance_epoch(
        self, *, expected: TIAWitnessTrustedCheckpoint,
        transition: TIAWitnessEpochTransition,
        target: TIAWitnessTrustedCheckpoint,
    ) -> TIAWitnessTrustedCheckpoint:
        with self._lock:
            existing = self._transitions.get(transition.transition_id)
            if existing is not None:
                if existing != (transition, target):
                    raise TIAWitnessCheckpointConflict("epoch transition ID is bound to different immutable content")
                if self._current == target:
                    return target
                raise TIAWitnessCheckpointConflict("epoch transition is retained but no longer current")
            if self._current != expected:
                raise TIAWitnessCheckpointConflict("epoch transition compare-and-set failed")
            if (
                target.scope_ref != expected.scope_ref
                or target.stream_id != expected.stream_id
                or target.epoch != expected.epoch + 1
                or target.sequence != 0
                or target.event_hash != expected.event_hash
                or target.checkpoint_id != transition.transition_id
                or transition.scope_ref != expected.scope_ref
                or transition.stream_id != expected.stream_id
                or transition.prior_epoch != expected.epoch
                or transition.prior_checkpoint_id != expected.checkpoint_id
                or transition.prior_sequence != expected.sequence
                or transition.prior_hash != expected.event_hash
            ):
                raise TIAWitnessCheckpointConflict("epoch transition target does not bind exact prior checkpoint")
            self._transitions[transition.transition_id] = (transition, target)
            self._current = target
            if self.lose_epoch_response_once:
                self.lose_epoch_response_once = False
                raise TimeoutError("simulated lost epoch-transition CAS response")
            return target


class TIAWitnessCheckpointCoordinator:
    def __init__(
        self,
        store: TIAWitnessCheckpointStore,
        root_public_key: object,
        *,
        expected_root_key_id: str,
        delegations: tuple[TIAWitnessKeyDelegation, ...],
        revocations: tuple[TIAWitnessKeyRevocation, ...] = (),
    ) -> None:
        if any(
            not callable(getattr(store, name, None))
            for name in ("read_checkpoint", "advance_checkpoint", "advance_epoch")
        ):
            raise TypeError("TIA checkpoint store must implement exact read, checkpoint CAS and epoch-transition CAS")
        self.store = store
        self.root_public_key = root_public_key
        self.expected_root_key_id = expected_root_key_id
        self.delegations = delegations
        self.revocations = revocations

    def _verify_candidate(
        self,
        expected: TIAWitnessTrustedCheckpoint,
        candidate: TIAWitnessCheckpointAttestation,
        manifest: TIAWitnessHistoryManifest,
        pages: tuple[TIAWitnessHistoryPage, ...],
    ):
        _validate_attestation(candidate)
        try:
            history_key = resolve_delegated_key(
                self.delegations, self.revocations, self.root_public_key,
                expected_root_key_id=self.expected_root_key_id,
                scope_ref=expected.scope_ref, stream_id=expected.stream_id,
                epoch=expected.epoch, sequence=manifest.last_sequence,
                purpose="tia-ec08-history-signing",
            )
            history = verify_history(
                manifest, pages, history_key,
                expected_signing_key_id=ed25519_key_id(history_key),
                trusted_start=expected,
            )
            checkpoint_key = resolve_delegated_key(
                self.delegations, self.revocations, self.root_public_key,
                expected_root_key_id=self.expected_root_key_id,
                scope_ref=candidate.scope_ref, stream_id=candidate.stream_id,
                epoch=candidate.epoch, sequence=candidate.sequence,
                purpose="tia-ec08-checkpoint-signing",
            )
            if candidate.signing_key_id != ed25519_key_id(checkpoint_key):
                raise TIAWitnessCheckpointConflict("checkpoint signing key ID does not match the delegated verification key")
            verify_record(checkpoint_key, candidate.body(), candidate.signature, TIAProofDomain.CHECKPOINT)
        except (TIAWitnessTrustPolicyError, TIAWitnessHistoryProofError, TIAProofVerificationError) as exc:
            raise TIAWitnessCheckpointConflict("TIA history/checkpoint signature or trust policy verification failed") from exc
        if (
            candidate.scope_ref != history.scope_ref
            or candidate.stream_id != history.stream_id
            or candidate.epoch != history.epoch
            or candidate.sequence != history.last_sequence
            or candidate.event_hash != history.terminal_event_hash
            or candidate.manifest_digest != history.manifest_digest
            or candidate.previous_checkpoint_id != expected.checkpoint_id
            or candidate.previous_sequence != expected.sequence
            or candidate.previous_hash != expected.event_hash
            or candidate.sequence <= expected.sequence
        ):
            raise TIAWitnessCheckpointConflict("candidate does not extend exact signed TIA history/checkpoint")
        return history

    def advance(
        self,
        expected: TIAWitnessTrustedCheckpoint,
        candidate: TIAWitnessCheckpointAttestation,
        manifest: TIAWitnessHistoryManifest,
        pages: tuple[TIAWitnessHistoryPage, ...],
    ) -> TIAWitnessCheckpointAttestation:
        self._verify_candidate(expected, candidate, manifest, pages)
        try:
            current = self.store.read_checkpoint(expected.scope_ref, expected.stream_id)
        except Exception as exc:
            raise TIAWitnessCheckpointUnavailable("trusted checkpoint read is unavailable") from exc
        if current == candidate.trusted_checkpoint():
            # Idempotent resolution requires the store to retain the exact attestation.
            try:
                result = self.store.advance_checkpoint(expected=expected, candidate=candidate)
            except Exception as exc:
                raise TIAWitnessCheckpointConflict("current checkpoint lacks exact idempotent attestation") from exc
            return result
        if current != expected:
            raise TIAWitnessCheckpointConflict("stored trusted checkpoint is stale, ahead, forked or rolled back")
        try:
            result = self.store.advance_checkpoint(expected=expected, candidate=candidate)
        except (ConnectionError, TimeoutError):
            try:
                resolved = self.store.read_checkpoint(expected.scope_ref, expected.stream_id)
            except Exception as exc:
                raise TIAWitnessCheckpointUnavailable("checkpoint CAS outcome remains UNKNOWN") from exc
            if resolved == candidate.trusted_checkpoint():
                # Read-after-unknown must still prove the exact signed candidate is retained.
                try:
                    return self.store.advance_checkpoint(expected=expected, candidate=candidate)
                except Exception as exc:
                    raise TIAWitnessCheckpointUnavailable("checkpoint advanced but exact attestation cannot be resolved") from exc
            if resolved == expected:
                raise TIAWitnessCheckpointUnavailable("checkpoint CAS outcome remains UNKNOWN")
            raise TIAWitnessCheckpointConflict("checkpoint CAS resolved to a conflicting or rolled-back head")
        except Exception as exc:
            raise TIAWitnessCheckpointConflict("trusted checkpoint CAS failed") from exc
        try:
            read_back = self.store.read_checkpoint(expected.scope_ref, expected.stream_id)
        except Exception as exc:
            raise TIAWitnessCheckpointUnavailable("checkpoint CAS succeeded or may have succeeded but exact read-back is unavailable") from exc
        if result != candidate or read_back != candidate.trusted_checkpoint():
            raise TIAWitnessCheckpointUnavailable("checkpoint CAS lacks exact read-after-write verification")

        return result

    def advance_epoch(
        self,
        expected: TIAWitnessTrustedCheckpoint,
        transition: TIAWitnessEpochTransition,
    ) -> TIAWitnessTrustedCheckpoint:
        try:
            target = verify_epoch_transition(
                transition, self.root_public_key,
                expected_root_key_id=self.expected_root_key_id,
                trusted_prior_checkpoint=expected,
            )
        except TIAWitnessTrustPolicyError as exc:
            raise TIAWitnessCheckpointConflict("TIA root-signed epoch transition verification failed") from exc
        try:
            current = self.store.read_checkpoint(expected.scope_ref, expected.stream_id)
        except Exception as exc:
            raise TIAWitnessCheckpointUnavailable("trusted checkpoint read is unavailable before epoch transition") from exc
        if current == target:
            try:
                return self.store.advance_epoch(
                    expected=expected, transition=transition, target=target,
                )
            except Exception as exc:
                raise TIAWitnessCheckpointConflict("current epoch head lacks exact retained transition") from exc
        if current != expected:
            raise TIAWitnessCheckpointConflict("stored checkpoint is stale, ahead, forked or rolled back before epoch transition")
        try:
            result = self.store.advance_epoch(
                expected=expected, transition=transition, target=target,
            )
        except (ConnectionError, TimeoutError):
            try:
                resolved = self.store.read_checkpoint(expected.scope_ref, expected.stream_id)
            except Exception as exc:
                raise TIAWitnessCheckpointUnavailable("epoch-transition CAS outcome remains UNKNOWN") from exc
            if resolved == target:
                try:
                    return self.store.advance_epoch(
                        expected=expected, transition=transition, target=target,
                    )
                except Exception as exc:
                    raise TIAWitnessCheckpointUnavailable("epoch advanced but exact transition cannot be resolved") from exc
            if resolved == expected:
                raise TIAWitnessCheckpointUnavailable("epoch-transition CAS outcome remains UNKNOWN")
            raise TIAWitnessCheckpointConflict("epoch-transition CAS resolved to a conflicting or rolled-back head")
        except Exception as exc:
            raise TIAWitnessCheckpointConflict("trusted epoch-transition CAS failed") from exc
        try:
            read_back = self.store.read_checkpoint(expected.scope_ref, expected.stream_id)
        except Exception as exc:
            raise TIAWitnessCheckpointUnavailable("epoch transition may have committed but exact read-back is unavailable") from exc
        if result != target or read_back != target:
            raise TIAWitnessCheckpointUnavailable("epoch transition lacks exact read-after-write verification")
        return result
