"""Deterministic, read-only Foundation evaluator for workforce separation of duties.

The policy is explicit and evidence-backed: only exact, approved incompatible
role pairs are evaluated. No fuzzy role matching or inferred conflicts occur.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from group_foundation.models import (
    AssignmentStatus, EvidenceStatus, Scope,
)


SOD_EVIDENCE_MEDIA_TYPE = "application/vnd.ai-group.sod-assessment+json"


class FoundationSeparationOfDutiesError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class SeparationOfDutiesResult:
    clear: bool
    evidence_ref: str


@dataclass(frozen=True, slots=True)
class SeparationOfDutiesPolicy:
    policy_id: str
    version: str
    group_id: str
    incompatible_role_pairs: tuple[tuple[str, str], ...]
    approved_by: str
    approved_at: str
    approval_evidence_ref: str

    def __post_init__(self) -> None:
        for name in ("policy_id", "version", "group_id", "approved_by", "approved_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        parsed = datetime.fromisoformat(self.approved_at.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("SoD policy approval timestamp must include a timezone")
        if not isinstance(self.approval_evidence_ref, str) or not self.approval_evidence_ref.startswith("evidence://"):
            raise ValueError("SoD policy requires a persisted evidence:// approval reference")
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


class EmployeeSoDEvidenceResolver(Protocol):
    def resolve(self, *, employee_id: str, scope: Scope) -> str:
        """Return an existing employee-scoped integrity-verified SoD evidence ref."""
        ...


class FoundationEmployeeSoDEvidenceResolver:
    """Resolve one unambiguous, verified employee SoD assessment evidence record."""

    def __init__(self, repository) -> None:
        self.repository = repository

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

    def __init__(self, *, repository, policy: SeparationOfDutiesPolicy,
                 evidence_resolver: EmployeeSoDEvidenceResolver | None = None) -> None:
        if repository is None or not all(hasattr(repository, name) for name in (
            "assignments", "groups", "companies", "businesses", "evidence_records",
        )):
            raise TypeError("Foundation RegistryRepository is required")
        if not isinstance(policy, SeparationOfDutiesPolicy):
            raise TypeError("An explicit approved SeparationOfDutiesPolicy is required")
        self.repository = repository
        self.policy = policy
        self.evidence_resolver = evidence_resolver or FoundationEmployeeSoDEvidenceResolver(repository)
        self._verify_policy_approval_evidence()

    def _verify_policy_approval_evidence(self) -> None:
        matches = [
            item for item in self.repository.evidence_records.values()
            if item.evidence_ref == self.policy.approval_evidence_ref
        ]
        if len(matches) != 1:
            raise FoundationSeparationOfDutiesError("SoD policy approval evidence is missing or ambiguous")
        record = matches[0]
        if (
            record.status != EvidenceStatus.INTEGRITY_VERIFIED
            or record.resource_type != "group"
            or record.resource_id != self.policy.group_id
            or not record.verified_at
        ):
            raise FoundationSeparationOfDutiesError("SoD policy approval evidence is not integrity-verified for the policy Group")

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
        if not isinstance(scope, Scope) or scope.group_id != self.policy.group_id:
            raise FoundationSeparationOfDutiesError("SoD policy does not cover the exact candidate Group")
        if scope.company_id not in self.repository.companies or scope.business_id not in self.repository.businesses:
            raise FoundationSeparationOfDutiesError("SoD candidate Company/Business scope does not exist")
        company = self.repository.companies[scope.company_id]
        business = self.repository.businesses[scope.business_id]
        if company.group_id != scope.group_id or business.group_id != scope.group_id or business.company_id != scope.company_id:
            raise FoundationSeparationOfDutiesError("SoD candidate Group/Company/Business scope is inconsistent")

        evidence_ref = self.evidence_resolver.resolve(employee_id=employee_id, scope=scope)
        normalized_pairs = {
            tuple(sorted(pair)) for pair in self.policy.incompatible_role_pairs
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
        )
