"""Offline-testable public URL policy primitives for website adapters.

Adapters must bind the validated DNS answer to the actual connection and repeat
validation for every redirect. This module does not perform HTTP requests.
"""
from __future__ import annotations

from dataclasses import dataclass
import ipaddress
import math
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
        if (
            not isinstance(self.timeout_seconds, (int, float))
            or isinstance(self.timeout_seconds, bool)
            or not math.isfinite(self.timeout_seconds)
            or self.timeout_seconds <= 0
            or isinstance(self.max_response_bytes, bool)
            or not isinstance(self.max_response_bytes, int)
            or self.max_response_bytes <= 0
        ):
            raise ValueError("timeout and response limits must be positive")
        if (
            isinstance(self.max_decompressed_bytes, bool)
            or not isinstance(self.max_decompressed_bytes, int)
            or self.max_decompressed_bytes < self.max_response_bytes
        ):
            raise ValueError("decompressed limit cannot be smaller than wire limit")
        if (
            isinstance(self.max_redirects, bool)
            or not isinstance(self.max_redirects, int)
            or isinstance(self.max_depth, bool)
            or not isinstance(self.max_depth, int)
            or self.max_redirects < 0
            or self.max_depth < 0
        ):
            raise ValueError("redirect and depth limits cannot be negative")


Resolver = Callable[[str], Iterable[str]]

_NON_PUBLIC_NETWORKS = tuple(ipaddress.ip_network(network) for network in (
    "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8",
    "169.254.0.0/16", "172.16.0.0/12", "192.0.0.0/24", "192.0.2.0/24",
    "192.88.99.0/24", "192.168.0.0/16", "198.18.0.0/15",
    "198.51.100.0/24", "203.0.113.0/24", "224.0.0.0/4", "240.0.0.0/4",
    "::/128", "::1/128", "::ffff:0:0/96", "64:ff9b::/96",
    "64:ff9b:1::/48", "100::/64", "2001::/23", "2001:db8::/32",
    "2002::/16", "fc00::/7", "fe80::/10", "ff00::/8",
))


def _public_ip(value: str) -> bool:
    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise UnsafeWebsiteURLError("DNS resolver returned an invalid IP address") from exc
    if any(
        address.version == network.version and address in network
        for network in _NON_PUBLIC_NETWORKS
    ):
        return False
    return (
        address.is_global
        and not address.is_private
        and not address.is_reserved
        and not address.is_loopback
        and not address.is_link_local
        and not address.is_multicast
        and not address.is_unspecified
        and not (isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None)
        and not getattr(address, "scope_id", None)
    )


def validate_public_website_url(url: str, resolver: Resolver) -> str:
    """Return canonical URL only when syntax, port and every resolved IP are safe."""
    if not isinstance(url, str) or not url.strip():
        raise UnsafeWebsiteURLError("URL is required")
    if any(ord(char) < 32 or ord(char) == 127 for char in url):
        raise UnsafeWebsiteURLError("URL contains control characters")
    if len(url) > 2048:
        raise UnsafeWebsiteURLError("URL exceeds the configured length limit")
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
    if not host or "%" in host or host == "localhost" or host.endswith(".localhost"):
        raise UnsafeWebsiteURLError("local hostnames are blocked")
    try:
        ipaddress.ip_address(host)
        addresses = (host,)
    except ValueError:
        try:
            addresses = tuple(resolver(host))
        except UnsafeWebsiteURLError:
            raise
        except OSError as exc:
            raise UnsafeWebsiteURLError("website hostname could not be resolved") from exc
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
