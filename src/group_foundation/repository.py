"""Repository contracts and in-memory reference implementation.

The in-memory implementation is for unit tests and early domain validation only.
It is not durable storage and must not be used as a production system of record.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import hashlib
import json
from typing import Protocol

from .correlation import current_correlation_id
from .usage_overrun_approval import (ProviderUsageOverrunApproval, UsageOverrunApprovalState, USAGE_OVERRUN_APPROVAL_ACTION)
from .models import (Assignment, Business, Company, Department, Employee, Group, JobRole, LegalEntity, PrincipalIdentity, ReportingRelationship, RolePermissionGrant, PermissionDefinition, ApprovalAuthorityRule, ApprovalRequestStatus, AuthorityRuleStatus, PermissionStatus, EvidenceRecord, Scope)
from .authorization_read_port import ScopeAuthorizationSnapshot
from .permission_ids import is_valid_permission_id


@dataclass(frozen=True, slots=True)
class PermissionGrant:
    grant_id: str
    subject_id: str
    permission: str
    business_id: str
    approved_by: str
    active: bool = True


@dataclass(frozen=True, slots=True)
class ScopedPermissionGrant:
    """Owner-approved permission grant at Group, Company or Business scope."""
    grant_id: str
    subject_id: str
    permission: str
    scope: Scope
    approved_by: str
    active: bool = True


@dataclass(frozen=True, slots=True)
class ApprovalRecord:
    approval_id: str
    action: str
    scope_key: str
    approver_id: str
    approved: bool
    preparer_id: str | None = None
    reviewer_id: str | None = None


@dataclass(frozen=True, slots=True)
class ApprovalRequest:
    request_id: str
    action: str
    scope_key: str
    requester_id: str
    preparer_id: str
    status: ApprovalRequestStatus
    reviewer_id: str | None = None
    reviewer_outcome: str | None = None
    approver_id: str | None = None
    decision_reason: str = ""
    evidence_refs: tuple[str, ...] = ()
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass(frozen=True, slots=True)
class ApprovalVerificationSnapshot:
    """One authoritative read of the records used to verify a privileged approval."""

    request: ApprovalRequest | None
    approval: ApprovalRecord | None
    permission: PermissionDefinition | None
    authority_rules: tuple[ApprovalAuthorityRule, ...]
    owner_employee_ids: frozenset[str]


@dataclass(frozen=True, slots=True)
class AuditEvent:
    event_id: str
    actor_id: str
    action: str
    resource_type: str
    resource_id: str
    scope_key: str
    outcome: str
    reason: str = ""
    occurred_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    correlation_id: str = field(default_factory=current_correlation_id)


class AuditAppendStatus(str, Enum):
    COMMITTED = "COMMITTED"
    STAGED = "STAGED"
    REJECTED = "REJECTED"
    UNKNOWN = "UNKNOWN"
    CONFLICT = "CONFLICT"


class AuditEventLookupStatus(str, Enum):
    FOUND_EXACT = "FOUND_EXACT"
    FOUND_CONFLICT = "FOUND_CONFLICT"
    NOT_FOUND_COMPLETE = "NOT_FOUND_COMPLETE"
    UNKNOWN_INCOMPLETE = "UNKNOWN_INCOMPLETE"


AUDIT_EVENT_IMMUTABLE_FIELDS = (
    "event_id", "actor_id", "action", "resource_type", "resource_id",
    "scope_key", "outcome", "reason", "occurred_at", "correlation_id",
)


def audit_event_content_sha256(event: AuditEvent) -> str:
    payload = {key: getattr(event, key) for key in AUDIT_EVENT_IMMUTABLE_FIELDS}
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class AuditAppendReceipt:
    status: AuditAppendStatus
    event_id: str
    content_sha256: str
    result_code: str
    transaction_ref: str | None = None
    schema: str = "tia.foundation.audit-append.v1"


@dataclass(frozen=True, slots=True)
class AuditEventLookupResult:
    status: AuditEventLookupStatus
    event_id: str
    event: AuditEvent | None = None
    result_code: str = "LOOKUP_COMPLETE"


class RegistryRepository(Protocol):
    """Provider-neutral contract consumed by application services."""

    def transaction(self): ...
    def get_group(self, group_id: str) -> Group | None: ...
    def get_company(self, company_id: str) -> Company | None: ...
    def get_business(self, business_id: str) -> Business | None: ...
    def get_legal_entity(self, legal_entity_id: str) -> LegalEntity | None: ...
    def get_department(self, department_id: str) -> Department | None: ...
    def get_role(self, role_id: str) -> JobRole | None: ...
    def get_assignment(self, assignment_id: str) -> Assignment | None: ...
    def get_identity(self, identity_id: str) -> PrincipalIdentity | None: ...
    def list_identities(self, *, employee_id: str | None = None) -> tuple[PrincipalIdentity, ...]: ...
    def get_employee(self, employee_id: str) -> Employee | None: ...
    def get_permission_definition(self, permission_id: str) -> PermissionDefinition | None: ...
    def get_scoped_grant(self, grant_id: str) -> ScopedPermissionGrant | None: ...
    def get_evidence_record(self, evidence_id: str) -> EvidenceRecord | None: ...
    def get_decision(self, decision_id: str): ...
    def get_policy(self, policy_id: str): ...
    def get_provider_usage_overrun_approval(self, artifact_id: str) -> ProviderUsageOverrunApproval | None: ...
    def get_approval_request(self, request_id: str) -> ApprovalRequest | None: ...
    def get_evidence_record_by_ref(self, evidence_ref: str) -> EvidenceRecord | None: ...
    def get_authority_rule(self, rule_id: str) -> ApprovalAuthorityRule | None: ...
    def list_authority_rules(self, *, action: str | None = None, scope_key: str | None = None) -> tuple[ApprovalAuthorityRule, ...]: ...
    def get_role_permission(self, mapping_id: str) -> RolePermissionGrant | None: ...
    def list_assignments(self, *, employee_id: str | None = None, role_id: str | None = None) -> tuple[Assignment, ...]: ...
    def get_permission_grant(self, grant_id: str) -> PermissionGrant | None: ...
    def list_permission_grants(self, *, subject_id: str | None = None, permission: str | None = None, business_id: str | None = None) -> tuple[PermissionGrant, ...]: ...
    def list_approvals(self, *, scope_key: str | None = None) -> tuple[ApprovalRecord, ...]: ...
    def list_scoped_grants(self, *, subject_id: str | None = None, permission: str | None = None) -> tuple[ScopedPermissionGrant, ...]: ...
    def list_role_permissions(self, *, role_id: str | None = None, permission: str | None = None) -> tuple[RolePermissionGrant, ...]: ...
    def get_provider_usage_overrun_approval_by_request(self, request_id: str) -> ProviderUsageOverrunApproval | None: ...
    def list_evidence_records(self, *, resource_type: str | None = None, resource_id: str | None = None) -> tuple[EvidenceRecord, ...]: ...
    def list_companies(self, group_id: str) -> tuple[Company, ...]: ...
    def list_roles(self, *, title: str | None = None) -> tuple[JobRole, ...]: ...
    def list_businesses(self, *, group_id: str | None = None, company_id: str | None = None) -> tuple[Business, ...]: ...
    def list_owner_employee_ids(self, owner_identity_id: str) -> frozenset[str]: ...
    def get_scope_authorization_snapshot(
        self, actor_id: str, permission: str, scope: Scope, *, owner_id: str,
    ) -> ScopeAuthorizationSnapshot: ...
    def add_group(self, record: Group) -> None: ...
    def add_company(self, record: Company) -> None: ...
    def add_business(self, record: Business) -> None: ...
    def add_legal_entity(self, record: LegalEntity) -> None: ...
    def add_department(self, record: Department) -> None: ...
    def add_employee(self, record: Employee) -> None: ...
    def add_role(self, record: JobRole) -> None: ...
    def add_assignment(self, record: Assignment) -> None: ...
    def add_identity(self, record: PrincipalIdentity) -> None: ...
    def update_identity(self, record: PrincipalIdentity) -> None: ...
    def add_reporting_relationship(self, record: ReportingRelationship) -> None: ...
    def get_approval_verification_snapshot(
        self, request_id: str, *, action: str, scope_key: str, owner_id: str,
    ) -> ApprovalVerificationSnapshot: ...
    def add_grant(self, grant: PermissionGrant) -> None: ...
    def add_scoped_grant(self, grant: ScopedPermissionGrant) -> None: ...
    def revoke_scoped_grant(self, grant_id: str) -> None: ...
    def add_role_permission(self, mapping: RolePermissionGrant) -> None: ...
    def add_permission_definition(self, definition: PermissionDefinition) -> None: ...
    def update_permission_definition(self, definition: PermissionDefinition) -> None: ...
    def add_authority_rule(self, rule: ApprovalAuthorityRule) -> None: ...
    def update_authority_rule(self, rule: ApprovalAuthorityRule) -> None: ...
    def revoke_role_permission(self, mapping_id: str) -> None: ...
    def revoke_grant(self, grant_id: str) -> None: ...
    def add_approval(self, approval: ApprovalRecord) -> None: ...
    def add_approval_request(self, request: ApprovalRequest) -> None: ...
    def update_approval_request(self, request: ApprovalRequest) -> None: ...
    def add_provider_usage_overrun_approval(self, artifact: ProviderUsageOverrunApproval) -> None: ...
    def update_provider_usage_overrun_approval(self, artifact: ProviderUsageOverrunApproval) -> None: ...
    def add_evidence_record(self, record: EvidenceRecord) -> None: ...
    def update_evidence_record(self, record: EvidenceRecord) -> None: ...
    def append_audit(self, event: AuditEvent) -> None: ...
    def append_audit_once(self, event: AuditEvent) -> AuditAppendReceipt: ...
    def lookup_audit_event(self, expected: AuditEvent) -> AuditEventLookupResult: ...
    def list_audit_events(self, *, correlation_id: str | None = None, resource_type: str | None = None, resource_id: str | None = None) -> tuple[AuditEvent, ...]: ...
    def add_decision(self, record) -> None: ...
    def update_decision(self, record) -> None: ...
    def add_policy(self, record) -> None: ...
    def update_policy(self, record) -> None: ...


class InMemoryRegistryRepository:
    """Simple deterministic adapter; replace through the protocol in later phases."""

    def __init__(self) -> None:
        self.groups: dict[str, Group] = {}
        self.companies: dict[str, Company] = {}
        self.businesses: dict[str, Business] = {}
        self.legal_entities: dict[str, LegalEntity] = {}
        self.departments: dict[str, Department] = {}
        self.employees: dict[str, Employee] = {}
        self.roles: dict[str, JobRole] = {}
        self.assignments: dict[str, Assignment] = {}
        self.identities: dict[str, PrincipalIdentity] = {}
        self.reporting_relationships: dict[str, ReportingRelationship] = {}
        self.grants: dict[str, PermissionGrant] = {}
        self.scoped_grants: dict[str, ScopedPermissionGrant] = {}
        self.role_permissions: dict[str, RolePermissionGrant] = {}
        self.permission_catalog: dict[str, PermissionDefinition] = {}
        self.authority_rules: dict[str, ApprovalAuthorityRule] = {}
        self.approvals: dict[str, ApprovalRecord] = {}
        self.approval_requests: dict[str, ApprovalRequest] = {}
        self.provider_usage_overrun_approvals: dict[str, ProviderUsageOverrunApproval] = {}
        self.evidence_records: dict[str, EvidenceRecord] = {}
        self.audit_events: list[AuditEvent] = []
        self.decisions: dict = {}
        self.policies: dict = {}

    @contextmanager
    def transaction(self):
        """In-memory adapter transaction boundary; operations are immediate."""
        yield

    @staticmethod
    def _add(records: dict, key: str, record: object) -> None:
        if key in records:
            from .errors import DuplicateRecordError
            raise DuplicateRecordError(f"Record already exists: {key}")
        records[key] = record

    def add_group(self, record: Group) -> None:
        self._add(self.groups, record.group_id, record)

    def add_company(self, record: Company) -> None:
        self._add(self.companies, record.company_id, record)

    def add_business(self, record: Business) -> None:
        self._add(self.businesses, record.business_id, record)

    def add_legal_entity(self, record: LegalEntity) -> None:
        self._add(self.legal_entities, record.legal_entity_id, record)

    def add_department(self, record: Department) -> None:
        self._add(self.departments, record.department_id, record)

    def add_employee(self, record: Employee) -> None:
        self._add(self.employees, record.employee_id, record)

    def add_role(self, record: JobRole) -> None:
        self._add(self.roles, record.role_id, record)

    def add_assignment(self, record: Assignment) -> None:
        self._add(self.assignments, record.assignment_id, record)

    def add_identity(self, record: PrincipalIdentity) -> None:
        self._add(self.identities, record.identity_id, record)

    def update_identity(self, record: PrincipalIdentity) -> None:
        from .errors import RecordNotFoundError
        if record.identity_id not in self.identities:
            raise RecordNotFoundError(f"Identity not found: {record.identity_id}")
        self.identities[record.identity_id] = record

    def add_reporting_relationship(self, record: ReportingRelationship) -> None:
        self._add(self.reporting_relationships, record.relationship_id, record)

    def get_scope_authorization_snapshot(
        self, actor_id: str, permission: str, scope: Scope, *, owner_id: str,
    ) -> ScopeAuthorizationSnapshot:
        """Return only the records needed for one exact scoped authorization check."""
        group = self.groups.get(scope.group_id)
        if scope.company_id is None:
            scope_exists = group is not None and scope.business_id is None
        else:
            company = self.companies.get(scope.company_id)
            scope_exists = company is not None and company.group_id == scope.group_id
            if scope_exists and scope.business_id is not None:
                business = self.businesses.get(scope.business_id)
                scope_exists = (
                    business is not None
                    and business.group_id == scope.group_id
                    and business.company_id == scope.company_id
                )

        assignments = tuple(sorted(
            (item for item in self.assignments.values() if item.employee_id == actor_id),
            key=lambda item: item.assignment_id,
        ))
        role_ids = {item.role_id for item in assignments}
        roles = tuple(self.roles[item] for item in sorted(role_ids) if item in self.roles)
        department_ids = frozenset(self.departments)
        role_permissions = tuple(sorted(
            (item for item in self.role_permissions.values()
             if item.role_id in role_ids and item.permission == permission),
            key=lambda item: item.mapping_id,
        ))
        scoped_grants = tuple(sorted(
            (item for item in self.scoped_grants.values()
             if item.subject_id == actor_id and item.permission == permission),
            key=lambda item: item.grant_id,
        ))
        legacy_grants = tuple(sorted(
            (item for item in self.grants.values()
             if scope.business_id is not None
             and item.subject_id == actor_id
             and item.permission == permission
             and item.business_id == scope.business_id),
            key=lambda item: item.grant_id,
        ))
        identity = next(
            (item for item in self.identities.values() if item.employee_id == actor_id),
            None,
        )
        scope_key = (
            f"business:{scope.business_id}" if scope.business_id is not None
            else f"company:{scope.company_id}" if scope.company_id is not None
            else f"group:{scope.group_id}"
        )
        owner_approval_exists = any(
            item.action == permission and item.scope_key == scope_key
            and item.approver_id == owner_id and item.approved
            for item in self.approvals.values()
        )
        return ScopeAuthorizationSnapshot(
            scope_exists=scope_exists,
            permission_definition=self.permission_catalog.get(permission),
            employee_exists=actor_id in self.employees,
            assignments=assignments,
            roles=roles,
            department_ids=department_ids,
            role_permissions=role_permissions,
            scoped_grants=scoped_grants,
            legacy_grants=legacy_grants,
            identity=identity,
            owner_approval_exists=owner_approval_exists,
        )

    def get_group(self, group_id: str) -> Group | None:
        return self.groups.get(group_id)

    def get_company(self, company_id: str) -> Company | None:
        return self.companies.get(company_id)

    def get_employee(self, employee_id: str) -> Employee | None:
        return self.employees.get(employee_id)

    def get_permission_definition(self, permission_id: str) -> PermissionDefinition | None:
        return self.permission_catalog.get(permission_id)

    def get_scoped_grant(self, grant_id: str) -> ScopedPermissionGrant | None:
        return self.scoped_grants.get(grant_id)

    def get_business(self, business_id: str) -> Business | None:
        return self.businesses.get(business_id)

    def get_approval_verification_snapshot(
        self, request_id: str, *, action: str, scope_key: str, owner_id: str,
    ) -> ApprovalVerificationSnapshot:
        """Read the approval facts used by the provider-usage gate as one snapshot."""
        return ApprovalVerificationSnapshot(
            request=self.approval_requests.get(request_id),
            approval=self.approvals.get(f"approval:{request_id}"),
            permission=self.permission_catalog.get(action),
            authority_rules=tuple(
                rule for rule in self.authority_rules.values()
                if rule.action == action and rule.scope_key == scope_key
            ),
            owner_employee_ids=frozenset(
                identity.employee_id for identity in self.identities.values()
                if identity.identity_id == owner_id
            ),
        )

    def add_grant(self, grant: PermissionGrant) -> None:
        if not is_valid_permission_id(grant.permission):
            from .errors import InvalidRecordError
            raise InvalidRecordError("Permission identifier is invalid")
        self._add(self.grants, grant.grant_id, grant)

    def add_scoped_grant(self, grant: ScopedPermissionGrant) -> None:
        if not is_valid_permission_id(grant.permission):
            from .errors import InvalidRecordError
            raise InvalidRecordError("Permission identifier is invalid")
        self._add(self.scoped_grants, grant.grant_id, grant)

    def revoke_scoped_grant(self, grant_id: str) -> None:
        from dataclasses import replace
        from .errors import RecordNotFoundError
        grant = self.scoped_grants.get(grant_id)
        if grant is None:
            raise RecordNotFoundError(f"Scoped permission grant not found: {grant_id}")
        self.scoped_grants[grant_id] = replace(grant, active=False)

    def add_permission_definition(self, definition: PermissionDefinition) -> None:
        if not is_valid_permission_id(definition.permission_id):
            from .errors import InvalidRecordError
            raise InvalidRecordError("Permission identifier is invalid")
        self._add(self.permission_catalog, definition.permission_id, definition)

    def update_permission_definition(self, definition: PermissionDefinition) -> None:
        if not is_valid_permission_id(definition.permission_id):
            from .errors import InvalidRecordError
            raise InvalidRecordError("Permission identifier is invalid")
        if definition.permission_id not in self.permission_catalog:
            from .errors import RecordNotFoundError
            raise RecordNotFoundError(f"Permission not found: {definition.permission_id}")
        self.permission_catalog[definition.permission_id] = definition

    def add_authority_rule(self, rule: ApprovalAuthorityRule) -> None:
        self._add(self.authority_rules, rule.rule_id, rule)

    def update_authority_rule(self, rule: ApprovalAuthorityRule) -> None:
        if rule.rule_id not in self.authority_rules:
            from .errors import RecordNotFoundError
            raise RecordNotFoundError(f"Authority rule not found: {rule.rule_id}")
        self.authority_rules[rule.rule_id] = rule

    def add_role_permission(self, mapping: RolePermissionGrant) -> None:
        if not is_valid_permission_id(mapping.permission):
            from .errors import InvalidRecordError
            raise InvalidRecordError("Permission identifier is invalid")
        self._add(self.role_permissions, mapping.mapping_id, mapping)

    def revoke_role_permission(self, mapping_id: str) -> None:
        from dataclasses import replace
        from .errors import RecordNotFoundError
        mapping = self.role_permissions.get(mapping_id)
        if mapping is None:
            raise RecordNotFoundError(f"Role permission mapping not found: {mapping_id}")
        self.role_permissions[mapping_id] = replace(mapping, active=False)

    def revoke_grant(self, grant_id: str) -> None:
        from dataclasses import replace
        from .errors import RecordNotFoundError
        grant = self.grants.get(grant_id)
        if grant is None:
            raise RecordNotFoundError(f"Grant not found: {grant_id}")
        self.grants[grant_id] = replace(grant, active=False)

    def add_approval_request(self, request: ApprovalRequest) -> None:
        self._add(self.approval_requests, request.request_id, request)

    def update_approval_request(self, request: ApprovalRequest) -> None:
        from .errors import RecordNotFoundError
        if request.request_id not in self.approval_requests:
            raise RecordNotFoundError(f"Approval request not found: {request.request_id}")
        self.approval_requests[request.request_id] = request

    def add_provider_usage_overrun_approval(self, artifact: ProviderUsageOverrunApproval) -> None:
        from .errors import InvalidRecordError, RecordNotFoundError
        request = self.approval_requests.get(artifact.approval_request_id)
        if request is None:
            raise RecordNotFoundError("Bound approval request does not exist")
        if request.action != USAGE_OVERRUN_APPROVAL_ACTION:
            raise InvalidRecordError("Artifact must bind the exact provider usage-overrun approval action")
        if ApprovalRequestStatus(request.status) != ApprovalRequestStatus.DRAFT:
            raise InvalidRecordError("Usage-overrun artifact must be attached to a Draft approval request")
        if request.scope_key != f"business:{artifact.business_id}":
            raise InvalidRecordError("Usage-overrun artifact Business scope differs from approval request")
        business = self.businesses.get(artifact.business_id)
        if business is None:
            raise RecordNotFoundError("Usage-overrun artifact Business does not exist")
        if business.group_id != artifact.group_id or business.company_id != artifact.company_id:
            raise InvalidRecordError("Usage-overrun artifact Group/Company hierarchy does not match Business")
        if artifact.state != UsageOverrunApprovalState.PENDING:
            raise InvalidRecordError("New usage-overrun artifacts must start Pending")
        self._add(self.provider_usage_overrun_approvals, artifact.artifact_id, artifact)

    def update_provider_usage_overrun_approval(self, artifact: ProviderUsageOverrunApproval) -> None:
        from .errors import InvalidRecordError, RecordNotFoundError
        current = self.provider_usage_overrun_approvals.get(artifact.artifact_id)
        if current is None:
            raise RecordNotFoundError(f"Usage-overrun approval not found: {artifact.artifact_id}")
        immutable = tuple(
            field for field in current.__dataclass_fields__
            if field not in {"state", "revoked_at", "revocation_reason"}
        )
        if any(getattr(current, field) != getattr(artifact, field) for field in immutable):
            raise InvalidRecordError("Usage-overrun approval binding and financial terms are immutable")
        allowed = (
            current.state == UsageOverrunApprovalState.PENDING
            and artifact.state == UsageOverrunApprovalState.APPROVED
        ) or (
            current.state == UsageOverrunApprovalState.APPROVED
            and artifact.state == UsageOverrunApprovalState.REVOKED
        )
        if not allowed:
            raise InvalidRecordError("Invalid usage-overrun approval state transition")
        if current.state == UsageOverrunApprovalState.PENDING:
            request = self.approval_requests.get(current.approval_request_id)
            approval = self.approvals.get(f"approval:{current.approval_request_id}")
            permission = self.permission_catalog.get(USAGE_OVERRUN_APPROVAL_ACTION)
            rule = next((
                item for item in self.authority_rules.values()
                if item.action == USAGE_OVERRUN_APPROVAL_ACTION
                and item.scope_key == f"business:{current.business_id}"
                and AuthorityRuleStatus(item.status) == AuthorityRuleStatus.ACTIVE
            ), None)
            if (
                request is None
                or ApprovalRequestStatus(request.status) != ApprovalRequestStatus.APPROVED
                or request.action != USAGE_OVERRUN_APPROVAL_ACTION
                or request.approver_id is None
                or request.reviewer_outcome != "approved"
                or not request.reviewer_id
                or request.reviewer_id in {request.requester_id, request.preparer_id, request.approver_id}
                or approval is None
                or approval.approved is not True
                or approval.action != request.action
                or approval.scope_key != request.scope_key
                or approval.approver_id != request.approver_id
                or permission is None
                or PermissionStatus(permission.status) != PermissionStatus.ACTIVE
                or permission.owner_reserved is not True
                or rule is None
                or rule.approver_type != "OWNER_ONLY"
                or not rule.independent_review_required
            ):
                raise InvalidRecordError("Artifact can only activate after a valid Foundation Owner approval")
        self.provider_usage_overrun_approvals[artifact.artifact_id] = artifact

    def add_approval(self, approval: ApprovalRecord) -> None:
        self._add(self.approvals, approval.approval_id, approval)

    def add_evidence_record(self, record: EvidenceRecord) -> None:
        self._add(self.evidence_records, record.evidence_id, record)

    @staticmethod
    def _validate_evidence_record_update(current: EvidenceRecord, updated: EvidenceRecord) -> None:
        """Keep source/content identity immutable; only verification state may evolve."""
        from .errors import InvalidRecordError
        immutable_fields = (
            "evidence_id", "evidence_ref", "resource_type", "resource_id",
            "filename", "declared_media_type", "size_bytes", "sha256",
            "storage_key", "uploaded_by", "created_at",
        )
        if any(getattr(current, field) != getattr(updated, field) for field in immutable_fields):
            raise InvalidRecordError(
                "Evidence identity, source, uploader and content digest metadata are immutable"
            )

    def update_evidence_record(self, record: EvidenceRecord) -> None:
        from .errors import RecordNotFoundError
        current = self.evidence_records.get(record.evidence_id)
        if current is None:
            raise RecordNotFoundError(f"Evidence record not found: {record.evidence_id}")
        self._validate_evidence_record_update(current, record)
        self.evidence_records[record.evidence_id] = record

    def append_audit(self, event: AuditEvent) -> None:
        if any(existing.event_id == event.event_id for existing in self.audit_events):
            from .errors import DuplicateRecordError
            raise DuplicateRecordError(f"Audit event already exists: {event.event_id}")
        self.audit_events.append(event)

    def lookup_audit_event(self, expected: AuditEvent) -> AuditEventLookupResult:
        matches = [event for event in self.audit_events if event.event_id == expected.event_id]
        if not matches:
            return AuditEventLookupResult(
                AuditEventLookupStatus.NOT_FOUND_COMPLETE, expected.event_id,
                result_code="REFERENCE_NOT_FOUND_COMPLETE",
            )
        if len(matches) != 1 or any(
            getattr(matches[0], key) != getattr(expected, key)
            for key in AUDIT_EVENT_IMMUTABLE_FIELDS
        ):
            return AuditEventLookupResult(
                AuditEventLookupStatus.FOUND_CONFLICT, expected.event_id,
                event=matches[0], result_code="EVENT_ID_CONTENT_CONFLICT",
            )
        return AuditEventLookupResult(
            AuditEventLookupStatus.FOUND_EXACT, expected.event_id,
            event=matches[0], result_code="EXACT_MATCH",
        )

    def append_audit_once(self, event: AuditEvent) -> AuditAppendReceipt:
        fingerprint = audit_event_content_sha256(event) if isinstance(event, AuditEvent) else ""
        if not isinstance(event, AuditEvent) or not event.event_id:
            return AuditAppendReceipt(
                AuditAppendStatus.REJECTED, getattr(event, "event_id", ""),
                fingerprint, "PREWRITE_VALIDATION_REJECTED",
            )
        current = self.lookup_audit_event(event)
        if current.status is AuditEventLookupStatus.FOUND_EXACT:
            return AuditAppendReceipt(AuditAppendStatus.COMMITTED, event.event_id, fingerprint, "ALREADY_COMMITTED")
        if current.status is AuditEventLookupStatus.FOUND_CONFLICT:
            return AuditAppendReceipt(AuditAppendStatus.CONFLICT, event.event_id, fingerprint, "EVENT_ID_CONTENT_CONFLICT")
        try:
            self.append_audit(event)
            return AuditAppendReceipt(AuditAppendStatus.COMMITTED, event.event_id, fingerprint, "COMMITTED_INSERTED")
        except Exception:
            current = self.lookup_audit_event(event)
            if current.status is AuditEventLookupStatus.FOUND_EXACT:
                return AuditAppendReceipt(AuditAppendStatus.COMMITTED, event.event_id, fingerprint, "ACK_LOSS_CONFIRMED")
            if current.status is AuditEventLookupStatus.FOUND_CONFLICT:
                return AuditAppendReceipt(AuditAppendStatus.CONFLICT, event.event_id, fingerprint, "EVENT_ID_CONTENT_CONFLICT")
            return AuditAppendReceipt(AuditAppendStatus.UNKNOWN, event.event_id, fingerprint, "COMMIT_OUTCOME_UNKNOWN")

    def list_audit_events(
        self, *, correlation_id: str | None = None,
        resource_type: str | None = None, resource_id: str | None = None,
    ) -> tuple[AuditEvent, ...]:
        """Return matching audit events in stable chronological order."""
        events = self.audit_events
        if correlation_id is not None:
            events = [event for event in events if event.correlation_id == correlation_id]
        if resource_type is not None:
            events = [event for event in events if event.resource_type == resource_type]
        if resource_id is not None:
            events = [event for event in events if event.resource_id == resource_id]
        return tuple(sorted(events, key=lambda event: event.occurred_at))

    def add_decision(self, record) -> None:
        self._add(self.decisions, record.decision_id, record)

    def update_decision(self, record) -> None:
        from .errors import RecordNotFoundError
        if record.decision_id not in self.decisions:
            raise RecordNotFoundError(f"Decision not found: {record.decision_id}")
        self.decisions[record.decision_id] = record

    def add_policy(self, record) -> None:
        self._add(self.policies, record.policy_id, record)

    def update_policy(self, record) -> None:
        from .errors import RecordNotFoundError
        if record.policy_id not in self.policies:
            raise RecordNotFoundError(f"Policy not found: {record.policy_id}")
        self.policies[record.policy_id] = record


    def get_evidence_record(self, evidence_id: str) -> EvidenceRecord | None:
        return self.evidence_records.get(evidence_id)

    def get_decision(self, decision_id: str):
        return self.decisions.get(decision_id)

    def get_policy(self, policy_id: str):
        return self.policies.get(policy_id)

    def list_owner_employee_ids(self, owner_identity_id: str) -> frozenset[str]:
        return frozenset(
            identity.employee_id for identity in self.identities.values()
            if identity.identity_id == owner_identity_id
        )


    def get_provider_usage_overrun_approval(self, artifact_id: str) -> ProviderUsageOverrunApproval | None:
        return self.provider_usage_overrun_approvals.get(artifact_id)


    def get_legal_entity(self, legal_entity_id: str) -> LegalEntity | None:
        return self.legal_entities.get(legal_entity_id)

    def get_department(self, department_id: str) -> Department | None:
        return self.departments.get(department_id)

    def get_role(self, role_id: str) -> JobRole | None:
        return self.roles.get(role_id)

    def get_assignment(self, assignment_id: str) -> Assignment | None:
        return self.assignments.get(assignment_id)

    def get_identity(self, identity_id: str) -> PrincipalIdentity | None:
        return self.identities.get(identity_id)

    def list_identities(self, *, employee_id: str | None = None) -> tuple[PrincipalIdentity, ...]:
        values = self.identities.values()
        if employee_id is not None:
            values = (item for item in values if item.employee_id == employee_id)
        return tuple(sorted(values, key=lambda item: item.identity_id))


    def get_approval_request(self, request_id: str) -> ApprovalRequest | None:
        return self.approval_requests.get(request_id)

    def list_evidence_records(
        self, *, resource_type: str | None = None, resource_id: str | None = None,
    ) -> tuple[EvidenceRecord, ...]:
        records = self.evidence_records.values()
        if resource_type is not None:
            records = (item for item in records if item.resource_type == resource_type)
        if resource_id is not None:
            records = (item for item in records if item.resource_id == resource_id)
        return tuple(sorted(records, key=lambda item: item.evidence_id))


    def get_evidence_record_by_ref(self, evidence_ref: str) -> EvidenceRecord | None:
        return next((item for item in self.evidence_records.values()
                     if item.evidence_ref == evidence_ref), None)

    def get_authority_rule(self, rule_id: str) -> ApprovalAuthorityRule | None:
        return self.authority_rules.get(rule_id)

    def list_authority_rules(
        self, *, action: str | None = None, scope_key: str | None = None,
    ) -> tuple[ApprovalAuthorityRule, ...]:
        values = self.authority_rules.values()
        if action is not None:
            values = (item for item in values if item.action == action)
        if scope_key is not None:
            values = (item for item in values if item.scope_key == scope_key)
        return tuple(sorted(values, key=lambda item: item.rule_id))

    def get_role_permission(self, mapping_id: str) -> RolePermissionGrant | None:
        return self.role_permissions.get(mapping_id)

    def list_assignments(
        self, *, employee_id: str | None = None, role_id: str | None = None,
    ) -> tuple[Assignment, ...]:
        values = self.assignments.values()
        if employee_id is not None:
            values = (item for item in values if item.employee_id == employee_id)
        if role_id is not None:
            values = (item for item in values if item.role_id == role_id)
        return tuple(sorted(values, key=lambda item: item.assignment_id))

    def get_permission_grant(self, grant_id: str) -> PermissionGrant | None:
        return self.grants.get(grant_id)

    def list_permission_grants(
        self, *, subject_id: str | None = None, permission: str | None = None,
        business_id: str | None = None,
    ) -> tuple[PermissionGrant, ...]:
        values = self.grants.values()
        if subject_id is not None:
            values = (item for item in values if item.subject_id == subject_id)
        if permission is not None:
            values = (item for item in values if item.permission == permission)
        if business_id is not None:
            values = (item for item in values if item.business_id == business_id)
        return tuple(sorted(values, key=lambda item: item.grant_id))

    def list_approvals(self, *, scope_key: str | None = None) -> tuple[ApprovalRecord, ...]:
        values = self.approvals.values()
        if scope_key is not None:
            values = (item for item in values if item.scope_key == scope_key)
        return tuple(sorted(values, key=lambda item: item.approval_id))

    def get_provider_usage_overrun_approval_by_request(
        self, request_id: str,
    ) -> ProviderUsageOverrunApproval | None:
        matches = [item for item in self.provider_usage_overrun_approvals.values()
                   if item.approval_request_id == request_id]
        if len(matches) > 1:
            raise ValueError("Approval request cannot bind multiple provider usage-overrun artifacts")
        return matches[0] if matches else None


    def list_scoped_grants(
        self, *, subject_id: str | None = None, permission: str | None = None,
    ) -> tuple[ScopedPermissionGrant, ...]:
        values = self.scoped_grants.values()
        if subject_id is not None:
            values = (item for item in values if item.subject_id == subject_id)
        if permission is not None:
            values = (item for item in values if item.permission == permission)
        return tuple(sorted(values, key=lambda item: item.grant_id))

    def list_role_permissions(
        self, *, role_id: str | None = None, permission: str | None = None,
    ) -> tuple[RolePermissionGrant, ...]:
        values = self.role_permissions.values()
        if role_id is not None:
            values = (item for item in values if item.role_id == role_id)
        if permission is not None:
            values = (item for item in values if item.permission == permission)
        return tuple(sorted(values, key=lambda item: item.mapping_id))


    def list_companies(self, group_id: str) -> tuple[Company, ...]:
        return tuple(sorted(
            (item for item in self.companies.values() if item.group_id == group_id),
            key=lambda item: item.company_id,
        ))

    def list_businesses(
        self, *, group_id: str | None = None, company_id: str | None = None,
    ) -> tuple[Business, ...]:
        values = self.businesses.values()
        if group_id is not None:
            values = (item for item in values if item.group_id == group_id)
        if company_id is not None:
            values = (item for item in values if item.company_id == company_id)
        return tuple(sorted(values, key=lambda item: item.business_id))


    def list_roles(self, *, title: str | None = None) -> tuple[JobRole, ...]:
        values = self.roles.values()
        if title is not None:
            normalized = title.casefold()
            values = (item for item in values if item.title.casefold() == normalized)
        return tuple(sorted(values, key=lambda item: item.role_id))
