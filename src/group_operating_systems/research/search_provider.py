"""Provider-neutral, bounded search contracts owned by Group Research.

These contracts normalize discovery metadata only. Implementations must not
fetch result pages, persist evidence, contact suppliers, or imply qualification.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from datetime import datetime, timezone
from typing import Protocol
from urllib.parse import urlsplit


def _text(value: object, field: str, *, maximum: int = 512) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{field} must be non-empty trimmed text")
    if len(value.encode("utf-8")) > maximum or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise ValueError(f"{field} exceeds its bound or contains control characters")
    return value


def _utc(value: str, field: str) -> datetime:
    _text(value, field, maximum=64)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field} must be an ISO-8601 UTC timestamp")
    return parsed


def _https_url(value: str, field: str = "url") -> str:
    _text(value, field, maximum=2048)
    parsed = urlsplit(value)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
            or parsed.password is not None or parsed.port not in (None, 443)
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in value)):
        raise ValueError(f"{field} must be an absolute HTTPS URL without credentials or non-standard ports")
    return value


@dataclass(frozen=True, slots=True)
class SearchQuery:
    query_id: str
    query_text: str
    language: str | None
    country_code: str | None
    country_role: str | None
    source_category: str
    max_results: int = 10
    country_name: str | None = None
    country_text: str | None = None
    country_code_hint: str | None = None
    country_role_hint: str | None = None
    country_evidence_state: str = "UNKNOWN"
    language_evidence_state: str = "UNKNOWN"
    query_disposition: str = "CANONICAL"
    reason_codes: tuple[str, ...] = ()
    country_producer: str | None = None
    language_producer: str | None = None
    country_confidence: float | None = None
    language_confidence: float | None = None
    country_source_refs: tuple[str, ...] = ()
    language_source_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field in ("query_id", "query_text", "source_category"):
            _text(getattr(self, field), field)
        for field in ("language", "country_role", "country_name", "country_text", "country_role_hint"):
            value = getattr(self, field)
            if value is not None:
                _text(value, field, maximum=512)
        if len(self.query_text.encode("utf-8")) > 2048:
            raise ValueError("query_text exceeds 2048 UTF-8 bytes")
        if self.language is not None and len(self.language) > 35:
            raise ValueError("language is invalid")
        if self.country_code is not None and (
            not isinstance(self.country_code, str)
            or not self.country_code.isalpha()
            or len(self.country_code) != 2
            or not self.country_code.isupper()
        ):
            raise ValueError("country_code must be an uppercase two-letter canonical code")
        if self.country_code is None and self.country_text is None:
            raise ValueError("an unresolved country requires its original country_text")
        if self.query_disposition == "CANONICAL" and (
            self.language is None or self.country_code is None or self.country_role is None
        ):
            raise ValueError("canonical search queries require resolved language, country code and role")
        if self.country_code_hint is not None and (
            not isinstance(self.country_code_hint, str)
            or len(self.country_code_hint) != 2
            or not self.country_code_hint.isalpha()
            or not self.country_code_hint.isupper()
        ):
            raise ValueError("country_code_hint must be an uppercase two-letter candidate")
        states = {"USER_PROVIDED", "AI_INFERRED", "UNKNOWN", "SOURCE_VERIFIED", "SUPPLIER_CONFIRMED"}
        if self.country_evidence_state not in states or self.language_evidence_state not in states:
            raise ValueError("search query evidence states are invalid")
        if self.query_disposition not in {"CANONICAL", "USER_SUPPLIED_EXPLORATORY", "AI_INFERRED_EXPLORATORY", "UNKNOWN_EXPLORATORY"}:
            raise ValueError("search query disposition is invalid")
        if not isinstance(self.reason_codes, tuple) or len(self.reason_codes) > 16:
            raise ValueError("reason_codes must be an immutable tuple of at most 16 entries")
        for reason in self.reason_codes:
            _text(reason, "reason_code", maximum=128)
        if len(self.reason_codes) != len(set(self.reason_codes)):
            raise ValueError("reason_codes must be unique")
        for field in ("country_producer", "language_producer"):
            producer = getattr(self, field)
            if producer is not None:
                _text(producer, field, maximum=128)
        for field in ("country_confidence", "language_confidence"):
            confidence = getattr(self, field)
            if confidence is not None and (
                isinstance(confidence, bool)
                or not isinstance(confidence, (int, float))
                or not math.isfinite(confidence)
                or not 0.0 <= confidence <= 1.0
            ):
                raise ValueError(f"{field} must be between 0 and 1")
        for field in ("country_source_refs", "language_source_refs"):
            refs = getattr(self, field)
            if not isinstance(refs, tuple) or len(refs) > 12:
                raise ValueError(f"{field} must be an immutable tuple of at most 12 references")
            for ref in refs:
                _text(ref, field, maximum=512)
            if len(refs) != len(set(refs)):
                raise ValueError(f"{field} must not contain duplicates")
        if isinstance(self.max_results, bool) or not isinstance(self.max_results, int) or not 1 <= self.max_results <= 50:
            raise ValueError("max_results must be between 1 and 50")


@dataclass(frozen=True, slots=True)
class SearchRequest:
    request_id: str
    request_version: int
    plan_digest: str
    queries: tuple[SearchQuery, ...]
    total_result_limit: int = 100

    def __post_init__(self) -> None:
        _text(self.request_id, "request_id")
        _text(self.plan_digest, "plan_digest", maximum=128)
        if isinstance(self.request_version, bool) or not isinstance(self.request_version, int) or self.request_version < 1:
            raise ValueError("request_version must be a positive integer")
        if not isinstance(self.queries, tuple) or not self.queries or any(not isinstance(q, SearchQuery) for q in self.queries):
            raise ValueError("queries must be a non-empty immutable tuple of SearchQuery")
        ids = [q.query_id for q in self.queries]
        if len(ids) != len(set(ids)):
            raise ValueError("query IDs must be unique")
        if isinstance(self.total_result_limit, bool) or not isinstance(self.total_result_limit, int) or not 1 <= self.total_result_limit <= 500:
            raise ValueError("total_result_limit must be between 1 and 500")
        if sum(q.max_results for q in self.queries) < 1:
            raise ValueError("request must permit at least one result")


@dataclass(frozen=True, slots=True)
class SearchLead:
    query_id: str
    rank: int
    url: str
    title: str
    snippet: str
    observed_at: str
    provider_result_ref: str | None = None

    def __post_init__(self) -> None:
        for field in ("query_id", "title", "snippet"):
            _text(getattr(self, field), field, maximum=4096 if field == "snippet" else 1024)
        _https_url(self.url)
        _utc(self.observed_at, "observed_at")
        if isinstance(self.rank, bool) or not isinstance(self.rank, int) or self.rank < 1:
            raise ValueError("rank must be a positive integer")
        if self.provider_result_ref is not None:
            _text(self.provider_result_ref, "provider_result_ref", maximum=256)

    @property
    def evidence_status(self) -> str:
        """Search output is always a lead; it is not verified evidence."""
        return "lead_only"


@dataclass(frozen=True, slots=True)
class SearchProviderFailure:
    query_id: str
    category: str
    retryable: bool

    def __post_init__(self) -> None:
        _text(self.query_id, "query_id")
        _text(self.category, "category", maximum=128)
        if not isinstance(self.retryable, bool):
            raise ValueError("retryable must be boolean")


@dataclass(frozen=True, slots=True)
class SearchResponse:
    provider_id: str
    provider_version: str
    request_id: str
    request_version: int
    plan_digest: str
    completed_at: str
    results: tuple[SearchLead, ...]
    failures: tuple[SearchProviderFailure, ...] = ()
    attempted_query_ids: tuple[str, ...] = ()
    completed_query_ids: tuple[str, ...] = ()
    incomplete_query_ids: tuple[str, ...] = ()
    usage_units: int = 0
    partial: bool = False

    def __post_init__(self) -> None:
        for field in ("provider_id", "provider_version", "request_id", "plan_digest"):
            _text(getattr(self, field), field)
        _utc(self.completed_at, "completed_at")
        if isinstance(self.request_version, bool) or not isinstance(self.request_version, int) or self.request_version < 1:
            raise ValueError("request_version must be a positive integer")
        if not isinstance(self.results, tuple) or any(not isinstance(x, SearchLead) for x in self.results):
            raise ValueError("results must be an immutable tuple of SearchLead")
        if not isinstance(self.failures, tuple) or any(not isinstance(x, SearchProviderFailure) for x in self.failures):
            raise ValueError("failures must be an immutable tuple of SearchProviderFailure")
        for field in ("attempted_query_ids", "completed_query_ids", "incomplete_query_ids"):
            values = getattr(self, field)
            if not isinstance(values, tuple):
                raise ValueError(f"{field} must be an immutable tuple")
            for query_id in values:
                _text(query_id, f"{field} entry")
            if len(values) != len(set(values)):
                raise ValueError(f"{field} entries must be unique")
        if isinstance(self.usage_units, bool) or not isinstance(self.usage_units, int) or self.usage_units < 0:
            raise ValueError("usage_units must be a non-negative integer")
        if not isinstance(self.partial, bool):
            raise ValueError("partial must be boolean")


class SearchProviderAdapter(Protocol):
    """A Group-owned provider adapter; callers supply bounded, authorized queries."""

    @property
    def provider_id(self) -> str: ...

    @property
    def provider_version(self) -> str: ...

    def search(self, request: SearchRequest) -> SearchResponse:
        """Execute only the bounded provider search and return normalized leads."""
        ...


def validate_search_response(request: SearchRequest, response: SearchResponse) -> None:
    """Bind provider output to the exact request and enforce every declared bound."""
    if not isinstance(request, SearchRequest) or not isinstance(response, SearchResponse):
        raise TypeError("exact SearchRequest and SearchResponse instances are required")
    if (
        response.request_id != request.request_id
        or response.request_version != request.request_version
        or response.plan_digest != request.plan_digest
    ):
        raise ValueError("search response does not bind the exact request version and plan digest")
    by_id = {query.query_id: query for query in request.queries}
    counts: dict[str, int] = {}
    ranks: dict[str, list[int]] = {}
    for lead in response.results:
        query = by_id.get(lead.query_id)
        if query is None:
            raise ValueError("search response contains an unplanned query")
        counts[lead.query_id] = counts.get(lead.query_id, 0) + 1
        ranks.setdefault(lead.query_id, []).append(lead.rank)
        if lead.rank > query.max_results:
            raise ValueError("search response exceeds a per-query result bound")
    if any(count > by_id[query_id].max_results for query_id, count in counts.items()):
        raise ValueError("search response exceeds a per-query result bound")
    if any(len(values) != len(set(values)) for values in ranks.values()):
        raise ValueError("search response contains duplicate ranks for a query")
    if len(response.results) > request.total_result_limit:
        raise ValueError("search response exceeds the total result bound")
    attempted = set(response.attempted_query_ids)
    completed = set(response.completed_query_ids)
    incomplete = set(response.incomplete_query_ids)
    failed_ids = [failure.query_id for failure in response.failures]
    failed = set(failed_ids)
    if len(failed_ids) != len(failed):
        raise ValueError("search response contains duplicate query failures")
    for label, values in (
        ("attempted", attempted), ("completed", completed),
        ("incomplete", incomplete), ("failed", failed),
    ):
        if not values.issubset(by_id):
            raise ValueError(f"search {label} status references an unplanned query")
    if not completed.issubset(attempted) or not incomplete.issubset(attempted) or not failed.issubset(attempted):
        raise ValueError("completed, incomplete and failed queries must have been attempted")
    if completed & incomplete or completed & failed or incomplete & failed:
        raise ValueError("each attempted query must have exactly one terminal execution status")
    if attempted != completed | incomplete | failed:
        raise ValueError("every attempted query must be completed, incomplete or failed")
    if any(lead.query_id not in attempted for lead in response.results):
        raise ValueError("search response contains results for a query that was not attempted")
    not_started = set(by_id) - attempted
    if not response.partial and (failed or incomplete or not_started):
        raise ValueError("responses with failed, incomplete or not-started queries must be marked partial")
