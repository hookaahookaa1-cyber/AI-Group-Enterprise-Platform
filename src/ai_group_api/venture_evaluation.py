"""Authenticated HTTP boundary for non-dispatch venture evaluation plans."""
from __future__ import annotations

from uuid import uuid4

from fastapi import Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from group_operating_systems.strategy.venture_intake import VentureIntakeStatus
from group_operating_systems.strategy.venture_classification import (
    VentureClassificationKind, VentureClassificationNotFound,
)
from group_operating_systems.strategy.venture_evaluation import (
    VentureEvaluationError, VentureEvaluationNotFound, VentureEvaluationConflict,
    VentureProfile, build_venture_evaluation_plan,
)
from .dependencies import get_trusted_context, require_csrf


class VentureEvaluationCreateInput(BaseModel):
    venture_kind: str = Field(min_length=1, max_length=300)
    tags: list[str] = Field(default_factory=list, max_length=100)


def _plan(plan) -> dict[str, object]:
    return {
        "plan_id": plan.plan_id,
        "classification_id": plan.classification_id,
        "venture_brief_id": plan.venture_brief_id,
        "scope": {
            "group_id": plan.scope.group_id,
            "company_id": plan.scope.company_id,
            "business_id": plan.scope.business_id,
        },
        "venture_kind": plan.venture_kind,
        "selected_departments": list(plan.selected_departments),
        "selection_reasons": [
            {"department_id": department, "reason": reason}
            for department, reason in plan.selection_reasons
        ],
        "work_packages": [
            {
                "package_id": item.package_id,
                "department_id": item.department_id,
                "purpose": item.purpose,
                "deliverable_contracts": list(item.deliverable_contracts),
                "evidence_requirements": list(item.evidence_requirements),
                "depends_on": list(item.depends_on),
            }
            for item in plan.work_packages
        ],
        "independent_review": {
            "required": plan.independent_review.required,
            "reviewer_must_be_distinct_from_preparers": plan.independent_review.reviewer_must_be_distinct_from_preparers,
            "reviewer_must_be_distinct_from_owner_decider": plan.independent_review.reviewer_must_be_distinct_from_owner_decider,
            "review_areas": list(plan.independent_review.review_areas),
        },
        "status": plan.status,
        "dispatch_authorized": plan.dispatch_authorized,
        "owner_approval_required_for_commitments": plan.owner_approval_required_for_commitments,
    }


def register_venture_evaluation_routes(
    app, *, intake_service, evaluation_service, classification_service,
) -> None:
    if intake_service is None or evaluation_service is None or classification_service is None:
        raise ValueError("Foundation-authorized intake, classification and evaluation services are required")

    def translate_error(exc):
        if isinstance(exc, (AccessDeniedError, PermissionError)):
            raise HTTPException(status_code=403, detail="venture_evaluation_access_denied") from exc
        if isinstance(exc, VentureEvaluationNotFound):
            raise HTTPException(status_code=404, detail="venture_evaluation_not_found") from exc
        if isinstance(exc, VentureEvaluationConflict):
            raise HTTPException(status_code=409, detail="venture_evaluation_conflict") from exc
        if isinstance(exc, (VentureEvaluationError, ValueError, TypeError)):
            raise HTTPException(status_code=422, detail="invalid_venture_evaluation_request") from exc
        raise exc

    async def create_plan(
        brief_id: str,
        payload: VentureEvaluationCreateInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            brief = intake_service.get(
                context, brief_id, correlation_id=request.state.correlation_id,
            )
            if brief.status != VentureIntakeStatus.READY_FOR_DISCOVERY:
                raise HTTPException(
                    status_code=409, detail="venture_intake_not_ready_for_discovery",
                )
            try:
                classification = classification_service.get_latest(
                    context, brief_id, correlation_id=request.state.correlation_id,
                )
            except VentureClassificationNotFound as exc:
                raise HTTPException(
                    status_code=409, detail="venture_intake_not_classified",
                ) from exc
            if classification.recommendation not in {
                VentureClassificationKind.CONTINUING_OPERATING_BUSINESS,
                VentureClassificationKind.PLATFORM_COMPANY_PROPOSAL,
            }:
                raise HTTPException(
                    status_code=409,
                    detail="venture_classification_not_eligible_for_business_evaluation",
                )
            plan = build_venture_evaluation_plan(
                brief,
                VentureProfile(payload.venture_kind, tuple(payload.tags)),
                plan_id="VEP-" + uuid4().hex.upper(),
                classification_id=classification.classification_id,
            )
            saved = evaluation_service.create(
                context, plan, correlation_id=request.state.correlation_id,
            )
            return _plan(saved)
        except HTTPException:
            raise
        except Exception as exc:
            translate_error(exc)

    async def get_plan(
        plan_id: str,
        request: Request,
        context=Depends(get_trusted_context),
    ):
        try:
            return _plan(evaluation_service.get(
                context, plan_id, correlation_id=request.state.correlation_id,
            ))
        except Exception as exc:
            translate_error(exc)

    async def list_plans(
        request: Request,
        group_id: str = Query(min_length=1, max_length=128),
        company_id: str | None = Query(default=None, max_length=128),
        business_id: str | None = Query(default=None, max_length=128),
        limit: int = Query(default=100, ge=1, le=500),
        context=Depends(get_trusted_context),
    ):
        try:
            plans = evaluation_service.list_for_scope(
                context, Scope(group_id, company_id=company_id, business_id=business_id),
                limit=limit, correlation_id=request.state.correlation_id,
            )
            return {"items": [_plan(item) for item in plans], "count": len(plans)}
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/strategy/venture-intakes/{brief_id}/evaluation-plans",
        create_plan, methods=["POST"], status_code=201,
        tags=["strategy-venture-evaluation"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-evaluation-plans/{plan_id}",
        get_plan, methods=["GET"], tags=["strategy-venture-evaluation"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-evaluation-plans",
        list_plans, methods=["GET"], tags=["strategy-venture-evaluation"],
    )
