"""Provider-neutral JSON codec for immutable TIA commercial analysis snapshots."""
from __future__ import annotations
import json
from decimal import Decimal
from group_foundation.models import Scope
from .landed_cost import CostComponent, LandedCostResult, LandedCostStatus, ProfitabilityResult, ProfitabilityStatus
from .records import AnalysisScenarioSnapshot, CommercialAnalysisRecord
from tia.provenance.models import AnalysisInputKind, AnalysisInputProvenance, AnalysisInputValueState


def dump_commercial_analysis(item: CommercialAnalysisRecord) -> str:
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
        "input_provenance": [
            {
                "provenance_id": x.provenance_id,
                "group_id": x.scope.group_id,
                "company_id": x.scope.company_id,
                "business_id": x.scope.business_id,
                "analysis_id": x.analysis_id,
                "offer_id": x.offer_id,
                "input_key": x.input_key,
                "input_kind": x.input_kind.value,
                "value_state": x.value_state.value,
                "value_text": x.value_text,
                "recorded_by": x.recorded_by,
                "recorded_at": x.recorded_at,
                "unit": x.unit,
                "currency": x.currency,
                "base_currency": x.base_currency,
                "source_reference": x.source_reference,
                "source_evidence_ids": list(x.source_evidence_ids),
                "source_mapping_refs": list(x.source_mapping_refs),
                "d03_receipt_binding_refs": list(x.d03_receipt_binding_refs),
                "source_observed_at": x.source_observed_at,
                "collected_at": x.collected_at,
                "valid_until": x.valid_until,
                "provider": x.provider,
                "assumption_rationale": x.assumption_rationale,
            }
            for x in item.input_provenance
        ],
        "scenario_snapshots": [
            {
                "offer_id": x.offer_id,
                "offer_source_evidence_ids": list(x.offer_source_evidence_ids),
                "offer_source_reference": x.offer_source_reference,
                "offer_quoted_at": x.offer_quoted_at,
                "offer_valid_until": x.offer_valid_until,
                "offer_version": x.offer_version,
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
        "result_contract_version": item.result_contract_version,
        "landed_cost_calculator_id": item.landed_cost_calculator_id,
        "landed_cost_calculator_version": item.landed_cost_calculator_version,
        "landed_cost_input_fingerprint": item.landed_cost_input_fingerprint,
        "profitability_calculator_id": item.profitability_calculator_id,
        "profitability_calculator_version": item.profitability_calculator_version,
        "profitability_input_fingerprint": item.profitability_input_fingerprint,
        "profitability_reused_from_analysis_id": item.profitability_reused_from_analysis_id,
        "landed_cost_reused_from_analysis_id": item.landed_cost_reused_from_analysis_id,
        "profitability_results": [
            {
                "offer_id": x.offer_id,
                "base_currency": x.base_currency,
                "status": x.status.value,
                "landed_cost_per_tonne": str(x.landed_cost_per_tonne) if x.landed_cost_per_tonne is not None else None,
                "selling_price_per_tonne_base": str(x.selling_price_per_tonne_base) if x.selling_price_per_tonne_base is not None else None,
                "gross_margin_per_tonne": str(x.gross_margin_per_tonne) if x.gross_margin_per_tonne is not None else None,
                "gross_margin_percent": str(x.gross_margin_percent) if x.gross_margin_percent is not None else None,
                "missing_inputs": list(x.missing_inputs),
                "assumptions": list(x.assumptions),
                "excluded_costs": list(x.excluded_costs),
                "landed_cost_input_fingerprint": x.landed_cost_input_fingerprint,
            }
            for x in item.profitability_results
        ],
    }, separators=(",", ":"), sort_keys=True)


def load_commercial_analysis(raw: str) -> CommercialAnalysisRecord:
    data = json.loads(raw)
    scope = data["scope"]
    snapshots = tuple(
        AnalysisScenarioSnapshot(
            offer_id=x["offer_id"],
            offer_source_evidence_ids=tuple(x.get("offer_source_evidence_ids", ())),
            offer_source_reference=x.get("offer_source_reference"),
            offer_quoted_at=x.get("offer_quoted_at"),
            offer_valid_until=x.get("offer_valid_until"),
            offer_version=x.get("offer_version"),
            offer_price_per_tonne=x["offer_price_per_tonne"],
            offer_currency=x["offer_currency"],
            offer_fx_rate_to_base=x["offer_fx_rate_to_base"],
            required_component_keys=tuple(x["required_component_keys"]),
            cost_components=tuple(
                CostComponent(
                    component["key"],
                    Decimal(component["amount_per_tonne"]),
                    component["currency"],
                    Decimal(component["fx_rate_to_base"]),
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
            base_price_per_tonne=Decimal(x["base_price_per_tonne"]),
            additional_costs_per_tonne=Decimal(x["additional_costs_per_tonne"]),
            total_landed_cost_per_tonne=(
                Decimal(x["total_landed_cost_per_tonne"])
                if x["total_landed_cost_per_tonne"] is not None else None
            ),
            missing_components=tuple(x["missing_components"]),
            gross_margin_per_tonne=(
                Decimal(x["gross_margin_per_tonne"])
                if x["gross_margin_per_tonne"] is not None else None
            ),
            gross_margin_percent=(
                Decimal(x["gross_margin_percent"])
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
        result_contract_version=data.get("result_contract_version", 0),
        landed_cost_calculator_id=data.get("landed_cost_calculator_id", "legacy.unknown"),
        landed_cost_calculator_version=data.get("landed_cost_calculator_version", "unknown"),
        landed_cost_input_fingerprint=data.get("landed_cost_input_fingerprint", ""),
        profitability_calculator_id=data.get("profitability_calculator_id", "legacy.unknown"),
        profitability_calculator_version=data.get("profitability_calculator_version", "unknown"),
        profitability_input_fingerprint=data.get("profitability_input_fingerprint", ""),
        landed_cost_reused_from_analysis_id=data.get("landed_cost_reused_from_analysis_id"),
        profitability_reused_from_analysis_id=data.get("profitability_reused_from_analysis_id"),
        profitability_results=tuple(
            ProfitabilityResult(
                offer_id=x["offer_id"],
                base_currency=x["base_currency"],
                status=ProfitabilityStatus(x["status"]),
                landed_cost_per_tonne=Decimal(x["landed_cost_per_tonne"]) if x.get("landed_cost_per_tonne") is not None else None,
                selling_price_per_tonne_base=Decimal(x["selling_price_per_tonne_base"]) if x.get("selling_price_per_tonne_base") is not None else None,
                gross_margin_per_tonne=Decimal(x["gross_margin_per_tonne"]) if x.get("gross_margin_per_tonne") is not None else None,
                gross_margin_percent=Decimal(x["gross_margin_percent"]) if x.get("gross_margin_percent") is not None else None,
                missing_inputs=tuple(x.get("missing_inputs", ())),
                assumptions=tuple(x.get("assumptions", ())),
                excluded_costs=tuple(x.get("excluded_costs", ())),
                landed_cost_input_fingerprint=x.get("landed_cost_input_fingerprint"),
            )
            for x in data.get("profitability_results", ())
        ),
        input_provenance=tuple(
            AnalysisInputProvenance(
                provenance_id=x["provenance_id"],
                scope=Scope(x["group_id"], company_id=x.get("company_id"), business_id=x.get("business_id")),
                analysis_id=x["analysis_id"],
                offer_id=x["offer_id"],
                input_key=x["input_key"],
                input_kind=AnalysisInputKind(x["input_kind"]),
                value_state=AnalysisInputValueState(x["value_state"]),
                value_text=x.get("value_text"),
                recorded_by=x["recorded_by"],
                recorded_at=x["recorded_at"],
                unit=x.get("unit"),
                currency=x.get("currency"),
                base_currency=x.get("base_currency"),
                source_reference=x.get("source_reference"),
                source_evidence_ids=tuple(x.get("source_evidence_ids", ())),
                source_mapping_refs=tuple(x.get("source_mapping_refs", ())),
                d03_receipt_binding_refs=tuple(x.get("d03_receipt_binding_refs", ())),
                source_observed_at=x.get("source_observed_at"),
                collected_at=x.get("collected_at"),
                valid_until=x.get("valid_until"),
                provider=x.get("provider"),
                assumption_rationale=x.get("assumption_rationale"),
            )
            for x in data.get("input_provenance", ())
        ),
    )
