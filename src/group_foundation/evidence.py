"""Provider-neutral, resource-scoped evidence object storage and integrity service."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import PurePosixPath
from typing import Protocol
from uuid import uuid4

from .errors import AccessDeniedError, DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import EvidenceRecord, EvidenceStatus
from .repository import AuditEvent, RegistryRepository


@dataclass(frozen=True, slots=True)
class EvidenceObjectMetadata:
    storage_key: str
    scope_key: str
    size_bytes: int
    sha256: str
    created_at: str


@dataclass(frozen=True, slots=True)
class EvidenceStoreCapabilities:
    """Declared adapter guarantees; false means the feature is not provided."""

    durable: bool
    encryption_at_rest: bool
    retention_enforced: bool
    signed_download_urls: bool


class EvidenceContentStore(Protocol):
    """Resource-scoped object storage port; metadata remains independently auditable."""

    capabilities: EvidenceStoreCapabilities

    def put_scoped(
        self, scope_key: str, storage_key: str, content: bytes,
    ) -> EvidenceObjectMetadata: ...
    def get_scoped(self, scope_key: str, storage_key: str) -> bytes: ...
    def delete_scoped(self, scope_key: str, storage_key: str) -> None: ...
    def list_scoped(
        self, scope_key: str, *, prefix: str, limit: int = 100,
    ) -> tuple[EvidenceObjectMetadata, ...]: ...


class InMemoryEvidenceContentStore:
    """Ephemeral reference adapter for tests/development only."""

    capabilities = EvidenceStoreCapabilities(
        durable=False, encryption_at_rest=False,
        retention_enforced=False, signed_download_urls=False,
    )

    def __init__(self) -> None:
        self._objects: dict[tuple[str, str], tuple[bytes, str]] = {}

    @staticmethod
    def _validate_scope(scope_key: str) -> str:
        if not isinstance(scope_key, str) or not scope_key.strip() or len(scope_key) > 512:
            raise InvalidRecordError("Evidence scope key is required and must be <=512 characters")
        if any(ord(char) < 32 or ord(char) == 127 for char in scope_key):
            raise InvalidRecordError("Evidence scope key contains control characters")
        return scope_key.strip()

    @staticmethod
    def _validate_storage_key(storage_key: str) -> str:
        if not isinstance(storage_key, str) or not storage_key or "\x00" in storage_key or "\\" in storage_key:
            raise InvalidRecordError("Evidence storage key must be a safe relative POSIX path")
        path = PurePosixPath(storage_key)
        if path.is_absolute() or not path.parts or storage_key.endswith("/") or any(part in {"", ".", ".."} for part in path.parts):
            raise InvalidRecordError("Evidence storage key must not escape its scope")
        return storage_key

    def put_scoped(self, scope_key: str, storage_key: str, content: bytes) -> EvidenceObjectMetadata:
        scope = self._validate_scope(scope_key)
        storage_key = self._validate_storage_key(storage_key)
        if not isinstance(content, bytes) or not content:
            raise InvalidRecordError("Evidence content must be non-empty bytes")
        key = (scope, storage_key)
        if key in self._objects:
            raise DuplicateRecordError("Evidence storage key already exists in this scope")
        stored = bytes(content)
        created_at = datetime.now(timezone.utc).isoformat()
        self._objects[key] = (stored, created_at)
        return EvidenceObjectMetadata(storage_key, scope, len(stored), sha256(stored).hexdigest(), created_at)

    def get_scoped(self, scope_key: str, storage_key: str) -> bytes:
        key = (self._validate_scope(scope_key), self._validate_storage_key(storage_key))
        if key not in self._objects:
            raise RecordNotFoundError("Evidence content not found in configured scope")
        return self._objects[key][0]

    def delete_scoped(self, scope_key: str, storage_key: str) -> None:
        self._objects.pop((self._validate_scope(scope_key), self._validate_storage_key(storage_key)), None)

    def list_scoped(self, scope_key: str, *, prefix: str, limit: int = 100) -> tuple[EvidenceObjectMetadata, ...]:
        scope = self._validate_scope(scope_key)
        if not isinstance(prefix, str) or not prefix or "\x00" in prefix or "\\" in prefix:
            raise InvalidRecordError("Evidence object prefix is required and must be a safe relative path")
        path = PurePosixPath(prefix)
        if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
            raise InvalidRecordError("Evidence object prefix must not escape its scope")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise InvalidRecordError("Evidence object list limit must be between 1 and 500")
        result = []
        for (item_scope, storage_key), (content, created_at) in sorted(self._objects.items()):
            if item_scope == scope and storage_key.startswith(prefix):
                result.append(EvidenceObjectMetadata(
                    storage_key, scope, len(content), sha256(content).hexdigest(), created_at,
                ))
                if len(result) >= limit:
                    break
        return tuple(result)

    # Legacy unscoped helpers remain for isolated adapter tests only. Application
    # services use the scoped methods above.
    _LEGACY_SCOPE = "legacy:unscoped"

    def put(self, storage_key: str, content: bytes) -> None:
        self.put_scoped(self._LEGACY_SCOPE, storage_key, content)

    def get(self, storage_key: str) -> bytes:
        return self.get_scoped(self._LEGACY_SCOPE, storage_key)

    def delete(self, storage_key: str) -> None:
        self.delete_scoped(self._LEGACY_SCOPE, storage_key)


class EvidenceRegistryService:
    def __init__(self, repository: RegistryRepository, content_store: EvidenceContentStore,
                 *, max_bytes: int = 20 * 1024 * 1024,
                 require_encryption_at_rest: bool = False,
                 require_retention_enforcement: bool = False) -> None:
        if max_bytes < 1:
            raise ValueError("Evidence size limit must be positive")
        if not isinstance(require_encryption_at_rest, bool) or not isinstance(require_retention_enforcement, bool):
            raise ValueError("Evidence storage capability requirements must be boolean")
        if require_encryption_at_rest and not content_store.capabilities.encryption_at_rest:
            raise ValueError("Configured evidence store does not provide required encryption at rest")
        if require_retention_enforcement and not content_store.capabilities.retention_enforced:
            raise ValueError("Configured evidence store does not enforce the required retention policy")
        self.repository = repository
        self.content_store = content_store
        self.max_bytes = max_bytes

    @staticmethod
    def _validate_filename(filename: str) -> str:
        if not isinstance(filename, str):
            raise InvalidRecordError("Evidence filename must be text")
        value = filename.strip()
        if not value or value in {".", ".."} or "/" in value or "\\" in value:
            raise InvalidRecordError("Evidence filename must be a plain filename without a path")
        if any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise InvalidRecordError("Evidence filename contains control characters")
        if len(value) > 255:
            raise InvalidRecordError("Evidence filename exceeds 255 characters")
        return value

    @staticmethod
    def _scope_key(resource_type: str, resource_id: str) -> str:
        return f"{resource_type.strip()}:{resource_id.strip()}"

    def _resource_exists(self, resource_type: str, resource_id: str) -> bool:
        getters = {
            "group": "get_group",
            "company": "get_company",
            "business": "get_business",
            "legal_entity": "get_legal_entity",
            "department": "get_department",
            "employee": "get_employee",
            "approval_request": "get_approval_request",
            "decision": "get_decision",
            "policy": "get_policy",
        }
        getter_name = getters.get(resource_type)
        getter = getattr(self.repository, getter_name, None) if getter_name else None
        return callable(getter) and getter(resource_id) is not None

    def register(self, *, evidence_id: str, resource_type: str, resource_id: str,
                 filename: str, declared_media_type: str, content: bytes,
                 uploaded_by: str) -> EvidenceRecord:
        required = (evidence_id, resource_type, resource_id, declared_media_type, uploaded_by)
        if not all(isinstance(value, str) and value.strip() for value in required):
            raise InvalidRecordError("Evidence ID, resource, media type and uploader are required")
        resource_type = resource_type.strip()
        resource_id = resource_id.strip()
        filename = self._validate_filename(filename)
        if not isinstance(content, bytes) or not content:
            raise InvalidRecordError("Evidence content must be non-empty bytes")
        if len(content) > self.max_bytes:
            raise InvalidRecordError("Evidence exceeds the configured size limit")
        if self.repository.get_employee(uploaded_by) is None:
            raise AccessDeniedError("Evidence uploader must be a registered employee")
        if not self._resource_exists(resource_type, resource_id):
            raise RecordNotFoundError("Evidence target resource does not exist or has an unsupported type")
        if self.repository.get_evidence_record(evidence_id) is not None:
            raise DuplicateRecordError(f"Evidence record already exists: {evidence_id}")

        now = datetime.now(timezone.utc).isoformat()
        storage_key = f"evidence/{uuid4().hex}"
        scope_key = self._scope_key(resource_type, resource_id)
        digest = sha256(content).hexdigest()
        record = EvidenceRecord(
            evidence_id=evidence_id, evidence_ref=f"evidence://{evidence_id}",
            resource_type=resource_type, resource_id=resource_id,
            filename=filename, declared_media_type=declared_media_type.strip().lower(),
            size_bytes=len(content), sha256=digest,
            storage_key=storage_key, uploaded_by=uploaded_by,
            status=EvidenceStatus.STORED_UNVERIFIED, created_at=now,
        )
        stored = self.content_store.put_scoped(scope_key, storage_key, content)
        if stored.size_bytes != record.size_bytes or stored.sha256 != record.sha256:
            mismatch_error = InvalidRecordError(
                "Evidence store receipt does not match submitted content"
            )
            try:
                self.content_store.delete_scoped(scope_key, storage_key)
            except BaseException as cleanup_error:
                # A failed cleanup must not hide the primary receipt-integrity
                # failure. The scoped object may remain orphaned for read-only
                # discovery; preserve the cleanup failure as the explicit cause.
                raise mismatch_error from cleanup_error
            raise mismatch_error
        try:
            with self.repository.transaction():
                self.repository.add_evidence_record(record)
                self.repository.append_audit(AuditEvent(
                    event_id=f"audit:evidence:register:{evidence_id}",
                    actor_id=uploaded_by, action="evidence.register",
                    resource_type="evidence", resource_id=evidence_id,
                    scope_key=scope_key, outcome="stored_unverified",
                ))
        except BaseException as registration_error:
            # Object storage and registry metadata have separate commit boundaries.
            # Compensate even when cancellation or another BaseException interrupts
            # the metadata/audit Unit-of-Work after the object has been written.
            try:
                self.content_store.delete_scoped(scope_key, storage_key)
            except BaseException as compensation_error:
                # Preserve the metadata/audit failure as the primary exception while
                # retaining the cleanup failure as its explicit cause. The object
                # may now require read-only orphan discovery and operator review.
                raise registration_error from compensation_error
            raise
        return record

    def get(self, evidence_id: str) -> EvidenceRecord:
        record = self.repository.get_evidence_record(evidence_id)
        if record is None:
            raise RecordNotFoundError(f"Evidence record not found: {evidence_id}")
        return record

    def list_content_objects(self, *, resource_type: str, resource_id: str,
                             limit: int = 100) -> tuple[EvidenceObjectMetadata, ...]:
        """List content objects only within one explicit resource scope."""
        if not self._resource_exists(resource_type, resource_id):
            raise RecordNotFoundError("Evidence target resource does not exist")
        return self.content_store.list_scoped(
            self._scope_key(resource_type, resource_id), prefix="evidence/", limit=limit,
        )

    def list_orphaned_content_objects(
        self, *, resource_type: str, resource_id: str, limit: int = 100,
    ) -> tuple[EvidenceObjectMetadata, ...]:
        """Find scoped content objects that have no matching evidence metadata.

        This is a read-only diagnostic. Run it against a quiescent scope before
        treating results as orphans; concurrent registrations can temporarily
        expose content before their metadata Unit-of-Work commits. No object is
        deleted or otherwise modified by this method.
        """
        objects = self.list_content_objects(
            resource_type=resource_type, resource_id=resource_id, limit=limit,
        )
        registered_keys = {
            record.storage_key
            for record in self.repository.list_evidence_records(
                resource_type=resource_type.strip(), resource_id=resource_id.strip(),
            )
        }
        return tuple(item for item in objects if item.storage_key not in registered_keys)

    def check_integrity(self, evidence_id: str) -> bool:
        """Read-only byte-integrity check; does not update metadata or append audit."""
        record = self.get(evidence_id)
        scope_key = self._scope_key(record.resource_type, record.resource_id)
        try:
            content = self.content_store.get_scoped(scope_key, record.storage_key)
        except (RecordNotFoundError, InvalidRecordError):
            return False
        return (
            len(content) == record.size_bytes
            and sha256(content).hexdigest() == record.sha256
        )

    def read_verified_content(self, evidence_id: str) -> bytes:
        """Return evidence bytes only after a fresh scope-bound size/SHA-256 check."""
        record = self.get(evidence_id)
        scope_key = self._scope_key(record.resource_type, record.resource_id)
        content = self.content_store.get_scoped(scope_key, record.storage_key)
        if len(content) != record.size_bytes or sha256(content).hexdigest() != record.sha256:
            raise InvalidRecordError("Evidence content failed live size/SHA-256 verification")
        return bytes(content)

    def verify_integrity(self, evidence_id: str, *, actor_id: str = "SYSTEM") -> EvidenceRecord:
        record = self.get(evidence_id)
        scope_key = self._scope_key(record.resource_type, record.resource_id)
        try:
            content = self.content_store.get_scoped(scope_key, record.storage_key)
        except (RecordNotFoundError, InvalidRecordError):
            valid = False
            verification_note = "Stored evidence content is missing or unsafe to access in its resource scope"
        else:
            valid = len(content) == record.size_bytes and sha256(content).hexdigest() == record.sha256
            verification_note = (
                "Byte length and SHA-256 match" if valid
                else "Stored bytes do not match registered size or SHA-256"
            )
        now = datetime.now(timezone.utc).isoformat()
        from dataclasses import replace
        updated = replace(
            record,
            status=EvidenceStatus.INTEGRITY_VERIFIED if valid else EvidenceStatus.INTEGRITY_FAILED,
            verified_at=now,
            verification_note=verification_note,
        )
        with self.repository.transaction():
            self.repository.update_evidence_record(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:evidence:integrity:{evidence_id}:{uuid4().hex}",
                actor_id=actor_id, action="evidence.integrity_check",
                resource_type="evidence", resource_id=evidence_id,
                scope_key=scope_key,
                outcome=updated.status.value, reason=updated.verification_note,
            ))
        return updated
