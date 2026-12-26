"""Tests for the provider-neutral Foundation authenticated request adapter."""
from contextlib import contextmanager
from types import SimpleNamespace
import unittest

from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from group_foundation.request_boundary import AuthenticatedRequest, RequestAuthenticationGuard
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from tia.agents.authenticated_intake_task_host import (
    AuthenticatedIntakeHostError, AuthenticatedIntakeTaskHost, IntakeTaskSubmission,
)
from tia.agents.foundation_authenticated_request_provider import (
    AuthenticatedRequestProviderError,
    FoundationAuthenticatedRequestProvider,
)
from tia.agents.postgres_task_provenance import PostgreSQLD03TaskProvenanceComposition


class _CredentialSource:
    def __init__(self, credential):
        self.credential = credential
        self.calls = 0

    def resolve_credential(self):
        self.calls += 1
        return self.credential


class _Guard:
    def __init__(self, request=None, *, error=None):
        self.request = request
        self.error = error
        self.calls = []

    def authenticate(self, credential, *, correlation_id=None):
        self.calls.append((credential, correlation_id))
        if self.error:
            raise self.error
        return self.request


def _request():
    context = TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="PRINCIPAL-1", employee_id="EMPLOYEE-1",
            issuer="issuer", subject="subject",
        ),
        authenticated_at="2026-12-24T04:00:00+00:00",
        authentication_method="oidc",
        expires_at=1_798_000_000,
        session_id="s" * 32,
    )
    return AuthenticatedRequest(context, "corr-123")


class FoundationAuthenticatedRequestProviderTests(unittest.TestCase):
    def test_provider_passes_only_opaque_credential_to_foundation_guard(self):
        source = _CredentialSource("opaque-credential")
        guard = _Guard(_request())
        provider = FoundationAuthenticatedRequestProvider(
            credential_source=source,
            request_guard=guard,
            correlation_id_factory=lambda: "corr-safe-123",
        )

        request = provider.resolve_current_request()

        self.assertEqual(request, guard.request)
        self.assertEqual(source.calls, 1)
        self.assertEqual(guard.calls, [("opaque-credential", "corr-safe-123")])

    def test_missing_credential_is_forwarded_to_foundation_for_audited_denial(self):
        source = _CredentialSource(None)
        guard = _Guard(error=AccessDeniedError("credential required"))
        provider = FoundationAuthenticatedRequestProvider(
            credential_source=source,
            request_guard=guard,
            correlation_id_factory=lambda: "corr-missing",
        )

        with self.assertRaisesRegex(AuthenticatedRequestProviderError, "Foundation rejected"):
            provider.resolve_current_request()

        self.assertEqual(guard.calls, [("", "corr-missing")])

    def test_credential_source_failure_is_sanitized(self):
        def fail():
            raise RuntimeError("secret-token-value")

        source = SimpleNamespace(resolve_credential=fail)
        guard = _Guard(_request())
        provider = FoundationAuthenticatedRequestProvider(
            credential_source=source, request_guard=guard,
        )

        with self.assertRaises(AuthenticatedRequestProviderError) as raised:
            provider.resolve_current_request()

        self.assertNotIn("secret-token-value", str(raised.exception))
        self.assertFalse(guard.calls)

    def test_invalid_foundation_envelope_is_rejected(self):
        source = _CredentialSource("opaque-credential")
        guard = _Guard(object())
        provider = FoundationAuthenticatedRequestProvider(
            credential_source=source, request_guard=guard,
        )

        with self.assertRaisesRegex(AuthenticatedRequestProviderError, "did not return"):
            provider.resolve_current_request()

    def test_invalid_correlation_factory_is_sanitized_by_provider(self):
        source = _CredentialSource("opaque-credential")
        guard = _Guard(error=ValueError("invalid correlation id"))
        provider = FoundationAuthenticatedRequestProvider(
            credential_source=source,
            request_guard=guard,
            correlation_id_factory=lambda: "unsafe\ncorrelation",
        )

        with self.assertRaisesRegex(AuthenticatedRequestProviderError, "Foundation rejected"):
            provider.resolve_current_request()

    def test_provider_composes_with_foundation_guard_and_fails_before_detail_reads(self):
        context = _request().context

        class _FakeFoundationApplication:
            def __init__(self):
                self.credentials = []
                self.scope_checks = []

            def authenticate(self, credential):
                self.credentials.append(credential)
                return context

            def _trusted_employee_id(self, candidate):
                if candidate is not context:
                    raise AccessDeniedError("unissued context")
                return context.principal.employee_id

            def check_scope_access_as(self, trusted_context, *, permission, scope):
                self.scope_checks.append((trusted_context, permission, scope))
                raise AccessDeniedError("no active exact-scope grant")

        class ScopeReader:
            def __init__(self):
                self.calls = []

            def resolve_signal_scope(self, trusted_context, signal_id):
                self.calls.append((trusted_context, signal_id))
                return Scope("GRP-1", "CO-1", "BUS-1")

        class NoDetailReads:
            def load_signal(self, *_args):
                raise AssertionError("Intake details read before Foundation authorization")

            def load_verified_payload_mapping_set(self, *_args):
                raise AssertionError("payload mappings read before Foundation authorization")

            def load_provenance_packet(self, *_args):
                raise AssertionError("D03 provenance read before Foundation authorization")

            def load_current_approved_sources(self, *_args):
                raise AssertionError("D03 sources read before Foundation authorization")

            def verify_evidence_readback(self, *_args):
                raise AssertionError("evidence read before Foundation authorization")

            def build_task(self, *_args):
                raise AssertionError("task built before Foundation authorization")

        app = _FakeFoundationApplication()
        guard = RequestAuthenticationGuard(app)
        source = _CredentialSource("opaque-current-request-credential")
        provider = FoundationAuthenticatedRequestProvider(
            credential_source=source, request_guard=guard,
            correlation_id_factory=lambda: "corr-intake-auth-001",
        )
        composition = object.__new__(PostgreSQLD03TaskProvenanceComposition)
        object.__setattr__(composition, "task_store", SimpleNamespace(connection=None))
        scope_reader = ScopeReader()
        host = AuthenticatedIntakeTaskHost(
            request_provider=provider,
            request_guard=guard,
            foundation=app,
            scope_reader=scope_reader,
            scope_permission="tia.intake.task.enqueue",
            intake_reader=NoDetailReads(),
            d03_reader=NoDetailReads(),
            task_factory=NoDetailReads(),
            task_composition=composition,
            runtime=type("RuntimeBinding", (), {"task_provenance_composition": composition})(),
        )

        with self.assertRaisesRegex(AuthenticatedIntakeHostError, "enqueue failed closed"):
            host.enqueue(IntakeTaskSubmission(signal_id="SIG-1", request_id="REQ-1"))

        self.assertEqual(app.credentials, ["opaque-current-request-credential"])
        self.assertEqual(scope_reader.calls, [(context, "SIG-1")])
        self.assertEqual(app.scope_checks, [(
            context, "tia.intake.task.enqueue", Scope("GRP-1", "CO-1", "BUS-1"),
        )])

    def test_host_rejects_permission_overrides(self):
        class EmptyPort:
            def __getattr__(self, name):
                return lambda *_args, **_kwargs: None

        composition = object.__new__(PostgreSQLD03TaskProvenanceComposition)
        object.__setattr__(composition, "task_store", SimpleNamespace(connection=None))
        port = EmptyPort()
        with self.assertRaisesRegex(ValueError, "dedicated TIA task-enqueue permission"):
            AuthenticatedIntakeTaskHost(
                request_provider=port,
                request_guard=port,
                foundation=port,
                scope_reader=port,
                scope_permission="business:read",
                intake_reader=port,
                d03_reader=port,
                task_factory=port,
                task_composition=composition,
                runtime=type("RuntimeBinding", (), {"task_provenance_composition": composition})(),
            )


if __name__ == "__main__":
    unittest.main()
