import asyncio
import sqlite3
import unittest
from urllib.parse import parse_qs, urlsplit

from group_foundation.google_identity import GoogleCredentialVerifier
from group_foundation.google_oidc_flow import (
    GoogleOIDCClientConfig,
    GoogleOIDCLoginService,
)
from group_foundation.oidc_authorization import (
    OIDCAuthorizationTransactionManager,
    SQLiteOIDCAuthorizationTransactionStore,
)
from group_foundation.trusted_identity import AuthenticationError


class FakeCodeExchanger:
    def __init__(self, token="verified-id-token"):
        self.token = token
        self.calls = []

    async def exchange(self, code, *, client_id, redirect_uri, code_verifier):
        self.calls.append({
            "code": code, "client_id": client_id,
            "redirect_uri": redirect_uri, "code_verifier": code_verifier,
        })
        return self.token


class FakeFoundation:
    def __init__(self):
        self.tokens = []

    def authenticate(self, credential):
        self.tokens.append(credential)
        return {"authenticated": True}


class GoogleOIDCLoginServiceTests(unittest.TestCase):
    def setUp(self):
        self.now = 1_800_000_000
        self.connection = sqlite3.connect(":memory:")
        self.store = SQLiteOIDCAuthorizationTransactionStore(self.connection)
        self.redirect_uri = "https://platform.example.test/auth/google/callback"
        self.transactions = OIDCAuthorizationTransactionManager(
            self.store, redirect_uri=self.redirect_uri, clock=lambda: self.now,
        )
        self.foundation = FakeFoundation()
        self.exchanger = FakeCodeExchanger()
        self.nonce = None
        self.verifier = GoogleCredentialVerifier(
            "test-client.apps.googleusercontent.com",
            verify_token=lambda token, request, audience: {
                "iss": "https://accounts.google.com",
                "sub": "google-subject-1",
                "aud": audience,
                "iat": self.now,
                "exp": self.now + 3600,
                "nonce": self.nonce,
            },
        )
        self.config = GoogleOIDCClientConfig(
            client_id="test-client.apps.googleusercontent.com",
            redirect_uri=self.redirect_uri,
        )
        self.service = GoogleOIDCLoginService(
            self.config, self.transactions, self.exchanger,
            self.verifier, self.foundation,
        )

    def tearDown(self):
        self.connection.close()

    def _start(self):
        started = self.service.start()
        query = parse_qs(urlsplit(started.authorization_url).query)
        self.nonce = query["nonce"][0]
        return started, query

    def test_start_builds_authorization_code_pkce_url_with_minimum_scopes(self):
        started, query = self._start()
        self.assertEqual(query["response_type"], ["code"])
        self.assertEqual(query["client_id"], [self.config.client_id])
        self.assertEqual(query["redirect_uri"], [self.redirect_uri])
        self.assertEqual(query["scope"], ["openid email profile"])
        self.assertEqual(query["code_challenge_method"], ["S256"])
        self.assertTrue(query["code_challenge"][0])
        self.assertTrue(query["state"][0])
        self.assertTrue(query["nonce"][0])
        self.assertGreater(started.expires_at, self.now)

    def test_callback_exchanges_code_validates_nonce_and_uses_foundation(self):
        _, query = self._start()
        result = asyncio.run(self.service.complete(state=query["state"][0], code="one-time-code"))
        self.assertEqual(result, {"authenticated": True})
        self.assertEqual(self.foundation.tokens, ["verified-id-token"])
        self.assertEqual(self.exchanger.calls[0]["code"], "one-time-code")
        self.assertEqual(self.exchanger.calls[0]["redirect_uri"], self.redirect_uri)
        self.assertTrue(self.exchanger.calls[0]["code_verifier"])

    def test_nonce_mismatch_is_rejected_before_foundation_session_creation(self):
        _, query = self._start()
        self.nonce = "attacker-controlled-nonce"
        with self.assertRaisesRegex(AuthenticationError, "nonce validation failed"):
            asyncio.run(self.service.complete(state=query["state"][0], code="one-time-code"))
        self.assertEqual(self.foundation.tokens, [])

    def test_provider_error_consumes_state_and_cannot_be_replayed(self):
        _, query = self._start()
        state = query["state"][0]
        with self.assertRaisesRegex(AuthenticationError, "authorization was not completed"):
            asyncio.run(self.service.complete(state=state, provider_error="access_denied"))
        with self.assertRaisesRegex(ValueError, "invalid, expired or already consumed"):
            asyncio.run(self.service.complete(state=state, code="replay"))

    def test_missing_code_is_rejected_after_state_consumption(self):
        _, query = self._start()
        state = query["state"][0]
        with self.assertRaisesRegex(AuthenticationError, "code is missing"):
            asyncio.run(self.service.complete(state=state))
        with self.assertRaises(ValueError):
            asyncio.run(self.service.complete(state=state, code="late"))

    def test_redirect_uri_must_match_transaction_manager(self):
        bad_config = GoogleOIDCClientConfig(
            client_id=self.config.client_id,
            redirect_uri="https://other.example.test/callback",
        )
        with self.assertRaisesRegex(ValueError, "must match exactly"):
            GoogleOIDCLoginService(
                bad_config, self.transactions, self.exchanger,
                self.verifier, self.foundation,
            )

    def test_only_minimum_identity_scopes_are_accepted(self):
        with self.assertRaisesRegex(ValueError, "Only the minimum"):
            GoogleOIDCClientConfig(
                client_id=self.config.client_id,
                redirect_uri=self.redirect_uri,
                scopes=("openid", "https://www.googleapis.com/auth/drive"),
            )


if __name__ == "__main__":
    unittest.main()
