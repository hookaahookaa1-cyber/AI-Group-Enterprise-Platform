"""Provider-neutral recovery-record and package verification reference.

This module verifies payload-free recovery packages against an independently
trusted starting checkpoint. It defines a provider port only; it does not
implement durable storage, independent administration, retention, or restore
activation. SQLite and in-memory stores remain reference/test-only elsewhere.
"""
from __future__ import annotations

import re
import hashlib
from dataclasses import dataclass, replace
from enum import Enum
from datetime import datetime, timezone
from typing import Protocol, Sequence

from group_operating_systems.tools.audit import (
    AuditIntegrityError,
    PreparedGroupToolAuditEvent,
    SQLiteGroupToolAuditSink,
)
from group_operating_systems.tools.audit_witness_history import (
    CommittedHistoryEntry,
    TrustedCheckpoint,
    VerifiedHistory,
)
from group_operating_systems.tools.audit_witness_proof import (
    ProofDomain,
    ProofVerificationError,
    ed25519_key_id,
    sha256_digest,
    sign_record,
    verify_record,
)

_RECOVERY_SCHEMA_VERSION = 1
_SIGNATURE_ALGORITHM = "ed25519-v1"
_HEX_256 = re.compile(r"^[0-9a-f]{64}$")


class RecoverySourceError(ValueError):
    """Recovery record, manifest, or package verification failed."""


class RecoverySourceConflict(RecoverySourceError):
    """A stable recovery identity was reused with different immutable content."""


class AuditRecoverySource(Protocol):
    """Provider-neutral port; implementations must satisfy the recovery contract."""

    def put_recovery_record(
        self, record: "RecoveryRecord", idempotency_key: str,
    ) -> "RecoveryWriteReceipt": ...
    def read_recovery_record(self, stream_id: str, epoch: int, sequence: int) -> "RecoveryRecord | None": ...
    def read_by_event_id(self, event_id: str) -> "RecoveryRecord | None": ...
    def list_recovery_records(
        self, stream_id: str, epoch: int, manifest_id: str,
        after_sequence: int, limit: int,
    ) -> "RecoveryRecordPage": ...
    def read_manifest(self, stream_id: str, epoch: int) -> "RecoveryManifest | None": ...
    def export_recovery_package(
        self, stream_id: str, epoch: int, manifest_id: str,
        first_sequence: int, last_sequence: int,
    ) -> "RecoveryPackage": ...


@dataclass(frozen=True, slots=True)
class RecoveryRecord:
    schema_version: int
    source_id: str
    group_id: str
    company_id: str | None
    business_id: str | None
    stream_id: str
    epoch: int
    sequence: int
    event_id: str
    previous_hash: str
    event_hash: str
    canonicalization_profile: str
    event_envelope_json: str
    witness_intent_id: str | None
    witness_receipt_digest: str | None
    witness_protocol_version: int | None
    witness_signing_key_id: str | None
    created_at: str

    def body(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "source_id": self.source_id,
            "group_id": self.group_id,
            "company_id": self.company_id,
            "business_id": self.business_id,
            "stream_id": self.stream_id,
            "epoch": self.epoch,
            "sequence": self.sequence,
            "event_id": self.event_id,
            "previous_hash": self.previous_hash,
            "event_hash": self.event_hash,
            "canonicalization_profile": self.canonicalization_profile,
            "event_envelope_digest": hashlib.sha256(self.event_envelope_json.encode("utf-8")).hexdigest(),
            "witness_intent_id": self.witness_intent_id,
            "witness_receipt_digest": self.witness_receipt_digest,
            "witness_protocol_version": self.witness_protocol_version,
            "witness_signing_key_id": self.witness_signing_key_id,
            "created_at": self.created_at,
        }


@dataclass(frozen=True, slots=True)
class RecoveryManifest:
    schema_version: int
    manifest_id: str
    source_id: str
    group_id: str
    stream_id: str
    epoch: int
    start_checkpoint_id: str
    start_sequence: int
    start_hash: str
    first_sequence: int
    last_sequence: int
    record_count: int
    ordered_records_root: str
    final_event_hash: str
    issued_at: str
    signing_key_id: str
    signature_algorithm: str
    signature: bytes

    def body(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "manifest_id": self.manifest_id,
            "source_id": self.source_id,
            "group_id": self.group_id,
            "stream_id": self.stream_id,
            "epoch": self.epoch,
            "start_checkpoint_id": self.start_checkpoint_id,
            "start_sequence": self.start_sequence,
            "start_hash": self.start_hash,
            "first_sequence": self.first_sequence,
            "last_sequence": self.last_sequence,
            "record_count": self.record_count,
            "ordered_records_root": self.ordered_records_root,
            "final_event_hash": self.final_event_hash,
            "issued_at": self.issued_at,
            "signing_key_id": self.signing_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


@dataclass(frozen=True, slots=True)
class RecoveryCheckpoint:
    schema_version: int
    checkpoint_id: str
    source_id: str
    group_id: str
    stream_id: str
    epoch: int
    sequence: int
    event_hash: str
    manifest_id: str
    manifest_root: str
    previous_checkpoint_id: str
    previous_epoch: int
    previous_sequence: int
    previous_hash: str
    transition_checkpoint_id: str | None
    issued_at: str
    signing_key_id: str
    signature_algorithm: str
    signature: bytes

    def body(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "checkpoint_id": self.checkpoint_id,
            "source_id": self.source_id,
            "group_id": self.group_id,
            "stream_id": self.stream_id,
            "epoch": self.epoch,
            "sequence": self.sequence,
            "event_hash": self.event_hash,
            "manifest_id": self.manifest_id,
            "manifest_root": self.manifest_root,
            "previous_checkpoint_id": self.previous_checkpoint_id,
            "previous_epoch": self.previous_epoch,
            "previous_sequence": self.previous_sequence,
            "previous_hash": self.previous_hash,
            "transition_checkpoint_id": self.transition_checkpoint_id,
            "issued_at": self.issued_at,
            "signing_key_id": self.signing_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


@dataclass(frozen=True, slots=True)
class RecoveryWriteReceipt:
    schema_version: int
    receipt_id: str
    source_id: str
    group_id: str
    company_id: str | None
    business_id: str | None
    stream_id: str
    epoch: int
    sequence: int
    event_id: str
    record_digest: str
    durability_state: str
    issued_at: str
    signing_key_id: str
    signature_algorithm: str
    signature: bytes

    def body(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "receipt_id": self.receipt_id,
            "source_id": self.source_id,
            "group_id": self.group_id,
            "company_id": self.company_id,
            "business_id": self.business_id,
            "stream_id": self.stream_id,
            "epoch": self.epoch,
            "sequence": self.sequence,
            "event_id": self.event_id,
            "record_digest": self.record_digest,
            "durability_state": self.durability_state,
            "issued_at": self.issued_at,
            "signing_key_id": self.signing_key_id,
            "signature_algorithm": self.signature_algorithm,
        }


@dataclass(frozen=True, slots=True)
class RecoveryRecordPage:
    """One page pinned to a signed manifest snapshot."""

    manifest_id: str
    source_id: str
    stream_id: str
    epoch: int
    after_sequence: int
    records: tuple[RecoveryRecord, ...]
    next_after_sequence: int | None
    end_of_range: bool


@dataclass(frozen=True, slots=True)
class RecoveryPackage:
    manifest: RecoveryManifest
    records: tuple[RecoveryRecord, ...]


@dataclass(frozen=True, slots=True)
class VerifiedRecovery:
    group_id: str
    stream_id: str
    epoch: int
    first_sequence: int
    last_sequence: int
    record_count: int
    ordered_records_root: str
    terminal_event_hash: str


def _require_text(value: str, field: str) -> None:
    if not isinstance(value, str) or not value:
        raise RecoverySourceError(f"{field} must be a non-empty string")


def _require_positive(value: int, field: str, *, allow_zero: bool = False) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < (0 if allow_zero else 1):
        raise RecoverySourceError(f"{field} must be {'non-negative' if allow_zero else 'positive'}")


def _require_hash(value: str, field: str, *, allow_empty: bool = False) -> None:
    if allow_empty and value == "":
        return
    if not isinstance(value, str) or _HEX_256.fullmatch(value) is None:
        raise RecoverySourceError(f"{field} must be a lowercase SHA-256 digest")


def _require_utc(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise RecoverySourceError(f"{field} must be a UTC RFC 3339 timestamp")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise RecoverySourceError(f"{field} must be a valid UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise RecoverySourceError(f"{field} must be normalized to UTC")


def create_recovery_record(
    event: PreparedGroupToolAuditEvent,
    *,
    epoch: int,
    source_id: str,
    created_at: str,
    witness_intent_id: str | None = None,
    witness_receipt_digest: str | None = None,
    witness_protocol_version: int | None = None,
    witness_signing_key_id: str | None = None,
) -> RecoveryRecord:
    if not isinstance(event, PreparedGroupToolAuditEvent):
        raise TypeError("event must be a PreparedGroupToolAuditEvent")
    _require_positive(epoch, "epoch")
    _require_text(source_id, "source_id")
    _require_utc(created_at, "created_at")
    witness_values = (witness_intent_id, witness_receipt_digest, witness_protocol_version, witness_signing_key_id)
    if any(value is None for value in witness_values) and not all(value is None for value in witness_values):
        raise RecoverySourceError("witness intent, receipt digest, protocol version and signing key ID must be supplied together")
    if witness_intent_id is not None:
        _require_text(witness_intent_id, "witness_intent_id")
        _require_hash(witness_receipt_digest, "witness_receipt_digest")
        _require_positive(witness_protocol_version, "witness_protocol_version")
        _require_text(witness_signing_key_id, "witness_signing_key_id")
    return RecoveryRecord(
        schema_version=_RECOVERY_SCHEMA_VERSION,
        source_id=source_id,
        group_id=event.group_id,
        company_id=event.company_id,
        business_id=event.business_id,
        stream_id=event.stream_id,
        epoch=epoch,
        sequence=event.sequence,
        event_id=event.event_id,
        previous_hash=event.previous_hash,
        event_hash=event.event_hash,
        canonicalization_profile="group-tool-audit-json-v1",
        event_envelope_json=SQLiteGroupToolAuditSink._serialize_prepared_event(event),
        witness_intent_id=witness_intent_id,
        witness_receipt_digest=witness_receipt_digest,
        witness_protocol_version=witness_protocol_version,
        witness_signing_key_id=witness_signing_key_id,
        created_at=created_at,
    )


def validate_recovery_record(record: RecoveryRecord) -> PreparedGroupToolAuditEvent:
    if not isinstance(record, RecoveryRecord):
        raise RecoverySourceError("recovery record has an unsupported type")
    if isinstance(record.schema_version, bool) or not isinstance(record.schema_version, int) or record.schema_version != _RECOVERY_SCHEMA_VERSION:
        raise RecoverySourceError("unsupported recovery record schema version")
    for field in ("source_id", "group_id", "stream_id", "event_id"):
        _require_text(getattr(record, field), field)
    if record.company_id is not None and not isinstance(record.company_id, str):
        raise RecoverySourceError("company_id must be a string or null")
    if record.business_id is not None and not isinstance(record.business_id, str):
        raise RecoverySourceError("business_id must be a string or null")
    _require_positive(record.epoch, "epoch")
    _require_positive(record.sequence, "sequence")
    _require_hash(record.previous_hash, "previous_hash", allow_empty=record.sequence == 1)
    _require_hash(record.event_hash, "event_hash")
    _require_utc(record.created_at, "created_at")
    if record.canonicalization_profile != "group-tool-audit-json-v1":
        raise RecoverySourceError("unsupported event envelope canonicalization profile")
    witness_values = (record.witness_intent_id, record.witness_receipt_digest, record.witness_protocol_version, record.witness_signing_key_id)
    if any(value is None for value in witness_values) and not all(value is None for value in witness_values):
        raise RecoverySourceError("witness intent, receipt digest, protocol version and signing key ID must be supplied together")
    if record.witness_intent_id is not None:
        _require_text(record.witness_intent_id, "witness_intent_id")
        _require_hash(record.witness_receipt_digest, "witness_receipt_digest")
        _require_positive(record.witness_protocol_version, "witness_protocol_version")
        _require_text(record.witness_signing_key_id, "witness_signing_key_id")
    if not isinstance(record.event_envelope_json, str):
        raise RecoverySourceError("event envelope must preserve canonical JSON text")
    try:
        event = SQLiteGroupToolAuditSink._deserialize_prepared_event(record.event_envelope_json)
    except (TypeError, ValueError, KeyError, AuditIntegrityError) as exc:
        raise RecoverySourceError("recovery event envelope is invalid") from exc
    if SQLiteGroupToolAuditSink._serialize_prepared_event(event) != record.event_envelope_json:
        raise RecoverySourceError("recovery event envelope bytes are not canonical")
    expected = (
        event.group_id, event.company_id, event.business_id, event.stream_id,
        event.sequence, event.event_id, event.previous_hash, event.event_hash,
    )
    actual = (
        record.group_id, record.company_id, record.business_id, record.stream_id,
        record.sequence, record.event_id, record.previous_hash, record.event_hash,
    )
    if actual != expected:
        raise RecoverySourceError("recovery record metadata does not match its event envelope")
    return event


def _record_digest(record: RecoveryRecord) -> str:
    validate_recovery_record(record)
    return sha256_digest(record.body(), ProofDomain.RECOVERY_RECORD).hex()


def _records_genesis(manifest: RecoveryManifest) -> str:
    return sha256_digest({
        "manifest_id": manifest.manifest_id,
        "start_checkpoint_id": manifest.start_checkpoint_id,
        "start_sequence": manifest.start_sequence,
        "start_hash": manifest.start_hash,
        "group_id": manifest.group_id,
        "stream_id": manifest.stream_id,
        "epoch": manifest.epoch,
    }, ProofDomain.RECOVERY_RECORD).hex()


def _manifest_root(records: Sequence[RecoveryRecord], manifest: RecoveryManifest) -> str:
    root = _records_genesis(manifest)
    for record in records:
        root = sha256_digest(
            {"previous_record_root": root, "record_digest": _record_digest(record)},
            ProofDomain.RECOVERY_RECORD,
        ).hex()
    return root


def create_recovery_manifest(
    records: Sequence[RecoveryRecord],
    *,
    manifest_id: str,
    trusted_start: TrustedCheckpoint,
    issued_at: str,
    signing_private_key: object,
) -> RecoveryManifest:
    if not records:
        raise RecoverySourceError("a recovery manifest must cover at least one record")
    if not isinstance(trusted_start, TrustedCheckpoint):
        raise TypeError("trusted_start must be a TrustedCheckpoint")
    _require_text(manifest_id, "manifest_id")
    _require_utc(issued_at, "issued_at")
    first = records[0]
    expected_sequence = trusted_start.sequence + 1
    expected_hash = trusted_start.event_hash
    seen_event_ids: set[str] = set()
    for record in records:
        validate_recovery_record(record)
        if (
            record.group_id != trusted_start.group_id
            or record.stream_id != trusted_start.stream_id
            or record.epoch != trusted_start.epoch
            or record.sequence != expected_sequence
            or record.previous_hash != expected_hash
            or record.source_id != first.source_id
            or record.event_id in seen_event_ids
        ):
            raise RecoverySourceError("records do not form one complete ordered stream from the trusted checkpoint")
        seen_event_ids.add(record.event_id)
        expected_sequence += 1
        expected_hash = record.event_hash
    unsigned = RecoveryManifest(
        schema_version=1,
        manifest_id=manifest_id,
        source_id=first.source_id,
        group_id=first.group_id,
        stream_id=first.stream_id,
        epoch=first.epoch,
        start_checkpoint_id=trusted_start.checkpoint_id,
        start_sequence=trusted_start.sequence,
        start_hash=trusted_start.event_hash,
        first_sequence=first.sequence,
        last_sequence=records[-1].sequence,
        record_count=len(records),
        ordered_records_root="0" * 64,
        final_event_hash=records[-1].event_hash,
        issued_at=issued_at,
        signing_key_id=ed25519_key_id(signing_private_key.public_key()),
        signature_algorithm=_SIGNATURE_ALGORITHM,
        signature=bytes(64),
    )
    root = _manifest_root(records, unsigned)
    unsigned = replace(unsigned, ordered_records_root=root)
    signature = sign_record(signing_private_key, unsigned.body(), ProofDomain.RECOVERY_MANIFEST)
    return RecoveryManifest(
        schema_version=unsigned.schema_version, manifest_id=unsigned.manifest_id,
        source_id=unsigned.source_id, group_id=unsigned.group_id,
        stream_id=unsigned.stream_id, epoch=unsigned.epoch,
        start_checkpoint_id=unsigned.start_checkpoint_id, start_sequence=unsigned.start_sequence,
        start_hash=unsigned.start_hash, first_sequence=unsigned.first_sequence,
        last_sequence=unsigned.last_sequence, record_count=unsigned.record_count,
        ordered_records_root=unsigned.ordered_records_root, final_event_hash=unsigned.final_event_hash,
        issued_at=unsigned.issued_at, signing_key_id=unsigned.signing_key_id,
        signature_algorithm=unsigned.signature_algorithm, signature=signature,
    )


def verify_recovery_package(
    package: RecoveryPackage,
    public_key: object,
    trusted_checkpoint: TrustedCheckpoint,
    *,
    expected_signing_key_id: str,
) -> VerifiedRecovery:
    if not isinstance(package, RecoveryPackage) or not isinstance(package.manifest, RecoveryManifest):
        raise RecoverySourceError("recovery package or manifest has an unsupported type")
    if not isinstance(trusted_checkpoint, TrustedCheckpoint):
        raise RecoverySourceError("trusted checkpoint has an unsupported type")
    _require_text(expected_signing_key_id, "expected_signing_key_id")
    manifest = package.manifest
    if isinstance(manifest.schema_version, bool) or not isinstance(manifest.schema_version, int) or manifest.schema_version != 1:
        raise RecoverySourceError("unsupported recovery manifest schema version")
    for field in ("manifest_id", "source_id", "group_id", "stream_id", "start_checkpoint_id", "signing_key_id"):
        _require_text(getattr(manifest, field), field)
    _require_positive(manifest.epoch, "manifest.epoch")
    _require_positive(manifest.start_sequence, "manifest.start_sequence", allow_zero=True)
    _require_positive(manifest.first_sequence, "manifest.first_sequence")
    _require_positive(manifest.last_sequence, "manifest.last_sequence")
    _require_positive(manifest.record_count, "manifest.record_count")
    _require_hash(manifest.start_hash, "manifest.start_hash", allow_empty=manifest.start_sequence == 0)
    _require_hash(manifest.ordered_records_root, "ordered_records_root")
    _require_hash(manifest.final_event_hash, "final_event_hash")
    _require_utc(manifest.issued_at, "manifest.issued_at")
    if manifest.signature_algorithm != _SIGNATURE_ALGORITHM or not isinstance(manifest.signature, bytes) or len(manifest.signature) != 64:
        raise RecoverySourceError("unsupported recovery manifest signature profile")
    if manifest.signing_key_id != expected_signing_key_id:
        raise RecoverySourceError("recovery manifest signing key ID is not trusted")
    if ed25519_key_id(public_key) != expected_signing_key_id:
        raise RecoverySourceError("recovery manifest public key does not match its trusted key ID")
    try:
        verify_record(public_key, manifest.body(), manifest.signature, ProofDomain.RECOVERY_MANIFEST)
    except ProofVerificationError as exc:
        raise RecoverySourceError("recovery manifest signature verification failed") from exc
    if (
        trusted_checkpoint.checkpoint_id != manifest.start_checkpoint_id
        or trusted_checkpoint.group_id != manifest.group_id
        or trusted_checkpoint.stream_id != manifest.stream_id
        or trusted_checkpoint.epoch != manifest.epoch
        or trusted_checkpoint.sequence != manifest.start_sequence
        or trusted_checkpoint.event_hash != manifest.start_hash
    ):
        raise RecoverySourceError("recovery package does not extend the exact trusted checkpoint")
    records = package.records
    if not isinstance(records, tuple) or len(records) != manifest.record_count:
        raise RecoverySourceError("recovery record count does not match signed manifest")
    if manifest.first_sequence != manifest.start_sequence + 1:
        raise RecoverySourceError("recovery first sequence does not follow trusted checkpoint")
    if manifest.record_count != manifest.last_sequence - manifest.first_sequence + 1:
        raise RecoverySourceError("recovery manifest range/count is inconsistent")
    if not records or manifest.last_sequence != records[-1].sequence:
        raise RecoverySourceError("recovery package terminal sequence is missing")
    expected_sequence = manifest.first_sequence
    expected_hash = manifest.start_hash
    seen_events: set[str] = set()
    for record in records:
        event = validate_recovery_record(record)
        if (
            record.source_id != manifest.source_id or record.group_id != manifest.group_id
            or record.stream_id != manifest.stream_id or record.epoch != manifest.epoch
        ):
            raise RecoverySourceError("recovery record scope does not match manifest")
        if record.sequence != expected_sequence or record.previous_hash != expected_hash:
            raise RecoverySourceError("recovery records contain a gap, duplicate, or broken hash link")
        if record.event_id in seen_events:
            raise RecoverySourceError("recovery package contains a duplicate event identity")
        seen_events.add(record.event_id)
        if event.event_hash != record.event_hash:
            raise RecoverySourceError("recovery event hash does not match record")
        expected_sequence += 1
        expected_hash = record.event_hash
    if expected_sequence - 1 != manifest.last_sequence or expected_hash != manifest.final_event_hash:
        raise RecoverySourceError("recovery package terminal head does not match manifest")
    root = _manifest_root(records, manifest)
    if root != manifest.ordered_records_root:
        raise RecoverySourceError("recovery package ordered-record root does not match manifest")
    return VerifiedRecovery(
        group_id=manifest.group_id, stream_id=manifest.stream_id, epoch=manifest.epoch,
        first_sequence=manifest.first_sequence, last_sequence=manifest.last_sequence,
        record_count=len(records), ordered_records_root=root, terminal_event_hash=expected_hash,
    )


def create_recovery_write_receipt(
    record: RecoveryRecord,
    *,
    receipt_id: str,
    issued_at: str,
    signing_private_key: object,
) -> RecoveryWriteReceipt:
    """Create a source-signed durable-write acknowledgement for one exact record."""
    validate_recovery_record(record)
    _require_text(receipt_id, "receipt_id")
    _require_utc(issued_at, "issued_at")
    unsigned = RecoveryWriteReceipt(
        schema_version=1, receipt_id=receipt_id, source_id=record.source_id,
        group_id=record.group_id, company_id=record.company_id, business_id=record.business_id,
        stream_id=record.stream_id, epoch=record.epoch, sequence=record.sequence,
        event_id=record.event_id, record_digest=_record_digest(record),
        durability_state="DURABLE", issued_at=issued_at,
        signing_key_id=ed25519_key_id(signing_private_key.public_key()),
        signature_algorithm=_SIGNATURE_ALGORITHM, signature=bytes(64),
    )
    signature = sign_record(signing_private_key, unsigned.body(), ProofDomain.RECOVERY_WRITE_RECEIPT)
    return replace(unsigned, signature=signature)


def verify_recovery_write_receipt(
    receipt: RecoveryWriteReceipt,
    record: RecoveryRecord,
    public_key: object,
    *,
    expected_signing_key_id: str,
) -> None:
    """Verify the source's signed durability assertion against the exact record."""
    if not isinstance(receipt, RecoveryWriteReceipt):
        raise RecoverySourceError("recovery write receipt has an unsupported type")
    validate_recovery_record(record)
    if isinstance(receipt.schema_version, bool) or not isinstance(receipt.schema_version, int) or receipt.schema_version != 1:
        raise RecoverySourceError("unsupported recovery write receipt schema version")
    for field in ("receipt_id", "source_id", "group_id", "stream_id", "event_id", "signing_key_id"):
        _require_text(getattr(receipt, field), field)
    _require_positive(receipt.epoch, "receipt.epoch")
    _require_positive(receipt.sequence, "receipt.sequence")
    _require_hash(receipt.record_digest, "receipt.record_digest")
    _require_utc(receipt.issued_at, "receipt.issued_at")
    if receipt.durability_state != "DURABLE":
        raise RecoverySourceError("recovery source has not asserted durable acknowledgement")
    if receipt.signature_algorithm != _SIGNATURE_ALGORITHM or not isinstance(receipt.signature, bytes) or len(receipt.signature) != 64:
        raise RecoverySourceError("unsupported recovery write receipt signature profile")
    _require_text(expected_signing_key_id, "expected_signing_key_id")
    if receipt.signing_key_id != expected_signing_key_id:
        raise RecoverySourceError("recovery write receipt signing key ID is not trusted")
    if ed25519_key_id(public_key) != expected_signing_key_id:
        raise RecoverySourceError("recovery receipt public key does not match its trusted key ID")
    expected = (
        record.source_id, record.group_id, record.company_id, record.business_id,
        record.stream_id, record.epoch, record.sequence, record.event_id, _record_digest(record),
    )
    actual = (
        receipt.source_id, receipt.group_id, receipt.company_id, receipt.business_id,
        receipt.stream_id, receipt.epoch, receipt.sequence, receipt.event_id, receipt.record_digest,
    )
    if actual != expected:
        raise RecoverySourceError("recovery write receipt does not bind the exact immutable record")
    try:
        verify_record(public_key, receipt.body(), receipt.signature, ProofDomain.RECOVERY_WRITE_RECEIPT)
    except ProofVerificationError as exc:
        raise RecoverySourceError("recovery write receipt signature verification failed") from exc


@dataclass(frozen=True, slots=True)
class RecoveryWitnessReconciliation:
    group_id: str
    stream_id: str
    epoch: int
    first_sequence: int
    last_sequence: int
    matched_record_count: int
    terminal_event_hash: str


def reconcile_recovery_with_witness(
    package: RecoveryPackage,
    verified_recovery: VerifiedRecovery,
    witness_entries: Sequence[CommittedHistoryEntry],
    verified_witness_history: VerifiedHistory,
) -> RecoveryWitnessReconciliation:
    """Cross-check a verified recovery export against a separately verified witness export."""
    if not isinstance(package, RecoveryPackage) or not isinstance(package.manifest, RecoveryManifest):
        raise RecoverySourceError("recovery package has an unsupported type")
    if not isinstance(verified_recovery, VerifiedRecovery):
        raise RecoverySourceError("recovery package must be independently verified first")
    if not isinstance(verified_witness_history, VerifiedHistory):
        raise RecoverySourceError("witness history must be independently verified first")
    manifest = package.manifest
    if (
        verified_recovery.group_id != manifest.group_id
        or verified_recovery.stream_id != manifest.stream_id
        or verified_recovery.epoch != manifest.epoch
        or verified_recovery.first_sequence != manifest.first_sequence
        or verified_recovery.last_sequence != manifest.last_sequence
        or verified_recovery.record_count != manifest.record_count
        or verified_recovery.ordered_records_root != manifest.ordered_records_root
        or verified_recovery.terminal_event_hash != manifest.final_event_hash
    ):
        raise RecoverySourceError("verified recovery result does not match the supplied package")
    if (
        verified_witness_history.group_id != manifest.group_id
        or verified_witness_history.stream_id != manifest.stream_id
        or verified_witness_history.epoch != manifest.epoch
        or verified_witness_history.first_sequence != manifest.first_sequence
        or verified_witness_history.last_sequence != manifest.last_sequence
        or verified_witness_history.record_count != manifest.record_count
        or verified_witness_history.terminal_event_hash != manifest.final_event_hash
    ):
        raise RecoverySourceError("witness and recovery high-water evidence do not describe the same range")
    if len(witness_entries) != len(package.records):
        raise RecoverySourceError("witness entry count does not match recovery records")
    witness_manifest_ids = {
        entry.manifest_id for entry in witness_entries
        if isinstance(entry, CommittedHistoryEntry)
    }
    if len(witness_manifest_ids) != 1 or len(witness_manifest_ids) == 0:
        raise RecoverySourceError("witness entries must belong to one immutable manifest")
    for record, entry in zip(package.records, witness_entries, strict=True):
        validate_recovery_record(record)
        if not isinstance(entry, CommittedHistoryEntry):
            raise RecoverySourceError("witness export contains an unsupported entry")
        if any(value is None for value in (
            record.witness_intent_id, record.witness_receipt_digest,
            record.witness_protocol_version, record.witness_signing_key_id,
        )):
            raise RecoverySourceError("recovery record lacks complete witness receipt provenance")
        expected = (
            record.event_id, record.group_id, record.company_id, record.business_id,
            record.stream_id, record.epoch, record.sequence, record.previous_hash,
            record.event_hash, record.witness_intent_id, "COMMITTED",
        )
        actual = (
            entry.event_id, entry.group_id, entry.company_id, entry.business_id,
            entry.stream_id, entry.epoch, entry.sequence, entry.previous_hash,
            entry.event_hash, entry.intent_id, entry.state,
        )
        if actual != expected:
            raise RecoverySourceError("recovery record conflicts with independently verified witness history")
    return RecoveryWitnessReconciliation(
        group_id=manifest.group_id, stream_id=manifest.stream_id, epoch=manifest.epoch,
        first_sequence=manifest.first_sequence, last_sequence=manifest.last_sequence,
        matched_record_count=len(package.records), terminal_event_hash=manifest.final_event_hash,
    )


class RestoreState(str, Enum):
    """Fail-closed restore comparison outcomes; none authorizes append."""

    VERIFIED_MATCH = "VERIFIED_MATCH"
    WITNESS_RECOVERY_MISMATCH = "WITNESS_RECOVERY_MISMATCH"
    RECOVERY_WITNESS_CONFLICT = "RECOVERY_WITNESS_CONFLICT"
    LOCAL_DUPLICATE = "LOCAL_DUPLICATE"
    LOCAL_SCOPE_MISMATCH = "LOCAL_SCOPE_MISMATCH"
    LOCAL_HISTORY_GAP = "LOCAL_HISTORY_GAP"
    LOCAL_BEHIND_TRUSTED_HIGH_WATER = "LOCAL_BEHIND_TRUSTED_HIGH_WATER"
    LOCAL_AHEAD_OF_TRUSTED_HIGH_WATER = "LOCAL_AHEAD_OF_TRUSTED_HIGH_WATER"
    LOCAL_RECOVERY_CONFLICT = "LOCAL_RECOVERY_CONFLICT"


@dataclass(frozen=True, slots=True)
class RecoveryRestoreAssessment:
    classification: RestoreState
    local_high_water_sequence: int
    recovery_high_water_sequence: int
    witness_high_water_sequence: int
    matched_event_count: int
    reason: str
    append_blocked: bool = True
    requires_authorized_restore_decision: bool = True


def assess_restore_state(
    local_events: Sequence[PreparedGroupToolAuditEvent],
    package: RecoveryPackage,
    verified_recovery: VerifiedRecovery,
    witness_entries: Sequence[CommittedHistoryEntry],
    verified_witness_history: VerifiedHistory,
) -> RecoveryRestoreAssessment:
    """Classify local/recovery/witness state without granting restore or append authority.

    The two Verified* values must be outputs of the corresponding cryptographic
    verifiers. This helper never unblocks append; an external governed recovery
    decision is required even for VERIFIED_MATCH.
    """
    if not isinstance(package, RecoveryPackage) or not isinstance(package.manifest, RecoveryManifest):
        raise RecoverySourceError("restore assessment requires a recovery package")
    if not isinstance(verified_recovery, VerifiedRecovery) or not isinstance(verified_witness_history, VerifiedHistory):
        raise RecoverySourceError("restore assessment requires verified recovery and witness results")
    manifest = package.manifest
    for event in local_events:
        if not isinstance(event, PreparedGroupToolAuditEvent):
            raise RecoverySourceError("local restore candidate contains an unsupported event")
    recovery_head = manifest.last_sequence
    witness_head = verified_witness_history.last_sequence
    local_head = max((event.sequence for event in local_events), default=0)

    def result(state: RestoreState, matched: int, reason: str) -> RecoveryRestoreAssessment:
        return RecoveryRestoreAssessment(
            classification=state,
            local_high_water_sequence=local_head,
            recovery_high_water_sequence=recovery_head,
            witness_high_water_sequence=witness_head,
            matched_event_count=matched,
            reason=reason,
            append_blocked=True,
            requires_authorized_restore_decision=True,
        )

    if (
        verified_recovery.group_id != manifest.group_id
        or verified_recovery.stream_id != manifest.stream_id
        or verified_recovery.epoch != manifest.epoch
        or verified_recovery.first_sequence != manifest.first_sequence
        or verified_recovery.last_sequence != manifest.last_sequence
        or verified_recovery.record_count != manifest.record_count
        or verified_recovery.ordered_records_root != manifest.ordered_records_root
        or verified_recovery.terminal_event_hash != manifest.final_event_hash
    ):
        raise RecoverySourceError("recovery verification result does not match package manifest")
    if (
        verified_witness_history.group_id != manifest.group_id
        or verified_witness_history.stream_id != manifest.stream_id
        or verified_witness_history.epoch != manifest.epoch
        or verified_witness_history.first_sequence != manifest.first_sequence
        or verified_witness_history.last_sequence != manifest.last_sequence
        or verified_witness_history.record_count != manifest.record_count
        or verified_witness_history.terminal_event_hash != manifest.final_event_hash
    ):
        return result(
            RestoreState.WITNESS_RECOVERY_MISMATCH, 0,
            "independently verified witness and recovery high-water evidence differ",
        )
    try:
        reconcile_recovery_with_witness(
            package, verified_recovery, witness_entries, verified_witness_history,
        )
    except RecoverySourceError as exc:
        return result(RestoreState.RECOVERY_WITNESS_CONFLICT, 0, str(exc))

    local_by_sequence: dict[int, PreparedGroupToolAuditEvent] = {}
    local_event_ids: set[str] = set()
    for event in local_events:
        if event.sequence in local_by_sequence or event.event_id in local_event_ids:
            return result(RestoreState.LOCAL_DUPLICATE, 0, "local candidate contains duplicate sequence or event identity")
        if (
            event.group_id != manifest.group_id
            or event.stream_id != manifest.stream_id
        ):
            return result(RestoreState.LOCAL_SCOPE_MISMATCH, 0, "local candidate contains an event outside the verified scope")
        local_by_sequence[event.sequence] = event
        local_event_ids.add(event.event_id)

    local_sequences = sorted(local_by_sequence)
    if local_sequences and any(
        right != left + 1 for left, right in zip(local_sequences, local_sequences[1:])
    ):
        return result(RestoreState.LOCAL_HISTORY_GAP, 0, "local candidate contains a sequence gap")
    if local_sequences and local_sequences[0] != manifest.first_sequence:
        return result(RestoreState.LOCAL_HISTORY_GAP, 0, "local candidate does not begin at the verified recovery range")
    if local_head < recovery_head:
        return result(
            RestoreState.LOCAL_BEHIND_TRUSTED_HIGH_WATER, 0,
            "local backup is behind the independently verified recovery/witness high-water mark",
        )
    if local_head > recovery_head:
        return result(
            RestoreState.LOCAL_AHEAD_OF_TRUSTED_HIGH_WATER, 0,
            "local candidate contains events beyond the independently verified recovery/witness high-water mark",
        )
    if len(local_sequences) != manifest.record_count:
        return result(RestoreState.LOCAL_HISTORY_GAP, 0, "local candidate does not cover the complete verified sequence range")

    matched = 0
    for record in package.records:
        event = local_by_sequence.get(record.sequence)
        if event is None:
            return result(RestoreState.LOCAL_HISTORY_GAP, matched, "local candidate is missing a verified recovery sequence")
        expected = (
            record.event_id, record.group_id, record.company_id, record.business_id,
            record.stream_id, record.sequence, record.previous_hash, record.event_hash,
        )
        actual = (
            event.event_id, event.group_id, event.company_id, event.business_id,
            event.stream_id, event.sequence, event.previous_hash, event.event_hash,
        )
        if actual != expected:
            return result(
                RestoreState.LOCAL_RECOVERY_CONFLICT, matched,
                "local candidate conflicts with the verified recovery record",
            )
        matched += 1
    return result(
        RestoreState.VERIFIED_MATCH, matched,
        "local, recovery and witness histories match for the verified range; append remains blocked pending an authorized restore decision",
    )


class RecoveryLookupState(str, Enum):
    FOUND = "FOUND"
    NOT_FOUND = "NOT_FOUND"
    UNAVAILABLE = "UNAVAILABLE"


class RecoveryWriteResolutionState(str, Enum):
    DURABLE_ACKNOWLEDGED = "DURABLE_ACKNOWLEDGED"
    RECEIPT_REQUIRED = "RECEIPT_REQUIRED"
    RETRY_SAME_IDENTITY = "RETRY_SAME_IDENTITY"
    OUTCOME_UNKNOWN = "OUTCOME_UNKNOWN"
    QUARANTINED = "QUARANTINED"


@dataclass(frozen=True, slots=True)
class RecoveryWriteResolution:
    state: RecoveryWriteResolutionState
    idempotency_key: str
    record_digest: str
    reason: str
    durable_acknowledged: bool
    retry_same_identity: bool
    append_blocked: bool = True


def recovery_write_idempotency_key(record: RecoveryRecord) -> str:
    """Derive one stable idempotency key from the immutable recovery identity."""
    validate_recovery_record(record)
    material = {
        "source_id": record.source_id,
        "group_id": record.group_id,
        "company_id": record.company_id,
        "business_id": record.business_id,
        "stream_id": record.stream_id,
        "epoch": record.epoch,
        "sequence": record.sequence,
        "event_id": record.event_id,
        "record_digest": _record_digest(record),
    }
    return "recovery-write-v1:" + sha256_digest(
        material, ProofDomain.RECOVERY_WRITE_IDEMPOTENCY
    ).hex()


def resolve_recovery_write_outcome(
    record: RecoveryRecord,
    *,
    idempotency_key: str,
    lookup_state: RecoveryLookupState,
    lookup_record: RecoveryRecord | None = None,
    receipt: RecoveryWriteReceipt | None = None,
    receipt_public_key: object | None = None,
    expected_signing_key_id: str | None = None,
) -> RecoveryWriteResolution:
    """Resolve an unknown write without changing its immutable identity or retry key."""
    validate_recovery_record(record)
    expected_key = recovery_write_idempotency_key(record)
    digest = _record_digest(record)

    def resolution(state, reason, *, durable=False, retry=False):
        return RecoveryWriteResolution(
            state=state, idempotency_key=expected_key, record_digest=digest,
            reason=reason, durable_acknowledged=durable,
            retry_same_identity=retry, append_blocked=True,
        )

    if idempotency_key != expected_key:
        return resolution(
            RecoveryWriteResolutionState.QUARANTINED,
            "idempotency key does not match the immutable recovery record",
        )
    if not isinstance(lookup_state, RecoveryLookupState):
        return resolution(
            RecoveryWriteResolutionState.QUARANTINED,
            "recovery lookup state is unsupported",
        )
    if lookup_state is RecoveryLookupState.FOUND:
        if not isinstance(lookup_record, RecoveryRecord):
            return resolution(
                RecoveryWriteResolutionState.QUARANTINED,
                "recovery source reported FOUND without an exact record",
            )
        try:
            found_digest = _record_digest(lookup_record)
        except RecoverySourceError:
            return resolution(
                RecoveryWriteResolutionState.QUARANTINED,
                "recovery source returned an invalid record",
            )
        if found_digest != digest:
            return resolution(
                RecoveryWriteResolutionState.QUARANTINED,
                "recovery source returned conflicting content for the stable event identity",
            )
    elif lookup_state is RecoveryLookupState.NOT_FOUND:
        if lookup_record is not None or receipt is not None:
            return resolution(
                RecoveryWriteResolutionState.QUARANTINED,
                "NOT_FOUND conflicts with returned record or durable receipt evidence",
            )
        return resolution(
            RecoveryWriteResolutionState.RETRY_SAME_IDENTITY,
            "authoritative not-found permits retry only with the same event identity and idempotency key",
            retry=True,
        )
    elif lookup_state is RecoveryLookupState.UNAVAILABLE and lookup_record is not None:
        return resolution(
            RecoveryWriteResolutionState.QUARANTINED,
            "unavailable lookup must not return a record",
        )

    if receipt is not None:
        if receipt_public_key is None or not expected_signing_key_id:
            return resolution(
                RecoveryWriteResolutionState.QUARANTINED,
                "durable receipt cannot be accepted without resolved verification material",
            )
        try:
            verify_recovery_write_receipt(
                receipt, record, receipt_public_key,
                expected_signing_key_id=expected_signing_key_id,
            )
        except RecoverySourceError as exc:
            return resolution(RecoveryWriteResolutionState.QUARANTINED, str(exc))
        if lookup_state is RecoveryLookupState.NOT_FOUND:
            return resolution(
                RecoveryWriteResolutionState.QUARANTINED,
                "signed durable receipt conflicts with authoritative not-found",
            )
        return resolution(
            RecoveryWriteResolutionState.DURABLE_ACKNOWLEDGED,
            "exact signed durable receipt verified; local/witness reconciliation is still required",
            durable=True,
        )

    if lookup_state is RecoveryLookupState.FOUND:
        return resolution(
            RecoveryWriteResolutionState.RECEIPT_REQUIRED,
            "exact record exists but its signed durable write receipt is not yet verified",
        )
    return resolution(
        RecoveryWriteResolutionState.OUTCOME_UNKNOWN,
        "recovery source is unavailable; preserve the original identity and do not blind-retry",
    )


def _validate_recovery_checkpoint_lineage(
    manifest: RecoveryManifest,
    prior_checkpoint: TrustedCheckpoint,
    transition_checkpoint: TrustedCheckpoint | None,
) -> None:
    if not isinstance(prior_checkpoint, TrustedCheckpoint):
        raise RecoverySourceError("prior recovery checkpoint has an unsupported type")
    if (
        manifest.group_id != prior_checkpoint.group_id
        or manifest.stream_id != prior_checkpoint.stream_id
    ):
        raise RecoverySourceError("recovery checkpoint scope changed")
    if manifest.epoch == prior_checkpoint.epoch:
        if transition_checkpoint is not None:
            raise RecoverySourceError("same-epoch checkpoint must not carry an epoch transition")
        if (
            manifest.start_checkpoint_id != prior_checkpoint.checkpoint_id
            or manifest.start_sequence != prior_checkpoint.sequence
            or manifest.start_hash != prior_checkpoint.event_hash
        ):
            raise RecoverySourceError("same-epoch manifest does not extend the exact prior checkpoint")
        if manifest.last_sequence <= prior_checkpoint.sequence:
            raise RecoverySourceError("recovery checkpoint must advance monotonically within an epoch")
        return
    if manifest.epoch != prior_checkpoint.epoch + 1:
        raise RecoverySourceError("recovery checkpoint cannot roll back or skip an epoch")
    if not isinstance(transition_checkpoint, TrustedCheckpoint):
        raise RecoverySourceError("next-epoch checkpoint requires a separately verified epoch transition")
    if (
        transition_checkpoint.group_id != prior_checkpoint.group_id
        or transition_checkpoint.stream_id != prior_checkpoint.stream_id
        or transition_checkpoint.epoch != prior_checkpoint.epoch + 1
        or transition_checkpoint.sequence != 0
        or transition_checkpoint.event_hash != prior_checkpoint.event_hash
        or manifest.start_checkpoint_id != transition_checkpoint.checkpoint_id
        or manifest.start_sequence != transition_checkpoint.sequence
        or manifest.start_hash != transition_checkpoint.event_hash
    ):
        raise RecoverySourceError("new-epoch recovery manifest is not bound to the verified transition checkpoint")


def create_recovery_checkpoint(
    manifest: RecoveryManifest,
    prior_checkpoint: TrustedCheckpoint,
    *,
    checkpoint_id: str,
    issued_at: str,
    signing_private_key: object,
    transition_checkpoint: TrustedCheckpoint | None = None,
) -> RecoveryCheckpoint:
    """Create a source-signed checkpoint only for a monotonic manifest advance."""
    if not isinstance(manifest, RecoveryManifest):
        raise RecoverySourceError("recovery manifest has an unsupported type")
    _validate_recovery_checkpoint_lineage(manifest, prior_checkpoint, transition_checkpoint)
    _require_text(checkpoint_id, "checkpoint_id")
    _require_utc(issued_at, "issued_at")
    unsigned = RecoveryCheckpoint(
        schema_version=1,
        checkpoint_id=checkpoint_id,
        source_id=manifest.source_id,
        group_id=manifest.group_id,
        stream_id=manifest.stream_id,
        epoch=manifest.epoch,
        sequence=manifest.last_sequence,
        event_hash=manifest.final_event_hash,
        manifest_id=manifest.manifest_id,
        manifest_root=manifest.ordered_records_root,
        previous_checkpoint_id=prior_checkpoint.checkpoint_id,
        previous_epoch=prior_checkpoint.epoch,
        previous_sequence=prior_checkpoint.sequence,
        previous_hash=prior_checkpoint.event_hash,
        transition_checkpoint_id=transition_checkpoint.checkpoint_id if transition_checkpoint else None,
        issued_at=issued_at,
        signing_key_id=ed25519_key_id(signing_private_key.public_key()),
        signature_algorithm=_SIGNATURE_ALGORITHM,
        signature=bytes(64),
    )
    signature = sign_record(signing_private_key, unsigned.body(), ProofDomain.RECOVERY_CHECKPOINT)
    return replace(unsigned, signature=signature)


def verify_recovery_checkpoint(
    checkpoint: RecoveryCheckpoint,
    manifest: RecoveryManifest,
    verified_recovery: VerifiedRecovery,
    prior_checkpoint: TrustedCheckpoint,
    public_key: object,
    *,
    expected_signing_key_id: str,
    transition_checkpoint: TrustedCheckpoint | None = None,
) -> TrustedCheckpoint:
    """Verify source signature, manifest binding and monotonic anti-rollback lineage."""
    if not isinstance(checkpoint, RecoveryCheckpoint) or not isinstance(manifest, RecoveryManifest):
        raise RecoverySourceError("recovery checkpoint or manifest has an unsupported type")
    if not isinstance(verified_recovery, VerifiedRecovery):
        raise RecoverySourceError("checkpoint verification requires an independently verified recovery package")
    if isinstance(checkpoint.schema_version, bool) or not isinstance(checkpoint.schema_version, int) or checkpoint.schema_version != 1:
        raise RecoverySourceError("unsupported recovery checkpoint schema version")
    for field in (
        "checkpoint_id", "source_id", "group_id", "stream_id", "manifest_id",
        "previous_checkpoint_id", "signing_key_id",
    ):
        _require_text(getattr(checkpoint, field), field)
    if checkpoint.transition_checkpoint_id is not None:
        _require_text(checkpoint.transition_checkpoint_id, "transition_checkpoint_id")
    _require_positive(checkpoint.epoch, "checkpoint.epoch")
    _require_positive(checkpoint.sequence, "checkpoint.sequence", allow_zero=True)
    _require_hash(checkpoint.event_hash, "checkpoint.event_hash", allow_empty=checkpoint.sequence == 0)
    _require_hash(checkpoint.manifest_root, "checkpoint.manifest_root")
    _require_positive(checkpoint.previous_epoch, "checkpoint.previous_epoch")
    _require_positive(checkpoint.previous_sequence, "checkpoint.previous_sequence", allow_zero=True)
    _require_hash(checkpoint.previous_hash, "checkpoint.previous_hash", allow_empty=checkpoint.previous_sequence == 0)
    _require_utc(checkpoint.issued_at, "checkpoint.issued_at")
    if checkpoint.signature_algorithm != _SIGNATURE_ALGORITHM or not isinstance(checkpoint.signature, bytes) or len(checkpoint.signature) != 64:
        raise RecoverySourceError("unsupported recovery checkpoint signature profile")
    _require_text(expected_signing_key_id, "expected_signing_key_id")
    if checkpoint.signing_key_id != expected_signing_key_id or ed25519_key_id(public_key) != expected_signing_key_id:
        raise RecoverySourceError("recovery checkpoint signer is not the exact trusted public key")
    try:
        verify_record(public_key, checkpoint.body(), checkpoint.signature, ProofDomain.RECOVERY_CHECKPOINT)
    except ProofVerificationError as exc:
        raise RecoverySourceError("recovery checkpoint signature verification failed") from exc
    _validate_recovery_checkpoint_lineage(manifest, prior_checkpoint, transition_checkpoint)
    if (
        checkpoint.previous_checkpoint_id != prior_checkpoint.checkpoint_id
        or checkpoint.previous_epoch != prior_checkpoint.epoch
        or checkpoint.previous_sequence != prior_checkpoint.sequence
        or checkpoint.previous_hash != prior_checkpoint.event_hash
        or checkpoint.transition_checkpoint_id != (transition_checkpoint.checkpoint_id if transition_checkpoint else None)
    ):
        raise RecoverySourceError("recovery checkpoint does not bind the exact prior checkpoint lineage")
    if (
        checkpoint.source_id != manifest.source_id
        or checkpoint.group_id != manifest.group_id
        or checkpoint.stream_id != manifest.stream_id
        or checkpoint.epoch != manifest.epoch
        or checkpoint.sequence != manifest.last_sequence
        or checkpoint.event_hash != manifest.final_event_hash
        or checkpoint.manifest_id != manifest.manifest_id
        or checkpoint.manifest_root != manifest.ordered_records_root
    ):
        raise RecoverySourceError("recovery checkpoint does not bind the exact verified manifest")
    if (
        verified_recovery.group_id != manifest.group_id
        or verified_recovery.stream_id != manifest.stream_id
        or verified_recovery.epoch != manifest.epoch
        or verified_recovery.first_sequence != manifest.first_sequence
        or verified_recovery.last_sequence != manifest.last_sequence
        or verified_recovery.record_count != manifest.record_count
        or verified_recovery.terminal_event_hash != manifest.final_event_hash
        or verified_recovery.ordered_records_root != manifest.ordered_records_root
    ):
        raise RecoverySourceError("verified recovery result does not match checkpoint manifest")
    return TrustedCheckpoint(
        checkpoint_id=checkpoint.checkpoint_id,
        group_id=checkpoint.group_id,
        stream_id=checkpoint.stream_id,
        epoch=checkpoint.epoch,
        sequence=checkpoint.sequence,
        event_hash=checkpoint.event_hash,
    )
