"""Deterministic tests for pinned-IP website transport; no live network calls."""
import unittest
from unittest.mock import Mock, patch

from tia.website_intelligence.pinned_http import (
    PinnedWebsiteHTTPFetcher, _PinnedHTTPConnection, _PinnedHTTPSConnection,
)
from tia.website_intelligence.url_policy import UnsafeWebsiteURLError, WebsiteFetchLimits


PUBLIC_IP = "93.184.216.34"


class PinnedWebsiteHTTPTests(unittest.TestCase):
    def test_each_redirect_is_resolved_and_connected_to_that_validated_ip(self):
        resolver = Mock(return_value=(PUBLIC_IP,))
        fetcher = PinnedWebsiteHTTPFetcher(resolver=resolver)
        requests = []

        def request_once(url, pinned_ip):
            requests.append((url, pinned_ip))
            if len(requests) == 1:
                return 302, {"location": "/about"}, b""
            return 200, {"content-type": "text/html; charset=utf-8"}, b"<html>ok</html>"

        fetcher._request_once = request_once
        result = fetcher.fetch("https://example.com")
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

        def request_once(url, pinned_ip):
            calls.append((url, pinned_ip))
            return 302, {"location": "http://internal.example/admin"}, b""

        fetcher._request_once = request_once
        with self.assertRaises(UnsafeWebsiteURLError):
            fetcher.fetch("https://example.com")
        self.assertEqual(len(calls), 1)

    def test_redirect_count_is_bounded(self):
        fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: (PUBLIC_IP,),
            limits=WebsiteFetchLimits(max_redirects=1),
        )
        fetcher._request_once = lambda url, ip: (302, {"location": "/next"}, b"")
        with self.assertRaises(UnsafeWebsiteURLError):
            fetcher.fetch("https://example.com")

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


if __name__ == "__main__":
    unittest.main()
