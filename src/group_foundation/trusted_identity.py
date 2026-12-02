"""Trusted-principal boundary and external identity binding primitives.

This module deliberately does not implement JWT/OIDC cryptography. A provider
adapter must verify the credential and return verified claims before this
boundary resolves an internal principal. Never pass caller-supplied actor IDs.
"""
from __future__ import annotations

import sqlite3
import secrets
from uuid import uuid4
from dataclasses import dataclass, replace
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
    nonce: str | None = None
    credential_id: str | None = None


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


@dataclass(frozen=True, slots=True, weakref_slot=True)
class TrustedRequestContext:
    """A principal context produced only after credential verification/resolution."""
    principal: TrustedPrincipal
    authenticated_at: str
    authentication_method: str
    expires_at: int | None = None
    session_id: str | None = None
    csrf_token: str | None = None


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
        if not isinstance(binding, ExternalIdentityBinding):
            raise ValueError("An external identity binding record is required")
        if not all(
            isinstance(value, str) and value.strip()
            for value in (binding.issuer, binding.subject, binding.principal_id, binding.employee_id)
        ) or not isinstance(binding.active, bool):
            raise ValueError("Binding identifiers must be non-empty text and active must be boolean")
        key = (binding.issuer, binding.subject)
        if key in self._items or any(
            item.principal_id == binding.principal_id or item.employee_id == binding.employee_id
            for item in self._items.values()
        ):
            raise ValueError("External subject, principal or employee is already bound")
        self._items[key] = binding

    def set_active(self, issuer: str, subject: str, active: bool) -> None:
        if not isinstance(active, bool):
            raise ValueError("External identity active state must be boolean")
        key = (issuer, subject)
        if key not in self._items:
            raise KeyError("External identity binding not found")
        from dataclasses import replace
        self._items[key] = replace(self._items[key], active=bool(active))

    def get(self, issuer: str, subject: str) -> ExternalIdentityBinding | None:
        return self._items.get((issuer, subject))


def _identity_binding_schema_migrations():
    # Import lazily: ai_group_platform.__init__ composes Foundation/TIA modules,
    # so importing its submodule at module load time would create a cycle.
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_external_identity_bindings",
            statements=(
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
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*) = 6
                   AND SUM(name='issuer' AND type='TEXT' AND "notnull"=1 AND pk=1) = 1
                   AND SUM(name='subject' AND type='TEXT' AND "notnull"=1 AND pk=2) = 1
                   AND SUM(name='principal_id' AND type='TEXT' AND "notnull"=1 AND pk=0) = 1
                   AND SUM(name='employee_id' AND type='TEXT' AND "notnull"=1 AND pk=0) = 1
                   AND SUM(name='active' AND type='INTEGER' AND "notnull"=1
                           AND dflt_value='1' AND pk=0) = 1
                   AND SUM(name='created_at' AND type='TEXT' AND "notnull"=1 AND pk=0) = 1
                FROM pragma_table_info('external_identity_bindings')
                """,
                """
                SELECT COUNT(*) = 1
                FROM pragma_index_list('external_identity_bindings') AS indexes
                WHERE indexes."unique"=1 AND indexes.origin='u'
                  AND (SELECT COUNT(*) FROM pragma_index_info(indexes.name))=1
                  AND (SELECT name FROM pragma_index_info(indexes.name))='principal_id'
                """,
                """
                SELECT COUNT(*) = 1
                FROM pragma_index_list('external_identity_bindings') AS indexes
                WHERE indexes."unique"=1 AND indexes.origin='u'
                  AND (SELECT COUNT(*) FROM pragma_index_info(indexes.name))=1
                  AND (SELECT name FROM pragma_index_info(indexes.name))='employee_id'
                """,
                """
                SELECT COUNT(*) = 3
                   AND SUM("unique"=1)=3
                   AND SUM(origin='pk')=1
                   AND SUM(origin='u')=2
                FROM pragma_index_list('external_identity_bindings')
                """,
                """
                SELECT COUNT(*)=0
                FROM pragma_foreign_key_list('external_identity_bindings')
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1
                    FROM external_identity_bindings
                    WHERE typeof(issuer) <> 'text' OR trim(issuer)=''
                       OR typeof(subject) <> 'text' OR trim(subject)=''
                       OR typeof(principal_id) <> 'text' OR trim(principal_id)=''
                       OR typeof(employee_id) <> 'text' OR trim(employee_id)=''
                       OR typeof(active) <> 'integer' OR active NOT IN (0, 1)
                       OR typeof(created_at) <> 'text' OR trim(created_at)=''
                )
                """,
            ),
        ),
    )


class SQLiteIdentityBindingStore:
    """SQLite reference store; pass the Foundation SQLite connection."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

        migrations = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            # Existing schemas are read-only verified inside caller transactions.
            # First-time adoption must happen before a Unit-of-Work begins.
            migrations.verify(
                "group_foundation.identity_bindings",
                _identity_binding_schema_migrations(),
            )
        else:
            migrations.apply(
                "group_foundation.identity_bindings",
                _identity_binding_schema_migrations(),
            )

    def add(self, binding: ExternalIdentityBinding) -> None:
        if not isinstance(binding, ExternalIdentityBinding):
            raise ValueError("An external identity binding record is required")
        if not all(
            isinstance(value, str) and value.strip()
            for value in (binding.issuer, binding.subject, binding.principal_id, binding.employee_id)
        ) or not isinstance(binding.active, bool):
            raise ValueError("Binding identifiers must be non-empty text and active must be boolean")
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
        if not isinstance(active, bool):
            raise ValueError("External identity active state must be boolean")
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



@dataclass(frozen=True, slots=True)
class IdentitySession:
    session_id: str
    principal_id: str
    employee_id: str
    issuer: str
    subject: str
    authenticated_at: str
    expires_at: int
    revoked_at: str | None = None
    revocation_reason: str = ""
    csrf_token_digest: str = ""

    @property
    def active(self) -> bool:
        return self.revoked_at is None


@dataclass(frozen=True, slots=True)
class IdentitySessionSummary:
    """Owner-visible session inventory with external subject/issuer withheld."""

    session_id: str
    principal_id: str
    employee_id: str
    authenticated_at: str
    expires_at: int
    revoked_at: str | None
    revocation_reason: str

    @property
    def active(self) -> bool:
        return self.revoked_at is None


class IdentitySessionStore(Protocol):
    def create(self, session: IdentitySession) -> None: ...
    def get(self, session_id: str) -> IdentitySession | None: ...
    def revoke(self, session_id: str, *, reason: str = "") -> IdentitySession: ...
    def list_for_employee(self, employee_id: str) -> tuple[IdentitySession, ...]: ...


class InMemoryIdentitySessionStore:
    """Process-local session adapter for unit tests and development."""
    def __init__(self) -> None:
        self._items: dict[str, IdentitySession] = {}

    def create(self, session: IdentitySession) -> None:
        if session.session_id in self._items:
            raise ValueError("Session identifier already exists")
        self._items[session.session_id] = session

    def get(self, session_id: str) -> IdentitySession | None:
        return self._items.get(session_id)

    def list_for_employee(self, employee_id: str) -> tuple[IdentitySession, ...]:
        return tuple(sorted((s for s in self._items.values() if s.employee_id == employee_id), key=lambda s: s.authenticated_at))

    def revoke(self, session_id: str, *, reason: str = "") -> IdentitySession:
        from dataclasses import replace
        session = self.get(session_id)
        if session is None:
            raise KeyError("Session not found")
        if session.revoked_at is None:
            session = replace(session, revoked_at=datetime.now(timezone.utc).isoformat(),
                              revocation_reason=reason)
            self._items[session_id] = session
        return session


def _identity_session_schema_migrations():
    # Lazy import avoids the ai_group_platform package's Foundation/TIA composition cycle.
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_identity_sessions_with_csrf_digest",
            conditional_statements=(
                (
                    """
                    SELECT EXISTS (
                        SELECT 1 FROM sqlite_master
                        WHERE type='table' AND name='identity_sessions'
                    ) AND NOT EXISTS (
                        SELECT 1 FROM pragma_table_info('identity_sessions')
                        WHERE name='csrf_token_digest'
                    )
                    """,
                    "ALTER TABLE identity_sessions ADD COLUMN csrf_token_digest TEXT NOT NULL DEFAULT ''",
                ),
            ),
            statements=(
                """
                CREATE TABLE IF NOT EXISTS identity_sessions (
                    session_id TEXT PRIMARY KEY,
                    principal_id TEXT NOT NULL,
                    employee_id TEXT NOT NULL,
                    issuer TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    authenticated_at TEXT NOT NULL,
                    expires_at INTEGER NOT NULL,
                    revoked_at TEXT,
                    revocation_reason TEXT NOT NULL DEFAULT '',
                    csrf_token_digest TEXT NOT NULL DEFAULT ''
                )
                """,
                """
                CREATE INDEX IF NOT EXISTS idx_identity_sessions_principal
                ON identity_sessions(principal_id, expires_at)
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*)=10
                   AND SUM(name='session_id' AND type='TEXT' AND "notnull"=0 AND pk=1)=1
                   AND SUM(name='principal_id' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
                   AND SUM(name='employee_id' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
                   AND SUM(name='issuer' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
                   AND SUM(name='subject' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
                   AND SUM(name='authenticated_at' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
                   AND SUM(name='expires_at' AND type='INTEGER' AND "notnull"=1 AND pk=0)=1
                   AND SUM(name='revoked_at' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
                   AND SUM(name='revocation_reason' AND type='TEXT' AND "notnull"=1
                           AND dflt_value=quote('') AND pk=0)=1
                   AND SUM(name='csrf_token_digest' AND type='TEXT' AND "notnull"=1
                           AND dflt_value=quote('') AND pk=0)=1
                FROM pragma_table_info('identity_sessions')
                """,
                """
                SELECT COUNT(*)=2
                   AND SUM("unique"=1)=1
                   AND SUM(origin='pk')=1
                   AND SUM(name='idx_identity_sessions_principal'
                           AND "unique"=0 AND origin='c' AND partial=0)=1
                FROM pragma_index_list('identity_sessions')
                """,
                """
                SELECT COUNT(*)=2
                   AND SUM(seqno=0 AND name='principal_id')=1
                   AND SUM(seqno=1 AND name='expires_at')=1
                FROM pragma_index_info('idx_identity_sessions_principal')
                """,
                """
                SELECT COUNT(*)=0
                FROM pragma_foreign_key_list('identity_sessions')
                """,
                """
                SELECT COUNT(*)=0
                FROM sqlite_master
                WHERE type='trigger' AND tbl_name='identity_sessions'
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1
                    FROM identity_sessions
                    WHERE typeof(session_id)<>'text' OR trim(session_id)=''
                       OR typeof(principal_id)<>'text' OR trim(principal_id)=''
                       OR typeof(employee_id)<>'text' OR trim(employee_id)=''
                       OR typeof(issuer)<>'text' OR trim(issuer)=''
                       OR typeof(subject)<>'text' OR trim(subject)=''
                       OR typeof(authenticated_at)<>'text' OR trim(authenticated_at)=''
                       OR typeof(expires_at)<>'integer' OR expires_at<=0
                       OR (revoked_at IS NOT NULL
                           AND (typeof(revoked_at)<>'text' OR trim(revoked_at)=''))
                       OR typeof(revocation_reason)<>'text'
                       OR typeof(csrf_token_digest)<>'text'
                )
                """,
            ),
        ),
    )


class SQLiteIdentitySessionStore:
    """Durable SQLite reference session store; not a production session service."""
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

        migrations = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            migrations.verify(
                "group_foundation.identity_sessions",
                _identity_session_schema_migrations(),
            )
        else:
            migrations.apply(
                "group_foundation.identity_sessions",
                _identity_session_schema_migrations(),
            )

    def create(self, session: IdentitySession) -> None:
        self.connection.execute(
            """INSERT INTO identity_sessions
               (session_id, principal_id, employee_id, issuer, subject,
                authenticated_at, expires_at, revoked_at, revocation_reason, csrf_token_digest)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (session.session_id, session.principal_id, session.employee_id,
             session.issuer, session.subject, session.authenticated_at,
             session.expires_at, session.revoked_at, session.revocation_reason,
             session.csrf_token_digest),
        )

    def get(self, session_id: str) -> IdentitySession | None:
        row = self.connection.execute(
            """SELECT session_id, principal_id, employee_id, issuer, subject,
                      authenticated_at, expires_at, revoked_at, revocation_reason,
                      csrf_token_digest
               FROM identity_sessions WHERE session_id = ?""",
            (session_id,),
        ).fetchone()
        return IdentitySession(*tuple(row)) if row is not None else None

    def list_for_employee(self, employee_id: str) -> tuple[IdentitySession, ...]:
        rows = self.connection.execute(
            "SELECT session_id, principal_id, employee_id, issuer, subject, authenticated_at, expires_at, revoked_at, revocation_reason, csrf_token_digest FROM identity_sessions WHERE employee_id = ? ORDER BY authenticated_at, session_id",
            (employee_id,),
        ).fetchall()
        return tuple(IdentitySession(*tuple(row)) for row in rows)

    def revoke(self, session_id: str, *, reason: str = "") -> IdentitySession:
        now = datetime.now(timezone.utc).isoformat()
        cursor = self.connection.execute(
            """UPDATE identity_sessions
               SET revoked_at = COALESCE(revoked_at, ?),
                   revocation_reason = CASE WHEN revoked_at IS NULL THEN ? ELSE revocation_reason END
               WHERE session_id = ?""",
            (now, reason, session_id),
        )
        if cursor.rowcount != 1:
            raise KeyError("Session not found")
        result = self.get(session_id)
        assert result is not None
        return result


class AuthenticationBoundary:
    """Validates verified claims and resolves them to a single active binding."""

    def __init__(
        self, verifier: CredentialVerifier, bindings: IdentityBindingStore,
        *, expected_issuer: str, expected_audience: str, clock=None,
    ) -> None:
        if (
            not isinstance(expected_issuer, str) or not expected_issuer.strip()
            or not isinstance(expected_audience, str) or not expected_audience.strip()
        ):
            raise ValueError("Expected issuer and audience are mandatory text values")
        self.verifier = verifier
        self.bindings = bindings
        self.expected_issuer = expected_issuer
        self.expected_audience = expected_audience
        self.clock = clock or (lambda: int(datetime.now(timezone.utc).timestamp()))

    def authenticate(self, credential: str) -> TrustedRequestContext:
        if not isinstance(credential, str) or not credential.strip():
            raise AuthenticationError("Credential is required")
        try:
            claims = self.verifier.verify(credential)
        except Exception as exc:
            raise AuthenticationError("Credential verification failed") from exc

        if not isinstance(claims, VerifiedIdentityClaims):
            raise AuthenticationError("Credential verifier returned malformed claims")
        if (
            not isinstance(claims.issuer, str) or not claims.issuer.strip()
            or not isinstance(claims.subject, str) or not claims.subject.strip()
            or not isinstance(claims.audience, str) or not claims.audience.strip()
            or isinstance(claims.issued_at, bool) or not isinstance(claims.issued_at, int)
            or isinstance(claims.expires_at, bool) or not isinstance(claims.expires_at, int)
            or claims.issued_at < 0
            or claims.expires_at <= 0
            or claims.issued_at >= claims.expires_at
            or (claims.nonce is not None and (not isinstance(claims.nonce, str) or not claims.nonce.strip()))
            or (
                claims.not_before is not None
                and (
                    isinstance(claims.not_before, bool)
                    or not isinstance(claims.not_before, int)
                    or claims.not_before < 0
                    or claims.not_before >= claims.expires_at
                )
            )
        ):
            raise AuthenticationError("Credential verifier returned malformed claims")

        now = int(self.clock())
        if claims.issuer != self.expected_issuer:
            raise AuthenticationError("Untrusted credential issuer")
        if claims.audience != self.expected_audience:
            raise AuthenticationError("Credential audience mismatch")
        if claims.issued_at > now or claims.expires_at <= now:
            raise AuthenticationError("Credential is expired or not yet valid")
        if claims.not_before is not None and claims.not_before > now:
            raise AuthenticationError("Credential is not yet valid")

        binding = self.bindings.get(claims.issuer, claims.subject)
        if (
            not isinstance(binding, ExternalIdentityBinding)
            or binding.issuer != claims.issuer
            or binding.subject != claims.subject
            or not isinstance(binding.principal_id, str) or not binding.principal_id.strip()
            or not isinstance(binding.employee_id, str) or not binding.employee_id.strip()
            or not isinstance(binding.active, bool)
            or not binding.active
        ):
            raise AuthenticationError("External identity is unmapped, inactive or inconsistent")
        principal = TrustedPrincipal(
            binding.principal_id, binding.employee_id, claims.issuer, claims.subject,
        )
        return TrustedRequestContext(
            principal=principal,
            authenticated_at=datetime.fromtimestamp(now, timezone.utc).isoformat(),
            authentication_method="verified_external_credential",
            expires_at=claims.expires_at,
            session_id=uuid4().hex,
            csrf_token=secrets.token_urlsafe(32),
        )



class WorkloadCredentialReplayStore(Protocol):
    def consume(self, issuer: str, subject: str, credential_id: str, expires_at: int) -> bool:
        """Atomically accept a credential identifier once until its expiry."""
        ...


class InMemoryWorkloadCredentialReplayStore:
    """Process-local replay guard for tests and local development only."""

    def __init__(self) -> None:
        self._seen: dict[tuple[str, str, str], int] = {}

    def consume(self, issuer: str, subject: str, credential_id: str, expires_at: int) -> bool:
        now = int(datetime.now(timezone.utc).timestamp())
        self._seen = {key: expiry for key, expiry in self._seen.items() if expiry > now}
        key = (issuer, subject, credential_id)
        if key in self._seen:
            return False
        self._seen[key] = expires_at
        return True


class SQLiteWorkloadCredentialReplayStore:
    """SQLite reference replay guard with an adapter-owned consume boundary.

    Schema initialization participates in any caller-owned transaction and
    never commits or rolls it back. Each consume call requires an idle
    connection so its replay marker can be committed independently.
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS workload_credential_replays (
                issuer TEXT NOT NULL, subject TEXT NOT NULL,
                credential_id TEXT NOT NULL, expires_at INTEGER NOT NULL,
                PRIMARY KEY (issuer, subject, credential_id)
            )"""
        )

    def consume(self, issuer: str, subject: str, credential_id: str, expires_at: int) -> bool:
        if self.connection.in_transaction:
            raise RuntimeError(
                "Workload replay consumption requires an idle connection; "
                "the replay guard owns its atomic commit boundary"
            )
        now = int(datetime.now(timezone.utc).timestamp())
        try:
            self.connection.execute(
                "DELETE FROM workload_credential_replays WHERE expires_at<=?", (now,),
            )
        except BaseException:
            # Cleanup is part of this adapter-owned consume boundary too.
            # A failed DELETE can leave SQLite's implicit transaction active.
            self.connection.rollback()
            raise
        try:
            self.connection.execute(
                """INSERT INTO workload_credential_replays
                   (issuer,subject,credential_id,expires_at) VALUES (?,?,?,?)""",
                (issuer, subject, credential_id, expires_at),
            )
            self.connection.commit()
            return True
        except sqlite3.IntegrityError:
            self.connection.rollback()
            return False
        except BaseException:
            # A failed commit can leave SQLite's transaction active. Release
            # the adapter-owned boundary before propagating the failure.
            self.connection.rollback()
            raise


class _BoundedWorkloadCredentialVerifier:
    """Validate bounded claims and atomically consume the credential ID."""

    def __init__(
        self, verifier: CredentialVerifier, replay_store: WorkloadCredentialReplayStore,
        *, expected_issuer: str, expected_audience: str,
        max_lifetime_seconds: int, clock,
    ) -> None:
        self.verifier = verifier
        self.replay_store = replay_store
        self.expected_issuer = expected_issuer
        self.expected_audience = expected_audience
        self.max_lifetime_seconds = max_lifetime_seconds
        self.clock = clock

    def verify(self, credential: str) -> VerifiedIdentityClaims:
        claims = self.verifier.verify(credential)
        if not isinstance(claims, VerifiedIdentityClaims):
            raise AuthenticationError("Workload verifier returned malformed claims")
        if (
            not isinstance(claims.issuer, str) or not claims.issuer.strip()
            or not isinstance(claims.subject, str) or not claims.subject.strip()
            or not isinstance(claims.audience, str) or not claims.audience.strip()
            or isinstance(claims.issued_at, bool) or not isinstance(claims.issued_at, int)
            or isinstance(claims.expires_at, bool) or not isinstance(claims.expires_at, int)
            or not isinstance(claims.credential_id, str) or not claims.credential_id.strip()
        ):
            raise AuthenticationError("Workload credential claims are malformed or lack a unique credential ID")
        now = int(self.clock())
        if claims.issuer != self.expected_issuer or claims.audience != self.expected_audience:
            raise AuthenticationError("Workload credential issuer or audience mismatch")
        if claims.issued_at > now or claims.expires_at <= now:
            raise AuthenticationError("Workload credential is expired or not yet valid")
        if claims.expires_at - claims.issued_at > self.max_lifetime_seconds:
            raise AuthenticationError("Workload credential lifetime exceeds policy")
        if claims.not_before is not None and (
            isinstance(claims.not_before, bool)
            or not isinstance(claims.not_before, int)
            or claims.not_before > now
        ):
            raise AuthenticationError("Workload credential is not yet valid")
        if not self.replay_store.consume(
            claims.issuer, claims.subject, claims.credential_id, claims.expires_at,
        ):
            raise AuthenticationError("Workload credential replay detected")
        return claims


class WorkloadIdentityBoundary:
    """Provider-neutral, short-lived, replay-protected workload credential boundary.

    The injected verifier owns signature/attestation verification. This boundary
    enforces a maximum token lifetime, issuer/audience binding, unique credential
    IDs and one-time use before resolving the internal identity binding.
    It does not provision credentials or grant business permissions.
    """

    def __init__(
        self, verifier: CredentialVerifier, bindings: IdentityBindingStore, *,
        replay_store: WorkloadCredentialReplayStore,
        expected_issuer: str, expected_audience: str,
        max_lifetime_seconds: int = 900, clock=None,
    ) -> None:
        if (
            isinstance(max_lifetime_seconds, bool)
            or not isinstance(max_lifetime_seconds, int)
            or not 1 <= max_lifetime_seconds <= 3600
        ):
            raise ValueError("max_lifetime_seconds must be between 1 and 3600")
        if replay_store is None:
            raise ValueError("a replay-protection store is required")
        self.clock = clock or (lambda: int(datetime.now(timezone.utc).timestamp()))
        bounded = _BoundedWorkloadCredentialVerifier(
            verifier, replay_store, expected_issuer=expected_issuer,
            expected_audience=expected_audience,
            max_lifetime_seconds=max_lifetime_seconds, clock=self.clock,
        )
        self._boundary = AuthenticationBoundary(
            bounded, bindings, expected_issuer=expected_issuer,
            expected_audience=expected_audience, clock=self.clock,
        )

    def authenticate(self, credential: str) -> TrustedRequestContext:
        context = self._boundary.authenticate(credential)
        return replace(context, authentication_method="verified_workload_credential")
