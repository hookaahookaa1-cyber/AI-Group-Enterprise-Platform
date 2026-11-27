"""Framework-neutral Google OIDC authorization-code + PKCE flow service.

HTTP redirects, callback parsing, cookie/session transport and CSRF middleware
remain at the API edge. This service consumes single-use transactions, exchanges
a code through an injected adapter, validates the ID-token nonce and delegates
trusted principal/session creation to FoundationApplication.
"""
from __future__ import annotations

import secrets
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urlencode, urlsplit

from .google_identity import GoogleCredentialVerifier
from .oidc_authorization import OIDCAuthorizationTransactionManager
from .trusted_identity import AuthenticationError, TrustedRequestContext


@dataclass(frozen=True, slots=True)
class GoogleOIDCClientConfig:
    client_id: str
    redirect_uri: str
    authorization_endpoint: str = "https://accounts.google.com/o/oauth2/v2/auth"
    scopes: tuple[str, ...] = ("openid", "email", "profile")

    def __post_init__(self) -> None:
        if not isinstance(self.client_id, str) or not self.client_id.strip():
            raise ValueError("Google OAuth client ID is required")
        for name, value in (("redirect_uri", self.redirect_uri), ("authorization_endpoint", self.authorization_endpoint)):
            parsed = urlsplit(value) if isinstance(value, str) else None
            if parsed is None or parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password or parsed.fragment:
                raise ValueError(f"{name} must be an absolute HTTPS URL without userinfo or fragment")
            if name == "redirect_uri" and parsed.query:
                raise ValueError("redirect_uri must not contain query parameters")
        if urlsplit(self.authorization_endpoint).query:
            raise ValueError("authorization_endpoint must not contain preconfigured query parameters")
        if not self.scopes or any(scope not in {"openid", "email", "profile"} for scope in self.scopes):
            raise ValueError("Only the minimum OpenID, email and profile scopes are allowed in this increment")
        if "openid" not in self.scopes:
            raise ValueError("openid scope is mandatory")


@dataclass(frozen=True, slots=True)
class GoogleOIDCStart:
    authorization_url: str
    expires_at: int


class AuthorizationCodeExchanger(Protocol):
    async def exchange(
        self,
        code: str,
        *,
        client_id: str,
        redirect_uri: str,
        code_verifier: str,
    ) -> str:
        """Exchange code using configured secret material and return the ID token."""
        ...


class GoogleOIDCLoginService:
    """Coordinates Google OIDC without owning credentials or browser sessions."""

    def __init__(
        self,
        config: GoogleOIDCClientConfig,
        transactions: OIDCAuthorizationTransactionManager,
        code_exchanger: AuthorizationCodeExchanger,
        credential_verifier: GoogleCredentialVerifier,
        foundation_application,
    ) -> None:
        if transactions.redirect_uri != config.redirect_uri:
            raise ValueError("OIDC transaction and client redirect URIs must match exactly")
        if credential_verifier.client_id != config.client_id:
            raise ValueError("Google credential verifier audience must match the configured client ID")
        if foundation_application is None:
            raise ValueError("FoundationApplication is required")
        self.config = config
        self.transactions = transactions
        self.code_exchanger = code_exchanger
        self.credential_verifier = credential_verifier
        self.foundation_application = foundation_application

    def start(self) -> GoogleOIDCStart:
        transaction = self.transactions.start()
        query = urlencode({
            "client_id": self.config.client_id,
            "redirect_uri": transaction.redirect_uri,
            "response_type": "code",
            "scope": " ".join(self.config.scopes),
            "state": transaction.state,
            "nonce": transaction.nonce,
            "code_challenge": transaction.code_challenge,
            "code_challenge_method": transaction.code_challenge_method,
        })
        return GoogleOIDCStart(
            authorization_url=f"{self.config.authorization_endpoint}?{query}",
            expires_at=transaction.expires_at,
        )

    async def complete(
        self,
        *,
        state: str,
        code: str | None = None,
        provider_error: str | None = None,
    ) -> TrustedRequestContext:
        # Consume state before processing either success or provider error.
        transaction = self.transactions.consume_callback(state)
        if provider_error is not None:
            if not isinstance(provider_error, str) or not provider_error or len(provider_error) > 128:
                raise AuthenticationError("Google authorization was not completed")
            raise AuthenticationError("Google authorization was not completed")
        if not isinstance(code, str) or not code.strip() or len(code) > 4096:
            raise AuthenticationError("Google authorization code is missing or invalid")
        try:
            id_token = await self.code_exchanger.exchange(
                code,
                client_id=self.config.client_id,
                redirect_uri=transaction.redirect_uri,
                code_verifier=transaction.code_verifier,
            )
        except Exception as exc:
            raise AuthenticationError("Google authorization-code exchange failed") from exc
        if not isinstance(id_token, str) or not id_token.strip():
            raise AuthenticationError("Google authorization-code exchange returned no ID token")
        claims = self.credential_verifier.verify(id_token)
        if not isinstance(claims.nonce, str) or not secrets.compare_digest(claims.nonce, transaction.nonce):
            raise AuthenticationError("Google ID-token nonce validation failed")
        # Foundation re-verifies the credential, resolves the issuer+subject to
        # an explicitly enrolled active identity, persists a bounded session,
        # and records the authentication audit event.
        return self.foundation_application.authenticate(id_token)
