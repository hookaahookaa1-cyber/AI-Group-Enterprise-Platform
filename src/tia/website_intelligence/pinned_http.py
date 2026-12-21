"""Pinned-IP, bounded HTTP transport for public website inspection.

Every redirect is treated as a new destination: DNS is resolved and validated
again, and the socket connects to one of those validated IPs rather than
resolving the hostname a second time. TLS still verifies the original hostname.
"""
from __future__ import annotations

from dataclasses import dataclass
from collections import deque
import http.client
import ipaddress
import socket
import ssl
import threading
import time
from queue import Empty, Queue
from typing import Callable, Iterable, Mapping
from urllib.parse import urljoin, urlsplit

from tia.research_integration.authorized_http import AuthorizedHTTPRetrieval

from .url_policy import (
    UnsafeWebsiteURLError,
    WebsiteFetchLimits,
    validate_public_website_url,
)


class WebsiteFetchError(RuntimeError):
    """A bounded public website fetch failed closed."""


@dataclass(frozen=True, slots=True)
class WebsiteFetchResponse:
    requested_url: str
    final_url: str
    status_code: int
    content_type: str
    body: bytes
    redirect_chain: tuple[str, ...]
    connected_ip: str


def resolve_public_host(host: str) -> tuple[str, ...]:
    """Resolve all A/AAAA answers; policy rejects the whole set if any is unsafe."""
    try:
        answers = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise WebsiteFetchError("website hostname could not be resolved") from exc
    return tuple(dict.fromkeys(item[4][0] for item in answers))


class _PinnedHTTPConnection(http.client.HTTPConnection):
    def __init__(self, host: str, port: int, pinned_ip: str, timeout: float):
        super().__init__(host, port=port, timeout=timeout)
        self._pinned_ip = pinned_ip

    def connect(self) -> None:
        self.sock = socket.create_connection(
            (self._pinned_ip, self.port), self.timeout, self.source_address,
        )


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(
        self, host: str, port: int, pinned_ip: str, timeout: float,
        context: ssl.SSLContext,
    ):
        super().__init__(host, port=port, timeout=timeout, context=context)
        self._pinned_ip = pinned_ip

    def connect(self) -> None:
        raw = socket.create_connection(
            (self._pinned_ip, self.port), self.timeout, self.source_address,
        )
        try:
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except Exception:
            raw.close()
            raise


class PinnedWebsiteHTTPFetcher:
    """Fetch HTML without proxy use, unpinned DNS, automatic redirects or unbounded reads."""

    REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})
    _resolver_slots = threading.BoundedSemaphore(8)

    def __init__(
        self, *, limits: WebsiteFetchLimits | None = None,
        resolver: Callable[[str], Iterable[str]] = resolve_public_host,
        ssl_context: ssl.SSLContext | None = None,
    ) -> None:
        self.limits = limits or WebsiteFetchLimits()
        self.resolver = resolver
        self.ssl_context = ssl_context or ssl.create_default_context()
        self._request_context = threading.local()
        self._source_lock = threading.Lock()
        self._source_active: dict[str, int] = {}
        self._source_requests: dict[str, deque[float]] = {}

    def _resolve(self, host: str, deadline: float) -> tuple[str, ...]:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not self._resolver_slots.acquire(timeout=max(remaining, 0)):
            raise WebsiteFetchError("website DNS resolution exceeded its time limit")
        result: Queue[tuple[bool, object]] = Queue(maxsize=1)

        def resolve() -> None:
            try:
                result.put((True, tuple(self.resolver(host))))
            except Exception as exc:
                result.put((False, exc))
            finally:
                self._resolver_slots.release()

        threading.Thread(target=resolve, daemon=True).start()
        try:
            succeeded, value = result.get(timeout=max(deadline - time.monotonic(), 0))
        except Empty as exc:
            raise WebsiteFetchError("website DNS resolution exceeded its time limit") from exc
        if not succeeded:
            if isinstance(value, OSError):
                raise WebsiteFetchError("website hostname could not be resolved") from value
            raise WebsiteFetchError("website hostname could not be resolved") from value
        if not isinstance(value, tuple) or any(not isinstance(address, str) for address in value):
            raise WebsiteFetchError("website DNS resolver returned an invalid answer set")
        return value

    def _request_once(
        self, url: str, pinned_ip: str, *, deadline: float,
    ) -> tuple[int, Mapping[str, str], bytes]:
        parsed = urlsplit(url)
        host = parsed.hostname
        if host is None:
            raise WebsiteFetchError("validated URL has no hostname")
        timeout = deadline - time.monotonic()
        if timeout <= 0:
            raise WebsiteFetchError("website fetch exceeded its time limit")
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        connection_type = _PinnedHTTPSConnection if parsed.scheme == "https" else _PinnedHTTPConnection
        if parsed.scheme == "https":
            connection = connection_type(
                host, port, pinned_ip, timeout, self.ssl_context,
            )
        else:
            connection = connection_type(host, port, pinned_ip, timeout)
        target = parsed.path or "/"
        if parsed.query:
            target += "?" + parsed.query
        authority = f"[{host}]" if ":" in host else host
        if parsed.port is not None:
            authority += f":{parsed.port}"
        try:
            connection.connect()
            timeout = deadline - time.monotonic()
            if timeout <= 0:
                raise WebsiteFetchError("website fetch exceeded its time limit")
            if connection.sock is not None:
                connection.sock.settimeout(timeout)
            connection.request(
                "GET", target,
                headers={
                    "Host": authority,
                    "Connection": "close",
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Encoding": "identity",
                    "User-Agent": "TIA-Public-Website-Inspector/1.0",
                },
            )
            timeout = deadline - time.monotonic()
            if timeout <= 0:
                raise WebsiteFetchError("website fetch exceeded its time limit")
            if connection.sock is not None:
                connection.sock.settimeout(timeout)
            response = connection.getresponse()
            headers = {key.lower(): value for key, value in response.getheaders()}
            if response.status in self.REDIRECT_STATUSES:
                return response.status, headers, b""
            max_response_bytes = getattr(self._request_context, "max_response_bytes", self.limits.max_response_bytes)
            length = headers.get("content-length")
            if length is not None:
                try:
                    if int(length) > max_response_bytes:
                        raise WebsiteFetchError("website response exceeds configured size limit")
                except ValueError as exc:
                    raise WebsiteFetchError("website returned an invalid content length") from exc
            chunks: list[bytes] = []
            size = 0
            while True:
                timeout = deadline - time.monotonic()
                if timeout <= 0:
                    raise WebsiteFetchError("website fetch exceeded its time limit")
                if connection.sock is not None:
                    connection.sock.settimeout(timeout)
                chunk = response.read1(min(65536, max_response_bytes + 1 - size))
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
                if size > max_response_bytes:
                    raise WebsiteFetchError("website response exceeds configured size limit")
            return response.status, headers, b"".join(chunks)
        except (OSError, http.client.HTTPException, ssl.SSLError) as exc:
            raise WebsiteFetchError("website request failed") from exc
        finally:
            connection.close()

    def fetch(self, url: str, *, authorization: AuthorizedHTTPRetrieval | None = None) -> WebsiteFetchResponse:
        if authorization is not None:
            if not isinstance(authorization, AuthorizedHTTPRetrieval):
                raise TypeError("typed D03 AuthorizedHTTPRetrieval is required")
            if url != authorization.request_url:
                raise WebsiteFetchError("fetch URL does not match the exact D03-authorized request URL")
            authorization.require_allowed_url(url)
            now = time.monotonic()
            with self._source_lock:
                recent = self._source_requests.setdefault(authorization.source_id, deque())
                while recent and now - recent[0] >= 60.0:
                    recent.popleft()
                if self._source_active.get(authorization.source_id, 0) >= 1:
                    raise WebsiteFetchError("D03 per-source concurrency limit exceeded")
                if len(recent) >= authorization.rate_limit_per_minute:
                    raise WebsiteFetchError("D03 per-source request rate limit exceeded")
                self._source_active[authorization.source_id] = 1
                recent.append(now)
            previous_limit = getattr(self._request_context, "max_response_bytes", None)
            self._request_context.max_response_bytes = min(
                self.limits.max_response_bytes, authorization.max_response_bytes,
            )
            try:
                return self._fetch_authorized(url, authorization)
            finally:
                if previous_limit is None:
                    try:
                        del self._request_context.max_response_bytes
                    except AttributeError:
                        pass
                else:
                    self._request_context.max_response_bytes = previous_limit
                with self._source_lock:
                    self._source_active[authorization.source_id] = 0
        return self._fetch_authorized(url, None)

    def _fetch_authorized(
        self, url: str, authorization: AuthorizedHTTPRetrieval | None,
    ) -> WebsiteFetchResponse:
        requested = url
        current = url
        redirects: list[str] = []
        connected_ip = ""
        timeout_seconds = min(
            self.limits.timeout_seconds,
            authorization.timeout_seconds if authorization is not None else self.limits.timeout_seconds,
        )
        max_redirects = min(
            self.limits.max_redirects,
            authorization.max_redirects if authorization is not None else self.limits.max_redirects,
        )
        deadline = time.monotonic() + timeout_seconds
        for hop in range(max_redirects + 1):
            if time.monotonic() >= deadline:
                raise WebsiteFetchError("website fetch exceeded its time limit")
            resolver = lambda host: self._resolve(host, deadline)
            if authorization is not None:
                authorization.require_allowed_url(current)
            current = validate_public_website_url(current, resolver)
            parsed = urlsplit(current)
            try:
                literal = ipaddress.ip_address(parsed.hostname or "")
                addresses = (str(literal),)
            except ValueError:
                addresses = self._resolve(parsed.hostname or "", deadline)
            # Re-validate the exact answer set used to choose the pinned socket IP.
            validate_public_website_url(current, lambda _host: addresses)
            if not addresses:
                raise UnsafeWebsiteURLError("website hostname has no public address")
            connected_ip = str(ipaddress.ip_address(addresses[0]))
            status, headers, body = self._request_once(
                current, connected_ip, deadline=deadline,
            )
            if status in self.REDIRECT_STATUSES:
                location = headers.get("location")
                if not location:
                    raise WebsiteFetchError("redirect response has no Location header")
                if hop >= max_redirects:
                    raise UnsafeWebsiteURLError("redirect limit exceeded")
                destination = urljoin(current, location)
                if authorization is not None:
                    authorization.require_allowed_url(destination)
                # Validate before following; next loop resolves and pins that hop.
                validate_public_website_url(destination, resolver)
                redirects.append(destination)
                current = destination
                continue
            if status != 200:
                raise WebsiteFetchError(f"website returned HTTP status {status}")
            content_type = headers.get("content-type", "").split(";", 1)[0].strip().lower()
            allowed_types = authorization.allowed_content_types if authorization is not None else ("text/html", "application/xhtml+xml")
            if content_type not in allowed_types:
                raise WebsiteFetchError("website response is not HTML")
            if headers.get("content-encoding", "identity").lower() not in {"", "identity"}:
                raise WebsiteFetchError("compressed website responses are not accepted")
            return WebsiteFetchResponse(
                requested_url=requested,
                final_url=current,
                status_code=status,
                content_type=content_type,
                body=body,
                redirect_chain=tuple(redirects),
                connected_ip=connected_ip,
            )
        raise UnsafeWebsiteURLError("redirect limit exceeded")
