"""Immutable consumer-side contracts for TIA ↔ D03 research references."""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Mapping

from group_foundation.models import Scope


class ResearchReadOutcome(StrEnum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    DENIED = "denied"
    NOT_FOUND = "not_found"
    UNKNOWN = "unknown"


class D03EvidenceStatus(StrEnum):
    CAPTURED = "captured"
    VERIFIED = "verified"
    REJECTED = "rejected"


@dataclass(frozen=True, slots=True)
class SourceCoverageQuery:
    """A query against D03-owned, approved coverage metadata.

    Values are selectors only. They are not evidence that a source covers a
    country/product, and they never imply legal activity jurisdiction.
    """

    countries: tuple[str, ...] = ()
    products: tuple[str, ...] = ()
    evidence_types: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field_name in ("countries", "products", "evidence_types"):
            values = getattr(self, field_name)
            if any(not isinstance(value, str) or not value.strip() for value in values):
                raise ValueError(f"{field_name} must contain non-empty strings")
            if len(set(values)) != len(values):
                raise ValueError(f"{field_name} must not contain duplicates")


@dataclass(frozen=True, slots=True)
class ResearchSourceMetadata:
    """Read-only D03 source metadata; coverage remains D03-governed."""

    source_id: str
    source_version: int
    status: str
    scope: Scope
    trust_tier: str
    permitted_use: str
    coverage: Mapping[str, Any]
    metadata_version: str

    def __post_init__(self) -> None:
        for name in ("source_id", "status", "trust_tier", "permitted_use", "metadata_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if self.source_version < 1:
            raise ValueError("source_version must be positive")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if not isinstance(self.coverage, Mapping):
            raise ValueError("coverage must be a mapping")
        if self.status != "approved":
            raise ValueError("TIA may consume only D03 APPROVED source metadata")


@dataclass(frozen=True, slots=True)

@dataclass(frozen=True, slots=True)
class ResearchProjectReference:
    project_id: str
    project_version: int
    status: str
    scope: Scope

    def __post_init__(self) -> None:
        if not isinstance(self.project_id, str) or not self.project_id.strip():
            raise ValueError("project_id is required")
        if self.project_version < 1:
            raise ValueError("project_version must be positive")
        if self.status != "active":
            raise ValueError("TIA may consume only ACTIVE D03 project references")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")


@dataclass(frozen=True, slots=True)
class ResearchEvidenceReference:
    evidence_id: str
    project_id: str
    source_id: str
    version: int
    status: D03EvidenceStatus
    scope: Scope
    source_url: str
    document_ref: str
    content_hash: str
    source_version: str
    publisher: str
    title: str
    published_at: str
    retrieved_at: str

    def __post_init__(self) -> None:
        for name in ("evidence_id", "project_id", "source_id", "source_url",
                     "document_ref", "content_hash", "source_version", "publisher",
                     "title", "published_at", "retrieved_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if self.version < 1:
            raise ValueError("version must be positive")
        if not isinstance(self.status, D03EvidenceStatus):
            object.__setattr__(self, "status", D03EvidenceStatus(self.status))
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")


class ResearchReadPage:
    """One page with explicit completeness and stable-snapshot semantics.

    COMPLETE is accepted only with a pinned snapshot, exact query fingerprint,
    deterministic ordering, terminal-page proof, and no continuation cursor.
    An empty page alone is never proof of completeness.
    """

    outcome: ResearchReadOutcome
    scope: Scope
    query_fingerprint: str
    snapshot_ref: str | None
    ordering: str | None
    terminal_page: bool
    next_cursor: str | None
    items: tuple[Any, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.outcome, ResearchReadOutcome):
            raise ValueError("outcome must be a ResearchReadOutcome")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if not isinstance(self.query_fingerprint, str) or not self.query_fingerprint.strip():
            raise ValueError("query_fingerprint is required")
        if not isinstance(self.items, tuple):
            raise ValueError("items must be an immutable tuple")
        if self.outcome == ResearchReadOutcome.COMPLETE:
            if not self.snapshot_ref or not self.ordering or not self.terminal_page:
                raise ValueError("COMPLETE requires snapshot, deterministic ordering and terminal-page proof")
            if self.next_cursor is not None:
                raise ValueError("COMPLETE terminal page cannot have a next_cursor")
        elif self.outcome in {
            ResearchReadOutcome.DENIED,
            ResearchReadOutcome.NOT_FOUND,
            ResearchReadOutcome.UNKNOWN,
        } and self.items:
            raise ValueError("non-readable outcomes cannot expose items")
        elif self.outcome == ResearchReadOutcome.INCOMPLETE and self.terminal_page:
            raise ValueError("INCOMPLETE cannot claim terminal-page proof")
