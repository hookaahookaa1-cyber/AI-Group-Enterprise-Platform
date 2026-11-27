"""Owner-only read API for model research candidates."""
from __future__ import annotations

from fastapi import Depends, HTTPException, Query, Request

from ai_group_platform.authorized_model_catalog import ModelCatalogAccessDenied
from ai_group_platform.model_catalog import ModelCatalogNotFound
from .dependencies import get_trusted_context


def _candidate(snapshot):
    item = snapshot.candidate
    return {
        "candidate_id": item.candidate_id,
        "provider_id": item.provider_id,
        "model_id": item.model_id,
        "tier": item.tier,
        "status": item.status,
        "context_window_tokens": item.context_window_tokens,
        "input_price_per_million": str(item.input_price_per_million) if item.input_price_per_million is not None else None,
        "output_price_per_million": str(item.output_price_per_million) if item.output_price_per_million is not None else None,
        "capabilities": list(item.capabilities),
        "rate_limit_notes": item.rate_limit_notes,
        "privacy_notes": item.privacy_notes,
        "region_notes": item.region_notes,
        "strengths": list(item.strengths),
        "limitations": list(item.limitations),
        "sources": [{
            "url": source.url, "label": source.label,
            "checked_at": source.checked_at.isoformat(),
        } for source in item.sources],
        "last_verified_at": item.last_verified_at.isoformat() if item.last_verified_at else None,
        "version": snapshot.version,
        "recorded_at": snapshot.recorded_at.isoformat(),
        "recorded_by": snapshot.recorded_by,
        "change_reason": snapshot.change_reason,
    }


def register_model_catalog_routes(app, service) -> None:
    if service is None:
        raise ValueError("An Owner-authorized model catalogue service is required")

    def translate(exc):
        if isinstance(exc, ModelCatalogAccessDenied):
            raise HTTPException(status_code=403, detail="owner_access_required") from exc
        if isinstance(exc, ModelCatalogNotFound):
            raise HTTPException(status_code=404, detail="model_candidate_not_found") from exc
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=422, detail="invalid_model_catalog_query") from exc
        raise exc

    async def list_candidates(
        request: Request, status: str | None = Query(default=None),
        limit: int = Query(default=100, ge=1, le=500),
        _context=Depends(get_trusted_context),
    ):
        try:
            records = service.list_current(request, status=status, limit=limit)
            return {"items": [_candidate(item) for item in records]}
        except Exception as exc:
            translate(exc)

    async def get_candidate(
        candidate_id: str, request: Request,
        _context=Depends(get_trusted_context),
    ):
        try:
            return _candidate(service.get_current(request, candidate_id=candidate_id))
        except Exception as exc:
            translate(exc)

    async def candidate_audit(
        candidate_id: str, request: Request,
        limit: int = Query(default=100, ge=1, le=500),
        _context=Depends(get_trusted_context),
    ):
        try:
            return {"items": list(service.list_audit(request, candidate_id=candidate_id, limit=limit))}
        except Exception as exc:
            translate(exc)

    app.add_api_route("/api/v1/ai/model-candidates", list_candidates, methods=["GET"], tags=["ai-model-management"])
    app.add_api_route("/api/v1/ai/model-candidates/{candidate_id}", get_candidate, methods=["GET"], tags=["ai-model-management"])
    app.add_api_route("/api/v1/ai/model-candidates/{candidate_id}/audit", candidate_audit, methods=["GET"], tags=["ai-model-management"])
