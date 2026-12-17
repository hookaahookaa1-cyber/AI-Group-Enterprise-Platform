import hashlib
import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from enum import Enum
from threading import Lock
from typing import Protocol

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
            CloudRunWorkloadRegistration(
                CANONICAL_GOOGLE_ISSUER, self.claims["sub"],
                "https://identity.ai-group.internal", "agent-1", active=1,
            ),
        )
        for record in cases:
            with self.subTest(record=record):
                exchange, issuer, audit = self.exchange(registration=record)
                with self.assertRaises(AuthenticationError):
                    exchange.exchange("google-id-token")
                self.assertEqual([], issuer.calls)
                self.assertEqual("denied", audit.events[0]["outcome"])

    def test_issuer_exception_is_not_misreported_as_denied(self):
        class UnknownOutcomeIssuer:
            def issue(self, **kwargs):
                raise TimeoutError("issuer response was lost")

        exchange, _, audit = self.exchange(issuer=UnknownOutcomeIssuer())
        with self.assertRaises(TimeoutError):
            exchange.exchange("google-id-token")
        self.assertEqual([], audit.events)

    def test_malformed_issuer_result_is_not_misreported_as_denied(self):
        class MalformedIssuer:
            def issue(self, **kwargs):
                return ""

        exchange, _, audit = self.exchange(issuer=MalformedIssuer())
        with self.assertRaisesRegex(AuthenticationError, "returned no credential"):
            exchange.exchange("google-id-token")
        self.assertEqual([], audit.events)

    def test_post_issue_audit_failure_is_not_misreported_as_denied(self):
        class FailingIssuedAudit(FakeAudit):
            def record(self, **kwargs):
                if kwargs.get("outcome") == "issued":
                    raise RuntimeError("audit sink unavailable")
                super().record(**kwargs)

        audit = FailingIssuedAudit()
        exchange, issuer, _ = self.exchange(audit=audit)
        with self.assertRaisesRegex(RuntimeError, "audit sink unavailable"):
            exchange.exchange("google-id-token")
        self.assertEqual(1, len(issuer.calls))
        self.assertEqual([], audit.events)

    def test_denial_audit_failure_preserves_primary_exchange_error(self):
        class FailingDeniedAudit(FakeAudit):
            def record(self, **kwargs):
                if kwargs.get("outcome") == "denied":
                    raise RuntimeError("audit sink unavailable")
                super().record(**kwargs)

        audit = FailingDeniedAudit()
        exchange, issuer, _ = self.exchange(registration=None, audit=audit)
        with self.assertRaises(AuthenticationError) as caught:
            exchange.exchange("google-id-token")

        self.assertEqual("Cloud Run workload is not registered or active", str(caught.exception))
        self.assertIn("denial audit append also failed", caught.exception.__notes__[0])
        self.assertEqual([], issuer.calls)
        self.assertEqual([], audit.events)

    def test_lifetime_is_bounded(self):
        with self.assertRaises(ValueError):
            CloudRunWorkloadCredentialExchange(
                self.verifier, FakeRegistrationStore(self.registration), FakeReplayStore(),
                FakeIssuer(), FakeAudit(), internal_issuer="issuer",
                internal_audience="audience", lifetime_seconds=901,
            )


class SQLiteRegistrationStoreTests(unittest.TestCase):
    def test_registration_store_persists_binding_and_active_state(self):
        import sqlite3
        from group_foundation.cloud_run_workload_identity import (
            SQLiteCloudRunWorkloadRegistrationStore,
        )
        connection = sqlite3.connect(":memory:")
        store = SQLiteCloudRunWorkloadRegistrationStore(connection)
        record = CloudRunWorkloadRegistration(
            CANONICAL_GOOGLE_ISSUER, "service-subject",
            "https://identity.ai-group.internal", "agent-principal",
        )
        store.add(record)
        self.assertEqual(record, store.get(record.google_issuer, record.google_subject))
        store.set_active(record.google_issuer, record.google_subject, False)
        self.assertFalse(store.get(record.google_issuer, record.google_subject).active)
        with self.assertRaises(KeyError):
            store.set_active(record.google_issuer, "missing", True)
        connection.close()

    def test_registration_store_rejects_duplicate_external_or_internal_identity(self):
        import sqlite3
        from group_foundation.cloud_run_workload_identity import (
            SQLiteCloudRunWorkloadRegistrationStore,
        )
        connection = sqlite3.connect(":memory:")
        store = SQLiteCloudRunWorkloadRegistrationStore(connection)
        first = CloudRunWorkloadRegistration(
            CANONICAL_GOOGLE_ISSUER, "service-subject",
            "https://identity.ai-group.internal", "agent-principal",
        )
        store.add(first)
        duplicates = (
            CloudRunWorkloadRegistration(
                CANONICAL_GOOGLE_ISSUER, "service-subject",
                "https://identity.ai-group.internal", "other-principal",
            ),
            CloudRunWorkloadRegistration(
                CANONICAL_GOOGLE_ISSUER, "other-subject",
                "https://identity.ai-group.internal", "agent-principal",
            ),
        )
        for duplicate in duplicates:
            with self.subTest(duplicate=duplicate), self.assertRaises(ValueError):
                store.add(duplicate)
        connection.close()

    def test_registration_store_rejects_malformed_records(self):
        import sqlite3
        from group_foundation.cloud_run_workload_identity import (
            SQLiteCloudRunWorkloadRegistrationStore,
        )
        connection = sqlite3.connect(":memory:")
        store = SQLiteCloudRunWorkloadRegistrationStore(connection)
        with self.assertRaises(ValueError):
            store.add(CloudRunWorkloadRegistration(
                "", "subject", "issuer", "principal",
            ))
        with self.assertRaises(ValueError):
            store.add(CloudRunWorkloadRegistration(
                "issuer", "subject", "issuer", "principal", active="false",
            ))
        connection.close()




# The following issuer contract and fake are TEST-ONLY. They are not imported
# by src/, are not wired into CloudRunWorkloadCredentialExchange, and do not
# establish a production issuer, durable idempotency, or bearer-storage policy.


class TestIssuanceState(str, Enum):
    NOT_FOUND_AUTHORITATIVE = "not_found_authoritative"
    PENDING = "pending"
    ISSUED = "issued"
    FAILED_FINAL = "failed_final"
    OUTCOME_UNKNOWN = "outcome_unknown"
    REVOKED = "revoked"
    EXPIRED = "expired"


@dataclass(frozen=True, slots=True)
class TestIssuanceRequest:
    request_id: str
    claims_fingerprint: str
    issuer: str
    subject: str
    audience: str
    lifetime_seconds: int

    def __post_init__(self):
        values = (
            self.request_id, self.claims_fingerprint, self.issuer,
            self.subject, self.audience,
        )
        if any(
            not isinstance(value, str) or not value.strip()
            for value in values
        ):
            raise ValueError("Test issuance identifiers and claims must be non-empty")
        if len(self.request_id) > 128:
            raise ValueError("Test issuance request ID is too long")
        if (
            isinstance(self.lifetime_seconds, bool)
            or not isinstance(self.lifetime_seconds, int)
            or not 60 <= self.lifetime_seconds <= 900
        ):
            raise ValueError("Test issuance lifetime must be 60–900 seconds")


@dataclass(frozen=True, slots=True)
class TestIssuanceStatus:
    request_id: str
    claims_fingerprint: str
    state: TestIssuanceState


class TestIdempotencyConflict(Exception):
    """One request identifier was reused with different immutable claims."""


class TestIssuerTerminalState(Exception):
    """The existing intent is terminal and cannot return a bearer credential."""


class TestOnlyIdempotentIssuer(Protocol):
    """Desired provider-neutral behavior, expressed only for test conformance."""

    def issue_once(self, request: TestIssuanceRequest) -> str:
        """Return the same credential for an identical request; never create a duplicate."""
        ...

    def get_status(self, request_id: str, claims_fingerprint: str) -> TestIssuanceStatus:
        """Return an authoritative state or OUTCOME_UNKNOWN; never return bearer material."""
        ...


def _test_claims_fingerprint(*, issuer, subject, audience, lifetime_seconds):
    canonical_claims = {
        "profile_version": "test-workload-credential-v1",
        "issuer": issuer,
        "subject": subject,
        "audience": audience,
        "lifetime_seconds": lifetime_seconds,
    }
    canonical = json.dumps(
        canonical_claims, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("utf-8")
    return "test-v1:sha256:" + hashlib.sha256(canonical).hexdigest()


def _test_issuance_request(*, request_id="request-001", subject="agent-principal-01"):
    issuer = "https://identity.ai-group.internal"
    audience = "ai-group-workload"
    lifetime_seconds = 600
    return TestIssuanceRequest(
        request_id=request_id,
        claims_fingerprint=_test_claims_fingerprint(
            issuer=issuer, subject=subject, audience=audience,
            lifetime_seconds=lifetime_seconds,
        ),
        issuer=issuer,
        subject=subject,
        audience=audience,
        lifetime_seconds=lifetime_seconds,
    )


class FakeIdempotentWorkloadIssuer:
    """In-memory test fake; no persistence, cryptography, or production guarantees."""

    def __init__(self, *, lose_first_response=False, status_available=True):
        self._entries = {}
        self._lock = Lock()
        self._lose_first_response = lose_first_response
        self._response_lost = False
        self.status_available = status_available
        self.issue_count = 0

    def issue_once(self, request: TestIssuanceRequest) -> str:
        if not isinstance(request, TestIssuanceRequest):
            raise ValueError("A test issuance request is required")
        expected_fingerprint = _test_claims_fingerprint(
            issuer=request.issuer, subject=request.subject,
            audience=request.audience, lifetime_seconds=request.lifetime_seconds,
        )
        if request.claims_fingerprint != expected_fingerprint:
            raise ValueError("Test issuance claims fingerprint does not match its claims")
        with self._lock:
            entry = self._entries.get(request.request_id)
            if entry is not None:
                if entry["claims_fingerprint"] != request.claims_fingerprint:
                    raise TestIdempotencyConflict("Request ID is bound to different immutable claims")
                if entry["state"] is not TestIssuanceState.ISSUED:
                    raise TestIssuerTerminalState("Existing issuance is not safely deliverable")
                return entry["credential"]

            credential = "test-only-bearer:" + request.request_id
            self._entries[request.request_id] = {
                "claims_fingerprint": request.claims_fingerprint,
                "state": TestIssuanceState.ISSUED,
                "credential": credential,
            }
            self.issue_count += 1
            if self._lose_first_response and not self._response_lost:
                self._response_lost = True
                raise TimeoutError("Simulated lost response after issuer commit")
            return credential

    def get_status(self, request_id: str, claims_fingerprint: str) -> TestIssuanceStatus:
        with self._lock:
            if not self.status_available:
                return TestIssuanceStatus(
                    request_id, claims_fingerprint, TestIssuanceState.OUTCOME_UNKNOWN,
                )
            entry = self._entries.get(request_id)
            if entry is None:
                return TestIssuanceStatus(
                    request_id, claims_fingerprint,
                    TestIssuanceState.NOT_FOUND_AUTHORITATIVE,
                )
            if entry["claims_fingerprint"] != claims_fingerprint:
                raise TestIdempotencyConflict("Request ID is bound to different immutable claims")
            return TestIssuanceStatus(request_id, claims_fingerprint, entry["state"])

    def set_terminal_state(self, request_id, state):
        if state not in {
            TestIssuanceState.FAILED_FINAL,
            TestIssuanceState.REVOKED,
            TestIssuanceState.EXPIRED,
        }:
            raise ValueError("A terminal issuance state is required")
        with self._lock:
            entry = self._entries[request_id]
            entry["state"] = state

    def set_pending_state(self, request_id):
        with self._lock:
            self._entries[request_id]["state"] = TestIssuanceState.PENDING


class TestOnlyIssuancePending(RuntimeError):
    """A durable issuer intent is pending; no second issue call is permitted."""


class TestOnlyIssuanceUnknown(RuntimeError):
    """Issuer status is not authoritative; creation/retry remains blocked."""


class TestOnlyIssuanceCoordinator:
    """Test-only caller choreography for the reviewed idempotency/status contract.

    This is deliberately not wired to CloudRunWorkloadCredentialExchange or src/.
    It models only how a future separately approved caller must reconcile a stable
    caller-held request ID and immutable claims fingerprint.
    """

    @staticmethod
    def issue_or_reconcile(issuer, request):
        status = issuer.get_status(request.request_id, request.claims_fingerprint)
        if (
            not isinstance(status, TestIssuanceStatus)
            or status.request_id != request.request_id
            or status.claims_fingerprint != request.claims_fingerprint
        ):
            raise TestIdempotencyConflict("Issuer status does not match the immutable request")
        if status.state in {
            TestIssuanceState.NOT_FOUND_AUTHORITATIVE,
            TestIssuanceState.ISSUED,
        }:
            # NOT_FOUND permits the first create; ISSUED permits only the issuer's
            # native re-delivery of the exact same credential for this same intent.
            return issuer.issue_once(request)
        if status.state is TestIssuanceState.PENDING:
            raise TestOnlyIssuancePending("Issuer intent is pending; do not create another")
        if status.state is TestIssuanceState.OUTCOME_UNKNOWN:
            raise TestOnlyIssuanceUnknown("Issuer status is unknown; do not retry or create another")
        if status.state in {
            TestIssuanceState.FAILED_FINAL,
            TestIssuanceState.REVOKED,
            TestIssuanceState.EXPIRED,
        }:
            raise TestIssuerTerminalState("Terminal issuer intent cannot be re-delivered")
        raise TestIdempotencyConflict("Issuer returned an unsupported issuance state")


class TestOnlyIdempotentIssuerContractTests(unittest.TestCase):
    def test_repeated_same_request_returns_same_credential_once(self):
        issuer = FakeIdempotentWorkloadIssuer()
        request = _test_issuance_request()

        first = issuer.issue_once(request)
        second = issuer.issue_once(request)

        self.assertEqual(first, second)
        self.assertEqual(1, issuer.issue_count)

    def test_same_request_id_with_different_claims_is_a_hard_conflict(self):
        issuer = FakeIdempotentWorkloadIssuer()
        first = _test_issuance_request()
        changed = _test_issuance_request(subject="different-agent")

        issuer.issue_once(first)
        with self.assertRaises(TestIdempotencyConflict):
            issuer.issue_once(changed)
        self.assertEqual(1, issuer.issue_count)

    def test_concurrent_same_request_creates_only_one_credential(self):
        issuer = FakeIdempotentWorkloadIssuer()
        request = _test_issuance_request()

        with ThreadPoolExecutor(max_workers=8) as pool:
            credentials = list(pool.map(issuer.issue_once, [request] * 24))

        self.assertEqual(1, len(set(credentials)))
        self.assertEqual(1, issuer.issue_count)

    def test_commit_then_lost_response_reconciles_to_same_credential(self):
        issuer = FakeIdempotentWorkloadIssuer(lose_first_response=True)
        request = _test_issuance_request()

        with self.assertRaisesRegex(TimeoutError, "lost response"):
            issuer.issue_once(request)

        status = issuer.get_status(request.request_id, request.claims_fingerprint)
        self.assertEqual(TestIssuanceState.ISSUED, status.state)
        self.assertFalse(hasattr(status, "credential"))
        recovered = issuer.issue_once(request)

        self.assertEqual("test-only-bearer:request-001", recovered)
        self.assertEqual(1, issuer.issue_count)

    def test_unavailable_status_is_unknown_not_authoritative_not_found(self):
        issuer = FakeIdempotentWorkloadIssuer(status_available=False)
        request = _test_issuance_request()

        status = issuer.get_status(request.request_id, request.claims_fingerprint)

        self.assertEqual(TestIssuanceState.OUTCOME_UNKNOWN, status.state)
        self.assertNotEqual(TestIssuanceState.NOT_FOUND_AUTHORITATIVE, status.state)
        self.assertEqual(0, issuer.issue_count)

    def test_empty_authoritative_issuer_reports_not_found_without_bearer(self):
        issuer = FakeIdempotentWorkloadIssuer()
        request = _test_issuance_request()

        status = issuer.get_status(request.request_id, request.claims_fingerprint)

        self.assertEqual(TestIssuanceState.NOT_FOUND_AUTHORITATIVE, status.state)
        self.assertFalse(hasattr(status, "credential"))

    def test_status_lookup_rejects_a_different_claims_fingerprint(self):
        issuer = FakeIdempotentWorkloadIssuer()
        request = _test_issuance_request()
        issuer.issue_once(request)

        with self.assertRaises(TestIdempotencyConflict):
            issuer.get_status(request.request_id, "test-v1:sha256:different")

    def test_revoked_expired_and_failed_final_intents_are_not_redelivered(self):
        for state in (
            TestIssuanceState.REVOKED,
            TestIssuanceState.EXPIRED,
            TestIssuanceState.FAILED_FINAL,
        ):
            with self.subTest(state=state):
                issuer = FakeIdempotentWorkloadIssuer()
                request = _test_issuance_request(request_id="request-" + state.value)
                issuer.issue_once(request)
                issuer.set_terminal_state(request.request_id, state)

                self.assertEqual(
                    state,
                    issuer.get_status(request.request_id, request.claims_fingerprint).state,
                )
                with self.assertRaises(TestIssuerTerminalState):
                    issuer.issue_once(request)
                self.assertEqual(1, issuer.issue_count)

    def test_reconciliation_creates_only_after_authoritative_not_found(self):
        issuer = FakeIdempotentWorkloadIssuer()
        request = _test_issuance_request()

        credential = TestOnlyIssuanceCoordinator.issue_or_reconcile(issuer, request)

        self.assertEqual("test-only-bearer:request-001", credential)
        self.assertEqual(1, issuer.issue_count)

    def test_commit_then_lost_response_is_reconciled_by_same_intent(self):
        issuer = FakeIdempotentWorkloadIssuer(lose_first_response=True)
        request = _test_issuance_request()

        with self.assertRaisesRegex(TimeoutError, "lost response"):
            TestOnlyIssuanceCoordinator.issue_or_reconcile(issuer, request)

        recovered = TestOnlyIssuanceCoordinator.issue_or_reconcile(issuer, request)

        self.assertEqual("test-only-bearer:request-001", recovered)
        self.assertEqual(1, issuer.issue_count)

    def test_unknown_status_never_triggers_an_issue_attempt(self):
        issuer = FakeIdempotentWorkloadIssuer(status_available=False)
        request = _test_issuance_request()

        with self.assertRaises(TestOnlyIssuanceUnknown):
            TestOnlyIssuanceCoordinator.issue_or_reconcile(issuer, request)

        self.assertEqual(0, issuer.issue_count)

    def test_pending_status_never_triggers_an_issue_attempt(self):
        issuer = FakeIdempotentWorkloadIssuer()
        request = _test_issuance_request()
        issuer.issue_once(request)
        issuer.set_pending_state(request.request_id)
        issuer.issue_count = 0

        with self.assertRaises(TestOnlyIssuancePending):
            TestOnlyIssuanceCoordinator.issue_or_reconcile(issuer, request)

        self.assertEqual(0, issuer.issue_count)

    def test_terminal_status_never_triggers_re_delivery(self):
        issuer = FakeIdempotentWorkloadIssuer()
        request = _test_issuance_request()
        issuer.issue_once(request)
        issuer.set_terminal_state(request.request_id, TestIssuanceState.REVOKED)
        issuer.issue_count = 0

        with self.assertRaises(TestIssuerTerminalState):
            TestOnlyIssuanceCoordinator.issue_or_reconcile(issuer, request)

        self.assertEqual(0, issuer.issue_count)


if __name__ == "__main__":
    unittest.main()
