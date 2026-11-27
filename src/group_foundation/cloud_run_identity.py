"""Google Cloud Run service identity token verifier.

This adapter verifies Google-signed ID tokens used only as bootstrap proof
for the internal workload-credential exchange. It does not grant Foundation
permissions and must not be used as the short-lived internal agent credential.
"""
from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping
from typing import Any

from .trusted_identity import AuthenticationError, VerifiedIdentityClaims


GOOGLE_ISSUERS = frozenset({"https://accounts.google.com", "accounts.google.com"})
CANONICAL_GOOGLE_ISSUER = "https://accounts.google.com"


class CloudRunIdentityTokenVerifier:
    """Verify a Google-issued service identity token for one exact audience.

    The default path delegates signature, issuer, audience and expiry
    verification to google-auth's general-purpose verify_token helper. A
    deterministic injected verifier is available for unit tests only.
    """

    def __init__(
        self,
        audience: str,
        *,
        request: Any | None = None,
        verify_token: Callable[[str, Any, str], Mapping[str, Any]] | None = None,
    ) -> None:
        if not isinstance(audience, str) or not audience.strip():
            raise ValueError("A non-empty Cloud Run identity-token audience is required")
        self.audience = audience.strip()
        self._request = request
        self._verify_token = verify_token

    def verify(self, credential: str) -> VerifiedIdentityClaims:
        if not isinstance(credential, str) or not credential.strip():
            raise AuthenticationError("A Cloud Run identity token is required")
        try:
            verifier = self._verify_token
            request = self._request
            if verifier is None:
                from google.auth.transport.requests import Request
                from google.oauth2 import id_token

                request = request if request is not None else Request()
                verifier = id_token.verify_token
            claims = verifier(credential, request, self.audience)
        except Exception as exc:
            # Never expose verifier internals or bearer-token material.
            raise AuthenticationError("Cloud Run identity token verification failed") from exc

        if not isinstance(claims, Mapping):
            raise AuthenticationError("Google returned an invalid workload identity claim set")

        issuer = claims.get("iss")
        subject = claims.get("sub")
        audience = claims.get("aud")
        issued_at = claims.get("iat")
        expires_at = claims.get("exp")
        not_before = claims.get("nbf")

        if not isinstance(issuer, str) or issuer not in GOOGLE_ISSUERS:
            raise AuthenticationError("Cloud Run identity token issuer is invalid")
        if not isinstance(subject, str) or not subject.strip():
            raise AuthenticationError("Cloud Run service account subject is missing")
        if audience != self.audience:
            raise AuthenticationError("Cloud Run identity token audience mismatch")
        if (
            isinstance(issued_at, bool) or not isinstance(issued_at, int)
            or isinstance(expires_at, bool) or not isinstance(expires_at, int)
        ):
            raise AuthenticationError("Cloud Run identity token time claims are invalid")
        if not_before is not None and (
            isinstance(not_before, bool) or not isinstance(not_before, int)
        ):
            raise AuthenticationError("Cloud Run identity token not-before claim is invalid")

        # Google service identity ID tokens do not provide a general-purpose
        # jti claim. A digest supplies a stable replay key without persisting
        # the bearer token itself. The exchange boundary consumes it once.
        credential_id = "sha256:" + hashlib.sha256(credential.encode("utf-8")).hexdigest()
        return VerifiedIdentityClaims(
            issuer=CANONICAL_GOOGLE_ISSUER,
            subject=subject,
            audience=self.audience,
            issued_at=issued_at,
            expires_at=expires_at,
            not_before=not_before,
            credential_id=credential_id,
        )
