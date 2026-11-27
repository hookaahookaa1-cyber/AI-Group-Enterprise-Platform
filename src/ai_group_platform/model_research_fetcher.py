"""Bounded HTTPS fetcher for explicitly allowlisted public model research sources.

No credentials, provider inference calls, general-purpose crawling, or raw
source-body persistence are supported by this adapter.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from typing import Callable, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from uuid import uuid4
from urllib.request import (
    HTTPRedirectHandler,
    Request,
    build_opener,
)

from .model_research_sources import (
    ModelResearchObservation,
    ModelResearchSource,
    ObservationOutcome,
)


class SourceRedirectRejected(RuntimeError):
    pass


class _AllowlistedRedirectHandler(HTTPRedirectHandler):
    def __init__(self, allowed_hosts: frozenset[str]) -> None:
        super().__init__()
        self.allowed_hosts = allowed_hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urlparse(newurl)
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or host not in self.allowed_hosts or parsed.port not in (None, 443) or parsed.username or parsed.password:
            raise SourceRedirectRejected("redirect target is outside the HTTPS host allowlist")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class OfficialModelSourceFetcher:
    """Fetch public documentation pages with bounded, conditional HTTPS requests."""

    ACCEPTED_CONTENT_TYPES = frozenset({
        "text/html",
        "text/plain",
        "text/markdown",
        "application/json",
    })

    def __init__(
        self,
        *,
        allowed_hosts: set[str] | frozenset[str],
        timeout_seconds: float = 10.0,
        max_response_bytes: int = 2_000_000,
        transport: Callable | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        hosts = frozenset(
            host.strip().lower() for host in allowed_hosts
            if isinstance(host, str) and host.strip()
        )
        if not hosts:
            raise ValueError("an explicit HTTPS host allowlist is required")
        if timeout_seconds <= 0 or timeout_seconds > 60:
            raise ValueError("timeout_seconds must be greater than 0 and <=60")
        if isinstance(max_response_bytes, bool) or not isinstance(max_response_bytes, int) or not 1024 <= max_response_bytes <= 10_000_000:
            raise ValueError("max_response_bytes must be between 1 KiB and 10 MB")
        self.allowed_hosts = hosts
        self.timeout_seconds = float(timeout_seconds)
        self.max_response_bytes = max_response_bytes
        self.transport = transport
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    @staticmethod
    def _header(headers: Mapping[str, object], name: str) -> str | None:
        for key, value in headers.items():
            if str(key).lower() == name.lower() and isinstance(value, str):
                return value[:500]
        return None

    def _request(self, url: str, headers: dict[str, str]):
        request = Request(url, headers=headers, method="GET")
        opener = build_opener(_AllowlistedRedirectHandler(self.allowed_hosts))
        try:
            with opener.open(request, timeout=self.timeout_seconds) as response:
                body = response.read(self.max_response_bytes + 1)
                return int(response.status), dict(response.headers.items()), body
        except HTTPError as exc:
            body = b"" if exc.code == 304 else exc.read(self.max_response_bytes + 1)
            return int(exc.code), dict(exc.headers.items()) if exc.headers else {}, body

    def _failure(
        self, source: ModelResearchSource, checked_at: datetime, retrieved_at: datetime,
        failure_code: str, *, http_status: int | None = None,
    ) -> ModelResearchObservation:
        return ModelResearchObservation(
            observation_id=f"source-check:{source.source_id}:{uuid4().hex}",
            source_id=source.source_id,
            checked_at=checked_at,
            retrieved_at=retrieved_at,
            outcome=ObservationOutcome.FAILED,
            http_status=http_status,
            failure_code=failure_code,
        )

    def __call__(
        self,
        source: ModelResearchSource,
        previous_success: ModelResearchObservation | None,
    ) -> ModelResearchObservation:
        if not isinstance(source, ModelResearchSource):
            raise TypeError("source must be a ModelResearchSource")
        checked_at = self.clock()
        parsed = urlparse(source.url)
        host = (parsed.hostname or "").lower()
        if not source.enabled:
            raise ValueError("disabled model research sources cannot be fetched")
        if parsed.scheme != "https" or host not in self.allowed_hosts or parsed.port not in (None, 443) or parsed.username or parsed.password:
            return self._failure(
                source, checked_at, self.clock(), "SOURCE_HOST_NOT_ALLOWLISTED"
            )

        headers = {
            "Accept": "text/html, application/json, text/plain, text/markdown;q=0.9",
            "User-Agent": "AI-Group-Official-Model-Research/1.0",
        }
        if previous_success is not None:
            if previous_success.etag:
                headers["If-None-Match"] = previous_success.etag
            if previous_success.last_modified:
                headers["If-Modified-Since"] = previous_success.last_modified

        try:
            if self.transport is None:
                status, response_headers, body = self._request(source.url, headers)
            else:
                status, response_headers, body = self.transport(
                    source.url, headers, self.timeout_seconds
                )
        except SourceRedirectRejected:
            return self._failure(source, checked_at, self.clock(), "REDIRECT_NOT_ALLOWLISTED")
        except (URLError, TimeoutError, OSError):
            return self._failure(source, checked_at, self.clock(), "NETWORK_ERROR")
        except Exception:
            return self._failure(source, checked_at, self.clock(), "FETCH_ERROR")

        retrieved_at = self.clock()
        if not isinstance(status, int) or isinstance(status, bool) or not isinstance(response_headers, Mapping) or not isinstance(body, bytes):
            return self._failure(source, checked_at, retrieved_at, "INVALID_TRANSPORT_RESPONSE")
        etag = self._header(response_headers, "etag")
        last_modified = self._header(response_headers, "last-modified")

        if status == 304:
            if previous_success is None:
                return self._failure(source, checked_at, retrieved_at, "UNEXPECTED_NOT_MODIFIED", http_status=304)
            etag = etag or previous_success.etag
            last_modified = last_modified or previous_success.last_modified
            if not etag and not last_modified:
                return self._failure(source, checked_at, retrieved_at, "MISSING_CACHE_VALIDATOR", http_status=304)
            return ModelResearchObservation(
                observation_id=f"source-check:{source.source_id}:{uuid4().hex}",
                source_id=source.source_id,
                checked_at=checked_at,
                retrieved_at=retrieved_at,
                outcome=ObservationOutcome.NOT_MODIFIED,
                http_status=304,
                etag=etag,
                last_modified=last_modified,
                source_revision=etag or last_modified,
                facts={"not_modified": True},
            )

        if not 200 <= status < 300:
            return self._failure(
                source, checked_at, retrieved_at, f"HTTP_{status}", http_status=status
            )
        if len(body) > self.max_response_bytes:
            return self._failure(
                source, checked_at, retrieved_at, "RESPONSE_TOO_LARGE", http_status=status
            )
        content_type = self._header(response_headers, "content-type")
        media_type = content_type.split(";", 1)[0].strip().lower() if content_type else ""
        if media_type not in self.ACCEPTED_CONTENT_TYPES:
            return self._failure(
                source, checked_at, retrieved_at, "UNSUPPORTED_CONTENT_TYPE", http_status=status
            )

        digest = sha256(body).hexdigest()
        return ModelResearchObservation(
            observation_id=f"source-check:{source.source_id}:{uuid4().hex}",
            source_id=source.source_id,
            checked_at=checked_at,
            retrieved_at=retrieved_at,
            outcome=ObservationOutcome.SUCCESS,
            http_status=status,
            etag=etag,
            last_modified=last_modified,
            content_sha256=digest,
            source_revision=etag or last_modified or digest,
            facts={
                "content_type": media_type,
                "bytes_received": len(body),
            },
        )
