"""Offline tests for public website URL and redirect policy."""
import unittest

from tia.website_intelligence.url_policy import (
    UnsafeWebsiteURLError, WebsiteFetchLimits,
    validate_public_website_url, validate_redirect_chain,
)


def public_resolver(host):
    return ("93.184.216.34",)


class WebsiteURLPolicyTests(unittest.TestCase):
    def test_canonicalizes_public_url(self):
        self.assertEqual(
            validate_public_website_url("HTTPS://Example.COM/path#frag", public_resolver),
            "https://example.com/path",
        )

    def test_rejects_local_and_private_destinations(self):
        for url in (
            "http://127.0.0.1/admin", "http://10.0.0.2/",
            "http://localhost/", "http://169.254.169.254/latest",
            "http://[::1]/", "http://[fe80::1]/",
            "http://[fc00::1]/", "http://[::ffff:127.0.0.1]/",
            "http://240.0.0.1/",
        ):
            with self.subTest(url=url), self.assertRaises(UnsafeWebsiteURLError):
                validate_public_website_url(url, public_resolver)

    def test_rejects_credentials_unsupported_scheme_and_nonstandard_port(self):
        for url in (
            "https://user:pass@example.com/", "file:///etc/passwd",
            "https://example.com:8443/",
        ):
            with self.subTest(url=url), self.assertRaises(UnsafeWebsiteURLError):
                validate_public_website_url(url, public_resolver)

    def test_dns_resolver_errors_fail_closed(self):
        with self.assertRaises(UnsafeWebsiteURLError):
            validate_public_website_url(
                "https://example.com", lambda _host: (_ for _ in ()).throw(OSError("DNS failed")),
            )

    def test_rejects_mixed_public_and_private_dns_answers(self):
        resolver = lambda host: ("93.184.216.34", "192.168.1.1")
        with self.assertRaises(UnsafeWebsiteURLError):
            validate_public_website_url("https://example.com", resolver)

    def test_every_redirect_hop_is_revalidated(self):
        with self.assertRaises(UnsafeWebsiteURLError):
            validate_redirect_chain(
                "https://example.com", ("http://127.0.0.1/private",),
                public_resolver,
            )

    def test_redirect_limit_and_fetch_limits(self):
        with self.assertRaises(UnsafeWebsiteURLError):
            validate_redirect_chain(
                "https://example.com",
                tuple("https://example.com/" + str(i) for i in range(2)),
                public_resolver, max_redirects=1,
            )
        with self.assertRaises(ValueError):
            WebsiteFetchLimits(max_response_bytes=100, max_decompressed_bytes=50)


if __name__ == "__main__":
    unittest.main()
