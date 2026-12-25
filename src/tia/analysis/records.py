"""Auditable commercial analysis records and immutable input snapshots."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from group_foundation.models import Scope

from .landed_cost import CostComponent, LandedCostResult, LandedCostStatus, ProfitabilityResult
if TYPE_CHECKING:
    from tia.provenance.models import AnalysisInputProvenance


@dataclass(frozen=True, slots=True)
class AnalysisScenarioSnapshot:
    offer_id: str
    offer_price_per_tonne: str
    offer_currency: str
    offer_fx_rate_to_base: str
    required_component_keys: tuple[str, ...]
    cost_components: tuple[CostComponent, ...]
    selling_price_per_tonne: str | None
    selling_price_currency: str | None
    selling_price_fx_rate_to_base: str | None
    assumptions: tuple[str, ...]
    excluded_costs: tuple[str, ...]
    offer_source_evidence_ids: tuple[str, ...] = ()
    offer_source_reference: str | None = None
    offer_quoted_at: str | None = None
    offer_valid_until: str | None = None
    offer_version: int | None = None


@dataclass(frozen=True, slots=True)
class CommercialAnalysisRecord:
    analysis_id: str
    request_id: str
    scope: Scope
    base_currency: str
    analyst_id: str
    analyzed_at: str
    scenario_snapshots: tuple[AnalysisScenarioSnapshot, ...]
    results: tuple[LandedCostResult, ...]
    ranked_offer_ids: tuple[str, ...]
    ranking_complete: bool
    input_provenance: tuple[AnalysisInputProvenance, ...] = ()
    result_contract_version: int = 0
    landed_cost_calculator_id: str = "legacy.unknown"
    landed_cost_calculator_version: str = "unknown"
    landed_cost_input_fingerprint: str = ""
    profitability_calculator_id: str = "legacy.unknown"
    profitability_calculator_version: str = "unknown"
    profitability_input_fingerprint: str = ""
    profitability_results: tuple[ProfitabilityResult, ...] = ()
    landed_cost_reused_from_analysis_id: str | None = None
    profitability_reused_from_analysis_id: str | None = None

    def __post_init__(self) -> None:
        for name in ("analysis_id", "request_id", "base_currency", "analyst_id", "analyzed_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id:
            raise ValueError("An exact Group and Business scope is required")
        if not self.scenario_snapshots or not self.results:
            raise ValueError("Analysis must contain scenario inputs and results")
        if len(self.scenario_snapshots) != len(self.results):
            raise ValueError("Every scenario snapshot must have exactly one result")
        snapshot_ids = tuple(item.offer_id for item in self.scenario_snapshots)
        result_ids = tuple(item.offer_id for item in self.results)
        if snapshot_ids != result_ids or len(set(snapshot_ids)) != len(snapshot_ids):
            raise ValueError("Scenario and result offer IDs must align uniquely")
        if any(
            not isinstance(evidence_id, str) or not evidence_id.strip()
            for snapshot in self.scenario_snapshots
            for evidence_id in snapshot.offer_source_evidence_ids
        ):
            raise ValueError("Offer source evidence references must be non-empty strings")
        if self.result_contract_version >= 1:
            for snapshot in self.scenario_snapshots:
                if (
                    not isinstance(snapshot.offer_source_reference, str)
                    or not snapshot.offer_source_reference.strip()
                    or not isinstance(snapshot.offer_quoted_at, str)
                    or not snapshot.offer_quoted_at.strip()
                    or isinstance(snapshot.offer_version, bool)
                    or not isinstance(snapshot.offer_version, int)
                    or snapshot.offer_version < 1
                ):
                    raise ValueError("Versioned analysis snapshots require exact offer source, quote time and version")
        from tia.provenance.models import (
            AnalysisInputKind, AnalysisInputProvenance, AnalysisInputValueState,
        )
        if not isinstance(self.input_provenance, tuple) or any(
            not isinstance(item, AnalysisInputProvenance) for item in self.input_provenance
        ):
            raise ValueError("input_provenance must be a tuple of AnalysisInputProvenance values")
        provenance_ids = tuple(item.provenance_id for item in self.input_provenance)
        provenance_keys = tuple((item.offer_id, item.input_key) for item in self.input_provenance)
        if len(set(provenance_ids)) != len(provenance_ids):
            raise ValueError("Analysis input provenance IDs must be unique")
        if len(set(provenance_keys)) != len(provenance_keys):
            raise ValueError("Analysis input provenance offer/input keys must be unique")
        snapshot_ids_set = set(snapshot_ids)
        for item in self.input_provenance:
            if item.analysis_id != self.analysis_id or item.scope != self.scope:
                raise ValueError("Analysis input provenance must match the exact analysis ID and scope")
            if item.offer_id not in snapshot_ids_set:
                raise ValueError("Analysis input provenance must reference an offer in this analysis")
            snapshot = next(value for value in self.scenario_snapshots if value.offer_id == item.offer_id)
            is_value = item.value_state in {
                AnalysisInputValueState.SOURCE_STATED, AnalysisInputValueState.ASSUMPTION,
            }
            if item.input_kind == AnalysisInputKind.FX_RATE:
                if item.input_key == "offer_fx_rate_to_base":
                    expected_value, expected_currency = snapshot.offer_fx_rate_to_base, snapshot.offer_currency
                elif item.input_key == "selling_price_fx_rate_to_base":
                    expected_value, expected_currency = snapshot.selling_price_fx_rate_to_base, snapshot.selling_price_currency
                elif item.input_key.startswith("component_fx_rate_to_base:"):
                    component_key = item.input_key.split(":", 1)[1]
                    component = next((value for value in snapshot.cost_components if value.key == component_key), None)
                    expected_value = None if component is None else str(component.fx_rate_to_base)
                    expected_currency = None if component is None else component.currency
                else:
                    raise ValueError("Unknown FX provenance input_key")
                if is_value:
                    if expected_value is None or item.value_text != str(expected_value):
                        raise ValueError("FX provenance value must match the exact analysis snapshot")
                    if item.currency != expected_currency or item.base_currency != self.base_currency:
                        raise ValueError("FX provenance currency pair must match the exact analysis snapshot")
                elif expected_value is not None:
                    raise ValueError("FX provenance cannot be UNKNOWN/NOT_APPLICABLE when snapshot has a value")
            else:
                component = next((value for value in snapshot.cost_components if value.key == item.input_key), None)
                if is_value:
                    if component is None or item.value_text != str(component.amount_per_tonne):
                        raise ValueError("Cost provenance value must match the exact analysis snapshot")
                    if item.currency != component.currency or item.base_currency != self.base_currency or item.unit != "per_tonne":
                        raise ValueError("Cost provenance units/currency must match the exact analysis snapshot")
                elif component is not None:
                    raise ValueError("Cost provenance cannot be UNKNOWN/NOT_APPLICABLE when snapshot has a value")
                elif item.value_state == AnalysisInputValueState.UNKNOWN and item.input_key not in snapshot.required_component_keys:
                    raise ValueError("UNKNOWN provenance must reference a required missing cost component")
                elif item.value_state == AnalysisInputValueState.NOT_APPLICABLE and item.input_key in snapshot.required_component_keys:
                    raise ValueError("A required cost component cannot be marked NOT_APPLICABLE")
        expected_complete = all(item.status == LandedCostStatus.COMPLETE for item in self.results)
        if self.ranking_complete != expected_complete:
            raise ValueError("ranking_complete must reflect completeness of all offer results")
        if self.ranking_complete and set(self.ranked_offer_ids) != set(snapshot_ids):
            raise ValueError("A complete ranking must include every offer exactly once")
        if not self.ranking_complete and self.ranked_offer_ids:
            raise ValueError("Incomplete comparisons cannot carry a ranked offer list")
        if isinstance(self.result_contract_version, bool) or not isinstance(self.result_contract_version, int) or self.result_contract_version < 0:
            raise ValueError("result_contract_version must be a non-negative integer")
        for name in (
            "landed_cost_calculator_id", "landed_cost_calculator_version",
            "profitability_calculator_id", "profitability_calculator_version",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("landed_cost_input_fingerprint", "profitability_input_fingerprint"):
            value = getattr(self, name)
            if value and (
                not isinstance(value, str) or len(value) != 64
                or any(char not in "0123456789abcdef" for char in value)
            ):
                raise ValueError(f"{name} must be a lowercase SHA-256 hex digest")
        if not isinstance(self.profitability_results, tuple) or any(
            not isinstance(item, ProfitabilityResult) for item in self.profitability_results
        ):
            raise ValueError("profitability_results must contain ProfitabilityResult values")
        if self.result_contract_version == 0:
            if self.landed_cost_input_fingerprint or self.profitability_input_fingerprint or self.profitability_results:
                raise ValueError("Legacy unversioned analyses cannot claim versioned calculator fingerprints/results")
        else:
            if not self.landed_cost_input_fingerprint or not self.profitability_input_fingerprint:
                raise ValueError("Versioned calculation results require both module input fingerprints")
            if not self.profitability_results or len(self.profitability_results) != len(self.results):
                raise ValueError("Versioned calculation results require one typed profitability result per offer")
            if self.landed_cost_calculator_id == "legacy.unknown" or self.profitability_calculator_id == "legacy.unknown":
                raise ValueError("Versioned calculation results require explicit calculator identities")
        if self.profitability_results:
            profitability_ids = tuple(item.offer_id for item in self.profitability_results)
            if profitability_ids != snapshot_ids:
                raise ValueError("Profitability results must align exactly with scenario offer IDs")
            for result, landed in zip(self.profitability_results, self.results):
                if result.base_currency != self.base_currency or result.base_currency != landed.base_currency:
                    raise ValueError("Profitability currency must match the analysis and landed-cost result")
                if result.gross_margin_per_tonne != landed.gross_margin_per_tonne:
                    raise ValueError("Persisted margin projection must match the typed profitability result")
                if result.gross_margin_percent != landed.gross_margin_percent:
                    raise ValueError("Persisted margin percentage must match the typed profitability result")
                if result.landed_cost_input_fingerprint != self.landed_cost_input_fingerprint:
                    raise ValueError("Profitability result must bind the exact landed-cost input fingerprint")
        for name in ("landed_cost_reused_from_analysis_id", "profitability_reused_from_analysis_id"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip() or value == self.analysis_id):
                raise ValueError(f"{name} must reference a distinct prior analysis when provided")
