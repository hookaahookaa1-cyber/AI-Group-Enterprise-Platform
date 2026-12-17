"""Small application facade for the Holding Foundation registry.

This composes domain use cases without binding them to an API, database or host.
The in-memory adapter is intentionally explicit and development-only.
"""

from __future__ import annotations

from uuid import uuid4
import sqlite3
import hashlib
import hmac
import re
import weakref
from datetime import datetime, timezone

from .models import (Assignment, AssignmentStatus, Business, Company, Department, Employee, Group, JobRole, LegalEntity, PrincipalIdentity, ReportingRelationship, RolePermissionGrant, Scope)
from .repository import InMemoryRegistryRepository, PermissionGrant, RegistryRepository
from .services import AccessController, IdentityLifecycleService, RegistryService
from .governance import DecisionPolicyService
from .correlation import correlation_context
from .errors import AccessDeniedError, AuditAppendNotConfirmedError, RecordNotFoundError
from .models import IdentityStatus
from .evidence import EvidenceRegistryService, EvidenceContentStore
from .trusted_identity import (
    AuthenticationBoundary, AuthenticationError, CredentialVerifier, ExternalIdentityBinding,
    IdentityBindingStore, IdentitySessionStore,
    IdentitySession, IdentitySessionSummary, InMemoryIdentitySessionStore, SQLiteIdentitySessionStore,
    InMemoryIdentityBindingStore, SQLiteIdentityBindingStore, InMemoryWorkloadCredentialReplayStore, SQLiteWorkloadCredentialReplayStore, WorkloadCredentialReplayStore, TrustedRequestContext, TrustedPrincipal, WorkloadIdentityBoundary,
)


class FoundationApplication:
    def __init__(
        self, repository: RegistryRepository | None = None, *,
        credential_verifier: CredentialVerifier | None = None,
        expected_issuer: str | None = None, expected_audience: str | None = None,
        workload_credential_verifier: CredentialVerifier | None = None,
        workload_expected_issuer: str | None = None,
        workload_expected_audience: str | None = None,
        workload_max_lifetime_seconds: int = 900,
        workload_replay_store: WorkloadCredentialReplayStore | None = None,
        identity_binding_store: IdentityBindingStore | None = None,
        identity_session_store: IdentitySessionStore | None = None,
        evidence_content_store: EvidenceContentStore | None = None,
        evidence_require_encryption_at_rest: bool = False,
        evidence_require_retention_enforcement: bool = False,
    ) -> None:
        self.repository = repository if repository is not None else InMemoryRegistryRepository()
        self.registry = RegistryService(self.repository)
        self.evidence = (
            EvidenceRegistryService(
                self.repository, evidence_content_store,
                require_encryption_at_rest=evidence_require_encryption_at_rest,
                require_retention_enforcement=evidence_require_retention_enforcement,
            )
            if evidence_content_store is not None else None
        )
        integrity_verifier = (
            (lambda evidence_id: self.evidence.verify_integrity(
                evidence_id, actor_id="SYSTEM"
            ).status.value == "integrity_verified")
            if self.evidence is not None else None
        )
        # Read-only verifier for assessment/authorization adapters that must not
        # mutate evidence status or append audit records during a read operation.
        self.evidence_integrity_verifier = (
            self.evidence.check_integrity if self.evidence is not None else None
        )
        self.access = AccessController(
            self.repository, evidence_integrity_verifier=integrity_verifier
        )
        self.identity_lifecycle = IdentityLifecycleService(self.repository)
        self.governance = DecisionPolicyService(self.repository)
        repository_connection = getattr(self.repository, "connection", None)
        sqlite_backed = isinstance(repository_connection, sqlite3.Connection)
        self.identity_bindings = (
            identity_binding_store
            or getattr(self.repository, "identity_binding_store", None)
        )
        self.sessions = (
            identity_session_store
            or getattr(self.repository, "identity_session_store", None)
        )
        if self.identity_bindings is None:
            if repository_connection is not None and not sqlite_backed:
                raise ValueError("A non-SQLite Foundation repository must provide or receive an identity binding store")
            self.identity_bindings = getattr(self.repository, "_identity_binding_store", None)
            if self.identity_bindings is None:
                self.identity_bindings = (
                    SQLiteIdentityBindingStore(repository_connection)
                    if sqlite_backed else InMemoryIdentityBindingStore()
                )
                setattr(self.repository, "_identity_binding_store", self.identity_bindings)
        if self.sessions is None:
            if repository_connection is not None and not sqlite_backed:
                raise ValueError("A non-SQLite Foundation repository must provide or receive an identity session store")
            self.sessions = getattr(self.repository, "_identity_session_store", None)
            if self.sessions is None:
                self.sessions = (
                    SQLiteIdentitySessionStore(repository_connection)
                    if sqlite_backed else InMemoryIdentitySessionStore()
                )
                setattr(self.repository, "_identity_session_store", self.sessions)
        self.workload_authentication = None
        self.workload_replays = (
            workload_replay_store
            or getattr(self.repository, "workload_replay_store", None)
        )
        if self.workload_replays is None:
            if sqlite_backed:
                self.workload_replays = getattr(self.repository, "_workload_replay_store", None)
                if self.workload_replays is None:
                    self.workload_replays = SQLiteWorkloadCredentialReplayStore(repository_connection)
                    setattr(self.repository, "_workload_replay_store", self.workload_replays)
            elif repository_connection is not None and hasattr(repository_connection, "info"):
                if repository_connection.info.transaction_status != 0:
                    raise ValueError("PostgreSQL Foundation application composition requires an idle connection")
                from .postgres_trusted_identity import PostgreSQLWorkloadCredentialReplayStore
                self.workload_replays = PostgreSQLWorkloadCredentialReplayStore(repository_connection)
                # The application owns this one-time schema initialization boundary.
                repository_connection.commit()
            elif repository_connection is not None:
                raise ValueError("A non-SQLite Foundation repository must provide a workload replay store")
            else:
                self.workload_replays = getattr(self.repository, "_workload_replay_store", None)
                if self.workload_replays is None:
                    self.workload_replays = InMemoryWorkloadCredentialReplayStore()
                    setattr(self.repository, "_workload_replay_store", self.workload_replays)
        workload_configured = any((workload_credential_verifier, workload_expected_issuer, workload_expected_audience))
        if workload_configured:
            if workload_credential_verifier is None or not workload_expected_issuer or not workload_expected_audience:
                raise ValueError("Workload verifier, expected issuer and expected audience must be configured together")
            self.workload_authentication = WorkloadIdentityBoundary(
                workload_credential_verifier, self.identity_bindings,
                replay_store=self.workload_replays,
                expected_issuer=workload_expected_issuer,
                expected_audience=workload_expected_audience,
                max_lifetime_seconds=workload_max_lifetime_seconds,
            )
        self.authentication = None
        if credential_verifier is not None or expected_issuer is not None or expected_audience is not None:
            if credential_verifier is None or not expected_issuer or not expected_audience:
                raise ValueError("Verifier, expected issuer and expected audience must be configured together")
            self.authentication = AuthenticationBoundary(
                credential_verifier, self.identity_bindings,
                expected_issuer=expected_issuer, expected_audience=expected_audience,
            )
        # Contexts are accepted only when issued by this application instance.
        # This is an in-process development boundary, not a distributed session store.
        self._issued_contexts: dict[int, weakref.ReferenceType[TrustedRequestContext]] = {}

    def authenticate(self, credential: str) -> TrustedRequestContext:
        """Resolve a verified credential to an active registered workforce identity."""
        if self.authentication is None:
            raise AccessDeniedError("Authentication is not configured for this application")
        try:
            context = self.authentication.authenticate(credential)
        except AuthenticationError:
            from .repository import AuditEvent
            self._append_audit_in_transaction(AuditEvent(
                event_id=f"audit:authentication:failure:{uuid4().hex}",
                actor_id="SYSTEM", action="identity.authentication.failure",
                resource_type="authentication_attempt", resource_id="credential_attempt",
                scope_key="identity", outcome="denied",
                reason="Credential verification or trusted identity resolution failed",
            ))
            raise
        principal = context.principal
        employee = self.repository.get_employee(principal.employee_id)
        identity = self.repository.get_identity(principal.principal_id)
        if identity is not None and identity.employee_id != principal.employee_id:
            identity = None
        if employee is None or identity is None or IdentityStatus(identity.status) != IdentityStatus.ACTIVE:
            from .repository import AuditEvent
            self._append_audit_in_transaction(AuditEvent(
                event_id=f"audit:authentication:workforce-denied:{uuid4().hex}",
                actor_id="SYSTEM", action="identity.authentication.denied",
                resource_type="principal_identity", resource_id=principal.principal_id,
                scope_key=f"employee:{principal.employee_id}", outcome="denied",
                reason="Workforce identity is missing or not Active",
            ))
            raise AccessDeniedError("Trusted principal is not linked to an Active registered workforce identity")
        if context.session_id is None or context.expires_at is None:
            raise AccessDeniedError('Authentication boundary did not issue a bounded session')
        from .repository import AuditEvent
        # Session creation and its success audit record are one durable operation.
        # SQLite rolls both back if either write fails; the in-memory adapter is
        # explicitly non-durable and does not claim transactional rollback.
        if not isinstance(context.csrf_token, str) or not context.csrf_token:
            raise AccessDeniedError("Authentication boundary did not issue a CSRF token")
        with self.repository.transaction():
            self.sessions.create(IdentitySession(
                session_id=context.session_id, principal_id=principal.principal_id,
                employee_id=principal.employee_id, issuer=principal.issuer,
                subject=principal.subject, authenticated_at=context.authenticated_at,
                expires_at=context.expires_at,
                csrf_token_digest=hashlib.sha256(context.csrf_token.encode("utf-8")).hexdigest(),
            ))
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:authentication:success:{uuid4().hex}",
                actor_id=principal.employee_id, action="identity.authentication.success",
                resource_type="identity_session", resource_id=context.session_id,
                scope_key=f"employee:{principal.employee_id}", outcome="authenticated",
            ))
        self._track_context(context)
        return context


    def authenticate_virtual_agent(
        self, credential: str, *, role_id: str, scope: Scope,
    ) -> TrustedRequestContext:
        """Authenticate one registered virtual agent for its assigned role and scope."""
        if self.workload_authentication is None:
            raise AccessDeniedError("Workload identity verification is not configured")
        try:
            context = self.workload_authentication.authenticate(credential)
        except AuthenticationError as exc:
            from .repository import AuditEvent
            self._append_audit_in_transaction(AuditEvent(
                event_id=f"audit:workload-authentication:failure:{uuid4().hex}",
                actor_id="SYSTEM", action="identity.workload.authentication.failure",
                resource_type="workload_credential", resource_id="credential_attempt",
                scope_key="identity:workload", outcome="denied",
                reason="Workload credential verification or replay protection failed",
            ))
            raise AccessDeniedError("Workload credential was rejected") from exc
        principal = context.principal
        employee = self.repository.get_employee(principal.employee_id)
        identity = self.repository.get_identity(principal.principal_id)
        if identity is not None and identity.employee_id != principal.employee_id:
            identity = None
        if (
            employee is None or employee.workforce_type != "virtual"
            or identity is None or identity.principal_type != "virtual_agent"
            or IdentityStatus(identity.status) != IdentityStatus.ACTIVE
        ):
            from .repository import AuditEvent
            self._append_audit_in_transaction(AuditEvent(
                event_id=f"audit:workload-authentication:principal-denied:{uuid4().hex}",
                actor_id="SYSTEM", action="identity.workload.authentication.denied",
                resource_type="workload_identity", resource_id=principal.principal_id,
                scope_key=f"employee:{principal.employee_id}", outcome="denied",
                reason="Principal is not an Active registered virtual agent",
            ))
            raise AccessDeniedError("Workload principal is not an Active registered virtual agent")
        active_statuses = {
            AssignmentStatus.ASSIGNED, AssignmentStatus.ACCEPTED,
            AssignmentStatus.IN_PROGRESS, AssignmentStatus.PENDING_REVIEW,
            AssignmentStatus.PENDING_APPROVAL,
        }
        assigned = any(
            item.employee_id == principal.employee_id
            and item.role_id == role_id
            and AssignmentStatus(item.status) in active_statuses
            and item.scope.group_id == scope.group_id
            and (item.scope.company_id is None or item.scope.company_id == scope.company_id)
            and (item.scope.business_id is None or item.scope.business_id == scope.business_id)
            for item in self.repository.list_assignments(employee_id=principal.employee_id)
        )
        if not assigned:
            from .repository import AuditEvent
            self._append_audit_in_transaction(AuditEvent(
                event_id=f"audit:workload-authentication:assignment-denied:{uuid4().hex}",
                actor_id=principal.employee_id, action="identity.workload.assignment.denied",
                resource_type="workload_identity", resource_id=principal.principal_id,
                scope_key=f"business:{scope.business_id}", outcome="denied",
                reason="No active assignment matches the requested role and scope",
            ))
            raise AccessDeniedError("Virtual agent has no active assignment for this role and scope")
        if context.session_id is None or context.expires_at is None or not context.csrf_token:
            raise AccessDeniedError("Workload verifier did not issue a bounded authentication context")
        from .repository import AuditEvent
        with self.repository.transaction():
            self.sessions.create(IdentitySession(
                session_id=context.session_id, principal_id=principal.principal_id,
                employee_id=principal.employee_id, issuer=principal.issuer,
                subject=principal.subject, authenticated_at=context.authenticated_at,
                expires_at=context.expires_at,
                csrf_token_digest=hashlib.sha256(context.csrf_token.encode("utf-8")).hexdigest(),
            ))
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:workload-authentication:success:{uuid4().hex}",
                actor_id=principal.employee_id, action="identity.workload.authentication.success",
                resource_type="workload_identity", resource_id=principal.principal_id,
                scope_key=f"employee:{principal.employee_id}", outcome="authenticated",
            ))
        self._track_context(context)
        return context

    def _append_audit_in_transaction(self, event) -> None:
        """Persist a standalone audit event while joining any caller-owned transaction."""
        with self.repository.transaction():
            self.repository.append_audit(event)

    def _track_context(self, context: TrustedRequestContext) -> None:
        context_id = id(context)
        self._issued_contexts[context_id] = weakref.ref(
            context,
            lambda reference, key=context_id: self._discard_issued_context(key, reference),
        )

    def resume_session(self, session_id: str) -> TrustedRequestContext:
        """Resolve a Secure session-cookie ID into a fresh trusted request context."""
        if not isinstance(session_id, str) or re.fullmatch(r"[a-f0-9]{32}", session_id) is None:
            raise AuthenticationError("Session is invalid")
        session = self.sessions.get(session_id)
        now = int(datetime.now(timezone.utc).timestamp())
        if session is None or not session.active or session.expires_at <= now or not session.csrf_token_digest:
            raise AuthenticationError("Session is missing, expired, revoked or lacks CSRF state")
        binding = self.identity_bindings.get(session.issuer, session.subject)
        if (
            not isinstance(binding, ExternalIdentityBinding)
            or binding.issuer != session.issuer
            or binding.subject != session.subject
            or binding.principal_id != session.principal_id
            or binding.employee_id != session.employee_id
            or not isinstance(binding.active, bool)
            or not binding.active
        ):
            raise AuthenticationError("Session identity binding is inactive or inconsistent")
        employee = self.repository.get_employee(session.employee_id)
        identity = self.repository.get_identity(session.principal_id)
        if identity is not None and identity.employee_id != session.employee_id:
            identity = None
        if employee is None or identity is None or IdentityStatus(identity.status) != IdentityStatus.ACTIVE:
            raise AuthenticationError("Session workforce identity is not Active")
        context = TrustedRequestContext(
            principal=TrustedPrincipal(
                session.principal_id, session.employee_id, session.issuer, session.subject,
            ),
            authenticated_at=session.authenticated_at,
            authentication_method="secure_session_cookie",
            expires_at=session.expires_at,
            session_id=session.session_id,
        )
        self._track_context(context)
        return context

    def verify_csrf_token(self, session_id: str, csrf_token: str) -> bool:
        """Verify a browser CSRF token against the digest stored with its session."""
        if (
            not isinstance(session_id, str)
            or re.fullmatch(r"[a-f0-9]{32}", session_id) is None
            or not isinstance(csrf_token, str)
            or not csrf_token
            or len(csrf_token) > 256
        ):
            return False
        session = self.sessions.get(session_id)
        now = int(datetime.now(timezone.utc).timestamp())
        if session is None or not session.active or session.expires_at <= now:
            return False
        if not session.csrf_token_digest:
            return False
        supplied = hashlib.sha256(csrf_token.encode("utf-8")).hexdigest()
        return hmac.compare_digest(supplied, session.csrf_token_digest)

    def revoke_context_after_validation_failure(
        self, context: TrustedRequestContext, *, reason: str,
    ) -> bool:
        """Revoke a session created by this app when its immediate boundary check fails."""
        issued_reference = self._issued_contexts.get(id(context))
        if issued_reference is None or issued_reference() is not context:
            return False
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("A reason is required to revoke an unusable authentication context")
        session = self.sessions.get(context.session_id)
        if session is None or not session.active:
            return False
        from .repository import AuditEvent
        with self.repository.transaction():
            # Re-read inside the transaction so a concurrent logout/revocation
            # remains idempotent and the audit event describes an actual mutation.
            current = self.sessions.get(context.session_id)
            if current is None or not current.active:
                return False
            self.sessions.revoke(context.session_id, reason=reason)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:session:boundary-validation:{uuid4().hex}",
                actor_id="SYSTEM", action="identity_session.revoke_boundary_validation_failure",
                resource_type="identity_session", resource_id=context.session_id,
                scope_key=f"employee:{context.principal.employee_id}",
                outcome="revoked", reason=reason,
            ))
        return True

    def _discard_issued_context(self, context_id: int, reference) -> None:
        if self._issued_contexts.get(context_id) is reference:
            self._issued_contexts.pop(context_id, None)

    def _trusted_employee_id(self, context: TrustedRequestContext) -> str:
        issued_reference = self._issued_contexts.get(id(context))
        if issued_reference is None or issued_reference() is not context:
            raise AccessDeniedError("A request context issued by this application is required")
        if context.expires_at is None or context.expires_at <= int(datetime.now(timezone.utc).timestamp()):
            raise AccessDeniedError('Authenticated request context has expired')
        if context.session_id is None:
            raise AccessDeniedError('Authenticated request has no session identifier')
        principal = context.principal
        # PostgreSQL starts an implicit transaction for the first SELECT. Keep
        # every trusted-session/identity read inside the repository-owned
        # transaction boundary so a standalone authorization check does not
        # accidentally leave that transaction open and turn its audit receipt
        # into UNKNOWN. If a protected caller already owns a UoW, this nests
        # within it and leaves commit/rollback ownership with that caller.
        with self.repository.transaction():
            session = self.sessions.get(context.session_id)
            now = int(datetime.now(timezone.utc).timestamp())
            if (session is None or not session.active or session.expires_at <= now
                    or session.principal_id != principal.principal_id
                    or session.employee_id != principal.employee_id
                    or session.issuer != principal.issuer
                    or session.subject != principal.subject
                    or session.expires_at != context.expires_at
                    or session.authenticated_at != context.authenticated_at):
                raise AccessDeniedError('Authenticated session is missing, expired, revoked or mismatched')
            binding = self.identity_bindings.get(principal.issuer, principal.subject)
            if (
                not isinstance(binding, ExternalIdentityBinding)
                or binding.issuer != principal.issuer
                or binding.subject != principal.subject
                or binding.principal_id != principal.principal_id
                or binding.employee_id != principal.employee_id
                or not isinstance(binding.active, bool)
                or not binding.active
            ):
                raise AccessDeniedError("External identity binding is inactive or no longer matches")
            employee = self.repository.get_employee(principal.employee_id)
            identity = self.repository.get_identity(principal.principal_id)
            if identity is not None and identity.employee_id != principal.employee_id:
                identity = None
            if employee is None or identity is None or IdentityStatus(identity.status) != IdentityStatus.ACTIVE:
                raise AccessDeniedError("Workforce identity is not Active")
        return principal.employee_id


    def revoke_current_session_as(self, context: TrustedRequestContext, *, reason: str = "self_logout") -> None:
        """Revoke the caller's own authenticated session."""
        employee_id = self._trusted_employee_id(context)
        assert context.session_id is not None
        from .repository import AuditEvent
        with self.repository.transaction():
            self.sessions.revoke(context.session_id, reason=reason)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:session:self:{uuid4().hex}", actor_id=employee_id,
                action="identity_session.revoke_self", resource_type="identity_session",
                resource_id=context.session_id, scope_key=f"employee:{employee_id}",
                outcome="revoked", reason=reason,
            ))

    def revoke_session_as_owner(self, context: TrustedRequestContext, *, session_id: str, reason: str) -> None:
        """Owner-only administrative revocation; no session credential is exposed."""
        employee_id = self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Session administration requires the authenticated enrolled Owner")
        if not reason.strip():
            raise ValueError("A revocation reason is required")
        session = self.sessions.get(session_id)
        if session is None:
            raise RecordNotFoundError("Identity session not found")
        from .repository import AuditEvent
        with self.repository.transaction():
            self.sessions.revoke(session_id, reason=reason)
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:session:admin:{uuid4().hex}", actor_id=employee_id,
                action="identity_session.revoke_admin", resource_type="identity_session",
                resource_id=session_id, scope_key=f"employee:{session.employee_id}",
                outcome="revoked", reason=reason,
            ))

    def list_employee_sessions_as_owner(
        self, context: TrustedRequestContext, *, employee_id: str,
    ) -> tuple[IdentitySessionSummary, ...]:
        """Return redacted session metadata for one registered employee."""
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Session inventory requires the authenticated enrolled Owner")
        if self.repository.get_employee(employee_id) is None:
            raise RecordNotFoundError("Employee not found")
        sessions = self.sessions.list_for_employee(employee_id)
        from .repository import AuditEvent
        with self.repository.transaction():
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:session:inventory:{uuid4().hex}",
                actor_id=context.principal.employee_id,
                action="identity_session.inventory", resource_type="employee",
                resource_id=employee_id, scope_key=f"employee:{employee_id}",
                outcome="read",
            ))
        return tuple(IdentitySessionSummary(
            session_id=item.session_id, principal_id=item.principal_id,
            employee_id=item.employee_id, authenticated_at=item.authenticated_at,
            expires_at=item.expires_at, revoked_at=item.revoked_at,
            revocation_reason=item.revocation_reason,
        ) for item in sessions)

    def revoke_employee_sessions_as_owner(
        self, context: TrustedRequestContext, *, employee_id: str, reason: str,
    ) -> tuple[str, ...]:
        """Revoke all active sessions for one employee; each change is audited."""
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Bulk session revocation requires the authenticated enrolled Owner")
        if not reason.strip():
            raise ValueError("A revocation reason is required")
        if self.repository.get_employee(employee_id) is None:
            raise RecordNotFoundError("Employee not found")
        revoked_ids: list[str] = []
        from .repository import AuditEvent
        with self.repository.transaction():
            for session in self.sessions.list_for_employee(employee_id):
                if not session.active:
                    continue
                self.sessions.revoke(session.session_id, reason=reason)
                revoked_ids.append(session.session_id)
                self.repository.append_audit(AuditEvent(
                    event_id=f"audit:session:bulk:{uuid4().hex}",
                    actor_id=context.principal.employee_id,
                    action="identity_session.revoke_employee",
                    resource_type="identity_session", resource_id=session.session_id,
                    scope_key=f"employee:{employee_id}", outcome="revoked",
                    reason=reason,
                ))
        return tuple(revoked_ids)

    def bind_external_identity(
        self, context: TrustedRequestContext, binding: ExternalIdentityBinding,
    ) -> None:
        """Owner-only mapping; no bootstrap Owner or privilege is created here."""
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Only an already enrolled Owner may bind external identities")
        identity = self.repository.get_identity(binding.principal_id)
        if identity is not None and identity.employee_id != binding.employee_id:
            identity = None
        if identity is None or IdentityStatus(identity.status) != IdentityStatus.ACTIVE:
            raise AccessDeniedError("Target must be an existing Active workforce identity")
        with self.repository.transaction():
            self.identity_bindings.add(binding)
            from .repository import AuditEvent
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:external-identity:bind:{uuid4().hex}",
                actor_id=context.principal.employee_id, action="external_identity.bind",
                resource_type="external_identity_binding", resource_id=binding.principal_id,
                scope_key=f"employee:{binding.employee_id}", outcome="active",
            ))

    def set_external_identity_active(
        self, context: TrustedRequestContext, *, issuer: str, subject: str,
        active: bool, reason: str = "",
    ) -> None:
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Only an already enrolled Owner may change external identity bindings")
        if not isinstance(active, bool):
            raise ValueError("External identity active state must be boolean")
        if not isinstance(reason, str):
            raise ValueError("External identity state reason must be text")
        if not active and not reason.strip():
            raise ValueError("A reason is required to deactivate an external identity binding")
        binding = self.identity_bindings.get(issuer, subject)
        if binding is None:
            raise RecordNotFoundError("External identity binding not found")
        if not active and binding.principal_id == self.access.owner_id:
            raise AccessDeniedError(
                "The enrolled Owner's only identity binding cannot be deactivated through the normal session; use an approved break-glass recovery process"
            )
        from .repository import AuditEvent
        with self.repository.transaction():
            self.identity_bindings.set_active(issuer, subject, active)
            if not active:
                # Deactivation must revoke existing sessions atomically. Reactivation
                # changes only the binding state and never revives those sessions.
                for session in self.sessions.list_for_employee(binding.employee_id):
                    if not session.active:
                        continue
                    self.sessions.revoke(
                        session.session_id,
                        reason=f"external_identity_inactive: {reason}",
                    )
                    self.repository.append_audit(AuditEvent(
                        event_id=f"audit:session:external-identity:{uuid4().hex}",
                        actor_id=context.principal.employee_id,
                        action="identity_session.revoke_external_identity",
                        resource_type="identity_session", resource_id=session.session_id,
                        scope_key=f"employee:{binding.employee_id}", outcome="revoked",
                        reason=reason,
                    ))
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:external-identity:state:{uuid4().hex}",
                actor_id=context.principal.employee_id, action="external_identity.state",
                resource_type="external_identity_binding", resource_id=binding.principal_id,
                scope_key=f"employee:{binding.employee_id}",
                outcome="active" if active else "inactive", reason=reason,
            ))

    def register_evidence_as(
        self, context: TrustedRequestContext, *, evidence_id: str,
        resource_type: str, resource_id: str, filename: str,
        declared_media_type: str, content: bytes,
    ):
        employee_id = self._trusted_employee_id(context)
        if self.evidence is None:
            raise AccessDeniedError("Evidence content storage adapter is not configured")
        return self.evidence.register(
            evidence_id=evidence_id, resource_type=resource_type,
            resource_id=resource_id, filename=filename,
            declared_media_type=declared_media_type, content=content,
            uploaded_by=employee_id,
        )

    def _audit_evidence_access(
        self, *, actor_id: str, evidence_id: str, action: str,
        outcome: str, reason: str = "", scope_key: str = "evidence:unknown",
    ) -> None:
        from .repository import AuditEvent
        with self.repository.transaction():
            self.repository.append_audit(AuditEvent(
                event_id=f"audit:evidence:{action}:{uuid4().hex}",
                actor_id=actor_id, action=f"evidence.{action}",
                resource_type="evidence", resource_id=evidence_id,
                scope_key=scope_key, outcome=outcome, reason=reason,
            ))

    def get_evidence_as(self, context: TrustedRequestContext, evidence_id: str):
        employee_id = self._trusted_employee_id(context)
        if self.evidence is None:
            raise AccessDeniedError("Evidence content storage adapter is not configured")
        try:
            record = self.evidence.get(evidence_id)
        except RecordNotFoundError:
            self._audit_evidence_access(
                actor_id=employee_id, evidence_id=evidence_id, action="metadata_read",
                outcome="denied", reason="Evidence record not found",
            )
            raise
        if context.principal.principal_id != self.access.owner_id and record.uploaded_by != employee_id:
            self._audit_evidence_access(
                actor_id=employee_id, evidence_id=evidence_id, action="metadata_read",
                outcome="denied", reason="Actor is neither uploader nor enrolled Owner",
                scope_key=f"{record.resource_type}:{record.resource_id}",
            )
            raise AccessDeniedError("Only the evidence uploader or Owner may inspect this evidence record")
        self._audit_evidence_access(
            actor_id=employee_id, evidence_id=evidence_id, action="metadata_read",
            outcome="allowed", scope_key=f"{record.resource_type}:{record.resource_id}",
        )
        return record

    def verify_evidence_integrity_as(self, context: TrustedRequestContext, evidence_id: str):
        employee_id = self._trusted_employee_id(context)
        if self.evidence is None:
            raise AccessDeniedError("Evidence content storage adapter is not configured")
        try:
            record = self.evidence.get(evidence_id)
        except RecordNotFoundError:
            self._audit_evidence_access(
                actor_id=employee_id, evidence_id=evidence_id, action="integrity_verify",
                outcome="denied", reason="Evidence record not found",
            )
            raise
        if context.principal.principal_id != self.access.owner_id and record.uploaded_by != employee_id:
            self._audit_evidence_access(
                actor_id=employee_id, evidence_id=evidence_id, action="integrity_verify",
                outcome="denied", reason="Actor is neither uploader nor enrolled Owner",
                scope_key=f"{record.resource_type}:{record.resource_id}",
            )
            raise AccessDeniedError("Only the evidence uploader or Owner may verify this evidence record")
        self._audit_evidence_access(
            actor_id=employee_id, evidence_id=evidence_id, action="integrity_verify",
            outcome="allowed", scope_key=f"{record.resource_type}:{record.resource_id}",
        )
        return self.evidence.verify_integrity(evidence_id, actor_id=employee_id)

    def check_business_access_as(
        self, context: TrustedRequestContext, *, permission: str, business_id: str,
    ) -> None:
        employee_id = self._trusted_employee_id(context)
        self.access.require(employee_id, permission, business_id)

    def check_scope_access_as(
        self, context: TrustedRequestContext, *, permission: str, scope: Scope,
    ) -> None:
        """Authorize a trusted principal against an exact Group/Company/Business scope."""
        # This is a standalone authorization evaluation, not the protected
        # business operation itself. It must therefore require a durable
        # COMMITTED audit receipt and must never opt into STAGED. STAGED is
        # reserved for a caller-owned Foundation Workforce UoW that also
        # contains the protected write (D02-W1-EC02-004).
        connection = getattr(self.repository, "connection", None)
        connection_info = getattr(connection, "info", None)
        if (
            connection_info is not None
            and getattr(connection_info, "transaction_status", 0) != 0
        ):
            raise AuditAppendNotConfirmedError(
                "Standalone scoped authorization requires an idle repository connection"
            )

        # _trusted_employee_id owns/closes its read transaction when standalone;
        # the authorization snapshot and audit append then use their own
        # committed paths. A caller-owned protected-operation UoW must use a
        # separate explicit operation boundary rather than this facade.
        employee_id = self._trusted_employee_id(context)
        self.access.require_scope(employee_id, permission, scope)

    def check_scope_access_for_protected_operation_as(
        self, context: TrustedRequestContext, *, permission: str, scope: Scope,
    ) -> str:
        """Authorize one protected write inside its caller-owned Foundation UoW.

        This is deliberately separate from standalone check_scope_access_as:
        it accepts STAGED only when the active repository explicitly attests
        same-connection atomic audit append. The caller must keep the protected
        write in this exact outer transaction and own commit/rollback.
        """
        connection = getattr(self.repository, "connection", None)
        connection_info = getattr(connection, "info", None)
        if (
            connection_info is None
            or getattr(connection_info, "transaction_status", 0) == 0
            or getattr(self.repository, "audit_append_staged_is_atomic", False) is not True
            or not callable(getattr(self.repository, "append_audit_once_staged", None))
        ):
            raise AuditAppendNotConfirmedError(
                "Protected-operation authorization requires an active Foundation "
                "UoW with an explicitly atomic staged-audit repository"
            )

        employee_id = self._trusted_employee_id(context)
        self.access.require_scope(
            employee_id, permission, scope, allow_staged=True,
        )
        return employee_id

    def grant_scoped_permission_as_owner(
        self, context: TrustedRequestContext, *, grant_id: str,
        subject_id: str, permission: str, scope: Scope,
    ):
        """Create a Group/Company/Business permission grant only from an Owner session."""
        self._require_owner_context(context)
        return self.access.grant_scoped_permission(
            grant_id=grant_id, subject_id=subject_id, permission=permission,
            scope=scope, approved_by=context.principal.principal_id,
        )

    def revoke_scoped_permission_as_owner(
        self, context: TrustedRequestContext, *, grant_id: str,
    ) -> None:
        self._require_owner_context(context)
        self.access.revoke_scoped_permission(
            grant_id, revoked_by=context.principal.principal_id,
        )

    def get_business_as(
        self, context: TrustedRequestContext, business_id: str, *,
        permission: str = "business:read",
    ) -> Business:
        """Return one business only after authorization from the trusted principal."""
        employee_id = self._trusted_employee_id(context)
        self.access.require(employee_id, permission, business_id)
        return self.repository.get_business(business_id)

    def list_businesses_as(
        self, context: TrustedRequestContext, *,
        group_id: str | None = None, company_id: str | None = None,
        permission: str = "business:read",
    ) -> tuple[Business, ...]:
        """List only businesses individually authorized for the trusted principal."""
        self._trusted_employee_id(context)
        if group_id is None and company_id is None:
            raise ValueError("At least one explicit group_id or company_id filter is required")
        candidates = self.repository.list_businesses(group_id=group_id, company_id=company_id)
        visible = []
        for business in candidates:
            try:
                self.check_business_access_as(
                    context, permission=permission, business_id=business.business_id,
                )
            except AccessDeniedError:
                continue
            visible.append(business)
        return tuple(visible)

    def list_companies_as(
        self, context: TrustedRequestContext, *,
        group_id: str, permission: str = "business:read",
    ) -> tuple[Company, ...]:
        """List companies only when at least one contained business is authorized."""
        visible_businesses = self.list_businesses_as(
            context, group_id=group_id, permission=permission,
        )
        visible_company_ids = {business.company_id for business in visible_businesses}
        return tuple(
            company for company in self.repository.list_companies(group_id)
            if company.company_id in visible_company_ids
        )

    def create_approval_request_as(
        self, context: TrustedRequestContext, *, request_id: str, action: str,
        business_id: str, evidence_refs: tuple[str, ...] = (),
    ):
        employee_id = self._trusted_employee_id(context)
        if context.principal.principal_id == self.access.owner_id:
            raise AccessDeniedError("The Owner cannot act as requester/preparer in a request requiring independent final approval")
        return self.access.create_approval_request(
            request_id=request_id, action=action, business_id=business_id,
            requester_id=employee_id, preparer_id=employee_id,
            evidence_refs=evidence_refs,
        )

    def create_scoped_approval_request_as(
        self, context: TrustedRequestContext, *, request_id: str, action: str,
        scope: Scope, evidence_refs: tuple[str, ...] = (),
    ):
        """Create an approval request at exact Group, Company or Business scope."""
        employee_id = self._trusted_employee_id(context)
        if context.principal.principal_id == self.access.owner_id:
            raise AccessDeniedError("The Owner cannot prepare a request they may later finally approve")
        return self.access.create_scoped_approval_request(
            request_id=request_id, action=action, scope=scope,
            requester_id=employee_id, preparer_id=employee_id,
            evidence_refs=evidence_refs,
        )

    def attach_approval_evidence_as(
        self, context: TrustedRequestContext, request_id: str, *, evidence_ref: str,
    ):
        return self.access.attach_evidence_to_approval_request(
            request_id, evidence_ref=evidence_ref,
            actor_id=self._trusted_employee_id(context),
        )

    def submit_approval_request_as(self, context: TrustedRequestContext, request_id: str):
        return self.access.submit_approval_request(
            request_id, actor_id=self._trusted_employee_id(context),
        )

    def review_approval_request_as(
        self, context: TrustedRequestContext, request_id: str, *,
        approved: bool, reason: str = "",
    ):
        employee_id = self._trusted_employee_id(context)
        if context.principal.principal_id == self.access.owner_id:
            raise AccessDeniedError("The final Owner approver cannot also act as the independent reviewer")
        return self.access.review_approval_request(
            request_id, reviewer_id=employee_id,
            approved=approved, reason=reason,
        )

    def withdraw_approval_request_as(
        self, context: TrustedRequestContext, request_id: str, *, reason: str,
    ):
        return self.access.withdraw_approval_request(
            request_id, actor_id=self._trusted_employee_id(context), reason=reason,
        )

    def decide_approval_request_as_owner(
        self, context: TrustedRequestContext, request_id: str, *,
        approved: bool, reason: str = "",
    ):
        employee_id = self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Final approval requires the authenticated enrolled Owner principal")
        request = self.access._approval_request(request_id)
        if employee_id in {request.preparer_id, request.reviewer_id}:
            raise AccessDeniedError("The Owner cannot finally approve a request they prepared or reviewed")
        return self.access.decide_approval_request(
            request_id, approver_id=self.access.owner_id, approved=approved, reason=reason,
        )

    def create_decision_as(
        self, context: TrustedRequestContext, *, decision_id: str, decision_type: str,
        scope_key: str, content: str, rationale: str, evidence_refs=(),
        linked_requirement_ids=(), effective_at=None, expires_at=None, review_at=None,
        supersedes_decision_id=None,
    ):
        employee_id = self._trusted_employee_id(context)
        if context.principal.principal_id == self.governance.owner_id:
            raise AccessDeniedError("The Owner cannot prepare a decision they may later finally approve")
        return self.governance.create_decision(
            decision_id=decision_id, decision_type=decision_type, scope_key=scope_key,
            requester_id=employee_id, preparer_id=employee_id, content=content,
            rationale=rationale, evidence_refs=evidence_refs,
            linked_requirement_ids=linked_requirement_ids, effective_at=effective_at,
            expires_at=expires_at, review_at=review_at,
            supersedes_decision_id=supersedes_decision_id,
        )

    def transition_decision_as(
        self, context: TrustedRequestContext, decision_id: str, *,
        target: str, rationale: str = "",
    ):
        employee_id = self._trusted_employee_id(context)
        record = self.repository.get_decision(decision_id)
        if record is None:
            raise RecordNotFoundError(f"Decision not found: {decision_id}")
        if context.principal.principal_id == self.governance.owner_id:
            if target not in {"approved", "rejected"}:
                raise AccessDeniedError("The Owner trusted entry point is reserved for final decision outcomes")
            if employee_id in {record.preparer_id, record.reviewer_id}:
                raise AccessDeniedError("The Owner cannot finally decide a decision they prepared or reviewed")
            actor_id = self.governance.owner_id
        else:
            actor_id = employee_id
        return self.governance.transition_decision(
            decision_id, target=target, actor_id=actor_id, rationale=rationale,
        )

    def create_policy_as_owner(
        self, context: TrustedRequestContext, *, policy_id: str, title: str,
        scope_key: str, statement: str, rationale: str, effective_at=None,
        expires_at=None, review_at=None, supersedes_policy_id=None,
    ):
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.governance.owner_id:
            raise AccessDeniedError("Policy creation requires the authenticated enrolled Owner")
        return self.governance.create_policy(
            policy_id=policy_id, title=title, scope_key=scope_key, owner_id=self.governance.owner_id,
            statement=statement, rationale=rationale, effective_at=effective_at,
            expires_at=expires_at, review_at=review_at,
            supersedes_policy_id=supersedes_policy_id,
        )

    def transition_policy_as_owner(
        self, context: TrustedRequestContext, policy_id: str, *,
        target: str, rationale: str = "",
    ):
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.governance.owner_id:
            raise AccessDeniedError("Policy lifecycle changes require the authenticated enrolled Owner")
        return self.governance.transition_policy(
            policy_id, target=target, actor_id=self.governance.owner_id, rationale=rationale,
        )

    def create_permission_definition_as_owner(
        self, context: TrustedRequestContext, *, permission_id: str,
        description: str, owner_reserved: bool,
    ):
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Permission catalogue changes require the authenticated enrolled Owner")
        return self.access.create_permission_definition(
            permission_id=permission_id, description=description,
            owner_reserved=owner_reserved, actor_id=self.access.owner_id,
        )

    def transition_permission_definition_as_owner(
        self, context: TrustedRequestContext, permission_id: str, *,
        target: str, reason: str = "",
    ):
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Permission lifecycle changes require the authenticated enrolled Owner")
        return self.access.transition_permission_definition(
            permission_id, target=target, actor_id=self.access.owner_id, reason=reason,
        )

    def create_authority_rule_as_owner(
        self, context: TrustedRequestContext, *, rule_id: str, action: str,
        scope_key: str, approver_type: str = "OWNER_ONLY",
        independent_review_required: bool = False,
    ):
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Approval authority changes require the authenticated enrolled Owner")
        return self.access.create_authority_rule(
            rule_id=rule_id, action=action, scope_key=scope_key,
            approver_type=approver_type,
            independent_review_required=independent_review_required,
            actor_id=self.access.owner_id,
        )

    def transition_authority_rule_as_owner(
        self, context: TrustedRequestContext, rule_id: str, *,
        target: str, reason: str = "",
    ):
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Approval authority lifecycle changes require the authenticated enrolled Owner")
        return self.access.transition_authority_rule(
            rule_id, target=target, actor_id=self.access.owner_id, reason=reason,
        )

    def grant_role_permission_as_owner(
        self, context: TrustedRequestContext, *, mapping_id: str, role_id: str,
        permission: str, scope: Scope,
    ) -> RolePermissionGrant:
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Role-permission mapping requires the authenticated enrolled Owner")
        mapping = RolePermissionGrant(mapping_id, role_id, permission, scope, self.access.owner_id)
        self.access.grant_role_permission(mapping)
        return mapping

    def grant_business_access_as_owner(
        self, context: TrustedRequestContext, *, grant_id: str, subject_id: str,
        permission: str, business_id: str,
    ) -> PermissionGrant:
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Business access grants require the authenticated enrolled Owner")
        grant = PermissionGrant(grant_id, subject_id, permission, business_id, self.access.owner_id)
        self.access.grant_business_access(grant)
        return grant

    def revoke_role_permission_as_owner(
        self, context: TrustedRequestContext, *, mapping_id: str,
    ) -> None:
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Role-permission revocation requires the authenticated enrolled Owner")
        self.access.revoke_role_permission(mapping_id, self.access.owner_id)

    def audit_history_as_owner(
        self, context: TrustedRequestContext, *, correlation_id: str | None = None,
        resource_type: str | None = None, resource_id: str | None = None,
    ):
        employee_id = self._trusted_employee_id(context)
        from .repository import AuditEvent
        is_owner = context.principal.principal_id == self.access.owner_id
        self._append_audit_in_transaction(AuditEvent(
            event_id=f"audit:audit-history:read:{uuid4().hex}",
            actor_id=employee_id, action="audit_history.read",
            resource_type="audit_history", resource_id=resource_id or "*",
            scope_key="governance:audit",
            outcome="allowed" if is_owner else "denied",
            reason="" if is_owner else "Audit history access requires the authenticated enrolled Owner",
        ))
        if not is_owner:
            raise AccessDeniedError("Audit history access requires the authenticated enrolled Owner")
        return self.audit_history(
            correlation_id=correlation_id, resource_type=resource_type,
            resource_id=resource_id,
        )

    def revoke_business_access_as_owner(
        self, context: TrustedRequestContext, *, grant_id: str,
    ) -> None:
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Business access revocation requires the authenticated enrolled Owner")
        self.access.revoke_business_access(grant_id, self.access.owner_id)

    def transition_identity_as_owner(
        self, context: TrustedRequestContext, identity_id: str, *,
        target: str, reason: str = "",
    ):
        self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Identity lifecycle changes require the authenticated enrolled Owner")
        identity = self.repository.get_identity(identity_id)
        if identity is None:
            raise RecordNotFoundError(f"Identity not found: {identity_id}")
        target_status = IdentityStatus(target)
        if (
            identity.identity_id == self.access.owner_id
            and target_status in {IdentityStatus.SUSPENDED, IdentityStatus.REVOKED}
        ):
            raise AccessDeniedError(
                "The sole enrolled Owner workforce identity cannot be deactivated through the normal session; use an approved break-glass recovery process"
            )
        # Identity state, grant revocation, session revocation and their audit
        # records are one security transition on durable repository adapters.
        with self.repository.transaction():
            updated = self.identity_lifecycle.transition(
                identity_id, target=target, actor_id=self.access.owner_id, reason=reason,
            )
            if updated.status in {IdentityStatus.SUSPENDED, IdentityStatus.REVOKED}:
                for session in self.sessions.list_for_employee(identity.employee_id):
                    if session.active:
                        self.sessions.revoke(
                            session.session_id,
                            reason=f"workforce_identity_{updated.status.value}: {reason}",
                        )
                        from .repository import AuditEvent
                        self.repository.append_audit(AuditEvent(
                            event_id=f"audit:session:lifecycle:{uuid4().hex}",
                            actor_id=context.principal.employee_id,
                            action="identity_session.revoke_lifecycle",
                            resource_type="identity_session", resource_id=session.session_id,
                            scope_key=f"employee:{identity.employee_id}", outcome="revoked",
                            reason=f"Workforce identity {updated.status.value}: {reason}",
                        ))
        return updated

    def _require_owner_context(self, context: TrustedRequestContext) -> str:
        """Validate a live trusted context and require the enrolled Owner principal."""
        employee_id = self._trusted_employee_id(context)
        if context.principal.principal_id != self.access.owner_id:
            raise AccessDeniedError("Registry structure changes require the authenticated enrolled Owner")
        return employee_id

    def _audit_owner_registry_write(self, employee_id: str, resource_type: str, resource_id: str, scope_key: str) -> None:
        from .repository import AuditEvent
        self.repository.append_audit(AuditEvent(
            event_id=f"registry:owner-write:{resource_type}:{resource_id}:{uuid4().hex}",
            actor_id=employee_id, action=f"registry.owner_write.{resource_type}",
            resource_type=resource_type, resource_id=resource_id,
            scope_key=scope_key, outcome="created",
        ))

    def _create_registry_record_as_owner(
        self, context: TrustedRequestContext, resource_type: str,
        resource_id: str, scope_key: str, create_record,
    ):
        employee_id = self._require_owner_context(context)
        # Registry insertion, its system event and the Owner-attributed event
        # must commit or roll back together on durable repository adapters.
        with self.repository.transaction():
            record = create_record()
            self._audit_owner_registry_write(
                employee_id, resource_type, resource_id, scope_key,
            )
        return record

    def create_group_as_owner(self, context: TrustedRequestContext, group_id: str, name: str) -> Group:
        return self._create_registry_record_as_owner(
            context, "group", group_id, f"group:{group_id}",
            lambda: self.create_group(group_id, name),
        )

    def create_company_as_owner(self, context: TrustedRequestContext, company_id: str, group_id: str, name: str, operating_status: str = "planned") -> Company:
        return self._create_registry_record_as_owner(
            context, "company", company_id, f"group:{group_id}",
            lambda: self.create_company(company_id, group_id, name, operating_status),
        )

    def create_business_as_owner(self, context: TrustedRequestContext, business_id: str, group_id: str, company_id: str, name: str, operating_status: str = "planned") -> Business:
        return self._create_registry_record_as_owner(
            context, "business", business_id, f"business:{business_id}",
            lambda: self.create_business(business_id, group_id, company_id, name, operating_status),
        )

    def create_company_and_business_as_owner(
        self, context: TrustedRequestContext, *, company_id: str, group_id: str,
        company_name: str, business_id: str, business_name: str,
        operating_status: str = "planned",
    ) -> tuple[Company, Business]:
        """Atomically register a planned platform Company and its first Business."""
        employee_id = self._require_owner_context(context)
        with self.repository.transaction():
            company = self.create_company(
                company_id, group_id, company_name, operating_status,
            )
            business = self.create_business(
                business_id, group_id, company_id, business_name, operating_status,
            )
            self._audit_owner_registry_write(
                employee_id, "company", company_id, f"group:{group_id}",
            )
            self._audit_owner_registry_write(
                employee_id, "business", business_id, f"business:{business_id}",
            )
        return company, business

    def create_legal_entity_as_owner(self, context: TrustedRequestContext, legal_entity_id: str, company_id: str, registered_name: str, jurisdiction: str, registration_evidence_ref: str) -> LegalEntity:
        return self._create_registry_record_as_owner(
            context, "legal_entity", legal_entity_id, f"company:{company_id}",
            lambda: self.create_legal_entity(
                legal_entity_id, company_id, registered_name, jurisdiction,
                registration_evidence_ref,
            ),
        )

    def create_department_as_owner(self, context: TrustedRequestContext, department_id: str, name: str) -> Department:
        return self._create_registry_record_as_owner(
            context, "department", department_id, "organization:central",
            lambda: self.create_department(department_id, name),
        )

    def create_employee_as_owner(self, context: TrustedRequestContext, employee_id: str, name: str, workforce_type: str = "virtual") -> Employee:
        return self._create_registry_record_as_owner(
            context, "employee", employee_id, f"employee:{employee_id}",
            lambda: self.create_employee(employee_id, name, workforce_type),
        )

    def create_role_as_owner(self, context: TrustedRequestContext, role_id: str, title: str, department_id: str | None = None) -> JobRole:
        scope_key = f"department:{department_id}" if department_id else "organization:central"
        return self._create_registry_record_as_owner(
            context, "role", role_id, scope_key,
            lambda: self.create_role(role_id, title, department_id),
        )

    def create_assignment_as_owner(self, context: TrustedRequestContext, assignment_id: str, employee_id: str, role_id: str, scope: Scope, status=None) -> Assignment:
        scope_key = f"business:{scope.business_id}" if scope.business_id else f"company:{scope.company_id}" if scope.company_id else f"group:{scope.group_id}"
        return self._create_registry_record_as_owner(
            context, "assignment", assignment_id, scope_key,
            lambda: self.create_assignment(
                assignment_id, employee_id, role_id, scope, status,
            ),
        )

    def create_identity_as_owner(self, context: TrustedRequestContext, identity_id: str, employee_id: str, principal_type: str = "virtual_agent", status: str = "planned") -> PrincipalIdentity:
        return self._create_registry_record_as_owner(
            context, "principal_identity", identity_id, f"employee:{employee_id}",
            lambda: self.create_identity(identity_id, employee_id, principal_type, status),
        )

    def create_reporting_relationship_as_owner(self, context: TrustedRequestContext, relationship_id: str, manager_employee_id: str, report_employee_id: str, group_id: str, relationship_type: str = "reports_to") -> ReportingRelationship:
        return self._create_registry_record_as_owner(
            context, "reporting_relationship", relationship_id, f"group:{group_id}",
            lambda: self.create_reporting_relationship(
                relationship_id, manager_employee_id, report_employee_id,
                group_id, relationship_type,
            ),
        )

    def correlation(self, correlation_id: str | None = None):
        return correlation_context(correlation_id)

    def audit_history(
        self, *, correlation_id: str | None = None,
        resource_type: str | None = None, resource_id: str | None = None,
    ):
        """Read audit history with optional operation/resource filters."""
        return self.repository.list_audit_events(
            correlation_id=correlation_id, resource_type=resource_type,
            resource_id=resource_id,
        )

    def create_group(self, group_id: str, name: str) -> Group:
        record = Group(group_id=group_id, name=name)
        self.registry.register_group(record)
        return record

    def create_company(
        self, company_id: str, group_id: str, name: str, operating_status: str = "planned"
    ) -> Company:
        record = Company(company_id, group_id, name, operating_status)
        self.registry.register_company(record)
        return record

    def create_business(
        self, business_id: str, group_id: str, company_id: str,
        name: str, operating_status: str = "planned"
    ) -> Business:
        record = Business(business_id, group_id, company_id, name, operating_status)
        self.registry.register_business(record)
        return record

    def create_legal_entity(
        self, legal_entity_id: str, company_id: str, registered_name: str,
        jurisdiction: str, registration_evidence_ref: str
    ) -> LegalEntity:
        record = LegalEntity(
            legal_entity_id, company_id, registered_name,
            jurisdiction, registration_evidence_ref
        )
        self.registry.register_legal_entity(record)
        return record

    def list_companies(self, group_id: str) -> tuple[Company, ...]:
        if self.repository.get_group(group_id) is None:
            from .errors import RecordNotFoundError
            raise RecordNotFoundError(f"Group not found: {group_id}")
        return self.repository.list_companies(group_id)

    def list_businesses(
        self, *, group_id: str | None = None, company_id: str | None = None
    ) -> tuple[Business, ...]:
        if group_id is None and company_id is None:
            raise ValueError("At least one explicit group_id or company_id filter is required")
        if company_id is not None and self.repository.get_company(company_id) is None:
            from .errors import RecordNotFoundError
            raise RecordNotFoundError(f"Company not found: {company_id}")
        if group_id is not None and self.repository.get_group(group_id) is None:
            from .errors import RecordNotFoundError
            raise RecordNotFoundError(f"Group not found: {group_id}")
        return self.repository.list_businesses(group_id=group_id, company_id=company_id)

    def create_department(self, department_id: str, name: str) -> Department:
        record = Department(department_id, name)
        self.registry.register_department(record)
        return record

    def create_employee(self, employee_id: str, name: str, workforce_type: str = "virtual") -> Employee:
        record = Employee(employee_id, name, workforce_type)
        self.registry.register_employee(record)
        return record

    def create_role(self, role_id: str, title: str, department_id: str | None = None) -> JobRole:
        record = JobRole(role_id, title, department_id)
        self.registry.register_role(record)
        return record

    def create_assignment(
        self, assignment_id: str, employee_id: str, role_id: str, scope: Scope,
        status=None,
    ) -> Assignment:
        from .models import AssignmentStatus
        record = Assignment(assignment_id, employee_id, role_id, scope,
                            AssignmentStatus.DRAFT if status is None else AssignmentStatus(status))
        self.registry.register_assignment(record)
        return record

    def create_identity(
        self, identity_id: str, employee_id: str, principal_type: str = "virtual_agent",
        status: str = "planned",
    ) -> PrincipalIdentity:
        record = PrincipalIdentity(identity_id, employee_id, principal_type, status)
        self.registry.register_identity(record)
        return record

    def transition_identity(self, identity_id: str, *, target: str, actor_id: str, reason: str = ""):
        return self.identity_lifecycle.transition(identity_id, target=target, actor_id=actor_id, reason=reason)

    def create_reporting_relationship(
        self, relationship_id: str, manager_employee_id: str, report_employee_id: str,
        group_id: str, relationship_type: str = "reports_to",
    ) -> ReportingRelationship:
        record = ReportingRelationship(
            relationship_id, manager_employee_id, report_employee_id, group_id, relationship_type
        )
        self.registry.register_reporting_relationship(record)
        return record

    def create_approval_request(self, **fields):
        return self.access.create_approval_request(**fields)

    def create_scoped_approval_request(self, **fields):
        return self.access.create_scoped_approval_request(**fields)

    def create_provider_usage_overrun_approval_request(self, **fields):
        return self.access.create_provider_usage_overrun_approval_request(**fields)

    def attach_approval_evidence(
        self, request_id: str, *, evidence_ref: str, actor_id: str,
    ):
        """Development/compatibility entry point; production routes must use the trusted-context variant."""
        return self.access.attach_evidence_to_approval_request(
            request_id, evidence_ref=evidence_ref, actor_id=actor_id,
        )

    def submit_approval_request(self, request_id: str, **fields):
        return self.access.submit_approval_request(request_id, **fields)

    def review_approval_request(self, request_id: str, **fields):
        return self.access.review_approval_request(request_id, **fields)

    def decide_approval_request(self, request_id: str, **fields):
        return self.access.decide_approval_request(request_id, **fields)

    def withdraw_approval_request(self, request_id: str, **fields):
        return self.access.withdraw_approval_request(request_id, **fields)

    def revoke_provider_usage_overrun_approval(self, artifact_id: str, **fields):
        return self.access.revoke_provider_usage_overrun_approval(artifact_id, **fields)

    def create_authority_rule(
        self, *, rule_id: str, action: str, scope_key: str,
        approver_type: str = "OWNER_ONLY",
        independent_review_required: bool = False, actor_id: str,
    ):
        return self.access.create_authority_rule(
            rule_id=rule_id, action=action, scope_key=scope_key,
            approver_type=approver_type,
            independent_review_required=independent_review_required, actor_id=actor_id,
        )

    def transition_authority_rule(
        self, rule_id: str, *, target: str, actor_id: str, reason: str = "",
    ):
        return self.access.transition_authority_rule(
            rule_id, target=target, actor_id=actor_id, reason=reason,
        )

    def create_permission_definition(
        self, *, permission_id: str, description: str,
        owner_reserved: bool, actor_id: str,
    ):
        return self.access.create_permission_definition(
            permission_id=permission_id, description=description,
            owner_reserved=owner_reserved, actor_id=actor_id,
        )

    def transition_permission_definition(
        self, permission_id: str, *, target: str, actor_id: str, reason: str = "",
    ):
        return self.access.transition_permission_definition(
            permission_id, target=target, actor_id=actor_id, reason=reason,
        )

    def grant_role_permission(
        self, *, mapping_id: str, role_id: str, permission: str,
        scope: Scope, approved_by: str,
    ) -> RolePermissionGrant:
        mapping = RolePermissionGrant(
            mapping_id, role_id, permission, scope, approved_by
        )
        self.access.grant_role_permission(mapping)
        return mapping

    def revoke_role_permission(self, *, mapping_id: str, actor_id: str) -> None:
        self.access.revoke_role_permission(mapping_id, actor_id)

    def grant_business_access(
        self, *, grant_id: str, subject_id: str, permission: str,
        business_id: str, approved_by: str
    ) -> PermissionGrant:
        grant = PermissionGrant(
            grant_id, subject_id, permission, business_id, approved_by
        )
        self.access.grant_business_access(grant)
        return grant

    def revoke_business_access(self, *, grant_id: str, actor_id: str) -> None:
        self.access.revoke_business_access(grant_id, actor_id)


    def transition_incident_as(
        self, context: TrustedRequestContext, incident_registry, *,
        incident_id: str, business_id: str, target, reason_code: str,
    ):
        """Transition a Business incident using a trusted workforce actor.

        The incident registry must share the durable Foundation SQLite connection.
        The caller's authenticated employee must hold the active incident:manage
        permission for this exact Business. The registry records the derived actor.
        """
        employee_id = self._trusted_employee_id(context)
        repository_connection = getattr(self.repository, "connection", None)
        incident_connection = getattr(incident_registry, "db", None)
        if repository_connection is None or incident_connection is not repository_connection:
            raise AccessDeniedError(
                "Incident lifecycle changes require an incident registry on the same durable Foundation database"
            )
        self.access.require(employee_id, "incident:manage", business_id)
        return incident_registry.transition(
            incident_id, business_id=business_id, target=target,
            actor_id=employee_id, reason_code=reason_code,
        )

    def create_decision(self, **fields):
        return self.governance.create_decision(**fields)

    def transition_decision(self, decision_id: str, **fields):
        return self.governance.transition_decision(decision_id, **fields)

    def create_policy(self, **fields):
        return self.governance.create_policy(**fields)

    def transition_policy(self, policy_id: str, **fields):
        return self.governance.transition_policy(policy_id, **fields)
