"""Authenticated HTTP routes for the governed catalog approval workflow."""
from fastapi import Depends, HTTPException
from group_foundation.errors import AccessDeniedError
from pydantic import BaseModel, Field

from group_foundation.models import Scope
from .dependencies import get_trusted_context, require_csrf
from group_operating_systems.catalog.approval_application import (
    CatalogApprovalApplicationError,
    CatalogApprovalConcurrencyConflict,
    CatalogApprovalNotFound,
    CatalogApprovalPermissionDenied,
)


class CatalogApprovalCreateInput(BaseModel):
    package_ref: str = Field(min_length=1, max_length=512)
    group_id: str = Field(min_length=1, max_length=256)
    company_id: str | None = Field(default=None, max_length=256)
    business_id: str | None = Field(default=None, max_length=256)


class CatalogApprovalDecisionInput(BaseModel):
    expected_version: int = Field(ge=1)
    approved: bool
    reason: str = Field(default="", max_length=10000)


class CatalogApprovalTransitionInput(BaseModel):
    expected_version: int = Field(ge=1)
    reason: str = Field(default="", max_length=10000)


def _payload(case, version):
    return {
        "case_id": case.case_id,
        "package_ref": case.package_ref,
        "package_fingerprint": case.package_fingerprint,
        "department_id": case.department_id,
        "scope": {
            "group_id": case.scope.group_id,
            "company_id": case.scope.company_id,
            "business_id": case.scope.business_id,
        },
        "preparer_principal_id": case.preparer_principal_id,
        "status": case.status.value,
        "version": version,
        "created_at": case.created_at,
        "updated_at": case.updated_at,
        "submitted_at": case.submitted_at,
        "reviewer_principal_id": case.reviewer_principal_id,
        "reviewer_outcome": case.reviewer_outcome,
        "ceo_principal_id": case.ceo_principal_id,
        "ceo_outcome": case.ceo_outcome,
        "department_director_principal_id": case.department_director_principal_id,
        "department_director_outcome": case.department_director_outcome,
    }


def register_catalog_approval_routes(app, service) -> None:
    if service is None:
        raise ValueError("Catalog approval application service is required")

    def translate(exc):
        if isinstance(exc, (CatalogApprovalPermissionDenied, AccessDeniedError, PermissionError)):
            raise HTTPException(status_code=403, detail="catalog_approval_access_denied") from exc
        if isinstance(exc, CatalogApprovalNotFound):
            raise HTTPException(status_code=404, detail="catalog_approval_not_found") from exc
        if isinstance(exc, CatalogApprovalConcurrencyConflict):
            raise HTTPException(status_code=409, detail="catalog_approval_version_or_snapshot_conflict") from exc
        if isinstance(exc, (CatalogApprovalApplicationError, ValueError, TypeError, PermissionError)):
            raise HTTPException(status_code=422, detail="invalid_catalog_approval_operation") from exc
        raise exc

    async def create(payload: CatalogApprovalCreateInput, context=Depends(require_csrf)):
        try:
            case, version = service.create(
                context, package_ref=payload.package_ref,
                scope=Scope(payload.group_id, company_id=payload.company_id, business_id=payload.business_id),
            )
            return _payload(case, version)
        except Exception as exc:
            translate(exc)

    async def get(case_id: str, context=Depends(get_trusted_context)):
        try:
            case, version = service.get(context, case_id)
            return _payload(case, version)
        except Exception as exc:
            translate(exc)

    async def events(case_id: str, context=Depends(get_trusted_context)):
        try:
            rows = service.events(context, case_id)
            return [{
                "version": item["version"],
                "event_type": item["event_type"],
                "actor_principal_id": item["actor_principal_id"],
                "occurred_at": item["occurred_at"],
                "status": item["record"].status.value,
            } for item in rows]
        except Exception as exc:
            translate(exc)

    async def submit(case_id: str, payload: CatalogApprovalTransitionInput, context=Depends(require_csrf)):
        try:
            case, version = service.submit(context, case_id, expected_version=payload.expected_version)
            return _payload(case, version)
        except Exception as exc:
            translate(exc)

    async def review(case_id: str, payload: CatalogApprovalDecisionInput, context=Depends(require_csrf)):
        try:
            case, version = service.review(
                context, case_id, expected_version=payload.expected_version,
                approved=payload.approved, reason=payload.reason,
            )
            return _payload(case, version)
        except Exception as exc:
            translate(exc)

    async def ceo(case_id: str, payload: CatalogApprovalDecisionInput, context=Depends(require_csrf)):
        try:
            case, version = service.approve_as_ceo(
                context, case_id, expected_version=payload.expected_version,
                approved=payload.approved, reason=payload.reason,
            )
            return _payload(case, version)
        except Exception as exc:
            translate(exc)

    async def director(case_id: str, payload: CatalogApprovalDecisionInput, context=Depends(require_csrf)):
        try:
            case, version = service.approve_as_department_director(
                context, case_id, expected_version=payload.expected_version,
                approved=payload.approved, reason=payload.reason,
            )
            return _payload(case, version)
        except Exception as exc:
            translate(exc)

    async def withdraw(case_id: str, payload: CatalogApprovalTransitionInput, context=Depends(require_csrf)):
        try:
            case, version = service.withdraw(
                context, case_id, expected_version=payload.expected_version, reason=payload.reason,
            )
            return _payload(case, version)
        except Exception as exc:
            translate(exc)

    app.add_api_route("/api/v1/catalog-approvals", create, methods=["POST"], status_code=201, tags=["catalog-approvals"])
    app.add_api_route("/api/v1/catalog-approvals/{case_id}", get, methods=["GET"], tags=["catalog-approvals"])
    app.add_api_route("/api/v1/catalog-approvals/{case_id}/events", events, methods=["GET"], tags=["catalog-approvals"])
    app.add_api_route("/api/v1/catalog-approvals/{case_id}/submit", submit, methods=["POST"], tags=["catalog-approvals"])
    app.add_api_route("/api/v1/catalog-approvals/{case_id}/review", review, methods=["POST"], tags=["catalog-approvals"])
    app.add_api_route("/api/v1/catalog-approvals/{case_id}/ceo-decision", ceo, methods=["POST"], tags=["catalog-approvals"])
    app.add_api_route("/api/v1/catalog-approvals/{case_id}/department-decision", director, methods=["POST"], tags=["catalog-approvals"])
    app.add_api_route("/api/v1/catalog-approvals/{case_id}/withdraw", withdraw, methods=["POST"], tags=["catalog-approvals"])
