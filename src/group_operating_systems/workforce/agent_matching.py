"""Evidence-based AI-agent capability matching and task-slot reservation."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Protocol

from group_foundation.models import Scope
from group_operating_systems.catalog.task_binding import BoundDepartmentTaskPackage
from .agent_models import AgentCapabilityProfile, AgentCapabilityStatus
from .agent_repository import SQLiteAgentCapabilityRepository
from .competency import PROFICIENCY_RANK


class AgentAssigneeIneligible(PermissionError):
    def __init__(self, employee_id: str, reason_codes: tuple[str, ...]) -> None:
        self.employee_id = employee_id
        self.reason_codes = reason_codes
        super().__init__("AI agent is not eligible for this task: " + ", ".join(reason_codes))


@dataclass(frozen=True, slots=True)
class AgentCapabilityMatchDecision:
    employee_id: str
    eligible: bool
    missing_capabilities: tuple[str, ...]
    missing_tool_versions: tuple[str, ...]
    competency_gaps: tuple[str, ...]
    active_task_count: int
    max_concurrent_tasks: int
    reason_codes: tuple[str, ...]


class AgentCapabilityMatchingEngine:
    def evaluate(
        self,
        profile: AgentCapabilityProfile,
        task_definition,
        scope: Scope,
        *,
        active_task_count: int,
        now: datetime | None = None,
    ) -> AgentCapabilityMatchDecision:
        current_time = now or datetime.now(timezone.utc)
        if current_time.tzinfo is None:
            raise ValueError("Agent matching clock must be timezone-aware")
        reasons: list[str] = []
        if profile.status != AgentCapabilityStatus.ACTIVE:
            reasons.append("agent_profile_not_active")
        if profile.scope.group_id != scope.group_id:
            reasons.append("group_scope_mismatch")
        last_evaluated = datetime.fromisoformat(profile.last_evaluated_at.replace("Z", "+00:00"))
        if last_evaluated > current_time:
            reasons.append("agent_profile_evaluation_is_future_dated")

        capability_evidence = {
            item.capability_id: item
            for item in profile.capability_evidence
            if item.is_currently_verified(now=current_time)
        }
        missing_capabilities = tuple(
            capability for capability in task_definition.required_capabilities
            if capability not in capability_evidence
        )

        tool_evidence = {
            item.tool_ref: item
            for item in profile.tool_evidence
            if item.is_currently_verified(now=current_time)
        }
        missing_tools = tuple(
            tool_ref for tool_ref in task_definition.allowed_tool_refs
            if tool_ref not in tool_evidence
        )

        required_levels = task_definition.required_competency_levels
        if set(required_levels) != set(task_definition.required_competencies):
            reasons.append("task_competency_thresholds_incomplete")
        competencies = {
            item.competency_id: item
            for item in profile.competencies
            if item.is_currently_verified(now=current_time)
        }
        competency_gaps = []
        for competency_id in task_definition.required_competencies:
            minimum = required_levels.get(competency_id)
            evidence = competencies.get(competency_id)
            if (
                minimum is None
                or evidence is None
                or PROFICIENCY_RANK[evidence.proficiency] < PROFICIENCY_RANK[minimum]
            ):
                competency_gaps.append(competency_id)

        if missing_capabilities:
            reasons.append("required_capability_not_verified")
        if missing_tools:
            reasons.append("required_tool_version_not_verified")
        if competency_gaps:
            reasons.append("competency_proficiency_gap")
        if isinstance(active_task_count, bool) or not isinstance(active_task_count, int) or active_task_count < 0:
            raise ValueError("active_task_count must be a non-negative integer")
        if active_task_count >= profile.max_concurrent_tasks:
            reasons.append("agent_concurrency_capacity_exhausted")

        return AgentCapabilityMatchDecision(
            employee_id=profile.employee_id,
            eligible=not reasons,
            missing_capabilities=missing_capabilities,
            missing_tool_versions=missing_tools,
            competency_gaps=tuple(competency_gaps),
            active_task_count=active_task_count,
            max_concurrent_tasks=profile.max_concurrent_tasks,
            reason_codes=tuple(dict.fromkeys(reasons)),
        )


class PrincipalEmployeeResolver(Protocol):
    def resolve_employee_id(self, principal_ref: str) -> str:
        ...


class ActiveWorkforceAssignmentVerifier(Protocol):
    def has_active_assignment(
        self, employee_id: str, *, scope: Scope, allowed_role_ids: tuple[str, ...],
    ) -> bool:
        ...


class AgentCapabilityMatchAccessAuthorizer(Protocol):
    def require_match_access(self, scope: Scope) -> None:
        """Authorize the dedicated agent-matching service at Group scope."""
        ...


class AgentCapabilityMatchAuditSink(Protocol):
    def record_agent_capability_match(
        self,
        *,
        task_id: str,
        employee_id: str,
        scope: Scope,
        eligible: bool,
        reason_codes: tuple[str, ...],
        missing_capabilities: tuple[str, ...],
        missing_tool_versions: tuple[str, ...],
        competency_gaps: tuple[str, ...],
        active_task_count: int,
        max_concurrent_tasks: int,
    ) -> None:
        ...


class AgentCapabilityAssigneeVerifier:
    """Human/AI assignment share lifecycle contract, but not profile data or matching logic."""

    def __init__(
        self,
        *,
        principal_resolver: PrincipalEmployeeResolver,
        assignment_verifier: ActiveWorkforceAssignmentVerifier,
        profile_repository: SQLiteAgentCapabilityRepository,
        profile_access_authorizer: AgentCapabilityMatchAccessAuthorizer,
        matching_engine: AgentCapabilityMatchingEngine,
        audit_sink: AgentCapabilityMatchAuditSink,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        dependencies = (
            principal_resolver, assignment_verifier, profile_repository,
            profile_access_authorizer, matching_engine, audit_sink,
        )
        if any(item is None for item in dependencies):
            raise ValueError("All AI-agent capability matching dependencies are mandatory")
        self.principal_resolver = principal_resolver
        self.assignment_verifier = assignment_verifier
        self.profile_repository = profile_repository
        self.profile_access_authorizer = profile_access_authorizer
        self.matching_engine = matching_engine
        self.audit_sink = audit_sink
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    @property
    def connection(self):
        return self.profile_repository.connection

    def resolve_eligible_assignee(
        self,
        assignee_ref: str,
        *,
        package: BoundDepartmentTaskPackage,
        scope: Scope,
        task_id: str,
    ) -> str:
        employee_id = self.principal_resolver.resolve_employee_id(assignee_ref)
        if not isinstance(employee_id, str) or not employee_id.strip():
            raise AgentAssigneeIneligible(str(employee_id), ("principal_not_mapped",))
        if not self.assignment_verifier.has_active_assignment(
            employee_id,
            scope=scope,
            allowed_role_ids=package.task.allowed_role_ids,
        ):
            raise AgentAssigneeIneligible(employee_id, ("no_active_in_scope_role_assignment",))
        self.profile_access_authorizer.require_match_access(Scope(scope.group_id))
        profile = self.profile_repository.get(employee_id)
        if profile.principal_ref != assignee_ref:
            raise AgentAssigneeIneligible(employee_id, ("principal_profile_binding_mismatch",))
        active_count = self.profile_repository.active_task_count(employee_id, scope)
        now = self.clock()
        decision = self.matching_engine.evaluate(
            profile,
            package.task,
            scope,
            active_task_count=active_count,
            now=now,
        )
        if not decision.eligible:
            self.audit_sink.record_agent_capability_match(
                task_id=task_id,
                employee_id=employee_id,
                scope=scope,
                eligible=False,
                reason_codes=decision.reason_codes,
                missing_capabilities=decision.missing_capabilities,
                missing_tool_versions=decision.missing_tool_versions,
                competency_gaps=decision.competency_gaps,
                active_task_count=decision.active_task_count,
                max_concurrent_tasks=decision.max_concurrent_tasks,
            )
            raise AgentAssigneeIneligible(employee_id, decision.reason_codes)
        reserved = self.profile_repository.reserve_task_slot(
            employee_id=employee_id,
            task_id=task_id,
            scope=scope,
            updated_at=now.isoformat(),
        )
        if not reserved:
            self.audit_sink.record_agent_capability_match(
                task_id=task_id,
                employee_id=employee_id,
                scope=scope,
                eligible=False,
                reason_codes=("agent_concurrency_reservation_failed",),
                missing_capabilities=(),
                missing_tool_versions=(),
                competency_gaps=(),
                active_task_count=decision.active_task_count,
                max_concurrent_tasks=decision.max_concurrent_tasks,
            )
            raise AgentAssigneeIneligible(employee_id, ("agent_concurrency_reservation_failed",))
        self.audit_sink.record_agent_capability_match(
            task_id=task_id,
            employee_id=employee_id,
            scope=scope,
            eligible=True,
            reason_codes=(),
            missing_capabilities=(),
            missing_tool_versions=(),
            competency_gaps=(),
            active_task_count=decision.active_task_count,
            max_concurrent_tasks=decision.max_concurrent_tasks,
        )
        return employee_id

    def release_capacity(self, task_id: str) -> None:
        self.profile_repository.release_task_slot(
            task_id,
            updated_at=self.clock().isoformat(),
        )
