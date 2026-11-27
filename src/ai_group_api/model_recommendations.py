"""Owner-only read API for evidence-backed model recommendations."""
from fastapi import Depends, HTTPException, Query, Request

from ai_group_platform.authorized_model_recommendations import ModelRecommendationAccessDenied
from .dependencies import get_trusted_context


def _recommendation(item):
    if item is None:
        return None
    return {
        "provider_id": item.provider_id,
        "model_id": item.model_id,
        "candidate_id": item.candidate_id,
        "evaluation_id": item.evaluation_id,
        "dataset_version": item.dataset_version,
        "case_count": item.case_count,
        "quality_score": str(item.quality_score),
        "p95_latency_ms": item.p95_latency_ms,
        "cost_per_case": str(item.cost_per_case),
        "composite_score": str(item.composite_score) if item.composite_score is not None else None,
        "eligible": item.eligible,
        "reasons": list(item.reasons),
    }


def register_model_recommendation_routes(app, service):
    if service is None:
        raise ValueError("Owner-authorized model recommendation service is required")

    async def get_recommendations(
        request: Request,
        dataset_version: str = Query(min_length=1, max_length=200),
        _context=Depends(get_trusted_context),
    ):
        try:
            result = service.get_recommendations(request, dataset_version=dataset_version)
        except ModelRecommendationAccessDenied as exc:
            raise HTTPException(status_code=403, detail="owner_access_required") from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="invalid_model_recommendation_query") from exc
        return {
            "dataset_version": result.dataset_version,
            "generated_for": result.generated_for,
            "recommendation": _recommendation(result.recommendation),
            "comparisons": [_recommendation(item) for item in result.comparisons],
            "confidence": result.confidence,
            "limitations": list(result.limitations),
        }

    app.add_api_route(
        "/api/v1/ai/model-recommendations", get_recommendations,
        methods=["GET"], tags=["ai-model-management"],
    )
