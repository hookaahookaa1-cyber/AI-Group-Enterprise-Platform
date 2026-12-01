"""Technical capability profiles for virtual AI employees.

Presentation persona (display name, voice, language style) is intentionally
stored elsewhere and never changes capability, identity or authorization.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from group_foundation.models import Scope
from group_operating_systems.workforce.competency import ProficiencyLevel


class AgentCapabilityStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    RETIRED = "retired"


class AgentEvidenceStatus(StrEnum):
    VERIFIED = "verified"
    EXPIRED = "expired"
    REVOKED = "revoked"
    FAILED = "failed"


def _required(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")
    return value.strip()


def _refs(values: tuple[str, ...], name: str, *, required: bool = False) -> tuple[str, ...]:
    if not isinstance(values, tuple):
        raise TypeError(f"{name} must be a tuple")
    cleaned = tuple(_required(value, name) for value in values)
    if required and not cleaned:
        raise ValueError(f"{name} must not be empty")
    if len(set(cleaned)) != len(cleaned):
        raise ValueError(f"{name} must not contain duplicates")
    return cleaned


def _timestamp(value: str, name: str) -> str:
    normalized = _required(value, name)
    try:
        parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{name} must be ISO-8601") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{name} must include a timezone")
    return normalized


@dataclass(frozen=True, slots=True)
class AgentCompetencyEvidence:
    competency_id: str
    proficiency: ProficiencyLevel
    evaluation_suite_ref: str
    evaluation_run_ref: str
    evidence_refs: tuple[str, ...]
    status: AgentEvidenceStatus
    evaluated_at: str
    expires_at: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "competency_id", _required(self.competency_id, "competency_id"))
        object.__setattr__(self, "proficiency", ProficiencyLevel(self.proficiency))
        if self.proficiency == ProficiencyLevel.NOT_ASSESSED:
            raise ValueError("Level 0 is absence of assessed evidence and cannot be stored as agent competency evidence")
        object.__setattr__(self, "evaluation_suite_ref", _required(self.evaluation_suite_ref, "evaluation_suite_ref"))
        object.__setattr__(self, "evaluation_run_ref", _required(self.evaluation_run_ref, "evaluation_run_ref"))
        object.__setattr__(self, "evidence_refs", _refs(self.evidence_refs, "evidence_refs", required=True))
        object.__setattr__(self, "status", AgentEvidenceStatus(self.status))
        object.__setattr__(self, "evaluated_at", _timestamp(self.evaluated_at, "evaluated_at"))
        object.__setattr__(self, "expires_at", _timestamp(self.expires_at, "expires_at"))
        if datetime.fromisoformat(self.expires_at.replace("Z", "+00:00")) <= datetime.fromisoformat(self.evaluated_at.replace("Z", "+00:00")):
            raise ValueError("Agent competency evidence expiry must be after evaluation")

    def is_currently_verified(self, *, now: datetime) -> bool:
        if self.status != AgentEvidenceStatus.VERIFIED:
            return False
        expires = datetime.fromisoformat(self.expires_at.replace("Z", "+00:00"))
        return expires > now


@dataclass(frozen=True, slots=True)
class AgentCapabilityEvidence:
    capability_id: str
    evaluation_suite_ref: str
    evaluation_run_ref: str
    evidence_refs: tuple[str, ...]
    status: AgentEvidenceStatus
    evaluated_at: str
    expires_at: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "capability_id", _required(self.capability_id, "capability_id"))
        object.__setattr__(self, "evaluation_suite_ref", _required(self.evaluation_suite_ref, "evaluation_suite_ref"))
        object.__setattr__(self, "evaluation_run_ref", _required(self.evaluation_run_ref, "evaluation_run_ref"))
        object.__setattr__(self, "evidence_refs", _refs(self.evidence_refs, "evidence_refs", required=True))
        object.__setattr__(self, "status", AgentEvidenceStatus(self.status))
        object.__setattr__(self, "evaluated_at", _timestamp(self.evaluated_at, "evaluated_at"))
        object.__setattr__(self, "expires_at", _timestamp(self.expires_at, "expires_at"))
        if datetime.fromisoformat(self.expires_at.replace("Z", "+00:00")) <= datetime.fromisoformat(self.evaluated_at.replace("Z", "+00:00")):
            raise ValueError("Capability evidence expiry must be after evaluation")

    def is_currently_verified(self, *, now: datetime) -> bool:
        return (
            self.status == AgentEvidenceStatus.VERIFIED
            and datetime.fromisoformat(self.expires_at.replace("Z", "+00:00")) > now
        )


@dataclass(frozen=True, slots=True)
class AgentToolEvidence:
    tool_ref: str
    evaluation_suite_ref: str
    evaluation_run_ref: str
    evidence_refs: tuple[str, ...]
    status: AgentEvidenceStatus
    evaluated_at: str
    expires_at: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "tool_ref", _required(self.tool_ref, "tool_ref"))
        if "@" not in self.tool_ref:
            raise ValueError("Agent tool evidence must identify an exact tool_id@version")
        object.__setattr__(self, "evaluation_suite_ref", _required(self.evaluation_suite_ref, "evaluation_suite_ref"))
        object.__setattr__(self, "evaluation_run_ref", _required(self.evaluation_run_ref, "evaluation_run_ref"))
        object.__setattr__(self, "evidence_refs", _refs(self.evidence_refs, "evidence_refs", required=True))
        object.__setattr__(self, "status", AgentEvidenceStatus(self.status))
        object.__setattr__(self, "evaluated_at", _timestamp(self.evaluated_at, "evaluated_at"))
        object.__setattr__(self, "expires_at", _timestamp(self.expires_at, "expires_at"))
        if datetime.fromisoformat(self.expires_at.replace("Z", "+00:00")) <= datetime.fromisoformat(self.evaluated_at.replace("Z", "+00:00")):
            raise ValueError("Tool evidence expiry must be after evaluation")

    def is_currently_verified(self, *, now: datetime) -> bool:
        return (
            self.status == AgentEvidenceStatus.VERIFIED
            and datetime.fromisoformat(self.expires_at.replace("Z", "+00:00")) > now
        )


@dataclass(frozen=True, slots=True)
class AgentCapabilityProfile:
    employee_id: str
    principal_ref: str
    scope: Scope
    status: AgentCapabilityStatus
    capability_evidence: tuple[AgentCapabilityEvidence, ...]
    tool_evidence: tuple[AgentToolEvidence, ...]
    competencies: tuple[AgentCompetencyEvidence, ...]
    supported_locales: tuple[str, ...]
    max_concurrent_tasks: int
    last_evaluated_at: str
    updated_at: str
    model_profile_ref: str | None = None
    version: int = 1

    def __post_init__(self) -> None:
        for name in ("employee_id", "principal_ref"):
            object.__setattr__(self, name, _required(getattr(self, name), name))
        if not isinstance(self.scope, Scope) or self.scope.company_id is not None or self.scope.business_id is not None:
            raise ValueError("Agent capability profiles must use Group scope")
        object.__setattr__(self, "status", AgentCapabilityStatus(self.status))
        object.__setattr__(self, "supported_locales", _refs(self.supported_locales, "supported_locales"))
        for name, expected_type in (
            ("capability_evidence", AgentCapabilityEvidence),
            ("tool_evidence", AgentToolEvidence),
            ("competencies", AgentCompetencyEvidence),
        ):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not isinstance(item, expected_type) for item in values):
                raise TypeError(f"{name} must be a tuple of {expected_type.__name__}")
        capability_ids = [item.capability_id for item in self.capability_evidence]
        tool_refs = [item.tool_ref for item in self.tool_evidence]
        competency_ids = [item.competency_id for item in self.competencies]
        if len(set(capability_ids)) != len(capability_ids):
            raise ValueError("Agent capability profile cannot contain duplicate capability evidence")
        if len(set(tool_refs)) != len(tool_refs):
            raise ValueError("Agent capability profile cannot contain duplicate tool evidence")
        if len(set(competency_ids)) != len(competency_ids):
            raise ValueError("Agent capability profile cannot contain duplicate competency records")
        if self.status == AgentCapabilityStatus.ACTIVE and (
            not self.capability_evidence or not self.competencies
        ):
            raise ValueError("Active agent profiles require evaluated capability and competency evidence")
        if not self.supported_locales:
            raise ValueError("Agent capability profiles must declare at least one supported locale")
        if isinstance(self.max_concurrent_tasks, bool) or not isinstance(self.max_concurrent_tasks, int) or self.max_concurrent_tasks < 1:
            raise ValueError("max_concurrent_tasks must be a positive integer")
        object.__setattr__(self, "last_evaluated_at", _timestamp(self.last_evaluated_at, "last_evaluated_at"))
        object.__setattr__(self, "updated_at", _timestamp(self.updated_at, "updated_at"))
        if self.model_profile_ref is not None:
            object.__setattr__(self, "model_profile_ref", _required(self.model_profile_ref, "model_profile_ref"))
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
