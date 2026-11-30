"""Authenticated HTTP boundary for versioned Company Blueprint creation/read."""
from __future__ import annotations

from uuid import uuid4

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError
from group_operating_systems.strategy.company_blueprint import (
    CompanyBlueprintInput, CompanyBlueprintError, CompanyBlueprintNotFound,
    CompanyBlueprintConflict, CompanyBlueprintRecord,
)
from .dependencies import get_trusted_context, require_csrf


class CompanyBlueprintCreateInput(BaseModel):
    report_id: str = Field(min_length=1, max_length=128)
    scope_mode: str = Field(min_length=1, max_length=64)
    business_proposition: str = Field(min_length=1, max_length=10000)
    target_customers: list[str] = Field(min_length=1, max_length=100)
    products_services: list[str] = Field(min_length=1, max_length=100)
    value_streams: list[str] = Field(min_length=1, max_length=100)
    workflows: list[str] = Field(min_length=1, max_length=200)
    functions: list[str] = Field(min_length=1, max_length=100)
    workforce_roles: list[str] = Field(min_length=1, max_length=200)
    systems: list[str] = Field(min_length=1, max_length=200)
    interfaces: list[str] = Field(min_length=1, max_length=100)
    data_domains: list[str] = Field(min_length=1, max_length=100)
    integrations: list[str] = Field(default_factory=list, max_length=200)
    risk_controls: list[str] = Field(min_length=1, max_length=200)
    dependencies: list[str] = Field(default_factory=list, max_length=200)
    budget_assumptions: list[str] = Field(default_factory=list, max_length=100)
    evidence_refs: list[str] = Field(default_factory=list, max_length=100)
    assumptions: list[str] = Field(default_factory=list, max_length=100)
    unknowns: list[str] = Field(default_factory=list, max_length=100)
    proposed_company_name: str = Field(default="", max_length=300)
    proposed_business_name: str = Field(min_length=1, max_length=300)
    pilot_scope: str = Field(default="", max_length=5000)
    pilot_success_criteria: list[str] = Field(default_factory=list, max_length=100)


def _blueprint(record: CompanyBlueprintRecord) -> dict[str, object]:
    return {
        "blueprint_id": record.blueprint_id,
        "brief_id": record.brief_id,
        "report_id": record.report_id,
        "classification_id": record.classification_id,
        "owner_decision_id": record.owner_decision_id,
        "scope": {
            "group_id": record.scope.group_id,
            "company_id": record.scope.company_id,
            "business_id": record.scope.business_id,
        },
        "scope_mode": record.scope_mode.value,
        "business_proposition": record.business_proposition,
        "target_customers": list(record.target_customers),
        "products_services": list(record.products_services),
        "value_streams": list(record.value_streams),
        "workflows": list(record.workflows),
        "functions": list(record.functions),
        "workforce_roles": list(record.workforce_roles),
        "systems": list(record.systems),
        "interfaces": list(record.interfaces),
        "data_domains": list(record.data_domains),
        "integrations": list(record.integrations),
        "risk_controls": list(record.risk_controls),
        "dependencies": list(record.dependencies),
        "budget_assumptions": list(record.budget_assumptions),
        "evidence_refs": list(record.evidence_refs),
        "assumptions": list(record.assumptions),
        "unknowns": list(record.unknowns),
        "proposed_company_name": record.proposed_company_name,
        "proposed_business_name": record.proposed_business_name,
        "pilot_scope": record.pilot_scope,
        "pilot_success_criteria": list(record.pilot_success_criteria),
        "source_refs_independently_verified": record.source_refs_independently_verified,
        "status": record.status.value,
        "version": record.version,
        "created_by": record.created_by,
        "created_at": record.created_at,
        "company_record_created": record.company_record_created,
        "legal_entity_created": record.legal_entity_created,
        "permissions_granted": record.permissions_granted,
        "provisioning_authorized": record.provisioning_authorized,
        "launch_authorized": record.launch_authorized,
    }


def register_company_blueprint_routes(app, service) -> None:
    if service is None:
        raise ValueError("A governed Company Blueprint service is required")

    def translate_error(exc):
        if isinstance(exc, (AccessDeniedError, PermissionError)):
            raise HTTPException(status_code=403, detail="company_blueprint_access_denied") from exc
        if isinstance(exc, CompanyBlueprintNotFound):
            raise HTTPException(status_code=404, detail="company_blueprint_not_found") from exc
        if isinstance(exc, CompanyBlueprintConflict):
            raise HTTPException(status_code=409, detail="company_blueprint_conflict") from exc
        if isinstance(exc, (CompanyBlueprintError, ValueError, TypeError)):
            raise HTTPException(status_code=422, detail="invalid_company_blueprint_request") from exc
        raise exc

    async def create_blueprint(
        brief_id: str,
        payload: CompanyBlueprintCreateInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            data = payload.model_dump(exclude={"report_id"})
            for field in (
                "target_customers", "products_services", "value_streams", "workflows",
                "functions", "workforce_roles", "systems", "interfaces", "data_domains",
                "integrations", "risk_controls", "dependencies", "budget_assumptions",
                "evidence_refs", "assumptions", "unknowns", "pilot_success_criteria",
            ):
                data[field] = tuple(data[field])
            blueprint_input = CompanyBlueprintInput(**data)
            record = service.create(
                context, brief_id, blueprint_input, report_id=payload.report_id,
                blueprint_id="CBP-" + uuid4().hex.upper(),
                correlation_id=request.state.correlation_id,
            )
            return _blueprint(record)
        except Exception as exc:
            translate_error(exc)

    async def get_blueprint(
        brief_id: str,
        request: Request,
        context=Depends(get_trusted_context),
    ):
        try:
            return _blueprint(service.get_latest(
                context, brief_id, correlation_id=request.state.correlation_id,
            ))
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/strategy/venture-intakes/{brief_id}/company-blueprints",
        create_blueprint, methods=["POST"], status_code=201,
        tags=["company-factory-blueprints"],
    )
    app.add_api_route(
        "/api/v1/strategy/venture-intakes/{brief_id}/company-blueprints/latest",
        get_blueprint, methods=["GET"], tags=["company-factory-blueprints"],
    )
