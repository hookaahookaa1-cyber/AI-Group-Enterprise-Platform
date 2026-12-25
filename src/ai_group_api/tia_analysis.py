"""Authenticated API for explicit-input, evidence-linked landed-cost analysis."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from fastapi import Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from group_foundation.errors import AccessDeniedError
from tia.analysis.landed_cost import CostComponent, LandedCostScenario, LandedCostStatus
from tia.analysis.repository_port import CommercialAnalysisNotFound
from tia.offers.sqlite_repository import OfferNotFound
from tia.provenance.models import AnalysisInputKind, AnalysisInputProvenance, AnalysisInputValueState
from .dependencies import get_trusted_context, require_csrf


class TIACostComponentInput(BaseModel):
    key: str = Field(min_length=1, max_length=128)
    amount_per_tonne: Decimal = Field(ge=0)
    currency: str = Field(pattern="^[A-Z]{3}$")
    fx_rate_to_base: Decimal = Field(gt=0)


class TIAAnalysisScenarioInput(BaseModel):
    offer_id: str = Field(min_length=1, max_length=128)
    base_currency: str = Field(pattern="^[A-Z]{3}$")
    offer_fx_rate_to_base: Decimal = Field(gt=0)
    required_component_keys: list[str] = Field(default_factory=list, max_length=100)
    cost_components: list[TIACostComponentInput] = Field(default_factory=list, max_length=100)
    selling_price_per_tonne: Decimal | None = Field(default=None, gt=0)
    selling_price_currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    selling_price_fx_rate_to_base: Decimal | None = Field(default=None, gt=0)
    assumptions: list[str] = Field(default_factory=list, max_length=100)
    excluded_costs: list[str] = Field(default_factory=list, max_length=100)


class TIAAnalysisInputProvenanceInput(BaseModel):
    provenance_id: str = Field(min_length=1, max_length=128)
    offer_id: str = Field(min_length=1, max_length=128)
    input_key: str = Field(min_length=1, max_length=128)
    input_kind: AnalysisInputKind
    value_state: AnalysisInputValueState
    value_text: str | None = None
    unit: str | None = Field(default=None, max_length=64)
    currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    base_currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    source_reference: str | None = Field(default=None, max_length=2048)
    source_evidence_ids: list[str] = Field(default_factory=list, max_length=100)
    source_observed_at: str | None = None
    collected_at: str | None = None
    valid_until: str | None = None
    provider: str | None = Field(default=None, max_length=128)
    assumption_rationale: str | None = Field(default=None, max_length=2048)


class TIAAnalysisCreateInput(BaseModel):
    scenarios: list[TIAAnalysisScenarioInput] = Field(min_length=1, max_length=100)
    input_provenance: list[TIAAnalysisInputProvenanceInput] = Field(default_factory=list, max_length=1000)


def _analysis_payload(item) -> dict[str, object]:
    return {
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
        "input_provenance": [
            {
                "provenance_id": entry.provenance_id,
                "analysis_id": entry.analysis_id,
                "offer_id": entry.offer_id,
                "input_key": entry.input_key,
                "input_kind": entry.input_kind.value,
                "value_state": entry.value_state.value,
                "value_text": entry.value_text,
                "unit": entry.unit,
                "currency": entry.currency,
                "base_currency": entry.base_currency,
                "source_reference": entry.source_reference,
                "source_evidence_ids": list(entry.source_evidence_ids),
                "source_mapping_refs": list(entry.source_mapping_refs),
                "source_observed_at": entry.source_observed_at,
                "collected_at": entry.collected_at,
                "valid_until": entry.valid_until,
                "provider": entry.provider,
                "assumption_rationale": entry.assumption_rationale,
                "recorded_by": entry.recorded_by,
                "recorded_at": entry.recorded_at,
            }
            for entry in item.input_provenance
        ],
        "scenario_snapshots": [
            {
                "offer_id": snapshot.offer_id,
                "offer_source_evidence_ids": list(snapshot.offer_source_evidence_ids),
                "offer_price_per_tonne": snapshot.offer_price_per_tonne,
                "offer_currency": snapshot.offer_currency,
                "offer_fx_rate_to_base": snapshot.offer_fx_rate_to_base,
                "required_component_keys": list(snapshot.required_component_keys),
                "cost_components": [
                    {
                        "key": component.key,
                        "amount_per_tonne": str(component.amount_per_tonne),
                        "currency": component.currency,
                        "fx_rate_to_base": str(component.fx_rate_to_base),
                    }
                    for component in snapshot.cost_components
                ],
                "selling_price_per_tonne": snapshot.selling_price_per_tonne,
                "selling_price_currency": snapshot.selling_price_currency,
                "selling_price_fx_rate_to_base": snapshot.selling_price_fx_rate_to_base,
                "assumptions": list(snapshot.assumptions),
                "excluded_costs": list(snapshot.excluded_costs),
            }
            for snapshot in item.scenario_snapshots
        ],
        "results": [
            {
                "offer_id": result.offer_id,
                "base_currency": result.base_currency,
                "status": result.status.value,
                "base_price_per_tonne": str(result.base_price_per_tonne),
                "additional_costs_per_tonne": str(result.additional_costs_per_tonne),
                "total_landed_cost_per_tonne": (
                    str(result.total_landed_cost_per_tonne)
                    if result.total_landed_cost_per_tonne is not None else None
                ),
                "missing_components": list(result.missing_components),
                "gross_margin_per_tonne": (
                    str(result.gross_margin_per_tonne)
                    if result.gross_margin_per_tonne is not None else None
                ),
                "gross_margin_percent": (
                    str(result.gross_margin_percent)
                    if result.gross_margin_percent is not None else None
                ),
                "assumptions": list(result.assumptions),
                "excluded_costs": list(result.excluded_costs),
            }
            for result in item.results
        ],
        "ranked_offer_ids": list(item.ranked_offer_ids),
        "ranking_complete": item.ranking_complete,
    }


def register_tia_analysis_routes(app, tia_application) -> None:
    if tia_application is None:
        raise ValueError("A Foundation-authorized TIA application is required")

    def translate_error(exc: Exception) -> None:
        if isinstance(exc, (AccessDeniedError, PermissionError)):
            raise HTTPException(status_code=403, detail="tia_access_denied") from exc
        if isinstance(exc, OfferNotFound):
            raise HTTPException(status_code=404, detail="tia_offer_not_found") from exc
        if isinstance(exc, CommercialAnalysisNotFound):
            raise HTTPException(status_code=404, detail="tia_analysis_not_found") from exc
        if isinstance(exc, (ValueError, TypeError)):
            raise HTTPException(status_code=422, detail="invalid_tia_analysis") from exc
        raise exc

    async def create_analysis(
        payload: TIAAnalysisCreateInput,
        request: Request,
        request_id: str = Query(min_length=1, max_length=128),
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(require_csrf),
    ):
        try:
            # Load offer snapshots only through the authorized TIA facade.
            stored_offers = tia_application.list_offers_as(
                context, request_id=request_id, business_id=business_id, limit=500,
            )
            offers_by_id = {item.offer_id: item for item in stored_offers}
            scenarios = []
            for supplied in payload.scenarios:
                offer = offers_by_id.get(supplied.offer_id)
                if offer is None:
                    raise OfferNotFound(supplied.offer_id)
                scenarios.append(LandedCostScenario(
                    offer=offer,
                    base_currency=supplied.base_currency,
                    offer_fx_rate_to_base=supplied.offer_fx_rate_to_base,
                    required_component_keys=tuple(supplied.required_component_keys),
                    cost_components=tuple(
                        CostComponent(
                            key=item.key,
                            amount_per_tonne=item.amount_per_tonne,
                            currency=item.currency,
                            fx_rate_to_base=item.fx_rate_to_base,
                        )
                        for item in supplied.cost_components
                    ),
                    analyst_id="UNTRUSTED_HTTP_CALLER",
                    analyzed_at=datetime.now(timezone.utc).isoformat(),
                    selling_price_per_tonne=supplied.selling_price_per_tonne,
                    selling_price_currency=supplied.selling_price_currency,
                    selling_price_fx_rate_to_base=supplied.selling_price_fx_rate_to_base,
                    assumptions=tuple(supplied.assumptions),
                    excluded_costs=tuple(supplied.excluded_costs),
                ))
            analyzed_at = datetime.now(timezone.utc).isoformat()
            provenance_records = []
            for entry in payload.input_provenance:
                offer = offers_by_id.get(entry.offer_id)
                if offer is None:
                    raise OfferNotFound(entry.offer_id)
                provenance_records.append(AnalysisInputProvenance(
                    provenance_id=entry.provenance_id,
                    scope=offer.scope,
                    analysis_id="PENDING_SERVER_ASSIGNMENT",
                    offer_id=entry.offer_id,
                    input_key=entry.input_key,
                    input_kind=entry.input_kind,
                    value_state=entry.value_state,
                    value_text=entry.value_text,
                    recorded_by="UNTRUSTED_HTTP_CALLER",
                    recorded_at=analyzed_at,
                    unit=entry.unit,
                    currency=entry.currency,
                    base_currency=entry.base_currency,
                    source_reference=entry.source_reference,
                    source_evidence_ids=tuple(entry.source_evidence_ids),
                    source_observed_at=entry.source_observed_at,
                    collected_at=entry.collected_at,
                    valid_until=entry.valid_until,
                    provider=entry.provider,
                    assumption_rationale=entry.assumption_rationale,
                ))
            record = tia_application.analyze_offers_as(
                context, scenarios=tuple(scenarios),
                analyzed_at=analyzed_at,
                input_provenance=tuple(provenance_records),
            )
            return _analysis_payload(record)
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/analyses", create_analysis,
        methods=["POST"], status_code=201, tags=["tia-analysis"],
    )

    async def read_analysis(
        analysis_id: str,
        business_id: str = Query(min_length=1, max_length=128),
        context=Depends(get_trusted_context),
    ):
        try:
            record = tia_application.read_analysis_as(
                context, analysis_id=analysis_id, business_id=business_id,
            )
            return _analysis_payload(record)
        except Exception as exc:
            translate_error(exc)

    app.add_api_route(
        "/api/v1/tia/analyses/{analysis_id}", read_analysis,
        methods=["GET"], tags=["tia-analysis"],
    )

