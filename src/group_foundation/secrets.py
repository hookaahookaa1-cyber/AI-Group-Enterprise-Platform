"""Provider-neutral secret storage, JIT access and auditable version lifecycle.

The included adapter and policy are in-memory references for tests/development.
They are not a production secret manager and do not persist across process restart.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from typing import Protocol, runtime_checkable
from uuid import uuid4

from .errors import AccessDeniedError, InvalidRecordError, RecordNotFoundError


_logger = logging.getLogger(__name__)


class SecretVersionState(StrEnum):
    STAGED = "staged"
    ACTIVE = "active"
    INACTIVE = "inactive"
    RETIRED = "retired"


@dataclass(frozen=True, slots=True)
class SecretReference:
    """Non-secret locator safe to place in task configuration and audit metadata."""

    secret_id: str
    scope_key: str

    def __post_init__(self):
        if not isinstance(self.secret_id, str) or not self.secret_id.strip() or len(self.secret_id) > 256:
            raise InvalidRecordError("secret_id is required and must be <=256 characters")
        if not isinstance(self.scope_key, str) or not self.scope_key.strip() or len(self.scope_key) > 512:
            raise InvalidRecordError("secret scope is required and must be <=512 characters")
        if any(ord(char) < 32 or ord(char) == 127 for char in self.secret_id + self.scope_key):
            raise InvalidRecordError("secret reference contains control characters")


@dataclass(frozen=True, slots=True)
class SecretVersionMetadata:
    secret_id: str
    scope_key: str
    version_id: str
    state: SecretVersionState
    created_at: str


class SecretMaterial:
    """JIT secret bytes with deliberately redacted string and repr output."""

    __slots__ = ("secret_id", "scope_key", "version_id", "_value", "created_at")

    def __init__(self, reference: SecretReference, version_id: str, value: bytes, created_at: str):
        self.secret_id = reference.secret_id
        self.scope_key = reference.scope_key
        self.version_id = version_id
        self._value = bytes(value)
        self.created_at = created_at

    @property
    def value(self) -> bytes:
        return self._value

    def __repr__(self) -> str:
        return (
            f"SecretMaterial(secret_id={self.secret_id!r}, scope_key={self.scope_key!r}, "
            f"version_id={self.version_id!r}, value=<redacted>)"
        )

    __str__ = __repr__


@dataclass(frozen=True, slots=True)
class SecretAccessContext:
    principal_id: str
    scope_key: str

    def __post_init__(self):
        if not isinstance(self.principal_id, str) or not self.principal_id.strip():
            raise InvalidRecordError("trusted principal_id is required")
        if not isinstance(self.scope_key, str) or not self.scope_key.strip():
            raise InvalidRecordError("trusted secret access scope is required")


@dataclass(frozen=True, slots=True)
class SecretAccessAuditEvent:
    actor_id: str
    secret_id: str
    scope_key: str
    action: str
    outcome: str
    version_id: str | None
    occurred_at: str


@runtime_checkable
class SecretStorePort(Protocol):
    """Low-level provider port. Authorization is enforced by SecretAccessService."""

    def put_version(self, reference: SecretReference, value: bytes) -> SecretVersionMetadata: ...
    def activate_version(self, reference: SecretReference, version_id: str) -> SecretVersionMetadata: ...
    def get_active(self, reference: SecretReference) -> SecretMaterial: ...
    def list_versions(self, reference: SecretReference) -> tuple[SecretVersionMetadata, ...]: ...
    def retire_version(self, reference: SecretReference, version_id: str) -> SecretVersionMetadata: ...


@runtime_checkable
class SecretAccessPolicyPort(Protocol):
    """Explicit principal + resource-scope authorization; no default allow."""

    def authorize(
        self, context: SecretAccessContext, reference: SecretReference, action: str,
    ) -> bool: ...


@runtime_checkable
class SecretAuditPort(Protocol):
    def record(self, event: SecretAccessAuditEvent) -> None: ...


class InMemorySecretStore:
    """Ephemeral versioned reference adapter; never use as a production vault."""

    def __init__(self) -> None:
        self._versions: dict[tuple[str, str], dict[str, tuple[bytes, SecretVersionMetadata]]] = {}
        self._active: dict[tuple[str, str], str] = {}

    @staticmethod
    def _key(reference: SecretReference) -> tuple[str, str]:
        if not isinstance(reference, SecretReference):
            raise TypeError("reference must be a SecretReference")
        return reference.scope_key, reference.secret_id

    def put_version(self, reference: SecretReference, value: bytes) -> SecretVersionMetadata:
        key = self._key(reference)
        if not isinstance(value, bytes) or not value:
            raise InvalidRecordError("secret value must be non-empty bytes")
        version_id = str(uuid4())
        metadata = SecretVersionMetadata(
            reference.secret_id, reference.scope_key, version_id,
            SecretVersionState.STAGED, datetime.now(timezone.utc).isoformat(),
        )
        self._versions.setdefault(key, {})[version_id] = (bytes(value), metadata)
        return metadata

    def activate_version(self, reference: SecretReference, version_id: str) -> SecretVersionMetadata:
        key = self._key(reference)
        versions = self._versions.get(key, {})
        item = versions.get(version_id)
        if item is None:
            raise RecordNotFoundError("Secret version not found in the requested scope")
        if item[1].state == SecretVersionState.RETIRED:
            raise InvalidRecordError("A retired secret version cannot be activated")
        old_id = self._active.get(key)
        if old_id is not None and old_id in versions:
            old_value, old_meta = versions[old_id]
            versions[old_id] = (old_value, SecretVersionMetadata(
                old_meta.secret_id, old_meta.scope_key, old_meta.version_id,
                SecretVersionState.INACTIVE, old_meta.created_at,
            ))
        value, metadata = item
        active = SecretVersionMetadata(
            metadata.secret_id, metadata.scope_key, metadata.version_id,
            SecretVersionState.ACTIVE, metadata.created_at,
        )
        versions[version_id] = (value, active)
        self._active[key] = version_id
        return active

    def get_active(self, reference: SecretReference) -> SecretMaterial:
        key = self._key(reference)
        version_id = self._active.get(key)
        if version_id is None:
            raise RecordNotFoundError("No active secret version exists in the requested scope")
        value, metadata = self._versions[key][version_id]
        return SecretMaterial(reference, version_id, value, metadata.created_at)

    def list_versions(self, reference: SecretReference) -> tuple[SecretVersionMetadata, ...]:
        versions = self._versions.get(self._key(reference), {})
        return tuple(sorted(
            (metadata for _, metadata in versions.values()),
            key=lambda item: (item.created_at, item.version_id),
        ))

    def retire_version(self, reference: SecretReference, version_id: str) -> SecretVersionMetadata:
        key = self._key(reference)
        versions = self._versions.get(key, {})
        item = versions.get(version_id)
        if item is None:
            raise RecordNotFoundError("Secret version not found in the requested scope")
        if self._active.get(key) == version_id:
            raise InvalidRecordError("The active secret version must be rotated before retirement")
        value, metadata = item
        retired = SecretVersionMetadata(
            metadata.secret_id, metadata.scope_key, metadata.version_id,
            SecretVersionState.RETIRED, metadata.created_at,
        )
        versions[version_id] = (value, retired)
        return retired


class InMemorySecretAccessPolicy:
    """Test policy with explicit grants; an unlisted action is denied."""

    def __init__(self) -> None:
        self._grants: set[tuple[str, str, str, str]] = set()

    def grant(self, principal_id: str, reference: SecretReference, *actions: str) -> None:
        if not actions or any(action not in {"secret.read", "secret.write", "secret.activate", "secret.retire"} for action in actions):
            raise InvalidRecordError("explicit supported secret actions are required")
        for action in actions:
            self._grants.add((principal_id, reference.scope_key, reference.secret_id, action))

    def authorize(self, context: SecretAccessContext, reference: SecretReference, action: str) -> bool:
        if context.scope_key != reference.scope_key:
            return False
        return (context.principal_id, reference.scope_key, reference.secret_id, action) in self._grants


class InMemorySecretAuditStore:
    """Test-only audit sink containing metadata only, never secret bytes."""

    def __init__(self) -> None:
        self.events: list[SecretAccessAuditEvent] = []

    def record(self, event: SecretAccessAuditEvent) -> None:
        self.events.append(event)


class SecretAccessService:
    """Policy-checked, audited JIT access facade around a secret provider."""

    def __init__(
        self, store: SecretStorePort, policy: SecretAccessPolicyPort, audit: SecretAuditPort,
    ) -> None:
        if store is None or policy is None or audit is None:
            raise ValueError("secret store, explicit access policy and audit sink are required")
        self.store = store
        self.policy = policy
        self.audit = audit

    def _record_denial(self, context: SecretAccessContext, reference: SecretReference, action: str) -> None:
        event = SecretAccessAuditEvent(
            context.principal_id, reference.secret_id, reference.scope_key,
            action, "denied", None, datetime.now(timezone.utc).isoformat(),
        )
        try:
            self.audit.record(event)
        except Exception as exc:
            # Preserve the authorization decision. This payload-free diagnostic
            # is best-effort only; it is not a durable exception channel or alert.
            try:
                _logger.error(
                    "Secret authorization denial audit append failed; denial remains in force",
                    extra={
                        "failure_code": "secret_denial_audit_append_failed",
                        "failure_type": type(exc).__name__,
                    },
                )
            except Exception:
                # A failing logging handler must not replace the primary denial.
                pass

    def _authorize(self, context: SecretAccessContext, reference: SecretReference, action: str) -> None:
        if context.scope_key != reference.scope_key or not self.policy.authorize(context, reference, action):
            self._record_denial(context, reference, action)
            raise AccessDeniedError("Secret access is not authorized for this principal and scope")

    def _record(self, context: SecretAccessContext, reference: SecretReference,
                action: str, outcome: str, version_id: str | None) -> None:
        self.audit.record(SecretAccessAuditEvent(
            context.principal_id, reference.secret_id, reference.scope_key,
            action, outcome, version_id, datetime.now(timezone.utc).isoformat(),
        ))

    def put_version(
        self, context: SecretAccessContext, reference: SecretReference, value: bytes,
    ) -> SecretVersionMetadata:
        self._authorize(context, reference, "secret.write")
        metadata = self.store.put_version(reference, value)
        self._record(context, reference, "secret.write", "staged", metadata.version_id)
        return metadata

    def activate_version(
        self, context: SecretAccessContext, reference: SecretReference, version_id: str,
    ) -> SecretVersionMetadata:
        self._authorize(context, reference, "secret.activate")
        metadata = self.store.activate_version(reference, version_id)
        self._record(context, reference, "secret.activate", "active", version_id)
        return metadata

    def retrieve_jit(
        self, context: SecretAccessContext, reference: SecretReference,
    ) -> SecretMaterial:
        """Fetch active bytes on demand; this service intentionally has no cache."""
        self._authorize(context, reference, "secret.read")
        try:
            material = self.store.get_active(reference)
        except RecordNotFoundError:
            self._record(context, reference, "secret.read", "not_found", None)
            raise
        self._record(context, reference, "secret.read", "allowed", material.version_id)
        return material

    def list_versions(
        self, context: SecretAccessContext, reference: SecretReference,
    ) -> tuple[SecretVersionMetadata, ...]:
        self._authorize(context, reference, "secret.read")
        versions = self.store.list_versions(reference)
        self._record(context, reference, "secret.list_versions", "allowed", None)
        return versions

    def retire_version(
        self, context: SecretAccessContext, reference: SecretReference, version_id: str,
    ) -> SecretVersionMetadata:
        self._authorize(context, reference, "secret.retire")
        metadata = self.store.retire_version(reference, version_id)
        self._record(context, reference, "secret.retire", "retired", version_id)
        return metadata
