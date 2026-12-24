"""Read-only D03 evidence adapter over Foundation metadata and scoped content storage.

The adapter deliberately accepts only Business-scoped evidence whose Foundation
business row exactly matches the supplied Group/Company/Business scope. It
requires Foundation metadata to be integrity-verified and independently checks
the stored bytes against Foundation's immutable size and SHA-256 metadata.
"""
from __future__ import annotations

from hashlib import sha256
from typing import Any

from group_foundation.models import EvidenceRecord, EvidenceStatus, Scope


class FoundationEvidenceReadBackError(RuntimeError):
    """Exact Foundation evidence bytes could not be safely read."""


class FoundationBusinessEvidenceObjectReader:
    """D03 document-storage verifier backed by Foundation evidence metadata.

    This adapter does not create evidence, change Foundation evidence status,
    append Foundation audit events, or manage the storage lifecycle. Those
    actions remain with Foundation's evidence registry service.
    """

    verifier_id = "foundation.business_evidence_object_reader.v1"

    def __init__(self, *, repository: Any, content_store: Any) -> None:
        if not callable(getattr(repository, "get_business", None)):
            raise TypeError("Foundation repository get_business read port is required")
        if not callable(getattr(repository, "get_evidence_record_by_ref", None)):
            raise TypeError("Foundation evidence metadata read port is required")
        if not callable(getattr(content_store, "get_scoped", None)):
            raise TypeError("Foundation scoped evidence content read port is required")
        self._repository = repository
        self._content_store = content_store

    @staticmethod
    def _canonical_digest(value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("Evidence SHA-256 digest must be text")
        digest = value.removeprefix("sha256:")
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise ValueError("Evidence SHA-256 digest is not canonical")
        return digest

    def _read_verified_record(self, document_ref: str, *, scope: Scope) -> tuple[EvidenceRecord, bytes]:
        if not isinstance(scope, Scope) or not all((
            scope.group_id, scope.company_id, scope.business_id,
        )):
            raise FoundationEvidenceReadBackError("Exact Group/Company/Business scope is required")
        if not isinstance(document_ref, str) or not document_ref.strip():
            raise FoundationEvidenceReadBackError("Exact Foundation evidence reference is required")

        business = self._repository.get_business(scope.business_id)
        if (
            business is None
            or business.business_id != scope.business_id
            or business.company_id != scope.company_id
            or business.group_id != scope.group_id
        ):
            raise FoundationEvidenceReadBackError("Foundation Business does not match the exact D03 scope")

        record = self._repository.get_evidence_record_by_ref(document_ref)
        if (
            not isinstance(record, EvidenceRecord)
            or record.evidence_ref != document_ref
            or record.resource_type != "business"
            or record.resource_id != scope.business_id
            or record.status is not EvidenceStatus.INTEGRITY_VERIFIED
        ):
            raise FoundationEvidenceReadBackError("Foundation evidence metadata is absent, unverified or out of scope")

        expected_digest = self._canonical_digest(record.sha256)
        if isinstance(record.size_bytes, bool) or not isinstance(record.size_bytes, int) or record.size_bytes < 1:
            raise FoundationEvidenceReadBackError("Foundation evidence size metadata is invalid")

        try:
            content = self._content_store.get_scoped(
                f"business:{scope.business_id}", record.storage_key,
            )
        except Exception as exc:
            raise FoundationEvidenceReadBackError("Foundation evidence bytes are unavailable in the exact scope") from None
        if (
            not isinstance(content, bytes)
            or not content
            or len(content) != record.size_bytes
            or sha256(content).hexdigest() != expected_digest
        ):
            raise FoundationEvidenceReadBackError("Foundation evidence bytes do not match immutable metadata")
        return record, content

    def verify_evidence_object(
        self, document_ref: str, *, content_hash: str, scope: Scope,
    ) -> bool:
        """Return true only when Foundation metadata and stored bytes match D03."""
        try:
            record, _ = self._read_verified_record(document_ref, scope=scope)
            return sha256(self._content_store.get_scoped(
                f"business:{scope.business_id}", record.storage_key,
            )).hexdigest() == self._canonical_digest(content_hash)
        except Exception:
            return False

    def read_evidence_object(self, document_ref: str, *, scope: Scope) -> bytes:
        """Read exact verified bytes; callers must perform their own purpose authorization."""
        _, content = self._read_verified_record(document_ref, scope=scope)
        return content
