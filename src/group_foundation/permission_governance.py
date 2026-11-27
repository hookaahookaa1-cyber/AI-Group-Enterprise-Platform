"""Deny-by-default authorization, permission and approval controls."""

from __future__ import annotations

from uuid import uuid4
from datetime import datetime, timezone
from typing import Callable

from .errors import AccessDeniedError, DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import (Assignment, AssignmentStatus, Business, Company, Department, Employee, Group, JobRole, LegalEntity, PrincipalIdentity, IdentityStatus, ReportingRelationship, RolePermissionGrant, PermissionDefinition, PermissionStatus, ApprovalAuthorityRule, AuthorityRuleStatus, ApprovalRequestStatus, EvidenceStatus)
from .repository import ApprovalRecord, ApprovalRequest, AuditEvent, PermissionGrant, RegistryRepository
from .workforce_identity import IdentityLifecycleService
from .registry_service import RegistryService
from .approval_workflow import ApprovalWorkflowMixin

OWNER_RESERVED_ACTIONS = frozenset({
    "finance.commit", "legal.execute", "contract.bind",
    "subscription.activate", "strategy.restructure", "production.launch",
})


class AccessController(ApprovalWorkflowMixin):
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
        for assignment in self.repository.assignments.values():
            if assignment.employee_id != employee_id:
                continue
            role = self.repository.roles.get(assignment.role_id)
            if role is None:
                continue
            if role.department_id is not None and role.department_id not in self.repository.departments:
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

    def create_authority_rule(
        self, *, rule_id: str, action: str, scope_key: str,
        approver_type: str, independent_review_required: bool, actor_id: str,
    ) -> ApprovalAuthorityRule:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may register approval authority rules")
        if not rule_id.strip() or not action.strip() or not scope_key.strip():
            raise InvalidRecordError("Rule ID, action and scope are required")
        if approver_type != "OWNER_ONLY":
            raise InvalidRecordError("Only OWNER_ONLY authority is supported until delegated authority is explicitly approved")
        definition = self.repository.permission_catalog.get(action)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE or not definition.owner_reserved:
            raise InvalidRecordError("Authority rules require an active Owner-reserved catalogue permission")
        if not scope_key.startswith("business:") or scope_key.removeprefix("business:") not in self.repository.businesses:
            raise RecordNotFoundError("Authority rule must reference an existing business scope")
        rule = ApprovalAuthorityRule(
            rule_id, action, scope_key, approver_type, bool(independent_review_required),
            AuthorityRuleStatus.DRAFT, actor_id,
        )
        with self.repository.transaction():
            self.repository.add_authority_rule(rule)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:authority-rule:create:{rule_id}", actor_id=actor_id,
                action="authority_rule.create", resource_type="approval_authority_rule",
                resource_id=rule_id, scope_key=scope_key, outcome="draft",
            ))
        return rule

    def transition_authority_rule(
        self, rule_id: str, *, target: AuthorityRuleStatus | str,
        actor_id: str, reason: str = "",
    ) -> ApprovalAuthorityRule:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may activate or retire approval authority rules")
        current = self.repository.authority_rules.get(rule_id)
        if current is None:
            raise RecordNotFoundError(f"Authority rule not found: {rule_id}")
        target = AuthorityRuleStatus(target)
        allowed = {
            AuthorityRuleStatus.DRAFT: {AuthorityRuleStatus.ACTIVE, AuthorityRuleStatus.RETIRED},
            AuthorityRuleStatus.ACTIVE: {AuthorityRuleStatus.RETIRED},
            AuthorityRuleStatus.RETIRED: set(),
        }
        if target not in allowed[AuthorityRuleStatus(current.status)]:
            raise InvalidRecordError("Invalid approval authority rule lifecycle transition")
        if target == AuthorityRuleStatus.RETIRED and not reason.strip():
            raise InvalidRecordError("Retiring an authority rule requires a reason")
        from dataclasses import replace
        updated = replace(current, status=target, approved_by=actor_id)
        with self.repository.transaction():
            self.repository.update_authority_rule(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:authority-rule:{rule_id}:{target.value}:{uuid4().hex}",
                actor_id=actor_id, action="authority_rule.transition",
                resource_type="approval_authority_rule", resource_id=rule_id,
                scope_key=current.scope_key, outcome=target.value, reason=reason,
            ))
        return updated

    def create_permission_definition(
        self, *, permission_id: str, description: str,
        owner_reserved: bool, actor_id: str,
    ) -> PermissionDefinition:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may register permission catalogue entries")
        if not permission_id.strip() or not description.strip():
            raise InvalidRecordError("Permission identifier and description are required")
        definition = PermissionDefinition(
            permission_id, description, bool(owner_reserved),
            PermissionStatus.DRAFT, actor_id,
        )
        with self.repository.transaction():
            self.repository.add_permission_definition(definition)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:permission-catalog:create:{permission_id}",
                actor_id=actor_id, action="permission_catalog.create",
                resource_type="permission_definition", resource_id=permission_id,
                scope_key="governance:permission_catalog", outcome="draft",
            ))
        return definition

    def transition_permission_definition(
        self, permission_id: str, *, target: PermissionStatus | str,
        actor_id: str, reason: str = "",
    ) -> PermissionDefinition:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may activate or retire permissions")
        current = self.repository.permission_catalog.get(permission_id)
        if current is None:
            raise RecordNotFoundError(f"Permission not found: {permission_id}")
        target = PermissionStatus(target)
        allowed = {
            PermissionStatus.DRAFT: {PermissionStatus.ACTIVE, PermissionStatus.RETIRED},
            PermissionStatus.ACTIVE: {PermissionStatus.RETIRED},
            PermissionStatus.RETIRED: set(),
        }
        if target not in allowed[PermissionStatus(current.status)]:
            raise InvalidRecordError(
                f"Invalid permission transition: {PermissionStatus(current.status).value} -> {target.value}"
            )
        if target == PermissionStatus.RETIRED and not reason.strip():
            raise InvalidRecordError("A retirement reason is required")
        from dataclasses import replace
        updated = replace(current, status=target, approved_by=actor_id)
        with self.repository.transaction():
            self.repository.update_permission_definition(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:permission-catalog:{permission_id}:{target.value}:{uuid4().hex}",
                actor_id=actor_id, action="permission_catalog.transition",
                resource_type="permission_definition", resource_id=permission_id,
                scope_key="governance:permission_catalog", outcome=target.value,
                reason=reason,
            ))
        return updated

    def grant_role_permission(self, mapping: RolePermissionGrant) -> None:
        if mapping.approved_by != self.owner_id:
            raise AccessDeniedError("Role-permission mappings require explicit Owner approval")
        if not mapping.permission.strip():
            raise InvalidRecordError("A permission identifier is required")
        definition = self.repository.permission_catalog.get(mapping.permission)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE:
            raise AccessDeniedError("Role mappings require an active permission catalogue entry")
        if mapping.role_id not in self.repository.roles:
            raise RecordNotFoundError(f"Role not found: {mapping.role_id}")
        if not any(
            assignment.role_id == mapping.role_id
            and self._assignment_scope_covers_scope(assignment, mapping.scope)
            for assignment in self.repository.assignments.values()
        ):
            raise AccessDeniedError(
                "Role permission scope must be covered by an active assignment for that role"
            )
        if mapping.scope.group_id not in self.repository.groups:
            raise RecordNotFoundError(f"Group not found: {mapping.scope.group_id}")
        if mapping.scope.company_id is not None:
            company = self.repository.companies.get(mapping.scope.company_id)
            if company is None:
                raise RecordNotFoundError(f"Company not found: {mapping.scope.company_id}")
            if company.group_id != mapping.scope.group_id:
                raise InvalidRecordError("Role permission company must belong to its group")
        if mapping.scope.business_id is not None:
            business = self.repository.businesses.get(mapping.scope.business_id)
            if business is None:
                raise RecordNotFoundError(f"Business not found: {mapping.scope.business_id}")
            if business.group_id != mapping.scope.group_id:
                raise InvalidRecordError("Role permission business must belong to its group")
            if mapping.scope.company_id and business.company_id != mapping.scope.company_id:
                raise InvalidRecordError("Role permission business must belong to its company")
        with self.repository.transaction():
            self.repository.add_role_permission(mapping)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:role-permission:{mapping.mapping_id}",
                actor_id=mapping.approved_by, action="role_permission.grant",
                resource_type="role_permission", resource_id=mapping.mapping_id,
                scope_key=(f"business:{mapping.scope.business_id}" if mapping.scope.business_id
                           else f"company:{mapping.scope.company_id}" if mapping.scope.company_id
                           else f"group:{mapping.scope.group_id}"),
                outcome="approved",
            ))

    def revoke_role_permission(self, mapping_id: str, actor_id: str) -> None:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may revoke a role-permission mapping")
        with self.repository.transaction():
            self.repository.revoke_role_permission(mapping_id)
            mapping = self.repository.role_permissions[mapping_id]
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:role-permission-revoke:{mapping_id}",
                actor_id=actor_id, action="role_permission.revoke",
                resource_type="role_permission", resource_id=mapping_id,
                scope_key=f"group:{mapping.scope.group_id}", outcome="revoked",
            ))

    def _has_role_permission(self, employee_id: str, permission: str, business: Business) -> bool:
        assigned_roles = {
            assignment.role_id for assignment in self.repository.assignments.values()
            if assignment.employee_id == employee_id
            and self._assignment_covers_business(assignment, business)
            and assignment.role_id in self.repository.roles
        }
        return any(
            mapping.active and mapping.role_id in assigned_roles
            and mapping.permission == permission
            and self._role_mapping_covers_business(mapping, business)
            for mapping in self.repository.role_permissions.values()
        )

    def grant_business_access(self, grant: PermissionGrant) -> None:
        if not grant.subject_id or not grant.business_id or not grant.approved_by:
            raise InvalidRecordError("Grant subject, business scope and approver are required")
        definition = self.repository.permission_catalog.get(grant.permission)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE:
            raise AccessDeniedError("Individual grants require an active permission catalogue entry")
        business = self.repository.businesses.get(grant.business_id)
        if business is None:
            raise RecordNotFoundError(f"Business not found: {grant.business_id}")
        if grant.subject_id not in self.repository.employees:
            raise RecordNotFoundError(f"Employee not found: {grant.subject_id}")
        subject_identity = next(
            (item for item in self.repository.identities.values()
             if item.employee_id == grant.subject_id), None
        )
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
            grant = self.repository.grants[grant_id]
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:revoke:{grant_id}", actor_id=actor_id,
                action="access.revoke", resource_type="permission_grant",
                resource_id=grant_id, scope_key=self.scope_key(grant.business_id),
                outcome="completed",
            ))

    def require(self, actor_id: str, permission: str, business_id: str) -> None:
        if business_id not in self.repository.businesses:
            self.repository.append_audit(AuditEvent(
                event_id=f"authz-denied:business-not-found:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=f"business:{business_id}",
                outcome="denied", reason="Target business does not exist",
            ))
            raise RecordNotFoundError(f"Business not found: {business_id}")
        definition = self.repository.permission_catalog.get(permission)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE:
            self.repository.append_audit(AuditEvent(
                event_id=f"authz-denied:permission-catalogue:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied",
                reason="Permission is missing from or inactive in the permission catalogue",
            ))
            raise AccessDeniedError("Permission is missing from the active permission catalogue")
        if actor_id not in self.repository.employees:
            self.repository.append_audit(AuditEvent(
                event_id=f"authz-denied:unknown-employee:{actor_id}:{permission}:{business_id}:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied", reason="Actor is not a registered employee",
            ))
            raise AccessDeniedError("Access denied: actor is not a registered employee")
        if not self._has_active_assignment(actor_id, self.repository.businesses[business_id]):
            self.repository.append_audit(AuditEvent(
                event_id=f"authz-denied:assignment:{actor_id}:{permission}:{business_id}:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied", reason="No active role assignment covers this business scope",
            ))
            raise AccessDeniedError("Access denied: no active assignment for this business scope")

        if not self._has_role_permission(actor_id, permission, self.repository.businesses[business_id]):
            self.repository.append_audit(AuditEvent(
                event_id=f"authz-denied:role-permission:{actor_id}:{permission}:{business_id}:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied", reason="No active Owner-approved role-permission mapping covers this action",
            ))
            raise AccessDeniedError("Access denied: assigned role is not authorized for this permission")

        actor_identity = next(
            (item for item in self.repository.identities.values()
             if item.employee_id == actor_id), None
        )
        if actor_identity is not None and IdentityStatus(actor_identity.status) != IdentityStatus.ACTIVE:
            identity_status = IdentityStatus(actor_identity.status)
            self.repository.append_audit(AuditEvent(
                event_id=f"identity-denied:{actor_id}:{permission}:{business_id}:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied", reason=f"Identity status is {identity_status.value}",
            ))
            raise AccessDeniedError(
                f"Workforce identity must be Active to access business resources (current: {identity_status.value})"
            )

        grant = next((
            item for item in self.repository.grants.values()
            if item.subject_id == actor_id and item.permission == permission
            and item.business_id == business_id and item.active
        ), None)
        if grant is None:
            self.repository.append_audit(AuditEvent(
                event_id=f"authz-denied:{actor_id}:{permission}:{business_id}:{len(self.repository.audit_events)}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied", reason="No active permission grant",
            ))
            raise AccessDeniedError("Access denied: no active grant for this business scope")

        if definition.owner_reserved:
            approved = any(
                item.action == permission and item.scope_key == self.scope_key(business_id)
                and item.approver_id == self.owner_id and item.approved
                for item in self.repository.approvals.values()
            )
            if not approved:
                self.repository.append_audit(AuditEvent(
                    event_id=f"owner-approval-denied:{actor_id}:{permission}:{business_id}:{len(self.repository.audit_events)}",
                    actor_id=actor_id, action=permission, resource_type="business",
                    resource_id=business_id, scope_key=self.scope_key(business_id),
                    outcome="denied", reason="Explicit Owner approval is missing",
                ))
                raise AccessDeniedError("Owner-reserved action requires explicit Owner approval")

        self.repository.append_audit(AuditEvent(
            event_id=f"authz-allowed:{actor_id}:{permission}:{business_id}:{len(self.repository.audit_events)}",
            actor_id=actor_id, action=permission, resource_type="business",
            resource_id=business_id, scope_key=self.scope_key(business_id), outcome="allowed",
        ))class PermissionGovernanceMixin:
    def create_authority_rule(
        self, *, rule_id: str, action: str, scope_key: str,
        approver_type: str, independent_review_required: bool, actor_id: str,
    ) -> ApprovalAuthorityRule:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may register approval authority rules")
        if not rule_id.strip() or not action.strip() or not scope_key.strip():
            raise InvalidRecordError("Rule ID, action and scope are required")
        if approver_type != "OWNER_ONLY":
            raise InvalidRecordError("Only OWNER_ONLY authority is supported until delegated authority is explicitly approved")
        definition = self.repository.permission_catalog.get(action)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE or not definition.owner_reserved:
            raise InvalidRecordError("Authority rules require an active Owner-reserved catalogue permission")
        if not scope_key.startswith("business:") or scope_key.removeprefix("business:") not in self.repository.businesses:
            raise RecordNotFoundError("Authority rule must reference an existing business scope")
        rule = ApprovalAuthorityRule(
            rule_id, action, scope_key, approver_type, bool(independent_review_required),
            AuthorityRuleStatus.DRAFT, actor_id,
        )
        with self.repository.transaction():
            self.repository.add_authority_rule(rule)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:authority-rule:create:{rule_id}", actor_id=actor_id,
                action="authority_rule.create", resource_type="approval_authority_rule",
                resource_id=rule_id, scope_key=scope_key, outcome="draft",
            ))
        return rule

    def transition_authority_rule(
        self, rule_id: str, *, target: AuthorityRuleStatus | str,
        actor_id: str, reason: str = "",
    ) -> ApprovalAuthorityRule:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may activate or retire approval authority rules")
        current = self.repository.authority_rules.get(rule_id)
        if current is None:
            raise RecordNotFoundError(f"Authority rule not found: {rule_id}")
        target = AuthorityRuleStatus(target)
        allowed = {
            AuthorityRuleStatus.DRAFT: {AuthorityRuleStatus.ACTIVE, AuthorityRuleStatus.RETIRED},
            AuthorityRuleStatus.ACTIVE: {AuthorityRuleStatus.RETIRED},
            AuthorityRuleStatus.RETIRED: set(),
        }
        if target not in allowed[AuthorityRuleStatus(current.status)]:
            raise InvalidRecordError("Invalid approval authority rule lifecycle transition")
        if target == AuthorityRuleStatus.RETIRED and not reason.strip():
            raise InvalidRecordError("Retiring an authority rule requires a reason")
        from dataclasses import replace
        updated = replace(current, status=target, approved_by=actor_id)
        with self.repository.transaction():
            self.repository.update_authority_rule(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:authority-rule:{rule_id}:{target.value}:{uuid4().hex}",
                actor_id=actor_id, action="authority_rule.transition",
                resource_type="approval_authority_rule", resource_id=rule_id,
                scope_key=current.scope_key, outcome=target.value, reason=reason,
            ))
        return updated

    def create_permission_definition(
        self, *, permission_id: str, description: str,
        owner_reserved: bool, actor_id: str,
    ) -> PermissionDefinition:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may register permission catalogue entries")
        if not permission_id.strip() or not description.strip():
            raise InvalidRecordError("Permission identifier and description are required")
        definition = PermissionDefinition(
            permission_id, description, bool(owner_reserved),
            PermissionStatus.DRAFT, actor_id,
        )
        with self.repository.transaction():
            self.repository.add_permission_definition(definition)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:permission-catalog:create:{permission_id}",
                actor_id=actor_id, action="permission_catalog.create",
                resource_type="permission_definition", resource_id=permission_id,
                scope_key="governance:permission_catalog", outcome="draft",
            ))
        return definition

    def transition_permission_definition(
        self, permission_id: str, *, target: PermissionStatus | str,
        actor_id: str, reason: str = "",
    ) -> PermissionDefinition:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may activate or retire permissions")
        current = self.repository.permission_catalog.get(permission_id)
        if current is None:
            raise RecordNotFoundError(f"Permission not found: {permission_id}")
        target = PermissionStatus(target)
        allowed = {
            PermissionStatus.DRAFT: {PermissionStatus.ACTIVE, PermissionStatus.RETIRED},
            PermissionStatus.ACTIVE: {PermissionStatus.RETIRED},
            PermissionStatus.RETIRED: set(),
        }
        if target not in allowed[PermissionStatus(current.status)]:
            raise InvalidRecordError(
                f"Invalid permission transition: {PermissionStatus(current.status).value} -> {target.value}"
            )
        if target == PermissionStatus.RETIRED and not reason.strip():
            raise InvalidRecordError("A retirement reason is required")
        from dataclasses import replace
        updated = replace(current, status=target, approved_by=actor_id)
        with self.repository.transaction():
            self.repository.update_permission_definition(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:permission-catalog:{permission_id}:{target.value}:{uuid4().hex}",
                actor_id=actor_id, action="permission_catalog.transition",
                resource_type="permission_definition", resource_id=permission_id,
                scope_key="governance:permission_catalog", outcome=target.value,
                reason=reason,
            ))
        return updated

    def grant_role_permission(self, mapping: RolePermissionGrant) -> None:
        if mapping.approved_by != self.owner_id:
            raise AccessDeniedError("Role-permission mappings require explicit Owner approval")
        if not mapping.permission.strip():
            raise InvalidRecordError("A permission identifier is required")
        definition = self.repository.permission_catalog.get(mapping.permission)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE:
            raise AccessDeniedError("Role mappings require an active permission catalogue entry")
        if mapping.role_id not in self.repository.roles:
            raise RecordNotFoundError(f"Role not found: {mapping.role_id}")
        if not any(
            assignment.role_id == mapping.role_id
            and self._assignment_scope_covers_scope(assignment, mapping.scope)
            for assignment in self.repository.assignments.values()
        ):
            raise AccessDeniedError(
                "Role permission scope must be covered by an active assignment for that role"
            )
        if mapping.scope.group_id not in self.repository.groups:
            raise RecordNotFoundError(f"Group not found: {mapping.scope.group_id}")
        if mapping.scope.company_id is not None:
            company = self.repository.companies.get(mapping.scope.company_id)
            if company is None:
                raise RecordNotFoundError(f"Company not found: {mapping.scope.company_id}")
            if company.group_id != mapping.scope.group_id:
                raise InvalidRecordError("Role permission company must belong to its group")
        if mapping.scope.business_id is not None:
            business = self.repository.businesses.get(mapping.scope.business_id)
            if business is None:
                raise RecordNotFoundError(f"Business not found: {mapping.scope.business_id}")
            if business.group_id != mapping.scope.group_id:
                raise InvalidRecordError("Role permission business must belong to its group")
            if mapping.scope.company_id and business.company_id != mapping.scope.company_id:
                raise InvalidRecordError("Role permission business must belong to its company")
        with self.repository.transaction():
            self.repository.add_role_permission(mapping)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:role-permission:{mapping.mapping_id}",
                actor_id=mapping.approved_by, action="role_permission.grant",
                resource_type="role_permission", resource_id=mapping.mapping_id,
                scope_key=(f"business:{mapping.scope.business_id}" if mapping.scope.business_id
                           else f"company:{mapping.scope.company_id}" if mapping.scope.company_id
                           else f"group:{mapping.scope.group_id}"),
                outcome="approved",
            ))

    def revoke_role_permission(self, mapping_id: str, actor_id: str) -> None:
        if actor_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may revoke a role-permission mapping")
        with self.repository.transaction():
            self.repository.revoke_role_permission(mapping_id)
            mapping = self.repository.role_permissions[mapping_id]
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:role-permission-revoke:{mapping_id}",
                actor_id=actor_id, action="role_permission.revoke",
                resource_type="role_permission", resource_id=mapping_id,
                scope_key=f"group:{mapping.scope.group_id}", outcome="revoked",
            ))
