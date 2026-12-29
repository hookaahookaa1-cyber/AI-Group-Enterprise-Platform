"""Authenticated HTTP routes for TIA counterparty and evidence intake."""

from __future__ import annotations

from uuid import uuid4
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from tia.companies.models import CounterpartyProfile, CounterpartyRole
from tia.application import TIAResearchIntegrationError
from tia.companies.sqlite_repository import CounterpartyAlreadyExists, CounterpartyNotFound
from tia.evidence.models import (
    EvidenceClassification, EvidenceItem, EvidencePolarity,
)
from tia.evidence.sqlite_repository import EvidenceAlreadyExists, EvidenceNotFound
from tia.verification.models import VerificationOutcome
from tia.website_intelligence.inspection import WebsiteInspectionError
from tia.website_intelligence.pinned_http import WebsiteFetchError
from tia.website_intelligence.url_policy import UnsafeWebsiteURLError
from tia.requests.sqlite_repository import TradeRequestNotFound
from .dependencies import get_trusted_context, require_csrf


class TIAScopeInput(BaseModel):
    group_id: str = Field(min_length=1, max_length=128)
    company_id: str | None = Field(default=None, max_length=128)
    business_id: str = Field(min_length=1, max_length=128)

    def to_scope(self) -> Scope:
        return Scope(self.group_id, company_id=self.company_id, business_id=self.business_id)


class TIACounterpartyCreateInput(BaseModel):
    scope: TIAScopeInput
    legal_name: str = Field(min_length=1, max_length=500)
    country: str = Field(min_length=1, max_length=128)
    roles: list[CounterpartyRole] = Field(min_length=1, max_length=20)
    source_refs: list[str] = Field(min_length=1, max_length=100)
    website_url: str | None = Field(default=None, max_length=2048)


class TIAWebsiteInspectionInput(BaseModel):
    grant_id: str = Field(min_length=1, max_length=128)
    source_id: str = Field(min_length=1, max_length=128)
    source_version: int = Field(gt=0, strict=True)


class TIAVerificationCreateInput(BaseModel):
    criterion_key: str = Field(min_length=1, max_length=200)
    outcome: VerificationOutcome
    evidence_ids: list[str] = Field(default_factory=list, max_length=100)
    rationale: str = Field(min_length=1, max_length=5000)


class TIAClaimAssessmentCreateInput(BaseModel):
    scope: TIAScopeInput
    subject_type: str = Field(pattern="^(counterparty|trade_request)$")
    subject_id: str = Field(min_length=1, max_length=128)
    claim_key: str = Field(min_length=1, max_length=200)
    classification: EvidenceClassification
    evidence_ids: list[str] = Field(min_length=1, max_length=100)
    rationale: str = Field(min_length=1, max_length=5000)


class TIAEvidenceCreateInput(BaseModel):
    scope: TIAScopeInput
    subject_type: str = Field(pattern="^(counterparty|trade_request)$")
    subject_id: str = Field(min_length=1, max_length=128)
    claim_key: str = Field(min_length=1, max_length=200)
    source_url: str = Field(min_length=1, max_length=2048)
    source_name: str = Field(min_length=1, max_length=300)
    collected_at: str = Field(min_length=1, max_length=80)
    observation: str = Field(min_length=1, max_length=10000)
    polarity: EvidencePolarity = EvidencePolarity.NEUTRAL
    source_published_at: str | None = Field(default=None, max_length=80)
    source_context: str = Field(default="", max_length=5000)


def _counterparty_payload(item: CounterpartyProfile) -> dict[str, object]:
    return {
        "counterparty_id": item.counterparty_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "legal_name": item.legal_name,
        "normalized_name": item.normalized_name,
        "country": item.country,
        "roles": [role.value for role in item.roles],
        "source_refs": list(item.source_refs),
        "website_url": item.website_url,
        "status": item.status.value,
    }


def _verification_payload(item) -> dict[str, object]:
    return {
        "check_id": item.check_id,
        "scope": {"group_id": item.scope.group_id, "company_id": item.scope.company_id, "business_id": item.scope.business_id},
        "counterparty_id": item.counterparty_id,
        "criterion_key": item.criterion_key,
        "outcome": item.outcome.value,
        "evidence_ids": list(item.evidence_ids),
        "rationale": item.rationale,
        "reviewed_by": item.reviewed_by,
        "reviewed_at": item.reviewed_at,
    }


def _evidence_payload(item: EvidenceItem) -> dict[str, object]:
    return {
        "evidence_id": item.evidence_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "subject_type": item.subject_type,
        "subject_id": item.subject_id,
        "claim_key": item.claim_key,
        "source_url": item.source_url,
        "source_name": item.source_name,
        "collected_at": item.collected_at,
        "observation": item.observation,
        "polarity": item.polarity.value,
        "source_published_at": item.source_published_at,
        "source_context": item.source_context,
    }


def register_tia_commercial_routes(app, tia_application) -> None:
    if tia_application is None:
        raise ValueError("A Foundation-authorized TIA application is required")

    def translate_error(exc: Exception) -> None:
        if isinstance(exc, (AccessDeniedError, PermissionError)):
            raise HTTPException(status_code=403, detail="tia_access_denied") from exc
        if isinstance(exc, (CounterpartyNotFound, TradeRequestNotFound)):
            raise HTTPException(status_code=404, detail="tia_commercial_subject_not_found") from exc
        if isinstance(exc, (CounterpartyAlreadyExists, EvidenceAlreadyExists)):
            raise HTTPException(status_code=409, detail="tia_commercial_record_conflict") from exc
        if isinstance(exc, (WebsiteInspectionError, WebsiteFetchError, UnsafeWebsiteURLError)):
            raise HTTPException(status_code=422, detail="tia_website_inspection_failed") from exc
        if isinstance(exc, (ValueError, TypeError)):
            raise HTTPException(status_code=422, detail="invalid_tia_commercial_record") from exc
        raise exc

    async def create_counterparty(
        payload: TIACounterpartyCreateInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            item = CounterpartyProfile(
                counterparty_id="CP-" + uuid4().hex[:16].upper(),
                scope=payload.scope.to_scope(),
                legal_name=payload.legal_name,
                country=payload.country,
                roles=tuple(payload.roles),
                source_refs=tuple(payload.source_refs),
                website_url=payload.website_url,
            )
            return _counterparty_payload(tia_application.create_counterparty_as(context, item))
        except Exception as exc:
            translate_error(exc)

    async def get_counterparty(
        counterparty_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(get_trusted_context),
    ):
        try:
            item = tia_application.get_counterparty_as(
                context, counterparty_id=counterparty_id, business_id=business_id,
            )
            return _counterparty_payload(item)
        except Exception as exc:
            translate_error(exc)

    async def inspect_counterparty_website(
        counterparty_id: str,
        payload: TIAWebsiteInspectionInput,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        try:
            records = tia_application.inspect_counterparty_website_as(
                context,
                counterparty_id=counterparty_id,
                business_id=business_id,
                grant_id=payload.grant_id,
                source_id=payload.source_id,
                source_version=payload.source_version,
                adapter=None,
            )
            return {
                "counterparty_id": counterparty_id,
                "evidence": [_evidence_payload(item) for item in records],
                "count": len(records),
            }
        except Exception as exc:
            translate_error(exc)

    async def record_verification(
        counterparty_id: str,
        payload: TIAVerificationCreateInput,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        try:
            item = tia_application.record_verification_as(
                context, counterparty_id=counterparty_id, business_id=business_id,
                criterion_key=payload.criterion_key, outcome=payload.outcome,
                evidence_ids=tuple(payload.evidence_ids), rationale=payload.rationale,
                reviewed_at=datetime.now(timezone.utc).isoformat(),
            )
            return _verification_payload(item)
        except Exception as exc:
            translate_error(exc)

    async def list_verifications(
        counterparty_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        limit: int = Query(default=200, ge=1, le=500),
        context=Depends(get_trusted_context),
    ):
        try:
            items = tia_application.list_verification_checks_as(
                context, counterparty_id=counterparty_id, business_id=business_id, limit=limit,
            )
            return {"items": [_verification_payload(item) for item in items], "count": len(items)}
        except Exception as exc:
            translate_error(exc)

    async def list_counterparty_evidence(
        counterparty_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        limit: int = Query(default=200, ge=1, le=500),
        context=Depends(get_trusted_context),
    ):
        try:
            items = tia_application.list_counterparty_evidence_as(
                context, counterparty_id=counterparty_id,
                business_id=business_id, limit=limit,
            )
            return {
                "items": [_evidence_payload(item) for item in items],
                "count": len(items),
            }
        except Exception as exc:
            translate_error(exc)

    async def list_counterparty_claim_assessments(
        counterparty_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        limit: int = Query(default=200, ge=1, le=500),
        context=Depends(get_trusted_context),
    ):
        try:
            items = tia_application.list_counterparty_claim_assessments_as(
                context, counterparty_id=counterparty_id,
                business_id=business_id, limit=limit,
            )
            return {
                "items": [{
                    "assessment_id": item.assessment_id,
                    "scope": {
                        "group_id": item.scope.group_id,
                        "company_id": item.scope.company_id,
                        "business_id": item.scope.business_id,
                    },
                    "subject_type": item.subject_type,
                    "subject_id": item.subject_id,
                    "claim_key": item.claim_key,
                    "classification": item.classification.value,
                    "evidence_ids": list(item.evidence_ids),
                    "rationale": item.rationale,
                    "assessed_by": item.assessed_by,
                    "assessed_at": item.assessed_at,
                } for item in items],
                "count": len(items),
            }
        except Exception as exc:
            translate_error(exc)

    async def list_counterparty_d03_receipt_bindings(
        request_id: str,
        counterparty_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        limit: int = Query(default=200, ge=1, le=500),
        context=Depends(get_trusted_context),
    ):
        try:
            outcome = tia_application.list_counterparty_d03_receipt_bindings_as_owner(
                context, request_id=request_id, counterparty_id=counterparty_id,
                business_id=business_id, limit=limit,
            )
            return {
                "request_id": outcome.request_id,
                "counterparty_id": outcome.counterparty_id,
                "current_request_version": outcome.current_request_version,
                "history_complete": outcome.history_complete,
                "truncated": outcome.truncated,
                "count": len(outcome.items),
                "items": [{
                    "binding_id": item.binding.binding_id,
                    "request_link_status": item.request_link_status,
                    "tia_evidence_id": item.binding.tia_evidence_id,
                    "d03_evidence_id": item.binding.d03_evidence_id,
                    "d03_evidence_version": item.binding.d03_evidence_version,
                    "d03_evidence_status": item.binding.d03_evidence_status.value,
                    "d03_project_id": item.binding.d03_project_id,
                    "d03_project_version": item.binding.d03_project_version,
                    "d03_source_id": item.binding.d03_source_id,
                    "d03_source_record_version": item.binding.d03_source_record_version,
                    "d03_source_version_label": item.binding.d03_source_version_label,
                    "source_url": item.binding.source_url,
                    "document_ref": item.binding.document_ref,
                    "content_hash": item.binding.content_hash,
                    "size_bytes": item.binding.size_bytes,
                    "storage_verifier_id": item.binding.storage_verifier_id,
                    "verification_ref": item.binding.verification_ref,
                    "policy_verification_ref": item.binding.policy_verification_ref,
                    "transfer_authorization_ref": item.binding.transfer_authorization_ref,
                    "purpose": item.binding.purpose,
                    "destination_class": item.binding.destination_class,
                    "verified_at": item.binding.verified_at.isoformat(),
                    "tia_request_id": item.binding.tia_request_id,
                    "tia_request_version": item.binding.tia_request_version,
                    "tia_project_link_id": item.binding.tia_project_link_id,
                } for item in outcome.items],
            }
        except TIAResearchIntegrationError as exc:
            raise HTTPException(status_code=503, detail="tia_d03_receipt_binding_history_unavailable") from exc
        except Exception as exc:
            translate_error(exc)

    async def add_evidence(
        payload: TIAEvidenceCreateInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            item = EvidenceItem(
                evidence_id="EVD-" + uuid4().hex[:16].upper(),
                scope=payload.scope.to_scope(),
                subject_type=payload.subject_type,
                subject_id=payload.subject_id,
                claim_key=payload.claim_key,
                source_url=payload.source_url,
                source_name=payload.source_name,
                collected_at=payload.collected_at,
                observation=payload.observation,
                polarity=payload.polarity,
                source_published_at=payload.source_published_at,
                source_context=payload.source_context,
            )
            return _evidence_payload(tia_application.add_evidence_as(context, item))
        except Exception as exc:
            translate_error(exc)

    async def assess_claim(
        payload: TIAClaimAssessmentCreateInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key or len(idempotency_key) > 200:
            raise HTTPException(status_code=400, detail="A stable Idempotency-Key header is required")
        try:
            item = tia_application.assess_claim_as_owner(
                context,
                scope=payload.scope.to_scope(),
                subject_type=payload.subject_type,
                subject_id=payload.subject_id,
                claim_key=payload.claim_key,
                classification=payload.classification,
                evidence_ids=tuple(payload.evidence_ids),
                rationale=payload.rationale,
                idempotency_key=idempotency_key,
            )
            return {
                "assessment_id": item.assessment_id,
                "scope": {
                    "group_id": item.scope.group_id,
                    "company_id": item.scope.company_id,
                    "business_id": item.scope.business_id,
                },
                "subject_type": item.subject_type,
                "subject_id": item.subject_id,
                "claim_key": item.claim_key,
                "classification": item.classification.value,
                "evidence_ids": list(item.evidence_ids),
                "rationale": item.rationale,
                "assessed_by": item.assessed_by,
                "assessed_at": item.assessed_at,
            }
        except Exception as exc:
            if isinstance(exc, (AccessDeniedError, PermissionError)):
                raise HTTPException(status_code=403, detail="Only the authenticated Owner can assess claims") from exc
            if isinstance(exc, (CounterpartyNotFound, TradeRequestNotFound)):
                raise HTTPException(status_code=404, detail="tia_claim_subject_not_found") from exc
            if isinstance(exc, EvidenceNotFound):
                raise HTTPException(status_code=422, detail="tia_claim_evidence_not_found") from exc
            if isinstance(exc, EvidenceAlreadyExists):
                raise HTTPException(status_code=409, detail="tia_claim_assessment_idempotency_conflict") from exc
            if isinstance(exc, (ValueError, TypeError)):
                raise HTTPException(status_code=422, detail="invalid_tia_claim_assessment") from exc
            raise HTTPException(status_code=503, detail="tia_claim_assessment_unavailable") from exc

    app.add_api_route(
        "/api/v1/tia/counterparties", create_counterparty,
        methods=["POST"], status_code=201, tags=["tia-commercial"],
    )
    app.add_api_route(
        "/api/v1/tia/counterparties/{counterparty_id}", get_counterparty,
        methods=["GET"], tags=["tia-commercial"],
    )
    app.add_api_route(
        "/api/v1/tia/counterparties/{counterparty_id}/claim-assessments",
        list_counterparty_claim_assessments,
        methods=["GET"], tags=["tia-commercial"],
    )
    app.add_api_route(
        "/api/v1/tia/requests/{request_id}/counterparties/{counterparty_id}/d03-receipt-bindings",
        list_counterparty_d03_receipt_bindings,
        methods=["GET"], tags=["tia-commercial"],
    )
    app.add_api_route(
        "/api/v1/tia/counterparties/{counterparty_id}/evidence",
        list_counterparty_evidence, methods=["GET"], tags=["tia-commercial"],
    )
    app.add_api_route(
        "/api/v1/tia/claim-assessments", assess_claim,
        methods=["POST"], status_code=200, tags=["tia-commercial"],
    )
    app.add_api_route(
        "/api/v1/tia/evidence", add_evidence,
        methods=["POST"], status_code=201, tags=["tia-commercial"],
    )
    app.add_api_route(
        "/api/v1/tia/counterparties/{counterparty_id}/verifications",
        record_verification, methods=["POST"], status_code=201, tags=["tia-commercial"],
    )
    app.add_api_route(
        "/api/v1/tia/counterparties/{counterparty_id}/verifications",
        list_verifications, methods=["GET"], tags=["tia-commercial"],
    )
    app.add_api_route(
        "/api/v1/tia/counterparties/{counterparty_id}/website-inspection",
        inspect_counterparty_website, methods=["POST"], status_code=201,
        tags=["tia-commercial"],
    )
