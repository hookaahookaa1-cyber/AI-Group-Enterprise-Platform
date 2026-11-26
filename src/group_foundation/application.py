"""Small application facade for the Holding Foundation registry.

This composes domain use cases without binding them to an API, database or host.
The in-memory adapter is intentionally explicit and development-only.
"""

from __future__ import annotations

from .models import (Assignment, Business, Company, Department, Employee, Group, JobRole, LegalEntity, PrincipalIdentity, ReportingRelationship, RolePermissionGrant, Scope)
from .repository import InMemoryRegistryRepository, PermissionGrant, RegistryRepository
from .services import AccessController, IdentityLifecycleService, RegistryService
from .governance import DecisionPolicyService
from .correlation import correlation_context


class FoundationApplication:
    def __init__(self, repository: RegistryRepository | None = None) -> None:
        self.repository = repository if repository is not None else InMemoryRegistryRepository()
        self.registry = RegistryService(self.repository)
        self.access = AccessController(self.repository)
        self.identity_lifecycle = IdentityLifecycleService(self.repository)
        self.governance = DecisionPolicyService(self.repository)

    def correlation(self, correlation_id: str | None = None):
        return correlation_context(correlation_id)

    def audit_history(
        self, *, correlation_id: str | None = None,
        resource_type: str | None = None, resource_id: str | None = None,
    ):
        """Read audit history with optional operation/resource filters."""
        return self.repository.list_audit_events(
            correlation_id=correlation_id, resource_type=resource_type,
            resource_id=resource_id,
        )

    def create_group(self, group_id: str, name: str) -> Group:
        record = Group(group_id=group_id, name=name)
        self.registry.register_group(record)
        return record

    def create_company(
        self, company_id: str, group_id: str, name: str, operating_status: str = "planned"
    ) -> Company:
        record = Company(company_id, group_id, name, operating_status)
        self.registry.register_company(record)
        return record

    def create_business(
        self, business_id: str, group_id: str, company_id: str,
        name: str, operating_status: str = "planned"
    ) -> Business:
        record = Business(business_id, group_id, company_id, name, operating_status)
        self.registry.register_business(record)
        return record

    def create_legal_entity(
        self, legal_entity_id: str, company_id: str, registered_name: str,
        jurisdiction: str, registration_evidence_ref: str
    ) -> LegalEntity:
        record = LegalEntity(
            legal_entity_id, company_id, registered_name,
            jurisdiction, registration_evidence_ref
        )
        self.registry.register_legal_entity(record)
        return record

    def list_companies(self, group_id: str) -> tuple[Company, ...]:
        if group_id not in self.repository.groups:
            from .errors import RecordNotFoundError
            raise RecordNotFoundError(f"Group not found: {group_id}")
        return tuple(
            company for company in self.repository.companies.values()
            if company.group_id == group_id
        )

    def list_businesses(
        self, *, group_id: str | None = None, company_id: str | None = None
    ) -> tuple[Business, ...]:
        if group_id is None and company_id is None:
            raise ValueError("At least one explicit group_id or company_id filter is required")
        if company_id is not None and company_id not in self.repository.companies:
            from .errors import RecordNotFoundError
            raise RecordNotFoundError(f"Company not found: {company_id}")
        if group_id is not None and group_id not in self.repository.groups:
            from .errors import RecordNotFoundError
            raise RecordNotFoundError(f"Group not found: {group_id}")
        return tuple(
            business for business in self.repository.businesses.values()
            if (group_id is None or business.group_id == group_id)
            and (company_id is None or business.company_id == company_id)
        )

    def create_department(self, department_id: str, name: str) -> Department:
        record = Department(department_id, name)
        self.registry.register_department(record)
        return record

    def create_employee(self, employee_id: str, name: str, workforce_type: str = "virtual") -> Employee:
        record = Employee(employee_id, name, workforce_type)
        self.registry.register_employee(record)
        return record

    def create_role(self, role_id: str, title: str, department_id: str | None = None) -> JobRole:
        record = JobRole(role_id, title, department_id)
        self.registry.register_role(record)
        return record

    def create_assignment(
        self, assignment_id: str, employee_id: str, role_id: str, scope: Scope,
        status=None,
    ) -> Assignment:
        from .models import AssignmentStatus
        record = Assignment(assignment_id, employee_id, role_id, scope,
                            AssignmentStatus.DRAFT if status is None else AssignmentStatus(status))
        self.registry.register_assignment(record)
        return record

    def create_identity(
        self, identity_id: str, employee_id: str, principal_type: str = "virtual_agent",
        status: str = "planned",
    ) -> PrincipalIdentity:
        record = PrincipalIdentity(identity_id, employee_id, principal_type, status)
        self.registry.register_identity(record)
        return record

    def transition_identity(self, identity_id: str, *, target: str, actor_id: str, reason: str = ""):
        return self.identity_lifecycle.transition(identity_id, target=target, actor_id=actor_id, reason=reason)

    def create_reporting_relationship(
        self, relationship_id: str, manager_employee_id: str, report_employee_id: str,
        group_id: str, relationship_type: str = "reports_to",
    ) -> ReportingRelationship:
        record = ReportingRelationship(
            relationship_id, manager_employee_id, report_employee_id, group_id, relationship_type
        )
        self.registry.register_reporting_relationship(record)
        return record

    def create_approval_request(self, **fields):
        return self.access.create_approval_request(**fields)

    def submit_approval_request(self, request_id: str, **fields):
        return self.access.submit_approval_request(request_id, **fields)

    def review_approval_request(self, request_id: str, **fields):
        return self.access.review_approval_request(request_id, **fields)

    def decide_approval_request(self, request_id: str, **fields):
        return self.access.decide_approval_request(request_id, **fields)

    def withdraw_approval_request(self, request_id: str, **fields):
        return self.access.withdraw_approval_request(request_id, **fields)

    def create_authority_rule(
        self, *, rule_id: str, action: str, scope_key: str,
        approver_type: str = "OWNER_ONLY",
        independent_review_required: bool = False, actor_id: str,
    ):
        return self.access.create_authority_rule(
            rule_id=rule_id, action=action, scope_key=scope_key,
            approver_type=approver_type,
            independent_review_required=independent_review_required, actor_id=actor_id,
        )

    def transition_authority_rule(
        self, rule_id: str, *, target: str, actor_id: str, reason: str = "",
    ):
        return self.access.transition_authority_rule(
            rule_id, target=target, actor_id=actor_id, reason=reason,
        )

    def create_permission_definition(
        self, *, permission_id: str, description: str,
        owner_reserved: bool, actor_id: str,
    ):
        return self.access.create_permission_definition(
            permission_id=permission_id, description=description,
            owner_reserved=owner_reserved, actor_id=actor_id,
        )

    def transition_permission_definition(
        self, permission_id: str, *, target: str, actor_id: str, reason: str = "",
    ):
        return self.access.transition_permission_definition(
            permission_id, target=target, actor_id=actor_id, reason=reason,
        )

    def grant_role_permission(
        self, *, mapping_id: str, role_id: str, permission: str,
        scope: Scope, approved_by: str,
    ) -> RolePermissionGrant:
        mapping = RolePermissionGrant(
            mapping_id, role_id, permission, scope, approved_by
        )
        self.access.grant_role_permission(mapping)
        return mapping

    def revoke_role_permission(self, *, mapping_id: str, actor_id: str) -> None:
        self.access.revoke_role_permission(mapping_id, actor_id)

    def grant_business_access(
        self, *, grant_id: str, subject_id: str, permission: str,
        business_id: str, approved_by: str
    ) -> PermissionGrant:
        grant = PermissionGrant(
            grant_id, subject_id, permission, business_id, approved_by
        )
        self.access.grant_business_access(grant)
        return grant

    def check_business_access(
        self, *, actor_id: str, permission: str, business_id: str
    ) -> None:
        self.access.require(actor_id, permission, business_id)

    def revoke_business_access(self, *, grant_id: str, actor_id: str) -> None:
        self.access.revoke_business_access(grant_id, actor_id)


    def create_decision(self, **fields):
        return self.governance.create_decision(**fields)

    def transition_decision(self, decision_id: str, **fields):
        return self.governance.transition_decision(decision_id, **fields)

    def create_policy(self, **fields):
        return self.governance.create_policy(**fields)

    def transition_policy(self, policy_id: str, **fields):
        return self.governance.transition_policy(policy_id, **fields)
