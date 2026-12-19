"""Provider-neutral, non-persistent AD-044 experiment design/result reference models.

These records describe an experiment; they do not authorize or execute one.
Persistence, approval, task orchestration, provider use and production controls
remain owned by their existing systems and gates.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
import unicodedata

from group_foundation.models import Scope


class ExperimentDesignStatus(StrEnum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"


class ExperimentEnvironment(StrEnum):
    SYNTHETIC = "synthetic"
    ISOLATED_NON_PRODUCTION = "isolated_non_production"


class ExperimentOutcome(StrEnum):
    VALIDATED = "validated_within_scope"
    FAILED = "failed"
    INCONCLUSIVE = "inconclusive"
    INVALIDATED = "invalidated"


def _text(value: object, field: str, maximum: int = 2048) -> str:
    if not isinstance(value, str) or value != value.strip() or not value:
        raise ValueError(f"{field} must be non-empty trimmed text")
    try:
        encoded = value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{field} must be valid UTF-8 text") from exc
    if len(encoded) > maximum:
        raise ValueError(f"{field} exceeds {maximum} UTF-8 bytes")
    if any(unicodedata.category(char) == "Cc" for char in value):
        raise ValueError(f"{field} cannot contain control characters")
    return value


def _identifier(value: object, field: str) -> str:
    return _text(value, field, 128)


def _utc(value: object, field: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError(f"{field} must be a timezone-aware datetime")
    if value.utcoffset() != timezone.utc.utcoffset(value):
        raise ValueError(f"{field} must be expressed in UTC")
    return value


def _references(values: object, field: str, *, minimum: int = 1, maximum: int = 50) -> tuple[str, ...]:
    if not isinstance(values, tuple) or not minimum <= len(values) <= maximum:
        raise ValueError(f"{field} must contain {minimum}–{maximum} immutable references")
    refs = tuple(_identifier(value, field) for value in values)
    if len(set(refs)) != len(refs):
        raise ValueError(f"{field} references must be unique")
    return refs


@dataclass(frozen=True, slots=True)
class ExperimentDesign:
    """Immutable design snapshot; PENDING_APPROVAL is not approval to execute."""

    experiment_id: str
    scope: Scope
    title: str
    objective: str
    hypothesis: str
    tested_scope: str
    baseline: str
    method: str
    success_criteria: tuple[str, ...]
    failure_criteria: tuple[str, ...]
    starts_at: datetime
    ends_at: datetime
    accountable_owner_id: str
    prepared_by: str
    baseline_evidence_refs: tuple[str, ...]
    environment: ExperimentEnvironment = ExperimentEnvironment.SYNTHETIC
    status: ExperimentDesignStatus = ExperimentDesignStatus.DRAFT
    version: int = 1
    related_research_project_id: str | None = None

    def __post_init__(self) -> None:
        for field_name in ("experiment_id", "accountable_owner_id", "prepared_by"):
            _identifier(getattr(self, field_name), field_name)
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        for field_name in ("title", "objective", "hypothesis", "tested_scope", "baseline", "method"):
            _text(getattr(self, field_name), field_name)
        for field_name in ("success_criteria", "failure_criteria"):
            values = getattr(self, field_name)
            if not isinstance(values, tuple) or not 1 <= len(values) <= 20:
                raise ValueError(f"{field_name} must contain 1–20 immutable criteria")
            normalized = tuple(_text(item, field_name, 512) for item in values)
            if len(set(normalized)) != len(normalized):
                raise ValueError(f"{field_name} must not contain duplicates")
            object.__setattr__(self, field_name, normalized)
        object.__setattr__(self, "baseline_evidence_refs",
                           _references(self.baseline_evidence_refs, "baseline_evidence_refs"))
        object.__setattr__(self, "starts_at", _utc(self.starts_at, "starts_at"))
        object.__setattr__(self, "ends_at", _utc(self.ends_at, "ends_at"))
        if self.ends_at <= self.starts_at:
            raise ValueError("Experiment end must be later than its start")
        object.__setattr__(self, "environment", ExperimentEnvironment(self.environment))
        object.__setattr__(self, "status", ExperimentDesignStatus(self.status))
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("Experiment design version must be a positive integer")
        if self.related_research_project_id is not None:
            _identifier(self.related_research_project_id, "related_research_project_id")
        if self.environment not in {
            ExperimentEnvironment.SYNTHETIC,
            ExperimentEnvironment.ISOLATED_NON_PRODUCTION,
        }:
            raise ValueError("Only synthetic or isolated non-production environments are representable")


@dataclass(frozen=True, slots=True)
class ExperimentResult:
    """Immutable result record; VALIDATED means only within the recorded tested scope."""

    result_id: str
    experiment_id: str
    experiment_version: int
    scope: Scope
    outcome: ExperimentOutcome
    tested_scope: str
    conditions: str
    observed_results: str
    limitations: str
    evidence_refs: tuple[str, ...]
    prepared_by: str
    completed_at: datetime
    independent_review_required: bool = False
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None
    invalidation_reason: str | None = None
    version: int = 1

    def __post_init__(self) -> None:
        for field_name in ("result_id", "experiment_id", "prepared_by"):
            _identifier(getattr(self, field_name), field_name)
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        for field_name in ("tested_scope", "conditions", "observed_results", "limitations"):
            _text(getattr(self, field_name), field_name)
        object.__setattr__(self, "outcome", ExperimentOutcome(self.outcome))
        object.__setattr__(self, "evidence_refs", _references(self.evidence_refs, "evidence_refs"))
        object.__setattr__(self, "completed_at", _utc(self.completed_at, "completed_at"))
        for field_name in ("experiment_version", "version"):
            value = getattr(self, field_name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{field_name} must be a positive integer")
        if not isinstance(self.independent_review_required, bool):
            raise ValueError("independent_review_required must be boolean")
        if self.reviewed_by is None:
            if self.reviewed_at is not None:
                raise ValueError("reviewed_at requires reviewed_by")
        else:
            _identifier(self.reviewed_by, "reviewed_by")
            if self.reviewed_at is None:
                raise ValueError("reviewed_by requires reviewed_at")
            object.__setattr__(self, "reviewed_at", _utc(self.reviewed_at, "reviewed_at"))
            if self.reviewed_by == self.prepared_by:
                raise ValueError("Result review must be independent of its preparer")
        if self.independent_review_required and self.reviewed_by is None:
            raise ValueError("This result requires independent review before acceptance")
        if self.outcome == ExperimentOutcome.INVALIDATED:
            _text(self.invalidation_reason, "invalidation_reason")
        elif self.invalidation_reason is not None:
            raise ValueError("invalidation_reason is only valid for an invalidated result")

    @property
    def validated_within_scope(self) -> bool:
        return self.outcome == ExperimentOutcome.VALIDATED

    @property
    def production_readiness_proven(self) -> bool:
        """A PoC/experiment result never proves production readiness."""
        return False
