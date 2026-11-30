"""Authenticated API boundary for the Owner-only venture decision gate."""
from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, Field
from typing import Literal

from group_foundation.errors import AccessDeniedError
from group_operating_systems.strategy.venture_owner_decision import (
    OwnerVentureDecision, VentureOwnerDecisionError,
    VentureOwnerDecisionNotFound, VentureOwnerDecisionConflict,
)
from .dependencies import get_trusted_context, require_csrf


class OwnerDecisionInput(BaseModel):
    decision: Literal[
        "approve_proceed", "approve_limited_pilot",
        "request_more_information", "defer", "reject",
    ]
    rationale: str = Field(min_length=1, max_length=10000)
    risk_acceptance: bool = False
    risk_acceptance_rationale: str = Field(default="", max_length=10000)
    override_reason: str = Field(default="", max_length=10000)


def _decision(record) -> dict[str, object]:
    return {
        "decision_id": record.decision_id,
        "report_id": record.report_id,
        "plan_id": record.plan_id,
        "classification_id": record.classification_id,
        "venture_brief_id": record.venture_brief_id,
        "scope": {
            "group_id": record.scope.group_id,
            "company_id": record.scope.company_id,
            "business_id": record.scope.business_id,
        },
        "decision": record.decision.value,
        "rationale": record.rationale,
        "decided_by_principal_id": record.decided_by_principal_id,
        "decided_by_employee_id": record.decided_by_employee_id,
        "decided_at": record.decided_at,
        "risk_acceptance": record.risk_acceptance,
        "risk_acceptance_rationale": record.risk_acceptance_rationale,
        "override_reason": record.override_reason,
        "task_dispatch_authorized": record.task_dispatch_authorized,
        "spend_authorized": record.spend_authorized,
        "company_formation_authorized": record.company_formation_authorized,
        "external_commitments_authorized": record.external_commitments_authorized,
    }


def register_venture_owner_decision_routes(app, service) -> None:
    if service is None:
        raise ValueError("Owner decision service is required")

    def translate_error(exc):
        if isinstance(exc, (AccessDeniedError, PermissionError)):
            raise HTTPException(status_code=403, detail="venture_owner_decision_access_denied") from exc
        if isinstance(exc, VentureOwnerDecisionNotFound):
            raise HTTPException(status_code=404, detail="venture_owner_decision_not_found") from exc
        if isinstance(exc, VentureOwnerDecisionConflict):
            raise HTTPException(status_code=409, detail="venture_owner_decision_already_recorded") from exc
        if isinstance(exc, (VentureOwnerDecisionError, ValueError, TypeError)):
            raise HTTPException(status_code=422, detail="invalid_venture_owner_decision") from exc
        raise exc

    async def record_decision(
        report_id: str,
        payload: OwnerDecisionInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            result = service.record(
                context, report_id,
                decision=OwnerVentureDecision(payload.decision),
                rationale=payload.rationale,
                risk_acceptance=payload.risk_acceptance,
                risk_acceptance_rationale=payload.risk_acceptance_rationale,
                override_reason=payload.override_reason,
                correlation_id=request.state.correlation_id,
            )
            return _decision(result)
        except Exception as exc:
            translate_error(exc)

    async def get_decision(
        report_id: str,
        request: Request,
        context=Depends(get_trusted_context),
    ):
        try:
            return _decision(service.get(
                context, report_id, correlation_id=request.state.correlation_id,
            ))
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/strategy/venture-evaluation-reports/{report_id}/owner-decision",
        record_decision, methods=["POST"], status_code=201,
        tags=["strategy-venture-owner-decision"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-evaluation-reports/{report_id}/owner-decision",
        get_decision, methods=["GET"], tags=["strategy-venture-owner-decision"],
    )
