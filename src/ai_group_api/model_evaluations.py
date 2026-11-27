"""Owner-only read endpoints for archived model evaluation reports."""
from fastapi import Depends, HTTPException, Query, Request

from ai_group_platform.authorized_evaluation_reports import EvaluationReportAccessDenied
from .dependencies import get_trusted_context


def _report(report):
    return {
        "evaluation_id": report.evaluation_id,
        "provider_id": report.provider_id,
        "model_id": report.model_id,
        "dataset_version": report.dataset_version,
        "started_at": report.started_at.isoformat(),
        "completed_at": report.completed_at.isoformat(),
        "pass_rate": str(report.pass_rate),
        "mean_factual_accuracy": str(report.mean_factual_accuracy),
        "mean_evidence_discipline": str(report.mean_evidence_discipline),
        "mean_language_quality": str(report.mean_language_quality),
        "p95_latency_ms": report.p95_latency_ms,
        "total_estimated_cost": str(report.total_estimated_cost),
        "results": [{
            "case_id": item.case_id, "accepted": item.accepted,
            "failed_checks": list(item.failed_checks),
            "latency_ms": item.observation.latency_ms,
            "input_tokens": item.observation.input_tokens,
            "output_tokens": item.observation.output_tokens,
            "estimated_cost": str(item.observation.estimated_cost),
        } for item in report.results],
    }


def register_evaluation_report_routes(app, service):
    if service is None:
        raise ValueError("Owner-authorized evaluation report service is required")

    async def list_reports(
        request: Request,
        provider_id: str | None = Query(default=None, max_length=200),
        model_id: str | None = Query(default=None, max_length=200),
        dataset_version: str | None = Query(default=None, max_length=200),
        limit: int = Query(default=50, ge=1, le=200),
        _context=Depends(get_trusted_context),
    ):
        try:
            reports = service.list_reports(
                request, provider_id=provider_id, model_id=model_id,
                dataset_version=dataset_version, limit=limit,
            )
            return {"items": [_report(item) for item in reports]}
        except EvaluationReportAccessDenied as exc:
            raise HTTPException(status_code=403, detail="owner_access_required") from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="invalid_evaluation_query") from exc

    app.add_api_route(
        "/api/v1/ai/model-evaluations", list_reports,
        methods=["GET"], tags=["ai-model-management"],
    )
