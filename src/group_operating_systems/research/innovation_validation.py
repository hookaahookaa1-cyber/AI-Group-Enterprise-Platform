"""Non-persistent AD-044 PoC and prototype evaluation domain records.

These records capture bounded evidence and evaluation. They do not create,
approve, execute, deploy or commercialize a solution.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from group_foundation.models import Scope
from .experimentation import ExperimentEnvironment, ExperimentOutcome, _identifier, _references, _text, _utc


class CriterionDisposition(StrEnum):
    MET = "met"
    NOT_MET = "not_met"
    INCONCLUSIVE = "inconclusive"
    NOT_TESTED = "not_tested"


@dataclass(frozen=True, slots=True)
class PrototypeCriterionResult:
    """Observed result for one pre-declared prototype evaluation criterion."""

    criterion_id: str
    expected: str
    observed: str
    disposition: CriterionDisposition
    evidence_refs: tuple[str, ...]

    def __post_init__(self) -> None:
        _identifier(self.criterion_id, "criterion_id")
        _text(self.expected, "expected", 512)
        _text(self.observed, "observed", 1024)
        object.__setattr__(self, "disposition", CriterionDisposition(self.disposition))
        object.__setattr__(self, "evidence_refs", _references(self.evidence_refs, "evidence_refs"))


@dataclass(frozen=True, slots=True)
class ProofOfConceptRecord:
    """A feasibility result for a narrowly stated question, not production proof."""

    poc_id: str
    scope: Scope
    originating_experiment_id: str
    originating_result_id: str
    feasibility_question: str
    tested_scope: str
    environment: ExperimentEnvironment
    outcome: ExperimentOutcome
    feasibility_conclusion: str
    limitations: str
    evidence_refs: tuple[str, ...]
    prepared_by: str
    completed_at: datetime
    version: int = 1
    related_research_project_id: str | None = None
    invalidation_reason: str | None = None

    def __post_init__(self) -> None:
        for field_name in ("poc_id", "originating_experiment_id", "originating_result_id", "prepared_by"):
            _identifier(getattr(self, field_name), field_name)
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        for field_name in ("feasibility_question", "tested_scope", "feasibility_conclusion", "limitations"):
            _text(getattr(self, field_name), field_name)
        object.__setattr__(self, "environment", ExperimentEnvironment(self.environment))
        object.__setattr__(self, "outcome", ExperimentOutcome(self.outcome))
        object.__setattr__(self, "evidence_refs", _references(self.evidence_refs, "evidence_refs"))
        object.__setattr__(self, "completed_at", _utc(self.completed_at, "completed_at"))
        if self.environment not in {
            ExperimentEnvironment.SYNTHETIC,
            ExperimentEnvironment.ISOLATED_NON_PRODUCTION,
        }:
            raise ValueError("PoC is limited to synthetic or isolated non-production environments")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("PoC version must be a positive integer")
        if self.related_research_project_id is not None:
            _identifier(self.related_research_project_id, "related_research_project_id")
        if self.outcome == ExperimentOutcome.INVALIDATED:
            _text(self.invalidation_reason, "invalidation_reason")
        elif self.invalidation_reason is not None:
            raise ValueError("invalidation_reason is only valid for an invalidated PoC")

    @property
    def validated_within_scope(self) -> bool:
        return self.outcome == ExperimentOutcome.VALIDATED

    @property
    def production_readiness_proven(self) -> bool:
        return False

    @property
    def commercial_viability_proven(self) -> bool:
        return False


@dataclass(frozen=True, slots=True)
class PrototypeEvaluation:
    """Evidence-based evaluation of a prototype in its declared test conditions."""

    evaluation_id: str
    prototype_id: str
    prototype_version: str
    scope: Scope
    intended_user_or_need: str
    tested_scope: str
    environment: ExperimentEnvironment
    outcome: ExperimentOutcome
    criteria: tuple[PrototypeCriterionResult, ...]
    limitations: str
    evidence_refs: tuple[str, ...]
    prepared_by: str
    evaluated_at: datetime
    independent_review_required: bool = False
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None
    invalidation_reason: str | None = None
    version: int = 1

    def __post_init__(self) -> None:
        for field_name in ("evaluation_id", "prototype_id", "prototype_version", "prepared_by"):
            _identifier(getattr(self, field_name), field_name)
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        for field_name in ("intended_user_or_need", "tested_scope", "limitations"):
            _text(getattr(self, field_name), field_name)
        object.__setattr__(self, "environment", ExperimentEnvironment(self.environment))
        object.__setattr__(self, "outcome", ExperimentOutcome(self.outcome))
        if self.environment not in {
            ExperimentEnvironment.SYNTHETIC,
            ExperimentEnvironment.ISOLATED_NON_PRODUCTION,
        }:
            raise ValueError("Prototype evaluation is limited to synthetic or isolated non-production environments")
        if not isinstance(self.criteria, tuple) or not 1 <= len(self.criteria) <= 30:
            raise ValueError("Prototype evaluation requires 1–30 immutable criterion results")
        if any(not isinstance(item, PrototypeCriterionResult) for item in self.criteria):
            raise ValueError("Every prototype criterion must be a PrototypeCriterionResult")
        criterion_ids = tuple(item.criterion_id for item in self.criteria)
        if len(set(criterion_ids)) != len(criterion_ids):
            raise ValueError("Prototype criterion IDs must be unique")
        dispositions = {item.disposition for item in self.criteria}
        if self.outcome == ExperimentOutcome.VALIDATED and dispositions != {CriterionDisposition.MET}:
            raise ValueError("VALIDATED requires every declared criterion to be MET")
        if self.outcome == ExperimentOutcome.FAILED and CriterionDisposition.NOT_MET not in dispositions:
            raise ValueError("FAILED requires at least one criterion to be NOT_MET")
        if self.outcome == ExperimentOutcome.INCONCLUSIVE and not dispositions.intersection({
            CriterionDisposition.INCONCLUSIVE, CriterionDisposition.NOT_TESTED,
        }):
            raise ValueError("INCONCLUSIVE requires an inconclusive or untested criterion")
        object.__setattr__(self, "evidence_refs", _references(self.evidence_refs, "evidence_refs"))
        object.__setattr__(self, "evaluated_at", _utc(self.evaluated_at, "evaluated_at"))
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("Evaluation version must be a positive integer")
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
                raise ValueError("Prototype evaluation review must be independent")
        if self.independent_review_required and self.reviewed_by is None:
            raise ValueError("This evaluation requires independent review before acceptance")
        if self.outcome == ExperimentOutcome.INVALIDATED:
            _text(self.invalidation_reason, "invalidation_reason")
        elif self.invalidation_reason is not None:
            raise ValueError("invalidation_reason is only valid for an invalidated evaluation")

    @property
    def validated_within_scope(self) -> bool:
        return self.outcome == ExperimentOutcome.VALIDATED

    @property
    def production_readiness_proven(self) -> bool:
        return False

    @property
    def approved_product_or_service(self) -> bool:
        return False


@dataclass(frozen=True, slots=True)
class SolutionValidationCriterionResult:
    """Observed result for one pre-declared solution validation criterion."""

    criterion_id: str
    validation_dimension: str
    expected: str
    observed: str
    disposition: CriterionDisposition
    evidence_refs: tuple[str, ...]

    def __post_init__(self) -> None:
        _identifier(self.criterion_id, "criterion_id")
        _text(self.validation_dimension, "validation_dimension", 128)
        _text(self.expected, "expected", 512)
        _text(self.observed, "observed", 1024)
        object.__setattr__(self, "disposition", CriterionDisposition(self.disposition))
        object.__setattr__(self, "evidence_refs", _references(self.evidence_refs, "evidence_refs"))


@dataclass(frozen=True, slots=True)
class SolutionValidationRecord:
    """Bounded validation evidence; never a deployment or adoption approval."""

    validation_id: str
    solution_ref: str
    solution_version: str
    scope: Scope
    validation_objective: str
    intended_context: str
    tested_scope: str
    environment: ExperimentEnvironment
    outcome: ExperimentOutcome
    criteria: tuple[SolutionValidationCriterionResult, ...]
    limitations: str
    evidence_refs: tuple[str, ...]
    prepared_by: str
    validated_at: datetime
    independent_review_required: bool = False
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None
    invalidation_reason: str | None = None
    version: int = 1

    def __post_init__(self) -> None:
        for field_name in ("validation_id", "solution_ref", "solution_version", "prepared_by"):
            _identifier(getattr(self, field_name), field_name)
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        for field_name in ("validation_objective", "intended_context", "tested_scope", "limitations"):
            _text(getattr(self, field_name), field_name)
        object.__setattr__(self, "environment", ExperimentEnvironment(self.environment))
        object.__setattr__(self, "outcome", ExperimentOutcome(self.outcome))
        if self.environment not in {
            ExperimentEnvironment.SYNTHETIC,
            ExperimentEnvironment.ISOLATED_NON_PRODUCTION,
        }:
            raise ValueError("Solution validation is limited to synthetic or isolated non-production environments")
        if not isinstance(self.criteria, tuple) or not 1 <= len(self.criteria) <= 50:
            raise ValueError("Solution validation requires 1–50 immutable criterion results")
        if any(not isinstance(item, SolutionValidationCriterionResult) for item in self.criteria):
            raise ValueError("Every criterion must be a SolutionValidationCriterionResult")
        criterion_ids = tuple(item.criterion_id for item in self.criteria)
        if len(set(criterion_ids)) != len(criterion_ids):
            raise ValueError("Solution validation criterion IDs must be unique")
        dispositions = {item.disposition for item in self.criteria}
        if self.outcome == ExperimentOutcome.VALIDATED and dispositions != {CriterionDisposition.MET}:
            raise ValueError("VALIDATED requires every declared criterion to be MET")
        if self.outcome == ExperimentOutcome.FAILED and CriterionDisposition.NOT_MET not in dispositions:
            raise ValueError("FAILED requires at least one criterion to be NOT_MET")
        if self.outcome == ExperimentOutcome.INCONCLUSIVE and not dispositions.intersection({
            CriterionDisposition.INCONCLUSIVE, CriterionDisposition.NOT_TESTED,
        }):
            raise ValueError("INCONCLUSIVE requires an inconclusive or untested criterion")
        object.__setattr__(self, "evidence_refs", _references(self.evidence_refs, "evidence_refs"))
        object.__setattr__(self, "validated_at", _utc(self.validated_at, "validated_at"))
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("Validation version must be a positive integer")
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
                raise ValueError("Solution validation review must be independent")
        if self.independent_review_required and self.reviewed_by is None:
            raise ValueError("This validation requires independent review before acceptance")
        if self.outcome == ExperimentOutcome.INVALIDATED:
            _text(self.invalidation_reason, "invalidation_reason")
        elif self.invalidation_reason is not None:
            raise ValueError("invalidation_reason is only valid for an invalidated validation")

    @property
    def validated_within_scope(self) -> bool:
        return self.outcome == ExperimentOutcome.VALIDATED

    @property
    def production_readiness_proven(self) -> bool:
        return False

    @property
    def adoption_approved(self) -> bool:
        return False
