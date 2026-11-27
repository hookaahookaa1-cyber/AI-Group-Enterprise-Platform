"""Use cases for registry creation, scoped authorization and audit evidence."""

from __future__ import annotations

from uuid import uuid4
from datetime import datetime, timezone
from typing import Callable

from .errors import AccessDeniedError, DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import (Assignment, AssignmentStatus, Business, Company, Department, Employee, Group, JobRole, LegalEntity, PrincipalIdentity, IdentityStatus, ReportingRelationship, RolePermissionGrant, PermissionDefinition, PermissionStatus, ApprovalAuthorityRule, AuthorityRuleStatus, ApprovalRequestStatus, EvidenceStatus)
from .repository import ApprovalRecord, ApprovalRequest, AuditEvent, PermissionGrant, RegistryRepository

OWNER_RESERVED_ACTIONS = frozenset({
    "finance.commit", "legal.execute", "contract.bind",
    "subscription.activate", "strategy.restructure", "production.launch",
})


class RegistryService:
    def __init__(self, repository: RegistryRepository) -> None:
        self.repository = repository

    def _record_registry_creation(self, resource_type: str, resource_id: str, scope_key: str) -> None:
        self.repository.append_audit(AuditEvent(
            event_id=f"registry:create:{resource_type}:{resource_id}",
            actor_id="SYSTEM", action=f"registry.create.{resource_type}",
            resource_type=resource_type, resource_id=resource_id,
            scope_key=scope_key, outcome="created",
        ))

    def register_group(self, record: Group) -> None:
        if not record.group_id.strip() or not record.name.strip():
            raise InvalidRecordError("Group ID and name are required")
        with self.repository.transaction():
            self.repository.add_group(record)
            self._record_registry_creation("group", record.group_id, f"group:{record.group_id}")

    def register_company(self, record: Company) -> None:
        if not record.company_id.strip() or not record.name.strip():
            raise InvalidRecordError("Company ID and name are required")
        if record.group_id not in self.repository.groups:
            raise RecordNotFoundError(f"Group not found: {record.group_id}")
        with self.repository.transaction():
            self.repository.add_company(record)
            self._record_registry_creation("company", record.company_id, f"group:{record.group_id}")

    def register_business(self, record: Business) -> None:
        if not record.business_id.strip() or not record.name.strip():
            raise InvalidRecordError("Business ID and name are required")
        company = self.repository.companies.get(record.company_id)
        if company is None:
            raise RecordNotFoundError(f"Company not found: {record.company_id}")
        if company.group_id != record.group_id:
            raise InvalidRecordError("Business and company must belong to the same group")
        with self.repository.transaction():
            self.repository.add_business(record)
            self._record_registry_creation("business", record.business_id, f"business:{record.business_id}")

    def register_legal_entity(self, record: LegalEntity) -> None:
        if record.company_id not in self.repository.companies:
            raise RecordNotFoundError(f"Company not found: {record.company_id}")
        if not all((record.registered_name.strip(), record.jurisdiction.strip(),
                    record.registration_evidence_ref.strip())):
            raise InvalidRecordError(
                "Legal entity requires registered name, jurisdiction and evidence reference"
            )
        with self.repository.transaction():
            self.repository.add_legal_entity(record)
            self._record_registry_creation("legal_entity", record.legal_entity_id, f"company:{record.company_id}")

    def register_department(self, record: Department) -> None:
        if not record.department_id.strip() or not record.name.strip():
            raise InvalidRecordError("Department ID and name are required")
        with self.repository.transaction():
            self.repository.add_department(record)
            self._record_registry_creation("department", record.department_id, "organization:central")

    def register_employee(self, record: Employee) -> None:
        if not record.employee_id.strip() or not record.name.strip():
            raise InvalidRecordError("Employee ID and name are required")
        with self.repository.transaction():
            self.repository.add_employee(record)
            self._record_registry_creation("employee", record.employee_id, f"employee:{record.employee_id}")

    def register_role(self, record: JobRole) -> None:
        if not record.role_id.strip() or not record.title.strip():
            raise InvalidRecordError("Role ID and title are required")
        if record.department_id is not None and record.department_id not in self.repository.departments:
            raise RecordNotFoundError(f"Department not found: {record.department_id}")
        with self.repository.transaction():
            self.repository.add_role(record)
            scope = f"department:{record.department_id}" if record.department_id else "organization:central"
            self._record_registry_creation("role", record.role_id, scope)

    def register_assignment(self, record: Assignment) -> None:
        if record.employee_id not in self.repository.employees:
            raise RecordNotFoundError(f"Employee not found: {record.employee_id}")
        if record.role_id not in self.repository.roles:
            raise RecordNotFoundError(f"Role not found: {record.role_id}")
        if record.scope.group_id not in self.repository.groups:
            raise RecordNotFoundError(f"Group not found: {record.scope.group_id}")
        if record.scope.company_id:
            company = self.repository.companies.get(record.scope.company_id)
            if company is None:
                raise RecordNotFoundError(f"Company not found: {record.scope.company_id}")
            if company.group_id != record.scope.group_id:
                raise InvalidRecordError("Assignment company must belong to its group scope")
        if record.scope.business_id:
            business = self.repository.businesses.get(record.scope.business_id)
            if business is None:
                raise RecordNotFoundError(f"Business not found: {record.scope.business_id}")
            if business.group_id != record.scope.group_id:
                raise InvalidRecordError("Assignment business must belong to its group scope")
            if record.scope.company_id and business.company_id != record.scope.company_id:
                raise InvalidRecordError("Assignment business must belong to its company scope")
        with self.repository.transaction():
            self.repository.add_assignment(record)
            scope = (f"business:{record.scope.business_id}" if record.scope.business_id
                     else f"company:{record.scope.company_id}" if record.scope.company_id
                     else f"group:{record.scope.group_id}")
            self._record_registry_creation("assignment", record.assignment_id, scope)

    def register_identity(self, record: PrincipalIdentity) -> None:
        if record.employee_id not in self.repository.employees:
            raise RecordNotFoundError(f"Employee not found: {record.employee_id}")
        if any(item.employee_id == record.employee_id for item in self.repository.identities.values()):
            raise DuplicateRecordError(f"An identity is already registered for employee: {record.employee_id}")
        if not record.identity_id.strip() or not record.principal_type.strip() or not record.status.strip():
            raise InvalidRecordError("Identity ID, principal type and status are required")
        with self.repository.transaction():
            self.repository.add_identity(record)
            self._record_registry_creation("principal_identity", record.identity_id, f"employee:{record.employee_id}")

    def register_reporting_relationship(self, record: ReportingRelationship) -> None:
        if record.manager_employee_id == record.report_employee_id:
            raise InvalidRecordError("An employee cannot report to themselves")
        if record.manager_employee_id not in self.repository.employees:
            raise RecordNotFoundError(f"Manager employee not found: {record.manager_employee_id}")
        if record.report_employee_id not in self.repository.employees:
            raise RecordNotFoundError(f"Report employee not found: {record.report_employee_id}")
        if record.group_id not in self.repository.groups:
            raise RecordNotFoundError(f"Group not found: {record.group_id}")
        with self.repository.transaction():
            self.repository.add_reporting_relationship(record)
            self._record_registry_creation(
                "reporting_relationship", record.relationship_id, f"group:{record.group_id}"
            )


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


class AccessController:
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

    def _owner_employee_ids(self) -> set[str]:
        """Resolve workforce employees linked to the reserved Owner principal."""
        return {
            identity.employee_id
            for identity in self.repository.identities.values()
            if identity.identity_id == self.owner_id
        }

    def _active_authority_rule(self, action: str, scope_key: str) -> ApprovalAuthorityRule:
        rule = next((
            item for item in self.repository.authority_rules.values()
            if item.action == action and item.scope_key == scope_key
            and AuthorityRuleStatus(item.status) == AuthorityRuleStatus.ACTIVE
        ), None)
        if rule is None or rule.approver_type != "OWNER_ONLY":
            raise AccessDeniedError("No supported active authority rule covers this request")
        definition = self.repository.permission_catalog.get(action)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE or not definition.owner_reserved:
            raise InvalidRecordError("Approval request requires an active Owner-reserved permission")
        return rule

    def _approval_request(self, request_id: str) -> ApprovalRequest:
        request = self.repository.approval_requests.get(request_id)
        if request is None:
            raise RecordNotFoundError(f"Approval request not found: {request_id}")
        return request

    def create_approval_request(
        self, *, request_id: str, action: str, business_id: str,
        requester_id: str, preparer_id: str, evidence_refs: tuple[str, ...] = (),
    ) -> ApprovalRequest:
        if requester_id not in self.repository.employees or preparer_id not in self.repository.employees:
            raise AccessDeniedError("Requester and preparer must be registered workforce principals")
        refs = tuple(str(reference).strip() for reference in evidence_refs)
        if not request_id.strip() or any(not reference for reference in refs):
            raise InvalidRecordError("A request ID and non-empty evidence references are required")
        scope_key = f"business:{business_id}"
        if business_id not in self.repository.businesses:
            raise RecordNotFoundError("Approval request business scope does not exist")
        self._active_authority_rule(action, scope_key)
        now = datetime.now(timezone.utc).isoformat()
        request = ApprovalRequest(
            request_id, action, scope_key, requester_id, preparer_id,
            ApprovalRequestStatus.DRAFT, evidence_refs=refs,
            created_at=now, updated_at=now,
        )
        with self.repository.transaction():
            self.repository.add_approval_request(request)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:approval-request:create:{request_id}",
                actor_id=requester_id, action="approval_request.create",
                resource_type="approval_request", resource_id=request_id,
                scope_key=scope_key, outcome="draft",
            ))
        return request

    def _validate_registered_evidence_refs(self, request: ApprovalRequest) -> None:
        for reference in request.evidence_refs:
            if not reference.startswith("evidence://"):
                # Legacy external references remain opaque and are not promoted
                # to registered or integrity-verified evidence.
                continue
            evidence = next(
                (item for item in self.repository.evidence_records.values()
                 if item.evidence_ref == reference), None
            )
            if evidence is None:
                raise RecordNotFoundError("Registered evidence reference does not exist")
            # Check binding and ownership before reading content. This avoids
            # triggering storage I/O for evidence the request is not entitled to use.
            if evidence.resource_type != "approval_request" or evidence.resource_id != request.request_id:
                raise AccessDeniedError("Evidence is not bound to this approval request")
            if evidence.uploaded_by != request.requester_id:
                raise AccessDeniedError("Registered approval evidence must be uploaded by the requester")
            if EvidenceStatus(evidence.status) != EvidenceStatus.INTEGRITY_VERIFIED:
                raise AccessDeniedError("Registered evidence must pass integrity verification before workflow progression")
            if self.evidence_integrity_verifier is None:
                raise AccessDeniedError("Live evidence integrity verification is unavailable")
            # Re-read the bytes and compare their digest at every workflow gate;
            # a previously verified status is not sufficient if content changed later.
            if not self.evidence_integrity_verifier(evidence.evidence_id):
                raise AccessDeniedError("Evidence content no longer matches its registered integrity digest")

    def attach_evidence_to_approval_request(
        self, request_id: str, *, evidence_ref: str, actor_id: str,
    ) -> ApprovalRequest:
        request = self._approval_request(request_id)
        if actor_id != request.requester_id:
            raise AccessDeniedError("Only the registered requester may attach approval evidence")
        if ApprovalRequestStatus(request.status) != ApprovalRequestStatus.DRAFT:
            raise InvalidRecordError("Evidence can only be attached while the request is Draft")
        evidence = next(
            (item for item in self.repository.evidence_records.values()
             if item.evidence_ref == evidence_ref), None
        )
        if evidence is None:
            raise RecordNotFoundError("Registered evidence reference does not exist")
        if evidence.resource_type != "approval_request" or evidence.resource_id != request_id:
            raise AccessDeniedError("Evidence is not registered against this approval request")
        if evidence.uploaded_by != actor_id:
            raise AccessDeniedError("Only the evidence uploader may attach it to the request")
        if EvidenceStatus(evidence.status) != EvidenceStatus.INTEGRITY_VERIFIED:
            raise AccessDeniedError("Evidence must pass integrity verification before attachment")
        if self.evidence_integrity_verifier is None or not self.evidence_integrity_verifier(evidence.evidence_id):
            raise AccessDeniedError("Evidence content must pass a live integrity check before attachment")
        if evidence_ref in request.evidence_refs:
            return request
        from dataclasses import replace
        updated = replace(
            request, evidence_refs=request.evidence_refs + (evidence_ref,),
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
        with self.repository.transaction():
            self.repository.update_approval_request(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:approval-request:evidence:{request_id}:{evidence.evidence_id}",
                actor_id=actor_id, action="approval_request.evidence.attach",
                resource_type="approval_request", resource_id=request_id,
                scope_key=request.scope_key, outcome="attached",
            ))
        return updated

    def submit_approval_request(self, request_id: str, *, actor_id: str) -> ApprovalRequest:
        request = self._approval_request(request_id)
        if actor_id != request.requester_id:
            raise AccessDeniedError("Only the registered requester may submit this request")
        if ApprovalRequestStatus(request.status) != ApprovalRequestStatus.DRAFT:
            raise InvalidRecordError("Only Draft approval requests may be submitted")
        self._active_authority_rule(request.action, request.scope_key)
        self._validate_registered_evidence_refs(request)
        from dataclasses import replace
        updated = replace(request, status=ApprovalRequestStatus.SUBMITTED,
                          updated_at=datetime.now(timezone.utc).isoformat())
        with self.repository.transaction():
            self.repository.update_approval_request(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:approval-request:submit:{request_id}",
                actor_id=actor_id, action="approval_request.submit",
                resource_type="approval_request", resource_id=request_id,
                scope_key=request.scope_key, outcome="submitted",
            ))
        return updated

    def review_approval_request(
        self, request_id: str, *, reviewer_id: str, approved: bool, reason: str = "",
    ) -> ApprovalRequest:
        request = self._approval_request(request_id)
        owner_employee_ids = self._owner_employee_ids()
        if (
            reviewer_id not in self.repository.employees
            or reviewer_id in {request.requester_id, request.preparer_id, self.owner_id}
            or reviewer_id in owner_employee_ids
        ):
            raise AccessDeniedError(
                "Reviewer must be a registered principal independent of requester, preparer and Owner"
            )
        if ApprovalRequestStatus(request.status) != ApprovalRequestStatus.SUBMITTED:
            raise InvalidRecordError("Only Submitted requests may be reviewed")
        rule = self._active_authority_rule(request.action, request.scope_key)
        self._validate_registered_evidence_refs(request)
        if not approved and not reason.strip():
            raise InvalidRecordError("A review rejection requires a reason")
        if not approved:
            target = ApprovalRequestStatus.REJECTED
        else:
            target = ApprovalRequestStatus.REVIEWED
        from dataclasses import replace
        updated = replace(request, status=target, reviewer_id=reviewer_id,
                          reviewer_outcome="approved" if approved else "rejected",
                          decision_reason=reason,
                          updated_at=datetime.now(timezone.utc).isoformat())
        with self.repository.transaction():
            self.repository.update_approval_request(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:approval-request:review:{request_id}",
                actor_id=reviewer_id, action="approval_request.review",
                resource_type="approval_request", resource_id=request_id,
                scope_key=request.scope_key, outcome=target.value, reason=reason,
            ))
        return updated

    def decide_approval_request(
        self, request_id: str, *, approver_id: str, approved: bool, reason: str = "",
    ) -> ApprovalRequest:
        request = self._approval_request(request_id)
        if approver_id != self.owner_id:
            raise AccessDeniedError("Only the Owner may make the final approval decision")
        rule = self._active_authority_rule(request.action, request.scope_key)
        self._validate_registered_evidence_refs(request)
        status = ApprovalRequestStatus(request.status)
        allowed_statuses = {ApprovalRequestStatus.SUBMITTED, ApprovalRequestStatus.REVIEWED}
        if status not in allowed_statuses:
            raise InvalidRecordError("Only Submitted or Reviewed requests can receive a final decision")
        if rule.independent_review_required and status != ApprovalRequestStatus.REVIEWED:
            raise AccessDeniedError("An independent review is required before final Owner decision")
        if not approved and not reason.strip():
            raise InvalidRecordError("A final rejection requires a reason")
        from dataclasses import replace
        target = ApprovalRequestStatus.APPROVED if approved else ApprovalRequestStatus.REJECTED
        updated = replace(request, status=target, approver_id=approver_id,
                          decision_reason=reason,
                          updated_at=datetime.now(timezone.utc).isoformat())
        # The approval record, request transition and audit event form one
        # business operation: none may persist unless all three writes succeed.
        with self.repository.transaction():
            if approved:
                self._record_owner_approval(ApprovalRecord(
                    f"approval:{request_id}", request.action, request.scope_key,
                    approver_id, True, request.preparer_id, request.reviewer_id,
                ))
            self.repository.update_approval_request(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:approval-request:decision:{request_id}",
                actor_id=approver_id, action="approval_request.final_decision",
                resource_type="approval_request", resource_id=request_id,
                scope_key=request.scope_key, outcome=target.value, reason=reason,
            ))
        return updated

    def withdraw_approval_request(self, request_id: str, *, actor_id: str, reason: str) -> ApprovalRequest:
        request = self._approval_request(request_id)
        if actor_id != request.requester_id:
            raise AccessDeniedError("Only the requester may withdraw this approval request")
        if ApprovalRequestStatus(request.status) not in {ApprovalRequestStatus.DRAFT, ApprovalRequestStatus.SUBMITTED, ApprovalRequestStatus.REVIEWED}:
            raise InvalidRecordError("This approval request can no longer be withdrawn")
        if not reason.strip():
            raise InvalidRecordError("Withdrawal requires a reason")
        from dataclasses import replace
        updated = replace(request, status=ApprovalRequestStatus.WITHDRAWN,
                          decision_reason=reason,
                          updated_at=datetime.now(timezone.utc).isoformat())
        with self.repository.transaction():
            self.repository.update_approval_request(updated)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:approval-request:withdraw:{request_id}",
                actor_id=actor_id, action="approval_request.withdraw",
                resource_type="approval_request", resource_id=request_id,
                scope_key=request.scope_key, outcome="withdrawn", reason=reason,
            ))
        return updated

    def record_owner_approval(self, approval: ApprovalRecord) -> None:
        raise AccessDeniedError("Owner approvals must be completed through the approval request workflow")

    def _record_owner_approval(self, approval: ApprovalRecord) -> None:
        if approval.approver_id != self.owner_id or not approval.approved:
            raise AccessDeniedError("A valid explicit Owner approval is required")
        prefix = "business:"
        if not approval.scope_key.startswith(prefix):
            raise InvalidRecordError("Owner approval must identify a business scope")
        business_id = approval.scope_key[len(prefix):]
        if not business_id or business_id not in self.repository.businesses:
            raise RecordNotFoundError("Approval business scope does not exist")
        definition = self.repository.permission_catalog.get(approval.action)
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE:
            raise InvalidRecordError("Approval action is not an active catalogue permission")
        if not definition.owner_reserved:
            raise InvalidRecordError("Approval action is not classified as Owner-reserved")
        authority_rule = next((
            rule for rule in self.repository.authority_rules.values()
            if rule.action == approval.action and rule.scope_key == approval.scope_key
            and AuthorityRuleStatus(rule.status) == AuthorityRuleStatus.ACTIVE
        ), None)
        if authority_rule is None:
            raise AccessDeniedError("No active Owner-approved authority rule covers this action and business scope")
        if authority_rule.approver_type != "OWNER_ONLY":
            raise AccessDeniedError("Configured approver type is not supported by this authorization adapter")
        owner_employee_ids = self._owner_employee_ids()
        if approval.preparer_id in owner_employee_ids or approval.reviewer_id in owner_employee_ids:
            raise AccessDeniedError(
                "The Owner's linked workforce employee cannot prepare or review an Owner-finalized action"
            )
        if authority_rule.independent_review_required:
            if not approval.preparer_id or not approval.reviewer_id:
                raise AccessDeniedError("Authority rule requires recorded preparer and independent reviewer")
            if len({approval.preparer_id, approval.reviewer_id, approval.approver_id}) != 3:
                raise AccessDeniedError("Preparer, reviewer and final approver must be three distinct principals")
            if approval.preparer_id not in self.repository.employees or approval.reviewer_id not in self.repository.employees:
                raise AccessDeniedError("Preparer and reviewer must be registered workforce principals")
        with self.repository.transaction():
            self.repository.add_approval(approval)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:{approval.approval_id}", actor_id=approval.approver_id,
                action="approval.record", resource_type="approval",
                resource_id=approval.approval_id, scope_key=approval.scope_key,
                outcome="approved",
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
        ))
