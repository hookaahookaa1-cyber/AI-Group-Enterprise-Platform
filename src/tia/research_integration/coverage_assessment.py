"""Read-only, non-selecting TIA projection of approved D03 coverage evidence.

This module consumes only the D03 application-service adapter. It never selects
sources, persists a plan, or infers MATCH/PARTIAL/NO_MATCH without approved
taxonomy and freshness authorities.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from group_foundation.models import Scope

from .contracts import (
    ResearchCoverageAssertionReference,
    ResearchReadOutcome,
    ResearchReadPage,
    ResearchSourceMetadata,
)
from .planner import (
    ResearchCoverageRequirement,
    ResearchCoverageState,
    TIAResearchPlanDraft,
)


class TIAResearchCoverageReadError(ValueError):
    """The D03 read cannot be safely projected into a TIA plan."""


@dataclass(frozen=True, slots=True)
class SourceCoverageEvidence:
    """Descriptive D03 assertions attached to one exact approved source version."""

    source_id: str
    source_version: int
    trust_tier: str
    permitted_use: str
    assertions: tuple[ResearchCoverageAssertionReference, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.source_id, str) or not self.source_id.strip():
            raise ValueError("source_id is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be positive")
        if not isinstance(self.trust_tier, str) or not self.trust_tier.strip():
            raise ValueError("trust_tier is required")
        if not isinstance(self.permitted_use, str) or not self.permitted_use.strip():
            raise ValueError("permitted_use is required")
        if not isinstance(self.assertions, tuple):
            raise ValueError("assertions must be an immutable tuple")
        if any(not isinstance(item, ResearchCoverageAssertionReference) for item in self.assertions):
            raise ValueError("assertions must contain D03 coverage references")
        if any(
            item.source_id != self.source_id or item.source_version != self.source_version
            for item in self.assertions
        ):
            raise ValueError("coverage assertions must bind to the exact source version")
        if len({item.assertion_id for item in self.assertions}) != len(self.assertions):
            raise ValueError("duplicate coverage assertion IDs are not allowed")


@dataclass(frozen=True, slots=True)
class TIAResearchCoverageAssessment:
    """Immutable in-memory evidence projection; it is never a source-selection result."""

    request_id: str
    request_version: int
    scope: Scope
    requirements: tuple[ResearchCoverageRequirement, ...]
    blocking_gaps: tuple[str, ...]
    sources: tuple[ResearchSourceMetadata, ...]
    source_coverage: tuple[SourceCoverageEvidence, ...]
    read_complete: bool
    gap_codes: tuple[str, ...]
    outcome: ResearchCoverageState = ResearchCoverageState.UNKNOWN

    def __post_init__(self) -> None:
        if not isinstance(self.request_id, str) or not self.request_id.strip():
            raise ValueError("request_id is required")
        if isinstance(self.request_version, bool) or not isinstance(self.request_version, int) or self.request_version < 1:
            raise ValueError("request_version must be positive")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation Scope is required")
        if not isinstance(self.requirements, tuple) or any(
            not isinstance(item, ResearchCoverageRequirement) for item in self.requirements
        ):
            raise ValueError("requirements must be an immutable tuple of plan requirements")
        if not isinstance(self.blocking_gaps, tuple) or any(
            not isinstance(item, str) or not item for item in self.blocking_gaps
        ):
            raise ValueError("blocking_gaps must be a tuple of non-empty strings")
        if not isinstance(self.read_complete, bool):
            raise ValueError("read_complete must be boolean")
        if not isinstance(self.sources, tuple) or not isinstance(self.source_coverage, tuple):
            raise ValueError("source evidence collections must be immutable tuples")
        if any(
            not isinstance(item, ResearchSourceMetadata)
            or item.scope != self.scope
            or item.status != "approved"
            for item in self.sources
        ):
            raise ValueError("sources must be approved references in the exact plan Scope")
        if any(not isinstance(item, SourceCoverageEvidence) for item in self.source_coverage):
            raise ValueError("source_coverage must contain SourceCoverageEvidence values")
        source_refs = tuple((item.source_id, item.source_version) for item in self.sources)
        coverage_refs = tuple((item.source_id, item.source_version) for item in self.source_coverage)
        if len(set(source_refs)) != len(source_refs):
            raise ValueError("approved source-version references must be unique")
        if self.read_complete and coverage_refs != source_refs:
            raise ValueError("complete coverage evidence must correspond one-to-one with the approved source list")
        if not self.read_complete and self.source_coverage:
            raise ValueError("partial coverage evidence cannot be exposed")
        if any(
            assertion.scope != self.scope
            for group in self.source_coverage
            for assertion in group.assertions
        ):
            raise ValueError("coverage assertions must preserve the exact plan Scope")
        if not isinstance(self.gap_codes, tuple) or any(
            not isinstance(code, str) or not code for code in self.gap_codes
        ):
            raise ValueError("gap_codes must be a tuple of non-empty codes")
        if len(set(self.gap_codes)) != len(self.gap_codes):
            raise ValueError("gap_codes must be unique")
        if self.outcome is not ResearchCoverageState.UNKNOWN:
            raise ValueError("coverage remains UNKNOWN until taxonomy and freshness authorities are approved")
        if any(item.coverage_state is not ResearchCoverageState.UNKNOWN for item in self.requirements):
            raise ValueError("the descriptive projection cannot promote plan requirements")
        if any(item.source_ids for item in self.requirements):
            raise ValueError("the descriptive projection cannot select source IDs")

    @property
    def selected_source_ids(self) -> tuple[str, ...]:
        """No source is selected by this bounded read-only increment."""
        return ()

    @property
    def is_blocked(self) -> bool:
        return bool(self.blocking_gaps) or not self.read_complete


@dataclass(frozen=True, slots=True)
class _CollectedPage:
    complete: bool
    items: tuple
    failure_code: str | None = None


class TIAResearchCoverageEvidenceReader:
    """Read approved D03 coverage claims without making a matching/selection decision."""

    _PURPOSE = "TIA read-only descriptive coverage evidence projection"
    _SOURCE_CHUNK_SIZE = 100

    def __init__(self, d03_adapter, *, page_size: int = 100, max_pages: int = 100) -> None:
        if not callable(getattr(d03_adapter, "list_approved_sources", None)):
            raise TypeError("D03 approved-source application-service adapter is required")
        if not callable(getattr(d03_adapter, "list_approved_source_coverage", None)):
            raise TypeError("D03 approved-coverage application-service adapter is required")
        if isinstance(page_size, bool) or not isinstance(page_size, int) or not 1 <= page_size <= 100:
            raise ValueError("page_size must be between 1 and 100")
        if isinstance(max_pages, bool) or not isinstance(max_pages, int) or max_pages < 1:
            raise ValueError("max_pages must be positive")
        self._adapter = d03_adapter
        self._page_size = page_size
        self._max_pages = max_pages

    def assess(
        self,
        plan: TIAResearchPlanDraft,
        trusted_context,
        *,
        correlation_id: str,
    ) -> TIAResearchCoverageAssessment:
        if not isinstance(plan, TIAResearchPlanDraft):
            raise TypeError("plan must be a TIAResearchPlanDraft")
        if trusted_context is None:
            raise ValueError("verified TrustedRequestContext is required")
        if not isinstance(correlation_id, str) or not correlation_id.strip():
            raise ValueError("correlation_id is required")
        if len(correlation_id.encode("utf-8")) > 128:
            raise ValueError("correlation_id exceeds 128 UTF-8 bytes")

        if not plan.requirements:
            return self._assessment(
                plan, (), (), False, ("NO_EXPLICIT_RESEARCH_GEOGRAPHY",),
            )

        try:
            source_page = self._collect_pages(
                lambda cursor, size: self._adapter.list_approved_sources(
                    trusted_context,
                    scope=plan.scope,
                    purpose=self._PURPOSE,
                    correlation_id=correlation_id,
                    cursor=cursor,
                    page_size=size,
                ),
                scope=plan.scope,
            )
            if not source_page.complete:
                return self._assessment(
                    plan, (), (), False,
                    ("D03_APPROVED_SOURCE_READ_NOT_COMPLETE", source_page.failure_code or "D03_READ_UNAVAILABLE"),
                )

            sources = self._validate_sources(source_page.items, plan)
            if not sources:
                return self._assessment(
                    plan, (), (), True, ("NO_APPROVED_D03_SOURCES",),
                )

            refs = tuple(sorted((item.source_id, item.source_version) for item in sources))
            assertions: list[ResearchCoverageAssertionReference] = []
            for offset in range(0, len(refs), self._SOURCE_CHUNK_SIZE):
                chunk = refs[offset:offset + self._SOURCE_CHUNK_SIZE]
                coverage_page = self._collect_pages(
                    lambda cursor, size, chunk=chunk: self._adapter.list_approved_source_coverage(
                        trusted_context,
                        scope=plan.scope,
                        source_refs=chunk,
                        purpose=self._PURPOSE,
                        correlation_id=correlation_id,
                        cursor=cursor,
                        page_size=size,
                    ),
                    scope=plan.scope,
                )
                if not coverage_page.complete:
                    return self._assessment(
                        plan, sources, (), False,
                        ("D03_APPROVED_COVERAGE_READ_NOT_COMPLETE", coverage_page.failure_code or "D03_READ_UNAVAILABLE"),
                    )
                assertions.extend(self._validate_assertions(coverage_page.items, plan, set(chunk)))

            if len({item.assertion_id for item in assertions}) != len(assertions):
                raise TIAResearchCoverageReadError("D03 returned duplicate assertion IDs across source batches")

            grouped: list[SourceCoverageEvidence] = []
            by_ref = {(item.source_id, item.source_version): item for item in sources}
            for source_ref in refs:
                source = by_ref[source_ref]
                source_assertions = tuple(sorted(
                    (
                        item for item in assertions
                        if (item.source_id, item.source_version) == source_ref
                    ),
                    key=lambda item: (item.dimension, item.assertion_id, item.assertion_version),
                ))
                grouped.append(SourceCoverageEvidence(
                    source_id=source.source_id,
                    source_version=source.source_version,
                    trust_tier=source.trust_tier,
                    permitted_use=source.permitted_use,
                    assertions=source_assertions,
                ))

            gaps = []
            if not assertions:
                gaps.append("NO_APPROVED_COVERAGE_ASSERTIONS")
            gaps.extend((
                "TAXONOMY_AUTHORITY_NOT_APPROVED",
                "FRESHNESS_PROFILE_NOT_APPROVED",
                "AUTOMATED_SOURCE_MATCHING_DISABLED",
            ))
            return self._assessment(plan, sources, tuple(grouped), True, tuple(gaps))
        except Exception:
            # No partial D03 result is exposed after an adapter, page, scope or
            # source-version failure. The original domain request remains intact.
            return self._assessment(
                plan, (), (), False, ("D03_COVERAGE_READ_UNAVAILABLE_OR_INCONSISTENT",),
            )

    def _collect_pages(self, read: Callable, *, scope: Scope) -> _CollectedPage:
        cursor = None
        seen_cursors: set[str] = set()
        expected_fingerprint = None
        expected_snapshot = None
        expected_ordering = None
        items: list = []

        for _ in range(self._max_pages):
            page = read(cursor, self._page_size)
            if not isinstance(page, ResearchReadPage) or page.scope != scope:
                return _CollectedPage(False, (), "D03_PAGE_CONTRACT_OR_SCOPE_MISMATCH")
            if page.outcome not in {ResearchReadOutcome.COMPLETE, ResearchReadOutcome.INCOMPLETE}:
                return _CollectedPage(False, (), "D03_READ_NOT_COMPLETE")
            if not page.snapshot_ref or not page.ordering:
                return _CollectedPage(False, (), "D03_SNAPSHOT_OR_ORDERING_MISSING")
            if expected_fingerprint is None:
                expected_fingerprint = page.query_fingerprint
                expected_snapshot = page.snapshot_ref
                expected_ordering = page.ordering
            elif (
                page.query_fingerprint != expected_fingerprint
                or page.snapshot_ref != expected_snapshot
                or page.ordering != expected_ordering
            ):
                return _CollectedPage(False, (), "D03_PAGE_IDENTITY_CHANGED")

            if page.outcome is ResearchReadOutcome.COMPLETE:
                if not page.terminal_page or page.next_cursor is not None:
                    return _CollectedPage(False, (), "D03_TERMINAL_PAGE_PROOF_MISSING")
                items.extend(page.items)
                return _CollectedPage(True, tuple(items))

            if page.terminal_page or not page.next_cursor or page.next_cursor in seen_cursors:
                return _CollectedPage(False, (), "D03_CONTINUATION_CURSOR_INVALID")
            items.extend(page.items)
            seen_cursors.add(page.next_cursor)
            cursor = page.next_cursor

        return _CollectedPage(False, (), "D03_MAXIMUM_PAGE_COUNT_EXCEEDED")

    @staticmethod
    def _validate_sources(items: tuple, plan: TIAResearchPlanDraft) -> tuple[ResearchSourceMetadata, ...]:
        if any(not isinstance(item, ResearchSourceMetadata) for item in items):
            raise TIAResearchCoverageReadError("D03 returned a non-source reference")
        refs = []
        for item in items:
            if item.scope != plan.scope or item.status != "approved":
                raise TIAResearchCoverageReadError("D03 source scope or approval state mismatch")
            refs.append((item.source_id, item.source_version))
        if len(set(refs)) != len(refs) or len({item.source_id for item in items}) != len(items):
            raise TIAResearchCoverageReadError("D03 returned duplicate source or source-version references")
        return tuple(sorted(items, key=lambda item: (item.source_id, item.source_version)))

    @staticmethod
    def _validate_assertions(
        items: tuple,
        plan: TIAResearchPlanDraft,
        requested_refs: set[tuple[str, int]],
    ) -> tuple[ResearchCoverageAssertionReference, ...]:
        if any(not isinstance(item, ResearchCoverageAssertionReference) for item in items):
            raise TIAResearchCoverageReadError("D03 returned a non-coverage reference")
        ids: set[str] = set()
        for item in items:
            if item.scope != plan.scope or item.status != "approved":
                raise TIAResearchCoverageReadError("D03 assertion scope or approval state mismatch")
            if (item.source_id, item.source_version) not in requested_refs:
                raise TIAResearchCoverageReadError("D03 assertion is outside the exact requested source versions")
            if item.assertion_id in ids:
                raise TIAResearchCoverageReadError("D03 returned duplicate assertion IDs")
            ids.add(item.assertion_id)
        return tuple(items)

    @staticmethod
    def _assessment(plan, sources, source_coverage, read_complete, gap_codes):
        return TIAResearchCoverageAssessment(
            request_id=plan.request_id,
            request_version=plan.request_version,
            scope=plan.scope,
            requirements=plan.requirements,
            blocking_gaps=plan.blocking_gaps,
            sources=tuple(sources),
            source_coverage=tuple(source_coverage),
            read_complete=read_complete,
            gap_codes=tuple(dict.fromkeys(gap_codes)),
        )
