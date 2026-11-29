"""Authenticated API for creating an unassigned Draft task from an approved venture binding."""
from __future__ import annotations

from typing import Any

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, Field

from group_operating_systems.strategy.venture_task_binding_application import VentureTaskBindingNotFound
from group_operating_systems.strategy.venture_approved_draft_task_creation import (
    VentureDraftTaskCreationError,
    VentureDraftTaskCreationPermissionDenied,
)

from .dependencies import require_csrf


class VentureDraftTaskCreateInput(BaseModel):
    inputs: dict[str, Any] = Field(default_factory=dict)
    priority: str = Field(default="normal", min_length=1, max_length=64)
    due_at: str | None = Field(default=None, max_length=128)


def register_venture_draft_task_creation_routes(app, service) -> None:
    if service is None:
        raise ValueError("Venture approved Draft-task creation service is required")

    async def create_draft_task(
        binding_id: str,
        payload: VentureDraftTaskCreateInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            task = service.create_draft(
                context,
                binding_id,
                inputs=payload.inputs,
                priority=payload.priority,
                due_at=payload.due_at,
            )
            return {
                "task_id": task.task_id,
                "title": task.title,
                "scope": {
                    "group_id": task.scope.group_id,
                    "company_id": task.scope.company_id,
                    "business_id": task.scope.business_id,
                },
                "status": task.status.value,
                "version": task.version,
                "assignee_id": None,
                "due_at": task.due_at,
                "created_at": task.created_at,
                "task_creation_authorized": False,
                "assignment_authorized": False,
                "dispatch_authorized": False,
            }
        except VentureTaskBindingNotFound as exc:
            raise HTTPException(
                status_code=404,
                detail="venture_task_binding_not_found",
            ) from exc
        except VentureDraftTaskCreationPermissionDenied as exc:
            raise HTTPException(
                status_code=403,
                detail="venture_draft_task_creation_denied",
            ) from exc
        except VentureDraftTaskCreationError as exc:
            raise HTTPException(
                status_code=422,
                detail="venture_draft_task_creation_rejected",
            ) from exc

    app.add_api_route(
        "/api/v1/strategy/venture-task-bindings/{binding_id}/create-draft-task",
        create_draft_task,
        methods=["POST"],
        status_code=201,
        tags=["strategy-venture-draft-tasks"],
    )
