"""Advisory model comparison using like-for-like archived evaluation reports.

This module never changes routing, approves providers, or authorizes spend.
Only reports from the exact requested synthetic dataset version are comparable.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable

from tia.agents.model_evaluation import ModelEvaluationReport
from .model_catalog import ModelCandidateSnapshot


@dataclass(frozen=True, slots=True)
class RecommendationPolicy:
    minimum_factual_accuracy: Decimal = Decimal("0.90")
    minimum_evidence_discipline: Decimal = Decimal("0.95")
    minimum_language_quality: Decimal = Decimal("0.85")
    maximum_p95_latency_ms: int = 5000
    maximum_cost_per_case: Decimal = Decimal("0.05")
    quality_weight: Decimal = Decimal("0.70")
    latency_weight: Decimal = Decimal("0.15")
    cost_weight: Decimal = Decimal("0.15")

    def __post_init__(self) -> None:
        for name in (
            "minimum_factual_accuracy", "minimum_evidence_discipline",
            "minimum_language_quality", "maximum_cost_per_case",
            "quality_weight", "latency_weight", "cost_weight",
        ):
            value = getattr(self, name)
            if isinstance(value, bool):
                raise ValueError(f"{name} must be a finite Decimal")
            try:
                parsed = value if isinstance(value, Decimal) else Decimal(str(value))
            except Exception as exc:
                raise ValueError(f"{name} must be a finite Decimal") from exc
            if not parsed.is_finite() or parsed < 0:
                raise ValueError(f"{name} must be finite and non-negative")
            if name.startswith("minimum_") and parsed > 1:
                raise ValueError(f"{name} must be between 0 and 1")
            object.__setattr__(self, name, parsed)
        if (
            isinstance(self.maximum_p95_latency_ms, bool)
            or not isinstance(self.maximum_p95_latency_ms, int)
            or self.maximum_p95_latency_ms < 0
        ):
            raise ValueError("maximum_p95_latency_ms must be a non-negative integer")
        if self.quality_weight + self.latency_weight + self.cost_weight != Decimal("1"):
            raise ValueError("recommendation weights must sum exactly to 1")


@dataclass(frozen=True, slots=True)
class ModelRecommendation:
    provider_id: str
    model_id: str
    candidate_id: str
    evaluation_id: str
    dataset_version: str
    case_count: int
    quality_score: Decimal
    p95_latency_ms: int
    cost_per_case: Decimal
    composite_score: Decimal | None
    eligible: bool
    reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ModelRecommendationReport:
    dataset_version: str
    generated_for: str
    recommendation: ModelRecommendation | None
    comparisons: tuple[ModelRecommendation, ...]
    confidence: str
    limitations: tuple[str, ...]


def _inverse_normalized(value: Decimal, minimum: Decimal, maximum: Decimal) -> Decimal:
    if maximum == minimum:
        return Decimal("1")
    return (maximum - value) / (maximum - minimum)


def recommend_models(
    candidates: Iterable[ModelCandidateSnapshot],
    reports: Iterable[ModelEvaluationReport],
    *,
    dataset_version: str,
    policy: RecommendationPolicy | None = None,
) -> ModelRecommendationReport:
    """Rank catalogue candidates from their latest same-dataset archived report.

    Candidate/provider/model identity must match exactly. Retired candidates and
    candidates without an evaluation on the requested dataset are not compared.
    """
    if not isinstance(dataset_version, str) or not dataset_version.strip():
        raise ValueError("dataset_version is required")
    policy = policy or RecommendationPolicy()
    candidate_map = {}
    for snapshot in candidates:
        item = snapshot.candidate
        if item.status == "retired":
            continue
        key = (item.provider_id, item.model_id)
        candidate_map[key] = item.candidate_id

    latest = {}
    for report in reports:
        if report.dataset_version != dataset_version:
            continue
        key = (report.provider_id, report.model_id)
        if key not in candidate_map or not report.results:
            continue
        previous = latest.get(key)
        if previous is None or (report.completed_at, report.evaluation_id) > (
            previous.completed_at, previous.evaluation_id
        ):
            latest[key] = report

    provisional = []
    for (provider_id, model_id), report in latest.items():
        count = len(report.results)
        cost_per_case = report.total_estimated_cost / Decimal(count)
        quality = (
            report.mean_factual_accuracy
            + report.mean_evidence_discipline
            + report.mean_language_quality
        ) / Decimal("3")
        reasons = []
        if report.mean_factual_accuracy < policy.minimum_factual_accuracy:
            reasons.append("below_minimum_factual_accuracy")
        if report.mean_evidence_discipline < policy.minimum_evidence_discipline:
            reasons.append("below_minimum_evidence_discipline")
        if report.mean_language_quality < policy.minimum_language_quality:
            reasons.append("below_minimum_language_quality")
        if report.p95_latency_ms > policy.maximum_p95_latency_ms:
            reasons.append("above_maximum_p95_latency")
        if cost_per_case > policy.maximum_cost_per_case:
            reasons.append("above_maximum_cost_per_case")
        provisional.append({
            "provider_id": provider_id,
            "model_id": model_id,
            "candidate_id": candidate_map[(provider_id, model_id)],
            "evaluation_id": report.evaluation_id,
            "dataset_version": report.dataset_version,
            "case_count": count,
            "quality_score": quality,
            "p95_latency_ms": report.p95_latency_ms,
            "cost_per_case": cost_per_case,
            "eligible": not reasons,
            "reasons": tuple(reasons),
        })

    eligible = [item for item in provisional if item["eligible"]]
    if eligible:
        latencies = [Decimal(item["p95_latency_ms"]) for item in eligible]
        costs = [item["cost_per_case"] for item in eligible]
        min_latency, max_latency = min(latencies), max(latencies)
        min_cost, max_cost = min(costs), max(costs)
        for item in eligible:
            latency_score = _inverse_normalized(
                Decimal(item["p95_latency_ms"]), min_latency, max_latency
            )
            cost_score = _inverse_normalized(
                item["cost_per_case"], min_cost, max_cost
            )
            item["composite_score"] = (
                policy.quality_weight * item["quality_score"]
                + policy.latency_weight * latency_score
                + policy.cost_weight * cost_score
            )
    for item in provisional:
        item.setdefault("composite_score", None)

    comparisons = tuple(
        ModelRecommendation(**item)
        for item in sorted(
            provisional,
            key=lambda item: (
                item["eligible"],
                item["composite_score"] if item["composite_score"] is not None else Decimal("-1"),
                item["quality_score"],
                -item["p95_latency_ms"],
                -item["case_count"],
                item["provider_id"],
                item["model_id"],
            ),
            reverse=True,
        )
    )
    winner = next((item for item in comparisons if item.eligible), None)
    eligible_count = len(eligible)
    max_cases = max((item.case_count for item in comparisons), default=0)
    confidence = (
        "high" if eligible_count >= 3 and max_cases >= 20
        else "medium" if eligible_count >= 2 and max_cases >= 5
        else "low"
    )
    limitations = (
        "advisory_only_no_route_or_provider_activation",
        "comparison_limited_to_exact_dataset_version",
        "synthetic_benchmark_results_are_not_independent_real_world_truth",
        "cost_is_evaluation_estimate_not_a_provider_quote",
    )
    return ModelRecommendationReport(
        dataset_version=dataset_version,
        generated_for="owner_review",
        recommendation=winner,
        comparisons=comparisons,
        confidence=confidence,
        limitations=limitations,
    )
