"""Caller-managed SQLite reference adapter for TIA trade requests."""

from __future__ import annotations

import json
import sqlite3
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


class TradeRequestRepositoryError(RuntimeError):
    pass


class TradeRequestAlreadyExists(TradeRequestRepositoryError):
    pass


class TradeRequestNotFound(TradeRequestRepositoryError):
    pass


class TradeRequestConcurrencyConflict(TradeRequestRepositoryError):
    pass


class SQLiteTradeRequestRepository:
    """Local/reference persistence only; authorization belongs in the app boundary."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_trade_requests (
                request_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )

    @staticmethod
    def _dump(request: TradeRequest) -> str:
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

    @staticmethod
    def _load(raw: str) -> TradeRequest:
        data = json.loads(raw)
        p = data["product"]
        c = data.get("completeness", {})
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
                product_name=p["product_name"],
                grade_or_intended_use=p["grade_or_intended_use"],
                epa_dha_min_pct=Decimal(p["epa_dha_min_pct"]) if p.get("epa_dha_min_pct") is not None else None,
                ffa_max_pct=Decimal(p["ffa_max_pct"]) if p.get("ffa_max_pct") is not None else None,
                volatile_moisture_max_pct=Decimal(p["volatile_moisture_max_pct"]) if p.get("volatile_moisture_max_pct") is not None else None,
                insoluble_impurities_max_pct=Decimal(p["insoluble_impurities_max_pct"]) if p.get("insoluble_impurities_max_pct") is not None else None,
                other_requirements=tuple(p.get("other_requirements", ())),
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
                missing_fields=tuple(c.get("missing_fields", ())),
                open_questions=tuple(c.get("open_questions", ())),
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

    def create(self, request: TradeRequest) -> TradeRequest:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a TradeRequest")
        if request.version != 1:
            raise ValueError("New trade requests must start at version 1")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_trade_requests
                    (request_id, group_id, company_id, business_id, status, version, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request.request_id, request.scope.group_id, request.scope.company_id,
                    request.scope.business_id, request.status.value, request.version,
                    self._dump(request),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise TradeRequestAlreadyExists(request.request_id) from exc
        return request

    def get_for_business(self, request_id: str, *, business_id: str) -> TradeRequest:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        row = self._connection.execute(
            """
            SELECT record_json FROM tia_trade_requests
             WHERE request_id = ? AND business_id = ?
            """,
            (request_id, business_id),
        ).fetchone()
        if row is None:
            raise TradeRequestNotFound(request_id)
        return self._load(row[0])

    def get(self, request_id: str) -> TradeRequest:
        row = self._connection.execute(
            "SELECT record_json FROM tia_trade_requests WHERE request_id = ?",
            (request_id,),
        ).fetchone()
        if row is None:
            raise TradeRequestNotFound(request_id)
        return self._load(row[0])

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
        cursor = self._connection.execute(
            """
            UPDATE tia_trade_requests
               SET status = ?, version = ?, record_json = ?
             WHERE request_id = ? AND version = ?
            """,
            (
                request.status.value, request.version, self._dump(request),
                request.request_id, expected_version,
            ),
        )
        if cursor.rowcount == 0:
            raise TradeRequestConcurrencyConflict(request.request_id)
        return request

    def list_for_business(self, business_id: str, *, limit: int = 100) -> tuple[TradeRequest, ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_trade_requests
             WHERE business_id = ?
             ORDER BY request_id
             LIMIT ?
            """,
            (business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)
