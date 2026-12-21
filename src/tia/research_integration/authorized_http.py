"""Immutable D03 authorization context for one bounded HTTPS retrieval."""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

from group_foundation.models import Scope
from group_operating_systems.research.retrieval_policy import (
    RetrievalAuthorizationDisposition,
    SourceRetrievalAuthorizationGrant,
    evaluate_source_retrieval_authorization,
)


@dataclass(frozen=True, slots=True)
class AuthorizedHTTPRetrieval:
    """Point-in-time, single-request authorization passed into the HTTP transport."""

    source_id: str
    source_version: int
    grant_id: str
    scope: Scope
    purpose: str
    request_url: str
    approved_origin: tuple[str, str, int]
    path_prefix: str
    rate_limit_per_minute: int = 10
    timeout_seconds: float = 10.0
    max_response_bytes: int = 2_000_000
    max_redirects: int = 3
    max_depth: int = 1
    max_url_length: int = 2048
    allowed_content_types: tuple[str, ...] = ("text/html", "application/xhtml+xml")

    def __post_init__(self) -> None:
        if not isinstance(self.scope, Scope):
            raise TypeError("exact Foundation scope is required")
        for name in ("source_id", "grant_id", "purpose", "request_url", "path_prefix"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if not 1 <= self.rate_limit_per_minute <= 10:
            raise ValueError("D03 source rate limit must be between 1 and 10 requests per minute")
        if self.timeout_seconds != 10.0 or self.max_response_bytes != 2_000_000:
            raise ValueError("D03 HTTP v1 transport limits cannot be relaxed")
        if self.max_redirects != 3 or self.max_depth != 1 or self.max_url_length != 2048:
            raise ValueError("D03 HTTP v1 redirect/depth/URL limits cannot be relaxed")
        self.require_allowed_url(self.request_url)

    @staticmethod
    def _parse_https_url(url: str) -> tuple[tuple[str, str, int], str]:
        if not isinstance(url, str) or not url or len(url) > 2048:
            raise PermissionError("D03 URL is empty or exceeds the v1 length limit")
        try:
            parsed = urlsplit(url)
            port = parsed.port
        except ValueError as exc:
            raise PermissionError("D03 URL authority is invalid") from exc
        if (
            parsed.scheme.lower() != "https" or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or port not in (None, 443) or parsed.fragment
            or "%" in parsed.path or "\\" in parsed.path
            or any(part in {".", ".."} for part in parsed.path.split("/"))
        ):
            raise PermissionError("D03 automated retrieval requires a canonical HTTPS URL")
        host = parsed.hostname.encode("idna").decode("ascii").lower().rstrip(".")
        if not host:
            raise PermissionError("D03 URL hostname is invalid")
        return (("https", host, 443), parsed.path or "/")

    def require_allowed_url(self, url: str) -> None:
        origin, path = self._parse_https_url(url)
        if origin != self.approved_origin:
            raise PermissionError("D03 redirect must remain on the exact approved origin")
        prefix = self.path_prefix.rstrip("/") or "/"
        if prefix != "/" and not (path == prefix or path.startswith(prefix + "/")):
            raise PermissionError("D03 redirect escaped the approved source path boundary")


def authorize_grant_for_http_fetch(
    grant: SourceRetrievalAuthorizationGrant,
    *,
    source_id: str,
    source_version: int,
    scope: Scope,
    purpose: str,
    request_url: str,
    now: str,
    rate_limit_per_minute: int = 10,
) -> AuthorizedHTTPRetrieval:
    """Evaluate the exact D03 grant and mint a typed, request-bound transport policy."""
    if not isinstance(grant, SourceRetrievalAuthorizationGrant):
        raise TypeError("exact D03 SourceRetrievalAuthorizationGrant is required")
    if (
        grant.source_id != source_id or grant.source_version != source_version
        or grant.scope != scope or grant.purpose != purpose
    ):
        raise PermissionError("D03 grant identity, version, scope or purpose mismatch")
    if isinstance(rate_limit_per_minute, bool) or not isinstance(rate_limit_per_minute, int):
        raise ValueError("source rate limit must be an integer")
    effective_rate = min(rate_limit_per_minute, 10)
    if effective_rate < 1:
        raise ValueError("source rate limit must be positive")
    disposition = evaluate_source_retrieval_authorization(
        grant,
        source_id=source_id,
        source_version=source_version,
        scope=scope,
        purpose=purpose,
        request_url=request_url,
        now=now,
    )
    if disposition is not RetrievalAuthorizationDisposition.AUTHORIZED:
        raise PermissionError(f"D03 retrieval grant is not authorized: {disposition.value}")
    origin, _ = AuthorizedHTTPRetrieval._parse_https_url(grant.origin.rstrip("/") + "/")
    parsed_grant_path = urlsplit(grant.path_prefix).path if "://" in grant.path_prefix else grant.path_prefix
    return AuthorizedHTTPRetrieval(
        source_id=source_id,
        source_version=source_version,
        grant_id=grant.grant_id,
        scope=scope,
        purpose=purpose,
        request_url=request_url,
        approved_origin=origin,
        path_prefix=parsed_grant_path or "/",
        rate_limit_per_minute=effective_rate,
    )
