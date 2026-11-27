"""Provider-neutral evidence metadata and integrity service."""
from __future__ import annotations

from hashlib import sha256
from typing import Protocol
from uuid import uuid4
from datetime import datetime, timezone

from .errors import AccessDeniedError, DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import EvidenceRecord, EvidenceStatus
from .repository import AuditEvent, RegistryRepository


class EvidenceContentStore(Protocol):
    """Port for a future approved object/file storage provider."""
    def put(self, storage_key: str, content: bytes) -> None: ...
    def get(self, storage_key: str) -> bytes: ...
    def delete(self, storage_key: str) -> None: ...


class InMemoryEvidenceContentStore:
    """Ephemeral reference adapter for tests/development only."""
    def __init__(self) -> None:
        self._objects: dict[str, bytes] = {}

    def put(self, storage_key: str, content: bytes) -> None:
        if storage_key in self._objects:
            raise DuplicateRecordError("Evidence storage key already exists")
        self._objects[storage_key] = bytes(content)

    def get(self, storage_key: str) -> bytes:
        if storage_key not in self._objects:
            raise RecordNotFoundError("Evidence content not found in configured store")
        return self._objects[storage_key]

    def delete(self, storage_key: str) -> None:
        self._objects.pop(storage_key, None)


class EvidenceRegistryService:
    def __init__(self, repository: RegistryRepository, content_store: EvidenceContentStore,
                 *, max_bytes: int = 20 * 1024 * 1024) -> None:
        if max_bytes < 1:
            raise ValueError("Evidence size limit must be positive")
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

    def _resource_exists(self, resource_type: str, resource_id: str) -> bool:
        registries = {
            "group": self.repository.groups,
            "company": self.repository.companies,
            "business": self.repository.businesses,
            "legal_entity": self.repository.legal_entities,
            "department": self.repository.departments,
            "employee": self.repository.employees,
            "approval_request": self.repository.approval_requests,
            "decision": self.repository.decisions,
            "policy": self.repository.policies,
        }
        registry = registries.get(resource_type)
        return registry is not None and resource_id in registry

    def register(self, *, evidence_id: str, resource_type: str, resource_id: str,
                 filename: str, declared_media_type: str, content: bytes,
                 uploaded_by: str) -> EvidenceRecord:
        required = (evidence_id, resource_type, resource_id, declared_media_type, uploaded_by)
        if not all(isinstance(value, str) and value.strip() for value in required):
            raise InvalidRecordError("Evidence ID, resource, media type and uploader are required")
        filename = self._validate_filename(filename)
        if not isinstance(content, bytes) or not content:
            raise InvalidRecordError("Evidence content must be non-empty bytes")
        if len(content) > self.max_bytes:
            raise InvalidRecordError("Evidence exceeds the configured size limit")
        if uploaded_by not in self.repository.employees:
            raise AccessDeniedError("Evidence uploader must be a registered employee")
        if not self._resource_exists(resource_type.strip(), resource_id.strip()):
            raise RecordNotFoundError("Evidence target resource does not exist or has an unsupported type")
        if evidence_id in self.repository.evidence_records:
            raise DuplicateRecordError(f"Evidence record already exists: {evidence_id}")

        now = datetime.now(timezone.utc).isoformat()
        storage_key = f"evidence/{uuid4().hex}"
        record = EvidenceRecord(
            evidence_id=evidence_id, evidence_ref=f"evidence://{evidence_id}",
            resource_type=resource_type.strip(), resource_id=resource_id.strip(),
            filename=filename, declared_media_type=declared_media_type.strip().lower(),
            size_bytes=len(content), sha256=sha256(content).hexdigest(),
            storage_key=storage_key, uploaded_by=uploaded_by,
            status=EvidenceStatus.STORED_UNVERIFIED, created_at=now,
        )
        self.content_store.put(storage_key, content)
        try:
            with self.repository.transaction():
                self.repository.add_evidence_record(record)
                self.repository.append_audit(AuditEvent(
                    event_id=f"audit:evidence:register:{evidence_id}",
                    actor_id=uploaded_by, action="evidence.register",
                    resource_type="evidence", resource_id=evidence_id,
                    scope_key=f"{resource_type.strip()}:{resource_id.strip()}",
                    outcome="stored_unverified",
                ))
        except Exception:
            self.content_store.delete(storage_key)
            raise
        return record

    def get(self, evidence_id: str) -> EvidenceRecord:
        record = self.repository.evidence_records.get(evidence_id)
        if record is None:
            raise RecordNotFoundError(f"Evidence record not found: {evidence_id}")
        return record

    def verify_integrity(self, evidence_id: str, *, actor_id: str = "SYSTEM") -> EvidenceRecord:
        record = self.get(evidence_id)
        try:
            content = self.content_store.get(record.storage_key)
        except (RecordNotFoundError, InvalidRecordError):
            valid = False
            verification_note = "Stored evidence content is missing or unsafe to access"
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
                scope_key=f"{record.resource_type}:{record.resource_id}",
                outcome=updated.status.value, reason=updated.verification_note,
            ))
        return updated
