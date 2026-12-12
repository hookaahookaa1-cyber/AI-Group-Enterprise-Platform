"""Workforce identity lifecycle use cases.

This service manages registered virtual workforce identity state. It is not an
authentication provider and does not provision credentials or deployed agents.
"""

from __future__ import annotations

from uuid import uuid4
from typing import Callable

from .errors import AccessDeniedError, InvalidRecordError, RecordNotFoundError
from .models import (AssignmentStatus, IdentityStatus, PrincipalIdentity, Scope)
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
        identity_getter = getattr(self.repository, "get_identity", None)
        identity = (
            identity_getter(identity_id) if callable(identity_getter)
            else self.repository.identities.get(identity_id)
        )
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
                for grant in (
                    self.repository.list_permission_grants(subject_id=identity.employee_id)
                    if callable(getattr(self.repository, "list_permission_grants", None))
                    else tuple(
                        item for item in self.repository.grants.values()
                        if item.subject_id == identity.employee_id
                    )
                ):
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


class FoundationActiveWorkforceAssignmentVerifier:
    """Read-only active identity and role-assignment verifier over the Foundation registry.

    This adapter is suitable for composition with workforce matching and role-queue
    membership ports. It never provisions identities, assignments or permissions.
    """

    ACTIVE_ASSIGNMENT_STATUSES = frozenset({
        AssignmentStatus.ASSIGNED,
        AssignmentStatus.ACCEPTED,
        AssignmentStatus.IN_PROGRESS,
        AssignmentStatus.PENDING_REVIEW,
        AssignmentStatus.PENDING_APPROVAL,
    })

    def __init__(self, repository) -> None:
        read_port_methods = (
            "get_employee", "get_identity", "list_identities", "get_group",
            "get_company", "get_business", "list_assignments", "get_role",
        )
        legacy_collections = (
            "employees", "identities", "assignments", "roles", "groups",
            "companies", "businesses",
        )
        has_read_port = repository is not None and all(
            callable(getattr(repository, name, None)) for name in read_port_methods
        )
        has_legacy_collections = repository is not None and all(
            hasattr(repository, name) for name in legacy_collections
        )
        if not has_read_port and not has_legacy_collections:
            raise TypeError("A Foundation RegistryRepository with workforce read access is required")
        self.repository = repository

    @staticmethod
    def _get(repository, singular: str, plural: str, record_id: str):
        getter = getattr(repository, f"get_{singular}", None)
        if callable(getter):
            return getter(record_id)
        collection = getattr(repository, plural, None)
        return collection.get(record_id) if collection is not None else None

    @staticmethod
    def _identities(repository, employee_id: str):
        listing = getattr(repository, "list_identities", None)
        if callable(listing):
            return listing(employee_id=employee_id)
        return tuple(
            item for item in repository.identities.values()
            if item.employee_id == employee_id
        )

    @staticmethod
    def _assignments(repository, employee_id: str):
        listing = getattr(repository, "list_assignments", None)
        if callable(listing):
            return listing(employee_id=employee_id)
        return tuple(
            item for item in repository.assignments.values()
            if item.employee_id == employee_id
        )

    @staticmethod
    def _assignment_covers(assignment_scope: Scope, requested_scope: Scope) -> bool:
        if assignment_scope.group_id != requested_scope.group_id:
            return False
        if assignment_scope.company_id is not None and assignment_scope.company_id != requested_scope.company_id:
            return False
        if assignment_scope.business_id is not None and assignment_scope.business_id != requested_scope.business_id:
            return False
        return True

    def has_active_assignment(
        self, employee_id: str, *, scope: Scope, allowed_role_ids: tuple[str, ...],
    ) -> bool:
        if not isinstance(employee_id, str) or not employee_id.strip():
            return False
        if not isinstance(scope, Scope) or not scope.group_id.strip() or not scope.business_id:
            return False
        if not isinstance(allowed_role_ids, tuple) or not allowed_role_ids:
            return False
        if any(not isinstance(role_id, str) or not role_id.strip() for role_id in allowed_role_ids):
            return False
        repository = self.repository
        if self._get(repository, "employee", "employees", employee_id) is None or self._get(repository, "group", "groups", scope.group_id) is None:
            return False
        if scope.company_id is not None:
            company = self._get(repository, "company", "companies", scope.company_id)
            if company is None or company.group_id != scope.group_id:
                return False
        business = self._get(repository, "business", "businesses", scope.business_id)
        if business is None or business.group_id != scope.group_id:
            return False
        if scope.company_id is not None and business.company_id != scope.company_id:
            return False
        identities = self._identities(repository, employee_id)
        if len(identities) != 1 or IdentityStatus(identities[0].status) != IdentityStatus.ACTIVE:
            return False
        for assignment in self._assignments(repository, employee_id):
            if assignment.employee_id != employee_id:
                continue
            if AssignmentStatus(assignment.status) not in self.ACTIVE_ASSIGNMENT_STATUSES:
                continue
            if assignment.role_id not in allowed_role_ids or self._get(repository, "role", "roles", assignment.role_id) is None:
                continue
            if self._assignment_covers(assignment.scope, scope):
                return True
        return False
