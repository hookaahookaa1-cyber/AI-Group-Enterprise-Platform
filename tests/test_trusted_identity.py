import sqlite3
import unittest

from group_foundation.trusted_identity import (
    AuthenticationBoundary, AuthenticationError, ExternalIdentityBinding,
    SQLiteIdentityBindingStore, VerifiedIdentityClaims,
)


class StubVerifier:
    def __init__(self, claims=None, error=None):
        self.claims, self.error = claims, error

    def verify(self, credential):
        if self.error:
            raise self.error
        return self.claims


class TrustedIdentityTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = SQLiteIdentityBindingStore(self.db)
        self.store.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-123", "PRINCIPAL-1", "EMP-1"
        ))
        self.claims = VerifiedIdentityClaims(
            "https://issuer.example", "subject-123", "tia-api", 900, 1100, 950
        )

    def tearDown(self):
        self.db.close()

    def boundary(self, claims=None, error=None):
        return AuthenticationBoundary(
            StubVerifier(claims or self.claims, error), self.store,
            expected_issuer="https://issuer.example",
            expected_audience="tia-api", clock=lambda: 1000,
        )

    def test_verified_claims_resolve_to_internal_principal(self):
        context = self.boundary().authenticate("opaque-credential")
        self.assertEqual("PRINCIPAL-1", context.principal.principal_id)
        self.assertEqual("EMP-1", context.principal.employee_id)
        self.assertEqual("verified_external_credential", context.authentication_method)

    def test_invalid_signature_or_provider_failure_is_denied(self):
        with self.assertRaises(AuthenticationError):
            self.boundary(error=ValueError("bad signature")).authenticate("bad")

    def test_wrong_issuer_and_audience_are_denied(self):
        cases = (
            VerifiedIdentityClaims("https://evil.example", "subject-123", "tia-api", 900, 1100),
            VerifiedIdentityClaims("https://issuer.example", "subject-123", "other-api", 900, 1100),
        )
        for claims in cases:
            with self.assertRaises(AuthenticationError):
                self.boundary(claims).authenticate("credential")

    def test_expired_future_and_not_before_credentials_are_denied(self):
        cases = (
            VerifiedIdentityClaims("https://issuer.example", "subject-123", "tia-api", 900, 1000),
            VerifiedIdentityClaims("https://issuer.example", "subject-123", "tia-api", 1001, 1100),
            VerifiedIdentityClaims("https://issuer.example", "subject-123", "tia-api", 900, 1100, 1001),
        )
        for claims in cases:
            with self.assertRaises(AuthenticationError):
                self.boundary(claims).authenticate("credential")

    def test_unmapped_and_inactive_external_subjects_are_denied(self):
        unknown = VerifiedIdentityClaims(
            "https://issuer.example", "unknown-subject", "tia-api", 900, 1100
        )
        with self.assertRaises(AuthenticationError):
            self.boundary(unknown).authenticate("credential")
        self.store.set_active("https://issuer.example", "subject-123", False)
        with self.assertRaises(AuthenticationError):
            self.boundary().authenticate("credential")

    def test_external_subject_and_internal_identity_uniqueness(self):
        with self.assertRaises(ValueError):
            self.store.add(ExternalIdentityBinding(
                "https://issuer.example", "subject-123", "PRINCIPAL-2", "EMP-2"
            ))
        with self.assertRaises(ValueError):
            self.store.add(ExternalIdentityBinding(
                "https://other.example", "subject-456", "PRINCIPAL-1", "EMP-2"
            ))


if __name__ == "__main__":
    unittest.main()
