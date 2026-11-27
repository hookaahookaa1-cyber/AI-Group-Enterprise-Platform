import hashlib
import unittest

from group_foundation.cloud_run_identity import (
    CANONICAL_GOOGLE_ISSUER,
    CloudRunIdentityTokenVerifier,
)
from group_foundation.trusted_identity import AuthenticationError


AUDIENCE = "https://internal-exchange.example.run.app/"


class CloudRunIdentityTokenVerifierTests(unittest.TestCase):
    def setUp(self):
        self.claims = {
            "iss": "https://accounts.google.com",
            "sub": "109876543210987654321",
            "aud": AUDIENCE,
            "iat": 1_800_000_000,
            "exp": 1_800_003_600,
        }

    def verifier(self, claims=None):
        return CloudRunIdentityTokenVerifier(
            AUDIENCE,
            verify_token=lambda token, request, audience: (
                self.claims if claims is None else claims
            ),
        )

    def test_verified_service_subject_is_canonicalized(self):
        result = self.verifier().verify("signed-google-token")
        self.assertEqual(CANONICAL_GOOGLE_ISSUER, result.issuer)
        self.assertEqual("109876543210987654321", result.subject)
        self.assertEqual(AUDIENCE, result.audience)

    def test_replay_identifier_is_token_digest_not_raw_token(self):
        token = "signed-google-token"
        result = self.verifier().verify(token)
        self.assertEqual("sha256:" + hashlib.sha256(token.encode()).hexdigest(), result.credential_id)
        self.assertNotIn(token, result.credential_id)

    def test_legacy_issuer_is_normalized(self):
        claims = dict(self.claims, iss="accounts.google.com")
        self.assertEqual(CANONICAL_GOOGLE_ISSUER, self.verifier(claims).verify("token").issuer)

    def test_wrong_issuer_is_rejected(self):
        with self.assertRaises(AuthenticationError):
            self.verifier(dict(self.claims, iss="https://attacker.example")).verify("token")

    def test_wrong_audience_is_rejected(self):
        with self.assertRaises(AuthenticationError):
            self.verifier(dict(self.claims, aud="other-service")).verify("token")

    def test_missing_subject_is_rejected(self):
        with self.assertRaises(AuthenticationError):
            self.verifier(dict(self.claims, sub=" ")).verify("token")

    def test_boolean_time_claims_are_rejected(self):
        with self.assertRaises(AuthenticationError):
            self.verifier(dict(self.claims, iat=True)).verify("token")

    def test_malformed_not_before_is_rejected(self):
        with self.assertRaises(AuthenticationError):
            self.verifier(dict(self.claims, nbf="later")).verify("token")

    def test_verification_errors_are_normalized(self):
        def reject(token, request, audience):
            raise ValueError("sensitive token validation detail")
        verifier = CloudRunIdentityTokenVerifier(AUDIENCE, verify_token=reject)
        with self.assertRaisesRegex(AuthenticationError, "Cloud Run identity token verification failed"):
            verifier.verify("not-a-real-token")

    def test_empty_audience_and_credential_are_rejected(self):
        with self.assertRaises(ValueError):
            CloudRunIdentityTokenVerifier(" ")
        with self.assertRaises(AuthenticationError):
            self.verifier().verify(" ")


if __name__ == "__main__":
    unittest.main()
