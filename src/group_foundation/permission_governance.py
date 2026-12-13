"""Deny-by-default authorization, permission and approval controls."""

from __future__ import annotations

from uuid import uuid4
from datetime import datetime, timezone
from typing import Callable

from .errors import AccessDeniedError, DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import (Assignment, AssignmentStatus, Business, Company, Department, Employee, Group, JobRole, LegalEntity, PrincipalIdentity, IdentityStatus, ReportingRelationship, RolePermissionGrant, PermissionDefinition, PermissionStatus, ApprovalAuthorityRule, AuthorityRuleStatus, ApprovalRequestStatus, EvidenceStatus)
from .permission_ids import is_valid_permission_id
from .repository import ApprovalRecord, ApprovalRequest, AuditEvent, PermissionGrant, RegistryRepository
from .workforce_identity import IdentityLifecycleService
from .registry_service import RegistryService
from .approval_workflow import ApprovalWorkflowMixin

OWNER_RESERVED_ACTIONS = frozenset({
    "finance.commit", "legal.execute", "contract.bind",
    "subscription.activate", "strategy.restructure", "production.launch", "company.registry.create",
    "company.factory.post_preflight_decide",
})


class PermissionGovernanceMixin:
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
        definition = self.repository.get_permission_definition(action)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE or not definition.owner_reserved:
            raise InvalidRecordError("Authority rules require an active Owner-reserved catalogue permission")
        if scope_key.startswith("group:"):
            group_id = scope_key.removeprefix("group:")
            if not group_id or self.repository.get_group(group_id) is None:
                raise RecordNotFoundError("Authority rule must reference an existing Group scope")
        elif scope_key.startswith("company:"):
            company_id = scope_key.removeprefix("company:")
            if not company_id or self.repository.get_company(company_id) is None:
                raise RecordNotFoundError("Authority rule must reference an existing Company scope")
        elif scope_key.startswith("business:"):
            business_id = scope_key.removeprefix("business:")
            if not business_id or self.repository.get_business(business_id) is None:
                raise RecordNotFoundError("Authority rule must reference an existing Business scope")
        else:
            raise InvalidRecordError("Authority rule scope must be an exact Group, Company or Business key")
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
        current = self.repository.get_authority_rule(rule_id)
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
        if not is_valid_permission_id(permission_id):
            raise InvalidRecordError("Permission identifier is invalid")
        if not isinstance(description, str) or not description.strip():
            raise InvalidRecordError("Permission description is required")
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
        if not is_valid_permission_id(permission_id):
            raise InvalidRecordError("Permission identifier is invalid")
        current = self.repository.get_permission_definition(permission_id)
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
        if not is_valid_permission_id(mapping.permission):
            raise InvalidRecordError("Permission identifier is invalid")
        definition = self.repository.get_permission_definition(mapping.permission)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE:
            raise AccessDeniedError("Role mappings require an active permission catalogue entry")
        if self.repository.get_role(mapping.role_id) is None:
            raise RecordNotFoundError(f"Role not found: {mapping.role_id}")
        if not any(
            assignment.role_id == mapping.role_id
            and self._assignment_scope_covers_scope(assignment, mapping.scope)
            for assignment in self.repository.list_assignments(role_id=mapping.role_id)
        ):
            raise AccessDeniedError(
                "Role permission scope must be covered by an active assignment for that role"
            )
        if self.repository.get_group(mapping.scope.group_id) is None:
            raise RecordNotFoundError(f"Group not found: {mapping.scope.group_id}")
        if mapping.scope.company_id is not None:
            company = self.repository.get_company(mapping.scope.company_id)
            if company is None:
                raise RecordNotFoundError(f"Company not found: {mapping.scope.company_id}")
            if company.group_id != mapping.scope.group_id:
                raise InvalidRecordError("Role permission company must belong to its group")
        if mapping.scope.business_id is not None:
            business = self.repository.get_business(mapping.scope.business_id)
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
            mapping = self.repository.get_role_permission(mapping_id)
            if mapping is None:
                raise RecordNotFoundError(f"Role-permission mapping not found: {mapping_id}")
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:role-permission-revoke:{mapping_id}",
                actor_id=actor_id, action="role_permission.revoke",
                resource_type="role_permission", resource_id=mapping_id,
                scope_key=f"group:{mapping.scope.group_id}", outcome="revoked",
            ))
