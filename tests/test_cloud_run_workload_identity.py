import unittest

from group_foundation.cloud_run_workload_identity import (
    CANONICAL_GOOGLE_ISSUER, CloudRunIdentityTokenVerifier,
    CloudRunWorkloadCredentialExchange, CloudRunWorkloadRegistration,
)
from group_foundation.trusted_identity import AuthenticationError


class FakeRegistrationStore:
    def __init__(self, record):
        self.record = record
    def get(self, issuer, subject):
        if self.record and (issuer, subject) == (self.record.google_issuer, self.record.google_subject):
            return self.record
        return None


class FakeIssuer:
    def __init__(self):
        self.calls = []
    def issue(self, **kwargs):
        self.calls.append(kwargs)
        return "internal-one-time-token"


class FakeAudit:
    def __init__(self):
        self.events = []
    def record(self, **kwargs):
        self.events.append(kwargs)


class CloudRunIdentityTests(unittest.TestCase):
    def setUp(self):
        self.claims = {
            "iss": CANONICAL_GOOGLE_ISSUER, "sub": "service-account-subject-42",
            "aud": "https://identity.internal/exchange", "iat": 1000, "exp": 4600,
            "email": "tia-agent-01@project.iam.gserviceaccount.com",
            "email_verified": True,
        }
        self.verifier = CloudRunIdentityTokenVerifier(
            self.claims["aud"], verify_token=lambda token, request, audience, certs: self.claims,
            clock=lambda: 1200,
        )

    def test_verifier_normalizes_verified_cloud_run_identity(self):
        claims = self.verifier.verify("google-id-token")
        self.assertEqual(CANONICAL_GOOGLE_ISSUER, claims.issuer)
        self.assertEqual("service-account-subject-42", claims.subject)
        self.assertEqual(self.claims["email"], claims.email)

    def test_verifier_rejects_unverified_email_wrong_audience_and_expiry(self):
        for patch in ({"email_verified": False}, {"aud": "wrong"},
                      {"exp": 1199}, {"iss": "https://attacker.invalid"},
                      {"sub": ""}):
            with self.subTest(patch=patch):
                self.claims.update(patch)
                with self.assertRaises(AuthenticationError):
                    self.verifier.verify("token")
                self.claims = {
                    "iss": CANONICAL_GOOGLE_ISSUER, "sub": "service-account-subject-42",
                    "aud": "https://identity.internal/exchange", "iat": 1000, "exp": 4600,
                    "email": "tia-agent-01@project.iam.gserviceaccount.com",
                    "email_verified": True,
                }

    def test_exchange_issues_bounded_internal_credential_for_registered_workload(self):
        registration = CloudRunWorkloadRegistration(
            CANONICAL_GOOGLE_ISSUER, self.claims["sub"], self.claims["email"],
            "https://identity.ai-group.internal", "virtual-agent-principal-01",
        )
        issuer, audit = FakeIssuer(), FakeAudit()
        exchange = CloudRunWorkloadCredentialExchange(
            self.verifier, FakeRegistrationStore(registration), issuer, audit,
            internal_issuer="https://identity.ai-group.internal",
            internal_audience="ai-group-workload", lifetime_seconds=600,
        )
        self.assertEqual("internal-one-time-token", exchange.exchange("google-id-token"))
        self.assertEqual([{
            "issuer": "https://identity.ai-group.internal",
            "subject": "virtual-agent-principal-01",
            "audience": "ai-group-workload", "lifetime_seconds": 600,
        }], issuer.calls)
        self.assertEqual("issued", audit.events[0]["outcome"])

    def test_exchange_denies_unknown_inactive_or_email_mismatched_registration(self):
        registrations = (
            None,
            CloudRunWorkloadRegistration(
                CANONICAL_GOOGLE_ISSUER, self.claims["sub"], self.claims["email"],
                "https://identity.ai-group.internal", "agent-1", active=False,
            ),
            CloudRunWorkloadRegistration(
                CANONICAL_GOOGLE_ISSUER, self.claims["sub"], "other@project.iam.gserviceaccount.com",
                "https://identity.ai-group.internal", "agent-1",
            ),
        )
        for registration in registrations:
            audit = FakeAudit()
            exchange = CloudRunWorkloadCredentialExchange(
                self.verifier, FakeRegistrationStore(registration), FakeIssuer(), audit,
                internal_issuer="https://identity.ai-group.internal",
                internal_audience="ai-group-workload",
            )
            with self.assertRaises(AuthenticationError):
                exchange.exchange("google-id-token")
            self.assertEqual("denied", audit.events[0]["outcome"])

    def test_lifetime_is_bounded(self):
        with self.assertRaises(ValueError):
            CloudRunWorkloadCredentialExchange(
                self.verifier, FakeRegistrationStore(None), FakeIssuer(), FakeAudit(),
                internal_issuer="issuer", internal_audience="audience",
                lifetime_seconds=901,
            )


if __name__ == "__main__":
    unittest.main()
