import unittest

from group_foundation.google_identity import (
    CANONICAL_GOOGLE_ISSUER,
    GoogleCredentialVerifier,
)
from group_foundation.trusted_identity import AuthenticationError


class GoogleCredentialVerifierTests(unittest.TestCase):
    def setUp(self):
        self.claims = {
            "iss": "https://accounts.google.com",
            "sub": "google-subject-123",
            "aud": "test-client.apps.googleusercontent.com",
            "iat": 1_800_000_000,
            "exp": 1_800_003_600,
            "nonce": "test-nonce",
        }

    def verifier(self, claims=None):
        return GoogleCredentialVerifier(
            "test-client.apps.googleusercontent.com",
            verify_token=lambda token, request, audience: (
                self.claims if claims is None else claims
            ),
        )

    def test_verified_google_subject_is_returned_with_canonical_issuer(self):
        result = self.verifier().verify("opaque-test-token")
        self.assertEqual(CANONICAL_GOOGLE_ISSUER, result.issuer)
        self.assertEqual("google-subject-123", result.subject)
        self.assertEqual("test-client.apps.googleusercontent.com", result.audience)
        self.assertEqual(1_800_000_000, result.issued_at)
        self.assertEqual(1_800_003_600, result.expires_at)
        self.assertEqual("test-nonce", result.nonce)

    def test_legacy_google_issuer_is_normalized(self):
        claims = dict(self.claims, iss="accounts.google.com")
        self.assertEqual(CANONICAL_GOOGLE_ISSUER, self.verifier(claims).verify("token").issuer)

    def test_invalid_token_is_normalized_without_provider_details(self):
        def reject(token, request, audience):
            raise ValueError("sensitive verifier detail")
        verifier = GoogleCredentialVerifier(
            "test-client.apps.googleusercontent.com", verify_token=reject
        )
        with self.assertRaisesRegex(AuthenticationError, "Google ID token verification failed"):
            verifier.verify("not-a-real-token")

    def test_wrong_issuer_is_rejected(self):
        claims = dict(self.claims, iss="https://attacker.example")
        with self.assertRaises(AuthenticationError):
            self.verifier(claims).verify("token")

    def test_malformed_issuer_type_is_rejected(self):
        claims = dict(self.claims, iss=[])
        with self.assertRaises(AuthenticationError):
            self.verifier(claims).verify("token")

    def test_wrong_audience_is_rejected(self):
        claims = dict(self.claims, aud="another-client")
        with self.assertRaises(AuthenticationError):
            self.verifier(claims).verify("token")

    def test_missing_subject_is_rejected(self):
        claims = dict(self.claims, sub="")
        with self.assertRaises(AuthenticationError):
            self.verifier(claims).verify("token")

    def test_boolean_time_claims_are_rejected(self):
        claims = dict(self.claims, iat=True)
        with self.assertRaises(AuthenticationError):
            self.verifier(claims).verify("token")

    def test_non_text_and_empty_credentials_are_rejected(self):
        verifier = self.verifier()
        for credential in (None, "", "  ", 123):
            with self.subTest(credential=credential):
                with self.assertRaises(AuthenticationError):
                    verifier.verify(credential)

    def test_malformed_nonce_is_rejected(self):
        claims = dict(self.claims, nonce=[])
        with self.assertRaises(AuthenticationError):
            self.verifier(claims).verify("token")

    def test_empty_client_id_is_rejected(self):
        with self.assertRaises(ValueError):
            GoogleCredentialVerifier(" ")

