"""Authenticated API boundary for Company Factory venture classification."""
from __future__ import annotations

from uuid import uuid4

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError
from group_operating_systems.strategy.venture_classification import (
    VentureClassificationAssessment, VentureClassificationError,
    VentureClassificationNotFound, VentureClassificationConflict,
    VentureClassificationRecord,
)
from .dependencies import get_trusted_context, require_csrf


class VentureClassificationInput(BaseModel):
    finite_objective: bool = False
    defined_deliverables: bool = False
    closure_or_handoff_criteria: bool = False
    recurring_value_delivery: bool = False
    ongoing_support_or_operations: bool = False
    repeatable_revenue_model: bool = False
    independent_management_required: bool = False
    independent_data_or_permission_isolation_required: bool = False
    distinct_risk_or_regulatory_scope: bool = False
    separate_budget_or_kpi_ownership_required: bool = False
    source_refs: list[str] = Field(default_factory=list, max_length=100)
    assumptions: list[str] = Field(default_factory=list, max_length=100)
    unknowns: list[str] = Field(default_factory=list, max_length=100)


def _classification(record: VentureClassificationRecord) -> dict[str, object]:
    return {
        "classification_id": record.classification_id,
        "brief_id": record.brief_id,
        "scope": {
            "group_id": record.scope.group_id,
            "company_id": record.scope.company_id,
            "business_id": record.scope.business_id,
        },
        "recommendation": record.recommendation.value,
        "confidence": record.confidence.value,
        "confidence_rationale": record.confidence_rationale,
        "rationale": list(record.rationale),
        "source_refs": list(record.source_refs),
        "source_refs_independently_verified": record.source_refs_independently_verified,
        "assumptions": list(record.assumptions),
        "unknowns": list(record.unknowns),
        "separate_company_reasons": list(record.separate_company_reasons),
        "legal_entity_status": record.legal_entity_status,
        "created_by": record.created_by,
        "created_at": record.created_at,
        "version": record.version,
        "provisioning_authorized": False,
        "evaluation_dispatch_authorized": False,
        "legal_formation_authorized": False,
        "launch_authorized": False,
    }


def register_venture_classification_routes(app, service) -> None:
    if service is None:
        raise ValueError("A Foundation-authorized venture classification service is required")

    def translate_error(exc):
        if isinstance(exc, (AccessDeniedError, PermissionError)):
            raise HTTPException(status_code=403, detail="venture_classification_access_denied") from exc
        if isinstance(exc, VentureClassificationNotFound):
            raise HTTPException(status_code=404, detail="venture_classification_not_found") from exc
        if isinstance(exc, VentureClassificationConflict):
            raise HTTPException(status_code=409, detail="venture_classification_conflict") from exc
        if isinstance(exc, (VentureClassificationError, ValueError, TypeError)):
            raise HTTPException(status_code=422, detail="invalid_venture_classification_request") from exc
        raise exc

    async def classify(
        brief_id: str,
        payload: VentureClassificationInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            assessment = VentureClassificationAssessment(
                **payload.model_dump(exclude_unset=True),
                source_refs=tuple(payload.source_refs),
                assumptions=tuple(payload.assumptions),
                unknowns=tuple(payload.unknowns),
            )
            result = service.classify(
                context, brief_id, assessment,
                classification_id="VCL-" + uuid4().hex.upper(),
                correlation_id=request.state.correlation_id,
            )
            return _classification(result)
        except Exception as exc:
            translate_error(exc)

    async def get_latest(
        brief_id: str,
        request: Request,
        context=Depends(get_trusted_context),
    ):
        try:
            return _classification(service.get_latest(
                context, brief_id, correlation_id=request.state.correlation_id,
            ))
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/strategy/venture-intakes/{brief_id}/classification",
        classify, methods=["POST"], status_code=201,
        tags=["strategy-venture-classification"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-intakes/{brief_id}/classification",
        get_latest, methods=["GET"], tags=["strategy-venture-classification"],
    )
