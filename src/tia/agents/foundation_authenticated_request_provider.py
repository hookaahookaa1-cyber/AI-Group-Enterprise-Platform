"""Provider-neutral bridge from a host credential source to Foundation request auth.

The adapter accepts only an opaque credential. It never accepts actor, employee,
role, scope, Business or permission claims from the transport source.
"""
from __future__ import annotations

from typing import Protocol
from uuid import uuid4

from group_foundation.request_boundary import AuthenticatedRequest, RequestAuthenticationGuard


class AuthenticatedRequestProviderError(RuntimeError):
    """The transport credential could not be safely converted to a Foundation request."""


class OpaqueRequestCredentialSource(Protocol):
    """Framework adapter that extracts one opaque credential from the current request."""

    def resolve_credential(self) -> str | None:
        """Return only the credential; never return caller identity or scope claims."""
        ...


class FoundationAuthenticatedRequestProvider:
    """Resolve a host credential and delegate verification/session binding to Foundation."""

    def __init__(
        self,
        *,
        credential_source: OpaqueRequestCredentialSource,
        request_guard: RequestAuthenticationGuard,
        correlation_id_factory=None,
    ) -> None:
        if not callable(getattr(credential_source, "resolve_credential", None)):
            raise TypeError("an opaque request credential source is required")
        if not callable(getattr(request_guard, "authenticate", None)):
            raise TypeError("Foundation RequestAuthenticationGuard is required")
        if correlation_id_factory is not None and not callable(correlation_id_factory):
            raise TypeError("correlation_id_factory must be callable")
        self._credential_source = credential_source
        self._request_guard = request_guard
        self._correlation_id_factory = correlation_id_factory or (lambda: uuid4().hex)

    def resolve_current_request(self) -> AuthenticatedRequest:
        """Authenticate the current request without accepting actor/scope input."""
        try:
            credential = self._credential_source.resolve_credential()
        except Exception:
            raise AuthenticatedRequestProviderError(
                "The current request credential source is unavailable"
            ) from None

        # Preserve the RequestAuthenticationGuard's audited missing-credential
        # behavior; do not silently skip the authentication boundary.
        if not isinstance(credential, str):
            credential = ""

        try:
            correlation_id = self._correlation_id_factory()
            request = self._request_guard.authenticate(
                credential, correlation_id=correlation_id,
            )
        except Exception:
            # Authentication failures are already audited by Foundation. Do not
            # expose provider exceptions, credentials, or claims to the caller.
            raise AuthenticatedRequestProviderError(
                "Foundation rejected the current authenticated request"
            ) from None

        if not isinstance(request, AuthenticatedRequest):
            raise AuthenticatedRequestProviderError(
                "Foundation did not return an authenticated request envelope"
            )
        return request
