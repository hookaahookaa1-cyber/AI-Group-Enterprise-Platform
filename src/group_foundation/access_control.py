"""Deny-by-default authorization, permission and approval controls."""

from __future__ import annotations

from uuid import uuid4
from datetime import datetime, timezone
from typing import Callable

from .errors import AccessDeniedError, AuditAppendNotConfirmedError, DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import (Assignment, AssignmentStatus, Business, Company, Department, Employee, Group, JobRole, LegalEntity, PrincipalIdentity, IdentityStatus, ReportingRelationship, RolePermissionGrant, PermissionDefinition, PermissionStatus, ApprovalAuthorityRule, AuthorityRuleStatus, ApprovalRequestStatus, EvidenceStatus)
from .repository import ApprovalRecord, ApprovalRequest, AuditEvent, PermissionGrant, RegistryRepository
from .workforce_identity import IdentityLifecycleService
from .registry_service import RegistryService
from .approval_workflow import ApprovalWorkflowMixin
from .permission_governance import PermissionGovernanceMixin
from .scoped_access import ScopedAccessMixin
from .permission_ids import is_valid_permission_id

OWNER_RESERVED_ACTIONS = frozenset({
    "finance.commit", "legal.execute", "contract.bind",
    "subscription.activate", "strategy.restructure", "production.launch", "company.registry.create",
    "company.factory.post_preflight_decide",
})


class AccessController(ScopedAccessMixin, PermissionGovernanceMixin, ApprovalWorkflowMixin):
    """Deny-by-default business authorization with explicit Owner controls."""

    def __init__(
        self, repository: RegistryRepository, owner_id: str = "OWNER",
        evidence_integrity_verifier: Callable[[str], bool] | None = None,
    ) -> None:
        self.repository = repository
        self.owner_id = owner_id
        self.evidence_integrity_verifier = evidence_integrity_verifier

    @staticmethod
    def scope_key(business_id: str) -> str:
        return f"business:{business_id}"

    @staticmethod
    def _assignment_covers_business(assignment: Assignment, business: Business) -> bool:
        active_statuses = {
            AssignmentStatus.ASSIGNED, AssignmentStatus.ACCEPTED,
            AssignmentStatus.IN_PROGRESS, AssignmentStatus.PENDING_REVIEW,
            AssignmentStatus.PENDING_APPROVAL,
        }
        if AssignmentStatus(assignment.status) not in active_statuses:
            return False
        scope = assignment.scope
        if scope.group_id != business.group_id:
            return False
        if scope.company_id is not None and scope.company_id != business.company_id:
            return False
        if scope.business_id is not None and scope.business_id != business.business_id:
            return False
        return True

    def _has_active_assignment(self, employee_id: str, business: Business) -> bool:
        for assignment in self.repository.list_assignments(employee_id=employee_id):
            if assignment.employee_id != employee_id:
                continue
            role = self.repository.get_role(assignment.role_id)
            if role is None:
                continue
            if role.department_id is not None and self.repository.get_department(role.department_id) is None:
                continue
            if self._assignment_covers_business(assignment, business):
                return True
        return False

    def _role_mapping_covers_business(self, mapping: RolePermissionGrant, business: Business) -> bool:
        scope = mapping.scope
        return (
            scope.group_id == business.group_id
            and (scope.company_id is None or scope.company_id == business.company_id)
            and (scope.business_id is None or scope.business_id == business.business_id)
        )

    @staticmethod
    def _assignment_scope_covers_scope(assignment: Assignment, requested: Scope) -> bool:
        if AssignmentStatus(assignment.status) not in {
            AssignmentStatus.ASSIGNED, AssignmentStatus.ACCEPTED,
            AssignmentStatus.IN_PROGRESS, AssignmentStatus.PENDING_REVIEW,
            AssignmentStatus.PENDING_APPROVAL,
        }:
            return False
        assigned = assignment.scope
        if assigned.group_id != requested.group_id:
            return False
        if assigned.company_id is not None and assigned.company_id != requested.company_id:
            return False
        if assigned.business_id is not None and assigned.business_id != requested.business_id:
            return False
        return True

    def _has_role_permission(self, employee_id: str, permission: str, business: Business) -> bool:
        assigned_roles = {
            assignment.role_id for assignment in self.repository.list_assignments(employee_id=employee_id)
            if self._assignment_covers_business(assignment, business)
            and self.repository.get_role(assignment.role_id) is not None
        }
        return any(
            mapping.active and mapping.role_id in assigned_roles
            and mapping.permission == permission
            and self._role_mapping_covers_business(mapping, business)
            for mapping in self.repository.list_role_permissions()
        )

    def grant_business_access(self, grant: PermissionGrant) -> None:
        if not is_valid_permission_id(grant.permission):
            raise InvalidRecordError("Permission identifier is invalid")
        if not grant.subject_id or not grant.business_id or not grant.approved_by:
            raise InvalidRecordError("Grant subject, business scope and approver are required")
        definition = self.repository.get_permission_definition(grant.permission)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE:
            raise AccessDeniedError("Individual grants require an active permission catalogue entry")
        business = self.repository.get_business(grant.business_id)
        if business is None:
            raise RecordNotFoundError(f"Business not found: {grant.business_id}")
        if self.repository.get_employee(grant.subject_id) is None:
            raise RecordNotFoundError(f"Employee not found: {grant.subject_id}")
        subject_identities = self.repository.list_identities(employee_id=grant.subject_id)
        subject_identity = subject_identities[0] if subject_identities else None
        if subject_identity is not None and IdentityStatus(subject_identity.status) != IdentityStatus.ACTIVE:
            raise AccessDeniedError("Only Active workforce identities may receive access grants")
        if not self._has_active_assignment(grant.subject_id, business):
            raise AccessDeniedError(
                "Access grant exceeds the employee's active assignment scope"
            )
        if not self._has_role_permission(grant.subject_id, grant.permission, business):
            raise AccessDeniedError(
                "No Owner-approved role-permission mapping covers this permission and business"
            )
        if grant.approved_by != self.owner_id:
            raise AccessDeniedError("Business access grants require explicit Owner approval")
        with self.repository.transaction():
            self.repository.add_grant(grant)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:{grant.grant_id}", actor_id=grant.approved_by,
                action="access.grant", resource_type="permission_grant",
                resource_id=grant.grant_id, scope_key=self.scope_key(grant.business_id),
                outcome="approved",
            ))

    def revoke_business_access(self, grant_id: str, actor_id: str) -> None:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may revoke a business access grant")
        with self.repository.transaction():
            self.repository.revoke_grant(grant_id)
            grant = self.repository.get_permission_grant(grant_id)
            if grant is None:
                raise RecordNotFoundError(f"Permission grant not found: {grant_id}")
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:revoke:{grant_id}", actor_id=actor_id,
                action="access.revoke", resource_type="permission_grant",
                resource_id=grant_id, scope_key=self.scope_key(grant.business_id),
                outcome="completed",
            ))

    def require(
        self, actor_id: str, permission: str, business_id: str, *, allow_staged: bool = False,
    ) -> None:
        if not is_valid_permission_id(permission):
            raise InvalidRecordError("Permission identifier is invalid")
        if self.repository.get_business(business_id) is None:
            self._append_denial_audit(AuditEvent(
                event_id=f"authz-denied:business-not-found:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=f"business:{business_id}",
                outcome="denied", reason="Target business does not exist",
            ))
            raise RecordNotFoundError(f"Business not found: {business_id}")
        definition = self.repository.get_permission_definition(permission)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE:
            self._append_denial_audit(AuditEvent(
                event_id=f"authz-denied:permission-catalogue:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied",
                reason="Permission is missing from or inactive in the permission catalogue",
            ))
            raise AccessDeniedError("Permission is missing from the active permission catalogue")
        if self.repository.get_employee(actor_id) is None:
            self._append_denial_audit(AuditEvent(
                event_id=f"authz-denied:unknown-employee:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied", reason="Actor is not a registered employee",
            ))
            raise AccessDeniedError("Access denied: actor is not a registered employee")
        if not self._has_active_assignment(actor_id, self.repository.get_business(business_id)):
            self._append_denial_audit(AuditEvent(
                event_id=f"authz-denied:assignment:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied", reason="No active role assignment covers this business scope",
            ))
            raise AccessDeniedError("Access denied: no active assignment for this business scope")

        if not self._has_role_permission(actor_id, permission, self.repository.get_business(business_id)):
            self._append_denial_audit(AuditEvent(
                event_id=f"authz-denied:role-permission:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied", reason="No active Owner-approved role-permission mapping covers this action",
            ))
            raise AccessDeniedError("Access denied: assigned role is not authorized for this permission")

        actor_identities = self.repository.list_identities(employee_id=actor_id)
        actor_identity = actor_identities[0] if actor_identities else None
        if actor_identity is not None and IdentityStatus(actor_identity.status) != IdentityStatus.ACTIVE:
            identity_status = IdentityStatus(actor_identity.status)
            self._append_denial_audit(AuditEvent(
                event_id=f"identity-denied:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied", reason=f"Identity status is {identity_status.value}",
            ))
            raise AccessDeniedError(
                f"Workforce identity must be Active to access business resources (current: {identity_status.value})"
            )

        grant = next((
            item for item in self.repository.list_permission_grants(
                subject_id=actor_id, permission=permission, business_id=business_id,
            ) if item.active
        ), None)
        if grant is None:
            self._append_denial_audit(AuditEvent(
                event_id=f"authz-denied:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied", reason="No active permission grant",
            ))
            raise AccessDeniedError("Access denied: no active grant for this business scope")

        if definition.owner_reserved:
            approved = any(
                item.action == permission and item.scope_key == self.scope_key(business_id)
                and item.approver_id == self.owner_id and item.approved
                for item in self.repository.list_approvals(scope_key=self.scope_key(business_id))
            )
            if not approved:
                self._append_denial_audit(AuditEvent(
                    event_id=f"owner-approval-denied:{uuid4().hex}",
                    actor_id=actor_id, action=permission, resource_type="business",
                    resource_id=business_id, scope_key=self.scope_key(business_id),
                    outcome="denied", reason="Explicit Owner approval is missing",
                ))
                raise AccessDeniedError("Owner-reserved action requires explicit Owner approval")

        event = AuditEvent(
            event_id=f"authz-allowed:{uuid4().hex}",
            actor_id=actor_id, action=permission, resource_type="business",
            resource_id=business_id, scope_key=self.scope_key(business_id), outcome="allowed",
        )
        confirmed, _failure_type = self._append_authorization_audit(event, allow_staged=allow_staged)
        if not confirmed:
            raise AuditAppendNotConfirmedError(
                "Authorization audit append was not confirmed"
            )
