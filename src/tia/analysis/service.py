"""Commercial analysis orchestration and immutable input snapshot creation."""

from __future__ import annotations

from dataclasses import replace
from uuid import uuid4

from tia.offers.repository import OfferNotFound, OfferRepository

from .landed_cost import LandedCostCalculator, LandedCostScenario
from .records import AnalysisScenarioSnapshot, CommercialAnalysisRecord
from .repository_port import CommercialAnalysisRepository
from tia.provenance.models import AnalysisInputProvenance


class CommercialAnalysisError(ValueError):
    pass


class CommercialAnalysisService:
    def __init__(
        self,
        *,
        offers: OfferRepository,
        analyses: CommercialAnalysisRepository,
    ) -> None:
        self.offers = offers
        self.analyses = analyses

    def analyze(
        self,
        scenarios: tuple[LandedCostScenario, ...],
        *,
        analyst_id: str,
        analyzed_at: str,
        analysis_id: str | None = None,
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
        if input_provenance and (not isinstance(analysis_id, str) or not analysis_id.strip()):
            raise CommercialAnalysisError("A caller-supplied analysis_id is required when provenance is supplied")
        first = scenarios[0]
        if any(
            item.offer.scope != first.offer.scope
            or item.offer.request_id != first.offer.request_id
            for item in scenarios
        ):
            raise CommercialAnalysisError("All offers must belong to the same request and exact Business scope")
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
        trusted_scenarios = tuple(replace(item, analyst_id=analyst_id, analyzed_at=analyzed_at) for item in scenarios)
        comparison = LandedCostCalculator.compare(trusted_scenarios)
        snapshots = tuple(
            AnalysisScenarioSnapshot(
                offer_id=item.offer.offer_id,
                offer_source_evidence_ids=item.offer.source_evidence_ids,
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
        resolved_analysis_id = analysis_id or f"ANL-{uuid4().hex}"
        if input_provenance:
            scenario_offer_ids = {item.offer.offer_id for item in trusted_scenarios}
            for entry in input_provenance:
                if entry.analysis_id != resolved_analysis_id or entry.scope != first.offer.scope:
                    raise CommercialAnalysisError("Input provenance must match the exact analysis ID and Business scope")
                if entry.offer_id not in scenario_offer_ids:
                    raise CommercialAnalysisError("Input provenance must reference an offer in this analysis")
        record = CommercialAnalysisRecord(
            analysis_id=resolved_analysis_id,
            request_id=first.offer.request_id,
            scope=first.offer.scope,
            base_currency=comparison.base_currency,
            analyst_id=analyst_id,
            analyzed_at=analyzed_at,
            scenario_snapshots=snapshots,
            results=comparison.results,
            ranked_offer_ids=comparison.ranked_offer_ids,
            ranking_complete=comparison.ranking_complete,
            input_provenance=input_provenance,
        )
        return self.analyses.add(record)
