"""Authenticated HTTP routes for the Owner AI model management surface."""

from __future__ import annotations

from typing import Literal

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, Field

from ai_group_platform.authorized_model_configuration import ModelConfigurationAccessDenied
from ai_group_platform.model_registry import ModelConfigurationConflict, ModelConfigurationNotFound
from tia.agents.model_routing import DataClassification, ModelRoute, ModelTarget, ModelTier
from .dependencies import get_trusted_context, require_csrf


class ModelTargetInput(BaseModel):
    target_id: str = Field(min_length=1, max_length=128)
    provider_id: str = Field(min_length=1, max_length=128)
    model_id: str = Field(min_length=1, max_length=128)
    tier: Literal["local", "free", "paid"]
    allowed_classifications: list[Literal["public", "internal", "business_confidential", "restricted"]] = Field(min_length=1)
    enabled: bool = True
    provider_account_id: str | None = Field(default=None, min_length=1, max_length=160)
    provider_project_id: str | None = Field(default=None, min_length=1, max_length=160)
    quota_scope_id: str | None = Field(default=None, min_length=1, max_length=160)
    api_surface: str | None = Field(default=None, min_length=1, max_length=160)
    secret_reference_id: str | None = Field(default=None, min_length=1, max_length=160)


class ModelRouteInput(BaseModel):
    workload_id: str = Field(min_length=1, max_length=200)
    primary_target_id: str = Field(min_length=1, max_length=128)
    fallback_target_ids: list[str] = Field(default_factory=list)


class ModelConfigurationInput(BaseModel):
    expected_version: int = Field(ge=0)
    change_reason: str = Field(min_length=1, max_length=500)
    targets: list[ModelTargetInput]
    routes: list[ModelRouteInput]


class ModelRollbackInput(BaseModel):
    to_version: int = Field(ge=1)
    expected_version: int = Field(ge=0)
    change_reason: str = Field(min_length=1, max_length=500)


def _snapshot(snapshot) -> dict[str, object]:
    return {
        "scope_id": snapshot.scope_id,
        "version": snapshot.version,
        "created_at": snapshot.created_at.isoformat(),
        "created_by": snapshot.created_by,
        "change_reason": snapshot.change_reason,
        "action": snapshot.action,
        "targets": [{
            "target_id": item.target_id,
            "provider_id": item.provider_id,
            "model_id": item.model_id,
            "tier": item.tier.value,
            "allowed_classifications": [value.value for value in item.allowed_classifications],
            "enabled": item.enabled,
            "provider_account_id": item.provider_account_id,
            "provider_project_id": item.provider_project_id,
            "quota_scope_id": item.quota_scope_id,
            "api_surface": item.api_surface,
            "secret_reference_id": item.secret_reference_id,
        } for item in snapshot.targets],
        "routes": [{
            "workload_id": item.workload_id,
            "primary_target_id": item.primary_target_id,
            "fallback_target_ids": list(item.fallback_target_ids),
        } for item in snapshot.routes],
    }


def register_model_management_routes(app, service) -> None:
    if service is None:
        raise ValueError("An Owner-authorized model configuration service is required")

    def translate_error(exc):
        if isinstance(exc, ModelConfigurationAccessDenied):
            raise HTTPException(status_code=403, detail="owner_access_required") from exc
        if isinstance(exc, ModelConfigurationNotFound):
            raise HTTPException(status_code=404, detail="model_configuration_not_found") from exc
        if isinstance(exc, ModelConfigurationConflict):
            raise HTTPException(status_code=409, detail="model_configuration_version_conflict") from exc
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=422, detail="invalid_model_configuration") from exc
        raise exc

    async def get_configuration(scope_id: str, request: Request, _context=Depends(get_trusted_context)):
        try:
            return _snapshot(service.get_current(request, scope_id=scope_id))
        except Exception as exc:
            translate_error(exc)

    async def save_configuration(
        scope_id: str, payload: ModelConfigurationInput, request: Request,
        _context=Depends(require_csrf),
    ):
        try:
            targets = tuple(ModelTarget(
                target_id=item.target_id, provider_id=item.provider_id,
                model_id=item.model_id, tier=ModelTier(item.tier),
                allowed_classifications=tuple(DataClassification(value) for value in item.allowed_classifications),
                enabled=item.enabled,
                provider_account_id=item.provider_account_id,
                provider_project_id=item.provider_project_id,
                quota_scope_id=item.quota_scope_id,
                api_surface=item.api_surface,
                secret_reference_id=item.secret_reference_id,
            ) for item in payload.targets)
            routes = tuple(ModelRoute(
                workload_id=item.workload_id, primary_target_id=item.primary_target_id,
                fallback_target_ids=tuple(item.fallback_target_ids),
            ) for item in payload.routes)
            result = service.save(
                request, scope_id=scope_id, targets=targets, routes=routes,
                change_reason=payload.change_reason, expected_version=payload.expected_version,
            )
            return _snapshot(result)
        except Exception as exc:
            translate_error(exc)

    async def rollback_configuration(
        scope_id: str, payload: ModelRollbackInput, request: Request,
        _context=Depends(require_csrf),
    ):
        try:
            result = service.rollback(
                request, scope_id=scope_id, to_version=payload.to_version,
                change_reason=payload.change_reason, expected_version=payload.expected_version,
            )
            return _snapshot(result)
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/ai/model-configurations/{scope_id}",
        get_configuration, methods=["GET"], tags=["ai-model-management"],
    )
    app.add_api_route(
        "/api/v1/ai/model-configurations/{scope_id}",
        save_configuration, methods=["PUT"], tags=["ai-model-management"],
    )
    app.add_api_route(
        "/api/v1/ai/model-configurations/{scope_id}/rollback",
        rollback_configuration, methods=["POST"], tags=["ai-model-management"],
    )
