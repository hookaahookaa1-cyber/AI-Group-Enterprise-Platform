"""Cloud Run bootstrap identity adapter and internal workload credential exchange.

This module verifies Google-issued Cloud Run service identity tokens, maps a
registered service-account subject to one internal virtual-agent identity, and
delegates issuance of a short-lived internal credential to an injected signer.
It never grants Foundation business permissions.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Protocol

from .trusted_identity import AuthenticationError, VerifiedIdentityClaims

GOOGLE_ISSUERS = frozenset({"https://accounts.google.com", "accounts.google.com"})
CANONICAL_GOOGLE_ISSUER = "https://accounts.google.com"
GOOGLE_CERTS_URL = "https://www.googleapis.com/oauth2/v1/certs"


class CloudRunIdentityTokenVerifier:
    """Verify a Google-signed, audience-bound Cloud Run service identity token."""

    def __init__(
        self, audience: str, *,
        request: Any | None = None,
        verify_token: Callable[[str, Any, str, str], Mapping[str, Any]] | None = None,
        clock: Callable[[], int] | None = None,
    ) -> None:
        if not isinstance(audience, str) or not audience.strip():
            raise ValueError("A non-empty Cloud Run token audience is required")
        self.audience = audience.strip()
        self.request = request
        self.verify_token = verify_token
        self.clock = clock or (lambda: int(datetime.now(timezone.utc).timestamp()))

    def verify(self, credential: str) -> VerifiedIdentityClaims:
        if not isinstance(credential, str) or not credential.strip():
            raise AuthenticationError("Cloud Run identity token is required")
        try:
            verifier = self.verify_token
            request = self.request
            if verifier is None:
                from google.auth.transport.requests import Request
                from google.oauth2 import id_token
                request = request if request is not None else Request()
                verifier = lambda token, req, aud, certs: id_token.verify_token(
                    token, req, audience=aud, certs_url=certs,
                )
            claims = verifier(credential, request, self.audience, GOOGLE_CERTS_URL)
        except Exception as exc:
            raise AuthenticationError("Cloud Run identity token verification failed") from exc
        if not isinstance(claims, Mapping):
            raise AuthenticationError("Cloud Run identity token claims are invalid")
        issuer, subject, audience = claims.get("iss"), claims.get("sub"), claims.get("aud")
        issued_at, expires_at = claims.get("iat"), claims.get("exp")
        email, email_verified = claims.get("email"), claims.get("email_verified")
        if not isinstance(issuer, str) or issuer not in GOOGLE_ISSUERS:
            raise AuthenticationError("Cloud Run identity issuer is invalid")
        if not isinstance(subject, str) or not subject.strip():
            raise AuthenticationError("Cloud Run service-account subject is missing")
        if audience != self.audience:
            raise AuthenticationError("Cloud Run identity audience mismatch")
        if (isinstance(issued_at, bool) or not isinstance(issued_at, int)
                or isinstance(expires_at, bool) or not isinstance(expires_at, int)):
            raise AuthenticationError("Cloud Run identity time claims are invalid")
        if expires_at <= self.clock() or issued_at > self.clock() or expires_at <= issued_at:
            raise AuthenticationError("Cloud Run identity token is expired or not yet valid")
        if not isinstance(email, str) or not email.strip() or email_verified is not True:
            raise AuthenticationError("Verified Cloud Run service-account email is required")
        return VerifiedIdentityClaims(
            issuer=CANONICAL_GOOGLE_ISSUER, subject=subject,
            audience=self.audience, issued_at=issued_at, expires_at=expires_at,
            email=email,
        )


@dataclass(frozen=True, slots=True)
class CloudRunWorkloadRegistration:
    """Owner-provisioned binding for one dedicated Cloud Run service identity."""

    google_issuer: str
    google_subject: str
    service_account_email: str
    internal_issuer: str
    internal_subject: str
    active: bool = True


class CloudRunWorkloadRegistrationStore(Protocol):
    def get(self, issuer: str, subject: str) -> CloudRunWorkloadRegistration | None: ...


class InternalWorkloadCredentialIssuer(Protocol):
    def issue(self, *, issuer: str, subject: str, audience: str,
              lifetime_seconds: int) -> str:
        """Sign and return a unique, short-lived internal workload credential."""
        ...


class WorkloadExchangeAuditSink(Protocol):
    def record(self, *, outcome: str, internal_subject: str | None,
               reason_code: str) -> None:
        """Record metadata only; never record bearer tokens or raw claims."""
        ...


class CloudRunWorkloadCredentialExchange:
    """Exchange verified Cloud Run bootstrap proof for a bounded internal token."""

    def __init__(
        self, verifier: CloudRunIdentityTokenVerifier,
        registrations: CloudRunWorkloadRegistrationStore,
        issuer: InternalWorkloadCredentialIssuer,
        audit: WorkloadExchangeAuditSink, *,
        internal_issuer: str, internal_audience: str,
        lifetime_seconds: int = 900,
    ) -> None:
        if not internal_issuer.strip() or not internal_audience.strip():
            raise ValueError("Internal workload issuer and audience are required")
        if isinstance(lifetime_seconds, bool) or not isinstance(lifetime_seconds, int) or not 60 <= lifetime_seconds <= 900:
            raise ValueError("Internal workload credential lifetime must be 60–900 seconds")
        if any(item is None for item in (verifier, registrations, issuer, audit)):
            raise ValueError("Verifier, registration store, credential issuer and audit sink are required")
        self.verifier, self.registrations, self.issuer, self.audit = verifier, registrations, issuer, audit
        self.internal_issuer, self.internal_audience = internal_issuer, internal_audience
        self.lifetime_seconds = lifetime_seconds

    def exchange(self, google_identity_token: str) -> str:
        internal_subject = None
        try:
            claims = self.verifier.verify(google_identity_token)
            registration = self.registrations.get(claims.issuer, claims.subject)
            if (
                not isinstance(registration, CloudRunWorkloadRegistration)
                or not registration.active
                or registration.google_issuer != claims.issuer
                or registration.google_subject != claims.subject
                or registration.service_account_email != claims.email
                or registration.internal_issuer != self.internal_issuer
                or not registration.internal_subject.strip()
            ):
                raise AuthenticationError("Cloud Run workload is not registered or active")
            internal_subject = registration.internal_subject
            credential = self.issuer.issue(
                issuer=self.internal_issuer, subject=internal_subject,
                audience=self.internal_audience, lifetime_seconds=self.lifetime_seconds,
            )
            if not isinstance(credential, str) or not credential.strip():
                raise AuthenticationError("Internal credential issuer returned no credential")
            self.audit.record(outcome="issued", internal_subject=internal_subject,
                              reason_code="registered_workload")
            return credential
        except Exception:
            self.audit.record(outcome="denied", internal_subject=internal_subject,
                              reason_code="bootstrap_verification_or_exchange_failed")
            raise
