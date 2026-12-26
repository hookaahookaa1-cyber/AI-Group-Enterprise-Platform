"""Compose an evidence-led, product-specific TIA research-desk plan.

This module is pure planning. It performs no network calls, does not invent
translations or country identities, and never treats catalogue metadata as a
retrieval grant. Verified country roles must be projected from exact reviewed
D03 source/evidence/finding records before entering the adaptive map.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Protocol

from group_operating_systems.research.source_catalogue import ResearchSourceCatalogueProfile
from tia.discovery.country_evidence import (
    CountryMarketEvidenceClaim, project_country_market_claim,
)
from tia.research_integration.contracts import (
    ResearchEvidenceReference, ResearchFindingReference, ResearchSourceReference,
)
from tia.discovery.country_map import (
    AdaptiveCountryMapIntent, AdaptiveCountryResearchMap,
    CountryLocalizedName, CountryMarketSignal, ExplicitCountryConstraint,
    build_adaptive_country_research_map, build_country_desk_roles,
)
from tia.discovery.country_intelligence import (
    CountryIntelligenceDiscoveryIntent, CountryIntelligenceDiscoveryPlan,
    CountryIntelligenceQueryHandoff, build_country_intelligence_discovery_plan,
    build_country_intelligence_query_handoff,
)
from tia.discovery.query_planner import (
    CountryDeskResearchIntent, LocalizedQueryTerms, DEFAULT_SOURCE_CATEGORIES,
)
from tia.requests.models import TradeRequest, TradeRequestStatus
from tia.discovery.exploratory_query_planner import (
    ExploratoryCountryDeskPlan, ExploratoryLocalizedTerms,
    build_exploratory_country_desk_plan, exploratory_intent_from_trade_request,
)
from tia.discovery.reference_errors import TIAResearchReferenceResolutionError


@dataclass(frozen=True, slots=True)
class CountryMarketEvidenceBundle:
    """Exact authorized TIA D03 read DTOs needed to project one reviewed country claim."""

    claim: CountryMarketEvidenceClaim
    source: ResearchSourceReference
    evidence: ResearchEvidenceReference
    finding: ResearchFindingReference

    def __post_init__(self) -> None:
        if not isinstance(self.claim, CountryMarketEvidenceClaim):
            raise TypeError("claim must be a CountryMarketEvidenceClaim")
        if not isinstance(self.source, ResearchSourceReference):
            raise TypeError("source must be a TIA D03 ResearchSourceReference")
        if not isinstance(self.evidence, ResearchEvidenceReference):
            raise TypeError("evidence must be a TIA D03 ResearchEvidenceReference")
        if not isinstance(self.finding, ResearchFindingReference):
            raise TypeError("finding must be a TIA D03 ResearchFindingReference")


@dataclass(frozen=True, slots=True)
class TIAResearchDeskInputIssue:
    """Reason-coded partial failure while composing trusted research inputs."""

    code: str
    detail: str
    project_id: str | None = None
    finding_id: str | None = None

    def __post_init__(self) -> None:
        for name in ("code", "detail"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("project_id", "finding_id"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} must be non-empty when supplied")


@dataclass(frozen=True, slots=True)
class TIAResearchDeskPlan:
    """Inspectable planning result; a missing handoff is an explicit no-run state."""

    request_id: str
    request_version: int
    product_key: str | None
    adaptive_country_map: AdaptiveCountryResearchMap | None
    discovery_plan: CountryIntelligenceDiscoveryPlan | None
    query_handoff: CountryIntelligenceQueryHandoff | None
    disposition: str
    disposition_reason: str
    specification_terms: tuple[str, ...]
    input_issues: tuple[TIAResearchDeskInputIssue, ...] = ()
    reference_snapshot_id: str | None = None
    reference_snapshot_version: int | None = None
    exploratory_plan: ExploratoryCountryDeskPlan | None = None

    @property
    def query_count(self) -> int:
        return 0 if self.query_handoff is None else len(self.query_handoff.query_plan.queries)

    @property
    def source_target_count(self) -> int:
        return 0 if self.discovery_plan is None else len(self.discovery_plan.targets)

    @property
    def coverage_denominator(self) -> int:
        return 0 if self.discovery_plan is None else self.discovery_plan.coverage_denominator

    @property
    def uncovered_cells(self) -> int:
        return 0 if self.discovery_plan is None else self.discovery_plan.uncovered_cells


def _specification_terms(request: TradeRequest) -> tuple[str, ...]:
    product = request.product
    terms: list[str] = []
    if product.grade_or_intended_use:
        terms.append(f"grade or intended use: {product.grade_or_intended_use}")
    for field, label in (
        ("epa_dha_min_pct", "EPA/DHA minimum"),
        ("ffa_max_pct", "FFA maximum"),
        ("volatile_moisture_max_pct", "volatile moisture maximum"),
        ("insoluble_impurities_max_pct", "insoluble impurities maximum"),
    ):
        value = getattr(product, field)
        if value is not None:
            terms.append(f"{label}: {value}%")
    terms.extend(product.other_requirements)
    return tuple(terms)


def build_tia_research_desk_plan(
    request: TradeRequest,
    *,
    product_key: str,
    now: str,
    explicit_constraints: tuple[ExplicitCountryConstraint, ...] = (),
    country_market_evidence: tuple[CountryMarketEvidenceBundle, ...] = (),
    exploratory_signals: tuple[CountryMarketSignal, ...] = (),
    localized_terms: tuple[LocalizedQueryTerms, ...],
    commodity_categories: tuple[str, ...],
    source_categories: tuple[str, ...] = DEFAULT_SOURCE_CATEGORIES,
    localized_country_names: tuple[CountryLocalizedName, ...] = (),
    catalogue_profiles: tuple[ResearchSourceCatalogueProfile, ...] = (),
    catalogue_sources: tuple[ResearchSource, ...] = (),
    input_issues: tuple[TIAResearchDeskInputIssue, ...] = (),
    reference_snapshot_id: str | None = None,
    reference_snapshot_version: int | None = None,
    max_candidates_per_role: int = 8,
    max_total_selected: int = 30,
    max_queries: int = 100,
    max_source_targets: int = 500,
) -> TIAResearchDeskPlan:
    """Build map → D03 catalogue coverage → localized query handoff for one request.

    `explicit_constraints` must represent user-provided country/role intent.
    `country_market_evidence` must contain exact TIA D03 read-DTO bundles; verified
    signals are projected here, never accepted as caller-asserted booleans.
    `exploratory_signals` are restricted to AI_INFERRED/UNKNOWN and can never
    select a country role. Catalogue targets enrich coverage only; zero targets
    still yields search queries across the declared country/role/language cells.
    """
    if not isinstance(request, TradeRequest):
        raise TypeError("request must be a canonical TIA TradeRequest")
    if request.status != TradeRequestStatus.IN_DISCOVERY:
        raise ValueError("research-desk planning requires a request in IN_DISCOVERY status")
    if not isinstance(product_key, str) or not product_key.strip():
        raise ValueError("an exact product identity key is required")
    for name, value in (
        ("explicit_constraints", explicit_constraints),
        ("country_market_evidence", country_market_evidence),
        ("exploratory_signals", exploratory_signals),
        ("localized_terms", localized_terms),
        ("commodity_categories", commodity_categories),
        ("source_categories", source_categories),
        ("localized_country_names", localized_country_names),
        ("catalogue_profiles", catalogue_profiles),
        ("catalogue_sources", catalogue_sources),
        ("input_issues", input_issues),
    ):
        if not isinstance(value, tuple):
            raise ValueError(f"{name} must be an immutable tuple")
    if any(not isinstance(item, ExplicitCountryConstraint) for item in explicit_constraints):
        raise ValueError("explicit_constraints must contain ExplicitCountryConstraint entries")
    if any(not isinstance(item, CountryMarketEvidenceBundle) for item in country_market_evidence):
        raise ValueError("country_market_evidence must contain exact D03 evidence bundles")
    if any(not isinstance(item, CountryMarketSignal) for item in exploratory_signals):
        raise ValueError("exploratory_signals must contain CountryMarketSignal entries")
    if any(item.evidence_state not in {"AI_INFERRED", "UNKNOWN"} for item in exploratory_signals):
        raise ValueError("unverified exploratory signals cannot claim SOURCE_VERIFIED or SUPPLIER_CONFIRMED")
    if any(item.product_key != product_key for item in exploratory_signals):
        raise ValueError("exploratory signal product identity does not match the current request")
    if not isinstance(localized_terms, tuple) or not localized_terms or any(
        not isinstance(item, LocalizedQueryTerms) for item in localized_terms
    ):
        raise ValueError("explicit localized query terms are required")
    if not isinstance(commodity_categories, tuple) or not commodity_categories:
        raise ValueError("trusted product commodity categories are required")
    if not isinstance(source_categories, tuple) or not source_categories:
        raise ValueError("source categories are required")
    if any(not isinstance(item, TIAResearchDeskInputIssue) for item in input_issues):
        raise ValueError("input_issues must contain TIAResearchDeskInputIssue entries")
    if (reference_snapshot_id is None) != (reference_snapshot_version is None):
        raise ValueError("reference snapshot ID and version must be supplied together")
    if reference_snapshot_id is not None:
        if not isinstance(reference_snapshot_id, str) or not reference_snapshot_id.strip():
            raise ValueError("reference_snapshot_id must be non-empty text")
        if (isinstance(reference_snapshot_version, bool)
                or not isinstance(reference_snapshot_version, int)
                or reference_snapshot_version < 1):
            raise ValueError("reference_snapshot_version must be a positive integer")
    if any(not isinstance(item, ResearchSourceCatalogueProfile) for item in catalogue_profiles):
        raise ValueError("catalogue_profiles must contain D03 ResearchSourceCatalogueProfile entries")
    if any(not isinstance(item, ResearchSource) for item in catalogue_sources):
        raise ValueError("catalogue_sources must contain canonical D03 ResearchSource entries")

    projected_signals: list[CountryMarketSignal] = list(exploratory_signals)
    for bundle in country_market_evidence:
        if bundle.claim.product_key != product_key:
            raise ValueError("D03 country claim product identity does not match the current request")
        if (
            bundle.source.scope != request.scope
            or bundle.evidence.scope != request.scope
            or bundle.finding.scope != request.scope
        ):
            raise ValueError("D03 country evidence is outside the exact TradeRequest Foundation scope")
        projected_signals.append(project_country_market_claim(
            bundle.claim,
            source=bundle.source,
            evidence=bundle.evidence,
            finding=bundle.finding,
            now=now,
        ))

    country_map = build_adaptive_country_research_map(AdaptiveCountryMapIntent(
        request_id=request.request_id,
        request_version=request.version,
        product_key=product_key,
        signals=tuple(projected_signals),
        explicit_constraints=explicit_constraints,
        max_candidates_per_role=max_candidates_per_role,
        max_total_selected=max_total_selected,
    ))
    roles = build_country_desk_roles(
        country_map, localized_names=localized_country_names,
    )
    specification_terms = _specification_terms(request)
    if not roles:
        return TIAResearchDeskPlan(
            request_id=request.request_id,
            request_version=request.version,
            product_key=product_key,
            adaptive_country_map=country_map,
            discovery_plan=None,
            query_handoff=None,
            disposition="NO_SELECTED_COUNTRY_ROLES",
            disposition_reason=(
                "No explicit or current D03-reviewed country role is selected. "
                "AI-inferred hypotheses remain exploratory; no search request was issued."
            ),
            specification_terms=specification_terms,
            input_issues=input_issues,
            reference_snapshot_id=reference_snapshot_id,
            reference_snapshot_version=reference_snapshot_version,
        )

    research_intent = CountryDeskResearchIntent(
        request_id=request.request_id,
        request_version=request.version,
        product_name=request.product.product_name,
        country_roles=roles,
        localized_terms=localized_terms,
        specification_terms=specification_terms,
        source_categories=source_categories,
        max_queries=max_queries,
    )
    discovery_intent = CountryIntelligenceDiscoveryIntent(
        request_id=request.request_id,
        request_version=request.version,
        product_key=product_key,
        scope=request.scope,
        commodity_categories=commodity_categories,
        source_categories=source_categories,
        languages=tuple(item.language for item in localized_terms),
        selected_country_roles=roles,
        max_source_targets=max_source_targets,
    )
    discovery_plan = build_country_intelligence_discovery_plan(
        discovery_intent,
        profiles=catalogue_profiles,
        sources=catalogue_sources,
        now=now,
    )
    handoff = build_country_intelligence_query_handoff(
        discovery_plan, research_intent=research_intent,
    )
    return TIAResearchDeskPlan(
        request_id=request.request_id,
        request_version=request.version,
        product_key=product_key,
        adaptive_country_map=country_map,
        discovery_plan=discovery_plan,
        query_handoff=handoff,
        disposition="READY",
        disposition_reason=(
            "Adaptive country roles and localized query cells are planned. "
            "Catalogue matches enrich source coverage but are not required for lead discovery."
        ),
        specification_terms=specification_terms,
        input_issues=input_issues,
        reference_snapshot_id=reference_snapshot_id,
        reference_snapshot_version=reference_snapshot_version,
    )


@dataclass(frozen=True, slots=True)
class TIAResearchDeskInputs:
    """Trusted adapter output used to build one exact request-bound desk plan."""

    product_key: str
    explicit_constraints: tuple[ExplicitCountryConstraint, ...]
    country_market_evidence: tuple[CountryMarketEvidenceBundle, ...]
    exploratory_signals: tuple[CountryMarketSignal, ...]
    localized_terms: tuple[LocalizedQueryTerms, ...]
    commodity_categories: tuple[str, ...]
    source_categories: tuple[str, ...]
    localized_country_names: tuple[CountryLocalizedName, ...]
    catalogue_profiles: tuple[ResearchSourceCatalogueProfile, ...]
    catalogue_sources: tuple[ResearchSource, ...]
    input_issues: tuple[TIAResearchDeskInputIssue, ...] = ()
    reference_snapshot_id: str | None = None
    reference_snapshot_version: int | None = None


class TIAResearchDeskInputsProvider(Protocol):
    """Trusted composite port for country identity, D03 evidence, taxonomy, localization and catalogue reads."""

    def load(
        self, request: TradeRequest, *, now: str,
        trusted_context: object, correlation_id: str,
    ) -> TIAResearchDeskInputs:
        """Return exact-scope inputs through authorized D03 reads; never retrieve target websites."""
        ...


class TIAResearchDeskService:
    """TIA-owned orchestration over trusted input ports and deterministic planners."""

    def __init__(self, inputs_provider: TIAResearchDeskInputsProvider) -> None:
        if not callable(getattr(inputs_provider, "load", None)):
            raise TypeError("a trusted TIA Research Desk inputs provider is required")
        self._inputs_provider = inputs_provider

    def plan(
        self, request: TradeRequest, *, now: str,
        trusted_context: object, correlation_id: str,
    ) -> TIAResearchDeskPlan:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a canonical TIA TradeRequest")
        try:
            inputs = self._inputs_provider.load(
                request, now=now, trusted_context=trusted_context,
                correlation_id=correlation_id,
            )
        except TIAResearchReferenceResolutionError as exc:
            exploratory = build_exploratory_country_desk_plan(
                exploratory_intent_from_trade_request(request),
            )
            issue = TIAResearchDeskInputIssue(
                code="TIA_REFERENCE_RESOLUTION_UNAVAILABLE",
                detail=(
                    "Canonical reference enrichment is unavailable; the original TradeRequest "
                    "is retained in an exploratory-only plan. " + str(exc)
                ),
            )
            return TIAResearchDeskPlan(
                request_id=request.request_id,
                request_version=request.version,
                product_key=None,
                adaptive_country_map=None,
                discovery_plan=None,
                query_handoff=None,
                disposition="EXPLORATORY_ONLY",
                disposition_reason=(
                    "Raw request wording was preserved, but canonical product/country/language "
                    "identity is unresolved. No external search handoff is created."
                ),
                specification_terms=exploratory_intent_from_trade_request(request).specification_terms,
                input_issues=(issue,),
                exploratory_plan=exploratory,
            )
        if not isinstance(inputs, TIAResearchDeskInputs):
            raise TypeError("trusted inputs provider must return TIAResearchDeskInputs")
        plan = build_tia_research_desk_plan(
            request,
            product_key=inputs.product_key,
            now=now,
            explicit_constraints=inputs.explicit_constraints,
            country_market_evidence=inputs.country_market_evidence,
            exploratory_signals=inputs.exploratory_signals,
            localized_terms=inputs.localized_terms,
            commodity_categories=inputs.commodity_categories,
            source_categories=inputs.source_categories,
            localized_country_names=inputs.localized_country_names,
            catalogue_profiles=inputs.catalogue_profiles,
            catalogue_sources=inputs.catalogue_sources,
            input_issues=inputs.input_issues,
            reference_snapshot_id=inputs.reference_snapshot_id,
            reference_snapshot_version=inputs.reference_snapshot_version,
        )
        exploratory_terms = tuple(
            ExploratoryLocalizedTerms(
                language=item.language,
                product_terms=item.product_terms,
                supplier_terms=item.supplier_terms,
                source_category_terms=item.source_category_terms,
                evidence_state="UNKNOWN",
                producer="TIA_REFERENCE_SNAPSHOT",
                source_refs=(inputs.reference_snapshot_id,) if inputs.reference_snapshot_id else (),
            )
            for item in inputs.localized_terms
        )
        exploratory = build_exploratory_country_desk_plan(
            exploratory_intent_from_trade_request(
                request,
                localized_terms=exploratory_terms,
                source_categories=inputs.source_categories,
            ),
        )
        return replace(plan, exploratory_plan=exploratory)
