"""Tests for the provider-neutral Foundation authenticated request adapter."""
from types import SimpleNamespace

import pytest

from group_foundation.errors import AccessDeniedError
from group_foundation.request_boundary import AuthenticatedRequest, RequestAuthenticationGuard
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from tia.agents.authenticated_intake_task_host import (
    AuthenticatedIntakeHostError, AuthenticatedIntakeTaskHost, IntakeTaskSubmission,
)
from tia.agents.postgres_task_provenance import PostgreSQLD03TaskProvenanceComposition
from group_foundation.models import Scope
from tia.agents.foundation_authenticated_request_provider import (
    AuthenticatedRequestProviderError,
    FoundationAuthenticatedRequestProvider,
)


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


def test_provider_passes_only_opaque_credential_to_foundation_guard():
    source = _CredentialSource("opaque-credential")
    guard = _Guard(_request())
    provider = FoundationAuthenticatedRequestProvider(
        credential_source=source,
        request_guard=guard,
        correlation_id_factory=lambda: "corr-safe-123",
    )

    request = provider.resolve_current_request()

    assert request == guard.request
    assert source.calls == 1
    assert guard.calls == [("opaque-credential", "corr-safe-123")]


def test_missing_credential_is_forwarded_to_foundation_for_audited_denial():
    source = _CredentialSource(None)
    guard = _Guard(error=AccessDeniedError("credential required"))
    provider = FoundationAuthenticatedRequestProvider(
        credential_source=source,
        request_guard=guard,
        correlation_id_factory=lambda: "corr-missing",
    )

    with pytest.raises(AuthenticatedRequestProviderError, match="Foundation rejected"):
        provider.resolve_current_request()

    assert guard.calls == [("", "corr-missing")]


def test_credential_source_failure_is_sanitized():
    source = SimpleNamespace(
        resolve_credential=lambda: (_ for _ in ()).throw(RuntimeError("secret-token-value")),
    )
    guard = _Guard(_request())
    provider = FoundationAuthenticatedRequestProvider(
        credential_source=source, request_guard=guard,
    )

    with pytest.raises(AuthenticatedRequestProviderError) as exc:
        provider.resolve_current_request()

    assert "secret-token-value" not in str(exc.value)
    assert guard.calls == []


def test_invalid_foundation_envelope_is_rejected():
    source = _CredentialSource("opaque-credential")
    guard = _Guard(object())
    provider = FoundationAuthenticatedRequestProvider(
        credential_source=source, request_guard=guard,
    )

    with pytest.raises(AuthenticatedRequestProviderError, match="did not return"):
        provider.resolve_current_request()


def test_invalid_correlation_factory_is_sanitized_by_provider():
    source = _CredentialSource("opaque-credential")
    guard = _Guard(error=ValueError("invalid correlation id"))
    provider = FoundationAuthenticatedRequestProvider(
        credential_source=source,
        request_guard=guard,
        correlation_id_factory=lambda: "unsafe\ncorrelation",
    )

    with pytest.raises(AuthenticatedRequestProviderError, match="Foundation rejected"):
        provider.resolve_current_request()


def test_provider_composes_with_foundation_guard_and_fails_before_detail_reads():
    context = _request().context

    class FoundationApplication:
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

        def load_payload_field_mappings(self, *_args):
            raise AssertionError("payload mappings read before Foundation authorization")

        def load_provenance_packet(self, *_args):
            raise AssertionError("D03 provenance read before Foundation authorization")

        def load_current_approved_sources(self, *_args):
            raise AssertionError("D03 sources read before Foundation authorization")

        def verify_evidence_readback(self, *_args):
            raise AssertionError("evidence read before Foundation authorization")

        def build_task(self, *_args):
            raise AssertionError("task built before Foundation authorization")

    app = FoundationApplication()
    guard = RequestAuthenticationGuard(app)
    source = _CredentialSource("opaque-current-request-credential")
    provider = FoundationAuthenticatedRequestProvider(
        credential_source=source, request_guard=guard,
        correlation_id_factory=lambda: "corr-intake-auth-001",
    )
    composition = object.__new__(PostgreSQLD03TaskProvenanceComposition)
    composition.task_store = SimpleNamespace(connection=None)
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
    )

    with pytest.raises(AuthenticatedIntakeHostError, match="enqueue failed closed"):
        host.enqueue(IntakeTaskSubmission(signal_id="SIG-1", request_id="REQ-1"))

    assert app.credentials == ["opaque-current-request-credential"]
    assert scope_reader.calls == [(context, "SIG-1")]
    assert app.scope_checks == [(
        context, "tia.intake.task.enqueue", Scope("GRP-1", "CO-1", "BUS-1"),
    )]
