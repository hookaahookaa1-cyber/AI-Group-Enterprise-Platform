import unittest

from group_foundation.cloud_run_identity import (
    CANONICAL_GOOGLE_ISSUER, CloudRunIdentityTokenVerifier,
)
from group_foundation.cloud_run_workload_identity import (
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


class FakeReplayStore:
    def __init__(self):
        self.seen = set()
    def consume(self, issuer, subject, credential_id, expires_at):
        key = (issuer, subject, credential_id)
        if key in self.seen:
            return False
        self.seen.add(key)
        return True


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


UNSET = object()


class CloudRunExchangeTests(unittest.TestCase):
    def setUp(self):
        self.claims = {
            "iss": CANONICAL_GOOGLE_ISSUER, "sub": "service-account-subject-42",
            "aud": "https://identity.internal/exchange", "iat": 1000, "exp": 4600,
        }
        self.verifier = CloudRunIdentityTokenVerifier(
            self.claims["aud"],
            verify_token=lambda token, request, audience: self.claims,
        )
        self.registration = CloudRunWorkloadRegistration(
            CANONICAL_GOOGLE_ISSUER, self.claims["sub"],
            "https://identity.ai-group.internal", "virtual-agent-principal-01",
        )

    def exchange(self, registration=UNSET, replay=None, issuer=None, audit=None):
        issuer, audit = issuer or FakeIssuer(), audit or FakeAudit()
        exchange = CloudRunWorkloadCredentialExchange(
            self.verifier,
            FakeRegistrationStore(self.registration if registration is UNSET else registration),
            replay or FakeReplayStore(), issuer, audit,
            internal_issuer="https://identity.ai-group.internal",
            internal_audience="ai-group-workload", lifetime_seconds=600,
        )
        return exchange, issuer, audit

    def test_exchange_issues_bounded_internal_credential_and_audits_metadata(self):
        exchange, issuer, audit = self.exchange()
        self.assertEqual("internal-one-time-token", exchange.exchange("google-id-token"))
        self.assertEqual([{
            "issuer": "https://identity.ai-group.internal",
            "subject": "virtual-agent-principal-01",
            "audience": "ai-group-workload", "lifetime_seconds": 600,
        }], issuer.calls)
        self.assertEqual("issued", audit.events[0]["outcome"])

    def test_bootstrap_token_can_be_exchanged_only_once(self):
        replay = FakeReplayStore()
        exchange, issuer, audit = self.exchange(replay=replay)
        exchange.exchange("google-id-token")
        with self.assertRaises(AuthenticationError):
            exchange.exchange("google-id-token")
        self.assertEqual(1, len(issuer.calls))
        self.assertEqual("denied", audit.events[-1]["outcome"])

    def test_exchange_denies_unknown_or_inactive_registration(self):
        cases = (
            None,
            CloudRunWorkloadRegistration(
                CANONICAL_GOOGLE_ISSUER, self.claims["sub"],
                "https://identity.ai-group.internal", "agent-1", active=False,
            ),
        )
        for record in cases:
            with self.subTest(record=record):
                exchange, issuer, audit = self.exchange(registration=record)
                with self.assertRaises(AuthenticationError):
                    exchange.exchange("google-id-token")
                self.assertEqual([], issuer.calls)
                self.assertEqual("denied", audit.events[0]["outcome"])

    def test_lifetime_is_bounded(self):
        with self.assertRaises(ValueError):
            CloudRunWorkloadCredentialExchange(
                self.verifier, FakeRegistrationStore(self.registration), FakeReplayStore(),
                FakeIssuer(), FakeAudit(), internal_issuer="issuer",
                internal_audience="audience", lifetime_seconds=901,
            )


if __name__ == "__main__":
    unittest.main()
