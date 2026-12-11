"""Portable JSON codec for TIA supplier offers."""
from __future__ import annotations

import json
from decimal import Decimal

from group_foundation.models import Scope

from .models import Offer, OfferQualitySpec, OfferStatus


def dump_offer(item: Offer) -> str:
    return json.dumps({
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
            {"key": x.key, "value": x.value, "unit": x.unit}
            for x in item.quality_specs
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
    }, separators=(",", ":"), sort_keys=True)


def load_offer(raw: str) -> Offer:
    data = json.loads(raw)
    scope = data["scope"]
    return Offer(
        offer_id=data["offer_id"],
        request_id=data["request_id"],
        counterparty_id=data["counterparty_id"],
        scope=Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        ),
        source_reference=data["source_reference"],
        quoted_at=data["quoted_at"],
        price_per_tonne=Decimal(data["price_per_tonne"]),
        currency=data["currency"],
        quantity_min_tonnes=Decimal(data["quantity_min_tonnes"]),
        quantity_max_tonnes=Decimal(data["quantity_max_tonnes"]),
        incoterm_code=data["incoterm_code"],
        incoterm_version=data["incoterm_version"],
        delivery_port=data["delivery_port"],
        quality_specs=tuple(OfferQualitySpec(**item) for item in data["quality_specs"]),
        source_evidence_ids=tuple(data["source_evidence_ids"]),
        created_by=data["created_by"],
        created_at=data["created_at"],
        original_price_text=data.get("original_price_text", ""),
        valid_until=data.get("valid_until"),
        payment_terms=data.get("payment_terms", ""),
        lead_time_days=data.get("lead_time_days"),
        open_questions=tuple(data.get("open_questions", ())),
        updated_at=data.get("updated_at", ""),
        version=data["version"],
        status=OfferStatus(data["status"]),
    )
