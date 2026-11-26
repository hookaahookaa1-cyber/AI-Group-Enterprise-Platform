"""Use cases for registry creation, scoped authorization and audit evidence."""

from __future__ import annotations

from uuid import uuid4

from .errors import AccessDeniedError, DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import (Assignment, AssignmentStatus, Business, Company, Department, Employee, Group, JobRole, LegalEntity, PrincipalIdentity, IdentityStatus, ReportingRelationship, RolePermissionGrant)
from .repository import ApprovalRecord, AuditEvent, PermissionGrant, RegistryRepository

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

    def __init__(self, repository: RegistryRepository, owner_id: str = "OWNER") -> None:
        self.repository = repository
        self.owner_id = owner_id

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

    def __init__(self, repository: RegistryRepository, owner_id: str = "OWNER") -> None:
        self.repository = repository
        self.owner_id = owner_id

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

    def grant_role_permission(self, mapping: RolePermissionGrant) -> None:
        if mapping.approved_by != self.owner_id:
            raise AccessDeniedError("Role-permission mappings require explicit Owner approval")
        if not mapping.permission.strip():
            raise InvalidRecordError("A permission identifier is required")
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
        business = self.repository.businesses.get(grant.business_id)
        if business is None:
            raise RecordNotFoundError(f"Business not found: {grant.business_id}")
        if grant.subject_id not in self.repository.employees:
            raise RecordNotFoundError(f"Employee not found: {grant.subject_id}")
        subject_identity = next(
            (item for item in self.repository.identities.values()
             if item.employee_id == grant.subject_id), None
        )
        if subject_identity is not None and IdentityStatus(subject_identity.status) in {
            IdentityStatus.SUSPENDED, IdentityStatus.REVOKED
        }:
            raise AccessDeniedError("Suspended or revoked identities cannot receive access grants")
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

    def record_owner_approval(self, approval: ApprovalRecord) -> None:
        if approval.approver_id != self.owner_id or not approval.approved:
            raise AccessDeniedError("A valid explicit Owner approval is required")
        prefix = "business:"
        if not approval.scope_key.startswith(prefix):
            raise InvalidRecordError("Owner approval must identify a business scope")
        business_id = approval.scope_key[len(prefix):]
        if not business_id or business_id not in self.repository.businesses:
            raise RecordNotFoundError("Approval business scope does not exist")
        if approval.action not in OWNER_RESERVED_ACTIONS:
            raise InvalidRecordError("Approval action is not a registered Owner-reserved action")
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
            raise RecordNotFoundError(f"Business not found: {business_id}")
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
        if actor_identity is not None and IdentityStatus(actor_identity.status) in {
            IdentityStatus.SUSPENDED, IdentityStatus.REVOKED
        }:
            self.repository.append_audit(AuditEvent(
                event_id=f"identity-denied:{actor_id}:{permission}:{business_id}:{uuid4().hex}",
                actor_id=actor_id, action=permission, resource_type="business",
                resource_id=business_id, scope_key=self.scope_key(business_id),
                outcome="denied", reason=f"Identity status is {IdentityStatus(actor_identity.status).value}",
            ))
            raise AccessDeniedError("Suspended or revoked identity cannot access business resources")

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

        if permission in OWNER_RESERVED_ACTIONS:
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
