"""Provider-neutral D03 benchmark definition and run evidence records.

Pure, immutable domain references only. They do not run benchmarks, approve datasets,
authorize execution, select providers, or persist observations.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum
import re

from group_foundation.models import Scope
from .experimentation import (
    ExperimentEnvironment, ExperimentDesignStatus, _identifier, _references, _text, _utc,
)


class BenchmarkSubjectType(StrEnum):
    MODEL = "model"
    TOOL = "tool"
    WORKFLOW = "workflow"
    SOLUTION = "solution"


class BenchmarkDataClassification(StrEnum):
    SYNTHETIC = "synthetic"
    ISOLATED_NON_PRODUCTION = "isolated_non_production"


@dataclass(frozen=True, slots=True)
class BenchmarkDatasetSnapshot:
    """Immutable reference to an approved, version-pinned dataset snapshot."""

    dataset_ref: str
    dataset_version: str
    content_sha256: str
    classification: BenchmarkDataClassification
    task_representativeness: str
    governance_ref: str

    def __post_init__(self) -> None:
        for name in ("dataset_ref", "dataset_version", "governance_ref"):
            _identifier(getattr(self, name), name)
        if not isinstance(self.content_sha256, str) or re.fullmatch(r"[0-9a-f]{64}", self.content_sha256) is None:
            raise ValueError("content_sha256 must be a lowercase SHA-256 digest")
        object.__setattr__(self, "classification", BenchmarkDataClassification(self.classification))
        _text(self.task_representativeness, "task_representativeness", 1024)


@dataclass(frozen=True, slots=True)
class BenchmarkMetricObservation:
    """One measured metric; values are evidence, not a pass/fail decision."""

    metric_id: str
    value: Decimal
    unit: str
    sample_size: int
    evidence_refs: tuple[str, ...]

    def __post_init__(self) -> None:
        _identifier(self.metric_id, "metric_id")
        _text(self.unit, "unit", 128)
        try:
            value = Decimal(str(self.value))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError("metric value must be a finite decimal") from exc
        if not value.is_finite():
            raise ValueError("metric value must be a finite decimal")
        object.__setattr__(self, "value", value)
        if isinstance(self.sample_size, bool) or not isinstance(self.sample_size, int) or self.sample_size < 1:
            raise ValueError("sample_size must be a positive integer")
        object.__setattr__(self, "evidence_refs", _references(self.evidence_refs, "evidence_refs"))


@dataclass(frozen=True, slots=True)
class BenchmarkDefinition:
    """Versioned benchmark plan; PENDING_APPROVAL is not permission to execute."""

    benchmark_id: str
    version: int
    scope: Scope
    title: str
    objective: str
    task_domain: str
    method: str
    dataset_snapshots: tuple[BenchmarkDatasetSnapshot, ...]
    metric_ids: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    evaluator_version: str
    environment: ExperimentEnvironment
    status: ExperimentDesignStatus
    accountable_owner_id: str
    prepared_by: str
    created_at: datetime
    related_research_project_id: str | None = None

    def __post_init__(self) -> None:
        for name in ("benchmark_id", "evaluator_version", "accountable_owner_id", "prepared_by"):
            _identifier(getattr(self, name), name)
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        for name in ("title", "objective", "task_domain", "method"):
            _text(getattr(self, name), name)
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("benchmark version must be a positive integer")
        if not isinstance(self.dataset_snapshots, tuple) or not 1 <= len(self.dataset_snapshots) <= 20:
            raise ValueError("benchmark requires 1–20 immutable dataset snapshots")
        if any(not isinstance(item, BenchmarkDatasetSnapshot) for item in self.dataset_snapshots):
            raise ValueError("dataset_snapshots must contain BenchmarkDatasetSnapshot records")
        dataset_keys = tuple((item.dataset_ref, item.dataset_version) for item in self.dataset_snapshots)
        if len(set(dataset_keys)) != len(dataset_keys):
            raise ValueError("dataset snapshot references must be unique")
        if not isinstance(self.metric_ids, tuple) or not 1 <= len(self.metric_ids) <= 50:
            raise ValueError("benchmark requires 1–50 metric identifiers")
        metric_ids = tuple(_identifier(item, "metric_ids") for item in self.metric_ids)
        if len(set(metric_ids)) != len(metric_ids):
            raise ValueError("metric identifiers must be unique")
        object.__setattr__(self, "metric_ids", metric_ids)
        if not isinstance(self.acceptance_criteria, tuple) or not 1 <= len(self.acceptance_criteria) <= 30:
            raise ValueError("benchmark requires 1–30 immutable acceptance criteria")
        criteria = tuple(_text(item, "acceptance_criteria", 512) for item in self.acceptance_criteria)
        if len(set(criteria)) != len(criteria):
            raise ValueError("acceptance criteria must be unique")
        object.__setattr__(self, "acceptance_criteria", criteria)
        object.__setattr__(self, "environment", ExperimentEnvironment(self.environment))
        object.__setattr__(self, "status", ExperimentDesignStatus(self.status))
        if self.environment not in {ExperimentEnvironment.SYNTHETIC, ExperimentEnvironment.ISOLATED_NON_PRODUCTION}:
            raise ValueError("benchmarks are limited to synthetic or isolated non-production environments")
        object.__setattr__(self, "created_at", _utc(self.created_at, "created_at"))
        if self.related_research_project_id is not None:
            _identifier(self.related_research_project_id, "related_research_project_id")


@dataclass(frozen=True, slots=True)
class BenchmarkRunRecord:
    """Immutable record of a completed, separately authorized benchmark execution."""

    run_id: str
    benchmark_id: str
    benchmark_version: int
    scope: Scope
    subject_type: BenchmarkSubjectType
    subject_ref: str
    subject_version: str
    dataset_snapshot_refs: tuple[str, ...]
    metric_ids: tuple[str, ...]
    method_snapshot_ref: str
    environment_fingerprint: str
    execution_authorization_ref: str
    metric_observations: tuple[BenchmarkMetricObservation, ...]
    started_at: datetime
    completed_at: datetime
    evidence_refs: tuple[str, ...]
    executed_by: str
    independent_review_required: bool = False
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None

    def __post_init__(self) -> None:
        for name in (
            "run_id", "benchmark_id", "subject_ref", "subject_version",
            "method_snapshot_ref", "environment_fingerprint",
            "execution_authorization_ref", "executed_by",
        ):
            _identifier(getattr(self, name), name)
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        object.__setattr__(self, "subject_type", BenchmarkSubjectType(self.subject_type))
        if isinstance(self.benchmark_version, bool) or not isinstance(self.benchmark_version, int) or self.benchmark_version < 1:
            raise ValueError("benchmark_version must be a positive integer")
        object.__setattr__(self, "dataset_snapshot_refs", _references(self.dataset_snapshot_refs, "dataset_snapshot_refs"))
        object.__setattr__(self, "metric_observations", tuple(self.metric_observations) if isinstance(self.metric_observations, tuple) else self.metric_observations)
        if not isinstance(self.metric_observations, tuple) or not 1 <= len(self.metric_observations) <= 50:
            raise ValueError("benchmark run requires 1–50 immutable metric observations")
        if any(not isinstance(item, BenchmarkMetricObservation) for item in self.metric_observations):
            raise ValueError("metric_observations must contain BenchmarkMetricObservation records")
        declared_metric_ids = _references(self.metric_ids, "metric_ids", maximum=50)
        observed_metric_ids = tuple(item.metric_id for item in self.metric_observations)
        if len(set(observed_metric_ids)) != len(observed_metric_ids):
            raise ValueError("a benchmark run cannot contain duplicate metric observations")
        if set(observed_metric_ids) != set(declared_metric_ids):
            raise ValueError("benchmark run observations must cover the exact declared metric set")
        object.__setattr__(self, "metric_ids", declared_metric_ids)
        object.__setattr__(self, "started_at", _utc(self.started_at, "started_at"))
        object.__setattr__(self, "completed_at", _utc(self.completed_at, "completed_at"))
        if self.completed_at < self.started_at:
            raise ValueError("benchmark completion cannot precede start")
        object.__setattr__(self, "evidence_refs", _references(self.evidence_refs, "evidence_refs"))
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
            if self.reviewed_by == self.executed_by:
                raise ValueError("benchmark run review must be independent")
        if self.independent_review_required and self.reviewed_by is None:
            raise ValueError("this benchmark run requires independent review")

    @property
    def authorization_verified(self) -> bool:
        """A reference is recorded, but authority is resolved by AD-016/017, not here."""
        return False
