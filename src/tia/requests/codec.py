"""Driver-neutral JSON codec for immutable TIA Trade Request records."""
from __future__ import annotations

import json
from decimal import Decimal

from group_foundation.models import Scope

from .models import (
    BuyerMode,
    OperationalModule,
    ProductRequirements,
    RequestCompleteness,
    TradeRequest,
    TradeRequestStatus,
    TradeType,
)


def dump_trade_request(request: TradeRequest) -> str:
    """Serialize a request without lossy numeric conversion."""
    product = request.product
    data = {
        "request_id": request.request_id,
        "scope": {
            "group_id": request.scope.group_id,
            "company_id": request.scope.company_id,
            "business_id": request.scope.business_id,
        },
        "title": request.title,
        "buyer_mode": request.buyer_mode.value,
        "product": {
            "product_name": product.product_name,
            "grade_or_intended_use": product.grade_or_intended_use,
            "epa_dha_min_pct": str(product.epa_dha_min_pct) if product.epa_dha_min_pct is not None else None,
            "ffa_max_pct": str(product.ffa_max_pct) if product.ffa_max_pct is not None else None,
            "volatile_moisture_max_pct": str(product.volatile_moisture_max_pct) if product.volatile_moisture_max_pct is not None else None,
            "insoluble_impurities_max_pct": str(product.insoluble_impurities_max_pct) if product.insoluble_impurities_max_pct is not None else None,
            "other_requirements": list(product.other_requirements),
        },
        "target_countries": list(request.target_countries),
        "annual_quantity_tonnes": str(request.annual_quantity_tonnes) if request.annual_quantity_tonnes is not None else None,
        "trial_lot_min_tonnes": str(request.trial_lot_min_tonnes) if request.trial_lot_min_tonnes is not None else None,
        "trial_lot_max_tonnes": str(request.trial_lot_max_tonnes) if request.trial_lot_max_tonnes is not None else None,
        "destination_ports": list(request.destination_ports),
        "open_questions": list(request.open_questions),
        "status": request.status.value,
        "version": request.version,
        "created_by": request.created_by,
        "created_at": request.created_at,
        "updated_at": request.updated_at,
        "completeness": {
            "missing_fields": list(request.completeness.missing_fields),
            "open_questions": list(request.completeness.open_questions),
        },
        "trade_type": request.trade_type.value,
        "supplier_countries": list(request.supplier_countries),
        "origin_countries": list(request.origin_countries),
        "buyer_country": request.buyer_country,
        "destination_country": request.destination_country,
        "transit_countries": list(request.transit_countries),
        "selected_operational_modules": [item.value for item in request.selected_operational_modules],
    }
    return json.dumps(data, separators=(",", ":"), sort_keys=True)


def load_trade_request(raw: str) -> TradeRequest:
    """Deserialize the canonical Trade Request snapshot."""
    data = json.loads(raw)
    product = data["product"]
    completeness = data.get("completeness", {})
    return TradeRequest(
        request_id=data["request_id"],
        scope=Scope(
            data["scope"]["group_id"],
            company_id=data["scope"].get("company_id"),
            business_id=data["scope"].get("business_id"),
        ),
        title=data["title"],
        buyer_mode=BuyerMode(data["buyer_mode"]),
        product=ProductRequirements(
            product_name=product["product_name"],
            grade_or_intended_use=product.get("grade_or_intended_use"),
            epa_dha_min_pct=Decimal(product["epa_dha_min_pct"]) if product.get("epa_dha_min_pct") is not None else None,
            ffa_max_pct=Decimal(product["ffa_max_pct"]) if product.get("ffa_max_pct") is not None else None,
            volatile_moisture_max_pct=Decimal(product["volatile_moisture_max_pct"]) if product.get("volatile_moisture_max_pct") is not None else None,
            insoluble_impurities_max_pct=Decimal(product["insoluble_impurities_max_pct"]) if product.get("insoluble_impurities_max_pct") is not None else None,
            other_requirements=tuple(product.get("other_requirements", ())),
        ),
        target_countries=tuple(data.get("target_countries", ())),
        annual_quantity_tonnes=Decimal(data["annual_quantity_tonnes"]) if data.get("annual_quantity_tonnes") is not None else None,
        trial_lot_min_tonnes=Decimal(data["trial_lot_min_tonnes"]) if data.get("trial_lot_min_tonnes") is not None else None,
        trial_lot_max_tonnes=Decimal(data["trial_lot_max_tonnes"]) if data.get("trial_lot_max_tonnes") is not None else None,
        destination_ports=tuple(data.get("destination_ports", ())),
        open_questions=tuple(data.get("open_questions", ())),
        status=TradeRequestStatus(data["status"]),
        version=data["version"],
        created_by=data["created_by"],
        created_at=data.get("created_at", ""),
        updated_at=data.get("updated_at", ""),
        completeness=RequestCompleteness(
            missing_fields=tuple(completeness.get("missing_fields", ())),
            open_questions=tuple(completeness.get("open_questions", ())),
        ),
        trade_type=TradeType(data.get("trade_type", TradeType.UNSPECIFIED.value)),
        supplier_countries=tuple(data.get("supplier_countries", ())),
        origin_countries=tuple(data.get("origin_countries", ())),
        buyer_country=data.get("buyer_country"),
        destination_country=data.get("destination_country"),
        transit_countries=tuple(data.get("transit_countries", ())),
        selected_operational_modules=tuple(
            OperationalModule(item) for item in data.get("selected_operational_modules", ())
        ),
    )
