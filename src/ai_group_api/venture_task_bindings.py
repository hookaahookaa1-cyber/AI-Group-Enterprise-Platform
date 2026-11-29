"""Authenticated HTTP boundary for Foundation-authorized venture task bindings."""
from __future__ import annotations

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError
from group_operating_systems.strategy.venture_task_binding_application import (
    VentureTaskBindingApplicationError,
    VentureTaskBindingConflict,
    VentureTaskBindingNotFound,
    VentureTaskBindingPermissionDenied,
)
from group_operating_systems.strategy.venture_task_package_binding import (
    VentureTaskBindingError,
)

from .dependencies import get_trusted_context, require_csrf


class VentureTaskBindingCreateInput(BaseModel):
    plan_id: str = Field(min_length=1, max_length=128)
    source_work_package_id: str = Field(min_length=1, max_length=128)
    task_package_ref: str = Field(min_length=3, max_length=256)
    mapping_rationale: str = Field(min_length=1, max_length=10000)
    deliverable_mappings: list[tuple[str, str]] = Field(min_length=1, max_length=100)
    evidence_mappings: list[tuple[str, list[str]]] = Field(min_length=1, max_length=100)
    dependency_binding_refs: list[tuple[str, str]] = Field(default_factory=list, max_length=100)


class VentureTaskBindingReviewInput(BaseModel):
    approved: bool
    rationale: str = Field(min_length=1, max_length=10000)


def _proposal(record) -> dict[str, object]:
    return {
        "binding_id": record.binding_id,
        "plan_id": record.plan_id,
        "venture_brief_id": record.venture_brief_id,
        "scope": {
            "group_id": record.scope.group_id,
            "company_id": record.scope.company_id,
            "business_id": record.scope.business_id,
        },
        "source_work_package_id": record.source_work_package_id,
        "department_id": record.department_id,
        "task_package_ref": record.task_package_ref,
        "package_fingerprint": record.package_fingerprint,
        "mapping_rationale": record.mapping_rationale,
        "deliverable_mappings": [
            {"source_deliverable": source, "task_output_contract_ref": target}
            for source, target in record.deliverable_mappings
        ],
        "evidence_mappings": [
            {"source_requirement": source, "task_acceptance_criteria": list(targets)}
            for source, targets in record.evidence_mappings
        ],
        "dependency_binding_refs": [
            {"source_work_package_id": package_id, "binding_id": binding_ref}
            for package_id, binding_ref in record.dependency_binding_refs
        ],
        "proposed_by_principal_id": record.proposed_by_principal_id,
        "proposed_at": record.proposed_at,
        "proposal_fingerprint": record.proposal_fingerprint,
        "task_creation_authorized": False,
        "assignment_authorized": False,
        "dispatch_authorized": False,
    }


def _review(record) -> dict[str, object] | None:
    if record is None:
        return None
    return {
        "review_id": record.review_id,
        "binding_id": record.binding_id,
        "proposal_fingerprint": record.proposal_fingerprint,
        "reviewer_principal_id": record.reviewer_principal_id,
        "outcome": record.outcome.value,
        "rationale": record.rationale,
        "reviewed_at": record.reviewed_at,
        "task_creation_authorized": False,
        "assignment_authorized": False,
        "dispatch_authorized": False,
    }


def register_venture_task_binding_routes(app, service) -> None:
    if service is None:
        raise ValueError("Venture task binding application service is required")

    def translate_error(exc):
        if isinstance((
            AccessDeniedError, PermissionError, VentureTaskBindingPermissionDenied,
        ), type(exc)):
            raise HTTPException(status_code=403, detail="venture_task_binding_access_denied") from exc
        if isinstance(exc, VentureTaskBindingNotFound):
            raise HTTPException(status_code=404, detail="venture_task_binding_not_found") from exc
        if isinstance(exc, VentureTaskBindingConflict):
            raise HTTPException(status_code=409, detail="venture_task_binding_conflict") from exc
        if isinstance(exc, (VentureTaskBindingApplicationError, VentureTaskBindingError, ValueError, TypeError)):
            raise HTTPException(status_code=422, detail="invalid_venture_task_binding_request") from exc
        raise exc

    async def create_binding(
        payload: VentureTaskBindingCreateInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            proposal = service.create(
                context,
                plan_id=payload.plan_id,
                source_work_package_id=payload.source_work_package_id,
                task_package_ref=payload.task_package_ref,
                mapping_rationale=payload.mapping_rationale,
                deliverable_mappings=tuple(tuple(item) for item in payload.deliverable_mappings),
                evidence_mappings=tuple(
                    (source, tuple(targets)) for source, targets in payload.evidence_mappings
                ),
                dependency_binding_refs=tuple(
                    tuple(item) for item in payload.dependency_binding_refs
                ),
            )
            return _proposal(proposal)
        except Exception as exc:
            translate_error(exc)

    async def get_binding(
        binding_id: str,
        request: Request,
        context=Depends(get_trusted_context),
    ):
        try:
            proposal, review = service.get(context, binding_id)
            return {"proposal": _proposal(proposal), "review": _review(review)}
        except Exception as exc:
            translate_error(exc)

    async def list_bindings_for_plan(
        plan_id: str,
        request: Request,
        context=Depends(get_trusted_context),
    ):
        try:
            items = service.list_for_plan(context, plan_id)
            return {"items": [_proposal(item) for item in items], "count": len(items)}
        except Exception as exc:
            translate_error(exc)

    async def review_binding(
        binding_id: str,
        payload: VentureTaskBindingReviewInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            review = service.review(
                context, binding_id,
                approved=payload.approved,
                rationale=payload.rationale,
            )
            return _review(review)
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/strategy/venture-task-bindings",
        create_binding, methods=["POST"], status_code=201,
        tags=["strategy-venture-task-bindings"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-task-bindings/{binding_id}",
        get_binding, methods=["GET"], tags=["strategy-venture-task-bindings"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-evaluation-plans/{plan_id}/task-bindings",
        list_bindings_for_plan, methods=["GET"], tags=["strategy-venture-task-bindings"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-task-bindings/{binding_id}/review",
        review_binding, methods=["POST"], tags=["strategy-venture-task-bindings"],
    )
