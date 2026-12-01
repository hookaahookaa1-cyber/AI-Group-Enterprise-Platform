"""Non-activating D09 workforce fit assessment contracts.

This layer consumes already-resolved, source-specific profiles. It never discovers,
assigns, reserves, activates, or merges human and AI-agent evidence.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from enum import StrEnum
import json
import math
import sqlite3
from typing import Protocol
from types import SimpleNamespace

from group_foundation.models import Scope
from group_operating_systems.hr.repository import SQLiteHumanTalentProfileRepository
from group_operating_systems.hr.matching import TalentMatchingEngine
from group_operating_systems.hr.models import (
    ConflictStatus, EmploymentStatus, HumanTalentProfile,
)
from group_operating_systems.workforce.agent_repository import SQLiteAgentCapabilityRepository
from group_operating_systems.workforce.agent_matching import AgentCapabilityMatchingEngine
from group_operating_systems.workforce.agent_models import (
    AgentCapabilityProfile, AgentCapabilityStatus,
)
from group_operating_systems.workforce.competency_taxonomy import (
    CompetencyTaxonomy,
)
from group_operating_systems.strategy.company_factory_workforce_preparation import (
    CompanyWorkforceProvisioningPreparation, CompanyWorkforceRolePreparation,
)


class WorkforceFitAssessmentError(RuntimeError):
    """The assessment inputs are invalid or cannot be safely evaluated."""


class WorkforceFitAssessmentConflict(WorkforceFitAssessmentError):
    """An immutable assessment identifier was already persisted."""


class CandidateKind(StrEnum):
    HUMAN = "human"
    AI_AGENT = "ai_agent"


class FitStatus(StrEnum):
    UNRESOLVED_COMPETENCY = "unresolved_competency"
    CAPABILITY_FIT_ONLY = "capability_fit_only"
    ASSIGNMENT_INELIGIBLE = "assignment_ineligible"
    NOT_FIT = "not_fit"


@dataclass(frozen=True, slots=True)
class FoundationCandidateVerification:
    """Result returned by a trusted Foundation identity/assignment adapter."""

    employee_id: str
    principal_ref: str
    scope: Scope
    identity_verified: bool
    active: bool
    role_assignment_active: bool
    assigned_role_title: str | None
    role_assignment_ref: str | None
    separation_of_duties_clear: bool
    evidence_ref: str
    separation_of_duties_evidence_ref: str | None = None
    separation_of_duties_policy_ref: str | None = None

    def __post_init__(self) -> None:
        for name in ("employee_id", "principal_ref", "evidence_ref"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if self.assigned_role_title is not None and not self.assigned_role_title.strip():
            raise ValueError("assigned_role_title cannot be blank")
        if self.role_assignment_ref is not None and not self.role_assignment_ref.strip():
            raise ValueError("role_assignment_ref cannot be blank")
        if not self.evidence_ref.startswith("evidence://"):
            raise ValueError("Foundation verification requires an evidence:// reference")
        if self.separation_of_duties_evidence_ref is not None and (
            not isinstance(self.separation_of_duties_evidence_ref, str)
            or not self.separation_of_duties_evidence_ref.startswith("evidence://")
        ):
            raise ValueError("Separation-of-duties verification requires a persisted evidence:// reference")
        if self.separation_of_duties_policy_ref is not None and (
            not isinstance(self.separation_of_duties_policy_ref, str)
            or not self.separation_of_duties_policy_ref.startswith("foundation-sod-policy://")
        ):
            raise ValueError("Separation-of-duties policy must be bound to an exact Foundation policy version")


@dataclass(frozen=True, slots=True)
class WorkforceFitAssessment:
    assessment_id: str
    preparation_id: str
    owner_decision_id: str
    preflight_id: str
    blueprint_id: str
    blueprint_version: int
    operating_plan_id: str
    provisioning_id: str
    role_package_set_id: str
    workflow_spec_set_id: str
    environment_plan_id: str
    readiness_assessment_set_id: str
    readiness_assessment_version: int
    group_id: str
    company_id: str
    business_id: str
    role_title: str
    candidate_kind: CandidateKind
    employee_id: str
    principal_ref: str
    profile_version: int
    taxonomy_id: str
    taxonomy_version: str
    status: FitStatus
    matched_competencies: tuple[str, ...]
    competency_gaps: tuple[str, ...]
    unresolved_competencies: tuple[str, ...]
    qualification_gaps: tuple[str, ...]
    experience_gaps: tuple[str, ...]
    agent_capability_gaps: tuple[str, ...]
    agent_tool_gaps: tuple[str, ...]
    reason_codes: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    role_assignment_ref: str | None
    created_at: str

    def __post_init__(self) -> None:
        for name in (
            "assessment_id", "preparation_id", "owner_decision_id", "preflight_id",
            "blueprint_id", "operating_plan_id", "provisioning_id",
            "role_package_set_id", "workflow_spec_set_id", "environment_plan_id",
            "readiness_assessment_set_id", "group_id", "company_id", "business_id",
            "role_title", "employee_id", "principal_ref", "taxonomy_id",
            "taxonomy_version", "created_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        object.__setattr__(self, "candidate_kind", CandidateKind(self.candidate_kind))
        object.__setattr__(self, "status", FitStatus(self.status))
        for name in ("matched_competencies", "competency_gaps", "unresolved_competencies",
                     "qualification_gaps", "experience_gaps", "agent_capability_gaps", "agent_tool_gaps", "reason_codes", "evidence_refs"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{name} must be a tuple of non-empty strings")
        if isinstance(self.profile_version, bool) or self.profile_version < 1:
            raise ValueError("profile_version must be positive")
        for name in ("blueprint_version", "readiness_assessment_version"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be positive")
        parsed = datetime.fromisoformat(self.created_at.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("created_at must include a timezone")


class WorkforceFitWorkloadReader(Protocol):
    """Read live reservations without creating or changing any reservation."""

    def active_human_reserved_hours(
        self, employee_id: str, profile: HumanTalentProfile,
    ) -> float:
        ...

    def active_agent_task_count(
        self, employee_id: str, profile: AgentCapabilityProfile,
    ) -> int:
        ...


class SQLiteWorkforceFitWorkloadReader:
    """Read live human/agent reservations from the existing shared repositories."""

    def __init__(
        self,
        *,
        human_profiles: SQLiteHumanTalentProfileRepository,
        agent_profiles: SQLiteAgentCapabilityRepository,
    ) -> None:
        if not isinstance(human_profiles, SQLiteHumanTalentProfileRepository):
            raise TypeError("A SQLite human talent profile repository is required")
        if not isinstance(agent_profiles, SQLiteAgentCapabilityRepository):
            raise TypeError("A SQLite agent capability repository is required")
        if human_profiles.connection is not agent_profiles.connection:
            raise ValueError("Human and agent workload repositories must share one transaction connection")
        self.human_profiles = human_profiles
        self.agent_profiles = agent_profiles
        self.connection = human_profiles.connection

    def active_human_reserved_hours(
        self, employee_id: str, profile: HumanTalentProfile,
    ) -> float:
        latest = self.human_profiles.get(employee_id)
        if latest.version != profile.version or latest.scope != profile.scope:
            raise WorkforceFitAssessmentError("Human profile changed before live workload assessment")
        value = self.human_profiles.active_reserved_hours(employee_id, latest)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise WorkforceFitAssessmentError("Live human reserved hours are invalid")
        return float(value)

    def active_agent_task_count(
        self, employee_id: str, profile: AgentCapabilityProfile,
    ) -> int:
        latest = self.agent_profiles.get(employee_id)
        if (
            latest.version != profile.version
            or latest.principal_ref != profile.principal_ref
            or latest.scope != profile.scope
        ):
            raise WorkforceFitAssessmentError("AI-agent profile changed before live workload assessment")
        value = self.agent_profiles.active_task_count(employee_id, latest.scope)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise WorkforceFitAssessmentError("Live AI-agent task count is invalid")
        return value


class WorkforceFitFreshnessVerifier(Protocol):
    """Re-read persisted source/profile identities and reject superseded inputs."""

    def assert_current(self, *, preparation: CompanyWorkforceProvisioningPreparation,
                       profile: HumanTalentProfile | AgentCapabilityProfile) -> None:
        """Raise when any exact source artifact or profile version is no longer latest."""
        ...


def _now(value: datetime | None) -> datetime:
    result = value or datetime.now(timezone.utc)
    if result.tzinfo is None:
        raise ValueError("Assessment clock must be timezone-aware")
    return result


def _source_system(kind: CandidateKind) -> str:
    return (
        "human_talent_profile"
        if kind == CandidateKind.HUMAN
        else "ai_agent_capability_profile"
    )


def assess_workforce_candidate(
    *,
    assessment_id: str,
    preparation: CompanyWorkforceProvisioningPreparation,
    role: CompanyWorkforceRolePreparation,
    taxonomy: CompetencyTaxonomy,
    foundation: FoundationCandidateVerification,
    profile: HumanTalentProfile | AgentCapabilityProfile,
    candidate_kind: CandidateKind,
    freshness_verifier: WorkforceFitFreshnessVerifier,
    created_at: str,
    now: datetime | None = None,
    workload_reader: WorkforceFitWorkloadReader | None = None,
) -> WorkforceFitAssessment:
    """Evaluate one candidate without side effects or cross-profile evidence conversion."""
    kind = CandidateKind(candidate_kind)
    current = _now(now)
    if freshness_verifier is None:
        raise WorkforceFitAssessmentError("A live source/profile freshness verifier is mandatory")
    freshness_verifier.assert_current(preparation=preparation, profile=profile)
    if role not in preparation.roles:
        raise WorkforceFitAssessmentError("Role is not part of the exact workforce preparation")
    expected_scope = Scope(
        preparation.group_id,
        company_id=preparation.company_id,
        business_id=preparation.business_id,
    )
    if foundation.employee_id != profile.employee_id:
        raise WorkforceFitAssessmentError("Foundation identity and profile employee IDs differ")
    if foundation.scope != expected_scope:
        raise WorkforceFitAssessmentError("Foundation verification does not match exact Company scope")
    if profile.scope.group_id != preparation.group_id:
        raise WorkforceFitAssessmentError("Capability profile Group scope mismatch")
    if kind == CandidateKind.AI_AGENT and isinstance(profile, AgentCapabilityProfile):
        if profile.principal_ref != foundation.principal_ref:
            raise WorkforceFitAssessmentError("Foundation principal and AI-agent profile binding differ")
    if kind == CandidateKind.HUMAN and not isinstance(profile, HumanTalentProfile):
        raise TypeError("Human candidate requires a HumanTalentProfile")
    if kind == CandidateKind.AI_AGENT and not isinstance(profile, AgentCapabilityProfile):
        raise TypeError("AI-agent candidate requires an AgentCapabilityProfile")

    reasons: list[str] = []
    if not foundation.identity_verified:
        reasons.append("foundation_identity_unverified")
    if not foundation.active:
        reasons.append("foundation_identity_inactive")
    if kind == CandidateKind.HUMAN:
        if profile.employment_status != EmploymentStatus.ACTIVE:
            reasons.append("human_employment_not_active")
    elif profile.status != AgentCapabilityStatus.ACTIVE:
        reasons.append("agent_profile_not_active")

    exact_role_assignment = (
        foundation.role_assignment_active
        and foundation.role_assignment_ref is not None
        and foundation.assigned_role_title is not None
        and foundation.assigned_role_title.casefold() == role.role_title.casefold()
    )
    if not exact_role_assignment:
        reasons.append("company_role_assignment_missing_or_wrong_role")
    if not foundation.separation_of_duties_clear:
        reasons.append("separation_of_duties_unverified_or_conflicted")

    unresolved: list[str] = []
    canonical_requirements: list[tuple[str, object]] = []
    source_system = _source_system(kind)
    for competency_id, minimum in role.required_competency_levels:
        canonical = taxonomy.resolve(competency_id, source_system="company_role_package")
        if canonical is None:
            unresolved.append(competency_id)
        else:
            canonical_requirements.append((canonical, minimum))

    matched: list[str] = []
    gaps: list[str] = []
    qualification_gaps: list[str] = []
    experience_gaps: list[str] = []
    agent_capability_gaps: list[str] = []
    agent_tool_gaps: list[str] = []
    evidence_refs: list[str] = [foundation.evidence_ref]
    if foundation.separation_of_duties_evidence_ref is not None:
        evidence_refs.append(foundation.separation_of_duties_evidence_ref)
    if foundation.separation_of_duties_policy_ref is not None:
        evidence_refs.append(foundation.separation_of_duties_policy_ref)
    # Normalize source-qualified competency aliases into canonical D09 IDs,
    # then delegate evidence/proficiency evaluation to the existing, separate
    # human and AI-agent matching engines.
    canonical_levels = dict(canonical_requirements)
    normalized_competencies = tuple(
        replace(
            item,
            competency_id=(
                taxonomy.resolve(item.competency_id, source_system=source_system)
                or item.competency_id
            ),
        )
        for item in profile.competencies
    )
    normalized_profile = replace(profile, competencies=normalized_competencies)

    if kind == CandidateKind.HUMAN:
        reserved_hours = 0.0
        if role.estimated_effort_hours is None:
            reasons.append("human_capacity_demand_unknown")
        if workload_reader is None:
            reasons.append("human_live_workload_unknown")
        else:
            reserved_hours = workload_reader.active_human_reserved_hours(profile.employee_id, profile)
            if (
                isinstance(reserved_hours, bool)
                or not isinstance(reserved_hours, (int, float))
                or not math.isfinite(reserved_hours)
                or reserved_hours < 0
            ):
                raise WorkforceFitAssessmentError("Live human reserved hours must be finite and non-negative")

        task_definition = SimpleNamespace(
            required_competencies=tuple(canonical_levels),
            required_competency_levels=canonical_levels,
            required_qualification_refs=role.required_qualification_refs,
            required_experience_months=dict(role.required_experience_months),
            department_id=role.function,
            estimated_effort_hours=role.estimated_effort_hours,
        )
        decision = TalentMatchingEngine().evaluate(
            normalized_profile,
            task_definition,
            expected_scope,
            now=current,
            additional_reserved_hours=reserved_hours,
        )
        reasons.extend(decision.reason_codes)
        matched.extend(decision.matched_competencies)
        gaps.extend(decision.competency_gaps)
        qualification_gaps.extend(decision.missing_qualifications)
        experience_gaps.extend(decision.experience_gaps)
        if "insufficient_available_capacity" in decision.reason_codes:
            reasons.append("human_capacity_insufficient")
        if "capacity_snapshot_outside_current_period" in decision.reason_codes or "capacity_snapshot_stale_or_future_dated" in decision.reason_codes:
            reasons.append("human_capacity_snapshot_stale_or_outside_period")

        matched_set = set(matched)
        for evidence in normalized_profile.competencies:
            if evidence.competency_id in matched_set and evidence.is_currently_verified(now=current):
                evidence_refs.extend(evidence.evidence_refs)
        for qualification in profile.qualifications:
            if (
                qualification.qualification_ref in role.required_qualification_refs
                and qualification.qualification_ref not in qualification_gaps
                and qualification.is_currently_verified(now=current)
            ):
                evidence_refs.extend(qualification.evidence_refs)
        for domain_id, _minimum_months in role.required_experience_months:
            if domain_id not in experience_gaps:
                for experience in profile.experience:
                    if experience.domain_id == domain_id and experience.is_currently_verified(now=current):
                        evidence_refs.extend(experience.evidence_refs)

        # Company Factory remains deliberately more conservative than task
        # dispatch: any active HR conflict blocks this assessment.
        if any(item.status == ConflictStatus.ACTIVE for item in profile.conflicts):
            reasons.append("active_human_conflict_of_interest")
    else:
        if role.required_qualification_refs:
            qualification_gaps.extend(role.required_qualification_refs)
            reasons.append("human_qualification_requirements_not_applicable_to_agent_profile")
        if role.required_experience_months:
            experience_gaps.extend(domain for domain, _ in role.required_experience_months)
            reasons.append("human_experience_requirements_not_applicable_to_agent_profile")

        active_agent_task_count = 0
        if role.required_concurrent_task_slots is None or workload_reader is None:
            reasons.append("agent_concurrency_demand_or_workload_unknown")
        else:
            active_agent_task_count = workload_reader.active_agent_task_count(profile.employee_id, profile)
            if (
                isinstance(active_agent_task_count, bool)
                or not isinstance(active_agent_task_count, int)
                or active_agent_task_count < 0
            ):
                raise WorkforceFitAssessmentError("Live AI-agent task count must be a non-negative integer")
            if active_agent_task_count + role.required_concurrent_task_slots > profile.max_concurrent_tasks:
                reasons.append("agent_concurrency_capacity_insufficient")

        task_definition = SimpleNamespace(
            required_capabilities=role.required_agent_capability_ids,
            allowed_tool_refs=role.required_agent_tool_refs,
            required_competencies=tuple(canonical_levels),
            required_competency_levels=canonical_levels,
        )
        decision = AgentCapabilityMatchingEngine().evaluate(
            normalized_profile,
            task_definition,
            expected_scope,
            active_task_count=active_agent_task_count,
            now=current,
        )
        reasons.extend(decision.reason_codes)
        agent_capability_gaps.extend(decision.missing_capabilities)
        agent_tool_gaps.extend(decision.missing_tool_versions)
        gaps.extend(decision.competency_gaps)
        matched.extend(
            competency_id for competency_id in canonical_levels
            if competency_id not in decision.competency_gaps
        )

        verified_capabilities = {
            item.capability_id: item
            for item in profile.capability_evidence
            if item.is_currently_verified(now=current)
        }
        for capability_id in role.required_agent_capability_ids:
            evidence = verified_capabilities.get(capability_id)
            if evidence is not None:
                evidence_refs.extend(evidence.evidence_refs)
                evidence_refs.extend((evidence.evaluation_suite_ref, evidence.evaluation_run_ref))

        verified_tools = {
            item.tool_ref: item
            for item in profile.tool_evidence
            if item.is_currently_verified(now=current)
        }
        for tool_ref in role.required_agent_tool_refs:
            evidence = verified_tools.get(tool_ref)
            if evidence is not None:
                evidence_refs.extend(evidence.evidence_refs)
                evidence_refs.extend((evidence.evaluation_suite_ref, evidence.evaluation_run_ref))

        matched_set = set(matched)
        for evidence in normalized_profile.competencies:
            if evidence.competency_id in matched_set and evidence.is_currently_verified(now=current):
                evidence_refs.extend(evidence.evidence_refs)
                evidence_refs.extend((evidence.evaluation_suite_ref, evidence.evaluation_run_ref))

    if unresolved:
        reasons.append("competency_taxonomy_unresolved")
    if gaps:
        reasons.append("verified_competency_or_proficiency_gap")
    if agent_capability_gaps:
        reasons.append("required_agent_capability_not_verified")
    if agent_tool_gaps:
        reasons.append("required_agent_tool_version_not_verified")
    if qualification_gaps:
        reasons.append("required_qualification_missing_expired_or_not_applicable")
    if experience_gaps:
        reasons.append("verified_experience_missing_expired_or_insufficient")
    if not exact_role_assignment:
        status = FitStatus.ASSIGNMENT_INELIGIBLE
    elif unresolved:
        status = FitStatus.UNRESOLVED_COMPETENCY
    elif gaps or reasons:
        status = FitStatus.NOT_FIT
    else:
        status = FitStatus.CAPABILITY_FIT_ONLY

    return WorkforceFitAssessment(
        assessment_id=assessment_id,
        preparation_id=preparation.preparation_id,
        owner_decision_id=preparation.owner_decision_id,
        preflight_id=preparation.preflight_id,
        blueprint_id=preparation.blueprint_id,
        blueprint_version=preparation.blueprint_version,
        operating_plan_id=preparation.operating_plan_id,
        provisioning_id=preparation.provisioning_id,
        role_package_set_id=preparation.role_package_set_id,
        workflow_spec_set_id=preparation.workflow_spec_set_id,
        environment_plan_id=preparation.environment_plan_id,
        readiness_assessment_set_id=preparation.readiness_assessment_set_id,
        readiness_assessment_version=preparation.readiness_assessment_version,
        group_id=preparation.group_id,
        company_id=preparation.company_id,
        business_id=preparation.business_id,
        role_title=role.role_title,
        candidate_kind=kind,
        employee_id=profile.employee_id,
        principal_ref=foundation.principal_ref,
        profile_version=profile.version,
        taxonomy_id=taxonomy.taxonomy_id,
        taxonomy_version=taxonomy.version,
        status=status,
        matched_competencies=tuple(matched),
        competency_gaps=tuple(gaps),
        unresolved_competencies=tuple(unresolved),
        qualification_gaps=tuple(qualification_gaps),
        experience_gaps=tuple(experience_gaps),
        agent_capability_gaps=tuple(agent_capability_gaps),
        agent_tool_gaps=tuple(agent_tool_gaps),
        reason_codes=tuple(dict.fromkeys(reasons)),
        evidence_refs=tuple(dict.fromkeys(evidence_refs)),
        role_assignment_ref=foundation.role_assignment_ref,
        created_at=created_at,
    )


class SQLiteWorkforceFitAssessmentRepository:
    """Append-only reference snapshot store; caller owns transaction boundaries."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS company_workforce_fit_assessments (
                assessment_id TEXT PRIMARY KEY,
                preparation_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )

    @property
    def connection(self) -> sqlite3.Connection:
        return self._connection

    @staticmethod
    def _serialize(item: WorkforceFitAssessment) -> str:
        data = {
            name: (getattr(item, name).value if isinstance(getattr(item, name), StrEnum)
                   else list(getattr(item, name)) if isinstance(getattr(item, name), tuple)
                   else getattr(item, name))
            for name in item.__dataclass_fields__
        }
        return json.dumps(data, sort_keys=True, separators=(",", ":"))

    def create(self, assessment: WorkforceFitAssessment) -> None:
        try:
            self._connection.execute(
                """INSERT INTO company_workforce_fit_assessments
                (assessment_id, preparation_id, group_id, company_id, business_id, created_at, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    assessment.assessment_id, assessment.preparation_id,
                    assessment.group_id, assessment.company_id, assessment.business_id,
                    assessment.created_at, self._serialize(assessment),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise WorkforceFitAssessmentConflict("Assessment ID already exists; snapshots are immutable") from exc

    def get(self, assessment_id: str) -> WorkforceFitAssessment:
        row = self._connection.execute(
            "SELECT record_json FROM company_workforce_fit_assessments WHERE assessment_id = ?",
            (assessment_id,),
        ).fetchone()
        if row is None:
            raise KeyError(assessment_id)
        data = json.loads(row[0])
        data.setdefault("qualification_gaps", [])
        data.setdefault("experience_gaps", [])
        data.setdefault("agent_capability_gaps", [])
        data.setdefault("agent_tool_gaps", [])
        data["candidate_kind"] = CandidateKind(data["candidate_kind"])
        data["status"] = FitStatus(data["status"])
        for name in ("matched_competencies", "competency_gaps", "unresolved_competencies",
                     "qualification_gaps", "experience_gaps", "agent_capability_gaps", "agent_tool_gaps", "reason_codes", "evidence_refs"):
            data[name] = tuple(data[name])
        return WorkforceFitAssessment(**data)
