"""Authoritative, read-only workforce candidate resolution for governed TIA tasks.

This module joins Foundation workforce identity/assignment evidence with the
versioned AI-agent capability registry. It only produces eligibility snapshots:
it does not claim tasks, reserve capacity, authenticate execution credentials,
or enable alternate-worker failover.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Protocol

from group_foundation.models import AssignmentStatus, IdentityStatus, Scope
from group_operating_systems.workforce.agent_matching import AgentCapabilityMatchingEngine
from group_operating_systems.workforce.agent_models import AgentCapabilityStatus
from group_operating_systems.workforce.agent_repository import (
    AgentCapabilityProfileNotFound,
    SQLiteAgentCapabilityRepository,
)

from .contracts import AgentTaskEnvelope
from .recovery import (
    AgentExecutionPolicy,
    AgentWorkerCandidate,
    evaluate_worker_candidate,
)


class TIAWorkforceCandidateResolutionError(RuntimeError):
    """The authoritative workforce sources could not safely resolve candidates."""


class WorkerPrincipalReferenceResolver(Protocol):
    def resolve_principal_ref(self, worker_id: str) -> str:
        """Resolve a stable Foundation employee ID to its registered principal ref."""
        ...



class FoundationWorkerPrincipalReferenceResolver:
    """Resolve the stable principal reference from the Foundation identity registry."""

    def __init__(self, foundation_repository) -> None:
        if foundation_repository is None or not hasattr(foundation_repository, "identities"):
            raise TypeError("A Foundation identity registry is required")
        self.foundation_repository = foundation_repository

    def resolve_principal_ref(self, worker_id: str) -> str:
        identities = tuple(
            item for item in self.foundation_repository.identities.values()
            if item.employee_id == worker_id
        )
        if len(identities) != 1:
            raise LookupError("Foundation principal identity is missing or ambiguous")
        return f"principal:{identities[0].identity_id}"


class FoundationExactWorkforceAssignmentVerifier:
    """Require one active role assignment whose Group/Company/Business scope is exact."""

    ACTIVE_ASSIGNMENT_STATUSES = frozenset({
        AssignmentStatus.ASSIGNED,
        AssignmentStatus.ACCEPTED,
        AssignmentStatus.IN_PROGRESS,
        AssignmentStatus.PENDING_REVIEW,
        AssignmentStatus.PENDING_APPROVAL,
    })

    def __init__(self, foundation_repository) -> None:
        required = ("employees", "assignments", "roles", "groups", "companies", "businesses")
        if foundation_repository is None or not all(
            hasattr(foundation_repository, name) for name in required
        ):
            raise TypeError("A Foundation workforce registry is required")
        self.foundation_repository = foundation_repository

    def has_active_assignment(
        self, employee_id: str, *, scope, allowed_role_ids: tuple[str, ...],
    ) -> bool:
        repository = self.foundation_repository
        if employee_id not in repository.employees or scope.group_id not in repository.groups:
            return False
        company = repository.companies.get(scope.company_id)
        business = repository.businesses.get(scope.business_id)
        if (
            company is None or business is None
            or company.group_id != scope.group_id
            or business.group_id != scope.group_id
            or business.company_id != scope.company_id
        ):
            return False
        matches = tuple(
            assignment for assignment in repository.assignments.values()
            if assignment.employee_id == employee_id
            and assignment.role_id in allowed_role_ids
            and assignment.role_id in repository.roles
            and AssignmentStatus(assignment.status) in self.ACTIVE_ASSIGNMENT_STATUSES
            and assignment.scope == scope
        )
        return len(matches) == 1


@dataclass(frozen=True, slots=True)
class WorkerCandidateRejection:
    worker_id: str
    reason_code: str


@dataclass(frozen=True, slots=True)
class TIAWorkforceCandidateResolution:
    task_id: str
    observed_at: datetime
    eligible_candidates: tuple[AgentWorkerCandidate, ...]
    rejected_candidates: tuple[WorkerCandidateRejection, ...]


@dataclass(frozen=True, slots=True)
class _TIAAgentCapabilityRequirements:
    required_capabilities: tuple[str, ...]
    allowed_tool_refs: tuple[str, ...] = ()
    required_competencies: tuple[str, ...] = ()
    required_competency_levels: dict[str, object] | None = None

    def __post_init__(self) -> None:
        if self.required_competency_levels is None:
            object.__setattr__(self, "required_competency_levels", {})


class TIAWorkforceCandidateResolver:
    """Resolve approved task workers against live Foundation and capability evidence.

    Foundation assignment verification is performed for the exact task Business
    scope and role. The agent profile remains Group-scoped, as defined by its
    registry contract. Capacity is observed, not reserved, so the result is a
    bounded read-only snapshot and must be revalidated atomically at claim time.
    """

    def __init__(
        self,
        *,
        foundation_repository,
        principal_reference_resolver: WorkerPrincipalReferenceResolver,
        assignment_verifier,
        profile_repository: SQLiteAgentCapabilityRepository,
        matching_engine: AgentCapabilityMatchingEngine,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        if foundation_repository is None or not all(
            hasattr(foundation_repository, name)
            for name in ("employees", "identities")
        ):
            raise TypeError("A Foundation workforce registry is required")
        if any(item is None for item in (
            principal_reference_resolver, assignment_verifier,
            profile_repository, matching_engine,
        )):
            raise ValueError("All authoritative candidate-resolution dependencies are required")
        self.foundation_repository = foundation_repository
        self.principal_reference_resolver = principal_reference_resolver
        self.assignment_verifier = assignment_verifier
        self.profile_repository = profile_repository
        self.matching_engine = matching_engine
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def resolve(
        self,
        task: AgentTaskEnvelope,
        *,
        policy: AgentExecutionPolicy | None = None,
    ) -> TIAWorkforceCandidateResolution:
        if not isinstance(task, AgentTaskEnvelope):
            raise TypeError("task must be an AgentTaskEnvelope")
        selected_policy = policy or task.execution_policy
        if not isinstance(selected_policy, AgentExecutionPolicy):
            raise TIAWorkforceCandidateResolutionError(
                "An immutable governed execution policy is required"
            )
        if task.execution_policy is not None and selected_policy != task.execution_policy:
            raise TIAWorkforceCandidateResolutionError(
                "Candidate policy differs from the immutable task policy"
            )
        if task.role_id not in selected_policy.allowed_role_ids:
            raise TIAWorkforceCandidateResolutionError(
                "Task role is outside the immutable execution-policy allowlist"
            )
        repository_connection = getattr(self.foundation_repository, "connection", None)
        refresh_read_model = getattr(self.foundation_repository, "refresh_read_model", None)
        if repository_connection is not None and repository_connection.in_transaction:
            if callable(refresh_read_model):
                refresh_read_model()
            else:
                raise TIAWorkforceCandidateResolutionError(
                    "Transactional Foundation repository must support a read-model refresh"
                )
        now = self.clock()
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("candidate resolver clock must return an aware datetime")

        worker_ids = (selected_policy.primary_worker_id,) + selected_policy.allowed_alternate_worker_ids
        eligible: list[AgentWorkerCandidate] = []
        rejected: list[WorkerCandidateRejection] = []
        requirements = _TIAAgentCapabilityRequirements(
            required_capabilities=task.requested_capabilities,
        )

        for worker_id in worker_ids:
            reason = self._candidate_rejection(
                worker_id, task=task, policy=selected_policy,
                requirements=requirements, now=now,
            )
            if isinstance(reason, WorkerCandidateRejection):
                rejected.append(reason)
            else:
                eligible.append(reason)

        return TIAWorkforceCandidateResolution(
            task_id=task.task_id,
            observed_at=now,
            eligible_candidates=tuple(eligible),
            rejected_candidates=tuple(rejected),
        )

    def _candidate_rejection(
        self,
        worker_id: str,
        *,
        task: AgentTaskEnvelope,
        policy: AgentExecutionPolicy,
        requirements: _TIAAgentCapabilityRequirements,
        now: datetime,
    ) -> AgentWorkerCandidate | WorkerCandidateRejection:
        def reject(code: str) -> WorkerCandidateRejection:
            return WorkerCandidateRejection(worker_id, code)

        employee = self.foundation_repository.employees.get(worker_id)
        if employee is None:
            return reject("FOUNDATION_EMPLOYEE_NOT_FOUND")
        if getattr(employee, "workforce_type", None) != "virtual":
            return reject("WORKFORCE_TYPE_NOT_VIRTUAL")

        identities = tuple(
            item for item in self.foundation_repository.identities.values()
            if item.employee_id == worker_id
        )
        if len(identities) != 1:
            return reject("FOUNDATION_IDENTITY_NOT_UNIQUE")
        identity = identities[0]
        if getattr(identity, "principal_type", None) != "virtual_agent":
            return reject("FOUNDATION_PRINCIPAL_KIND_NOT_VIRTUAL_AGENT")
        if IdentityStatus(identity.status) != IdentityStatus.ACTIVE:
            return reject("FOUNDATION_IDENTITY_NOT_ACTIVE")

        if self.assignment_verifier.has_active_assignment(
            worker_id,
            scope=task.scope,
            allowed_role_ids=(task.role_id,),
        ) is not True:
            return reject("FOUNDATION_ROLE_ASSIGNMENT_NOT_ACTIVE")

        try:
            principal_ref = self.principal_reference_resolver.resolve_principal_ref(worker_id)
        except (KeyError, LookupError, ValueError):
            return reject("FOUNDATION_PRINCIPAL_REFERENCE_UNRESOLVED")
        if not isinstance(principal_ref, str) or not principal_ref.strip():
            return reject("FOUNDATION_PRINCIPAL_REFERENCE_UNRESOLVED")

        try:
            profile = self.profile_repository.get(worker_id)
        except AgentCapabilityProfileNotFound:
            return reject("AGENT_CAPABILITY_PROFILE_NOT_FOUND")
        if profile.employee_id != worker_id or profile.principal_ref != principal_ref:
            return reject("AGENT_PROFILE_IDENTITY_BINDING_MISMATCH")
        if profile.scope.group_id != task.scope.group_id:
            return reject("AGENT_PROFILE_GROUP_SCOPE_MISMATCH")
        if profile.status != AgentCapabilityStatus.ACTIVE:
            return reject("AGENT_CAPABILITY_PROFILE_NOT_ACTIVE")

        active_count = self.profile_repository.active_task_count(worker_id, task.scope)
        match = self.matching_engine.evaluate(
            profile,
            requirements,
            task.scope,
            active_task_count=active_count,
            now=now,
        )
        current_capabilities = frozenset(
            evidence.capability_id
            for evidence in profile.capability_evidence
            if evidence.is_currently_verified(now=now)
        )
        candidate = AgentWorkerCandidate(
            worker_id=worker_id,
            role_id=task.role_id,
            scope=task.scope,
            principal_kind=identity.principal_type,
            verified_capabilities=current_capabilities,
            identity_active=True,
            capability_evidence_current=match.eligible or (
                not match.missing_capabilities
                and not match.missing_tool_versions
                and not match.competency_gaps
            ),
            concurrency_available=active_count < profile.max_concurrent_tasks,
        )
        decision = evaluate_worker_candidate(
            policy,
            candidate,
            required_scope=task.scope,
            required_capabilities=frozenset(task.requested_capabilities),
        )
        if not decision.eligible:
            return reject(decision.reason_code)
        if not match.eligible:
            return reject("AGENT_CAPABILITY_MATCH_REJECTED")
        return candidate
