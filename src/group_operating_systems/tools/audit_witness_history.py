"""Reference models and completeness validation for Audit Witness History-Proof.

This module consumes the primitive canonicalization/signature helpers. It is
not connected to the existing append-witness coordinator or any provider.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol, Sequence

from group_operating_systems.tools.audit_witness_proof import (
    ProofDomain,
    ProofVerificationError,
    sha256_digest,
    verify_record,
)


_PROFILE_CANONICALIZATION = "rfc8785-jcs-v1"
_PROFILE_HASH = "sha256-domain-separated-v1"
_PROFILE_SIGNATURE = "ed25519-v1"
_HEX_256 = re.compile(r"^[0-9a-f]{64}$")
_UTC_RFC3339 = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")


class HistoryProofError(ValueError):
    """History-Proof structure, continuity, or completeness is invalid."""


@dataclass(frozen=True, slots=True)
class TrustedCheckpoint:
    checkpoint_id: str
    group_id: str
    stream_id: str
    epoch: int
    sequence: int
    event_hash: str


@dataclass(frozen=True, slots=True)
class CommittedHistoryEntry:
    intent_id: str
    event_id: str
    group_id: str
    company_id: str | None
    business_id: str | None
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
            "intent_id": self.intent_id,
            "event_id": self.event_id,
            "group_id": self.group_id,
            "company_id": self.company_id,
            "business_id": self.business_id,
            "stream_id": self.stream_id,
            "epoch": self.epoch,
            "sequence": self.sequence,
            "previous_hash": self.previous_hash,
            "event_hash": self.event_hash,
            "envelope_digest": self.envelope_digest,
            "state": self.state,
            "witness_version": self.witness_version,
            "manifest_id": self.manifest_id,
        }


@dataclass(frozen=True, slots=True)
class HistoryPage:
    manifest_id: str
    group_id: str
    stream_id: str
    epoch: int
    page_number: int
    page_id: str
    first_sequence: int
    last_sequence: int
    entry_count: int
    previous_page_digest: str
    entries: tuple[CommittedHistoryEntry, ...]
    next_cursor: str | None
    end_of_range: bool

    def body(self) -> dict[str, object]:
        return {
            "manifest_id": self.manifest_id,
            "group_id": self.group_id,
            "stream_id": self.stream_id,
            "epoch": self.epoch,
            "page_number": self.page_number,
            "page_id": self.page_id,
            "first_sequence": self.first_sequence,
            "last_sequence": self.last_sequence,
            "entry_count": self.entry_count,
            "previous_page_digest": self.previous_page_digest,
            "entries": [entry.body() for entry in self.entries],
            "next_cursor": self.next_cursor,
            "end_of_range": self.end_of_range,
        }


@dataclass(frozen=True, slots=True)
class HistoryManifest:
    schema_version: int
    witness_protocol_version: int
    manifest_id: str
    group_id: str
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
            "manifest_id": self.manifest_id,
            "group_id": self.group_id,
            "stream_id": self.stream_id,
            "epoch": self.epoch,
            "start_checkpoint_id": self.start_checkpoint_id,
            "start_sequence": self.start_sequence,
            "start_hash": self.start_hash,
            "first_sequence": self.first_sequence,
            "last_sequence": self.last_sequence,
            "record_count": self.record_count,
            "page_count": self.page_count,
            "final_head_sequence": self.final_head_sequence,
            "final_event_hash": self.final_event_hash,
            "canonicalization_profile": self.canonicalization_profile,
            "hash_profile": self.hash_profile,
            "ordered_history_root": self.ordered_history_root,
            "previous_manifest_digest": self.previous_manifest_digest,
            "issued_at": self.issued_at,
            "signing_key_id": self.signing_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


@dataclass(frozen=True, slots=True)
class FinalReceipt:
    schema_version: int
    intent_id: str
    event_id: str
    group_id: str
    company_id: str | None
    business_id: str | None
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
            "schema_version": self.schema_version,
            "intent_id": self.intent_id,
            "event_id": self.event_id,
            "group_id": self.group_id,
            "company_id": self.company_id,
            "business_id": self.business_id,
            "stream_id": self.stream_id,
            "epoch": self.epoch,
            "sequence": self.sequence,
            "previous_hash": self.previous_hash,
            "event_hash": self.event_hash,
            "state": self.state,
            "witness_version": self.witness_version,
            "manifest_id": self.manifest_id,
            "checkpoint_id": self.checkpoint_id,
            "issued_at": self.issued_at,
            "signing_key_id": self.signing_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


@dataclass(frozen=True, slots=True)
class VerifiedHistory:
    group_id: str
    stream_id: str
    epoch: int
    first_sequence: int
    last_sequence: int
    record_count: int
    page_count: int
    ordered_history_root: str
    terminal_event_hash: str


def _nonempty(value: str, field: str) -> None:
    if not isinstance(value, str) or not value:
        raise HistoryProofError(f"{field} must be a non-empty string")


def _positive(value: int, field: str, *, allow_zero: bool = False) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < (0 if allow_zero else 1):
        raise HistoryProofError(f"{field} must be a {'non-negative' if allow_zero else 'positive'} integer")


def _hash(value: str, field: str, *, allow_empty: bool = False) -> None:
    if allow_empty and value == "":
        return
    if not isinstance(value, str) or not _HEX_256.fullmatch(value):
        raise HistoryProofError(f"{field} must be a lowercase SHA-256 hex digest")


def _utc_timestamp(value: str) -> None:
    if not isinstance(value, str) or not _UTC_RFC3339.fullmatch(value):
        raise HistoryProofError("issued_at must be a UTC RFC 3339 timestamp ending in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise HistoryProofError("issued_at must be a valid UTC RFC 3339 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise HistoryProofError("issued_at must be normalized to UTC")


def validate_entry(entry: CommittedHistoryEntry, manifest: HistoryManifest) -> None:
    for field in ("intent_id", "event_id", "group_id", "stream_id", "manifest_id"):
        _nonempty(getattr(entry, field), field)
    if entry.company_id is not None and not isinstance(entry.company_id, str):
        raise HistoryProofError("company_id must be a string or null")
    if entry.business_id is not None and not isinstance(entry.business_id, str):
        raise HistoryProofError("business_id must be a string or null")
    _positive(entry.epoch, "entry.epoch")
    _positive(entry.sequence, "entry.sequence")
    _positive(entry.witness_version, "entry.witness_version")
    _hash(entry.previous_hash, "entry.previous_hash", allow_empty=entry.sequence == 1)
    _hash(entry.event_hash, "entry.event_hash")
    _hash(entry.envelope_digest, "entry.envelope_digest")
    if entry.state != "COMMITTED":
        raise HistoryProofError("history entry state must be COMMITTED")
    if (
        entry.group_id != manifest.group_id
        or entry.stream_id != manifest.stream_id
        or entry.epoch != manifest.epoch
        or entry.manifest_id != manifest.manifest_id
    ):
        raise HistoryProofError("history entry scope or manifest binding does not match")


def validate_manifest(manifest: HistoryManifest) -> None:
    if isinstance(manifest.schema_version, bool) or not isinstance(manifest.schema_version, int) or manifest.schema_version != 1:
        raise HistoryProofError("unsupported manifest schema version")
    _positive(manifest.witness_protocol_version, "witness_protocol_version")
    for field in ("manifest_id", "group_id", "stream_id", "start_checkpoint_id", "signing_key_id"):
        _nonempty(getattr(manifest, field), field)
    _positive(manifest.epoch, "manifest.epoch")
    _positive(manifest.start_sequence, "manifest.start_sequence", allow_zero=True)
    _positive(manifest.first_sequence, "manifest.first_sequence")
    _positive(manifest.last_sequence, "manifest.last_sequence")
    _positive(manifest.record_count, "manifest.record_count")
    _positive(manifest.page_count, "manifest.page_count")
    _positive(manifest.final_head_sequence, "manifest.final_head_sequence")
    _hash(manifest.start_hash, "manifest.start_hash", allow_empty=manifest.start_sequence == 0)
    _hash(manifest.final_event_hash, "manifest.final_event_hash")
    _hash(manifest.ordered_history_root, "manifest.ordered_history_root")
    if manifest.previous_manifest_digest is not None:
        _hash(manifest.previous_manifest_digest, "manifest.previous_manifest_digest")
    if manifest.first_sequence != manifest.start_sequence + 1:
        raise HistoryProofError("manifest first sequence must immediately follow its starting checkpoint")
    if manifest.record_count != manifest.last_sequence - manifest.first_sequence + 1:
        raise HistoryProofError("manifest record count must exactly cover its declared sequence range")
    if manifest.final_head_sequence != manifest.last_sequence:
        raise HistoryProofError("manifest terminal sequence must equal last included sequence")
    if manifest.canonicalization_profile != _PROFILE_CANONICALIZATION:
        raise HistoryProofError("manifest canonicalization profile is not supported")
    if manifest.hash_profile != _PROFILE_HASH:
        raise HistoryProofError("manifest hash profile is not supported")
    if manifest.signature_algorithm != _PROFILE_SIGNATURE:
        raise HistoryProofError("manifest signature algorithm is not supported")
    if not isinstance(manifest.signature, bytes) or len(manifest.signature) != 64:
        raise HistoryProofError("manifest Ed25519 signature must contain 64 bytes")
    _utc_timestamp(manifest.issued_at)


def verify_manifest(manifest: HistoryManifest, public_key: object, *, expected_signing_key_id: str) -> None:
    validate_manifest(manifest)
    if manifest.signing_key_id != expected_signing_key_id:
        raise HistoryProofError("manifest signing key ID does not match the resolved trusted key")
    try:
        verify_record(public_key, manifest.body(), manifest.signature, ProofDomain.MANIFEST)
    except ProofVerificationError as exc:
        raise HistoryProofError("manifest signature verification failed") from exc


def _page_genesis_digest(manifest: HistoryManifest) -> str:
    genesis = {
        "manifest_id": manifest.manifest_id,
        "start_checkpoint_id": manifest.start_checkpoint_id,
        "start_sequence": manifest.start_sequence,
        "start_hash": manifest.start_hash,
    }
    return sha256_digest(genesis, ProofDomain.PAGE).hex()


def verify_history_export(
    manifest: HistoryManifest,
    pages: Sequence[HistoryPage],
    public_key: object,
    trusted_checkpoint: TrustedCheckpoint,
    *,
    expected_signing_key_id: str,
) -> VerifiedHistory:
    """Verify signed manifest, exact checkpoint continuity and all page/entry links."""
    verify_manifest(manifest, public_key, expected_signing_key_id=expected_signing_key_id)
    if (
        trusted_checkpoint.checkpoint_id != manifest.start_checkpoint_id
        or trusted_checkpoint.group_id != manifest.group_id
        or trusted_checkpoint.stream_id != manifest.stream_id
        or trusted_checkpoint.epoch != manifest.epoch
        or trusted_checkpoint.sequence != manifest.start_sequence
        or trusted_checkpoint.event_hash != manifest.start_hash
    ):
        raise HistoryProofError("manifest does not extend the exact trusted checkpoint")
    if len(pages) != manifest.page_count:
        raise HistoryProofError("retrieved page count does not match the signed manifest")

    expected_page_digest = _page_genesis_digest(manifest)
    expected_sequence = manifest.first_sequence
    expected_previous_hash = manifest.start_hash
    seen_page_ids: set[str] = set()
    seen_event_ids: set[str] = set()
    seen_intent_ids: set[str] = set()
    last_event_hash = manifest.start_hash
    total_entries = 0

    for index, page in enumerate(pages):
        _nonempty(page.manifest_id, "page.manifest_id")
        _nonempty(page.group_id, "page.group_id")
        _nonempty(page.stream_id, "page.stream_id")
        _nonempty(page.page_id, "page.page_id")
        _positive(page.epoch, "page.epoch")
        _positive(page.page_number, "page.page_number", allow_zero=True)
        _positive(page.first_sequence, "page.first_sequence")
        _positive(page.last_sequence, "page.last_sequence")
        _positive(page.entry_count, "page.entry_count")
        _hash(page.previous_page_digest, "page.previous_page_digest")
        if (
            page.manifest_id != manifest.manifest_id
            or page.group_id != manifest.group_id
            or page.stream_id != manifest.stream_id
            or page.epoch != manifest.epoch
        ):
            raise HistoryProofError("page scope or manifest binding does not match")
        if page.page_number != index:
            raise HistoryProofError("page numbers must be contiguous and zero-based")
        if page.page_id in seen_page_ids:
            raise HistoryProofError("duplicate page identity")
        seen_page_ids.add(page.page_id)
        if page.previous_page_digest != expected_page_digest:
            raise HistoryProofError("page digest chain is broken or reordered")
        if page.entry_count != len(page.entries) or not page.entries:
            raise HistoryProofError("page entry count must match a non-empty entry list")
        if page.first_sequence != expected_sequence:
            raise HistoryProofError("page range is not contiguous with prior history")
        if page.last_sequence != page.first_sequence + page.entry_count - 1:
            raise HistoryProofError("page range does not match its entry count")
        if page.first_sequence != page.entries[0].sequence or page.last_sequence != page.entries[-1].sequence:
            raise HistoryProofError("page range does not match its first and last entries")
        is_last_page = index == len(pages) - 1
        if not isinstance(page.end_of_range, bool):
            raise HistoryProofError("page end_of_range must be a boolean")
        if page.end_of_range != is_last_page:
            raise HistoryProofError("only the final page may assert end-of-range")
        if is_last_page and page.next_cursor is not None:
            raise HistoryProofError("final page must not expose a next cursor")
        if not is_last_page and (not isinstance(page.next_cursor, str) or not page.next_cursor):
            raise HistoryProofError("non-final page must expose its stable next cursor")

        for entry in page.entries:
            validate_entry(entry, manifest)
            if entry.sequence != expected_sequence:
                raise HistoryProofError("history sequence contains a gap, duplicate or reordering")
            if entry.previous_hash != expected_previous_hash:
                raise HistoryProofError("event previous-hash linkage is broken")
            if entry.event_id in seen_event_ids or entry.intent_id in seen_intent_ids:
                raise HistoryProofError("duplicate event or intent identity")
            seen_event_ids.add(entry.event_id)
            seen_intent_ids.add(entry.intent_id)
            expected_sequence += 1
            expected_previous_hash = entry.event_hash
            last_event_hash = entry.event_hash
            total_entries += 1

        expected_page_digest = sha256_digest(page.body(), ProofDomain.PAGE).hex()

    if total_entries != manifest.record_count:
        raise HistoryProofError("total retrieved entries do not match the signed manifest")
    if expected_sequence - 1 != manifest.last_sequence:
        raise HistoryProofError("retrieved sequence range does not match the signed manifest")
    if last_event_hash != manifest.final_event_hash:
        raise HistoryProofError("terminal event hash does not match the signed manifest")
    if expected_page_digest != manifest.ordered_history_root:
        raise HistoryProofError("ordered page-chain root does not match the signed manifest")

    return VerifiedHistory(
        group_id=manifest.group_id,
        stream_id=manifest.stream_id,
        epoch=manifest.epoch,
        first_sequence=manifest.first_sequence,
        last_sequence=manifest.last_sequence,
        record_count=total_entries,
        page_count=len(pages),
        ordered_history_root=expected_page_digest,
        terminal_event_hash=last_event_hash,
    )


def verify_final_receipt(
    receipt: FinalReceipt,
    public_key: object,
    *,
    expected_entry: CommittedHistoryEntry,
    expected_checkpoint_id: str,
    expected_signing_key_id: str,
) -> None:
    if isinstance(receipt.schema_version, bool) or not isinstance(receipt.schema_version, int) or receipt.schema_version != 1:
        raise HistoryProofError("unsupported receipt schema version")
    for field in ("intent_id", "event_id", "group_id", "stream_id", "manifest_id", "checkpoint_id", "signing_key_id"):
        _nonempty(getattr(receipt, field), field)
    _positive(receipt.epoch, "receipt.epoch")
    _positive(receipt.sequence, "receipt.sequence")
    _positive(receipt.witness_version, "receipt.witness_version")
    _hash(receipt.previous_hash, "receipt.previous_hash", allow_empty=receipt.sequence == 1)
    _hash(receipt.event_hash, "receipt.event_hash")
    _utc_timestamp(receipt.issued_at)
    if receipt.signing_key_id != expected_signing_key_id:
        raise HistoryProofError("receipt signing key ID does not match the resolved trusted key")
    if receipt.state != "COMMITTED":
        raise HistoryProofError("final receipt state must be COMMITTED")
    if receipt.signature_algorithm != _PROFILE_SIGNATURE:
        raise HistoryProofError("receipt signature algorithm is not supported")
    if not isinstance(receipt.signature, bytes) or len(receipt.signature) != 64:
        raise HistoryProofError("receipt Ed25519 signature must contain 64 bytes")
    expected = (
        expected_entry.intent_id, expected_entry.event_id, expected_entry.group_id,
        expected_entry.company_id, expected_entry.business_id, expected_entry.stream_id,
        expected_entry.epoch, expected_entry.sequence, expected_entry.previous_hash,
        expected_entry.event_hash, expected_entry.state, expected_entry.witness_version,
        expected_entry.manifest_id, expected_checkpoint_id,
    )
    actual = (
        receipt.intent_id, receipt.event_id, receipt.group_id,
        receipt.company_id, receipt.business_id, receipt.stream_id,
        receipt.epoch, receipt.sequence, receipt.previous_hash,
        receipt.event_hash, receipt.state, receipt.witness_version,
        receipt.manifest_id, receipt.checkpoint_id,
    )
    if actual != expected:
        raise HistoryProofError("final receipt does not bind the exact committed entry/checkpoint")
    try:
        verify_record(public_key, receipt.body(), receipt.signature, ProofDomain.RECEIPT)
    except ProofVerificationError as exc:
        raise HistoryProofError("final receipt signature verification failed") from exc


class AuditWitnessHistoryReader(Protocol):
    """Read-only provider port for a manifest-pinned witness history snapshot."""
    def read_manifest(self, manifest_id: str) -> HistoryManifest | None: ...
    def read_trusted_checkpoint(self, checkpoint_id: str) -> TrustedCheckpoint | None: ...
    def read_history_page(self, manifest_id: str, cursor: str | None) -> HistoryPage | None: ...


@dataclass(frozen=True, slots=True)
class LoadedVerifiedHistory:
    manifest: HistoryManifest
    checkpoint: TrustedCheckpoint
    pages: tuple[HistoryPage, ...]
    verified: VerifiedHistory


def load_and_verify_history(
    reader: AuditWitnessHistoryReader,
    manifest_id: str,
    public_key: object,
    *,
    expected_signing_key_id: str,
    max_pages: int = 10000,
) -> LoadedVerifiedHistory:
    """Read and verify one pinned snapshot; never mutate or repair witness state."""
    _nonempty(manifest_id, "manifest_id")
    _positive(max_pages, "max_pages")
    manifest = reader.read_manifest(manifest_id)
    if manifest is None or manifest.manifest_id != manifest_id:
        raise HistoryProofError("requested history manifest is unavailable or mismatched")
    if manifest.page_count > max_pages:
        raise HistoryProofError("history page count exceeds the configured read bound")
    checkpoint = reader.read_trusted_checkpoint(manifest.start_checkpoint_id)
    if checkpoint is None:
        raise HistoryProofError("trusted starting checkpoint is unavailable")

    pages: list[HistoryPage] = []
    seen_cursors: set[str] = set()
    cursor: str | None = None
    for _ in range(manifest.page_count):
        page = reader.read_history_page(manifest_id, cursor)
        if page is None:
            raise HistoryProofError("history enumeration ended before all manifest pages were read")
        if page.manifest_id != manifest_id:
            raise HistoryProofError("provider returned a page outside the pinned manifest")
        pages.append(page)
        if page.end_of_range:
            if page.next_cursor is not None:
                raise HistoryProofError("final history page unexpectedly exposes a cursor")
            break
        next_cursor = page.next_cursor
        if not isinstance(next_cursor, str) or not next_cursor:
            raise HistoryProofError("non-final history page has no continuation cursor")
        if next_cursor in seen_cursors or next_cursor == cursor:
            raise HistoryProofError("history provider returned a repeated pagination cursor")
        seen_cursors.add(next_cursor)
        cursor = next_cursor
    else:
        if not pages or not pages[-1].end_of_range:
            raise HistoryProofError("history enumeration exceeded its manifest page boundary")

    verified = verify_history_export(
        manifest, tuple(pages), public_key, checkpoint,
        expected_signing_key_id=expected_signing_key_id,
    )
    return LoadedVerifiedHistory(manifest, checkpoint, tuple(pages), verified)
