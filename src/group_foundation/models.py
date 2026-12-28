"""Core domain records. These are data models, not persistence implementations."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class IdentityStatus(StrEnum):
    PLANNED = "planned"
    PROVISIONED = "provisioned"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REVOKED = "revoked"


class AssignmentStatus(StrEnum):
    DRAFT = "draft"
    ASSIGNED = "assigned"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    PENDING_REVIEW = "pending_review"
    PENDING_APPROVAL = "pending_approval"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class Scope:
    group_id: str
    company_id: str | None = None
    business_id: str | None = None


@dataclass(frozen=True, slots=True)
class Group:
    group_id: str
    name: str


@dataclass(frozen=True, slots=True)
class Company:
    company_id: str
    group_id: str
    name: str
    operating_status: str = "planned"


@dataclass(frozen=True, slots=True)
class Business:
    business_id: str
    group_id: str
    company_id: str
    name: str
    operating_status: str = "planned"


@dataclass(frozen=True, slots=True)
class LegalEntity:
    legal_entity_id: str
    company_id: str
    registered_name: str
    jurisdiction: str
    registration_evidence_ref: str


@dataclass(frozen=True, slots=True)
class Department:
    department_id: str
    name: str


@dataclass(frozen=True, slots=True)
class Employee:
    employee_id: str
    name: str
    workforce_type: str = "virtual"


@dataclass(frozen=True, slots=True)
class JobRole:
    role_id: str
    title: str
    department_id: str | None


@dataclass(frozen=True, slots=True)
class PrincipalIdentity:
    identity_id: str
    employee_id: str
    principal_type: str = "virtual_agent"
    status: IdentityStatus = IdentityStatus.PLANNED


@dataclass(frozen=True, slots=True)
class ReportingRelationship:
    relationship_id: str
    manager_employee_id: str
    report_employee_id: str
    group_id: str
    relationship_type: str = "reports_to"
    active: bool = True


@dataclass(frozen=True, slots=True)
class Assignment:
    assignment_id: str
    employee_id: str
    role_id: str
    scope: Scope
    status: AssignmentStatus = AssignmentStatus.DRAFT


@dataclass(frozen=True, slots=True)
class RolePermissionGrant:
    """Owner-approved permission mapping for a role within an explicit scope."""
    mapping_id: str
    role_id: str
    permission: str
    scope: Scope
    approved_by: str
    active: bool = True


class PermissionStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    RETIRED = "retired"


@dataclass(frozen=True, slots=True)
class PermissionDefinition:
    """Governed catalogue entry; registration alone never grants access."""
    permission_id: str
    description: str
    owner_reserved: bool
    status: PermissionStatus
    approved_by: str


class AuthorityRuleStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    RETIRED = "retired"


@dataclass(frozen=True, slots=True)
class ApprovalAuthorityRule:
    """Scoped approval rule; this increment supports explicit Owner-only authority."""
    rule_id: str
    action: str
    scope_key: str
    approver_type: str
    independent_review_required: bool  # Legacy compatibility metadata; non-authoritative under DEC-AUTH-005.
    status: AuthorityRuleStatus
    approved_by: str


class ApprovalRequestStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    REVIEWED = "reviewed"
    APPROVED = "approved"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class EvidenceStatus(StrEnum):
    STORED_UNVERIFIED = "stored_unverified"
    INTEGRITY_VERIFIED = "integrity_verified"
    INTEGRITY_FAILED = "integrity_failed"


@dataclass(frozen=True, slots=True)
class EvidenceRecord:
    """Immutable evidence metadata; content remains in an injected storage adapter."""

    evidence_id: str
    evidence_ref: str
    resource_type: str
    resource_id: str
    filename: str
    declared_media_type: str
    size_bytes: int
    sha256: str
    storage_key: str
    uploaded_by: str
    status: EvidenceStatus
    created_at: str
    verified_at: str | None = None
    verification_note: str = ""
