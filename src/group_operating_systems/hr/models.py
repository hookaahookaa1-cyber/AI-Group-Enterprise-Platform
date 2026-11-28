"""Privacy-minimized, evidence-based human talent profile domain models.

AI-agent identity/persona is deliberately separate from this human HR model.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from types import MappingProxyType
from typing import Mapping

from group_foundation.models import Scope


class ProficiencyLevel(StrEnum):
    NOVICE = "novice"
    BASIC = "basic"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


PROFICIENCY_RANK = {
    ProficiencyLevel.NOVICE: 1,
    ProficiencyLevel.BASIC: 2,
    ProficiencyLevel.INTERMEDIATE: 3,
    ProficiencyLevel.ADVANCED: 4,
    ProficiencyLevel.EXPERT: 5,
}


class EvidenceSource(StrEnum):
    SELF_REPORTED = "self_reported"
    QUALIFICATION = "qualification"
    ASSESSMENT = "assessment"
    WORK_SAMPLE = "work_sample"
    VERIFIED_EXPERIENCE = "verified_experience"


class EvidenceStatus(StrEnum):
    SELF_REPORTED = "self_reported"
    VERIFIED = "verified"
    EXPIRED = "expired"
    DISPUTED = "disputed"
    REVOKED = "revoked"


class EmploymentStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    LEAVE = "leave"
    SUSPENDED = "suspended"
    TERMINATED = "terminated"


class ConflictStatus(StrEnum):
    ACTIVE = "active"
    CLEARED = "cleared"
    EXPIRED = "expired"


def _text(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")
    return value.strip()


def _refs(values: tuple[str, ...], name: str, *, required: bool = False) -> tuple[str, ...]:
    if not isinstance(values, tuple):
        raise TypeError(f"{name} must be a tuple")
    cleaned = tuple(_text(value, name) for value in values)
    if required and not cleaned:
        raise ValueError(f"{name} must not be empty")
    if len(set(cleaned)) != len(cleaned):
        raise ValueError(f"{name} must not contain duplicates")
    return cleaned


def _timestamp(value: str, name: str, *, required: bool = True) -> str | None:
    if value is None and not required:
        return None
    normalized = _text(value, name)
    try:
        parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{name} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{name} must include a timezone")
    return normalized


@dataclass(frozen=True, slots=True)
class CompetencyEvidence:
    competency_id: str
    proficiency: ProficiencyLevel
    source: EvidenceSource
    status: EvidenceStatus
    evidence_refs: tuple[str, ...] = ()
    assessor_ref: str | None = None
    verified_at: str | None = None
    review_at: str | None = None
    expires_at: str | None = None
    confidence: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "competency_id", _text(self.competency_id, "competency_id"))
        object.__setattr__(self, "proficiency", ProficiencyLevel(self.proficiency))
        object.__setattr__(self, "source", EvidenceSource(self.source))
        object.__setattr__(self, "status", EvidenceStatus(self.status))
        object.__setattr__(self, "evidence_refs", _refs(self.evidence_refs, "evidence_refs"))
        if self.assessor_ref is not None:
            object.__setattr__(self, "assessor_ref", _text(self.assessor_ref, "assessor_ref"))
        for name in ("verified_at", "review_at", "expires_at"):
            object.__setattr__(self, name, _timestamp(getattr(self, name), name, required=False))
        if self.status == EvidenceStatus.VERIFIED:
            if not self.evidence_refs or not self.assessor_ref or not self.verified_at:
                raise ValueError("Verified competency evidence requires source refs, assessor and verification time")
            if self.source == EvidenceSource.SELF_REPORTED:
                raise ValueError("Self-reported evidence cannot be marked independently verified")
        if self.confidence is not None:
            if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not 0 <= self.confidence <= 1:
                raise ValueError("confidence must be between 0 and 1")

    def is_currently_verified(self, *, now: datetime) -> bool:
        if self.status != EvidenceStatus.VERIFIED:
            return False
        for timestamp in (self.review_at, self.expires_at):
            if timestamp is not None and datetime.fromisoformat(timestamp.replace("Z", "+00:00")) <= now:
                return False
        return True


@dataclass(frozen=True, slots=True)
class QualificationEvidence:
    qualification_ref: str
    title: str
    issuer: str
    status: EvidenceStatus
    evidence_refs: tuple[str, ...] = ()
    verified_by: str | None = None
    verified_at: str | None = None
    expires_at: str | None = None

    def __post_init__(self) -> None:
        for name in ("qualification_ref", "title", "issuer"):
            object.__setattr__(self, name, _text(getattr(self, name), name))
        object.__setattr__(self, "status", EvidenceStatus(self.status))
        object.__setattr__(self, "evidence_refs", _refs(self.evidence_refs, "evidence_refs"))
        if self.verified_by is not None:
            object.__setattr__(self, "verified_by", _text(self.verified_by, "verified_by"))
        for name in ("verified_at", "expires_at"):
            object.__setattr__(self, name, _timestamp(getattr(self, name), name, required=False))
        if self.status == EvidenceStatus.VERIFIED and (
            not self.evidence_refs or not self.verified_by or not self.verified_at
        ):
            raise ValueError("Verified qualification requires evidence, verifier and verification time")

    def is_currently_verified(self, *, now: datetime) -> bool:
        if self.status != EvidenceStatus.VERIFIED:
            return False
        if self.expires_at is not None and datetime.fromisoformat(self.expires_at.replace("Z", "+00:00")) <= now:
            return False
        return True


@dataclass(frozen=True, slots=True)
class ExperienceEvidence:
    domain_id: str
    months: int
    status: EvidenceStatus
    evidence_refs: tuple[str, ...] = ()
    verified_by: str | None = None
    verified_at: str | None = None
    review_at: str | None = None
    expires_at: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "domain_id", _text(self.domain_id, "domain_id"))
        if isinstance(self.months, bool) or not isinstance(self.months, int) or self.months < 0:
            raise ValueError("months must be a non-negative integer")
        object.__setattr__(self, "status", EvidenceStatus(self.status))
        object.__setattr__(self, "evidence_refs", _refs(self.evidence_refs, "evidence_refs"))
        if self.verified_by is not None:
            object.__setattr__(self, "verified_by", _text(self.verified_by, "verified_by"))
        for name in ("verified_at", "review_at", "expires_at"):
            object.__setattr__(self, name, _timestamp(getattr(self, name), name, required=False))
        if self.status == EvidenceStatus.VERIFIED and (
            not self.evidence_refs or not self.verified_by or not self.verified_at
        ):
            raise ValueError("Verified experience requires evidence, verifier and verification time")

    def is_currently_verified(self, *, now: datetime) -> bool:
        if self.status != EvidenceStatus.VERIFIED:
            return False
        for timestamp in (self.review_at, self.expires_at):
            if timestamp is not None and datetime.fromisoformat(timestamp.replace("Z", "+00:00")) <= now:
                return False
        return True


@dataclass(frozen=True, slots=True)
class CapacitySnapshot:
    period_start: str
    period_end: str
    available_hours: float
    allocated_hours: float
    reserved_hours: float
    updated_at: str

    def __post_init__(self) -> None:
        start = _timestamp(self.period_start, "period_start")
        end = _timestamp(self.period_end, "period_end")
        _timestamp(self.updated_at, "updated_at")
        if datetime.fromisoformat(end.replace("Z", "+00:00")) <= datetime.fromisoformat(start.replace("Z", "+00:00")):
            raise ValueError("Capacity period end must be after period start")
        for name in ("available_hours", "allocated_hours", "reserved_hours"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be a finite non-negative number")
        if self.allocated_hours + self.reserved_hours > self.available_hours:
            raise ValueError("Allocated and reserved hours cannot exceed available capacity")

    @property
    def remaining_hours(self) -> float:
        return self.available_hours - self.allocated_hours - self.reserved_hours


@dataclass(frozen=True, slots=True)
class TrainingEvidence:
    training_ref: str
    title: str
    provider: str
    status: EvidenceStatus
    evidence_refs: tuple[str, ...] = ()
    verified_by: str | None = None
    completed_at: str | None = None
    expires_at: str | None = None

    def __post_init__(self) -> None:
        for name in ("training_ref", "title", "provider"):
            object.__setattr__(self, name, _text(getattr(self, name), name))
        object.__setattr__(self, "status", EvidenceStatus(self.status))
        object.__setattr__(self, "evidence_refs", _refs(self.evidence_refs, "evidence_refs"))
        if self.verified_by is not None:
            object.__setattr__(self, "verified_by", _text(self.verified_by, "verified_by"))
        for name in ("completed_at", "expires_at"):
            object.__setattr__(self, name, _timestamp(getattr(self, name), name, required=False))
        if self.status == EvidenceStatus.VERIFIED and (
            not self.evidence_refs or not self.verified_by or not self.completed_at
        ):
            raise ValueError("Verified training requires evidence, verifier and completion time")

    def is_currently_verified(self, *, now: datetime) -> bool:
        if self.status != EvidenceStatus.VERIFIED:
            return False
        if self.expires_at is not None and datetime.fromisoformat(self.expires_at.replace("Z", "+00:00")) <= now:
            return False
        return True


@dataclass(frozen=True, slots=True)
class PerformanceEvidence:
    metric_ref: str
    period_start: str
    period_end: str
    value: float
    unit: str
    evidence_refs: tuple[str, ...]
    reviewed_by: str
    reviewed_at: str
    status: EvidenceStatus = EvidenceStatus.VERIFIED

    def __post_init__(self) -> None:
        for name in ("metric_ref", "unit", "reviewed_by"):
            object.__setattr__(self, name, _text(getattr(self, name), name))
        start = _timestamp(self.period_start, "period_start")
        end = _timestamp(self.period_end, "period_end")
        object.__setattr__(self, "reviewed_at", _timestamp(self.reviewed_at, "reviewed_at"))
        if datetime.fromisoformat(end.replace("Z", "+00:00")) <= datetime.fromisoformat(start.replace("Z", "+00:00")):
            raise ValueError("Performance period end must be after start")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)) or not math.isfinite(self.value):
            raise ValueError("Performance value must be finite")
        object.__setattr__(self, "evidence_refs", _refs(self.evidence_refs, "evidence_refs", required=True))
        object.__setattr__(self, "status", EvidenceStatus(self.status))
        if self.status == EvidenceStatus.VERIFIED and not self.reviewed_by:
            raise ValueError("Verified performance evidence requires a reviewer")


class DevelopmentGoalStatus(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class DevelopmentGoal:
    goal_ref: str
    competency_id: str
    target_level: ProficiencyLevel
    due_at: str
    status: DevelopmentGoalStatus
    learning_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "goal_ref", _text(self.goal_ref, "goal_ref"))
        object.__setattr__(self, "competency_id", _text(self.competency_id, "competency_id"))
        object.__setattr__(self, "target_level", ProficiencyLevel(self.target_level))
        object.__setattr__(self, "due_at", _timestamp(self.due_at, "due_at"))
        object.__setattr__(self, "status", DevelopmentGoalStatus(self.status))
        object.__setattr__(self, "learning_refs", _refs(self.learning_refs, "learning_refs"))


@dataclass(frozen=True, slots=True)
class ConflictOfInterest:
    conflict_ref: str
    status: ConflictStatus
    department_id: str | None = None
    task_id: str | None = None
    reviewed_at: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "conflict_ref", _text(self.conflict_ref, "conflict_ref"))
        object.__setattr__(self, "status", ConflictStatus(self.status))
        for name in ("department_id", "task_id"):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _text(value, name))
        object.__setattr__(self, "reviewed_at", _timestamp(self.reviewed_at, "reviewed_at", required=False))


@dataclass(frozen=True, slots=True)
class HumanTalentProfile:
    employee_id: str
    scope: Scope
    employment_status: EmploymentStatus
    competencies: tuple[CompetencyEvidence, ...]
    qualifications: tuple[QualificationEvidence, ...]
    experience: tuple[ExperienceEvidence, ...]
    capacity: CapacitySnapshot
    training: tuple[TrainingEvidence, ...] = ()
    performance: tuple[PerformanceEvidence, ...] = ()
    development_goals: tuple[DevelopmentGoal, ...] = ()
    responsibilities: tuple[str, ...] = ()
    conflicts: tuple[ConflictOfInterest, ...] = ()
    version: int = 1
    updated_at: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "employee_id", _text(self.employee_id, "employee_id"))
        if not isinstance(self.scope, Scope) or self.scope.company_id is not None or self.scope.business_id is not None:
            raise ValueError("Human talent profiles must use Group scope; role assignments remain separately scoped")
        object.__setattr__(self, "employment_status", EmploymentStatus(self.employment_status))
        for name, expected_type in (
            ("competencies", CompetencyEvidence),
            ("qualifications", QualificationEvidence),
            ("experience", ExperienceEvidence),
            ("conflicts", ConflictOfInterest),
            ("training", TrainingEvidence),
            ("performance", PerformanceEvidence),
            ("development_goals", DevelopmentGoal),
        ):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not isinstance(item, expected_type) for item in values):
                raise TypeError(f"{name} must be a tuple of {expected_type.__name__}")
        object.__setattr__(self, "responsibilities", _refs(self.responsibilities, "responsibilities"))
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
        object.__setattr__(self, "updated_at", _timestamp(self.updated_at, "updated_at"))
        competency_ids = [item.competency_id for item in self.competencies]
        if len(set(competency_ids)) != len(competency_ids):
            raise ValueError("A talent profile may contain only one current record per competency")
