"""TIA EC-08 authenticated committed-history manifest/page/receipt verifier.

Pure reference verification only. Callers must supply a separately trusted
public key and exact trusted starting checkpoint. This module does not fetch
history, custody keys, persist checkpoints or establish provider durability.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Mapping

from .audit_witness_proof import (
    TIAProofDomain,
    TIAProofVerificationError,
    ed25519_key_id,
    sha256_digest,
    verify_record,
)


_CANONICALIZATION = "rfc8785-jcs-v1"
_HASH_PROFILE = "sha256-domain-separated-v1"
_SIGNATURE_ALGORITHM = "ed25519-v1"
_HEX_256 = re.compile(r"^[0-9a-f]{64}$")
_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")


class TIAWitnessHistoryProofError(ValueError):
    """TIA witness history proof structure, authenticity or continuity failed."""


@dataclass(frozen=True, slots=True)
class TIAWitnessTrustedCheckpoint:
    checkpoint_id: str
    scope_ref: str
    stream_id: str
    epoch: int
    sequence: int
    event_hash: str


@dataclass(frozen=True, slots=True)
class TIACommittedWitnessEntry:
    intent_id: str
    event_id: str
    scope_ref: str
    stream_id: str
    epoch: int
    sequence: int
    previous_hash: str
    event_hash: str
    envelope_digest: str
    state: str
    witness_version: int
    manifest_id: str

    def body(self) -> dict[str, object]:
        return {
            "intent_id": self.intent_id, "event_id": self.event_id,
            "scope_ref": self.scope_ref, "stream_id": self.stream_id,
            "epoch": self.epoch, "sequence": self.sequence,
            "previous_hash": self.previous_hash, "event_hash": self.event_hash,
            "envelope_digest": self.envelope_digest, "state": self.state,
            "witness_version": self.witness_version, "manifest_id": self.manifest_id,
        }


@dataclass(frozen=True, slots=True)
class TIAWitnessHistoryPage:
    manifest_id: str
    scope_ref: str
    stream_id: str
    epoch: int
    page_number: int
    page_id: str
    first_sequence: int
    last_sequence: int
    entry_count: int
    previous_page_digest: str
    entries: tuple[TIACommittedWitnessEntry, ...]
    next_cursor: str | None
    end_of_range: bool

    def body(self) -> dict[str, object]:
        return {
            "manifest_id": self.manifest_id, "scope_ref": self.scope_ref,
            "stream_id": self.stream_id, "epoch": self.epoch,
            "page_number": self.page_number, "page_id": self.page_id,
            "first_sequence": self.first_sequence, "last_sequence": self.last_sequence,
            "entry_count": self.entry_count, "previous_page_digest": self.previous_page_digest,
            "entries": [entry.body() for entry in self.entries],
            "next_cursor": self.next_cursor, "end_of_range": self.end_of_range,
        }


@dataclass(frozen=True, slots=True)
class TIAWitnessHistoryManifest:
    schema_version: int
    witness_protocol_version: int
    manifest_id: str
    scope_ref: str
    stream_id: str
    epoch: int
    start_checkpoint_id: str
    start_sequence: int
    start_hash: str
    first_sequence: int
    last_sequence: int
    record_count: int
    page_count: int
    final_head_sequence: int
    final_event_hash: str
    canonicalization_profile: str
    hash_profile: str
    ordered_history_root: str
    previous_manifest_digest: str | None
    issued_at: str
    signing_key_id: str
    signature_algorithm: str
    signature: bytes

    def body(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "witness_protocol_version": self.witness_protocol_version,
            "manifest_id": self.manifest_id, "scope_ref": self.scope_ref,
            "stream_id": self.stream_id, "epoch": self.epoch,
            "start_checkpoint_id": self.start_checkpoint_id,
            "start_sequence": self.start_sequence, "start_hash": self.start_hash,
            "first_sequence": self.first_sequence, "last_sequence": self.last_sequence,
            "record_count": self.record_count, "page_count": self.page_count,
            "final_head_sequence": self.final_head_sequence,
            "final_event_hash": self.final_event_hash,
            "canonicalization_profile": self.canonicalization_profile,
            "hash_profile": self.hash_profile, "ordered_history_root": self.ordered_history_root,
            "previous_manifest_digest": self.previous_manifest_digest,
            "issued_at": self.issued_at, "signing_key_id": self.signing_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


@dataclass(frozen=True, slots=True)
class TIAWitnessFinalReceipt:
    schema_version: int
    intent_id: str
    event_id: str
    scope_ref: str
    stream_id: str
    epoch: int
    sequence: int
    previous_hash: str
    event_hash: str
    state: str
    witness_version: int
    manifest_id: str
    checkpoint_id: str
    issued_at: str
    signing_key_id: str
    signature_algorithm: str
    signature: bytes

    def body(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version, "intent_id": self.intent_id,
            "event_id": self.event_id, "scope_ref": self.scope_ref,
            "stream_id": self.stream_id, "epoch": self.epoch,
            "sequence": self.sequence, "previous_hash": self.previous_hash,
            "event_hash": self.event_hash, "state": self.state,
            "witness_version": self.witness_version, "manifest_id": self.manifest_id,
            "checkpoint_id": self.checkpoint_id, "issued_at": self.issued_at,
            "signing_key_id": self.signing_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


@dataclass(frozen=True, slots=True)
class VerifiedTIAWitnessHistory:
    scope_ref: str
    stream_id: str
    epoch: int
    start_checkpoint_id: str
    start_sequence: int
    start_hash: str
    first_sequence: int
    last_sequence: int
    record_count: int
    page_count: int
    ordered_history_root: str
    terminal_event_hash: str
    manifest_digest: str
    signing_key_id: str
    authenticated: bool = True
    completeness_attested: bool = True
    anti_rollback_protected: bool = False


def _nonempty(value: object, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise TIAWitnessHistoryProofError(f"{field} must be a non-empty string")


def _positive(value: object, field: str, *, zero: bool = False) -> None:
    if type(value) is not int or value < (0 if zero else 1):
        raise TIAWitnessHistoryProofError(f"{field} must be a {'non-negative' if zero else 'positive'} integer")


def _hash(value: object, field: str, *, empty: bool = False) -> None:
    if empty and value == "":
        return
    if not isinstance(value, str) or not _HEX_256.fullmatch(value):
        raise TIAWitnessHistoryProofError(f"{field} must be lowercase SHA-256 hex")


def _utc(value: object, field: str) -> None:
    if not isinstance(value, str) or not _UTC.fullmatch(value):
        raise TIAWitnessHistoryProofError(f"{field} must be UTC RFC 3339 ending in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise TIAWitnessHistoryProofError(f"{field} is not a valid UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise TIAWitnessHistoryProofError(f"{field} must be normalized to UTC")


def _verify_manifest(
    manifest: TIAWitnessHistoryManifest, public_key: object, *,
    expected_key_id: str, trusted_start: TIAWitnessTrustedCheckpoint,
) -> None:
    if type(manifest.schema_version) is not int or manifest.schema_version != 1:
        raise TIAWitnessHistoryProofError("unsupported TIA history manifest schema")
    _positive(manifest.witness_protocol_version, "witness_protocol_version")
    for field in ("manifest_id", "scope_ref", "stream_id", "start_checkpoint_id", "signing_key_id"):
        _nonempty(getattr(manifest, field), field)
    _positive(manifest.epoch, "epoch")
    _positive(manifest.start_sequence, "start_sequence", zero=True)
    _positive(manifest.first_sequence, "first_sequence")
    _positive(manifest.last_sequence, "last_sequence")
    _positive(manifest.record_count, "record_count")
    _positive(manifest.page_count, "page_count")
    _positive(manifest.final_head_sequence, "final_head_sequence", zero=True)
    _hash(manifest.start_hash, "start_hash", empty=manifest.start_sequence == 0)
    _hash(manifest.final_event_hash, "final_event_hash")
    _hash(manifest.ordered_history_root, "ordered_history_root")
    if manifest.previous_manifest_digest is not None:
        _hash(manifest.previous_manifest_digest, "previous_manifest_digest")
    _utc(manifest.issued_at, "issued_at")
    if (
        manifest.canonicalization_profile != _CANONICALIZATION
        or manifest.hash_profile != _HASH_PROFILE
        or manifest.signature_algorithm != _SIGNATURE_ALGORITHM
    ):
        raise TIAWitnessHistoryProofError("TIA history manifest uses an unsupported proof profile")
    if (
        manifest.scope_ref != trusted_start.scope_ref
        or manifest.stream_id != trusted_start.stream_id
        or manifest.epoch != trusted_start.epoch
        or manifest.start_checkpoint_id != trusted_start.checkpoint_id
        or manifest.start_sequence != trusted_start.sequence
        or manifest.start_hash != trusted_start.event_hash
    ):
        raise TIAWitnessHistoryProofError("manifest does not bind the exact caller-trusted starting checkpoint")
    if (
        manifest.first_sequence != manifest.start_sequence + 1
        or manifest.record_count != manifest.last_sequence - manifest.start_sequence
        or manifest.final_head_sequence != manifest.last_sequence
    ):
        raise TIAWitnessHistoryProofError("manifest sequence range/count is inconsistent")
    if ed25519_key_id(public_key) != expected_key_id or manifest.signing_key_id != expected_key_id:
        raise TIAWitnessHistoryProofError("manifest signer is not the exact caller-resolved trusted key")
    try:
        verify_record(public_key, manifest.body(), manifest.signature, TIAProofDomain.MANIFEST)
    except TIAProofVerificationError as exc:
        raise TIAWitnessHistoryProofError("TIA history manifest signature is invalid") from exc


def _genesis_page_digest(manifest: TIAWitnessHistoryManifest) -> str:
    return sha256_digest({
        "manifest_id": manifest.manifest_id,
        "start_checkpoint_id": manifest.start_checkpoint_id,
        "start_sequence": manifest.start_sequence,
        "start_hash": manifest.start_hash,
    }, TIAProofDomain.PAGE).hex()


def verify_history(
    manifest: TIAWitnessHistoryManifest,
    pages: tuple[TIAWitnessHistoryPage, ...],
    public_key: object,
    *,
    expected_signing_key_id: str,
    trusted_start: TIAWitnessTrustedCheckpoint,
) -> VerifiedTIAWitnessHistory:
    """Verify a signed, manifest-pinned and fully paginated TIA history range."""
    _verify_manifest(
        manifest, public_key, expected_key_id=expected_signing_key_id,
        trusted_start=trusted_start,
    )
    if not isinstance(pages, tuple) or len(pages) != manifest.page_count:
        raise TIAWitnessHistoryProofError("page enumeration count differs from signed manifest")
    previous_page_digest = _genesis_page_digest(manifest)
    expected_sequence = manifest.first_sequence
    previous_event_hash = manifest.start_hash
    seen_events: set[str] = set()
    seen_intents: set[str] = set()
    seen_page_ids: set[str] = set()
    seen_cursors: set[str] = set()
    for page_index, page in enumerate(pages, start=1):
        if not isinstance(page, TIAWitnessHistoryPage):
            raise TIAWitnessHistoryProofError("history contains an invalid page type")
        _positive(page.page_number, "page_number")
        _positive(page.first_sequence, "page.first_sequence")
        _positive(page.last_sequence, "page.last_sequence")
        _positive(page.entry_count, "page.entry_count")
        _hash(page.previous_page_digest, "page.previous_page_digest")
        if (
            page.manifest_id != manifest.manifest_id
            or page.scope_ref != manifest.scope_ref
            or page.stream_id != manifest.stream_id
            or page.epoch != manifest.epoch
            or page.page_number != page_index
            or not isinstance(page.page_id, str) or not page.page_id
            or page.page_id in seen_page_ids
            or page.previous_page_digest != previous_page_digest
            or not isinstance(page.entries, tuple)
            or page.entry_count != len(page.entries)
            or not page.entries
        ):
            raise TIAWitnessHistoryProofError("page identity, scope, order or previous-page link is invalid")
        if page.first_sequence != expected_sequence or page.last_sequence != expected_sequence + page.entry_count - 1:
            raise TIAWitnessHistoryProofError("page sequence range is discontinuous or misdeclared")
        last_page = page_index == manifest.page_count
        if (
            page.end_of_range is not last_page
            or (last_page and page.next_cursor is not None)
            or (not last_page and (
                not isinstance(page.next_cursor, str) or not page.next_cursor
                or page.next_cursor in seen_cursors
            ))
        ):
            raise TIAWitnessHistoryProofError("page cursor or terminal marker is inconsistent")
        seen_page_ids.add(page.page_id)
        if page.next_cursor is not None:
            seen_cursors.add(page.next_cursor)
        for entry in page.entries:
            if not isinstance(entry, TIACommittedWitnessEntry):
                raise TIAWitnessHistoryProofError("page contains an invalid committed entry")
            for field in ("intent_id", "event_id", "scope_ref", "stream_id", "manifest_id"):
                _nonempty(getattr(entry, field), f"entry.{field}")
            _positive(entry.epoch, "entry.epoch")
            _positive(entry.sequence, "entry.sequence")
            _positive(entry.witness_version, "entry.witness_version")
            _hash(entry.previous_hash, "entry.previous_hash", empty=entry.sequence == 1)
            _hash(entry.event_hash, "entry.event_hash")
            _hash(entry.envelope_digest, "entry.envelope_digest")
            if (
                entry.state != "COMMITTED"
                or entry.intent_id != f"tia.ec08.witness:v1:{entry.event_id}"
                or entry.scope_ref != manifest.scope_ref
                or entry.stream_id != manifest.stream_id
                or entry.epoch != manifest.epoch
                or entry.manifest_id != manifest.manifest_id
                or entry.sequence != expected_sequence
                or entry.previous_hash != previous_event_hash
                or entry.event_id in seen_events
                or entry.intent_id in seen_intents
            ):
                raise TIAWitnessHistoryProofError("committed entry identity, scope, sequence or hash link is invalid")
            seen_events.add(entry.event_id)
            seen_intents.add(entry.intent_id)
            expected_sequence += 1
            previous_event_hash = entry.event_hash
        previous_page_digest = sha256_digest(page.body(), TIAProofDomain.PAGE).hex()
    if (
        expected_sequence - 1 != manifest.last_sequence
        or previous_event_hash != manifest.final_event_hash
        or previous_page_digest != manifest.ordered_history_root
    ):
        raise TIAWitnessHistoryProofError("signed manifest terminal head or ordered page root does not match")
    return VerifiedTIAWitnessHistory(
        scope_ref=manifest.scope_ref, stream_id=manifest.stream_id, epoch=manifest.epoch,
        start_checkpoint_id=manifest.start_checkpoint_id,
        start_sequence=manifest.start_sequence, start_hash=manifest.start_hash,
        first_sequence=manifest.first_sequence, last_sequence=manifest.last_sequence,
        record_count=manifest.record_count, page_count=manifest.page_count,
        ordered_history_root=manifest.ordered_history_root,
        terminal_event_hash=manifest.final_event_hash,
        manifest_digest=sha256_digest(manifest.body(), TIAProofDomain.MANIFEST).hex(),
        signing_key_id=manifest.signing_key_id,
    )


def verify_final_receipt(
    receipt: TIAWitnessFinalReceipt,
    public_key: object,
    *,
    expected_signing_key_id: str,
    expected_entry: TIACommittedWitnessEntry,
    expected_checkpoint_id: str,
) -> None:
    if type(receipt.schema_version) is not int or receipt.schema_version != 1:
        raise TIAWitnessHistoryProofError("unsupported TIA final receipt schema")
    for field in ("intent_id", "event_id", "scope_ref", "stream_id", "manifest_id", "checkpoint_id", "signing_key_id"):
        _nonempty(getattr(receipt, field), f"receipt.{field}")
    _positive(receipt.epoch, "receipt.epoch")
    _positive(receipt.sequence, "receipt.sequence")
    _positive(receipt.witness_version, "receipt.witness_version")
    _hash(receipt.previous_hash, "receipt.previous_hash", empty=receipt.sequence == 1)
    _hash(receipt.event_hash, "receipt.event_hash")
    _utc(receipt.issued_at, "receipt.issued_at")
    if receipt.signature_algorithm != _SIGNATURE_ALGORITHM or receipt.state != "COMMITTED":
        raise TIAWitnessHistoryProofError("receipt state or signature algorithm is unsupported")
    if ed25519_key_id(public_key) != expected_signing_key_id or receipt.signing_key_id != expected_signing_key_id:
        raise TIAWitnessHistoryProofError("receipt signer is not the exact caller-resolved trusted key")
    expected = (
        expected_entry.intent_id, expected_entry.event_id, expected_entry.scope_ref,
        expected_entry.stream_id, expected_entry.epoch, expected_entry.sequence,
        expected_entry.previous_hash, expected_entry.event_hash,
        expected_entry.state, expected_entry.witness_version, expected_entry.manifest_id,
        expected_checkpoint_id,
    )
    actual = (
        receipt.intent_id, receipt.event_id, receipt.scope_ref, receipt.stream_id,
        receipt.epoch, receipt.sequence, receipt.previous_hash, receipt.event_hash,
        receipt.state, receipt.witness_version, receipt.manifest_id, receipt.checkpoint_id,
    )
    if actual != expected:
        raise TIAWitnessHistoryProofError("final receipt does not bind the exact committed TIA entry/checkpoint")
    try:
        verify_record(public_key, receipt.body(), receipt.signature, TIAProofDomain.RECEIPT)
    except TIAProofVerificationError as exc:
        raise TIAWitnessHistoryProofError("TIA final receipt signature is invalid") from exc
