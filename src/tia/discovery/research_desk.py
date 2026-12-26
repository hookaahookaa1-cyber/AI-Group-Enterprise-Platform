"""Compose an evidence-led, product-specific TIA research-desk plan.

This module is pure planning. It performs no network calls, does not invent
translations or country identities, and never treats catalogue metadata as a
retrieval grant. Verified country roles must be projected from exact reviewed
D03 source/evidence/finding records before entering the adaptive map.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from group_foundation.models import Scope

from group_operating_systems.research.models import ResearchSource
from tia.research_integration.contracts import (
    ResearchEvidenceReference, ResearchFindingReference, ResearchSourceMetadata,
    ResearchReadOutcome,
)
from group_operating_systems.research.source_catalogue import ResearchSourceCatalogueProfile
from tia.discovery.country_evidence import (
    COUNTRY_MARKET_ROLE_CLAIM_TYPE, CountryMarketEvidenceClaim,
    parse_country_market_role_finding, project_country_market_claim,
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


@dataclass(frozen=True, slots=True)
class CountryMarketEvidenceBundle:
    """Exact canonical D03 records needed to project one reviewed country claim."""

    claim: CountryMarketEvidenceClaim
    source: ResearchSourceMetadata
    evidence: ResearchEvidenceReference
    finding: ResearchFindingReference

    def __post_init__(self) -> None:
        if not isinstance(self.claim, CountryMarketEvidenceClaim):
            raise TypeError("claim must be a CountryMarketEvidenceClaim")
        if not isinstance(self.source, ResearchSourceMetadata):
            raise TypeError("source must be a TIA D03 ResearchSourceMetadata reference")
        if not isinstance(self.evidence, ResearchEvidenceReference):
            raise TypeError("evidence must be a TIA D03 ResearchEvidenceReference")
        if not isinstance(self.finding, ResearchFindingReference):
            raise TypeError("finding must be a TIA D03 ResearchFindingReference")
        if parse_country_market_role_finding(self.finding) != self.claim:
            raise ValueError("country evidence bundle claim differs from its exact D03 finding payload")


@dataclass(frozen=True, slots=True)
class D03CountryMarketEvidenceReadResult:
    status: str
    bundles: tuple[CountryMarketEvidenceBundle, ...]
    reason: str | None = None
    project_id: str | None = None
    project_version: int | None = None
    unresolved_finding_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.status not in {"COMPLETE", "PARTIAL", "NO_PROJECT_LINK", "UNAVAILABLE"}:
            raise ValueError("unsupported D03 country evidence read status")
        if not isinstance(self.bundles, tuple) or any(
            not isinstance(item, CountryMarketEvidenceBundle) for item in self.bundles
        ):
            raise ValueError("D03 country evidence bundles must be an immutable tuple")
        if self.status in {"COMPLETE", "PARTIAL"} and (not self.project_id or not self.project_version):
            raise ValueError("complete D03 evidence reads require exact project identity/version")
        if self.status == "NO_PROJECT_LINK" and self.bundles:
            raise ValueError("no-link D03 evidence result cannot contain bundles")
        if not isinstance(self.unresolved_finding_ids, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.unresolved_finding_ids
        ):
            raise ValueError("unresolved D03 finding IDs must be an immutable tuple of identifiers")
        if self.status == "PARTIAL" and not self.unresolved_finding_ids:
            raise ValueError("partial D03 evidence reads require unresolved finding IDs")


class D03CountryMarketEvidenceReadError(RuntimeError):
    """D03 read was denied, incomplete, stale or not bound to the exact TIA project link."""


class D03CountryMarketEvidenceReader:
    """Read exact TIA-linked D03 findings/evidence/source metadata through the read port."""

    PURPOSE = "TIA adaptive country-market evidence projection"

    def __init__(self, d03_read_port, project_link_repository) -> None:
        if not callable(getattr(d03_read_port, "read_active_project", None)):
            raise TypeError("D03 read port must expose read_active_project")
        if not callable(getattr(d03_read_port, "list_project_findings", None)):
            raise TypeError("D03 read port must expose list_project_findings")
        if not callable(getattr(d03_read_port, "list_project_evidence", None)):
            raise TypeError("D03 read port must expose list_project_evidence")
        if not callable(getattr(d03_read_port, "list_approved_sources", None)):
            raise TypeError("D03 read port must expose list_approved_sources")
        if not callable(getattr(project_link_repository, "get_for_request", None)):
            raise TypeError("TIA project-link repository must expose get_for_request")
        self._d03 = d03_read_port
        self._links = project_link_repository

    @staticmethod
    def _collect_pages(loader, *, scope: Scope, collection: str):
        items = []
        cursor = None
        snapshot_ref = None
        query_fingerprint = None
        ordering = None
        seen_cursors = set()
        for _ in range(100):
            page = loader(cursor)
            if page.scope != scope:
                raise D03CountryMarketEvidenceReadError(
                    f"D03 {collection} page escaped the exact Foundation scope"
                )
            if page.outcome not in {ResearchReadOutcome.COMPLETE, ResearchReadOutcome.INCOMPLETE}:
                raise D03CountryMarketEvidenceReadError(
                    f"D03 {collection} read did not complete: {page.outcome.value}"
                )
            if not page.snapshot_ref:
                raise D03CountryMarketEvidenceReadError(
                    f"D03 {collection} page has no pinned snapshot reference"
                )
            if snapshot_ref is None:
                snapshot_ref = page.snapshot_ref
                query_fingerprint = page.query_fingerprint
                ordering = page.ordering
            elif (
                page.snapshot_ref != snapshot_ref
                or page.query_fingerprint != query_fingerprint
                or page.ordering != ordering
            ):
                raise D03CountryMarketEvidenceReadError(
                    f"D03 {collection} pagination changed snapshot, query or ordering"
                )
            items.extend(page.items)
            if page.outcome == ResearchReadOutcome.COMPLETE:
                if page.next_cursor is not None:
                    raise D03CountryMarketEvidenceReadError(
                        f"D03 {collection} final page unexpectedly has a cursor"
                    )
                return tuple(items)
            if not page.next_cursor or page.next_cursor in seen_cursors:
                raise D03CountryMarketEvidenceReadError(
                    f"D03 {collection} pagination cursor is missing or repeated"
                )
            seen_cursors.add(page.next_cursor)
            cursor = page.next_cursor
        raise D03CountryMarketEvidenceReadError(
            f"D03 {collection} exceeded the bounded page count"
        )

    def read_for_request_result(
        self, trusted_context, request: TradeRequest, *,
        correlation_id: str,
    ) -> D03CountryMarketEvidenceReadResult:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a canonical TIA TradeRequest")
        link = self._links.get_for_request(
            request_id=request.request_id,
            request_version=request.version,
            scope=request.scope,
        )
        if link is None:
            return D03CountryMarketEvidenceReadResult(
                status="NO_PROJECT_LINK", bundles=(),
                reason="No exact D03 project link exists for this TradeRequest version.",
            )
        try:
            joined = self.read_for_request(
                trusted_context, request, correlation_id=correlation_id,
                _allow_partial=True,
            )
        except D03CountryMarketEvidenceReadError as exc:
            return D03CountryMarketEvidenceReadResult(
                status="UNAVAILABLE", bundles=(), reason=str(exc),
                project_id=link.project_id, project_version=link.project_version,
            )
        if joined.unresolved_finding_ids:
            return D03CountryMarketEvidenceReadResult(
                status="PARTIAL", bundles=joined.bundles,
                reason=(
                    f"{len(joined.unresolved_finding_ids)} reviewed country finding(s) "
                    "could not be joined to exact D03 source/evidence versions."
                ),
                project_id=link.project_id, project_version=link.project_version,
                unresolved_finding_ids=joined.unresolved_finding_ids,
            )
        return D03CountryMarketEvidenceReadResult(
            status="COMPLETE", bundles=joined.bundles,
            project_id=link.project_id, project_version=link.project_version,
        )

    def read_for_request(
        self, trusted_context, request: TradeRequest, *,
        correlation_id: str, _allow_partial: bool = False,
    ) -> tuple[CountryMarketEvidenceBundle, ...] | CountryMarketEvidenceJoinResult:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a canonical TIA TradeRequest")
        link = self._links.get_for_request(
            request_id=request.request_id,
            request_version=request.version,
            scope=request.scope,
        )
        if link is None:
            return ()
        if (
            link.request_id != request.request_id
            or link.request_version != request.version
            or link.scope != request.scope
        ):
            raise D03CountryMarketEvidenceReadError(
                "TIA D03 project link does not match the exact TradeRequest version/scope"
            )
        project_page = self._d03.read_active_project(
            trusted_context, project_id=link.project_id, scope=request.scope,
            purpose=self.PURPOSE, correlation_id=correlation_id,
        )
        if (
            project_page.outcome != ResearchReadOutcome.COMPLETE
            or len(project_page.items) != 1
        ):
            raise D03CountryMarketEvidenceReadError(
                "Exact linked D03 project is not readable as one active project"
            )
        project = project_page.items[0]
        if (
            project.project_id != link.project_id
            or project.project_version != link.project_version
            or project.scope != request.scope
            or project.status != "active"
        ):
            raise D03CountryMarketEvidenceReadError(
                "D03 active project identity/version/status differs from the TIA project link"
            )

        findings = self._collect_pages(
            lambda cursor: self._d03.list_project_findings(
                trusted_context, project_id=link.project_id, scope=request.scope,
                purpose=self.PURPOSE, correlation_id=correlation_id,
                cursor=cursor, page_size=100,
            ),
            scope=request.scope, collection="reviewed findings",
        )
        evidence = self._collect_pages(
            lambda cursor: self._d03.list_project_evidence(
                trusted_context, project_id=link.project_id, scope=request.scope,
                purpose=self.PURPOSE, correlation_id=correlation_id,
                cursor=cursor, page_size=100,
            ),
            scope=request.scope, collection="evidence",
        )
        sources = self._collect_pages(
            lambda cursor: self._d03.list_approved_sources(
                trusted_context, scope=request.scope, purpose=self.PURPOSE,
                correlation_id=correlation_id, cursor=cursor, page_size=100,
            ),
            scope=request.scope, collection="approved sources",
        )
        try:
            joined = join_country_market_evidence_from_d03(
                findings, sources=sources, evidence=evidence,
            )
        except (TypeError, ValueError) as exc:
            raise D03CountryMarketEvidenceReadError(
                "D03 country evidence collection failed exact identity/integrity validation"
            ) from exc
        if _allow_partial:
            return joined
        if joined.unresolved_finding_ids:
            raise D03CountryMarketEvidenceReadError(
                "D03 reviewed country findings contain unresolved exact source/evidence references"
            )
        return joined.bundles


@dataclass(frozen=True, slots=True)
class CountryMarketEvidenceJoinResult:
    bundles: tuple[CountryMarketEvidenceBundle, ...]
    unresolved_finding_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.bundles, tuple) or not isinstance(self.unresolved_finding_ids, tuple):
            raise ValueError("country evidence join results must be immutable tuples")
        if any(not isinstance(item, CountryMarketEvidenceBundle) for item in self.bundles):
            raise ValueError("country evidence join bundles have an invalid type")
        if any(not isinstance(item, str) or not item.strip() for item in self.unresolved_finding_ids):
            raise ValueError("unresolved finding IDs must be non-empty identifiers")


def join_country_market_evidence_from_d03(
    findings: tuple[ResearchFindingReference, ...],
    *,
    sources: tuple[ResearchSourceMetadata, ...],
    evidence: tuple[ResearchEvidenceReference, ...],
) -> CountryMarketEvidenceJoinResult:
    """Preserve valid reviewed country claims while isolating malformed/missing ones."""
    if not all(isinstance(items, tuple) for items in (findings, sources, evidence)):
        raise ValueError("D03 finding, source and evidence collections must be immutable tuples")
    source_index = {}
    for source in sources:
        if not isinstance(source, ResearchSourceMetadata):
            raise TypeError("sources must contain TIA D03 source metadata references")
        key = (source.source_id, source.source_version)
        if key in source_index:
            raise ValueError("D03 source collection contains duplicate exact source versions")
        source_index[key] = source
    evidence_index = {}
    for item in evidence:
        if not isinstance(item, ResearchEvidenceReference):
            raise TypeError("evidence must contain TIA D03 evidence references")
        key = (item.evidence_id, item.version)
        if key in evidence_index:
            raise ValueError("D03 evidence collection contains duplicate exact evidence versions")
        evidence_index[key] = item

    bundles = []
    unresolved = []
    seen_findings = set()
    for finding in findings:
        if not isinstance(finding, ResearchFindingReference):
            raise TypeError("findings must contain TIA D03 finding references")
        if finding.claim_type != COUNTRY_MARKET_ROLE_CLAIM_TYPE:
            continue
        if finding.finding_id in seen_findings:
            raise ValueError("D03 findings collection contains duplicate finding IDs")
        seen_findings.add(finding.finding_id)
        try:
            claim = parse_country_market_role_finding(finding)
            source = source_index.get((claim.source_id, claim.source_version))
            item = evidence_index.get((claim.evidence_id, claim.evidence_version))
            if source is None or item is None:
                raise ValueError("reviewed country claim references a missing exact D03 source/evidence version")
            bundles.append(CountryMarketEvidenceBundle(
                claim=claim, source=source, evidence=item, finding=finding,
            ))
        except (TypeError, ValueError):
            unresolved.append(finding.finding_id)
    return CountryMarketEvidenceJoinResult(
        bundles=tuple(bundles), unresolved_finding_ids=tuple(unresolved),
    )


def country_market_evidence_bundles_from_d03(
    findings: tuple[ResearchFindingReference, ...],
    *,
    sources: tuple[ResearchSourceMetadata, ...],
    evidence: tuple[ResearchEvidenceReference, ...],
) -> tuple[CountryMarketEvidenceBundle, ...]:
    """Strict join helper for callers that require every reviewed claim to resolve."""
    result = join_country_market_evidence_from_d03(
        findings, sources=sources, evidence=evidence,
    )
    if result.unresolved_finding_ids:
        raise ValueError(
            "reviewed country claims have unresolved exact D03 source/evidence references: "
            + ", ".join(result.unresolved_finding_ids)
        )
    return result.bundles


@dataclass(frozen=True, slots=True)
class TIAResearchDeskPlan:
    """Inspectable planning result; a missing handoff is an explicit no-run state."""

    request_id: str
    request_version: int
    product_key: str
    adaptive_country_map: AdaptiveCountryResearchMap
    discovery_plan: CountryIntelligenceDiscoveryPlan | None
    query_handoff: CountryIntelligenceQueryHandoff | None
    disposition: str
    disposition_reason: str
    specification_terms: tuple[str, ...]
    country_evidence_read_status: str
    country_evidence_read_reason: str | None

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
    max_candidates_per_role: int = 8,
    max_total_selected: int = 30,
    max_queries: int = 100,
    max_source_targets: int = 500,
    country_evidence_read_status: str = "NOT_CONFIGURED",
    country_evidence_read_reason: str | None = None,
) -> TIAResearchDeskPlan:
    """Build map → D03 catalogue coverage → localized query handoff for one request.

    `explicit_constraints` must represent user-provided country/role intent.
    `country_market_evidence` must contain exact TIA DTO references returned by the D03
    read adapter; verified signals are projected here, never caller-asserted booleans.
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
    if country_evidence_read_status not in {
        "COMPLETE", "PARTIAL", "NO_PROJECT_LINK", "UNAVAILABLE", "NOT_CONFIGURED",
    }:
        raise ValueError("unsupported D03 country evidence read status")
    if country_evidence_read_reason is not None and (
        not isinstance(country_evidence_read_reason, str) or not country_evidence_read_reason.strip()
    ):
        raise ValueError("country evidence read reason must be a non-empty string when present")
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
            country_evidence_read_status=country_evidence_read_status,
            country_evidence_read_reason=country_evidence_read_reason,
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
        country_evidence_read_status=country_evidence_read_status,
        country_evidence_read_reason=country_evidence_read_reason,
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
    country_evidence_read_status: str = "NOT_CONFIGURED"
    country_evidence_read_reason: str | None = None


class TIAResearchDeskInputsProvider(Protocol):
    """Trusted composite port for country identity, D03 evidence, taxonomy, localization and catalogue reads."""

    def load(self, request: TradeRequest, *, trusted_context, now: str, correlation_id: str) -> TIAResearchDeskInputs:
        """Return exact-scope canonical inputs; never retrieve target websites."""
        ...


class TIAResearchDeskService:
    """TIA-owned orchestration over trusted input ports and deterministic planners."""

    def __init__(self, inputs_provider: TIAResearchDeskInputsProvider) -> None:
        if not callable(getattr(inputs_provider, "load", None)):
            raise TypeError("a trusted TIA Research Desk inputs provider is required")
        self._inputs_provider = inputs_provider

    def plan(self, request: TradeRequest, *, trusted_context, now: str, correlation_id: str) -> TIAResearchDeskPlan:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a canonical TIA TradeRequest")
        inputs = self._inputs_provider.load(
            request, trusted_context=trusted_context, now=now,
            correlation_id=correlation_id,
        )
        if not isinstance(inputs, TIAResearchDeskInputs):
            raise TypeError("trusted inputs provider must return TIAResearchDeskInputs")
        return build_tia_research_desk_plan(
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
            country_evidence_read_status=inputs.country_evidence_read_status,
            country_evidence_read_reason=inputs.country_evidence_read_reason,
        )
