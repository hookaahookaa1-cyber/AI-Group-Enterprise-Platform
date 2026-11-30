"""End-to-end contract tests for Cloud Run exchange -> internal workload identity."""
import unittest

from group_foundation.cloud_run_identity import (
    CANONICAL_GOOGLE_ISSUER, CloudRunIdentityTokenVerifier,
)
from group_foundation.cloud_run_workload_identity import (
    CloudRunWorkloadCredentialExchange, CloudRunWorkloadRegistration,
)
from group_foundation.trusted_identity import (
    AuthenticationError, ExternalIdentityBinding, InMemoryIdentityBindingStore,
    VerifiedIdentityClaims, WorkloadIdentityBoundary,
)


class ReplayStore:
    def __init__(self):
        self.seen = set()

    def consume(self, issuer, subject, credential_id, expires_at):
        key = (issuer, subject, credential_id)
        if key in self.seen:
            return False
        self.seen.add(key)
        return True


class RegistrationStore:
    def __init__(self, record):
        self.record = record

    def get(self, issuer, subject):
        if self.record and (issuer, subject) == (
            self.record.google_issuer, self.record.google_subject,
        ):
            return self.record
        return None


class FakeInternalIssuer:
    def __init__(self, claims):
        self.claims = claims
        self.calls = []

    def issue(self, *, issuer, subject, audience, lifetime_seconds):
        self.calls.append((issuer, subject, audience, lifetime_seconds))
        return "fake-signed-workload-token"


class FakeInternalVerifier:
    def __init__(self, claims):
        self.claims = claims

    def verify(self, credential):
        if credential != "fake-signed-workload-token":
            raise AuthenticationError("unknown fake token")
        return self.claims


class Audit:
    def __init__(self):
        self.events = []

    def record(self, **event):
        self.events.append(event)


class CloudRunWorkloadCredentialContractTests(unittest.TestCase):
    def setUp(self):
        self.now = 2_000
        self.google_subject = "cloud-run-service-account-subject"
        self.internal_subject = "tia.agent.research"
        self.internal_issuer = "https://identity.example.internal"
        self.internal_audience = "ai-group-workload"
        self.google_claims = {
            "iss": CANONICAL_GOOGLE_ISSUER,
            "sub": self.google_subject,
            "aud": "https://identity.example.internal/exchange",
            "iat": 1_900,
            "exp": 2_500,
        }
        self.google_verifier = CloudRunIdentityTokenVerifier(
            self.google_claims["aud"],
            verify_token=lambda token, request, audience: self.google_claims,
        )
        self.registration = CloudRunWorkloadRegistration(
            CANONICAL_GOOGLE_ISSUER, self.google_subject,
            self.internal_issuer, self.internal_subject,
        )
        self.internal_claims = VerifiedIdentityClaims(
            issuer=self.internal_issuer,
            subject=self.internal_subject,
            audience=self.internal_audience,
            issued_at=self.now,
            expires_at=self.now + 600,
            credential_id="fake-jti-001",
        )

    def make_exchange(self, registration=None):
        issuer = FakeInternalIssuer(self.internal_claims)
        audit = Audit()
        exchange = CloudRunWorkloadCredentialExchange(
            self.google_verifier,
            RegistrationStore(registration or self.registration),
            ReplayStore(),
            issuer,
            audit,
            internal_issuer=self.internal_issuer,
            internal_audience=self.internal_audience,
            lifetime_seconds=600,
        )
        return exchange, issuer, audit

    def test_exchanged_credential_authenticates_exact_registered_agent(self):
        exchange, issuer, audit = self.make_exchange()
        token = exchange.exchange("fake-google-bootstrap-token")

        bindings = InMemoryIdentityBindingStore()
        bindings.add(ExternalIdentityBinding(
            self.internal_issuer, self.internal_subject,
            "principal-tia-research", "employee-tia-research",
        ))
        boundary = WorkloadIdentityBoundary(
            FakeInternalVerifier(self.internal_claims),
            bindings,
            replay_store=ReplayStore(),
            expected_issuer=self.internal_issuer,
            expected_audience=self.internal_audience,
            max_lifetime_seconds=600,
            clock=lambda: self.now,
        )

        context = boundary.authenticate(token)
        self.assertEqual("principal-tia-research", context.principal.principal_id)
        self.assertEqual("employee-tia-research", context.principal.employee_id)
        self.assertEqual("verified_workload_credential", context.authentication_method)
        self.assertEqual(self.now + 600, context.expires_at)
        self.assertEqual([(self.internal_issuer, self.internal_subject,
                           self.internal_audience, 600)], issuer.calls)
        self.assertEqual("issued", audit.events[0]["outcome"])

    def test_internal_credential_cannot_be_replayed(self):
        exchange, _, _ = self.make_exchange()
        token = exchange.exchange("fake-google-bootstrap-token")
        bindings = InMemoryIdentityBindingStore()
        bindings.add(ExternalIdentityBinding(
            self.internal_issuer, self.internal_subject,
            "principal-tia-research", "employee-tia-research",
        ))
        boundary = WorkloadIdentityBoundary(
            FakeInternalVerifier(self.internal_claims), bindings,
            replay_store=ReplayStore(),
            expected_issuer=self.internal_issuer,
            expected_audience=self.internal_audience,
            max_lifetime_seconds=600,
            clock=lambda: self.now,
        )
        boundary.authenticate(token)
        with self.assertRaises(AuthenticationError):
            boundary.authenticate(token)

    def test_wrong_internal_audience_is_rejected(self):
        exchange, _, _ = self.make_exchange()
        token = exchange.exchange("fake-google-bootstrap-token")
        bindings = InMemoryIdentityBindingStore()
        bindings.add(ExternalIdentityBinding(
            self.internal_issuer, self.internal_subject,
            "principal-tia-research", "employee-tia-research",
        ))
        boundary = WorkloadIdentityBoundary(
            FakeInternalVerifier(self.internal_claims), bindings,
            replay_store=ReplayStore(),
            expected_issuer=self.internal_issuer,
            expected_audience="different-audience",
            max_lifetime_seconds=600,
            clock=lambda: self.now,
        )
        with self.assertRaises(AuthenticationError):
            boundary.authenticate(token)

    def test_inactive_internal_identity_binding_is_rejected(self):
        exchange, _, _ = self.make_exchange()
        token = exchange.exchange("fake-google-bootstrap-token")
        bindings = InMemoryIdentityBindingStore()
        bindings.add(ExternalIdentityBinding(
            self.internal_issuer, self.internal_subject,
            "principal-tia-research", "employee-tia-research", active=False,
        ))
        boundary = WorkloadIdentityBoundary(
            FakeInternalVerifier(self.internal_claims), bindings,
            replay_store=ReplayStore(),
            expected_issuer=self.internal_issuer,
            expected_audience=self.internal_audience,
            max_lifetime_seconds=600,
            clock=lambda: self.now,
        )
        with self.assertRaises(AuthenticationError):
            boundary.authenticate(token)

    def test_expired_internal_credential_is_rejected(self):
        exchange, _, _ = self.make_exchange()
        token = exchange.exchange("fake-google-bootstrap-token")
        expired = VerifiedIdentityClaims(
            issuer=self.internal_issuer, subject=self.internal_subject,
            audience=self.internal_audience, issued_at=1_000, expires_at=1_999,
            credential_id="expired-jti",
        )
        bindings = InMemoryIdentityBindingStore()
        bindings.add(ExternalIdentityBinding(
            self.internal_issuer, self.internal_subject,
            "principal-tia-research", "employee-tia-research",
        ))
        boundary = WorkloadIdentityBoundary(
            FakeInternalVerifier(expired), bindings,
            replay_store=ReplayStore(),
            expected_issuer=self.internal_issuer,
            expected_audience=self.internal_audience,
            max_lifetime_seconds=600,
            clock=lambda: self.now,
        )
        with self.assertRaises(AuthenticationError):
            boundary.authenticate(token)


if __name__ == "__main__":
    unittest.main()
