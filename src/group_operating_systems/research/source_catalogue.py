"""D03-owned descriptive catalogue projection over canonical ResearchSource records.

This projection adds discovery metadata (jurisdiction, language, commodity and
coverage) without duplicating source identity or asserting retrieval permission.
It is intentionally non-persistent until an authorized D03 lifecycle is designed.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlsplit

from group_foundation.models import Scope
from .models import ResearchSource


def _required_text(value: object, field: str, maximum: int = 256) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{field} must be non-empty trimmed text")
    if len(value.encode("utf-8")) > maximum or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise ValueError(f"{field} exceeds its bound or contains control characters")
    return value


def _code_tuple(values: tuple[str, ...], field: str, *, pattern_length: int | None = None) -> tuple[str, ...]:
    if not isinstance(values, tuple) or not values:
        raise ValueError(f"{field} must be a non-empty immutable tuple")
    normalized = []
    for value in values:
        item = _required_text(value, field, 64)
        if item != item.strip() or item.lower() != item:
            raise ValueError(f"{field} values must be lowercase normalized tokens")
        if pattern_length is not None and len(item) != pattern_length:
            raise ValueError(f"{field} values must be {pattern_length} characters")
        if not all(ch.isalnum() or ch in "-_" for ch in item):
            raise ValueError(f"{field} contains an invalid token")
        normalized.append(item)
    if len(normalized) != len(set(normalized)):
        raise ValueError(f"{field} values must be unique")
    return tuple(sorted(normalized))


def _utc(value: str, field: str) -> datetime:
    _required_text(value, field, 64)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field} must be an ISO-8601 UTC timestamp")
    return parsed


def _canonical_host(locator: str) -> str:
    parsed = urlsplit(locator)
    if (
        parsed.scheme != "https" or not parsed.hostname
        or parsed.username is not None or parsed.password is not None
        or parsed.port not in (None, 443) or parsed.query or parsed.fragment
    ):
        raise ValueError("D03 source locator must be a canonical HTTPS URL")
    try:
        host = parsed.hostname.encode("idna").decode("ascii").lower()
    except UnicodeError as exc:
        raise ValueError("D03 source locator host is invalid") from exc
    if not host or "*" in host:
        raise ValueError("D03 source locator host is invalid")
    return host


@dataclass(frozen=True, slots=True)
class ResearchSourceCatalogueProfile:
    """Descriptive country/commodity discovery metadata bound to one D03 source version."""

    source_id: str
    source_version: int
    scope: Scope
    canonical_domain: str
    jurisdictions: tuple[str, ...]
    languages: tuple[str, ...]
    commodity_categories: tuple[str, ...]
    source_categories: tuple[str, ...]
    source_owner: str
    coverage_tags: tuple[str, ...]
    metadata_evidence_refs: tuple[str, ...]
    profile_version: int
    reviewed_by: str
    reviewed_at: str
    review_due_at: str

    def __post_init__(self) -> None:
        _required_text(self.source_id, "source_id")
        _required_text(self.source_owner, "source_owner")
        _required_text(self.reviewed_by, "reviewed_by")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        for field in ("source_version", "profile_version"):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{field} must be a positive integer")
        domain = _required_text(self.canonical_domain, "canonical_domain", 253).lower()
        if domain != self.canonical_domain or "/" in domain or ":" in domain or "@" in domain:
            raise ValueError("canonical_domain must be a lowercase hostname only")
        if "*" in domain or " " in domain:
            raise ValueError("canonical_domain cannot contain wildcards or spaces")
        object.__setattr__(self, "jurisdictions", _code_tuple(self.jurisdictions, "jurisdictions", pattern_length=2))
        object.__setattr__(self, "languages", _code_tuple(self.languages, "languages"))
        object.__setattr__(self, "commodity_categories", _code_tuple(self.commodity_categories, "commodity_categories"))
        object.__setattr__(self, "source_categories", _code_tuple(self.source_categories, "source_categories"))
        object.__setattr__(self, "coverage_tags", _code_tuple(self.coverage_tags, "coverage_tags"))
        if not isinstance(self.metadata_evidence_refs, tuple) or not self.metadata_evidence_refs:
            raise ValueError("metadata evidence references are required")
        refs = tuple(_required_text(ref, "metadata_evidence_refs", 512) for ref in self.metadata_evidence_refs)
        if len(refs) != len(set(refs)):
            raise ValueError("metadata evidence references must be unique")
        object.__setattr__(self, "metadata_evidence_refs", refs)
        reviewed = _utc(self.reviewed_at, "reviewed_at")
        due = _utc(self.review_due_at, "review_due_at")
        if due <= reviewed:
            raise ValueError("review_due_at must follow reviewed_at")

    def validate_source_binding(self, source: ResearchSource) -> None:
        """Reject stale, cross-scope or cross-domain metadata projections."""
        if not isinstance(source, ResearchSource):
            raise TypeError("canonical D03 ResearchSource is required")
        if (
            source.source_id != self.source_id
            or source.version != self.source_version
            or source.scope != self.scope
            or _canonical_host(source.source_locator) != self.canonical_domain
        ):
            raise ValueError("catalogue profile does not bind the exact current D03 source version, scope and domain")

    def matches(self, *, jurisdiction: str, language: str, commodity_category: str,
                source_category: str) -> bool:
        """Metadata relevance only; this method never authorizes retrieval."""
        return (
            jurisdiction.lower() in self.jurisdictions
            and language.lower() in self.languages
            and commodity_category.lower() in self.commodity_categories
            and source_category.lower() in self.source_categories
        )
