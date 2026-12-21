"""Deterministic tests for pinned-IP website transport; no live network calls."""
from tia.website_intelligence.postgres_retrieval_limiter import (
    InMemoryRetrievalReservationLimiter, RetrievalLimitExceeded,
)

import unittest
import time
from unittest.mock import Mock, patch
from group_foundation.models import Scope
from tia.research_integration.source_retrieval_contracts import AuthorizedHTTPRetrieval, AutomatedHTTPRetrievalProfileV1

from tia.website_intelligence.pinned_http import (
    PinnedWebsiteHTTPFetcher, WebsiteFetchError, _PinnedHTTPConnection,
    _PinnedHTTPSConnection,
)
from tia.website_intelligence.url_policy import (
    UnsafeWebsiteURLError, WebsiteFetchLimits, validate_public_website_url,
)


PUBLIC_IP = "93.184.216.34"



def authorization(*, source_id="SRC-PINNED-TEST", path_prefix="/public", expires_at="2030-01-01T00:00:00Z"):
    profile = AutomatedHTTPRetrievalProfileV1
    return AuthorizedHTTPRetrieval(
        source_id=source_id, source_version=1,
        scope=Scope("GRP-TEST", business_id="BUS-TEST"),
        grant_id=f"GRANT-{source_id}", purpose="tia.website.inspect",
        origin="https://example.com", path_prefix=path_prefix,
        expires_at=expires_at,
        timeout_seconds=profile.TIMEOUT_SECONDS,
        max_response_bytes=profile.MAX_RESPONSE_BYTES,
        max_redirects=profile.MAX_REDIRECTS,
        max_url_length=profile.MAX_URL_LENGTH,
        max_concurrency_per_source=profile.MAX_CONCURRENCY_PER_SOURCE,
        max_requests_per_minute=profile.MAX_REQUESTS_PER_MINUTE,
        allowed_content_types=profile.ALLOWED_CONTENT_TYPES,
    )


class PinnedWebsiteHTTPTests(unittest.TestCase):

    def test_d03_transport_requires_global_and_source_specific_activation(self):
        policy = authorization(source_id="SRC-GATE-TEST")
        calls = []
        fetcher = PinnedWebsiteHTTPFetcher(resolver=lambda _host: (PUBLIC_IP,))
        fetcher._request_once = lambda url, ip, *, deadline: (
            calls.append(url) or (200, {"content-type": "text/html"}, b"ok")
        )
        with self.assertRaisesRegex(WebsiteFetchError, "typed D03 authorization"):
            fetcher.fetch("https://example.com/public/item")
        with self.assertRaisesRegex(WebsiteFetchError, "activation gate is disabled"):
            fetcher.fetch("https://example.com/public/item", authorization=policy)
        self.assertEqual(calls, [])

        source_not_activated = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: (PUBLIC_IP,), automated_retrieval_enabled=True,
            activated_source_ids={"SRC-OTHER"}, retrieval_limiter=InMemoryRetrievalReservationLimiter(),
        )
        source_not_activated._request_once = fetcher._request_once
        with self.assertRaisesRegex(WebsiteFetchError, "no explicit automated retrieval activation"):
            source_not_activated.fetch("https://example.com/public/item", authorization=policy)
        self.assertEqual(calls, [])

        activated = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: (PUBLIC_IP,), automated_retrieval_enabled=True,
            activated_source_ids={"SRC-GATE-TEST"}, retrieval_limiter=InMemoryRetrievalReservationLimiter(),
        )
        activated._request_once = fetcher._request_once
        response = activated.fetch("https://example.com/public/item", authorization=policy)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(calls, ["https://example.com/public/item"])

    def test_automated_retrieval_requires_shared_limiter(self):
        with self.assertRaisesRegex(ValueError, "shared retrieval limiter"):
            PinnedWebsiteHTTPFetcher(
                automated_retrieval_enabled=True,
                activated_source_ids={"SRC-REQUIRES-LIMITER"},
            )

    def test_in_memory_limiter_enforces_rate_and_concurrency_for_tests(self):
        now = [100.0]
        limiter = InMemoryRetrievalReservationLimiter(clock=lambda: now[0])
        first = limiter.reserve(
            "SRC-LIMITER-TEST", max_concurrency=1, max_requests_per_minute=2,
        )
        with self.assertRaisesRegex(RetrievalLimitExceeded, "concurrency limit"):
            limiter.reserve(
                "SRC-LIMITER-TEST", max_concurrency=1, max_requests_per_minute=2,
            )
        limiter.release("SRC-LIMITER-TEST", first)
        second = limiter.reserve(
            "SRC-LIMITER-TEST", max_concurrency=1, max_requests_per_minute=2,
        )
        limiter.release("SRC-LIMITER-TEST", second)
        with self.assertRaisesRegex(RetrievalLimitExceeded, "rate limit"):
            limiter.reserve(
                "SRC-LIMITER-TEST", max_concurrency=1, max_requests_per_minute=2,
            )
        now[0] += 61
        third = limiter.reserve(
            "SRC-LIMITER-TEST", max_concurrency=1, max_requests_per_minute=2,
        )
        limiter.release("SRC-LIMITER-TEST", third)

    def test_d03_authorization_round_trips_through_json_compatible_payload(self):
        policy = authorization(source_id="SRC-PAYLOAD-TEST")
        restored = AuthorizedHTTPRetrieval.from_payload(policy.to_payload())
        self.assertEqual(restored, policy)
        tampered = policy.to_payload()
        tampered["unexpected"] = "field"
        with self.assertRaisesRegex(ValueError, "invalid shape"):
            AuthorizedHTTPRetrieval.from_payload(tampered)

    def test_d03_authorization_rejects_http_and_urls_outside_exact_path_boundary(self):
        policy = authorization()
        self.assertFalse(policy.allows_url("http://example.com/public/item"))
        self.assertFalse(policy.allows_url("https://example.com/private/item"))
        self.assertFalse(policy.allows_url("https://example.com/publicity/item"))
        self.assertFalse(policy.allows_url("https://example.com/public/%2e%2e/private"))
        self.assertFalse(policy.allows_url("https://example.com/public/../private"))
        self.assertTrue(policy.allows_url("https://example.com/public/item"))

    def test_d03_redirect_cannot_escape_approved_path_boundary(self):
        fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: (PUBLIC_IP,), automated_retrieval_enabled=True,
            activated_source_ids={"SRC-REDIRECT-TEST"}, retrieval_limiter=InMemoryRetrievalReservationLimiter(),
        )
        calls = []
        fetcher._request_once = lambda url, ip, *, deadline: (
            calls.append(url) or (302, {"location": "/private/item"}, b"")
        )
        with self.assertRaises(UnsafeWebsiteURLError):
            fetcher.fetch(
                "https://example.com/public/start",
                authorization=authorization(source_id="SRC-REDIRECT-TEST"),
            )
        self.assertEqual(calls, ["https://example.com/public/start"])

    def test_d03_authorization_expiry_is_rechecked_at_transport_entry(self):
        fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: (PUBLIC_IP,), automated_retrieval_enabled=True,
            activated_source_ids={"SRC-EXPIRED-TEST"}, retrieval_limiter=InMemoryRetrievalReservationLimiter(),
        )
        calls = []
        fetcher._request_once = lambda url, ip, *, deadline: (
            calls.append(url) or (200, {"content-type": "text/html"}, b"ok")
        )
        with self.assertRaisesRegex(WebsiteFetchError, "has expired"):
            fetcher.fetch(
                "https://example.com/public/item",
                authorization=authorization(
                    source_id="SRC-EXPIRED-TEST", expires_at="2020-01-01T00:00:00Z",
                ),
            )
        self.assertEqual(calls, [])

    def test_d03_per_source_rate_limit_is_enforced_before_network_call(self):
        fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: (PUBLIC_IP,), automated_retrieval_enabled=True,
            activated_source_ids={"SRC-RATE-TEST"}, retrieval_limiter=InMemoryRetrievalReservationLimiter(),
        )
        calls = []
        fetcher._request_once = lambda url, ip, *, deadline: (
            calls.append(url) or (200, {"content-type": "text/html"}, b"ok")
        )
        policy = authorization(source_id="SRC-RATE-TEST")
        for _ in range(AutomatedHTTPRetrievalProfileV1.MAX_REQUESTS_PER_MINUTE):
            fetcher.fetch("https://example.com/public/item", authorization=policy)
        with self.assertRaisesRegex(WebsiteFetchError, "rate limit"):
            fetcher.fetch("https://example.com/public/item", authorization=policy)
        self.assertEqual(len(calls), AutomatedHTTPRetrievalProfileV1.MAX_REQUESTS_PER_MINUTE)

    def test_each_redirect_is_resolved_and_connected_to_that_validated_ip(self):
        resolver = Mock(return_value=(PUBLIC_IP,))
        fetcher = PinnedWebsiteHTTPFetcher(resolver=resolver)
        requests = []

        def request_once(url, pinned_ip, *, deadline):
            requests.append((url, pinned_ip))
            if len(requests) == 1:
                return 302, {"location": "/about"}, b""
            return 200, {"content-type": "text/html; charset=utf-8"}, b"<html>ok</html>"

        fetcher._request_once = request_once
        result = fetcher._fetch("https://example.com")
        self.assertEqual(result.final_url, "https://example.com/about")
        self.assertEqual(result.redirect_chain, ("https://example.com/about",))
        self.assertEqual(result.connected_ip, PUBLIC_IP)
        self.assertEqual(requests, [
            ("https://example.com/", PUBLIC_IP),
            ("https://example.com/about", PUBLIC_IP),
        ])
        self.assertGreaterEqual(resolver.call_count, 2)

    def test_redirect_to_private_address_is_blocked_before_second_request(self):
        def resolver(host):
            return ("127.0.0.1",) if host == "internal.example" else (PUBLIC_IP,)

        fetcher = PinnedWebsiteHTTPFetcher(resolver=resolver)
        calls = []

        def request_once(url, pinned_ip, *, deadline):
            calls.append((url, pinned_ip))
            return 302, {"location": "http://internal.example/admin"}, b""

        fetcher._request_once = request_once
        with self.assertRaises(UnsafeWebsiteURLError):
            fetcher._fetch("https://example.com")
        self.assertEqual(len(calls), 1)

    def test_redirect_count_is_bounded(self):
        fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: (PUBLIC_IP,),
            limits=WebsiteFetchLimits(max_redirects=1),
        )
        fetcher._request_once = lambda url, ip, *, deadline: (
            302, {"location": "/next"}, b"",
        )
        with self.assertRaises(UnsafeWebsiteURLError):
            fetcher._fetch("https://example.com")

    def test_dns_rebinding_between_validation_and_pin_fails_closed(self):
        answers = iter(((PUBLIC_IP,), ("10.0.0.7",)))
        resolver = Mock(side_effect=lambda _host: next(answers))
        fetcher = PinnedWebsiteHTTPFetcher(resolver=resolver)
        requests = []
        fetcher._request_once = lambda url, ip, *, deadline: requests.append((url, ip))
        with self.assertRaises(UnsafeWebsiteURLError):
            fetcher._fetch("https://example.com")
        self.assertEqual(requests, [])

    def test_public_https_fetch_uses_verified_public_address(self):
        fetcher = PinnedWebsiteHTTPFetcher(resolver=lambda _host: (PUBLIC_IP,))
        requests = []
        fetcher._request_once = lambda url, ip, *, deadline: (
            requests.append((url, ip))
            or (200, {"content-type": "text/html"}, b"<html>public</html>")
        )
        response = fetcher._fetch("https://example.com")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.connected_ip, PUBLIC_IP)
        self.assertEqual(requests, [("https://example.com/", PUBLIC_IP)])

    def test_dns_resolution_is_time_bounded(self):
        def slow_resolver(_host):
            time.sleep(0.1)
            return (PUBLIC_IP,)

        fetcher = PinnedWebsiteHTTPFetcher(
            resolver=slow_resolver,
            limits=WebsiteFetchLimits(timeout_seconds=0.01),
        )
        with self.assertRaises(WebsiteFetchError):
            fetcher._fetch("https://example.com")

    @patch("tia.website_intelligence.pinned_http._PinnedHTTPSConnection")
    def test_response_body_is_bounded_even_without_content_length(self, connection_type):
        response = Mock(status=200)
        response.getheaders.return_value = [("Content-Type", "text/html")]
        response.read1.return_value = b"x" * 11
        connection = connection_type.return_value
        connection.sock = Mock()
        connection.getresponse.return_value = response
        fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: (PUBLIC_IP,),
            limits=WebsiteFetchLimits(max_response_bytes=10, max_decompressed_bytes=10),
        )
        with self.assertRaises(WebsiteFetchError):
            fetcher._request_once(
                "https://example.com/", PUBLIC_IP, deadline=time.monotonic() + 1,
            )
        response.read1.assert_called_once_with(11)

    @patch("tia.website_intelligence.pinned_http.socket.create_connection")
    def test_http_socket_connects_to_pinned_ip_not_hostname(self, create_connection):
        sock = Mock()
        create_connection.return_value = sock
        connection = _PinnedHTTPConnection("example.com", 80, PUBLIC_IP, 3.0)
        connection.connect()
        create_connection.assert_called_once_with((PUBLIC_IP, 80), 3.0, None)
        connection.close()

    @patch("tia.website_intelligence.pinned_http.socket.create_connection")
    def test_https_uses_pinned_ip_and_original_hostname_for_tls(self, create_connection):
        raw = Mock()
        tls = Mock()
        create_connection.return_value = raw
        context = Mock()
        context.wrap_socket.return_value = tls
        connection = _PinnedHTTPSConnection("example.com", 443, PUBLIC_IP, 3.0, context)
        connection.connect()
        create_connection.assert_called_once_with((PUBLIC_IP, 443), 3.0, None)
        context.wrap_socket.assert_called_once_with(raw, server_hostname="example.com")
        connection.close()

    def test_policy_rejects_reserved_ipv4_ipv6_and_metadata_ranges(self):
        for unsafe in (
            "127.0.0.1", "10.0.0.1", "172.16.0.1", "192.168.1.1",
            "169.254.1.1", "169.254.169.254", "0.0.0.0", "240.0.0.1",
            "100.64.0.1", "192.0.0.9", "192.0.2.1", "198.18.0.1",
            "224.0.0.1", "::1", "fc00::1", "fd00:ec2::254",
            "fe80::1", "2001:db8::1", "64:ff9b::a9fe:a9fe",
            "::ffff:127.0.0.1",
        ):
            with self.subTest(address=unsafe), self.assertRaises(UnsafeWebsiteURLError):
                validate_public_website_url(
                    f"https://[{unsafe}]/" if ":" in unsafe else f"https://{unsafe}/",
                    lambda _host: (PUBLIC_IP,),
                )


if __name__ == "__main__":
    unittest.main()
