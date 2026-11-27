"""Google OpenID Connect ID-token verifier.

This adapter verifies Google-issued ID tokens using google-auth. It does not
implement an HTTP callback, OAuth authorization-code/PKCE flow, CSRF/nonce
handling, browser sessions, or Owner enrollment; those remain application
boundary responsibilities.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .trusted_identity import AuthenticationError, VerifiedIdentityClaims


GOOGLE_ISSUERS = frozenset({
    "https://accounts.google.com",
    "accounts.google.com",
})
CANONICAL_GOOGLE_ISSUER = "https://accounts.google.com"


class GoogleCredentialVerifier:
    """Verify Google ID tokens for one configured OAuth client ID.

    The production path delegates JWT signature, issuer, audience and expiry
    validation to Google's maintained google-auth library. The optional
    verifier callable exists only to make adapter contract tests deterministic.
    """

    def __init__(
        self,
        client_id: str,
        *,
        request: Any | None = None,
        verify_token: Callable[[str, Any, str], Mapping[str, Any]] | None = None,
    ) -> None:
        if not isinstance(client_id, str) or not client_id.strip():
            raise ValueError("A non-empty Google OAuth client ID is required")
        self.client_id = client_id.strip()
        self._request = request
        self._verify_token = verify_token

    def verify(self, credential: str) -> VerifiedIdentityClaims:
        if not isinstance(credential, str) or not credential.strip():
            raise AuthenticationError("A Google ID token is required")

        try:
            verifier = self._verify_token
            request = self._request
            if verifier is None:
                from google.auth.transport.requests import Request
                from google.oauth2 import id_token

                request = request if request is not None else Request()
                verifier = id_token.verify_oauth2_token
            claims = verifier(credential, request, self.client_id)
        except Exception as exc:
            # Do not leak provider/library details or credential material.
            raise AuthenticationError("Google ID token verification failed") from exc

        if not isinstance(claims, Mapping):
            raise AuthenticationError("Google returned an invalid identity claim set")

        issuer = claims.get("iss")
        subject = claims.get("sub")
        audience = claims.get("aud")
        issued_at = claims.get("iat")
        expires_at = claims.get("exp")
        not_before = claims.get("nbf")
        nonce = claims.get("nonce")

        if not isinstance(issuer, str) or issuer not in GOOGLE_ISSUERS:
            raise AuthenticationError("Google identity issuer is invalid")
        if not isinstance(subject, str) or not subject.strip():
            raise AuthenticationError("Google identity subject is missing")
        if audience != self.client_id:
            raise AuthenticationError("Google identity audience does not match this application")
        if (not isinstance(issued_at, int) or isinstance(issued_at, bool)
                or not isinstance(expires_at, int) or isinstance(expires_at, bool)):
            raise AuthenticationError("Google identity time claims are invalid")
        if not_before is not None and (
            not isinstance(not_before, int) or isinstance(not_before, bool)
        ):
            raise AuthenticationError("Google identity not-before claim is invalid")

        if nonce is not None and (not isinstance(nonce, str) or not nonce.strip()):
            raise AuthenticationError("Google identity nonce claim is invalid")

        return VerifiedIdentityClaims(
            issuer=CANONICAL_GOOGLE_ISSUER,
            subject=subject,
            audience=self.client_id,
            issued_at=issued_at,
            expires_at=expires_at,
            not_before=not_before,
            nonce=nonce,
        )
