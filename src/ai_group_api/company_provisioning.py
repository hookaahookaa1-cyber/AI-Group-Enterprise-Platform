"""Owner-authenticated Company Factory provisioning endpoint."""
from __future__ import annotations

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError, RecordNotFoundError
from group_operating_systems.strategy.company_blueprint import CompanyBlueprintNotFound
from group_operating_systems.strategy.company_provisioning import (
    CompanyProvisioningApplicationService, CompanyProvisioningError,
    CompanyProvisioningConflict, CompanyProvisioningRecord,
)
from .dependencies import require_csrf


class CompanyProvisioningInput(BaseModel):
    approval_request_id: str = Field(min_length=1, max_length=128)


def _provisioning(record: CompanyProvisioningRecord) -> dict[str, object]:
    return {
        "provisioning_id": record.provisioning_id,
        "blueprint_id": record.blueprint_id,
        "blueprint_version": record.blueprint_version,
        "approval_request_id": record.approval_request_id,
        "scope_mode": record.scope_mode.value,
        "group_id": record.group_id,
        "company_id": record.company_id,
        "business_id": record.business_id,
        "company_created": record.company_created,
        "business_created": record.business_created,
        "status": record.status.value,
        "created_by": record.created_by,
        "created_at": record.created_at,
        "legal_entity_created": record.legal_entity_created,
        "permissions_granted": record.permissions_granted,
        "workforce_provisioned": record.workforce_provisioned,
        "systems_provisioned": record.systems_provisioned,
        "launch_authorized": record.launch_authorized,
    }


def register_company_provisioning_routes(app, service: CompanyProvisioningApplicationService) -> None:
    if service is None:
        raise ValueError("Company Factory provisioning service is required")

    async def provision(
        blueprint_id: str,
        payload: CompanyProvisioningInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            record = service.provision(
                context, blueprint_id,
                approval_request_id=payload.approval_request_id,
                correlation_id=request.state.correlation_id,
            )
            return _provisioning(record)
        except (AccessDeniedError, PermissionError) as exc:
            raise HTTPException(status_code=403, detail="company_provisioning_owner_approval_required") from exc
        except CompanyBlueprintNotFound as exc:
            raise HTTPException(status_code=404, detail="company_blueprint_not_found") from exc
        except CompanyProvisioningConflict as exc:
            raise HTTPException(status_code=409, detail="company_blueprint_already_provisioned") from exc
        except (CompanyProvisioningError, RecordNotFoundError, ValueError, TypeError) as exc:
            raise HTTPException(status_code=409, detail="company_provisioning_precondition_failed") from exc

    app.add_api_route(
        "/api/v1/company-factory/blueprints/{blueprint_id}/provision",
        provision, methods=["POST"], status_code=201,
        tags=["company-factory-provisioning"],
    )
