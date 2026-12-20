"""Non-persistent AD-044 intake, assessment and benefits reference records.

The module records evidence and the final Owner-approved Model A weights/priority
rule. It does not calculate a weighted score, classify risks, create an innovation
portfolio, approve stage gates, authorize spend/development/adoption, or store metrics.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum

from group_foundation.models import Scope
from .experimentation import _identifier, _references, _text, _utc


class InnovationIntakeSource(StrEnum):
    OWNER = "owner"
    DEPARTMENT = "department"
    OPERATING_BUSINESS = "operating_business"
    AUTHORIZED_EXTERNAL_CONTRIBUTOR = "authorized_external_contributor"


class InnovationIntakeStatus(StrEnum):
    SUBMITTED = "submitted"
    REGISTERED = "registered"
    UNDER_ASSESSMENT = "under_assessment"


class InnovationStage(StrEnum):
    DISCOVERY = "discovery"
    RESEARCH = "research"
    FEASIBILITY = "feasibility"
    EXPERIMENT = "experiment"
    PROTOTYPE = "prototype"
    DEVELOPMENT = "development"
    ADOPTION = "adoption"

class StageGateEvidenceReadiness(StrEnum):
    MISSING_EVIDENCE_AND_QUESTIONS = "missing_evidence_and_questions"
    MISSING_EVIDENCE = "missing_evidence"
    UNRESOLVED_QUESTIONS = "unresolved_questions"
    READY_FOR_AUTHORITY_REVIEW = "ready_for_authority_review"



class BaselineAvailability(StrEnum):
    AVAILABLE = "available"
    NOT_AVAILABLE = "not_available"
    NOT_APPLICABLE = "not_applicable"

class InnovationScoringCriterion(StrEnum):
    COMMERCIAL_VALUE_EXPECTED_RETURN = "commercial_value_expected_return"
    STRATEGIC_FIT = "strategic_fit"
    PROBLEM_SIZE_DEMAND = "problem_size_demand"
    TECHNICAL_FEASIBILITY = "technical_feasibility"
    OPERATIONAL_FEASIBILITY = "operational_feasibility"
    RISK_COMPLIANCE = "risk_compliance"
    EVIDENCE_QUALITY = "evidence_quality"


# Final Owner-approved Model A weights. Values are proportions, not criterion scores.
MODEL_A_WEIGHTS: tuple[tuple[InnovationScoringCriterion, Decimal], ...] = (
    (InnovationScoringCriterion.COMMERCIAL_VALUE_EXPECTED_RETURN, Decimal("0.25")),
    (InnovationScoringCriterion.STRATEGIC_FIT, Decimal("0.15")),
    (InnovationScoringCriterion.PROBLEM_SIZE_DEMAND, Decimal("0.15")),
    (InnovationScoringCriterion.TECHNICAL_FEASIBILITY, Decimal("0.15")),
    (InnovationScoringCriterion.OPERATIONAL_FEASIBILITY, Decimal("0.10")),
    (InnovationScoringCriterion.RISK_COMPLIANCE, Decimal("0.10")),
    (InnovationScoringCriterion.EVIDENCE_QUALITY, Decimal("0.10")),
)
MODEL_A_PRIORITY_THRESHOLD = Decimal("75")


class CriticalRiskStatus(StrEnum):
    UNASSESSED = "unassessed"
    CLEAR = "clear"
    UNRESOLVED = "unresolved"


class InnovationPriorityDisposition(StrEnum):
    AWAITING_RISK_ASSESSMENT = "awaiting_risk_assessment"
    BLOCKED_CRITICAL_RISK = "blocked_critical_risk"
    AWAITING_SCORE = "awaiting_score"
    BELOW_PRIORITY_THRESHOLD = "below_priority_threshold"
    PRIORITY_ELIGIBLE = "priority_eligible"


def determine_innovation_priority(
    overall_score: Decimal | int | str | None,
    critical_risk_status: CriticalRiskStatus,
) -> InnovationPriorityDisposition:
    """Apply the approved >=75 threshold and critical-risk veto to a supplied /100 score.

    This function does not calculate the score or classify risks. Those remain governed
    by the approved rubric implementation and canonical risk owner, respectively.
    """
    risk_status = CriticalRiskStatus(critical_risk_status)
    if risk_status is CriticalRiskStatus.UNRESOLVED:
        return InnovationPriorityDisposition.BLOCKED_CRITICAL_RISK
    if risk_status is CriticalRiskStatus.UNASSESSED:
        return InnovationPriorityDisposition.AWAITING_RISK_ASSESSMENT
    if overall_score is None:
        return InnovationPriorityDisposition.AWAITING_SCORE
    try:
        score = Decimal(str(overall_score))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("overall_score must be a finite decimal from 0 to 100") from exc
    if not score.is_finite() or score < 0 or score > 100:
        raise ValueError("overall_score must be a finite decimal from 0 to 100")
    if score >= MODEL_A_PRIORITY_THRESHOLD:
        return InnovationPriorityDisposition.PRIORITY_ELIGIBLE
    return InnovationPriorityDisposition.BELOW_PRIORITY_THRESHOLD



@dataclass(frozen=True, slots=True)
class InnovationIntakeRecord:
    """Idea intake only; it is not automatically an AD-019 opportunity or portfolio item."""

    intake_id: str
    scope: Scope
    title: str
    problem_or_need: str
    proposed_change: str
    innovation_domain: str
    intended_beneficiary: str
    source_type: InnovationIntakeSource
    source_ref: str
    submitted_by: str
    submitted_at: datetime
    evidence_refs: tuple[str, ...]
    status: InnovationIntakeStatus = InnovationIntakeStatus.SUBMITTED
    source_authorization_ref: str | None = None

    def __post_init__(self) -> None:
        for name in ("intake_id", "source_ref", "submitted_by"):
            _identifier(getattr(self, name), name)
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        for name in ("title", "problem_or_need", "proposed_change", "innovation_domain", "intended_beneficiary"):
            _text(getattr(self, name), name)
        object.__setattr__(self, "source_type", InnovationIntakeSource(self.source_type))
        object.__setattr__(self, "status", InnovationIntakeStatus(self.status))
        object.__setattr__(self, "submitted_at", _utc(self.submitted_at, "submitted_at"))
        object.__setattr__(self, "evidence_refs", _references(self.evidence_refs, "evidence_refs", minimum=0))
        if self.source_type == InnovationIntakeSource.AUTHORIZED_EXTERNAL_CONTRIBUTOR:
            _identifier(self.source_authorization_ref, "source_authorization_ref")
        elif self.source_authorization_ref is not None:
            _identifier(self.source_authorization_ref, "source_authorization_ref")

    @property
    def source_authorization_verified(self) -> bool:
        """The external authority reference is recorded, not verified by this model."""
        return False


@dataclass(frozen=True, slots=True)
class InnovationCriterionAssessment:
    """Criterion score copied from a separately approved, versioned rubric."""

    criterion_ref: str
    score: Decimal
    rationale: str
    evidence_refs: tuple[str, ...]

    def __post_init__(self) -> None:
        _identifier(self.criterion_ref, "criterion_ref")
        _text(self.rationale, "rationale")
        try:
            score = Decimal(str(self.score))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError("criterion score must be a finite decimal") from exc
        if not score.is_finite():
            raise ValueError("criterion score must be a finite decimal")
        object.__setattr__(self, "score", score)
        object.__setattr__(self, "evidence_refs", _references(self.evidence_refs, "evidence_refs", minimum=0))


@dataclass(frozen=True, slots=True)
class InnovationAssessmentRecord:
    """Evidence assessment; rubric and aggregation remain externally governed."""

    assessment_id: str
    intake_id: str
    scope: Scope
    rubric_ref: str
    rubric_version: str
    rubric_approval_ref: str
    criteria: tuple[InnovationCriterionAssessment, ...]
    assessed_by: str
    assessed_at: datetime
    aggregation_method_ref: str | None = None
    overall_score: Decimal | None = None
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("assessment_id", "intake_id", "rubric_ref", "rubric_version", "rubric_approval_ref", "assessed_by"):
            _identifier(getattr(self, name), name)
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        if not isinstance(self.criteria, tuple) or not 1 <= len(self.criteria) <= 50:
            raise ValueError("assessment requires 1–50 immutable criterion assessments")
        if any(not isinstance(item, InnovationCriterionAssessment) for item in self.criteria):
            raise ValueError("criteria must contain InnovationCriterionAssessment records")
        criterion_refs = tuple(item.criterion_ref for item in self.criteria)
        if len(set(criterion_refs)) != len(criterion_refs):
            raise ValueError("assessment criterion references must be unique")
        object.__setattr__(self, "assessed_at", _utc(self.assessed_at, "assessed_at"))
        object.__setattr__(self, "evidence_refs", _references(self.evidence_refs, "evidence_refs", minimum=0))
        if self.overall_score is None:
            if self.aggregation_method_ref is not None:
                raise ValueError("aggregation_method_ref requires an explicit overall_score")
        else:
            try:
                score = Decimal(str(self.overall_score))
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise ValueError("overall_score must be a finite decimal") from exc
            if not score.is_finite():
                raise ValueError("overall_score must be a finite decimal")
            object.__setattr__(self, "overall_score", score)
            _identifier(self.aggregation_method_ref, "aggregation_method_ref")


@dataclass(frozen=True, slots=True)
class InnovationStageGateEvidence:
    """Evidence-readiness snapshot; only the owning authority can make a gate decision."""

    review_id: str
    intake_id: str
    scope: Scope
    stage: InnovationStage
    required_evidence_refs: tuple[str, ...]
    supplied_evidence_refs: tuple[str, ...]
    unresolved_questions: tuple[str, ...]
    risk_refs: tuple[str, ...]
    finance_refs: tuple[str, ...]
    legal_ip_refs: tuple[str, ...]
    prepared_by: str
    prepared_at: datetime
    canonical_decision_ref: str | None = None
    decision_owner_ref: str | None = None

    def __post_init__(self) -> None:
        for name in ("review_id", "intake_id", "prepared_by"):
            _identifier(getattr(self, name), name)
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        object.__setattr__(self, "stage", InnovationStage(self.stage))
        for name in ("required_evidence_refs", "supplied_evidence_refs", "risk_refs", "finance_refs", "legal_ip_refs"):
            object.__setattr__(self, name, _references(getattr(self, name), name, minimum=0))
        if not isinstance(self.unresolved_questions, tuple):
            raise ValueError("unresolved_questions must be an immutable tuple")
        questions = tuple(_text(item, "unresolved_questions", 512) for item in self.unresolved_questions)
        object.__setattr__(self, "unresolved_questions", questions)
        object.__setattr__(self, "prepared_at", _utc(self.prepared_at, "prepared_at"))
        if self.canonical_decision_ref is not None:
            _identifier(self.canonical_decision_ref, "canonical_decision_ref")
        if self.decision_owner_ref is not None:
            _identifier(self.decision_owner_ref, "decision_owner_ref")
        if self.canonical_decision_ref is None and self.decision_owner_ref is not None:
            raise ValueError("decision_owner_ref requires a canonical decision reference")

    @property
    def missing_evidence_refs(self) -> tuple[str, ...]:
        """Required references not yet supplied; preserves the declared requirement order."""
        supplied = set(self.supplied_evidence_refs)
        return tuple(ref for ref in self.required_evidence_refs if ref not in supplied)

    @property
    def evidence_complete(self) -> bool:
        return not self.missing_evidence_refs and not self.unresolved_questions

    @property
    def evidence_readiness(self) -> StageGateEvidenceReadiness:
        """Report documentary readiness only; never infer risk clearance or gate approval."""
        has_missing_evidence = bool(self.missing_evidence_refs)
        has_unresolved_questions = bool(self.unresolved_questions)
        if has_missing_evidence and has_unresolved_questions:
            return StageGateEvidenceReadiness.MISSING_EVIDENCE_AND_QUESTIONS
        if has_missing_evidence:
            return StageGateEvidenceReadiness.MISSING_EVIDENCE
        if has_unresolved_questions:
            return StageGateEvidenceReadiness.UNRESOLVED_QUESTIONS
        return StageGateEvidenceReadiness.READY_FOR_AUTHORITY_REVIEW

    @property
    def gate_approved(self) -> bool:
        return False


@dataclass(frozen=True, slots=True)
class InnovationBenefitMeasurementPlan:
    """Measurement plan referencing AD-041 metrics and AD-029 finance evidence."""

    plan_id: str
    intake_id: str
    scope: Scope
    metric_ref: str
    metric_definition_version: str
    baseline_availability: BaselineAvailability
    measurement_method: str
    measurement_starts_at: datetime
    measurement_ends_at: datetime
    accountable_owner_ref: str
    prepared_by: str
    prepared_at: datetime
    baseline_observation_ref: str | None = None
    target_ref: str | None = None
    finance_cost_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("plan_id", "intake_id", "metric_ref", "metric_definition_version", "accountable_owner_ref", "prepared_by"):
            _identifier(getattr(self, name), name)
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        _text(self.measurement_method, "measurement_method")
        object.__setattr__(self, "baseline_availability", BaselineAvailability(self.baseline_availability))
        object.__setattr__(self, "measurement_starts_at", _utc(self.measurement_starts_at, "measurement_starts_at"))
        object.__setattr__(self, "measurement_ends_at", _utc(self.measurement_ends_at, "measurement_ends_at"))
        object.__setattr__(self, "prepared_at", _utc(self.prepared_at, "prepared_at"))
        if self.measurement_ends_at <= self.measurement_starts_at:
            raise ValueError("measurement end must be later than its start")
        if self.baseline_availability == BaselineAvailability.AVAILABLE:
            _identifier(self.baseline_observation_ref, "baseline_observation_ref")
        elif self.baseline_observation_ref is not None:
            raise ValueError("baseline observation ref is only valid when baseline is available")
        if self.target_ref is not None:
            _identifier(self.target_ref, "target_ref")
        object.__setattr__(self, "finance_cost_refs", _references(self.finance_cost_refs, "finance_cost_refs", minimum=0))
