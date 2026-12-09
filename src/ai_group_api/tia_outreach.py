"""Authenticated HTTP routes for TIA RFQ drafting, approval handoff and offer intake."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi import Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from tia.companies.sqlite_repository import CounterpartyNotFound
from tia.evidence.sqlite_repository import EvidenceNotFound
from tia.offers.intake import OfferValidationError
from tia.offers.models import Offer, OfferQualitySpec
from tia.offers.sqlite_repository import OfferAlreadyExists, OfferNotFound
from tia.outreach.lifecycle import RFQValidationError
from tia.outreach.models import RFQDraft
from tia.outreach.sqlite_repository import RFQAlreadyExists, RFQNotFound
from tia.requests.sqlite_repository import TradeRequestNotFound
from .dependencies import get_trusted_context, require_csrf


class TIAScopeInput(BaseModel):
    group_id: str = Field(min_length=1, max_length=128)
    company_id: str | None = Field(default=None, max_length=128)
    business_id: str = Field(min_length=1, max_length=128)

    def to_scope(self) -> Scope:
        return Scope(self.group_id, company_id=self.company_id, business_id=self.business_id)


class TIAQualitySpecInput(BaseModel):
    key: str = Field(min_length=1, max_length=128)
    value: str = Field(min_length=1, max_length=300)
    unit: str = Field(min_length=1, max_length=80)


class TIARFQCreateInput(BaseModel):
    scope: TIAScopeInput
    request_id: str = Field(min_length=1, max_length=128)
    counterparty_id: str = Field(min_length=1, max_length=128)
    subject: str = Field(min_length=1, max_length=500)
    body: str = Field(min_length=1, max_length=30000)
    requested_quantity_tonnes: Decimal = Field(gt=0)
    requested_delivery_terms: str = Field(min_length=1, max_length=300)
    destination_port: str = Field(min_length=1, max_length=200)
    requested_documents: list[str] = Field(default_factory=list, max_length=100)
    open_questions: list[str] = Field(default_factory=list, max_length=100)
    reply_by: str | None = Field(default=None, max_length=80)


class TIAOfferCreateInput(BaseModel):
    scope: TIAScopeInput
    request_id: str = Field(min_length=1, max_length=128)
    counterparty_id: str = Field(min_length=1, max_length=128)
    source_reference: str = Field(min_length=1, max_length=2048)
    quoted_at: str = Field(min_length=1, max_length=80)
    price_per_tonne: Decimal = Field(gt=0)
    currency: str = Field(pattern="^[A-Z]{3}$")
    quantity_min_tonnes: Decimal = Field(gt=0)
    quantity_max_tonnes: Decimal = Field(gt=0)
    incoterm_code: str = Field(min_length=1, max_length=20)
    incoterm_version: str = Field(default="Incoterms 2020", min_length=1, max_length=40)
    delivery_port: str = Field(min_length=1, max_length=200)
    quality_specs: list[TIAQualitySpecInput] = Field(default_factory=list, max_length=100)
    source_evidence_ids: list[str] = Field(default_factory=list, max_length=100)
    original_price_text: str = Field(default="", max_length=1000)
    valid_until: str | None = Field(default=None, max_length=80)
    payment_terms: str = Field(default="", max_length=1000)
    lead_time_days: int | None = Field(default=None, ge=0, le=3650)
    open_questions: list[str] = Field(default_factory=list, max_length=100)


def _rfq_payload(item: RFQDraft) -> dict[str, object]:
    return {
        "rfq_id": item.rfq_id,
        "request_id": item.request_id,
        "counterparty_id": item.counterparty_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "subject": item.subject,
        "body": item.body,
        "requested_quantity_tonnes": str(item.requested_quantity_tonnes),
        "requested_delivery_terms": item.requested_delivery_terms,
        "destination_port": item.destination_port,
        "requested_documents": list(item.requested_documents),
        "open_questions": list(item.open_questions),
        "created_by": item.created_by,
        "created_at": item.created_at,
        "reply_by": item.reply_by,
        "updated_at": item.updated_at,
        "version": item.version,
        "status": item.status.value,
        "approval_request_id": item.approval_request_id,
    }


def _offer_payload(item: Offer) -> dict[str, object]:
    return {
        "offer_id": item.offer_id,
        "request_id": item.request_id,
        "counterparty_id": item.counterparty_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "source_reference": item.source_reference,
        "quoted_at": item.quoted_at,
        "price_per_tonne": str(item.price_per_tonne),
        "currency": item.currency,
        "quantity_min_tonnes": str(item.quantity_min_tonnes),
        "quantity_max_tonnes": str(item.quantity_max_tonnes),
        "incoterm_code": item.incoterm_code,
        "incoterm_version": item.incoterm_version,
        "delivery_port": item.delivery_port,
        "quality_specs": [
            {"key": value.key, "value": value.value, "unit": value.unit}
            for value in item.quality_specs
        ],
        "source_evidence_ids": list(item.source_evidence_ids),
        "created_by": item.created_by,
        "created_at": item.created_at,
        "original_price_text": item.original_price_text,
        "valid_until": item.valid_until,
        "payment_terms": item.payment_terms,
        "lead_time_days": item.lead_time_days,
        "open_questions": list(item.open_questions),
        "updated_at": item.updated_at,
        "version": item.version,
        "status": item.status.value,
    }


def register_tia_outreach_routes(app, tia_application) -> None:
    if tia_application is None:
        raise ValueError("A Foundation-authorized TIA application is required")

    def translate_error(exc: Exception) -> None:
        if isinstance(exc, (AccessDeniedError, PermissionError)):
            raise HTTPException(status_code=403, detail="tia_access_denied") from exc
        if isinstance(exc, (RFQNotFound, OfferNotFound, TradeRequestNotFound, CounterpartyNotFound, EvidenceNotFound)):
            raise HTTPException(status_code=404, detail="tia_commercial_record_not_found") from exc
        if isinstance(exc, (RFQAlreadyExists, OfferAlreadyExists)):
            raise HTTPException(status_code=409, detail="tia_commercial_record_conflict") from exc
        if isinstance(exc, (ValueError, TypeError)):
            raise HTTPException(status_code=422, detail="invalid_tia_commercial_record") from exc
        raise exc

    async def create_rfq(
        payload: TIARFQCreateInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            now = datetime.now(timezone.utc).isoformat()
            item = RFQDraft(
                rfq_id="RFQ-" + uuid4().hex[:16].upper(),
                request_id=payload.request_id,
                counterparty_id=payload.counterparty_id,
                scope=payload.scope.to_scope(),
                subject=payload.subject,
                body=payload.body,
                requested_quantity_tonnes=payload.requested_quantity_tonnes,
                requested_delivery_terms=payload.requested_delivery_terms,
                destination_port=payload.destination_port,
                requested_documents=tuple(payload.requested_documents),
                open_questions=tuple(payload.open_questions),
                created_by="UNTRUSTED_HTTP_CALLER",
                created_at=now,
                reply_by=payload.reply_by,
            )
            return _rfq_payload(tia_application.create_rfq_as(context, item))
        except Exception as exc:
            translate_error(exc)

    async def get_rfq(
        rfq_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(get_trusted_context),
    ):
        try:
            return _rfq_payload(tia_application.get_rfq_as(
                context, rfq_id=rfq_id, business_id=business_id,
            ))
        except Exception as exc:
            translate_error(exc)

    async def submit_rfq(
        rfq_id: str,
        request: Request,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        try:
            item = tia_application.submit_rfq_for_approval_as(
                context, rfq_id=rfq_id, business_id=business_id,
                occurred_at=datetime.now(timezone.utc).isoformat(),
            )
            return _rfq_payload(item)
        except Exception as exc:
            translate_error(exc)

    async def receive_offer(
        payload: TIAOfferCreateInput,
        request: Request,
        context=Depends(require_csrf),
    ):
        try:
            now = datetime.now(timezone.utc).isoformat()
            item = Offer(
                offer_id="OFR-" + uuid4().hex[:16].upper(),
                request_id=payload.request_id,
                counterparty_id=payload.counterparty_id,
                scope=payload.scope.to_scope(),
                source_reference=payload.source_reference,
                quoted_at=payload.quoted_at,
                price_per_tonne=payload.price_per_tonne,
                currency=payload.currency,
                quantity_min_tonnes=payload.quantity_min_tonnes,
                quantity_max_tonnes=payload.quantity_max_tonnes,
                incoterm_code=payload.incoterm_code,
                incoterm_version=payload.incoterm_version,
                delivery_port=payload.delivery_port,
                quality_specs=tuple(
                    OfferQualitySpec(key=value.key, value=value.value, unit=value.unit)
                    for value in payload.quality_specs
                ),
                source_evidence_ids=tuple(payload.source_evidence_ids),
                created_by="UNTRUSTED_HTTP_CALLER",
                created_at=now,
                original_price_text=payload.original_price_text,
                valid_until=payload.valid_until,
                payment_terms=payload.payment_terms,
                lead_time_days=payload.lead_time_days,
                open_questions=tuple(payload.open_questions),
            )
            return _offer_payload(tia_application.receive_offer_as(context, item))
        except Exception as exc:
            translate_error(exc)

    async def list_offers(
        request: Request,
        request_id: str = Query(min_length=1, max_length=128),
        business_id: str = Query(min_length=1, max_length=128),
        limit: int = Query(default=200, ge=1, le=500),
        context=Depends(get_trusted_context),
    ):
        try:
            items = tia_application.list_offers_as(
                context, request_id=request_id, business_id=business_id, limit=limit,
            )
            return {"items": [_offer_payload(item) for item in items], "count": len(items)}
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/rfqs", create_rfq,
        methods=["POST"], status_code=201, tags=["tia-outreach"],
    )
    app.add_api_route(
        "/api/v1/tia/rfqs/{rfq_id}", get_rfq,
        methods=["GET"], tags=["tia-outreach"],
    )
    app.add_api_route(
        "/api/v1/tia/rfqs/{rfq_id}/submit-for-approval", submit_rfq,
        methods=["POST"], tags=["tia-outreach"],
    )
    app.add_api_route(
        "/api/v1/tia/offers", receive_offer,
        methods=["POST"], status_code=201, tags=["tia-outreach"],
    )
    app.add_api_route(
        "/api/v1/tia/offers", list_offers,
        methods=["GET"], tags=["tia-outreach"],
    )
