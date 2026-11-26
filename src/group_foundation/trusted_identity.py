"""Trusted-principal boundary and external identity binding primitives.

This module deliberately does not implement JWT/OIDC cryptography. A provider
adapter must verify the credential and return verified claims before this
boundary resolves an internal principal. Never pass caller-supplied actor IDs.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol


class AuthenticationError(Exception):
    """Credential or trusted-principal resolution failed."""


@dataclass(frozen=True, slots=True)
class VerifiedIdentityClaims:
    issuer: str
    subject: str
    audience: str
    issued_at: int
    expires_at: int
    not_before: int | None = None


@dataclass(frozen=True, slots=True)
class ExternalIdentityBinding:
    issuer: str
    subject: str
    principal_id: str
    employee_id: str
    active: bool = True


@dataclass(frozen=True, slots=True)
class TrustedPrincipal:
    principal_id: str
    employee_id: str
    issuer: str
    subject: str


@dataclass(frozen=True, slots=True)
class TrustedRequestContext:
    """A principal context produced only after credential verification/resolution."""
    principal: TrustedPrincipal
    authenticated_at: str
    authentication_method: str
    expires_at: int | None = None


class CredentialVerifier(Protocol):
    def verify(self, credential: str) -> VerifiedIdentityClaims:
        """Verify signature/provider state and return claims only after success."""
        ...


class IdentityBindingStore(Protocol):
    def add(self, binding: ExternalIdentityBinding) -> None:
        ...

    def set_active(self, issuer: str, subject: str, active: bool) -> None:
        ...

    def get(self, issuer: str, subject: str) -> ExternalIdentityBinding | None:
        ...


class InMemoryIdentityBindingStore:
    """Process-local reference store for unit tests and development only."""

    def __init__(self) -> None:
        self._items: dict[tuple[str, str], ExternalIdentityBinding] = {}

    def add(self, binding: ExternalIdentityBinding) -> None:
        key = (binding.issuer, binding.subject)
        if key in self._items or any(
            item.principal_id == binding.principal_id or item.employee_id == binding.employee_id
            for item in self._items.values()
        ):
            raise ValueError("External subject, principal or employee is already bound")
        self._items[key] = binding

    def set_active(self, issuer: str, subject: str, active: bool) -> None:
        key = (issuer, subject)
        if key not in self._items:
            raise KeyError("External identity binding not found")
        from dataclasses import replace
        self._items[key] = replace(self._items[key], active=bool(active))

    def get(self, issuer: str, subject: str) -> ExternalIdentityBinding | None:
        return self._items.get((issuer, subject))


class SQLiteIdentityBindingStore:
    """SQLite reference store; pass the Foundation SQLite connection."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS external_identity_bindings (
                issuer TEXT NOT NULL,
                subject TEXT NOT NULL,
                principal_id TEXT NOT NULL UNIQUE,
                employee_id TEXT NOT NULL UNIQUE,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                PRIMARY KEY (issuer, subject)
            )
            """
        )

    def add(self, binding: ExternalIdentityBinding) -> None:
        if not all((binding.issuer.strip(), binding.subject.strip(),
                    binding.principal_id.strip(), binding.employee_id.strip())):
            raise ValueError("Issuer, subject, principal and employee are required")
        try:
            self.connection.execute(
                """INSERT INTO external_identity_bindings
                   (issuer, subject, principal_id, employee_id, active, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (binding.issuer, binding.subject, binding.principal_id,
                 binding.employee_id, int(binding.active),
                 datetime.now(timezone.utc).isoformat()),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError("External subject, principal or employee is already bound") from exc

    def set_active(self, issuer: str, subject: str, active: bool) -> None:
        cursor = self.connection.execute(
            "UPDATE external_identity_bindings SET active = ? WHERE issuer = ? AND subject = ?",
            (int(active), issuer, subject),
        )
        if cursor.rowcount != 1:
            raise KeyError("External identity binding not found")

    def get(self, issuer: str, subject: str) -> ExternalIdentityBinding | None:
        row = self.connection.execute(
            """SELECT issuer, subject, principal_id, employee_id, active
               FROM external_identity_bindings WHERE issuer = ? AND subject = ?""",
            (issuer, subject),
        ).fetchone()
        if row is None:
            return None
        return ExternalIdentityBinding(row[0], row[1], row[2], row[3], bool(row[4]))


class AuthenticationBoundary:
    """Validates verified claims and resolves them to a single active binding."""

    def __init__(
        self, verifier: CredentialVerifier, bindings: IdentityBindingStore,
        *, expected_issuer: str, expected_audience: str, clock=None,
    ) -> None:
        if not expected_issuer.strip() or not expected_audience.strip():
            raise ValueError("Expected issuer and audience are mandatory")
        self.verifier = verifier
        self.bindings = bindings
        self.expected_issuer = expected_issuer
        self.expected_audience = expected_audience
        self.clock = clock or (lambda: int(datetime.now(timezone.utc).timestamp()))

    def authenticate(self, credential: str) -> TrustedRequestContext:
        if not credential or not credential.strip():
            raise AuthenticationError("Credential is required")
        try:
            claims = self.verifier.verify(credential)
        except Exception as exc:
            raise AuthenticationError("Credential verification failed") from exc

        now = int(self.clock())
        if claims.issuer != self.expected_issuer:
            raise AuthenticationError("Untrusted credential issuer")
        if claims.audience != self.expected_audience:
            raise AuthenticationError("Credential audience mismatch")
        if not claims.subject.strip():
            raise AuthenticationError("Credential subject is missing")
        if claims.issued_at > now or claims.expires_at <= now:
            raise AuthenticationError("Credential is expired or not yet valid")
        if claims.not_before is not None and claims.not_before > now:
            raise AuthenticationError("Credential is not yet valid")

        binding = self.bindings.get(claims.issuer, claims.subject)
        if binding is None or not binding.active:
            raise AuthenticationError("External identity is unmapped or inactive")
        principal = TrustedPrincipal(
            binding.principal_id, binding.employee_id, claims.issuer, claims.subject,
        )
        return TrustedRequestContext(
            principal=principal,
            authenticated_at=datetime.fromtimestamp(now, timezone.utc).isoformat(),
            authentication_method="verified_external_credential",
            expires_at=claims.expires_at,
        )
