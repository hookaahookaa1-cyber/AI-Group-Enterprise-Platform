"""Business-scoped SQLite repository for auditable commercial analyses."""

from __future__ import annotations

import json
import sqlite3
from decimal import Decimal

from group_foundation.models import Scope

from .landed_cost import CostComponent, LandedCostResult, LandedCostStatus
from .records import AnalysisScenarioSnapshot, CommercialAnalysisRecord


class CommercialAnalysisAlreadyExists(RuntimeError):
    pass


class CommercialAnalysisNotFound(RuntimeError):
    pass


class SQLiteCommercialAnalysisRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_commercial_analyses (
                analysis_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                analyzed_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )

    @staticmethod
    def _dump(item: CommercialAnalysisRecord) -> str:
        return json.dumps({
            "analysis_id": item.analysis_id,
            "request_id": item.request_id,
            "scope": {
                "group_id": item.scope.group_id,
                "company_id": item.scope.company_id,
                "business_id": item.scope.business_id,
            },
            "base_currency": item.base_currency,
            "analyst_id": item.analyst_id,
            "analyzed_at": item.analyzed_at,
            "scenario_snapshots": [
                {
                    "offer_id": x.offer_id,
                    "offer_price_per_tonne": x.offer_price_per_tonne,
                    "offer_currency": x.offer_currency,
                    "offer_fx_rate_to_base": x.offer_fx_rate_to_base,
                    "required_component_keys": list(x.required_component_keys),
                    "cost_components": [
                        {
                            "key": component.key,
                            "amount_per_tonne": str(component.amount_per_tonne),
                            "currency": component.currency,
                            "fx_rate_to_base": str(component.fx_rate_to_base),
                        }
                        for component in x.cost_components
                    ],
                    "selling_price_per_tonne": x.selling_price_per_tonne,
                    "selling_price_currency": x.selling_price_currency,
                    "selling_price_fx_rate_to_base": x.selling_price_fx_rate_to_base,
                    "assumptions": list(x.assumptions),
                    "excluded_costs": list(x.excluded_costs),
                }
                for x in item.scenario_snapshots
            ],
            "results": [
                {
                    "offer_id": x.offer_id,
                    "base_currency": x.base_currency,
                    "status": x.status.value,
                    "base_price_per_tonne": str(x.base_price_per_tonne),
                    "additional_costs_per_tonne": str(x.additional_costs_per_tonne),
                    "total_landed_cost_per_tonne": (
                        str(x.total_landed_cost_per_tonne)
                        if x.total_landed_cost_per_tonne is not None else None
                    ),
                    "missing_components": list(x.missing_components),
                    "gross_margin_per_tonne": (
                        str(x.gross_margin_per_tonne)
                        if x.gross_margin_per_tonne is not None else None
                    ),
                    "gross_margin_percent": (
                        str(x.gross_margin_percent)
                        if x.gross_margin_percent is not None else None
                    ),
                    "assumptions": list(x.assumptions),
                    "excluded_costs": list(x.excluded_costs),
                }
                for x in item.results
            ],
            "ranked_offer_ids": list(item.ranked_offer_ids),
            "ranking_complete": item.ranking_complete,
        }, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _load(raw: str) -> CommercialAnalysisRecord:
        data = json.loads(raw)
        scope = data["scope"]
        snapshots = tuple(
            AnalysisScenarioSnapshot(
                offer_id=x["offer_id"],
                offer_price_per_tonne=x["offer_price_per_tonne"],
                offer_currency=x["offer_currency"],
                offer_fx_rate_to_base=x["offer_fx_rate_to_base"],
                required_component_keys=tuple(x["required_component_keys"]),
                cost_components=tuple(
                    CostComponent(
                        component["key"],
                        Decimal(component["amount_per_tonne"]),
                        component["currency"],
                        __import__("decimal").Decimal(component["fx_rate_to_base"]),
                    )
                    for component in x["cost_components"]
                ),
                selling_price_per_tonne=x.get("selling_price_per_tonne"),
                selling_price_currency=x.get("selling_price_currency"),
                selling_price_fx_rate_to_base=x.get("selling_price_fx_rate_to_base"),
                assumptions=tuple(x["assumptions"]),
                excluded_costs=tuple(x["excluded_costs"]),
            )
            for x in data["scenario_snapshots"]
        )
        results = tuple(
            LandedCostResult(
                offer_id=x["offer_id"],
                base_currency=x["base_currency"],
                status=LandedCostStatus(x["status"]),
                base_price_per_tonne=__import__("decimal").Decimal(x["base_price_per_tonne"]),
                additional_costs_per_tonne=__import__("decimal").Decimal(x["additional_costs_per_tonne"]),
                total_landed_cost_per_tonne=(
                    __import__("decimal").Decimal(x["total_landed_cost_per_tonne"])
                    if x["total_landed_cost_per_tonne"] is not None else None
                ),
                missing_components=tuple(x["missing_components"]),
                gross_margin_per_tonne=(
                    __import__("decimal").Decimal(x["gross_margin_per_tonne"])
                    if x["gross_margin_per_tonne"] is not None else None
                ),
                gross_margin_percent=(
                    __import__("decimal").Decimal(x["gross_margin_percent"])
                    if x["gross_margin_percent"] is not None else None
                ),
                assumptions=tuple(x["assumptions"]),
                excluded_costs=tuple(x["excluded_costs"]),
            )
            for x in data["results"]
        )
        return CommercialAnalysisRecord(
            analysis_id=data["analysis_id"],
            request_id=data["request_id"],
            scope=Scope(
                scope["group_id"], company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            base_currency=data["base_currency"],
            analyst_id=data["analyst_id"],
            analyzed_at=data["analyzed_at"],
            scenario_snapshots=snapshots,
            results=results,
            ranked_offer_ids=tuple(data["ranked_offer_ids"]),
            ranking_complete=data["ranking_complete"],
        )

    def add(self, item: CommercialAnalysisRecord) -> CommercialAnalysisRecord:
        if not isinstance(item, CommercialAnalysisRecord):
            raise TypeError("item must be a CommercialAnalysisRecord")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_commercial_analyses
                    (analysis_id, group_id, business_id, request_id, analyzed_at, record_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    item.analysis_id, item.scope.group_id, item.scope.business_id,
                    item.request_id, item.analyzed_at, self._dump(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise CommercialAnalysisAlreadyExists(item.analysis_id) from exc
        return item

    def get_for_business(self, analysis_id: str, *, business_id: str) -> CommercialAnalysisRecord:
        row = self._connection.execute(
            "SELECT record_json FROM tia_commercial_analyses WHERE analysis_id = ? AND business_id = ?",
            (analysis_id, business_id),
        ).fetchone()
        if row is None:
            raise CommercialAnalysisNotFound(analysis_id)
        return self._load(row[0])

    def list_for_request(
        self, request_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[CommercialAnalysisRecord, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_commercial_analyses
             WHERE request_id = ? AND business_id = ?
             ORDER BY analyzed_at DESC, analysis_id
             LIMIT ?
            """,
            (request_id, business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)
