"""Versioned D03 source-retrieval contract consumed by TIA.

This module defines transport-mode semantics and the fixed first-profile bounds.
It does not compose a fetcher or authorize live network access.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from urllib.parse import urlsplit

from group_foundation.models import Scope
from group_operating_systems.research.retrieval_policy import (
    RetrievalAuthorizationDisposition,
    SourceRetrievalAuthorizationGrant,
    evaluate_source_retrieval_authorization,
)


class RetrievalModeDisposition(StrEnum):
    """Closed D03 retrieval vocabulary as consumed by TIA."""

    MANUAL_ONLY = "manual_only"
    AUTOMATED_HTTP_V1 = "automated_http_v1"
    UNSUPPORTED = "unsupported"


class AutomatedHTTPRetrievalProfileV1:
    """Normative numeric envelope; values are fixed for contract version 1."""

    CONTRACT_VERSION = 1
    TIMEOUT_SECONDS = 10.0
    MAX_RESPONSE_BYTES = 2_000_000
    MAX_REDIRECTS = 3
    MAX_DEPTH = 1
    MAX_URL_LENGTH = 2048
    MAX_CONCURRENCY_PER_SOURCE = 1
    MAX_REQUESTS_PER_MINUTE = 10
    ALLOWED_CONTENT_TYPES = ("text/html", "application/xhtml+xml")


def classify_retrieval_mode(retrieval_mode: str) -> RetrievalModeDisposition:
    """Classify only exact, versioned D03 retrieval mode values."""
    if retrieval_mode == "manual":
        return RetrievalModeDisposition.MANUAL_ONLY
    if retrieval_mode == "automated_http_v1":
        return RetrievalModeDisposition.AUTOMATED_HTTP_V1
    return RetrievalModeDisposition.UNSUPPORTED


def _origin(locator: str) -> tuple[str, str, int] | None:
    try:
        parsed = urlsplit(locator)
        if (
            parsed.scheme != "https" or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.port not in (None, 443) or parsed.query or parsed.fragment
        ):
            return None
        return ("https", parsed.hostname.encode("idna").decode("ascii").lower(), 443)
    except (AttributeError, UnicodeError, ValueError):
        return None


def require_automated_fetch_authorization(
    metadata: "ApprovedSourceRetrievalMetadata",
    *,
    grant: SourceRetrievalAuthorizationGrant,
    purpose: str,
    request_url: str,
    now: str,
) -> RetrievalAuthorizationDisposition:
    """Require exact source mode and a live, source-bound D03 grant at point of use."""
    if not isinstance(metadata, ApprovedSourceRetrievalMetadata):
        raise TypeError("approved D03 source retrieval metadata is required")
    disposition = classify_retrieval_mode(metadata.retrieval_mode)
    if disposition is RetrievalModeDisposition.MANUAL_ONLY:
        raise PermissionError("D03 source retrieval mode is manual; automated HTTP fetch is not authorized")
    if disposition is not RetrievalModeDisposition.AUTOMATED_HTTP_V1:
        raise PermissionError("D03 retrieval mode has no recognized automated-fetch authorization contract")
    if not isinstance(grant, SourceRetrievalAuthorizationGrant):
        raise TypeError("D03 source retrieval authorization grant is required")
    if (
        grant.source_id != metadata.source_id
        or grant.source_version != metadata.source_version
        or grant.scope != metadata.scope
        or grant.permitted_use != metadata.permitted_use
        or (grant.terms_ref, grant.license_ref, grant.access_policy_ref, grant.robots_policy_ref)
        != (metadata.terms_ref, metadata.license_ref, metadata.access_policy_ref, metadata.robots_policy_ref)
        or _origin(metadata.source_locator) != _origin(grant.origin)
        or len(request_url) > AutomatedHTTPRetrievalProfileV1.MAX_URL_LENGTH
        or metadata.rate_limit_per_minute < 1
    ):
        raise PermissionError("D03 retrieval grant does not match the exact source contract")
    result = evaluate_source_retrieval_authorization(
        grant,
        source_id=metadata.source_id,
        source_version=metadata.source_version,
        scope=metadata.scope,
        purpose=purpose,
        request_url=request_url,
        now=now,
    )
    if result is not RetrievalAuthorizationDisposition.AUTHORIZED:
        raise PermissionError(f"D03 retrieval grant is not authorized: {result.value}")
    return result


@dataclass(frozen=True, slots=True)
class ApprovedSourceRetrievalMetadata:
    """Immutable exact-version metadata; never treat APPROVED as fetch permission."""

    source_id: str
    source_version: int
    scope: Scope
    source_locator: str
    retrieval_mode: str
    rate_limit_per_minute: int
    permitted_use: str
    terms_ref: str
    license_ref: str
    access_policy_ref: str
    robots_policy_ref: str
    trust_tier: str
    reviewed_by: str
    reviewed_at: str
    owner_approval_ref: str

    def __post_init__(self) -> None:
        for name in (
            "source_id", "source_locator", "retrieval_mode", "permitted_use",
            "terms_ref", "license_ref", "access_policy_ref", "robots_policy_ref",
            "trust_tier", "reviewed_by", "reviewed_at", "owner_approval_ref",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if isinstance(self.rate_limit_per_minute, bool) or not isinstance(self.rate_limit_per_minute, int) or self.rate_limit_per_minute < 1:
            raise ValueError("rate_limit_per_minute must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
