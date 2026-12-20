"""Auditable commercial analysis records and immutable input snapshots."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from group_foundation.models import Scope

from .landed_cost import CostComponent, LandedCostResult, LandedCostStatus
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
        from tia.provenance.models import AnalysisInputProvenance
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
        expected_complete = all(item.status == LandedCostStatus.COMPLETE for item in self.results)
        if self.ranking_complete != expected_complete:
            raise ValueError("ranking_complete must reflect completeness of all offer results")
        if self.ranking_complete and set(self.ranked_offer_ids) != set(snapshot_ids):
            raise ValueError("A complete ranking must include every offer exactly once")
        if not self.ranking_complete and self.ranked_offer_ids:
            raise ValueError("Incomplete comparisons cannot carry a ranked offer list")
