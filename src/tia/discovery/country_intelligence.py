"""Plan TIA country/source discovery from governed D03 catalogue metadata.

Catalogue matches are research-planning hints only. They do not prove a
country/product role, qualify a supplier, or authorize source retrieval.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable
from datetime import datetime, timezone
import hashlib
import json

from group_foundation.models import Scope
from group_operating_systems.research.models import ResearchSource, ResearchStatus
from tia.discovery.query_planner import (
    CountryDeskQueryPlan, CountryDeskResearchIntent, CountryRole,
    LocalizedQueryTerms, build_country_desk_query_plan,
)


DISCOVERY_PLAN_VERSION = "tia-country-intelligence-discovery-v1"


@runtime_checkable
class ResearchSourceCatalogueProfilePort(Protocol):
    """D03-owned reviewed catalogue metadata consumed through a typed port."""

    source_id: str
    source_version: int
    scope: Scope
    canonical_domain: str
    jurisdictions: tuple[str, ...]
    languages: tuple[str, ...]
    commodity_categories: tuple[str, ...]
    source_categories: tuple[str, ...]
    profile_version: int
    review_due_at: str

    def validate_source_binding(self, source: ResearchSource) -> None: ...

    def matches(
        self, *, jurisdiction: str, language: str,
        commodity_category: str, source_category: str,
    ) -> bool: ...


def _text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{field} must be non-empty trimmed text")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"{field} contains control characters")
    return value


def _utc(value: str, field: str) -> datetime:
    _text(value, field)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field} must be an ISO-8601 UTC timestamp")
    return parsed


@dataclass(frozen=True, slots=True)
class CountryIntelligenceDiscoveryIntent:
    request_id: str
    request_version: int
    product_key: str
    scope: Scope
    commodity_categories: tuple[str, ...]
    source_categories: tuple[str, ...]
    languages: tuple[str, ...]
    selected_country_roles: tuple[CountryRole, ...]
    max_source_targets: int = 500
    max_unmapped_country_leads: int = 200
    country_language_selections: tuple[CountryLanguageSelection, ...] = ()

    def __post_init__(self) -> None:
        for field in ("request_id", "product_key"):
            _text(getattr(self, field), field)
        if isinstance(self.request_version, bool) or not isinstance(self.request_version, int) or self.request_version < 1:
            raise ValueError("request_version must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        for field in ("commodity_categories", "source_categories", "languages"):
            values = getattr(self, field)
            if not isinstance(values, tuple) or not values or len(values) > 30:
                raise ValueError(f"{field} must be a non-empty bounded tuple")
            for value in values:
                _text(value, f"{field} entry")
            if len(values) != len(set(values)):
                raise ValueError(f"{field} entries must be unique")
        if not isinstance(self.selected_country_roles, tuple) or not self.selected_country_roles:
            raise ValueError("selected_country_roles must be a non-empty tuple")
        if any(not isinstance(item, CountryRole) for item in self.selected_country_roles):
            raise ValueError("selected_country_roles must contain CountryRole entries")
        keys = [(item.country_code, item.role) for item in self.selected_country_roles]
        if len(keys) != len(set(keys)):
            raise ValueError("selected country-role entries must be unique")
        if not isinstance(self.country_language_selections, tuple) or any(
            not isinstance(item, CountryLanguageSelection) for item in self.country_language_selections
        ):
            raise ValueError("country_language_selections must be an immutable tuple of typed entries")
        language_keys = [(item.country_code, item.language) for item in self.country_language_selections]
        if len(language_keys) != len(set(language_keys)):
            raise ValueError("country language selections must be unique")
        if self.country_language_selections:
            selected_codes = {item.country_code for item in self.selected_country_roles}
            available_languages = set(self.languages)
            if any(
                item.country_code not in selected_codes or item.language not in available_languages
                for item in self.country_language_selections
            ):
                raise ValueError("country language selections must reference selected country roles and languages")
            if selected_codes != {item.country_code for item in self.country_language_selections}:
                raise ValueError("every selected country must have at least one explicit language selection")
        for field, upper in (("max_source_targets", 2000), ("max_unmapped_country_leads", 1000)):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= upper:
                raise ValueError(f"{field} must be between 1 and {upper}")


@dataclass(frozen=True, slots=True)
class CountrySourceDiscoveryTarget:
    country_code: str
    country_name: str
    country_role: str
    language: str
    commodity_category: str
    source_category: str
    source_id: str
    source_version: int
    profile_version: int
    canonical_domain: str


@dataclass(frozen=True, slots=True)
class CountrySourceCoverageCell:
    country_code: str
    country_role: str
    language: str
    commodity_category: str
    source_category: str
    disposition: str
    matched_target_count: int


@dataclass(frozen=True, slots=True)
class UnmappedCountrySourceLead:
    country_code: str
    source_category: str
    languages: tuple[str, ...]
    commodity_categories: tuple[str, ...]
    source_ids: tuple[str, ...]
    disposition: str = "exploratory_country_lead"


@dataclass(frozen=True, slots=True)
class CountryIntelligenceDiscoveryPlan:
    plan_version: str
    request_id: str
    request_version: int
    product_key: str
    targets: tuple[CountrySourceDiscoveryTarget, ...]
    coverage: tuple[CountrySourceCoverageCell, ...]
    unmapped_country_leads: tuple[UnmappedCountrySourceLead, ...]
    coverage_denominator: int
    covered_cells: int
    uncovered_cells: int
    content_digest: str


def build_country_intelligence_discovery_plan(
    intent: CountryIntelligenceDiscoveryIntent,
    *,
    profiles: tuple[ResearchSourceCatalogueProfilePort, ...],
    sources: tuple[ResearchSource, ...],
    now: str,
) -> CountryIntelligenceDiscoveryPlan:
    """Match reviewed D03 catalogue metadata to the selected country frontier.

    Current source/profile bindings and exact Foundation scope are mandatory.
    Expired catalogue reviews and non-reviewed source records are excluded and
    remain visible as uncovered coverage; they never become retrieval grants.
    Jurisdictions outside the selected map are emitted only as exploratory
    country leads, with no inferred trade role.
    """
    if not isinstance(intent, CountryIntelligenceDiscoveryIntent):
        raise TypeError("intent must be a CountryIntelligenceDiscoveryIntent")
    if not isinstance(profiles, tuple) or len(profiles) > 2000:
        raise ValueError("profiles must be a tuple bounded to 2000 entries")
    if not isinstance(sources, tuple) or len(sources) > 2000:
        raise ValueError("sources must be a tuple bounded to 2000 entries")
    if any(not isinstance(item, ResearchSourceCatalogueProfilePort) for item in profiles):
        raise ValueError("profiles must contain ResearchSourceCatalogueProfilePort entries")
    if any(not isinstance(item, ResearchSource) for item in sources):
        raise ValueError("sources must contain ResearchSource entries")
    current = _utc(now, "now")
    source_by_id = {source.source_id: source for source in sources}
    if len(source_by_id) != len(sources):
        raise ValueError("source records must have unique source IDs")
    profile_keys = [(profile.source_id, profile.profile_version) for profile in profiles]
    if len(profile_keys) != len(set(profile_keys)):
        raise ValueError("catalogue profile versions must be unique")

    eligible: list[ResearchSourceCatalogueProfilePort] = []
    for profile in profiles:
        source = source_by_id.get(profile.source_id)
        if source is None:
            continue
        profile.validate_source_binding(source)
        if source.scope != intent.scope:
            raise ValueError("catalogue source is outside the exact request Foundation scope")
        if source.status not in {ResearchStatus.REVIEWED, ResearchStatus.APPROVED}:
            continue
        if _utc(profile.review_due_at, "review_due_at") <= current:
            continue
        eligible.append(profile)
    eligible.sort(key=lambda item: (item.source_id, item.source_version, item.profile_version))

    selected_codes = {item.country_code for item in intent.selected_country_roles}
    targets: list[CountrySourceDiscoveryTarget] = []
    cells: list[CountrySourceCoverageCell] = []
    languages_by_country = {
        country.country_code: (
            tuple(item.language for item in intent.country_language_selections if item.country_code == country.country_code)
            if intent.country_language_selections else intent.languages
        )
        for country in intent.selected_country_roles
    }
    for country in intent.selected_country_roles:
        for language in languages_by_country[country.country_code]:
            for commodity in intent.commodity_categories:
                for category in intent.source_categories:
                    matches = [
                        profile for profile in eligible
                        if profile.matches(
                            jurisdiction=country.country_code.lower(),
                            language=language.lower(),
                            commodity_category=commodity.lower(),
                            source_category=category.lower(),
                        )
                    ]
                    for profile in matches:
                        targets.append(CountrySourceDiscoveryTarget(
                            country_code=country.country_code,
                            country_name=country.country_name,
                            country_role=country.role,
                            language=language,
                            commodity_category=commodity,
                            source_category=category,
                            source_id=profile.source_id,
                            source_version=profile.source_version,
                            profile_version=profile.profile_version,
                            canonical_domain=profile.canonical_domain,
                        ))
                    cells.append(CountrySourceCoverageCell(
                        country_code=country.country_code,
                        country_role=country.role,
                        language=language,
                        commodity_category=commodity,
                        source_category=category,
                        disposition="catalogue_source_available" if matches else "no_eligible_catalogue_source",
                        matched_target_count=len(matches),
                    ))

    if len(targets) > intent.max_source_targets:
        raise ValueError("country source targets exceed max_source_targets; no silent truncation")

    lead_groups: dict[tuple[str, str], dict[str, set[str]]] = {}
    for profile in eligible:
        if not set(profile.languages).intersection(
            language.lower() for values in languages_by_country.values() for language in values
        ):
            continue
        if not set(profile.commodity_categories).intersection(value.lower() for value in intent.commodity_categories):
            continue
        for country_code in profile.jurisdictions:
            if country_code.upper() in selected_codes:
                continue
            for category in set(profile.source_categories).intersection(value.lower() for value in intent.source_categories):
                group = lead_groups.setdefault((country_code.upper(), category), {
                    "languages": set(), "commodities": set(), "sources": set(),
                })
                group["languages"].update(
                    set(profile.languages).intersection(
                        value.lower() for value in languages_by_country.get(country_code.upper(), ())
                    )
                )
                group["commodities"].update(set(profile.commodity_categories).intersection(value.lower() for value in intent.commodity_categories))
                group["sources"].add(profile.source_id)

    leads = tuple(
        UnmappedCountrySourceLead(
            country_code=code,
            source_category=category,
            languages=tuple(sorted(values["languages"])),
            commodity_categories=tuple(sorted(values["commodities"])),
            source_ids=tuple(sorted(values["sources"])),
        )
        for (code, category), values in sorted(lead_groups.items())
    )
    if len(leads) > intent.max_unmapped_country_leads:
        raise ValueError("unmapped country leads exceed max_unmapped_country_leads; no silent truncation")

    canonical = {
        "version": DISCOVERY_PLAN_VERSION,
        "request_id": intent.request_id,
        "request_version": intent.request_version,
        "product_key": intent.product_key,
        "scope": {
            "group_id": intent.scope.group_id,
            "company_id": intent.scope.company_id,
            "business_id": intent.scope.business_id,
        },
        "targets": [
            [x.country_code, x.country_role, x.language, x.commodity_category,
             x.source_category, x.source_id, x.source_version, x.profile_version]
            for x in targets
        ],
        "coverage": [
            [x.country_code, x.country_role, x.language, x.commodity_category,
             x.source_category, x.disposition, x.matched_target_count]
            for x in cells
        ],
        "unmapped_country_leads": [
            [x.country_code, x.source_category, x.languages, x.commodity_categories, x.source_ids]
            for x in leads
        ],
    }
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    covered = sum(cell.disposition == "catalogue_source_available" for cell in cells)
    return CountryIntelligenceDiscoveryPlan(
        plan_version=DISCOVERY_PLAN_VERSION,
        request_id=intent.request_id,
        request_version=intent.request_version,
        product_key=intent.product_key,
        targets=tuple(targets),
        coverage=tuple(cells),
        unmapped_country_leads=leads,
        coverage_denominator=len(cells),
        covered_cells=covered,
        uncovered_cells=len(cells) - covered,
        content_digest=f"{DISCOVERY_PLAN_VERSION}:sha256:{digest}",
    )


@dataclass(frozen=True, slots=True)
class CountryIntelligenceQueryHandoff:
    """Provider-neutral discovery handoff independent of target-site catalogue coverage."""

    discovery_plan_digest: str
    query_plan: CountryDeskQueryPlan
    source_target_count: int
    unique_query_cell_count: int
    catalogue_covered_query_cell_count: int


def build_country_intelligence_query_handoff(
    discovery_plan: CountryIntelligenceDiscoveryPlan,
    *,
    research_intent: CountryDeskResearchIntent,
) -> CountryIntelligenceQueryHandoff:
    """Build search queries for the selected research frontier, not just known sources.

    D03 catalogue matches enrich source-level planning; they are not a
    prerequisite for search-provider discovery. Every query cell must still
    belong to the request's declared country/role/language/category coverage.
    Missing localized category terms remain explicit rather than being
    silently translated or fabricated.
    """
    if not isinstance(discovery_plan, CountryIntelligenceDiscoveryPlan):
        raise TypeError("discovery_plan must be a CountryIntelligenceDiscoveryPlan")
    if not isinstance(research_intent, CountryDeskResearchIntent):
        raise TypeError("research_intent must be a CountryDeskResearchIntent")
    if (
        discovery_plan.request_id != research_intent.request_id
        or discovery_plan.request_version != research_intent.request_version
    ):
        raise ValueError("country discovery and query intent request bindings do not match")

    declared_cells = {
        (cell.country_code, cell.country_role, cell.language, cell.source_category)
        for cell in discovery_plan.coverage
    }
    if not declared_cells:
        raise ValueError("country discovery plan has no declared coverage cells")
    for role in research_intent.country_roles:
        if not any(code == role.country_code and role_name == role.role
                   for code, role_name, _language, _category in declared_cells):
            raise ValueError("query intent contains a country-role outside the discovery frontier")

    # This is the deliberate separation: plan queries across the explicit
    # research frontier even when no D03 target source is currently catalogued.
    base_plan = build_country_desk_query_plan(research_intent)
    query_cells = {
        (query.country_code, query.country_role, query.language, query.source_category)
        for query in base_plan.queries
    }
    if not query_cells.issubset(declared_cells):
        raise ValueError("query plan contains a cell outside declared discovery coverage")

    catalogue_cells = {
        (target.country_code, target.country_role, target.language, target.source_category)
        for target in discovery_plan.targets
    }
    canonical = {
        "discovery_plan_digest": discovery_plan.content_digest,
        "request_id": research_intent.request_id,
        "request_version": research_intent.request_version,
        "query_plan_digest": base_plan.content_digest,
        "query_ids": [query.query_id for query in base_plan.queries],
    }
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    query_plan = CountryDeskQueryPlan(
        plan_version="tia-country-intelligence-query-handoff-v2",
        request_id=research_intent.request_id,
        request_version=research_intent.request_version,
        queries=base_plan.queries,
        content_digest=f"tia-country-intelligence-query-handoff-v2:sha256:{digest}",
    )
    return CountryIntelligenceQueryHandoff(
        discovery_plan_digest=discovery_plan.content_digest,
        query_plan=query_plan,
        source_target_count=len(discovery_plan.targets),
        unique_query_cell_count=len(query_cells),
        catalogue_covered_query_cell_count=len(query_cells.intersection(catalogue_cells)),
    )
