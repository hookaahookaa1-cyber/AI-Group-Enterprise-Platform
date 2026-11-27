"""Framework-neutral, single-use OIDC authorization transactions.

This module prepares the server-side state/nonce/PKCE transaction only. It
does not perform HTTP redirects, token exchange, callback parsing, sessions,
CSRF middleware, MFA, or Owner enrollment.
"""
from __future__ import annotations

import base64
import hashlib
import secrets
import sqlite3
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class OIDCAuthorizationTransaction:
    state_digest: str
    nonce: str
    code_verifier: str
    redirect_uri: str
    created_at: int
    expires_at: int


@dataclass(frozen=True, slots=True)
class OIDCAuthorizationStart:
    state: str
    nonce: str
    code_challenge: str
    code_challenge_method: str
    redirect_uri: str
    expires_at: int


class OIDCAuthorizationTransactionStore(Protocol):
    def create(self, transaction: OIDCAuthorizationTransaction) -> None:
        """Persist a new transaction, rejecting duplicate state digests."""
        ...

    def consume(self, state_digest: str, *, now: int) -> OIDCAuthorizationTransaction | None:
        """Atomically return and mark one unexpired transaction as consumed."""
        ...


class SQLiteOIDCAuthorizationTransactionStore:
    """Durable reference adapter; use the same managed connection lifecycle."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS oidc_authorization_transactions (
                state_digest TEXT PRIMARY KEY,
                nonce TEXT NOT NULL,
                code_verifier TEXT NOT NULL,
                redirect_uri TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                consumed_at INTEGER
            )
            """
        )
        self.connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_oidc_authorization_expiry "
            "ON oidc_authorization_transactions(expires_at, consumed_at)"
        )

    def create(self, transaction: OIDCAuthorizationTransaction) -> None:
        self.connection.execute(
            """
            INSERT INTO oidc_authorization_transactions
                (state_digest, nonce, code_verifier, redirect_uri,
                 created_at, expires_at, consumed_at)
            VALUES (?, ?, ?, ?, ?, ?, NULL)
            """,
            (
                transaction.state_digest,
                transaction.nonce,
                transaction.code_verifier,
                transaction.redirect_uri,
                transaction.created_at,
                transaction.expires_at,
            ),
        )

    def consume(self, state_digest: str, *, now: int) -> OIDCAuthorizationTransaction | None:
        cursor = self.connection.execute(
            """
            UPDATE oidc_authorization_transactions
               SET consumed_at = ?
             WHERE state_digest = ?
               AND consumed_at IS NULL
               AND expires_at > ?
            RETURNING state_digest, nonce, code_verifier, redirect_uri,
                      created_at, expires_at
            """,
            (now, state_digest, now),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return OIDCAuthorizationTransaction(*tuple(row))


class OIDCAuthorizationTransactionManager:
    """Creates and consumes bounded OIDC state, nonce and PKCE transactions."""

    def __init__(
        self,
        store: OIDCAuthorizationTransactionStore,
        *,
        redirect_uri: str,
        lifetime_seconds: int = 600,
        clock=None,
    ) -> None:
        if not isinstance(redirect_uri, str) or not redirect_uri.startswith("https://"):
            raise ValueError("A preconfigured HTTPS redirect URI is required")
        if isinstance(lifetime_seconds, bool) or not isinstance(lifetime_seconds, int):
            raise ValueError("Transaction lifetime must be an integer")
        if lifetime_seconds < 60 or lifetime_seconds > 900:
            raise ValueError("Transaction lifetime must be between 60 and 900 seconds")
        self.store = store
        self.redirect_uri = redirect_uri
        self.lifetime_seconds = lifetime_seconds
        self.clock = clock or __import__("time").time

    @staticmethod
    def _digest_state(state: str) -> str:
        return hashlib.sha256(state.encode("utf-8")).hexdigest()

    def start(self) -> OIDCAuthorizationStart:
        now_value = self.clock()
        if isinstance(now_value, bool) or not isinstance(now_value, (int, float)):
            raise ValueError("Clock must return a numeric timestamp")
        now = int(now_value)
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(32)
        code_verifier = secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode("ascii")).digest()
        ).rstrip(b"=").decode("ascii")
        expires_at = now + self.lifetime_seconds
        self.store.create(
            OIDCAuthorizationTransaction(
                state_digest=self._digest_state(state),
                nonce=nonce,
                code_verifier=code_verifier,
                redirect_uri=self.redirect_uri,
                created_at=now,
                expires_at=expires_at,
            )
        )
        return OIDCAuthorizationStart(
            state=state,
            nonce=nonce,
            code_challenge=challenge,
            code_challenge_method="S256",
            redirect_uri=self.redirect_uri,
            expires_at=expires_at,
        )

    def consume_callback(self, state: str) -> OIDCAuthorizationTransaction:
        if not isinstance(state, str) or not state or len(state) > 256:
            raise ValueError("Invalid OIDC state")
        now_value = self.clock()
        if isinstance(now_value, bool) or not isinstance(now_value, (int, float)):
            raise ValueError("Clock must return a numeric timestamp")
        transaction = self.store.consume(self._digest_state(state), now=int(now_value))
        if transaction is None:
            raise ValueError("OIDC state is invalid, expired or already consumed")
        if transaction.redirect_uri != self.redirect_uri:
            raise ValueError("OIDC redirect URI does not match the configured callback")
        return transaction
