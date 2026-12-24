"""Tests for the provider-neutral Foundation authenticated request adapter."""
from types import SimpleNamespace

import pytest

from group_foundation.errors import AccessDeniedError
from group_foundation.request_boundary import AuthenticatedRequest
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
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
