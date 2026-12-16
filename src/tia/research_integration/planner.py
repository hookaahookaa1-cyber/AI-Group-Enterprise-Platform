"""Deterministic, non-persistent TIA research coverage planning.

This builder derives query requirements only from explicit TradeRequest fields.
It does not select sources, interpret coverage metadata, infer legal jurisdiction,
or execute external research.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from group_foundation.models import Scope
from tia.requests.models import TradeRequest
from .contracts import SourceCoverageQuery


class ResearchGeographyRole(StrEnum):
    TARGET_MARKET = "target_market"
    SUPPLIER = "supplier"
    ORIGIN = "origin"
    BUYER = "buyer"
    DESTINATION = "destination"
    TRANSIT = "transit"


class ResearchCoverageState(StrEnum):
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ResearchCoverageRequirement:
    """One exact country/product selector, retaining its commercial geography role."""

    geography_role: ResearchGeographyRole
    country: str
    query: SourceCoverageQuery
    coverage_state: ResearchCoverageState = ResearchCoverageState.UNKNOWN
    source_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.geography_role, ResearchGeographyRole):
            raise ValueError("geography_role must be a ResearchGeographyRole")
        if not isinstance(self.country, str) or not self.country.strip():
            raise ValueError("country must be non-empty text")
        if not isinstance(self.query, SourceCoverageQuery):
            raise ValueError("a D03 SourceCoverageQuery is required")
        if self.query.countries != (self.country,):
            raise ValueError("query must preserve the exact single country selector")
        if len(self.query.products) != 1:
            raise ValueError("query must contain exactly one explicit product selector")
        if not isinstance(self.coverage_state, ResearchCoverageState):
            raise ValueError("coverage_state must be UNKNOWN until governed D03 proof exists")
        if not isinstance(self.source_ids, tuple):
            raise ValueError("source_ids must be an immutable tuple")
        if any(not isinstance(source_id, str) or not source_id.strip() for source_id in self.source_ids):
            raise ValueError("source_ids must contain non-empty strings")
        if len(set(self.source_ids)) != len(self.source_ids):
            raise ValueError("source_ids must not contain duplicates")
        if self.coverage_state == ResearchCoverageState.UNKNOWN and self.source_ids:
            raise ValueError("UNKNOWN coverage cannot name selected source IDs")


@dataclass(frozen=True, slots=True)
class TIAResearchPlanDraft:
    """Immutable in-memory draft bound to one exact TIA request version and scope."""

    request_id: str
    request_version: int
    scope: Scope
    product_name: str
    requirements: tuple[ResearchCoverageRequirement, ...]
    blocking_gaps: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.request_id, str) or not self.request_id.strip():
            raise ValueError("request_id is required")
        if isinstance(self.request_version, bool) or not isinstance(self.request_version, int) or self.request_version < 1:
            raise ValueError("request_version must be positive")
        if not isinstance(self.scope, Scope) or not self.scope.company_id or not self.scope.business_id:
            raise ValueError("exact Group/Company/Business scope is required")
        if not isinstance(self.product_name, str) or not self.product_name.strip():
            raise ValueError("product_name is required")
        if not isinstance(self.requirements, tuple):
            raise ValueError("requirements must be an immutable tuple")
        if any(not isinstance(item, ResearchCoverageRequirement) for item in self.requirements):
            raise ValueError("requirements must contain ResearchCoverageRequirement values")
        keys = tuple((item.geography_role, item.country) for item in self.requirements)
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate geography-role/country requirements are not allowed")
        if any(item.query.products != (self.product_name,) for item in self.requirements):
            raise ValueError("all coverage queries must use the exact request product name")
        if not isinstance(self.blocking_gaps, tuple) or any(
            not isinstance(gap, str) or not gap.strip() for gap in self.blocking_gaps
        ):
            raise ValueError("blocking_gaps must be an immutable tuple of non-empty strings")
        if not self.requirements and not self.blocking_gaps:
            raise ValueError("a plan without geography requirements must state a blocking gap")

    @property
    def is_blocked(self) -> bool:
        return bool(self.blocking_gaps)

    @property
    def coverage_is_unknown(self) -> bool:
        return any(item.coverage_state == ResearchCoverageState.UNKNOWN for item in self.requirements)


class TIAResearchCoveragePlanBuilder:
    """Builds selectors from explicit request geography without choosing D03 sources."""

    def build(self, request: TradeRequest) -> TIAResearchPlanDraft:
        if not isinstance(request, TradeRequest):
            raise TypeError("request must be a TradeRequest")

        geography_groups = (
            (ResearchGeographyRole.TARGET_MARKET, request.target_countries),
            (ResearchGeographyRole.SUPPLIER, request.supplier_countries),
            (ResearchGeographyRole.ORIGIN, request.origin_countries),
            (ResearchGeographyRole.BUYER, (request.buyer_country,) if request.buyer_country else ()),
            (ResearchGeographyRole.DESTINATION, (request.destination_country,) if request.destination_country else ()),
            (ResearchGeographyRole.TRANSIT, request.transit_countries),
        )

        requirements: list[ResearchCoverageRequirement] = []
        seen: set[tuple[ResearchGeographyRole, str]] = set()
        for role, countries in geography_groups:
            for country in countries:
                key = (role, country)
                if key in seen:
                    continue
                seen.add(key)
                requirements.append(
                    ResearchCoverageRequirement(
                        geography_role=role,
                        country=country,
                        query=SourceCoverageQuery(
                            countries=(country,),
                            products=(request.product.product_name,),
                        ),
                    )
                )

        gaps = () if requirements else ("No explicit research geography was supplied on the TradeRequest.",)
        return TIAResearchPlanDraft(
            request_id=request.request_id,
            request_version=request.version,
            scope=request.scope,
            product_name=request.product.product_name,
            requirements=tuple(requirements),
            blocking_gaps=gaps,
        )
