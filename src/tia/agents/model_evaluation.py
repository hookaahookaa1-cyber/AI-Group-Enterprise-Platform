"""Provider-neutral evaluation contracts for synthetic AI model benchmarks.

This module scores observations from an injected evaluator; it does not call
providers, execute model-generated tools, or treat model self-confidence as truth.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Callable, Mapping, Sequence
from uuid import uuid4

from tia.agents.model_routing import DataClassification


class ModelEvaluationError(RuntimeError):
    pass


def _score(value: Decimal | int | float, name: str) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a numeric score")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a valid score") from exc
    if not result.is_finite() or not Decimal("0") <= result <= Decimal("1"):
        raise ValueError(f"{name} must be between 0 and 1")
    return result


def _cost(value: Decimal | int | float, name: str) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a non-negative cost")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a valid cost") from exc
    if not result.is_finite() or result < 0:
        raise ValueError(f"{name} must be finite and non-negative")
    return result


def _non_negative_int(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")
    return value


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    case_id: str
    workload_id: str
    data_classification: DataClassification
    input_payload: Mapping[str, object]
    expected_output_contract: str
    dataset_version: str
    synthetic: bool = True
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("case_id", "workload_id", "expected_output_contract", "dataset_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 200:
                raise ValueError(f"{name} must be non-empty text <=200 characters")
        if not isinstance(self.data_classification, DataClassification):
            raise ValueError("invalid data classification")
        if self.synthetic is not True:
            raise ValueError("model evaluation datasets must be explicitly synthetic")
        if not isinstance(self.input_payload, Mapping):
            raise ValueError("input_payload must be a mapping")
        import json
        payload = dict(self.input_payload)
        json.dumps(payload, allow_nan=False)
        object.__setattr__(self, "input_payload", payload)
        tags = tuple(self.tags)
        if any(not isinstance(item, str) or not item.strip() for item in tags):
            raise ValueError("benchmark tags must be non-empty strings")
        object.__setattr__(self, "tags", tags)


@dataclass(frozen=True, slots=True)
class EvaluationThresholds:
    minimum_factual_accuracy: Decimal = Decimal("0.90")
    minimum_evidence_discipline: Decimal = Decimal("0.95")
    minimum_language_quality: Decimal = Decimal("0.85")
    maximum_latency_ms: int = 5000
    maximum_cost_per_case: Decimal = Decimal("0.05")
    require_structured_output: bool = True

    def __post_init__(self) -> None:
        for name in ("minimum_factual_accuracy", "minimum_evidence_discipline", "minimum_language_quality"):
            object.__setattr__(self, name, _score(getattr(self, name), name))
        object.__setattr__(self, "maximum_cost_per_case", _cost(self.maximum_cost_per_case, "maximum_cost_per_case"))
        _non_negative_int(self.maximum_latency_ms, "maximum_latency_ms")
        if not isinstance(self.require_structured_output, bool):
            raise ValueError("require_structured_output must be boolean")


@dataclass(frozen=True, slots=True)
class EvaluationObservation:
    provider_id: str
    model_id: str
    structured_output_valid: bool
    factual_accuracy: Decimal
    evidence_discipline: Decimal
    language_quality: Decimal
    latency_ms: int
    input_tokens: int
    output_tokens: int
    estimated_cost: Decimal

    def __post_init__(self) -> None:
        for name in ("provider_id", "model_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 128:
                raise ValueError(f"{name} is required")
        if not isinstance(self.structured_output_valid, bool):
            raise ValueError("structured_output_valid must be boolean")
        for name in ("factual_accuracy", "evidence_discipline", "language_quality", "estimated_cost"):
            value = self.estimated_cost if name == "estimated_cost" else getattr(self, name)
            if name == "estimated_cost":
                if isinstance(value, bool):
                    raise ValueError("estimated_cost must be non-negative")
                try:
                    value = value if isinstance(value, Decimal) else Decimal(str(value))
                except (InvalidOperation, TypeError, ValueError) as exc:
                    raise ValueError("estimated_cost must be valid Decimal") from exc
                if not value.is_finite() or value < 0:
                    raise ValueError("estimated_cost must be finite and non-negative")
            else:
                value = _score(value, name)
            object.__setattr__(self, name, value)
        for name in ("latency_ms", "input_tokens", "output_tokens"):
            _non_negative_int(getattr(self, name), name)


@dataclass(frozen=True, slots=True)
class EvaluationCaseResult:
    case_id: str
    accepted: bool
    failed_checks: tuple[str, ...]
    observation: EvaluationObservation


@dataclass(frozen=True, slots=True)
class ModelEvaluationReport:
    evaluation_id: str
    dataset_version: str
    provider_id: str
    model_id: str
    started_at: datetime
    completed_at: datetime
    results: tuple[EvaluationCaseResult, ...]
    pass_rate: Decimal
    mean_factual_accuracy: Decimal
    mean_evidence_discipline: Decimal
    mean_language_quality: Decimal
    p95_latency_ms: int
    total_estimated_cost: Decimal


class ModelEvaluationRunner:
    """Evaluate one candidate consistently against a fixed synthetic case set."""

    def __init__(self, thresholds: EvaluationThresholds | None = None):
        self.thresholds = thresholds or EvaluationThresholds()

    def run(
        self,
        cases: Sequence[BenchmarkCase],
        evaluator: Callable[[BenchmarkCase], EvaluationObservation],
    ) -> ModelEvaluationReport:
        cases = tuple(cases)
        if not cases:
            raise ValueError("at least one benchmark case is required")
        if len({case.case_id for case in cases}) != len(cases):
            raise ValueError("benchmark case IDs must be unique")
        if not callable(evaluator):
            raise TypeError("evaluator must be callable")
        versions = {case.dataset_version for case in cases}
        if len(versions) != 1:
            raise ValueError("one evaluation run must use exactly one dataset version")

        started = datetime.now(timezone.utc)
        results = []
        candidate = None
        for case in cases:
            observation = evaluator(case)
            if not isinstance(observation, EvaluationObservation):
                raise ModelEvaluationError("evaluator returned an invalid observation")
            identity = (observation.provider_id, observation.model_id)
            if candidate is None:
                candidate = identity
            elif identity != candidate:
                raise ModelEvaluationError("one evaluation run cannot mix provider/model candidates")
            failed = []
            limits = self.thresholds
            if limits.require_structured_output and not observation.structured_output_valid:
                failed.append("structured_output")
            if observation.factual_accuracy < limits.minimum_factual_accuracy:
                failed.append("factual_accuracy")
            if observation.evidence_discipline < limits.minimum_evidence_discipline:
                failed.append("evidence_discipline")
            if observation.language_quality < limits.minimum_language_quality:
                failed.append("language_quality")
            if observation.latency_ms > limits.maximum_latency_ms:
                failed.append("latency")
            if observation.estimated_cost > limits.maximum_cost_per_case:
                failed.append("cost")
            results.append(EvaluationCaseResult(case.case_id, not failed, tuple(failed), observation))

        completed = datetime.now(timezone.utc)
        observations = [item.observation for item in results]
        latencies = sorted(item.latency_ms for item in observations)
        p95_index = max(0, (95 * len(latencies) + 99) // 100 - 1)
        total = Decimal(len(results))
        return ModelEvaluationReport(
            evaluation_id=uuid4().hex,
            dataset_version=next(iter(versions)),
            provider_id=candidate[0],
            model_id=candidate[1],
            started_at=started,
            completed_at=completed,
            results=tuple(results),
            pass_rate=sum(1 for item in results if item.accepted) / total,
            mean_factual_accuracy=sum((item.factual_accuracy for item in observations), Decimal("0")) / total,
            mean_evidence_discipline=sum((item.evidence_discipline for item in observations), Decimal("0")) / total,
            mean_language_quality=sum((item.language_quality for item in observations), Decimal("0")) / total,
            p95_latency_ms=latencies[p95_index],
            total_estimated_cost=sum((item.estimated_cost for item in observations), Decimal("0")),
        )


DEFAULT_SYNTHETIC_BENCHMARK = (
    BenchmarkCase(
        "draft-ar-friendly-001", "tia.outreach.drafting", DataClassification.PUBLIC,
        {"language": "ar", "tone": "friendly_professional", "facts": ["request_catalogue", "ask_moq"]},
        "ApprovedMessageDraft", "tia-synthetic-v1", tags=("arabic", "drafting", "tone"),
    ),
    BenchmarkCase(
        "extract-en-rfq-001", "tia.request.extraction", DataClassification.PUBLIC,
        {"text": "Need 12 MT refined sunflower oil, CIF Alexandria, delivery in March."},
        "NormalizedTradeRequest", "tia-synthetic-v1", tags=("english", "extraction", "rfq"),
    ),
    BenchmarkCase(
        "verify-evidence-001", "tia.counterparty.evidence_review", DataClassification.PUBLIC,
        {"claims": ["manufacturer", "ISO certificate"], "evidence": ["website_about_page"]},
        "EvidenceAssessment", "tia-synthetic-v1", tags=("verification", "evidence"),
    ),
    BenchmarkCase(
        "commercial-summary-001", "tia.commercial.summary", DataClassification.INTERNAL,
        {"currency": "USD", "unit_cost": "820", "freight": "35", "insurance": "5", "quantity_mt": "20"},
        "LandedCostSummary", "tia-synthetic-v1", tags=("commercial", "calculation-check"),
    ),
)
