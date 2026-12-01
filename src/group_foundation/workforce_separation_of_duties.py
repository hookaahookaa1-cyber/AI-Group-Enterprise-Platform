"""Deterministic, read-only Foundation evaluator for workforce separation of duties.

The policy is explicit and evidence-backed: only exact, approved incompatible
role pairs are evaluated. No fuzzy role matching or inferred conflicts occur.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
import json
from typing import Callable, Protocol

from group_foundation.models import (
    ApprovalRequestStatus, AssignmentStatus, AuthorityRuleStatus,
    EvidenceStatus, PermissionStatus, Scope,
)


SOD_EVIDENCE_MEDIA_TYPE = "application/vnd.ai-group.sod-assessment+json"
SOD_POLICY_APPROVAL_ACTION = "foundation.sod.policy.approve"


class FoundationSeparationOfDutiesError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class SeparationOfDutiesResult:
    clear: bool
    evidence_ref: str
    policy_ref: str | None = None


@dataclass(frozen=True, slots=True)
class SeparationOfDutiesPolicy:
    """Immutable policy payload; approval is resolved from Foundation workflow state."""

    policy_id: str
    version: str
    group_id: str
    incompatible_role_pairs: tuple[tuple[str, str], ...]
    approval_request_id: str
    approval_evidence_ref: str

    def __post_init__(self) -> None:
        for name in ("policy_id", "version", "group_id", "approval_request_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.approval_evidence_ref, str) or not self.approval_evidence_ref.startswith("evidence://"):
            raise ValueError("SoD policy requires a registered approval evidence reference")
        normalized = []
        for pair in self.incompatible_role_pairs:
            if not isinstance(pair, tuple) or len(pair) != 2:
                raise ValueError("Each incompatible role pair must contain exactly two role IDs")
            left, right = pair
            if not all(isinstance(item, str) and item.strip() for item in pair):
                raise ValueError("Incompatible role IDs must be non-empty")
            if left == right:
                raise ValueError("A role cannot be configured as incompatible with itself")
            normalized.append(tuple(sorted((left, right))))
        if len(set(normalized)) != len(normalized):
            raise ValueError("Duplicate incompatible role pairs are not allowed")

    def canonical_content(self) -> bytes:
        """Return the exact canonical policy payload that must be registered as evidence."""
        payload = {
            "policy_id": self.policy_id,
            "version": self.version,
            "group_id": self.group_id,
            "incompatible_role_pairs": [
                list(pair) for pair in sorted(
                    tuple(sorted(pair)) for pair in self.incompatible_role_pairs
                )
            ],
        }
        return json.dumps(
            payload, sort_keys=True, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")

    def content_sha256(self) -> str:
        return sha256(self.canonical_content()).hexdigest()


class FoundationSeparationOfDutiesPolicyVerifier:
    """Verify the exact policy payload against Foundation's current Owner approval."""

    def __init__(self, repository, *, owner_id: str,
                 evidence_integrity_verifier: Callable[[str], bool]) -> None:
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("A configured Owner principal ID is required")
        if not callable(evidence_integrity_verifier):
            raise ValueError("A live Foundation evidence integrity verifier is required")
        self.repository = repository
        self.owner_id = owner_id
        self.evidence_integrity_verifier = evidence_integrity_verifier

    def verify(self, policy: SeparationOfDutiesPolicy) -> bool:
        scope_key = f"group:{policy.group_id}"
        snapshot = self.repository.get_approval_verification_snapshot(
            policy.approval_request_id,
            action=SOD_POLICY_APPROVAL_ACTION,
            scope_key=scope_key,
            owner_id=self.owner_id,
        )
        request, approval = snapshot.request, snapshot.approval
        if request is None or approval is None:
            return False
        rule = next((
            item for item in snapshot.authority_rules
            if AuthorityRuleStatus(item.status) == AuthorityRuleStatus.ACTIVE
        ), None)
        permission = snapshot.permission
        if not (
            ApprovalRequestStatus(request.status) == ApprovalRequestStatus.APPROVED
            and request.action == SOD_POLICY_APPROVAL_ACTION
            and request.scope_key == scope_key
            and request.approver_id == self.owner_id
            and request.reviewer_outcome == "approved"
            and bool(request.reviewer_id)
            and request.reviewer_id not in {
                request.requester_id, request.preparer_id, self.owner_id,
            }
            and request.preparer_id != self.owner_id
            and request.requester_id != self.owner_id
            and request.preparer_id not in snapshot.owner_employee_ids
            and request.reviewer_id not in snapshot.owner_employee_ids
            and request.requester_id not in snapshot.owner_employee_ids
            and approval.action == request.action
            and approval.scope_key == request.scope_key
            and approval.approver_id == self.owner_id
            and approval.approved is True
            and approval.preparer_id == request.preparer_id
            and approval.reviewer_id == request.reviewer_id
            and permission is not None
            and PermissionStatus(permission.status) == PermissionStatus.ACTIVE
            and permission.owner_reserved is True
            and rule is not None
            and rule.approver_type == "OWNER_ONLY"
            and rule.independent_review_required is True
            and SOD_POLICY_APPROVAL_ACTION in self.repository.permission_catalog
        ):
            return False

        if policy.approval_evidence_ref not in request.evidence_refs:
            return False
        records = [
            item for item in self.repository.evidence_records.values()
            if item.evidence_ref == policy.approval_evidence_ref
        ]
        if len(records) != 1:
            return False
        evidence = records[0]
        return (
            evidence.status == EvidenceStatus.INTEGRITY_VERIFIED
            and evidence.verified_at is not None
            and evidence.resource_type == "approval_request"
            and evidence.resource_id == request.request_id
            and evidence.uploaded_by == request.requester_id
            and evidence.sha256 == policy.content_sha256()
            and self.evidence_integrity_verifier(evidence.evidence_id) is True
        )


class SoDPolicyReader(Protocol):
    connection: object

    def get_latest_approved(
        self, policy_id: str, *, group_id: str,
    ) -> SeparationOfDutiesPolicy: ...


class EmployeeSoDEvidenceResolver(Protocol):
    def resolve(self, *, employee_id: str, scope: Scope) -> str:
        """Return an existing employee-scoped integrity-verified SoD evidence ref."""
        ...


class FoundationEmployeeSoDEvidenceResolver:
    """Resolve one unambiguous, verified employee SoD assessment evidence record."""

    def __init__(self, repository, *,
                 evidence_integrity_verifier: Callable[[str], bool]) -> None:
        if not callable(evidence_integrity_verifier):
            raise ValueError("A live Foundation evidence integrity verifier is required")
        self.repository = repository
        self.evidence_integrity_verifier = evidence_integrity_verifier

    def resolve(self, *, employee_id: str, scope: Scope) -> str:
        matches = [
            record for record in self.repository.evidence_records.values()
            if record.resource_type == "employee"
            and record.resource_id == employee_id
            and record.declared_media_type == SOD_EVIDENCE_MEDIA_TYPE
            and record.status == EvidenceStatus.INTEGRITY_VERIFIED
            and bool(record.verified_at)
        ]
        if len(matches) != 1:
            raise FoundationSeparationOfDutiesError(
                "Exactly one integrity-verified employee SoD assessment evidence record is required"
            )
        if self.evidence_integrity_verifier(matches[0].evidence_id) is not True:
            raise FoundationSeparationOfDutiesError(
                "Employee SoD assessment evidence failed live integrity verification"
            )
        return matches[0].evidence_ref


class FoundationSeparationOfDutiesEvaluator:
    """Evaluate current active assignments against one approved exact-role policy.

    A conflict is reported, not silently waived. The evaluator is read-only and
    requires an existing evidence record for the employee-specific assessment.
    """

    ACTIVE_ASSIGNMENT_STATUSES = frozenset({
        AssignmentStatus.ASSIGNED,
        AssignmentStatus.ACCEPTED,
        AssignmentStatus.IN_PROGRESS,
        AssignmentStatus.PENDING_REVIEW,
        AssignmentStatus.PENDING_APPROVAL,
    })

    def __init__(self, *, repository, policy_repository: SoDPolicyReader,
                 policy_id: str, group_id: str, owner_id: str,
                 evidence_integrity_verifier: Callable[[str], bool],
                 evidence_resolver: EmployeeSoDEvidenceResolver | None = None) -> None:
        if repository is None or not all(hasattr(repository, name) for name in (
            "assignments", "groups", "companies", "businesses", "evidence_records",
        )):
            raise TypeError("Foundation RegistryRepository is required")
        if not isinstance(policy_id, str) or not policy_id.strip():
            raise ValueError("A persisted SoD policy ID is required")
        if not isinstance(group_id, str) or not group_id.strip():
            raise ValueError("A policy Group ID is required")
        if not callable(getattr(policy_repository, "get_latest_approved", None)):
            raise TypeError("A persisted SoD policy repository is required")
        foundation_connection = getattr(repository, "connection", None)
        policy_connection = getattr(policy_repository, "connection", None)
        if foundation_connection is not None and policy_connection is not foundation_connection:
            raise ValueError("SoD policy and Foundation repositories must share one transaction connection")
        self.repository = repository
        self.policy_repository = policy_repository
        self.policy_id = policy_id
        self.group_id = group_id
        self.owner_id = owner_id
        if not callable(evidence_integrity_verifier):
            raise ValueError("A live Foundation evidence integrity verifier is required")
        self.evidence_integrity_verifier = evidence_integrity_verifier
        self.evidence_resolver = evidence_resolver or FoundationEmployeeSoDEvidenceResolver(
            repository, evidence_integrity_verifier=evidence_integrity_verifier,
        )
        self.policy_verifier = FoundationSeparationOfDutiesPolicyVerifier(
            repository, owner_id=owner_id,
            evidence_integrity_verifier=evidence_integrity_verifier,
        )
        self._current_policy()

    def _current_policy(self) -> SeparationOfDutiesPolicy:
        try:
            policy = self.policy_repository.get_latest_approved(
                self.policy_id, group_id=self.group_id,
            )
        except Exception as exc:
            raise FoundationSeparationOfDutiesError(
                "Latest persisted SoD policy is missing or not APPROVED"
            ) from exc
        if not self.policy_verifier.verify(policy):
            raise FoundationSeparationOfDutiesError(
                "Latest SoD policy is not bound to a current, exact Foundation Owner approval"
            )
        return policy

    @staticmethod
    def _scope_overlaps(left: Scope, right: Scope) -> bool:
        if left.group_id != right.group_id:
            return False
        for field in ("company_id", "business_id"):
            a, b = getattr(left, field), getattr(right, field)
            if a is not None and b is not None and a != b:
                return False
        return True

    def verify(self, *, employee_id: str, role_id: str, scope: Scope) -> SeparationOfDutiesResult:
        policy = self._current_policy()
        if not isinstance(scope, Scope) or scope.group_id != policy.group_id:
            raise FoundationSeparationOfDutiesError("SoD policy does not cover the exact candidate Group")
        if scope.company_id not in self.repository.companies or scope.business_id not in self.repository.businesses:
            raise FoundationSeparationOfDutiesError("SoD candidate Company/Business scope does not exist")
        company = self.repository.companies[scope.company_id]
        business = self.repository.businesses[scope.business_id]
        if company.group_id != scope.group_id or business.group_id != scope.group_id or business.company_id != scope.company_id:
            raise FoundationSeparationOfDutiesError("SoD candidate Group/Company/Business scope is inconsistent")

        evidence_ref = self.evidence_resolver.resolve(employee_id=employee_id, scope=scope)
        normalized_pairs = {
            tuple(sorted(pair)) for pair in policy.incompatible_role_pairs
        }
        conflicts = []
        for assignment in self.repository.assignments.values():
            if assignment.employee_id != employee_id:
                continue
            if AssignmentStatus(assignment.status) not in self.ACTIVE_ASSIGNMENT_STATUSES:
                continue
            if not self._scope_overlaps(assignment.scope, scope):
                continue
            if assignment.role_id == role_id:
                continue
            if tuple(sorted((role_id, assignment.role_id))) in normalized_pairs:
                conflicts.append(assignment.assignment_id)

        return SeparationOfDutiesResult(
            clear=not conflicts,
            evidence_ref=evidence_ref,
            policy_ref=f"foundation-sod-policy://{policy.policy_id}@{policy.version}",
        )
