"""Commercial analysis orchestration with versioned, module-local calculation reuse."""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from uuid import uuid4

from tia.offers.repository import OfferNotFound, OfferRepository

from .landed_cost import (
    LandedCostCalculator, LandedCostResult, LandedCostScenario,
    LandedCostStatus, ProfitabilityCalculator,
)
from .records import AnalysisScenarioSnapshot, CommercialAnalysisRecord
from .repository_port import CommercialAnalysisRepository
from tia.provenance.models import AnalysisInputProvenance


class CommercialAnalysisError(ValueError):
    pass


class CommercialAnalysisService:
    """Persist immutable calculation snapshots and reuse unchanged module outputs."""

    RESULT_CONTRACT_VERSION = 2

    def __init__(
        self,
        *,
        offers: OfferRepository,
        analyses: CommercialAnalysisRepository,
    ) -> None:
        self.offers = offers
        self.analyses = analyses

    @staticmethod
    def _digest(value: object) -> str:
        encoded = json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        )
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    @staticmethod
    def _provenance_snapshot(
        entries: tuple[AnalysisInputProvenance, ...],
        *,
        offer_id: str,
        accepted_keys: set[str],
    ) -> list[dict[str, object]]:
        snapshots = []
        for item in sorted(entries, key=lambda value: (value.offer_id, value.input_key)):
            if item.offer_id != offer_id or item.input_key not in accepted_keys:
                continue
            snapshot = {
                "input_key": item.input_key,
                "input_kind": item.input_kind.value,
                "value_state": item.value_state.value,
                "value_text": item.value_text,
                "unit": item.unit,
                "currency": item.currency,
                "base_currency": item.base_currency,
                "source_reference": item.source_reference,
                "source_evidence_ids": list(item.source_evidence_ids),
                "source_mapping_refs": list(item.source_mapping_refs),
                "source_observed_at": item.source_observed_at,
                "collected_at": item.collected_at,
                "valid_until": item.valid_until,
                "provider": item.provider,
                "assumption_rationale": item.assumption_rationale,
            }
            # Preserve historical fingerprints when no D03 receipt binding exists.
            if item.d03_receipt_binding_refs:
                snapshot["d03_receipt_binding_refs"] = list(item.d03_receipt_binding_refs)
            snapshots.append(snapshot)
        return snapshots

    @classmethod
    def _calculation_fingerprints(
        cls,
        scenarios: tuple[LandedCostScenario, ...],
        input_provenance: tuple[AnalysisInputProvenance, ...],
    ) -> tuple[str, str]:
        first = scenarios[0]
        landed_payload = {
            "contract_version": cls.RESULT_CONTRACT_VERSION,
            "calculator_id": LandedCostCalculator.CALCULATOR_ID,
            "calculator_version": LandedCostCalculator.VERSION,
            "request_id": first.offer.request_id,
            "group_id": first.offer.scope.group_id,
            "company_id": first.offer.scope.company_id,
            "business_id": first.offer.scope.business_id,
            "base_currency": first.base_currency,
            "scenarios": [],
        }
        profitability_payload = {
            "contract_version": cls.RESULT_CONTRACT_VERSION,
            "calculator_id": ProfitabilityCalculator.CALCULATOR_ID,
            "calculator_version": ProfitabilityCalculator.VERSION,
            "landed_cost_dependency": None,
            "selling_terms": [],
        }
        for scenario in scenarios:
            component_keys = {
                *scenario.required_component_keys,
                *(component.key for component in scenario.cost_components),
                "offer_fx_rate_to_base",
                "offer_price_per_tonne",
                *(f"component_fx_rate_to_base:{component.key}" for component in scenario.cost_components),
            }
            landed_payload["scenarios"].append({
                "offer_id": scenario.offer.offer_id,
                "offer_price_per_tonne": str(scenario.offer.price_per_tonne),
                "offer_currency": scenario.offer.currency,
                "offer_source_reference": scenario.offer.source_reference,
                "offer_quoted_at": scenario.offer.quoted_at,
                "offer_valid_until": scenario.offer.valid_until,
                "offer_version": scenario.offer.version,
                "offer_source_evidence_ids": list(scenario.offer.source_evidence_ids),
                "offer_fx_rate_to_base": str(scenario.offer_fx_rate_to_base),
                "required_component_keys": sorted(scenario.required_component_keys),
                "cost_components": [
                    {
                        "key": item.key,
                        "amount_per_tonne": str(item.amount_per_tonne),
                        "currency": item.currency,
                        "fx_rate_to_base": str(item.fx_rate_to_base),
                    }
                    for item in sorted(scenario.cost_components, key=lambda item: item.key)
                ],
                "assumptions": list(scenario.assumptions),
                "excluded_costs": list(scenario.excluded_costs),
                "provenance": cls._provenance_snapshot(
                    input_provenance, offer_id=scenario.offer.offer_id,
                    accepted_keys=component_keys,
                ),
            })
            profitability_keys = {
                "selling_price", "selling_currency", "selling_fx_rate",
                "selling_price_per_tonne", "selling_price_fx_rate_to_base",
            }
            profitability_payload["selling_terms"].append({
                "offer_id": scenario.offer.offer_id,
                "selling_price_per_tonne": (
                    str(scenario.selling_price_per_tonne)
                    if scenario.selling_price_per_tonne is not None else None
                ),
                "selling_price_currency": scenario.selling_price_currency,
                "selling_price_fx_rate_to_base": (
                    str(scenario.selling_price_fx_rate_to_base)
                    if scenario.selling_price_fx_rate_to_base is not None else None
                ),
                "provenance": cls._provenance_snapshot(
                    input_provenance, offer_id=scenario.offer.offer_id,
                    accepted_keys=profitability_keys,
                ),
            })
        landed_fingerprint = cls._digest(landed_payload)
        profitability_payload["landed_cost_dependency"] = landed_fingerprint
        return landed_fingerprint, cls._digest(profitability_payload)

    def analyze(
        self,
        scenarios: tuple[LandedCostScenario, ...],
        *,
        analyst_id: str,
        analyzed_at: str,
        input_provenance: tuple[AnalysisInputProvenance, ...] = (),
    ) -> CommercialAnalysisRecord:
        if not scenarios:
            raise CommercialAnalysisError("At least one offer scenario is required")
        if not isinstance(analyst_id, str) or not analyst_id.strip():
            raise CommercialAnalysisError("A trusted analyst identity is required")
        if not isinstance(analyzed_at, str) or not analyzed_at.strip():
            raise CommercialAnalysisError("An analysis timestamp is required")
        if not isinstance(input_provenance, tuple) or any(
            not isinstance(item, AnalysisInputProvenance) for item in input_provenance
        ):
            raise CommercialAnalysisError("input_provenance must be a tuple of AnalysisInputProvenance values")
        first = scenarios[0]
        if any(
            item.offer.scope != first.offer.scope
            or item.offer.request_id != first.offer.request_id
            for item in scenarios
        ):
            raise CommercialAnalysisError("All offers must belong to the same request and exact Business scope")
        if len({item.offer.offer_id for item in scenarios}) != len(scenarios):
            raise CommercialAnalysisError("Offer IDs in a calculation run must be unique")
        if len({item.base_currency for item in scenarios}) != 1:
            raise CommercialAnalysisError("All scenarios must use the same base currency")
        for scenario in scenarios:
            try:
                stored = self.offers.get_for_business(
                    scenario.offer.offer_id,
                    business_id=first.offer.scope.business_id,
                )
            except OfferNotFound as exc:
                raise CommercialAnalysisError("Every analyzed offer must be stored in the same Business") from exc
            if stored != scenario.offer:
                raise CommercialAnalysisError("Scenario offer must match the stored offer snapshot")

        trusted_scenarios = tuple(
            replace(item, analyst_id=analyst_id, analyzed_at=analyzed_at)
            for item in scenarios
        )
        scenario_offer_ids = {item.offer.offer_id for item in trusted_scenarios}
        for entry in input_provenance:
            if entry.scope != first.offer.scope:
                raise CommercialAnalysisError("Input provenance must match the exact Business scope")
            if entry.offer_id not in scenario_offer_ids:
                raise CommercialAnalysisError("Input provenance must reference an offer in this analysis")

        landed_fingerprint, profitability_fingerprint = self._calculation_fingerprints(
            trusted_scenarios, input_provenance,
        )
        history = self.analyses.list_for_request(
            first.offer.request_id, business_id=first.offer.scope.business_id, limit=500,
        )
        prior_landed = next((
            item for item in history
            if item.scope == first.offer.scope
            and item.result_contract_version == self.RESULT_CONTRACT_VERSION
            and item.landed_cost_calculator_id == LandedCostCalculator.CALCULATOR_ID
            and item.landed_cost_calculator_version == LandedCostCalculator.VERSION
            and item.landed_cost_input_fingerprint == landed_fingerprint
            and tuple(result.offer_id for result in item.results)
                == tuple(value.offer.offer_id for value in trusted_scenarios)
        ), None)

        if prior_landed is not None:
            cost_results = tuple(
                replace(
                    result,
                    gross_margin_per_tonne=None,
                    gross_margin_percent=None,
                )
                for result in prior_landed.results
            )
            landed_reused_from = prior_landed.analysis_id
        else:
            cost_results = tuple(
                LandedCostCalculator.calculate_cost(item)
                for item in trusted_scenarios
            )
            landed_reused_from = None

        prior_profitability = next((
            item for item in history
            if item.scope == first.offer.scope
            and item.result_contract_version == self.RESULT_CONTRACT_VERSION
            and item.profitability_calculator_id == ProfitabilityCalculator.CALCULATOR_ID
            and item.profitability_calculator_version == ProfitabilityCalculator.VERSION
            and item.landed_cost_input_fingerprint == landed_fingerprint
            and item.profitability_input_fingerprint == profitability_fingerprint
            and tuple(result.offer_id for result in item.profitability_results)
                == tuple(value.offer.offer_id for value in trusted_scenarios)
            and bool(item.profitability_results)
        ), None)
        if prior_profitability is not None:
            profitability_results = prior_profitability.profitability_results
            profitability_reused_from = prior_profitability.analysis_id
        else:
            profitability_results = tuple(
                ProfitabilityCalculator.calculate(
                    cost_result, scenario,
                    landed_cost_input_fingerprint=landed_fingerprint,
                )
                for cost_result, scenario in zip(cost_results, trusted_scenarios)
            )
            profitability_reused_from = None

        profitability_by_offer = {
            item.offer_id: item for item in profitability_results
        }
        results = tuple(
            replace(
                cost_result,
                gross_margin_per_tonne=profitability_by_offer[cost_result.offer_id].gross_margin_per_tonne,
                gross_margin_percent=profitability_by_offer[cost_result.offer_id].gross_margin_percent,
            )
            for cost_result in cost_results
        )
        ranking_complete = all(item.status is LandedCostStatus.COMPLETE for item in results)
        ranked_offer_ids = ()
        if ranking_complete:
            ranked_offer_ids = tuple(
                item.offer_id for item in sorted(
                    results,
                    key=lambda result: (result.total_landed_cost_per_tonne, result.offer_id),
                )
            )
        snapshots = tuple(
            AnalysisScenarioSnapshot(
                offer_id=item.offer.offer_id,
                offer_source_evidence_ids=item.offer.source_evidence_ids,
                offer_source_reference=item.offer.source_reference,
                offer_quoted_at=item.offer.quoted_at,
                offer_valid_until=item.offer.valid_until,
                offer_version=item.offer.version,
                offer_price_per_tonne=str(item.offer.price_per_tonne),
                offer_currency=item.offer.currency,
                offer_fx_rate_to_base=str(item.offer_fx_rate_to_base),
                required_component_keys=item.required_component_keys,
                cost_components=item.cost_components,
                selling_price_per_tonne=(
                    str(item.selling_price_per_tonne)
                    if item.selling_price_per_tonne is not None else None
                ),
                selling_price_currency=item.selling_price_currency,
                selling_price_fx_rate_to_base=(
                    str(item.selling_price_fx_rate_to_base)
                    if item.selling_price_fx_rate_to_base is not None else None
                ),
                assumptions=item.assumptions,
                excluded_costs=item.excluded_costs,
            )
            for item in trusted_scenarios
        )
        resolved_analysis_id = f"ANL-{uuid4().hex}"
        bound_input_provenance = tuple(
            replace(
                entry, analysis_id=resolved_analysis_id,
                recorded_by=analyst_id, recorded_at=analyzed_at,
            )
            for entry in input_provenance
        )
        record = CommercialAnalysisRecord(
            analysis_id=resolved_analysis_id,
            request_id=first.offer.request_id,
            scope=first.offer.scope,
            base_currency=trusted_scenarios[0].base_currency,
            analyst_id=analyst_id,
            analyzed_at=analyzed_at,
            scenario_snapshots=snapshots,
            results=results,
            ranked_offer_ids=ranked_offer_ids,
            ranking_complete=ranking_complete,
            input_provenance=bound_input_provenance,
            result_contract_version=self.RESULT_CONTRACT_VERSION,
            landed_cost_calculator_id=LandedCostCalculator.CALCULATOR_ID,
            landed_cost_calculator_version=LandedCostCalculator.VERSION,
            landed_cost_input_fingerprint=landed_fingerprint,
            profitability_calculator_id=ProfitabilityCalculator.CALCULATOR_ID,
            profitability_calculator_version=ProfitabilityCalculator.VERSION,
            profitability_input_fingerprint=profitability_fingerprint,
            profitability_results=profitability_results,
            landed_cost_reused_from_analysis_id=landed_reused_from,
            profitability_reused_from_analysis_id=profitability_reused_from,
        )
        return self.analyses.add(record)
