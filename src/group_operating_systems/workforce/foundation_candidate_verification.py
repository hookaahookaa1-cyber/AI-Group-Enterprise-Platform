"""Read-only Foundation-backed candidate verification for Company Factory D09.

The adapter resolves identity and exact role assignment from the Foundation
registry. Separation-of-duties is an injected, evidence-bearing decision port;
without it, verification fails closed. No records are created or changed.
"""
from __future__ import annotations

from typing import Callable, Protocol

from group_foundation.workforce_separation_of_duties import SeparationOfDutiesResult
from group_foundation.models import (
    AssignmentStatus, EvidenceStatus, IdentityStatus, Scope,
)
from group_foundation.workforce_identity import FoundationActiveWorkforceAssignmentVerifier
from group_operating_systems.workforce.fit_assessment import (
    FoundationCandidateVerification, WorkforceFitAssessmentError,
)


class SeparationOfDutiesVerifier(Protocol):
    def verify(
        self, *, employee_id: str, role_id: str, scope: Scope,
    ) -> SeparationOfDutiesResult:
        """Return a current decision and its persisted evidence reference."""
        ...


class FoundationCandidateVerificationAdapter:
    """Resolve one candidate against exact, current Foundation records.

    Identity/assignment evidence and SoD evidence are separate persisted,
    integrity-verified employee-scoped records. The SoD verifier remains a
    mandatory independent port because Foundation currently has no canonical
    SoD evidence evaluator.
    """

    ACTIVE_ASSIGNMENT_STATUSES = frozenset({
        AssignmentStatus.ASSIGNED,
        AssignmentStatus.ACCEPTED,
        AssignmentStatus.IN_PROGRESS,
        AssignmentStatus.PENDING_REVIEW,
        AssignmentStatus.PENDING_APPROVAL,
    })

    def __init__(
        self, *, repository,
        separation_of_duties_verifier: SeparationOfDutiesVerifier,
        evidence_integrity_verifier: Callable[[str], bool] | None = None,
    ):
        required = (
            "get_employee", "get_group", "get_company", "get_business",
            "list_roles", "list_identities", "list_assignments",
            "get_evidence_record_by_ref", "get_evidence_record",
        )
        legacy = (
            "employees", "groups", "companies", "businesses",
            "roles", "identities", "assignments", "evidence_records",
        )
        has_read_ports = repository is not None and all(
            callable(getattr(repository, name, None)) for name in required
        )
        has_legacy_collections = repository is not None and all(
            hasattr(repository, name) for name in legacy
        )
        if not has_read_ports and not has_legacy_collections:
            raise TypeError("A Foundation RegistryRepository with workforce/evidence read access is required")
        if separation_of_duties_verifier is None:
            raise ValueError("An evidence-backed separation-of-duties verifier is mandatory")
        if evidence_integrity_verifier is not None and not callable(evidence_integrity_verifier):
            raise ValueError("Evidence integrity verifier must be callable")
        self.repository = repository
        self.assignment_verifier = FoundationActiveWorkforceAssignmentVerifier(repository)
        self.separation_of_duties_verifier = separation_of_duties_verifier
        self.evidence_integrity_verifier = evidence_integrity_verifier

    def _get(self, singular: str, plural: str, record_id: str):
        getter = getattr(self.repository, 'get_' + singular, None)
        if callable(getter):
            return getter(record_id)
        return getattr(self.repository, plural).get(record_id)

    def _list_roles(self, title: str):
        listing = getattr(self.repository, 'list_roles', None)
        if callable(listing):
            return listing(title=title)
        return tuple(item for item in self.repository.roles.values() if item.title.casefold() == title.casefold())

    def _list_identities(self, employee_id: str):
        listing = getattr(self.repository, 'list_identities', None)
        if callable(listing):
            return listing(employee_id=employee_id)
        return tuple(item for item in self.repository.identities.values() if item.employee_id == employee_id)

    def _list_assignments(self, employee_id: str, role_id: str):
        listing = getattr(self.repository, 'list_assignments', None)
        if callable(listing):
            return listing(employee_id=employee_id, role_id=role_id)
        return tuple(item for item in self.repository.assignments.values() if item.employee_id == employee_id and item.role_id == role_id)

    def _verified_employee_evidence(self, evidence_ref: str, employee_id: str) -> str:
        if not isinstance(evidence_ref, str) or not evidence_ref.startswith("evidence://"):
            raise WorkforceFitAssessmentError("A persisted Foundation evidence reference is required")
        getter = getattr(self.repository, "get_evidence_record_by_ref", None)
        if callable(getter):
            record = getter(evidence_ref)
        else:
            matches = [
                item for item in self.repository.evidence_records.values()
                if item.evidence_ref == evidence_ref
            ]
            if len(matches) != 1:
                raise WorkforceFitAssessmentError("Foundation verification evidence is missing or ambiguous")
            record = matches[0]
        if record is None:
            raise WorkforceFitAssessmentError("Foundation verification evidence is missing or ambiguous")
        if (
            record.status != EvidenceStatus.INTEGRITY_VERIFIED
            or record.resource_type != "employee"
            or record.resource_id != employee_id
            or not record.verified_at
        ):
            raise WorkforceFitAssessmentError("Foundation verification evidence is not integrity-verified for this employee")
        if self.evidence_integrity_verifier is not None and (
            self.evidence_integrity_verifier(record.evidence_id) is not True
        ):
            raise WorkforceFitAssessmentError("Foundation verification evidence failed live read-only integrity verification")
        return evidence_ref

    def verify(
        self, *, employee_id: str, role_title: str, scope: Scope,
        evidence_ref: str,
    ) -> FoundationCandidateVerification:
        if not isinstance(scope, Scope) or not scope.company_id or not scope.business_id:
            raise WorkforceFitAssessmentError("Exact Group/Company/Business scope is required")
        if self._get("employee", "employees", employee_id) is None:
            raise WorkforceFitAssessmentError("Foundation employee does not exist")
        group = self._get("group", "groups", scope.group_id)
        company = self._get("company", "companies", scope.company_id)
        business = self._get("business", "businesses", scope.business_id)
        if group is None or company is None or business is None:
            raise WorkforceFitAssessmentError("Foundation candidate scope does not exist")
        if company.group_id != scope.group_id or business.group_id != scope.group_id or business.company_id != scope.company_id:
            raise WorkforceFitAssessmentError("Foundation Group/Company/Business scope is inconsistent")

        role_matches = self._list_roles(role_title)
        if len(role_matches) != 1:
            raise WorkforceFitAssessmentError("Prepared role title must resolve to exactly one Foundation role")
        role = role_matches[0]

        identities = self._list_identities(employee_id)
        if len(identities) != 1:
            raise WorkforceFitAssessmentError("Candidate must have exactly one Foundation principal identity")
        identity = identities[0]
        identity_active = IdentityStatus(identity.status) == IdentityStatus.ACTIVE

        # Reuse the established Foundation verifier, then tighten its
        # scope-covering semantics to an exact Company/Business assignment.
        verifier_ok = self.assignment_verifier.has_active_assignment(
            employee_id, scope=scope, allowed_role_ids=(role.role_id,),
        )
        exact_assignments = [
            assignment for assignment in self._list_assignments(employee_id, role.role_id)
            if AssignmentStatus(assignment.status) in self.ACTIVE_ASSIGNMENT_STATUSES
            and assignment.scope == scope
        ]
        assignment_active = verifier_ok and len(exact_assignments) == 1 and identity_active
        assignment_ref = exact_assignments[0].assignment_id if len(exact_assignments) == 1 else None

        verified_ref = self._verified_employee_evidence(evidence_ref, employee_id)
        sod = self.separation_of_duties_verifier.verify(
            employee_id=employee_id, role_id=role.role_id, scope=scope,
        )
        if not isinstance(sod, SeparationOfDutiesResult):
            raise WorkforceFitAssessmentError("Separation-of-duties verifier returned an invalid result")
        sod_ref = self._verified_employee_evidence(sod.evidence_ref, employee_id)

        return FoundationCandidateVerification(
            employee_id=employee_id,
            principal_ref=f"principal:{identity.identity_id}",
            scope=scope,
            identity_verified=True,
            active=identity_active,
            role_assignment_active=assignment_active,
            assigned_role_title=role.title if assignment_active else None,
            role_assignment_ref=assignment_ref if assignment_active else None,
            separation_of_duties_clear=sod.clear,
            evidence_ref=verified_ref,
            separation_of_duties_evidence_ref=sod_ref,
            separation_of_duties_policy_ref=sod.policy_ref,
        )
