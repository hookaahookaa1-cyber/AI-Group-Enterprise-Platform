"""Explainable competency, qualification, experience and capacity matching."""
from __future__ import annotations

from dataclasses import dataclass
import math
from datetime import datetime, timezone
from typing import Callable, Protocol

from group_foundation.models import Scope
from group_operating_systems.workforce.competency import PROFICIENCY_RANK
from group_operating_systems.catalog.task_binding import BoundDepartmentTaskPackage

from .models import (
    ConflictStatus,
    EmploymentStatus,
    EvidenceStatus,
    HumanTalentProfile,
)
from .repository import SQLiteHumanTalentProfileRepository
from group_operating_systems.workforce.competency import PROFICIENCY_RANK


class AssigneeIneligible(PermissionError):
    def __init__(self, employee_id: str, reason_codes: tuple[str, ...]) -> None:
        self.employee_id = employee_id
        self.reason_codes = reason_codes
        super().__init__("Employee is not eligible for this task: " + ", ".join(reason_codes))


@dataclass(frozen=True, slots=True)
class TalentMatchDecision:
    employee_id: str
    eligible: bool
    matched_competencies: tuple[str, ...]
    competency_gaps: tuple[str, ...]
    missing_qualifications: tuple[str, ...]
    experience_gaps: tuple[str, ...]
    conflict_refs: tuple[str, ...]
    required_effort_hours: float | None
    remaining_capacity_hours: float
    reason_codes: tuple[str, ...]


class TalentMatchingEngine:
    """Evaluate one human profile against one approved department task definition."""

    @staticmethod
    def _now(value: datetime | None) -> datetime:
        result = value or datetime.now(timezone.utc)
        if result.tzinfo is None:
            raise ValueError("Matching clock must return a timezone-aware datetime")
        return result

    def evaluate(
        self,
        profile: HumanTalentProfile,
        task_definition,
        scope: Scope,
        *,
        task_id: str | None = None,
        now: datetime | None = None,
        additional_reserved_hours: float = 0,
    ) -> TalentMatchDecision:
        current_time = self._now(now)
        reasons: list[str] = []
        matched: list[str] = []
        competency_gaps: list[str] = []
        missing_qualifications: list[str] = []
        experience_gaps: list[str] = []
        conflict_refs: list[str] = []

        if profile.scope.group_id != scope.group_id:
            reasons.append("group_scope_mismatch")
        if profile.employment_status != EmploymentStatus.ACTIVE:
            reasons.append("employee_not_active")

        required_levels = task_definition.required_competency_levels
        if set(required_levels) != set(task_definition.required_competencies):
            reasons.append("task_competency_thresholds_incomplete")

        for competency_id in task_definition.required_competencies:
            minimum = required_levels.get(competency_id)
            evidence = [
                item for item in profile.competencies
                if item.competency_id == competency_id
                and item.status == EvidenceStatus.VERIFIED
                and item.is_currently_verified(now=current_time)
            ]
            best = max(
                evidence,
                key=lambda item: PROFICIENCY_RANK[item.proficiency],
                default=None,
            )
            if minimum is None or best is None or (
                PROFICIENCY_RANK[best.proficiency] < PROFICIENCY_RANK[minimum]
            ):
                competency_gaps.append(competency_id)
            else:
                matched.append(competency_id)

        for qualification_ref in task_definition.required_qualification_refs:
            evidence = next(
                (
                    item for item in profile.qualifications
                    if item.qualification_ref == qualification_ref
                    and item.status == EvidenceStatus.VERIFIED
                    and item.is_currently_verified(now=current_time)
                ),
                None,
            )
            if evidence is None:
                missing_qualifications.append(qualification_ref)

        for domain_id, minimum_months in task_definition.required_experience_months.items():
            verified_months = max(
                (
                    item.months for item in profile.experience
                    if item.domain_id == domain_id
                    and item.status == EvidenceStatus.VERIFIED
                    and item.is_currently_verified(now=current_time)
                ),
                default=0,
            )
            if verified_months < minimum_months:
                experience_gaps.append(domain_id)

        for conflict in profile.conflicts:
            if conflict.status != ConflictStatus.ACTIVE:
                continue
            if (
                conflict.department_id == task_definition.department_id
                or (task_id is not None and conflict.task_id == task_id)
            ):
                conflict_refs.append(conflict.conflict_ref)

        capacity = profile.capacity
        period_start = datetime.fromisoformat(capacity.period_start.replace("Z", "+00:00"))
        period_end = datetime.fromisoformat(capacity.period_end.replace("Z", "+00:00"))
        if (
            isinstance(additional_reserved_hours, bool)
            or not isinstance(additional_reserved_hours, (int, float))
            or not math.isfinite(additional_reserved_hours)
            or additional_reserved_hours < 0
        ):
            raise ValueError("additional_reserved_hours must be finite and non-negative")
        remaining = capacity.remaining_hours - additional_reserved_hours
        snapshot_updated = datetime.fromisoformat(capacity.updated_at.replace("Z", "+00:00"))
        if not period_start <= current_time < period_end:
            reasons.append("capacity_snapshot_outside_current_period")
        if snapshot_updated < period_start or snapshot_updated > current_time:
            reasons.append("capacity_snapshot_stale_or_future_dated")
        effort = task_definition.estimated_effort_hours
        if effort is None:
            reasons.append("task_effort_estimate_missing")
        elif remaining < effort:
            reasons.append("insufficient_available_capacity")

        if competency_gaps:
            reasons.append("competency_proficiency_gap")
        if missing_qualifications:
            reasons.append("required_qualification_missing_or_expired")
        if experience_gaps:
            reasons.append("verified_experience_gap")
        if conflict_refs:
            reasons.append("active_conflict_of_interest")

        return TalentMatchDecision(
            employee_id=profile.employee_id,
            eligible=not reasons,
            matched_competencies=tuple(matched),
            competency_gaps=tuple(competency_gaps),
            missing_qualifications=tuple(missing_qualifications),
            experience_gaps=tuple(experience_gaps),
            conflict_refs=tuple(conflict_refs),
            required_effort_hours=effort,
            remaining_capacity_hours=remaining,
            reason_codes=tuple(dict.fromkeys(reasons)),
        )


class PrincipalEmployeeResolver(Protocol):
    def resolve_employee_id(self, principal_ref: str) -> str:
        """Resolve a trusted principal to the stable Foundation employee ID."""
        ...


class ActiveWorkforceAssignmentVerifier(Protocol):
    def has_active_assignment(
        self, employee_id: str, *, scope: Scope, allowed_role_ids: tuple[str, ...],
    ) -> bool:
        """Verify active, in-scope Foundation role assignment."""
        ...


class TalentProfileMatchAccessAuthorizer(Protocol):
    def require_match_access(self, scope: Scope) -> None:
        """Authorize the dedicated matching service to read HR data at Group scope."""
        ...


class TalentMatchAuditSink(Protocol):
    def record_talent_match(
        self,
        *,
        task_id: str,
        employee_id: str,
        scope: Scope,
        eligible: bool,
        reason_codes: tuple[str, ...],
        matched_competencies: tuple[str, ...],
        competency_gaps: tuple[str, ...],
        required_effort_hours: float | None,
        remaining_capacity_hours: float,
    ) -> None:
        """Record a minimal matching decision without copying the HR profile."""
        ...


class HumanTalentAssigneeVerifier:
    """Human-only assignee verifier with explainable checks and atomic capacity reservation."""

    def __init__(
        self,
        *,
        principal_resolver: PrincipalEmployeeResolver,
        assignment_verifier: ActiveWorkforceAssignmentVerifier,
        profile_repository: SQLiteHumanTalentProfileRepository,
        profile_access_authorizer: TalentProfileMatchAccessAuthorizer,
        matching_engine: TalentMatchingEngine,
        audit_sink: TalentMatchAuditSink,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        dependencies = (
            principal_resolver, assignment_verifier, profile_repository,
            profile_access_authorizer, matching_engine, audit_sink,
        )
        if any(item is None for item in dependencies):
            raise ValueError("All human talent eligibility dependencies are mandatory")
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
            raise AssigneeIneligible(str(employee_id), ("principal_not_mapped",))
        task = package.task
        if not self.assignment_verifier.has_active_assignment(
            employee_id,
            scope=scope,
            allowed_role_ids=task.allowed_role_ids,
        ):
            raise AssigneeIneligible(employee_id, ("no_active_in_scope_role_assignment",))
        self.profile_access_authorizer.require_match_access(Scope(scope.group_id))
        profile = self.profile_repository.get(employee_id)
        now = self.clock()
        additional_reserved = self.profile_repository.active_reserved_hours(employee_id, profile)
        decision = self.matching_engine.evaluate(
            profile,
            task,
            scope,
            task_id=task_id,
            now=now,
            additional_reserved_hours=additional_reserved,
        )
        if not decision.eligible:
            self.audit_sink.record_talent_match(
                task_id=task_id,
                employee_id=employee_id,
                scope=scope,
                eligible=False,
                reason_codes=decision.reason_codes,
                matched_competencies=decision.matched_competencies,
                competency_gaps=decision.competency_gaps,
                required_effort_hours=decision.required_effort_hours,
                remaining_capacity_hours=decision.remaining_capacity_hours,
            )
            raise AssigneeIneligible(employee_id, decision.reason_codes)
        reserved = self.profile_repository.reserve_capacity(
            employee_id=employee_id,
            task_id=task_id,
            scope=scope,
            effort_hours=decision.required_effort_hours,
            updated_at=now.isoformat(),
        )
        if not reserved:
            self.audit_sink.record_talent_match(
                task_id=task_id,
                employee_id=employee_id,
                scope=scope,
                eligible=False,
                reason_codes=("capacity_reservation_failed",),
                matched_competencies=decision.matched_competencies,
                competency_gaps=decision.competency_gaps,
                required_effort_hours=decision.required_effort_hours,
                remaining_capacity_hours=decision.remaining_capacity_hours,
            )
            raise AssigneeIneligible(employee_id, ("capacity_reservation_failed",))
        self.audit_sink.record_talent_match(
            task_id=task_id,
            employee_id=employee_id,
            scope=scope,
            eligible=True,
            reason_codes=(),
            matched_competencies=decision.matched_competencies,
            competency_gaps=(),
            required_effort_hours=decision.required_effort_hours,
            remaining_capacity_hours=decision.remaining_capacity_hours,
        )
        return employee_id

    def release_capacity(self, task_id: str) -> None:
        self.profile_repository.release_capacity(
            task_id,
            updated_at=self.clock().isoformat(),
        )
