"""Framework-neutral authenticated request boundary for API adapters.

HTTP frameworks should extract credentials using their own secure transport
integration, then pass only the credential to this boundary. Actor identity is
always derived from the application's verified TrustedRequestContext.
"""
from __future__ import annotations

import re
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator
from uuid import uuid4

from .correlation import correlation_context
from .errors import AccessDeniedError
from .trusted_identity import TrustedRequestContext


_CORRELATION_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


@dataclass(frozen=True, slots=True)
class AuthenticatedRequest:
    """Opaque-to-callers request envelope; contains no credential or actor input."""

    context: TrustedRequestContext
    correlation_id: str

    @property
    def actor_id(self) -> str:
        """Internal employee actor derived only from the verified principal."""
        return self.context.principal.employee_id


class RequestAuthenticationGuard:
    """Adapter boundary that API frameworks can call without framework coupling.

    This class does not parse HTTP headers, cookies, JWTs, or framework request
    objects. The selected transport/provider adapter must extract a credential
    safely and the configured FoundationApplication verifier must validate it.
    """

    def __init__(self, application) -> None:
        self._application = application

    def authenticate(
        self, credential: str, *, correlation_id: str | None = None
    ) -> AuthenticatedRequest:
        """Authenticate a credential and create a request-scoped envelope.

        Credentials are passed through, never copied into the envelope, audit
        metadata, exception text, or correlation identifier.
        """
        request_id = correlation_id if correlation_id is not None else uuid4().hex
        if not isinstance(request_id, str) or not _CORRELATION_PATTERN.fullmatch(request_id):
            raise ValueError("Correlation ID must be 1-128 safe ASCII characters")
        # Bind correlation before validating credentials so even an empty
        # credential attempt is represented in the security audit trail.
        with correlation_context(request_id):
            if not isinstance(credential, str) or not credential.strip():
                self._audit_authentication_failure(request_id)
                raise AccessDeniedError("A valid authentication credential is required")
            context = self._application.authenticate(credential)
            # Validate immediately; downstream handlers must revalidate within bind().
            try:
                self._application._trusted_employee_id(context)
            except AccessDeniedError:
                revoke_unusable = getattr(
                    self._application, "revoke_context_after_validation_failure", None,
                )
                if callable(revoke_unusable):
                    revoke_unusable(
                        context, reason="Immediate trusted request-context validation failed",
                    )
                self._audit_request_denial(request_id)
                raise
        return AuthenticatedRequest(context=context, correlation_id=request_id)

    def _audit_authentication_failure(self, correlation_id: str) -> None:
        """Audit a missing credential without recording any caller-supplied secret."""
        repository = getattr(self._application, "repository", None)
        if repository is None:
            return
        from .repository import AuditEvent
        repository.append_audit(AuditEvent(
            event_id=f"audit:authentication:missing:{uuid4().hex}",
            actor_id="SYSTEM", action="identity.authentication.failure",
            resource_type="authentication_attempt", resource_id="credential_attempt",
            scope_key="identity", outcome="denied", reason="Credential is required",
        ))

    def _audit_request_denial(self, correlation_id: str) -> None:
        """Record a generic boundary denial without trusting caller identity or error text."""
        repository = getattr(self._application, "repository", None)
        if repository is None:
            return
        from .repository import AuditEvent
        repository.append_audit(AuditEvent(
            event_id=f"audit:request-boundary:denied:{uuid4().hex}",
            actor_id="SYSTEM", action="request.authentication_boundary.denied",
            resource_type="authenticated_request", resource_id=correlation_id,
            scope_key="identity", outcome="denied",
            reason="Trusted request context or session validation failed",
        ))

    def _audit_denial(self, request: AuthenticatedRequest) -> None:
        with correlation_context(request.correlation_id):
            self._audit_request_denial(request.correlation_id)

    def require_context(self, request: AuthenticatedRequest) -> TrustedRequestContext:
        """Revalidate request provenance, expiry, session, binding and workforce state."""
        if not isinstance(request, AuthenticatedRequest):
            raise AccessDeniedError("An authenticated request envelope is required")
        if not isinstance(request.correlation_id, str) or not _CORRELATION_PATTERN.fullmatch(request.correlation_id):
            raise AccessDeniedError("Authenticated request correlation ID is invalid")
        try:
            self._application._trusted_employee_id(request.context)
        except AccessDeniedError:
            self._audit_denial(request)
            raise
        return request.context

    @contextmanager
    def bind(self, request: AuthenticatedRequest) -> Iterator[TrustedRequestContext]:
        """Bind the request correlation ID while protected application work runs."""
        context = self.require_context(request)
        with correlation_context(request.correlation_id):
            yield context
