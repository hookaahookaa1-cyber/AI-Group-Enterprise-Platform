"""Authenticated HTTP boundary for the optional D07 venture-intake service."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4
from typing import Literal

from fastapi import Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from group_operating_systems.strategy.venture_intake import (
    VentureIntakeBrief, VentureIntakeConflict, VentureIntakeError,
    VentureIntakeNotFound, VentureIntakeStatus,
)
from .dependencies import get_trusted_context, require_csrf


class VentureScopeInput(BaseModel):
    group_id: str = Field(min_length=1, max_length=128)
    company_id: str | None = Field(default=None, max_length=128)
    business_id: str | None = Field(default=None, max_length=128)

    def to_scope(self) -> Scope:
        return Scope(self.group_id, company_id=self.company_id, business_id=self.business_id)


class VentureIntakeCreateInput(BaseModel):
    scope: VentureScopeInput
    title: str = Field(min_length=1, max_length=300)
    initial_description: str = Field(min_length=1, max_length=10000)
    problem_hypothesis: str = Field(default="", max_length=5000)
    target_customer_hypothesis: str = Field(default="", max_length=5000)
    proposed_solution_hypothesis: str = Field(default="", max_length=5000)
    geography_hypothesis: str = Field(default="", max_length=2000)
    revenue_hypothesis: str = Field(default="", max_length=2000)
    constraints: list[str] = Field(default_factory=list, max_length=100)
    assumptions: list[str] = Field(default_factory=list, max_length=100)
    unknowns: list[str] = Field(default_factory=list, max_length=100)
    unverified_source_refs: list[str] = Field(default_factory=list, max_length=100)


class VentureIntakeUpdateInput(BaseModel):
    expected_version: int = Field(ge=1)
    title: str | None = Field(default=None, min_length=1, max_length=300)
    initial_description: str | None = Field(default=None, min_length=1, max_length=10000)
    problem_hypothesis: str | None = Field(default=None, max_length=5000)
    target_customer_hypothesis: str | None = Field(default=None, max_length=5000)
    proposed_solution_hypothesis: str | None = Field(default=None, max_length=5000)
    geography_hypothesis: str | None = Field(default=None, max_length=2000)
    revenue_hypothesis: str | None = Field(default=None, max_length=2000)
    constraints: list[str] | None = Field(default=None, max_length=100)
    assumptions: list[str] | None = Field(default=None, max_length=100)
    unknowns: list[str] | None = Field(default=None, max_length=100)
    unverified_source_refs: list[str] | None = Field(default=None, max_length=100)
    status: Literal["draft", "clarifying", "ready_for_discovery", "closed"] | None = None
    closure_reason: str | None = Field(default=None, max_length=2000)


def _brief(record: VentureIntakeBrief) -> dict[str, object]:
    return {
        "brief_id": record.brief_id,
        "scope": {
            "group_id": record.scope.group_id,
            "company_id": record.scope.company_id,
            "business_id": record.scope.business_id,
        },
        "title": record.title,
        "initial_description": record.initial_description,
        "problem_hypothesis": record.problem_hypothesis,
        "target_customer_hypothesis": record.target_customer_hypothesis,
        "proposed_solution_hypothesis": record.proposed_solution_hypothesis,
        "geography_hypothesis": record.geography_hypothesis,
        "revenue_hypothesis": record.revenue_hypothesis,
        "constraints": list(record.constraints),
        "assumptions": list(record.assumptions),
        "unknowns": list(record.unknowns),
        "unverified_source_refs": list(record.unverified_source_refs),
        "status": record.status.value,
        "closure_reason": record.closure_reason,
        "created_by": record.created_by,
        "created_at": record.created_at,
        "updated_by": record.updated_by,
        "updated_at": record.updated_at,
        "version": record.version,
    }


def register_venture_intake_routes(app, service) -> None:
    if service is None:
        raise ValueError("A Foundation-authorized venture intake service is required")

    def translate_error(exc):
        if isinstance(exc, (AccessDeniedError, PermissionError)):
            raise HTTPException(status_code=403, detail="venture_intake_access_denied") from exc
        if isinstance(exc, VentureIntakeNotFound):
            raise HTTPException(status_code=404, detail="venture_intake_not_found") from exc
        if isinstance(exc, VentureIntakeConflict):
            raise HTTPException(status_code=409, detail="venture_intake_version_conflict") from exc
        if isinstance(exc, (VentureIntakeError, ValueError, TypeError)):
            raise HTTPException(status_code=422, detail="invalid_venture_intake_request") from exc
        raise exc

    async def create_brief(
        payload: VentureIntakeCreateInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            now = datetime.now(timezone.utc).isoformat()
            brief = VentureIntakeBrief(
                brief_id="VBI-" + uuid4().hex.upper(),
                scope=payload.scope.to_scope(),
                title=payload.title,
                initial_description=payload.initial_description,
                created_by=context.principal.employee_id,
                created_at=now,
                updated_by=context.principal.employee_id,
                updated_at=now,
                problem_hypothesis=payload.problem_hypothesis,
                target_customer_hypothesis=payload.target_customer_hypothesis,
                proposed_solution_hypothesis=payload.proposed_solution_hypothesis,
                geography_hypothesis=payload.geography_hypothesis,
                revenue_hypothesis=payload.revenue_hypothesis,
                constraints=tuple(payload.constraints),
                assumptions=tuple(payload.assumptions),
                unknowns=tuple(payload.unknowns),
                unverified_source_refs=tuple(payload.unverified_source_refs),
            )
            result = service.create(
                context, brief, correlation_id=request.state.correlation_id,
            )
            return _brief(result)
        except Exception as exc:
            translate_error(exc)

    async def get_brief(
        brief_id: str,
        request: Request,
        _context=Depends(get_trusted_context),
    ):
        try:
            return _brief(service.get(
                _context, brief_id, correlation_id=request.state.correlation_id,
            ))
        except Exception as exc:
            translate_error(exc)

    async def list_briefs(
        request: Request,
        group_id: str = Query(min_length=1, max_length=128),
        company_id: str | None = Query(default=None, max_length=128),
        business_id: str | None = Query(default=None, max_length=128),
        limit: int = Query(default=100, ge=1, le=500),
        context=Depends(get_trusted_context),
    ):
        try:
            records = service.list_for_scope(
                context, Scope(group_id, company_id=company_id, business_id=business_id),
                limit=limit, correlation_id=request.state.correlation_id,
            )
            return {"items": [_brief(item) for item in records], "count": len(records)}
        except Exception as exc:
            translate_error(exc)

    async def update_brief(
        brief_id: str,
        payload: VentureIntakeUpdateInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        changes = payload.model_dump(exclude_unset=True, exclude={"expected_version"})
        if not changes:
            raise HTTPException(status_code=422, detail="venture_intake_update_empty")
        try:
            result = service.update(
                context, brief_id, expected_version=payload.expected_version,
                changes=changes, correlation_id=request.state.correlation_id,
            )
            return _brief(result)
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/strategy/venture-intakes", create_brief,
        methods=["POST"], status_code=201, tags=["strategy-venture-intake"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-intakes", list_briefs,
        methods=["GET"], tags=["strategy-venture-intake"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-intakes/{brief_id}", get_brief,
        methods=["GET"], tags=["strategy-venture-intake"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-intakes/{brief_id}", update_brief,
        methods=["PATCH"], tags=["strategy-venture-intake"],
    )
