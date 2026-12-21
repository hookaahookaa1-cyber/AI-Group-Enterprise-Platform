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
class AuthorizedHTTPRetrieval:
    """Immutable, point-of-use D03 authority passed to the HTTP transport."""

    source_id: str
    source_version: int
    scope: Scope
    grant_id: str
    purpose: str
    origin: str
    path_prefix: str
    expires_at: str
    timeout_seconds: float
    max_response_bytes: int
    max_redirects: int
    max_url_length: int
    max_concurrency_per_source: int
    max_requests_per_minute: int
    allowed_content_types: tuple[str, ...]

    def __post_init__(self) -> None:
        if not all(isinstance(value, str) and value.strip() for value in (
            self.source_id, self.grant_id, self.purpose, self.origin,
            self.path_prefix, self.expires_at,
        )):
            raise ValueError("authorized retrieval identity and scope are required")
        if not isinstance(self.scope, Scope):
            raise TypeError("authorized retrieval requires exact Foundation scope")
        parsed_origin = _origin(self.origin)
        if parsed_origin is None or self.origin.rstrip("/") != self.origin:
            raise ValueError("authorized retrieval origin must be a canonical HTTPS origin")
        if not self.path_prefix.startswith("/") or "?" in self.path_prefix or "#" in self.path_prefix:
            raise ValueError("authorized retrieval path boundary must be an absolute path")
        if any(part in {".", ".."} for part in self.path_prefix.split("/")):
            raise ValueError("authorized retrieval path boundary cannot contain dot segments")
        if (
            self.timeout_seconds != AutomatedHTTPRetrievalProfileV1.TIMEOUT_SECONDS
            or self.max_response_bytes != AutomatedHTTPRetrievalProfileV1.MAX_RESPONSE_BYTES
            or self.max_redirects != AutomatedHTTPRetrievalProfileV1.MAX_REDIRECTS
            or self.max_url_length != AutomatedHTTPRetrievalProfileV1.MAX_URL_LENGTH
            or self.max_concurrency_per_source != AutomatedHTTPRetrievalProfileV1.MAX_CONCURRENCY_PER_SOURCE
            or not 1 <= self.max_requests_per_minute <= AutomatedHTTPRetrievalProfileV1.MAX_REQUESTS_PER_MINUTE
            or not self.allowed_content_types
            or any(item not in AutomatedHTTPRetrievalProfileV1.ALLOWED_CONTENT_TYPES for item in self.allowed_content_types)
        ):
            raise ValueError("authorized retrieval limits do not match profile v1")

    def allows_url(self, url: str) -> bool:
        if not isinstance(url, str) or len(url) > self.max_url_length:
            return False
        try:
            parsed = urlsplit(url)
            candidate_origin = _origin(url)
            path = parsed.path or "/"
        except (TypeError, ValueError):
            return False
        prefix = self.path_prefix.rstrip("/") or "/"
        return (
            candidate_origin == _origin(self.origin)
            and (path == prefix or path.startswith(prefix.rstrip("/") + "/"))
            and parsed.scheme == "https"
            and parsed.query == ""
            and parsed.fragment == ""
            and parsed.username is None
            and parsed.password is None
        )


def build_authorized_http_retrieval(
    grant: SourceRetrievalAuthorizationGrant,
    *,
    source_id: str,
    source_version: int,
    scope: Scope,
    purpose: str,
    request_url: str,
    now: str,
) -> AuthorizedHTTPRetrieval:
    """Evaluate the D03-issued grant and return transport-enforceable authority.

    Grant issuance is the D03 boundary for an approved, automated source. The
    consumer does not reconstruct source approval from caller-supplied metadata.
    """
    result = evaluate_source_retrieval_authorization(
        grant,
        source_id=source_id,
        source_version=source_version,
        scope=scope,
        purpose=purpose,
        request_url=request_url,
        now=now,
    )
    if result is not RetrievalAuthorizationDisposition.AUTHORIZED:
        raise PermissionError(f"D03 retrieval grant is not authorized: {result.value}")
    profile = AutomatedHTTPRetrievalProfileV1
    return AuthorizedHTTPRetrieval(
        source_id=grant.source_id,
        source_version=grant.source_version,
        scope=grant.scope,
        grant_id=grant.grant_id,
        purpose=purpose,
        origin=f"{urlsplit(grant.origin).scheme}://{urlsplit(grant.origin).netloc}",
        path_prefix=grant.path_prefix,
        expires_at=grant.expires_at,
        timeout_seconds=profile.TIMEOUT_SECONDS,
        max_response_bytes=profile.MAX_RESPONSE_BYTES,
        max_redirects=profile.MAX_REDIRECTS,
        max_url_length=profile.MAX_URL_LENGTH,
        max_concurrency_per_source=profile.MAX_CONCURRENCY_PER_SOURCE,
        max_requests_per_minute=profile.MAX_REQUESTS_PER_MINUTE,
        allowed_content_types=profile.ALLOWED_CONTENT_TYPES,
    )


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
