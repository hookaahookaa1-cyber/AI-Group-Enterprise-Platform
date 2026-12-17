""""Provider-neutral exchange of Cloud Run bootstrap proof for internal credentials.

Google token signature/audience verification lives in cloud_run_identity.py.
This boundary consumes the bootstrap token's digest once, resolves an
Owner-provisioned workload binding, and delegates internal credential signing.
It does not grant Foundation permissions.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .cloud_run_identity import CloudRunIdentityTokenVerifier
from .trusted_identity import AuthenticationError, WorkloadCredentialReplayStore


@dataclass(frozen=True, slots=True)
class CloudRunWorkloadRegistration:
    google_issuer: str
    google_subject: str
    internal_issuer: str
    internal_subject: str
    active: bool = True


class CloudRunWorkloadRegistrationStore(Protocol):
    def get(self, issuer: str, subject: str) -> CloudRunWorkloadRegistration | None: ...


class InternalWorkloadCredentialIssuer(Protocol):
    def issue(self, *, issuer: str, subject: str, audience: str,
              lifetime_seconds: int) -> str: ...


class WorkloadExchangeAuditSink(Protocol):
    def record(self, *, outcome: str, internal_subject: str | None,
               reason_code: str) -> None: ...


class CloudRunWorkloadCredentialExchange:
    """Exchange verified Cloud Run bootstrap proof for a bounded internal token."""

    def __init__(
        self, verifier: CloudRunIdentityTokenVerifier,
        registrations: CloudRunWorkloadRegistrationStore,
        replay_store: WorkloadCredentialReplayStore,
        issuer: InternalWorkloadCredentialIssuer,
        audit: WorkloadExchangeAuditSink, *,
        internal_issuer: str, internal_audience: str,
        lifetime_seconds: int = 900,
    ) -> None:
        if not isinstance(internal_issuer, str) or not internal_issuer.strip():
            raise ValueError("Internal workload issuer is required")
        if not isinstance(internal_audience, str) or not internal_audience.strip():
            raise ValueError("Internal workload audience is required")
        if isinstance(lifetime_seconds, bool) or not isinstance(lifetime_seconds, int) or not 60 <= lifetime_seconds <= 900:
            raise ValueError("Internal workload credential lifetime must be 60–900 seconds")
        if any(item is None for item in (verifier, registrations, replay_store, issuer, audit)):
            raise ValueError("Verifier, registration store, replay store, issuer and audit sink are required")
        self.verifier, self.registrations = verifier, registrations
        self.replay_store, self.issuer, self.audit = replay_store, issuer, audit
        self.internal_issuer, self.internal_audience = internal_issuer, internal_audience
        self.lifetime_seconds = lifetime_seconds

    def exchange(self, google_identity_token: str) -> str:
        internal_subject = None
        try:
            claims = self.verifier.verify(google_identity_token)
            if not claims.credential_id:
                raise AuthenticationError("Cloud Run bootstrap token has no replay identifier")
            if not self.replay_store.consume(
                claims.issuer, claims.subject, claims.credential_id, claims.expires_at,
            ):
                raise AuthenticationError("Cloud Run bootstrap token replay detected")
            registration = self.registrations.get(claims.issuer, claims.subject)
            if (
                not isinstance(registration, CloudRunWorkloadRegistration)
                or not isinstance(registration.active, bool)
                or not registration.active
                or registration.google_issuer != claims.issuer
                or registration.google_subject != claims.subject
                or registration.internal_issuer != self.internal_issuer
                or not isinstance(registration.internal_subject, str)
                or not registration.internal_subject.strip()
            ):
                raise AuthenticationError("Cloud Run workload is not registered or active")
            internal_subject = registration.internal_subject
        except Exception as exchange_error:
            # Before the issuer side effect, this exchange can safely record denial.
            # If that audit append also fails, preserve the original fail-closed
            # exchange error and expose only a bounded, non-sensitive diagnostic.
            try:
                self.audit.record(
                    outcome="denied", internal_subject=internal_subject,
                    reason_code="bootstrap_verification_or_exchange_failed",
                )
            except Exception:
                exchange_error.add_note(
                    "The denial audit append also failed; the primary exchange failure was preserved."
                )
                raise exchange_error from None
            raise

        # From this point onward, an exception or malformed response may follow a
        # committed issuance. Never mislabel that outcome as denied. The governing
        # reconciliation contract requires an explicit UNKNOWN path; this reference
        # boundary preserves uncertainty until that interface is approved.
        credential = self.issuer.issue(
            issuer=self.internal_issuer, subject=internal_subject,
            audience=self.internal_audience, lifetime_seconds=self.lifetime_seconds,
        )
        if not isinstance(credential, str) or not credential.strip():
            raise AuthenticationError("Internal credential issuer returned no credential")
        self.audit.record(outcome="issued", internal_subject=internal_subject,
                          reason_code="registered_workload")
        return credential


class SQLiteCloudRunWorkloadRegistrationStore:
    """Durable SQLite reference adapter for Owner-provisioned workload bindings.

    The connection lifecycle and transaction ownership remain with the caller.
    This adapter stores identifiers and status only, never credentials.
    """

    def __init__(self, connection) -> None:
        import sqlite3
        if not isinstance(connection, sqlite3.Connection):
            raise ValueError("A SQLite connection is required")
        self.connection = connection
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS cloud_run_workload_registrations (
                google_issuer TEXT NOT NULL,
                google_subject TEXT NOT NULL,
                internal_issuer TEXT NOT NULL,
                internal_subject TEXT NOT NULL UNIQUE,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                PRIMARY KEY (google_issuer, google_subject)
            )"""
        )

    @staticmethod
    def _validate(registration: CloudRunWorkloadRegistration) -> None:
        if not isinstance(registration, CloudRunWorkloadRegistration):
            raise ValueError("A Cloud Run workload registration is required")
        values = (
            registration.google_issuer, registration.google_subject,
            registration.internal_issuer, registration.internal_subject,
        )
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise ValueError("Workload registration identifiers must be non-empty text")
        if not isinstance(registration.active, bool):
            raise ValueError("Workload registration active state must be boolean")

    def add(self, registration: CloudRunWorkloadRegistration) -> None:
        from datetime import datetime, timezone
        import sqlite3
        self._validate(registration)
        try:
            self.connection.execute(
                """INSERT INTO cloud_run_workload_registrations
                   (google_issuer, google_subject, internal_issuer, internal_subject, active, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (registration.google_issuer, registration.google_subject,
                 registration.internal_issuer, registration.internal_subject,
                 int(registration.active), datetime.now(timezone.utc).isoformat()),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError("Cloud Run identity or internal workload is already registered") from exc

    def set_active(self, issuer: str, subject: str, active: bool) -> None:
        if not isinstance(active, bool):
            raise ValueError("Workload registration active state must be boolean")
        cursor = self.connection.execute(
            """UPDATE cloud_run_workload_registrations SET active = ?
               WHERE google_issuer = ? AND google_subject = ?""",
            (int(active), issuer, subject),
        )
        if cursor.rowcount != 1:
            raise KeyError("Cloud Run workload registration not found")

    def get(self, issuer: str, subject: str) -> CloudRunWorkloadRegistration | None:
        row = self.connection.execute(
            """SELECT google_issuer, google_subject, internal_issuer, internal_subject, active
               FROM cloud_run_workload_registrations
               WHERE google_issuer = ? AND google_subject = ?""",
            (issuer, subject),
        ).fetchone()
        if row is None:
            return None
        return CloudRunWorkloadRegistration(
            row[0], row[1], row[2], row[3], bool(row[4]),
        )
