"""Trusted TIA Research Desk inputs composed from TIA links and authorized D03 reads."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from tia.discovery.country_evidence import (
    country_market_claim_evidence_id,
    parse_country_market_claim_payload,
    project_country_market_claim,
)
from tia.discovery.country_map import (
    CountryLocalizedName, CountryMarketSignal, ExplicitCountryConstraint,
)
from tia.discovery.query_planner import LocalizedQueryTerms
from tia.discovery.research_desk import (
    CountryMarketEvidenceBundle, TIAResearchDeskInputIssue, TIAResearchDeskInputs,
)
from tia.research_integration.contracts import (
    ResearchEvidenceReference, ResearchFindingReference, ResearchReadOutcome,
    ResearchReadPage, ResearchSourceReference,
)
from tia.research_integration.d03_adapter import D03ResearchAdapterError
from tia.research_integration.link_repository_port import ResearchProjectLinkRepository
from tia.research_integration.ports import D03ResearchReadPort
from tia.requests.models import TradeRequest


@dataclass(frozen=True, slots=True)
class TIAResearchDeskReferenceData:
    """Governed country/product/language reference data, separate from D03 evidence."""

    product_key: str
    explicit_constraints: tuple[ExplicitCountryConstraint, ...]
    exploratory_signals: tuple[CountryMarketSignal, ...]
    localized_terms: tuple[LocalizedQueryTerms, ...]
    commodity_categories: tuple[str, ...]
    source_categories: tuple[str, ...]
    localized_country_names: tuple[CountryLocalizedName, ...]
    input_issues: tuple[TIAResearchDeskInputIssue, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.product_key, str) or not self.product_key.strip():
            raise ValueError("trusted reference data must provide an exact product key")
        for name in (
            "explicit_constraints", "exploratory_signals", "localized_terms",
            "commodity_categories", "source_categories", "localized_country_names",
            "input_issues",
        ):
            if not isinstance(getattr(self, name), tuple):
                raise ValueError(f"{name} must be an immutable tuple")


class TIAResearchDeskReferenceDataProvider(Protocol):
    """Trusted local provider for country normalization, taxonomy and language packs."""

    def load(self, request: TradeRequest, *, now: str) -> TIAResearchDeskReferenceData:
        ...


@dataclass(frozen=True, slots=True)
class _ReadCollection:
    items: tuple
    complete: bool
    outcome: ResearchReadOutcome


def _read_all_pages(reader, *, scope) -> _ReadCollection:
    items = []
    cursor = None
    seen_cursors: set[str] = set()
    fingerprint = None
    snapshot = None
    ordering = None
    for _ in range(10):
        page = reader(cursor)
        if not isinstance(page, ResearchReadPage):
            raise D03ResearchAdapterError("D03 collection read returned an unsupported page contract")
        if page.scope != scope:
            raise D03ResearchAdapterError("D03 collection read escaped the exact Foundation scope")
        if page.outcome in {ResearchReadOutcome.DENIED, ResearchReadOutcome.NOT_FOUND}:
            return _ReadCollection(tuple(items), False, page.outcome)
        if fingerprint is None:
            fingerprint, snapshot, ordering = (
                page.query_fingerprint, page.snapshot_ref, page.ordering,
            )
        elif (
            page.query_fingerprint != fingerprint
            or page.snapshot_ref != snapshot
            or page.ordering != ordering
        ):
            raise D03ResearchAdapterError("D03 pagination changed its pinned read snapshot")
        items.extend(page.items)
        if page.next_cursor is None:
            return _ReadCollection(
                tuple(items), page.outcome is ResearchReadOutcome.COMPLETE, page.outcome,
            )
        if page.outcome is not ResearchReadOutcome.INCOMPLETE:
            raise D03ResearchAdapterError("D03 continuation cursor requires an INCOMPLETE page")
        if page.next_cursor in seen_cursors:
            raise D03ResearchAdapterError("D03 pagination repeated a continuation cursor")
        seen_cursors.add(page.next_cursor)
        cursor = page.next_cursor
    return _ReadCollection(tuple(items), False, ResearchReadOutcome.INCOMPLETE)


class ReferenceOnlyTIAResearchDeskInputsProvider:
    """Builds explicit/reference-data discovery inputs when D03 reads are not composed."""

    def __init__(self, reference_data: TIAResearchDeskReferenceDataProvider, *, missing_dependency: str) -> None:
        if not callable(getattr(reference_data, "load", None)):
            raise TypeError("trusted Research Desk reference-data provider is required")
        self._reference_data = reference_data
        self._missing_dependency = missing_dependency

    def load(
        self, request: TradeRequest, *, now: str,
        trusted_context: object, correlation_id: str,
    ) -> TIAResearchDeskInputs:
        reference = self._reference_data.load(request, now=now)
        if not isinstance(reference, TIAResearchDeskReferenceData):
            raise TypeError("reference-data provider must return TIAResearchDeskReferenceData")
        issues = reference.input_issues + (
            TIAResearchDeskInputIssue(
                code="D03_RESEARCH_READ_NOT_COMPOSED",
                detail=self._missing_dependency,
            ),
        )
        return TIAResearchDeskInputs(
            product_key=reference.product_key,
            explicit_constraints=reference.explicit_constraints,
            country_market_evidence=(),
            exploratory_signals=reference.exploratory_signals,
            localized_terms=reference.localized_terms,
            commodity_categories=reference.commodity_categories,
            source_categories=reference.source_categories,
            localized_country_names=reference.localized_country_names,
            catalogue_profiles=(),
            catalogue_sources=(),
            input_issues=issues,
        )


def build_tia_research_desk_inputs_provider(
    *,
    reference_data: TIAResearchDeskReferenceDataProvider,
    project_links: ResearchProjectLinkRepository | None = None,
    d03_reader: D03ResearchReadPort | None = None,
):
    if project_links is not None and d03_reader is not None:
        return D03BackedTIAResearchDeskInputsProvider(
            reference_data=reference_data, project_links=project_links,
            d03_reader=d03_reader,
        )
    missing = (
        "TIA ResearchProjectLinkRepository is not configured."
        if project_links is None
        else "Authorized D03 Research read port is not configured."
    )
    return ReferenceOnlyTIAResearchDeskInputsProvider(
        reference_data, missing_dependency=missing,
    )


class D03BackedTIAResearchDeskInputsProvider:
    """Compose country-market evidence from exact TIA project links and D03 reads.

    The reference-data provider owns product identity, country normalization,
    localized terms and taxonomy. D03 remains the sole owner of projects,
    findings, evidence and source records. No target-site fetch is performed.
    """

    def __init__(
        self, *, reference_data: TIAResearchDeskReferenceDataProvider,
        project_links: ResearchProjectLinkRepository, d03_reader: D03ResearchReadPort,
    ) -> None:
        if not callable(getattr(reference_data, "load", None)):
            raise TypeError("trusted Research Desk reference-data provider is required")
        if not callable(getattr(project_links, "list_for_request", None)):
            raise TypeError("TIA ResearchProjectLinkRepository is required")
        for method in (
            "read_active_project", "list_project_findings",
            "list_project_evidence", "read_research_source",
        ):
            if not callable(getattr(d03_reader, method, None)):
                raise TypeError(f"D03 authorized read port is missing {method}")
        self._reference_data = reference_data
        self._project_links = project_links
        self._d03 = d03_reader

    @staticmethod
    def _issue(code, detail, *, project_id=None, finding_id=None):
        return TIAResearchDeskInputIssue(
            code=code, detail=detail, project_id=project_id, finding_id=finding_id,
        )

    def load(
        self, request: TradeRequest, *, now: str,
        trusted_context: object, correlation_id: str,
    ) -> TIAResearchDeskInputs:
        reference = self._reference_data.load(request, now=now)
        if not isinstance(reference, TIAResearchDeskReferenceData):
            raise TypeError("reference-data provider must return TIAResearchDeskReferenceData")
        if not isinstance(correlation_id, str) or not correlation_id.strip():
            raise ValueError("correlation_id is required for authorized D03 reads")
        links = self._project_links.list_for_request(
            request_id=request.request_id, scope=request.scope,
        )
        issues: list[TIAResearchDeskInputIssue] = list(reference.input_issues)
        bundles: list[CountryMarketEvidenceBundle] = []
        source_cache: dict[str, ResearchSourceReference | None] = {}

        for link in links:
            if link.request_id != request.request_id:
                issues.append(self._issue(
                    "TIA_PROJECT_LINK_REQUEST_MISMATCH",
                    "A project link does not belong to the exact TradeRequest.",
                    project_id=link.project_id,
                ))
                continue
            if link.scope != request.scope:
                issues.append(self._issue(
                    "TIA_PROJECT_LINK_SCOPE_MISMATCH",
                    "A linked D03 project is outside the exact TradeRequest scope.",
                    project_id=link.project_id,
                ))
                continue
            if link.request_version != request.version:
                issues.append(self._issue(
                    "STALE_TIA_PROJECT_LINK",
                    "A D03 project link belongs to a different TradeRequest version.",
                    project_id=link.project_id,
                ))
                continue
            try:
                project_page = self._d03.read_active_project(
                    trusted_context, scope=request.scope,
                    purpose="TIA adaptive country-market evidence planning",
                    correlation_id=correlation_id, project_id=link.project_id,
                )
            except (D03ResearchAdapterError, TypeError, ValueError):
                issues.append(self._issue(
                    "D03_PROJECT_READ_FAILED",
                    "The linked D03 project could not be read through the authorized application service.",
                    project_id=link.project_id,
                ))
                continue
            if (
                project_page.outcome is not ResearchReadOutcome.COMPLETE
                or len(project_page.items) != 1
                or project_page.items[0].project_id != link.project_id
                or project_page.items[0].project_version != link.project_version
                or project_page.items[0].scope != request.scope
                or project_page.items[0].status != "active"
            ):
                issues.append(self._issue(
                    "D03_PROJECT_NOT_EXACT_ACTIVE_VERSION",
                    "The linked D03 project is not the exact active version recorded by TIA.",
                    project_id=link.project_id,
                ))
                continue

            try:
                findings = _read_all_pages(
                    lambda cursor: self._d03.list_project_findings(
                        trusted_context, scope=request.scope,
                        purpose="TIA adaptive country-market evidence planning",
                        correlation_id=correlation_id, project_id=link.project_id,
                        cursor=cursor, page_size=100,
                    ),
                    scope=request.scope,
                )
            except (D03ResearchAdapterError, TypeError, ValueError):
                findings = _ReadCollection((), False, ResearchReadOutcome.INCOMPLETE)
            try:
                evidence = _read_all_pages(
                    lambda cursor: self._d03.list_project_evidence(
                        trusted_context, scope=request.scope,
                        purpose="TIA adaptive country-market evidence planning",
                        correlation_id=correlation_id, project_id=link.project_id,
                        cursor=cursor, page_size=100,
                    ),
                    scope=request.scope,
                )
            except (D03ResearchAdapterError, TypeError, ValueError):
                evidence = _ReadCollection((), False, ResearchReadOutcome.INCOMPLETE)
            if not findings.complete:
                issues.append(self._issue(
                    "D03_FINDINGS_READ_INCOMPLETE",
                    f"Reviewed findings read ended with {findings.outcome.value}; available records are retained.",
                    project_id=link.project_id,
                ))
            if not evidence.complete:
                issues.append(self._issue(
                    "D03_EVIDENCE_READ_INCOMPLETE",
                    f"Project evidence read ended with {evidence.outcome.value}; available records are retained.",
                    project_id=link.project_id,
                ))
            evidence_by_id = {}
            duplicate_evidence_ids = set()
            for item in evidence.items:
                if not isinstance(item, ResearchEvidenceReference):
                    continue
                if item.evidence_id in evidence_by_id:
                    duplicate_evidence_ids.add(item.evidence_id)
                else:
                    evidence_by_id[item.evidence_id] = item
            for evidence_id in duplicate_evidence_ids:
                evidence_by_id.pop(evidence_id, None)
                issues.append(self._issue(
                    "D03_EVIDENCE_ID_AMBIGUOUS",
                    "The authorized D03 project read returned more than one version for an evidence ID.",
                    project_id=link.project_id,
                ))
            for finding in findings.items:
                if not isinstance(finding, ResearchFindingReference):
                    issues.append(self._issue(
                        "D03_FINDING_CONTRACT_INVALID",
                        "A D03 finding did not match the TIA read DTO contract.",
                        project_id=link.project_id,
                    ))
                    continue
                if finding.claim_type != "country_market_role":
                    continue
                try:
                    evidence_id = country_market_claim_evidence_id(finding)
                except (TypeError, ValueError):
                    issues.append(self._issue(
                        "COUNTRY_MARKET_CLAIM_PAYLOAD_INVALID",
                        "A reviewed country-role finding did not contain the supported versioned payload.",
                        project_id=link.project_id, finding_id=finding.finding_id,
                    ))
                    continue
                evidence_record = evidence_by_id.get(evidence_id)
                if evidence_record is None:
                    issues.append(self._issue(
                        "COUNTRY_MARKET_EVIDENCE_NOT_FOUND",
                        "The exact evidence referenced by a reviewed country-role finding was not in the authorized project read.",
                        project_id=link.project_id, finding_id=finding.finding_id,
                    ))
                    continue
                if evidence_record.status.value != "verified":
                    issues.append(self._issue(
                        "COUNTRY_MARKET_EVIDENCE_NOT_VERIFIED",
                        "The exact evidence referenced by a country-role finding is not VERIFIED.",
                        project_id=link.project_id, finding_id=finding.finding_id,
                    ))
                    continue
                if evidence_record.source_id not in source_cache:
                    try:
                        source_page = self._d03.read_research_source(
                            trusted_context, scope=request.scope,
                            source_id=evidence_record.source_id,
                            purpose="TIA adaptive country-market evidence planning",
                            correlation_id=correlation_id,
                        )
                    except (D03ResearchAdapterError, TypeError, ValueError):
                        source_page = None
                    if (
                        source_page is None
                        or source_page.outcome is not ResearchReadOutcome.COMPLETE
                        or len(source_page.items) != 1
                        or not isinstance(source_page.items[0], ResearchSourceReference)
                        or source_page.items[0].source_id != evidence_record.source_id
                        or source_page.items[0].scope != request.scope
                    ):
                        source_cache[evidence_record.source_id] = None
                        issues.append(self._issue(
                            "D03_SOURCE_READ_UNAVAILABLE",
                            "The exact source identity could not be read through the authorized D03 service.",
                            project_id=link.project_id, finding_id=finding.finding_id,
                        ))
                        continue
                    source_cache[evidence_record.source_id] = source_page.items[0]
                source = source_cache[evidence_record.source_id]
                if source is None:
                    continue
                try:
                    claim = parse_country_market_claim_payload(
                        finding, source=source, evidence=evidence_record,
                    )
                    if claim.product_key != reference.product_key:
                        raise ValueError("country claim product identity does not match the current request")
                    project_country_market_claim(
                        claim, source=source, evidence=evidence_record,
                        finding=finding, now=now,
                    )
                except (TypeError, ValueError):
                    issues.append(self._issue(
                        "COUNTRY_MARKET_CLAIM_PROJECTION_REJECTED",
                        "A reviewed country-role finding failed exact product, source, evidence, time, scope or trust validation.",
                        project_id=link.project_id, finding_id=finding.finding_id,
                    ))
                    continue
                bundles.append(CountryMarketEvidenceBundle(
                    claim=claim, source=source, evidence=evidence_record, finding=finding,
                ))

        return TIAResearchDeskInputs(
            product_key=reference.product_key,
            explicit_constraints=reference.explicit_constraints,
            country_market_evidence=tuple(bundles),
            exploratory_signals=reference.exploratory_signals,
            localized_terms=reference.localized_terms,
            commodity_categories=reference.commodity_categories,
            source_categories=reference.source_categories,
            localized_country_names=reference.localized_country_names,
            catalogue_profiles=(),
            catalogue_sources=(),
            input_issues=tuple(issues),
        )
