import base64
import hashlib
import sqlite3
import unittest

from group_foundation.oidc_authorization import (
    OIDCAuthorizationTransactionManager,
    SQLiteOIDCAuthorizationTransactionStore,
)


class OIDCAuthorizationTransactionTests(unittest.TestCase):
    def setUp(self):
        self.now = 1_800_000_000
        self.connection = sqlite3.connect(":memory:")
        self.store = SQLiteOIDCAuthorizationTransactionStore(self.connection)
        self.manager = OIDCAuthorizationTransactionManager(
            self.store,
            redirect_uri="https://app.example.test/auth/google/callback",
            clock=lambda: self.now,
        )

    def tearDown(self):
        self.connection.close()

    def test_start_creates_random_state_nonce_and_s256_challenge(self):
        first = self.manager.start()
        second = self.manager.start()

        self.assertNotEqual(first.state, second.state)
        self.assertNotEqual(first.nonce, second.nonce)
        self.assertEqual("S256", first.code_challenge_method)
        self.assertEqual(
            base64.urlsafe_b64encode(
                hashlib.sha256(
                    self.store.consume(
                        hashlib.sha256(first.state.encode()).hexdigest(),
                        now=self.now,
                    ).code_verifier.encode("ascii")
                ).digest()
            ).rstrip(b"=").decode("ascii"),
            first.code_challenge,
        )
        self.assertEqual("https://app.example.test/auth/google/callback", first.redirect_uri)

    def test_callback_consumes_transaction_once_and_returns_nonce_and_verifier(self):
        started = self.manager.start()
        consumed = self.manager.consume_callback(started.state)

        self.assertEqual(started.nonce, consumed.nonce)
        self.assertTrue(consumed.code_verifier)
        self.assertEqual(started.expires_at, consumed.expires_at)
        with self.assertRaisesRegex(ValueError, "invalid, expired or already consumed"):
            self.manager.consume_callback(started.state)

    def test_expired_transaction_is_rejected(self):
        started = self.manager.start()
        self.now = started.expires_at
        with self.assertRaisesRegex(ValueError, "invalid, expired or already consumed"):
            self.manager.consume_callback(started.state)

    def test_unknown_or_malformed_state_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Invalid OIDC state"):
            self.manager.consume_callback("")
        with self.assertRaisesRegex(ValueError, "invalid, expired or already consumed"):
            self.manager.consume_callback("unknown-state")

    def test_only_preconfigured_https_redirect_uri_is_accepted(self):
        with self.assertRaises(ValueError):
            OIDCAuthorizationTransactionManager(
                self.store, redirect_uri="http://app.example.test/callback"
            )

    def test_lifetime_is_bounded(self):
        with self.assertRaises(ValueError):
            OIDCAuthorizationTransactionManager(
                self.store,
                redirect_uri="https://app.example.test/callback",
                lifetime_seconds=3600,
            )


if __name__ == "__main__":
    unittest.main()
