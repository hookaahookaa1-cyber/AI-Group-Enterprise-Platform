"""Offline-testable public URL policy primitives for website adapters.

Adapters must bind the validated DNS answer to the actual connection and repeat
validation for every redirect. This module does not perform HTTP requests.
"""
from __future__ import annotations

from dataclasses import dataclass
import ipaddress
from typing import Callable, Iterable
from urllib.parse import urlsplit, urlunsplit


class UnsafeWebsiteURLError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class WebsiteFetchLimits:
    timeout_seconds: float = 10.0
    max_response_bytes: int = 2_000_000
    max_decompressed_bytes: int = 5_000_000
    max_redirects: int = 5
    max_depth: int = 1

    def __post_init__(self) -> None:
        if self.timeout_seconds <= 0 or self.max_response_bytes <= 0:
            raise ValueError("timeout and response limits must be positive")
        if self.max_decompressed_bytes < self.max_response_bytes:
            raise ValueError("decompressed limit cannot be smaller than wire limit")
        if self.max_redirects < 0 or self.max_depth < 0:
            raise ValueError("redirect and depth limits cannot be negative")


Resolver = Callable[[str], Iterable[str]]


def _public_ip(value: str) -> bool:
    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise UnsafeWebsiteURLError("DNS resolver returned an invalid IP address") from exc
    return address.is_global


def validate_public_website_url(url: str, resolver: Resolver) -> str:
    """Return canonical URL only when syntax, port and every resolved IP are safe."""
    if not isinstance(url, str) or not url.strip():
        raise UnsafeWebsiteURLError("URL is required")
    try:
        parsed = urlsplit(url.strip())
        port = parsed.port
    except ValueError as exc:
        raise UnsafeWebsiteURLError("URL authority or port is invalid") from exc
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"}:
        raise UnsafeWebsiteURLError("only HTTP(S) URLs are supported")
    if not parsed.hostname or parsed.username is not None or parsed.password is not None:
        raise UnsafeWebsiteURLError("URL must have a host and cannot contain credentials")
    if parsed.fragment:
        parsed = parsed._replace(fragment="")
    effective_port = port or (443 if scheme == "https" else 80)
    if effective_port not in {80, 443}:
        raise UnsafeWebsiteURLError("non-standard destination ports are blocked")
    host = parsed.hostname.rstrip(".").lower()
    if not host or host == "localhost" or host.endswith(".localhost"):
        raise UnsafeWebsiteURLError("local hostnames are blocked")
    try:
        ipaddress.ip_address(host)
        addresses = (host,)
    except ValueError:
        addresses = tuple(resolver(host))
    if not addresses or any(not _public_ip(address) for address in addresses):
        raise UnsafeWebsiteURLError("host resolves to an empty or non-public address set")
    netloc = f"[{host}]" if ":" in host else host
    if port is not None:
        netloc = f"{netloc}:{port}"
    path = parsed.path or "/"
    return urlunsplit((scheme, netloc, path, parsed.query, ""))


def validate_redirect_chain(
    requested_url: str, redirect_urls: Iterable[str], resolver: Resolver,
    *, max_redirects: int = 5,
) -> tuple[str, ...]:
    """Validate each hop independently; adapters must connect to each validated IP."""
    hops = tuple(redirect_urls)
    if len(hops) > max_redirects:
        raise UnsafeWebsiteURLError("redirect limit exceeded")
    validated = [validate_public_website_url(requested_url, resolver)]
    for hop in hops:
        validated.append(validate_public_website_url(hop, resolver))
    return tuple(validated)
