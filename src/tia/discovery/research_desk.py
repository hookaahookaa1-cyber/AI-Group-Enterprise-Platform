"""Compose an evidence-led, product-specific TIA research-desk plan.

This module is pure planning. It performs no network calls, does not invent
translations or country identities, and never treats catalogue metadata as a
retrieval grant. Verified country roles must be projected from exact reviewed
D03 source/evidence/finding records before entering the adaptive map.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from group_operating_systems.research.source_catalogue import ResearchSourceCatalogueProfile
from tia.discovery.country_evidence import (
    COUNTRY_MARKET_ROLE_CLAIM_TYPE, CountryMarketEvidenceClaim,
    parse_country_market_claim_payload, project_country_market_claim,
)
from tia.research_integration.contracts import (
    ResearchEvidenceReference, ResearchFindingReference, ResearchSourceReference,
    ResearchProjectReference, ResearchReadOutcome,
)
from tia.research_integration.link_models import ResearchProjectLink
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
class D03CountryMarketEvidenceReadResult:
    """Inspectable result of reading request-linked D03 country-market evidence."""

    status: str
    bundles: tuple[CountryMarketEvidenceBundle, ...] = ()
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
        if not isinstance(self.unresolved_finding_ids, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.unresolved_finding_ids
        ):
            raise ValueError("unresolved finding IDs must be immutable non-empty identifiers")
        if self.status in {"COMPLETE", "PARTIAL"} and (
            not self.project_id or not isinstance(self.project_version, int) or self.project_version < 1
        ):
            raise ValueError("complete/partial D03 evidence reads require exact project identity/version")
        if self.status == "NO_PROJECT_LINK" and (self.bundles or self.project_id):
            raise ValueError("no-link D03 evidence result cannot contain project evidence")


class D03CountryMarketEvidenceReadError(RuntimeError):
    """A linked D03 project could not be read under its exact scope/version."""


@dataclass(frozen=True, slots=True)
class _D03CollectionRead:
    items: tuple[object, ...]
    complete: bool
    reason: str | None = None


class D03CountryMarketEvidenceReader:
    """Read request-linked reviewed claims through the authorized D03 application port."""

    PURPOSE = "TIA adaptive country-market evidence projection"

    def __init__(self, d03_read_port, project_link_repository) -> None:
        for name in (
            "read_active_project", "list_project_findings",
            "list_project_evidence", "read_research_source",
        ):
            if not callable(getattr(d03_read_port, name, None)):
                raise TypeError(f"D03 read port must expose {name}")
        if not callable(getattr(project_link_repository, "get_for_request", None)):
            raise TypeError("TIA project-link repository must expose get_for_request")
        self._d03 = d03_read_port
        self._links = project_link_repository

    @staticmethod
    def _collect_pages(loader, *, scope, collection: str) -> _D03CollectionRead:
        items: list[object] = []
        cursor = None
        snapshot_ref = query_fingerprint = ordering = None
        seen_cursors = set()
        for _ in range(100):
            page = loader(cursor)
            if page.scope != scope:
                raise D03CountryMarketEvidenceReadError(
                    f"D03 {collection} page escaped the exact Foundation scope"
                )
            if page.outcome in {
                ResearchReadOutcome.DENIED,
                ResearchReadOutcome.NOT_FOUND,
                ResearchReadOutcome.UNKNOWN,
            }:
                return _D03CollectionRead(
                    tuple(items), False, f"D03 {collection} read was {page.outcome.value}",
                )
            if page.outcome not in {ResearchReadOutcome.COMPLETE, ResearchReadOutcome.INCOMPLETE}:
                return _D03CollectionRead(tuple(items), False, f"D03 {collection} outcome is unsupported")
            if not page.snapshot_ref or not page.ordering:
                raise D03CountryMarketEvidenceReadError(
                    f"D03 {collection} page lacks pinned snapshot or deterministic ordering"
                )
            if snapshot_ref is None:
                snapshot_ref, query_fingerprint, ordering = (
                    page.snapshot_ref, page.query_fingerprint, page.ordering,
                )
            elif (
                page.snapshot_ref != snapshot_ref
                or page.query_fingerprint != query_fingerprint
                or page.ordering != ordering
            ):
                raise D03CountryMarketEvidenceReadError(
                    f"D03 {collection} pagination changed snapshot, query fingerprint or ordering"
                )
            items.extend(page.items)
            if page.outcome == ResearchReadOutcome.COMPLETE:
                return _D03CollectionRead(tuple(items), True)
            if not page.next_cursor:
                return _D03CollectionRead(
                    tuple(items), False,
                    f"D03 {collection} reached an incomplete snapshot without a continuation cursor",
                )
            if page.next_cursor in seen_cursors:
                raise D03CountryMarketEvidenceReadError(
                    f"D03 {collection} pagination repeated a continuation cursor"
                )
            seen_cursors.add(page.next_cursor)
            cursor = page.next_cursor
        return _D03CollectionRead(
            tuple(items), False, f"D03 {collection} exceeded the bounded page count",
        )

    def read_for_request(
        self, trusted_context, request: TradeRequest, *,
        now: str, correlation_id: str,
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
                status="NO_PROJECT_LINK",
                reason="No exact D03 project link exists for this TradeRequest version.",
            )
        if (
            not isinstance(link, ResearchProjectLink)
            or link.request_id != request.request_id
            or link.request_version != request.version
            or link.scope != request.scope
        ):
            return D03CountryMarketEvidenceReadResult(
                status="UNAVAILABLE",
                reason="TIA D03 project link does not match the exact TradeRequest version/scope.",
                project_id=getattr(link, "project_id", None),
                project_version=getattr(link, "project_version", None),
            )
        project_page = self._d03.read_active_project(
            trusted_context, project_id=link.project_id, scope=request.scope,
            purpose=self.PURPOSE, correlation_id=correlation_id,
        )
        if (
            project_page.outcome != ResearchReadOutcome.COMPLETE
            or project_page.scope != request.scope
            or len(project_page.items) != 1
        ):
            return D03CountryMarketEvidenceReadResult(
                status="UNAVAILABLE",
                reason="Exact linked D03 project is not readable as one active project.",
                project_id=link.project_id, project_version=link.project_version,
            )
        project = project_page.items[0]
        if (
            not isinstance(project, ResearchProjectReference)
            or project.project_id != link.project_id
            or project.project_version != link.project_version
            or project.scope != request.scope
        ):
            return D03CountryMarketEvidenceReadResult(
                status="UNAVAILABLE",
                reason="D03 active project identity/version differs from the TIA project link.",
                project_id=link.project_id, project_version=link.project_version,
            )

        findings_read = self._collect_pages(
            lambda cursor: self._d03.list_project_findings(
                trusted_context, project_id=link.project_id, scope=request.scope,
                purpose=self.PURPOSE, correlation_id=correlation_id,
                cursor=cursor, page_size=100,
            ),
            scope=request.scope, collection="reviewed findings",
        )
        evidence_read = self._collect_pages(
            lambda cursor: self._d03.list_project_evidence(
                trusted_context, project_id=link.project_id, scope=request.scope,
                purpose=self.PURPOSE, correlation_id=correlation_id,
                cursor=cursor, page_size=100,
            ),
            scope=request.scope, collection="project evidence",
        )

        findings = tuple(
            item for item in findings_read.items
            if isinstance(item, ResearchFindingReference)
            and item.project_id == link.project_id
            and item.claim_type == COUNTRY_MARKET_ROLE_CLAIM_TYPE
        )
        evidence_by_id: dict[str, ResearchEvidenceReference] = {}
        duplicate_evidence_ids: set[str] = set()
        for item in evidence_read.items:
            if not isinstance(item, ResearchEvidenceReference) or item.project_id != link.project_id:
                continue
            if item.evidence_id in evidence_by_id:
                duplicate_evidence_ids.add(item.evidence_id)
            evidence_by_id[item.evidence_id] = item

        source_cache: dict[str, ResearchSourceReference | None] = {}
        bundles: list[CountryMarketEvidenceBundle] = []
        unresolved: list[str] = []
        for finding in findings:
            try:
                if len(finding.evidence_refs) != 1:
                    raise ValueError("country-market finding must cite exactly one D03 evidence record")
                evidence_id = finding.evidence_refs[0]
                if evidence_id in duplicate_evidence_ids:
                    raise ValueError("D03 evidence identity is ambiguous across returned versions")
                evidence = evidence_by_id.get(evidence_id)
                if evidence is None:
                    raise ValueError("exact D03 evidence reference is missing from the linked project")
                if evidence.scope != request.scope:
                    raise ValueError("D03 evidence is outside the exact TradeRequest scope")
                source = source_cache.get(evidence.source_id)
                if evidence.source_id not in source_cache:
                    source_page = self._d03.read_research_source(
                        trusted_context, source_id=evidence.source_id, scope=request.scope,
                        purpose=self.PURPOSE, correlation_id=correlation_id,
                    )
                    if (
                        source_page.outcome == ResearchReadOutcome.COMPLETE
                        and source_page.scope == request.scope
                        and len(source_page.items) == 1
                        and isinstance(source_page.items[0], ResearchSourceReference)
                    ):
                        source = source_page.items[0]
                    else:
                        source = None
                    source_cache[evidence.source_id] = source
                if source is None:
                    raise ValueError("exact D03 source identity is not readable")
                claim = parse_country_market_claim_payload(
                    finding, source=source, evidence=evidence,
                )
                project_country_market_claim(
                    claim, source=source, evidence=evidence, finding=finding, now=now,
                )
                bundles.append(CountryMarketEvidenceBundle(
                    claim=claim, source=source, evidence=evidence, finding=finding,
                ))
            except (TypeError, ValueError):
                unresolved.append(finding.finding_id)

        collection_reasons = tuple(
            reason for reason in (findings_read.reason, evidence_read.reason) if reason
        )
        partial = bool(unresolved or not findings_read.complete or not evidence_read.complete)
        reason_parts = []
        if unresolved:
            reason_parts.append(f"{len(unresolved)} reviewed country finding(s) could not be verified/joined")
        reason_parts.extend(collection_reasons)
        return D03CountryMarketEvidenceReadResult(
            status="PARTIAL" if partial else "COMPLETE",
            bundles=tuple(bundles),
            reason="; ".join(reason_parts) if reason_parts else None,
            project_id=link.project_id,
            project_version=link.project_version,
            unresolved_finding_ids=tuple(unresolved),
        )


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
    input_issues: tuple[TIAResearchDeskInputIssue, ...] = ()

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
        inputs = self._inputs_provider.load(
            request, now=now, trusted_context=trusted_context,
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
            input_issues=inputs.input_issues,
        )
