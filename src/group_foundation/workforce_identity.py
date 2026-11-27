"""Workforce identity lifecycle use cases.

This service manages registered virtual workforce identity state. It is not an
authentication provider and does not provision credentials or deployed agents.
"""

from __future__ import annotations

from uuid import uuid4
from typing import Callable

from .errors import AccessDeniedError, InvalidRecordError, RecordNotFoundError
from .models import IdentityStatus, PrincipalIdentity
from .repository import AuditEvent, RegistryRepository


class IdentityLifecycleService:
    """Owner-controlled workforce identity lifecycle; not an authentication provider."""

    _TRANSITIONS = {
        IdentityStatus.PLANNED: {IdentityStatus.PROVISIONED, IdentityStatus.REVOKED},
        IdentityStatus.PROVISIONED: {IdentityStatus.ACTIVE, IdentityStatus.SUSPENDED, IdentityStatus.REVOKED},
        IdentityStatus.ACTIVE: {IdentityStatus.SUSPENDED, IdentityStatus.REVOKED},
        IdentityStatus.SUSPENDED: {IdentityStatus.ACTIVE, IdentityStatus.REVOKED},
        IdentityStatus.REVOKED: set(),
    }

    def __init__(
        self, repository: RegistryRepository, owner_id: str = "OWNER",
        evidence_integrity_verifier: Callable[[str], bool] | None = None,
    ) -> None:
        self.repository = repository
        self.owner_id = owner_id
        self.evidence_integrity_verifier = evidence_integrity_verifier

    def transition(self, identity_id: str, *, target: IdentityStatus | str,
                   actor_id: str, reason: str = "") -> PrincipalIdentity:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Identity lifecycle changes require explicit Owner authority")
        identity = self.repository.identities.get(identity_id)
        if identity is None:
            raise RecordNotFoundError(f"Identity not found: {identity_id}")
        target = IdentityStatus(target)
        if target not in self._TRANSITIONS[IdentityStatus(identity.status)]:
            raise InvalidRecordError(
                f"Invalid identity transition: {IdentityStatus(identity.status).value} -> {target.value}"
            )
        if target in {IdentityStatus.SUSPENDED, IdentityStatus.REVOKED} and not reason.strip():
            raise InvalidRecordError("A reason is required to suspend or revoke an identity")
        from dataclasses import replace
        updated = replace(identity, status=target)
        with self.repository.transaction():
            self.repository.update_identity(updated)
            if target in {IdentityStatus.SUSPENDED, IdentityStatus.REVOKED}:
                for grant in tuple(self.repository.grants.values()):
                    if grant.subject_id == identity.employee_id and grant.active:
                        self.repository.revoke_grant(grant.grant_id)
                        self.repository.append_audit(AuditEvent(
                            event_id=f"audit:identity:{identity_id}:{target.value}:grant:{grant.grant_id}",
                            actor_id=actor_id, action="access.revoke.identity_lifecycle",
                            resource_type="permission_grant", resource_id=grant.grant_id,
                            scope_key=f"business:{grant.business_id}", outcome="completed",
                            reason=f"Identity {target.value}: {reason}",
                        ))
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:identity:{identity_id}:{target.value}:{uuid4().hex}",
                actor_id=actor_id, action="identity.lifecycle.transition",
                resource_type="principal_identity", resource_id=identity_id,
                scope_key=f"employee:{identity.employee_id}", outcome=target.value,
                reason=reason,
            ))
        return updated
