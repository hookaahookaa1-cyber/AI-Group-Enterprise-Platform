"""Caller-managed PostgreSQL adapter for TIA trade requests (psycopg 3)."""
from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from group_foundation.models import Scope

from .models import (
    BuyerMode, OperationalModule, ProductRequirements, RequestCompleteness,
    TradeRequest, TradeRequestStatus, TradeType,
)
from .repository import (
    TradeRequestAlreadyExists, TradeRequestConcurrencyConflict,
    TradeRequestNotFound,
)


class PostgreSQLTradeRequestRepository:
    """PostgreSQL implementation; never opens, commits, or rolls back a transaction.

    The supplied connection must be a psycopg 3 connection whose transaction
    lifecycle is owned by the caller.
    """

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @staticmethod
    def _dump(request: TradeRequest) -> str:
        p = request.product
        data = {
            "request_id": request.request_id,
            "scope": {"group_id": request.scope.group_id, "company_id": request.scope.company_id,
                      "business_id": request.scope.business_id},
            "title": request.title, "buyer_mode": request.buyer_mode.value,
            "product": {
                "product_name": p.product_name, "grade_or_intended_use": p.grade_or_intended_use,
                "epa_dha_min_pct": str(p.epa_dha_min_pct) if p.epa_dha_min_pct is not None else None,
                "ffa_max_pct": str(p.ffa_max_pct) if p.ffa_max_pct is not None else None,
                "volatile_moisture_max_pct": str(p.volatile_moisture_max_pct) if p.volatile_moisture_max_pct is not None else None,
                "insoluble_impurities_max_pct": str(p.insoluble_impurities_max_pct) if p.insoluble_impurities_max_pct is not None else None,
                "other_requirements": list(p.other_requirements),
            },
            "target_countries": list(request.target_countries),
            "annual_quantity_tonnes": str(request.annual_quantity_tonnes) if request.annual_quantity_tonnes is not None else None,
            "trial_lot_min_tonnes": str(request.trial_lot_min_tonnes) if request.trial_lot_min_tonnes is not None else None,
            "trial_lot_max_tonnes": str(request.trial_lot_max_tonnes) if request.trial_lot_max_tonnes is not None else None,
            "destination_ports": list(request.destination_ports), "open_questions": list(request.open_questions),
            "status": request.status.value, "version": request.version, "created_by": request.created_by,
            "created_at": request.created_at, "updated_at": request.updated_at,
            "completeness": {"missing_fields": list(request.completeness.missing_fields),
                             "open_questions": list(request.completeness.open_questions)},
            "trade_type": request.trade_type.value, "supplier_countries": list(request.supplier_countries),
            "origin_countries": list(request.origin_countries), "buyer_country": request.buyer_country,
            "destination_country": request.destination_country, "transit_countries": list(request.transit_countries),
            "selected_operational_modules": [item.value for item in request.selected_operational_modules],
        }
        return json.dumps(data, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _load(raw: str) -> TradeRequest:
        d = json.loads(raw)
        p, c = d["product"], d.get("completeness", {})
        return TradeRequest(
            request_id=d["request_id"],
            scope=Scope(d["scope"]["group_id"], company_id=d["scope"].get("company_id"),
                        business_id=d["scope"].get("business_id")),
            title=d["title"], buyer_mode=BuyerMode(d["buyer_mode"]),
            product=ProductRequirements(
                product_name=p["product_name"], grade_or_intended_use=p.get("grade_or_intended_use"),
                epa_dha_min_pct=Decimal(p["epa_dha_min_pct"]) if p.get("epa_dha_min_pct") is not None else None,
                ffa_max_pct=Decimal(p["ffa_max_pct"]) if p.get("ffa_max_pct") is not None else None,
                volatile_moisture_max_pct=Decimal(p["volatile_moisture_max_pct"]) if p.get("volatile_moisture_max_pct") is not None else None,
                insoluble_impurities_max_pct=Decimal(p["insoluble_impurities_max_pct"]) if p.get("insoluble_impurities_max_pct") is not None else None,
                other_requirements=tuple(p.get("other_requirements", ())),
            ),
            target_countries=tuple(d.get("target_countries", ())),
            annual_quantity_tonnes=Decimal(d["annual_quantity_tonnes"]) if d.get("annual_quantity_tonnes") is not None else None,
            trial_lot_min_tonnes=Decimal(d["trial_lot_min_tonnes"]) if d.get("trial_lot_min_tonnes") is not None else None,
            trial_lot_max_tonnes=Decimal(d["trial_lot_max_tonnes"]) if d.get("trial_lot_max_tonnes") is not None else None,
            destination_ports=tuple(d.get("destination_ports", ())), open_questions=tuple(d.get("open_questions", ())),
            status=TradeRequestStatus(d["status"]), version=d["version"], created_by=d["created_by"],
            created_at=d.get("created_at", ""), updated_at=d.get("updated_at", ""),
            completeness=RequestCompleteness(tuple(c.get("missing_fields", ())), tuple(c.get("open_questions", ()))),
            trade_type=TradeType(d.get("trade_type", TradeType.UNSPECIFIED.value)),
            supplier_countries=tuple(d.get("supplier_countries", ())),
            origin_countries=tuple(d.get("origin_countries", ())), buyer_country=d.get("buyer_country"),
            destination_country=d.get("destination_country"), transit_countries=tuple(d.get("transit_countries", ())),
            selected_operational_modules=tuple(OperationalModule(x) for x in d.get("selected_operational_modules", ())),
        )

    def create(self, request: TradeRequest) -> TradeRequest:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a TradeRequest")
        if request.version != 1:
            raise ValueError("New trade requests must start at version 1")
        try:
            with self._connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO tia_trade_requests
                    (request_id, group_id, company_id, business_id, status, version, record_json)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (request.request_id, request.scope.group_id, request.scope.company_id,
                     request.scope.business_id, request.status.value, request.version, self._dump(request)),
                )
        except Exception as exc:
            if getattr(exc, "sqlstate", None) == "23505":
                raise TradeRequestAlreadyExists(request.request_id) from exc
            raise
        return request

    def _fetch_one(self, sql: str, params: tuple[Any, ...]) -> TradeRequest:
        with self._connection.cursor() as cur:
            cur.execute(sql, params)
            row = cur.fetchone()
        if row is None:
            raise TradeRequestNotFound(str(params[0]))
        return self._load(row[0])

    def get(self, request_id: str) -> TradeRequest:
        return self._fetch_one(
            "SELECT record_json FROM tia_trade_requests WHERE request_id = %s", (request_id,)
        )

    def get_for_business(self, request_id: str, *, business_id: str) -> TradeRequest:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        return self._fetch_one(
            "SELECT record_json FROM tia_trade_requests WHERE request_id = %s AND business_id = %s",
            (request_id, business_id),
        )

    def save(self, request: TradeRequest, *, expected_version: int) -> TradeRequest:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a TradeRequest")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if request.version != expected_version + 1:
            raise ValueError("Updated request version must be exactly expected_version + 1")
        current = self.get(request.request_id)
        if current.scope != request.scope or current.created_by != request.created_by:
            raise ValueError("Trade request scope and creator are immutable")
        with self._connection.cursor() as cur:
            cur.execute(
                """UPDATE tia_trade_requests SET status = %s, version = %s, record_json = %s
                   WHERE request_id = %s AND version = %s""",
                (request.status.value, request.version, self._dump(request), request.request_id, expected_version),
            )
            changed = cur.rowcount
        if changed == 0:
            raise TradeRequestConcurrencyConflict(request.request_id)
        return request

    def list_for_business(self, business_id: str, *, limit: int = 100) -> tuple[TradeRequest, ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM tia_trade_requests
                   WHERE business_id = %s ORDER BY request_id LIMIT %s""",
                (business_id, limit),
            )
            rows = cur.fetchall()
        return tuple(self._load(row[0]) for row in rows)
