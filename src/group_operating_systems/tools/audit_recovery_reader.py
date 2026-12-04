"""Read-only, manifest-pinned loader for independently verifiable recovery packages.

This coordinates a provider-neutral source port. It does not establish that a
provider is durable, independent, or trustworthy. The starting checkpoint and
verification key must come from a separate trust boundary.
"""
from __future__ import annotations

from dataclasses import dataclass

from group_operating_systems.tools.audit_witness_history import TrustedCheckpoint
from group_operating_systems.tools.audit_witness_proof import ed25519_key_id
from group_operating_systems.tools.audit_recovery_source import (
    AuditRecoverySource, RecoveryManifest, RecoveryPackage, RecoveryRecord,
    RecoverySourceError, VerifiedRecovery, verify_recovery_package,
)


@dataclass(frozen=True, slots=True)
class LoadedRecoveryPackage:
    package: RecoveryPackage
    verified: VerifiedRecovery
    pages_read: int


def load_and_verify_recovery_package(
    source: AuditRecoverySource, *, manifest_id: str, stream_id: str, epoch: int,
    trusted_checkpoint: TrustedCheckpoint, public_key: object,
    expected_signing_key_id: str, page_size: int = 500, max_pages: int = 1000,
) -> LoadedRecoveryPackage:
    """Read one exact manifest snapshot and verify it against external trust anchors."""
    if not isinstance(manifest_id, str) or not manifest_id:
        raise RecoverySourceError("manifest_id must be a non-empty string")
    if not isinstance(stream_id, str) or not stream_id:
        raise RecoverySourceError("stream_id must be a non-empty string")
    if isinstance(epoch, bool) or not isinstance(epoch, int) or epoch < 1:
        raise RecoverySourceError("epoch must be a positive integer")
    if isinstance(page_size, bool) or not isinstance(page_size, int) or page_size < 1:
        raise RecoverySourceError("page_size must be a positive integer")
    if isinstance(max_pages, bool) or not isinstance(max_pages, int) or max_pages < 1:
        raise RecoverySourceError("max_pages must be a positive integer")
    if not isinstance(trusted_checkpoint, TrustedCheckpoint):
        raise RecoverySourceError("an externally trusted starting checkpoint is required")
    if not isinstance(expected_signing_key_id, str) or not expected_signing_key_id:
        raise RecoverySourceError("expected_signing_key_id must be non-empty")
    if ed25519_key_id(public_key) != expected_signing_key_id:
        raise RecoverySourceError("verification key does not match the externally trusted key ID")

    manifest = source.read_manifest(stream_id, epoch)
    if not isinstance(manifest, RecoveryManifest):
        raise RecoverySourceError("requested recovery manifest is unavailable")
    if manifest.manifest_id != manifest_id:
        raise RecoverySourceError("source did not return the exact requested manifest")
    if (manifest.stream_id, manifest.epoch) != (stream_id, epoch):
        raise RecoverySourceError("recovery manifest scope does not match request")
    if manifest.start_checkpoint_id != trusted_checkpoint.checkpoint_id:
        raise RecoverySourceError("manifest does not extend the supplied trusted checkpoint")

    records: list[RecoveryRecord] = []
    after_sequence = manifest.start_sequence
    pages_read = 0
    while True:
        if pages_read >= max_pages:
            raise RecoverySourceError("recovery pagination exceeded the configured page limit")
        page = source.list_recovery_records(stream_id, epoch, manifest_id, after_sequence, page_size)
        pages_read += 1
        if (
            page.manifest_id != manifest_id or page.source_id != manifest.source_id
            or page.stream_id != stream_id or page.epoch != epoch
            or page.after_sequence != after_sequence
        ):
            raise RecoverySourceError("recovery page is not bound to the requested manifest and cursor")
        if not isinstance(page.records, tuple) or len(page.records) > page_size:
            raise RecoverySourceError("recovery page has an invalid record collection or exceeds page size")
        expected = after_sequence + 1
        for record in page.records:
            if not isinstance(record, RecoveryRecord):
                raise RecoverySourceError("recovery page contains an unsupported record")
            if record.sequence != expected:
                raise RecoverySourceError("recovery page contains a gap, duplicate, or out-of-order record")
            if (
                record.source_id != manifest.source_id or record.group_id != manifest.group_id
                or record.stream_id != stream_id or record.epoch != epoch
            ):
                raise RecoverySourceError("recovery record scope differs from the signed manifest")
            records.append(record)
            expected += 1
        if page.end_of_range:
            if page.next_after_sequence is not None:
                raise RecoverySourceError("terminal recovery page unexpectedly advertises another cursor")
            if not page.records or records[-1].sequence != manifest.last_sequence:
                raise RecoverySourceError("terminal recovery page does not reach the signed manifest head")
            break
        if not page.records or page.next_after_sequence != page.records[-1].sequence:
            raise RecoverySourceError("non-terminal recovery page has no advancing continuation cursor")
        if page.next_after_sequence <= after_sequence:
            raise RecoverySourceError("recovery pagination cursor did not advance")
        after_sequence = page.next_after_sequence

    package = RecoveryPackage(manifest=manifest, records=tuple(records))
    verified = verify_recovery_package(
        package, public_key, trusted_checkpoint,
        expected_signing_key_id=expected_signing_key_id,
    )
    return LoadedRecoveryPackage(package=package, verified=verified, pages_read=pages_read)
