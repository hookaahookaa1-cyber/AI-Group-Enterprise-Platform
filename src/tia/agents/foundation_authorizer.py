"""Foundation-backed workload authorizer for TIA agent task and tool execution.

Credentials are obtained just in time for every authorization decision. They
are never placed in task envelopes, prompts, logs or persisted task records.
"""
from __future__ import annotations

from datetime import datetime
from typing import Mapping, Protocol

from group_foundation.errors import AccessDeniedError, RecordNotFoundError
from group_foundation.trusted_identity import AuthenticationError, TrustedRequestContext
from .catalog import AgentRoleSpec
from .contracts import AgentTaskEnvelope
from .execution import (
    AgentActorProvenance, AgentAuthorizationResult, AgentExecutionContext,
    AgentExecutionDenied, AgentWorkerIdentityDenied,
)


class AgentWorkloadCredentialProvider(Protocol):
    def get_credential(self, role_id: str) -> str:
        """Return a fresh, short-lived, single-use credential for this role."""
        ...

    def get_credential_for_worker(self, worker_id: str, role_id: str) -> str:
        """Return a fresh credential bound to this exact employee and role."""
        ...


class FoundationWorkloadAuthorizationPort(Protocol):
    """Foundation-owned workload authentication, scoped authorization and session lifecycle.

    These calls preserve Foundation's existing credential replay, identity, permission
    and session-revocation semantics. This port is not a transaction coordinator;
    each operation retains the transaction ownership of its Foundation implementation.
    """

    def authenticate_virtual_agent(self, credential: str, *, role_id: str, scope): ...

    def check_scope_access_as(self, context, *, permission: str, scope) -> None: ...

    def revoke_current_session_as(self, context, *, reason: str) -> None: ...


def _require_foundation_workload_authorization_port(value) -> FoundationWorkloadAuthorizationPort:
    required = (
        "authenticate_virtual_agent",
        "check_scope_access_as",
        "revoke_current_session_as",
    )
    if value is None or any(not callable(getattr(value, name, None)) for name in required):
        raise TypeError("Foundation workload authorization port is incomplete")
    return value


class FoundationAgentCapabilityAuthorizer:
    """Authenticate the assigned virtual agent and ask Foundation per capability."""

    def __init__(
        self, foundation: FoundationWorkloadAuthorizationPort, *,
        credential_provider: AgentWorkloadCredentialProvider,
        capability_permissions: Mapping[str, str] | None = None,
    ) -> None:
        if foundation is None or credential_provider is None:
            raise ValueError("Foundation and workload credential provider are required")
        self.foundation = foundation
        self.foundation_authorization = _require_foundation_workload_authorization_port(foundation)
        self.credential_provider = credential_provider
        self.capability_permissions = dict(capability_permissions or {})

    async def authorize(
        self, task: AgentTaskEnvelope, role: AgentRoleSpec,
    ) -> frozenset[str]:
        if task.role_id != role.role_id:
            raise AgentExecutionDenied("Task role does not match the selected role profile")
        if task.execution_policy is not None:
            raise AgentWorkerIdentityDenied("Policy-bound tasks require worker-specific Foundation authorization")
        await self._authorize_capabilities(task, role, task.requested_capabilities)
        return frozenset(task.requested_capabilities)

    async def authorize_for_worker(
        self, task: AgentTaskEnvelope, role: AgentRoleSpec, worker_id: str,
    ) -> frozenset[str]:
        """Authenticate the exact policy-approved virtual employee for this task."""
        policy = task.execution_policy
        if policy is None:
            raise AgentExecutionDenied("Worker-specific authorization requires an immutable task policy")
        if worker_id not in (policy.primary_worker_id, *policy.allowed_alternate_worker_ids):
            raise AgentWorkerIdentityDenied("Worker identity is outside the approved task candidate policy")
        if role.role_id not in policy.allowed_role_ids or task.role_id != role.role_id:
            raise AgentExecutionDenied("Worker role is outside the approved task role policy")
        await self._authorize_capabilities(
            task, role, task.requested_capabilities, worker_id=worker_id,
        )
        return frozenset(task.requested_capabilities)

    async def authorize_for_worker_with_provenance(
        self, task: AgentTaskEnvelope, role: AgentRoleSpec, worker_id: str,
    ) -> AgentAuthorizationResult:
        """Return exact Foundation-authenticated worker, principal, role and scope facts."""
        policy = task.execution_policy
        if policy is None:
            raise AgentExecutionDenied("Worker-specific authorization requires an immutable task policy")
        if worker_id not in (policy.primary_worker_id, *policy.allowed_alternate_worker_ids):
            raise AgentWorkerIdentityDenied("Worker identity is outside the approved task candidate policy")
        if role.role_id not in policy.allowed_role_ids or task.role_id != role.role_id:
            raise AgentExecutionDenied("Worker role is outside the approved task role policy")
        actor_provenance = await self._authorize_capabilities(
            task, role, task.requested_capabilities, worker_id=worker_id,
            capture_actor_provenance=True,
        )
        return AgentAuthorizationResult(
            frozenset(task.requested_capabilities), actor_provenance,
        )

    async def authorize_tool(
        self, context: AgentExecutionContext, capability: str,
    ) -> None:
        """Re-authenticate and re-check one capability immediately before each tool call."""
        if capability not in context.role.capabilities:
            raise AgentExecutionDenied("Tool capability is outside the role profile")
        if capability not in context.task.requested_capabilities:
            raise AgentExecutionDenied("Tool capability was not requested for this task")
        worker_id = context.worker_id if context.task.execution_policy is not None else None
        if context.task.execution_policy is not None and not worker_id:
            raise AgentExecutionDenied("Policy-bound tool calls require the authenticated worker identity")
        if context.task.execution_policy is None and context.worker_id is not None:
            raise AgentExecutionDenied("Ungoverned task cannot use a worker-bound identity")
        await self._authorize_capabilities(
            context.task, context.role, (capability,), worker_id=worker_id,
        )

    async def _authorize_capabilities(
        self, task: AgentTaskEnvelope, role: AgentRoleSpec,
        capabilities: tuple[str, ...], *, worker_id: str | None = None,
        capture_actor_provenance: bool = False,
    ) -> AgentActorProvenance | None:
        context = None
        actor_provenance = None
        try:
            try:
                if worker_id is None:
                    credential = self.credential_provider.get_credential(role.role_id)
                else:
                    get_worker_credential = getattr(self.credential_provider, "get_credential_for_worker", None)
                    if not callable(get_worker_credential):
                        raise AgentWorkerIdentityDenied("Worker-specific workload credentials are not configured")
                    credential = get_worker_credential(worker_id, role.role_id)
                if not isinstance(credential, str) or not credential.strip():
                    if worker_id is not None:
                        raise AgentWorkerIdentityDenied("Worker credential provider returned no credential")
                    raise AgentExecutionDenied("Workload credential provider returned no credential")
                context = self.foundation_authorization.authenticate_virtual_agent(
                    credential, role_id=role.role_id, scope=task.scope,
                )
                if worker_id is not None and context.principal.employee_id != worker_id:
                    raise AgentWorkerIdentityDenied("Authenticated workload identity does not match the claimed worker")
                if capture_actor_provenance:
                    principal = getattr(context, "principal", None)
                    principal_id = getattr(principal, "principal_id", None)
                    employee_id = getattr(principal, "employee_id", None)
                    authenticated_at_value = getattr(context, "authenticated_at", None)
                    if all(
                        isinstance(value, str) and value.strip()
                        for value in (principal_id, employee_id, authenticated_at_value)
                    ):
                        try:
                            authenticated_at = datetime.fromisoformat(authenticated_at_value)
                            # The authenticate_virtual_agent boundary verifies the registered
                            # principal_type is virtual_agent before returning this context.
                            actor_provenance = AgentActorProvenance(
                                principal_id=principal_id,
                                principal_type="virtual_agent",
                                employee_id=employee_id,
                                worker_id=worker_id,
                                role_id=role.role_id,
                                scope=task.scope,
                                authenticated_at=authenticated_at,
                            )
                        except (TypeError, ValueError):
                            # Preserve successful authorization but do not fabricate
                            # an audit-grade identity snapshot when the port omits facts.
                            actor_provenance = None
            except AgentExecutionDenied:
                raise
            except (AuthenticationError, AccessDeniedError, RecordNotFoundError, ValueError, KeyError) as exc:
                if worker_id is not None:
                    raise AgentWorkerIdentityDenied(
                        "Foundation could not authenticate the claimed worker identity"
                    ) from exc
                raise AgentExecutionDenied("Foundation denied workload identity") from exc

            try:
                for capability in capabilities:
                    permission = self.capability_permissions.get(capability, capability)
                    if not isinstance(permission, str) or not permission.strip():
                        raise AgentExecutionDenied("Capability has no valid Foundation permission mapping")
                    self.foundation_authorization.check_scope_access_as(
                        context, permission=permission, scope=task.scope,
                    )
            except AgentExecutionDenied:
                raise
            except (AccessDeniedError, RecordNotFoundError, ValueError, KeyError) as exc:
                raise AgentExecutionDenied("Foundation denied scoped capability") from exc
        finally:
            if context is not None and context.session_id is not None:
                try:
                    self.foundation_authorization.revoke_current_session_as(
                        context, reason="workload_authorization_complete",
                    )
                except Exception as exc:
                    raise AgentExecutionDenied(
                        "Foundation could not close the temporary workload authorization session",
                    ) from exc
        return actor_provenance


class FoundationModelUsageActorResolver:
    """Resolve the authenticated virtual-agent employee for one exact role/scope.

    The returned employee ID is frozen into the outbox before Foundation audit
    append, so subsequent retries do not need to re-authenticate or change actor.
    """

    def __init__(
        self, foundation: FoundationWorkloadAuthorizationPort, *,
        credential_provider: AgentWorkloadCredentialProvider,
    ) -> None:
        if foundation is None or credential_provider is None:
            raise ValueError("Foundation and workload credential provider are required")
        self.foundation = foundation
        self.foundation_authorization = _require_foundation_workload_authorization_port(foundation)
        self.credential_provider = credential_provider

    def resolve_actor_id(self, *, actor_role_id: str, scope) -> str:
        if not isinstance(actor_role_id, str) or not actor_role_id.strip() or not all((
            getattr(scope, "group_id", None),
            getattr(scope, "company_id", None),
            getattr(scope, "business_id", None),
        )):
            raise AgentExecutionDenied("Exact actor role and Group/Company/Business scope are required")
        context = None
        try:
            credential = self.credential_provider.get_credential(actor_role_id)
            if not isinstance(credential, str) or not credential.strip():
                raise AgentExecutionDenied("Workload credential provider returned no credential")
            context = self.foundation_authorization.authenticate_virtual_agent(
                credential, role_id=actor_role_id, scope=scope,
            )
            actor_id = context.principal.employee_id
            if not isinstance(actor_id, str) or not actor_id.strip():
                raise AgentExecutionDenied("Foundation authenticated a workload without an employee identity")
            return actor_id
        except AgentExecutionDenied:
            raise
        except (AuthenticationError, AccessDeniedError, RecordNotFoundError, ValueError, KeyError) as exc:
            raise AgentExecutionDenied(
                "Foundation could not resolve the exact model-usage actor identity"
            ) from exc
        finally:
            if context is not None and context.session_id is not None:
                try:
                    self.foundation_authorization.revoke_current_session_as(
                        context, reason="model_usage_audit_actor_resolution_complete",
                    )
                except Exception as exc:
                    raise AgentExecutionDenied(
                        "Foundation could not close the model-usage actor resolution session"
                    ) from exc


    def resolve_actor_id_for_worker(self, *, worker_id: str, actor_role_id: str, scope) -> str:
        """Resolve the Foundation actor for the exact claimed worker, role and scope."""
        if (
            not isinstance(worker_id, str) or not worker_id.strip()
            or not isinstance(actor_role_id, str) or not actor_role_id.strip()
            or not all((getattr(scope, "group_id", None), getattr(scope, "company_id", None),
                        getattr(scope, "business_id", None)))
        ):
            raise AgentWorkerIdentityDenied("Exact worker, actor role and Group/Company/Business scope are required")
        context = None
        try:
            get_worker_credential = getattr(self.credential_provider, "get_credential_for_worker", None)
            if not callable(get_worker_credential):
                raise AgentWorkerIdentityDenied("Worker-specific workload credentials are not configured")
            credential = get_worker_credential(worker_id, actor_role_id)
            if not isinstance(credential, str) or not credential.strip():
                raise AgentWorkerIdentityDenied("Worker credential provider returned no credential")
            context = self.foundation_authorization.authenticate_virtual_agent(
                credential, role_id=actor_role_id, scope=scope,
            )
            actor_id = context.principal.employee_id
            if actor_id != worker_id:
                raise AgentWorkerIdentityDenied("Foundation actor does not match the exact claimed worker")
            return actor_id
        except AgentExecutionDenied:
            raise
        except (AuthenticationError, AccessDeniedError, RecordNotFoundError, ValueError, KeyError) as exc:
            raise AgentWorkerIdentityDenied(
                "Foundation could not authenticate the exact model-usage worker identity"
            ) from exc
        finally:
            if context is not None and context.session_id is not None:
                try:
                    self.foundation_authorization.revoke_current_session_as(
                        context, reason="worker_bound_model_usage_actor_resolution_complete",
                    )
                except Exception as exc:
                    raise AgentExecutionDenied(
                        "Foundation could not close the worker-bound model-usage actor session"
                    ) from exc


class FoundationProviderUsageOverrunAuthorizer:
    """Re-authenticate a workforce agent and check the exact Business-scoped resolver grant."""

    CAPABILITY = "tia.provider_usage_overrun.resolve"

    def __init__(
        self, foundation: FoundationWorkloadAuthorizationPort, *,
        credential_provider: AgentWorkloadCredentialProvider,
    ) -> None:
        if foundation is None or credential_provider is None:
            raise ValueError("Foundation and workload credential provider are required")
        self.foundation = foundation
        self.foundation_authorization = _require_foundation_workload_authorization_port(foundation)
        self.credential_provider = credential_provider

    async def authorize(self, *, actor_role_id: str, scope, capability: str) -> None:
        if capability != self.CAPABILITY:
            raise AgentExecutionDenied("Unsupported provider usage-overrun capability")
        if not actor_role_id or not all((
            getattr(scope, "group_id", None),
            getattr(scope, "company_id", None),
            getattr(scope, "business_id", None),
        )):
            raise AgentExecutionDenied("Exact actor role and Group/Company/Business scope are required")
        context = None
        try:
            credential = self.credential_provider.get_credential(actor_role_id)
            if not isinstance(credential, str) or not credential.strip():
                raise AgentExecutionDenied("Workload credential provider returned no credential")
            context = self.foundation_authorization.authenticate_virtual_agent(
                credential, role_id=actor_role_id, scope=scope,
            )
            self.foundation_authorization.check_scope_access_as(
                context, permission=self.CAPABILITY, scope=scope,
            )
        except AgentExecutionDenied:
            raise
        except (AuthenticationError, AccessDeniedError, RecordNotFoundError, ValueError, KeyError) as exc:
            raise AgentExecutionDenied(
                "Foundation denied the exact Business-scoped provider usage-overrun capability"
            ) from exc
        finally:
            if context is not None and context.session_id is not None:
                try:
                    self.foundation_authorization.revoke_current_session_as(
                        context, reason="provider_usage_overrun_authorization_complete",
                    )
                except Exception as exc:
                    raise AgentExecutionDenied(
                        "Foundation could not close the temporary overrun authorization session"
                    ) from exc


class FoundationTIAIncidentProjectionInvoker:
    """Run the trusted TIA incident projection inside a short-lived Foundation session.

    The same authenticated workload identity is kept alive only for the exact
    read/create/notification projection call, then its temporary session is
    revoked. The caller cannot choose permissions or broaden the task scope.
    """

    PERMISSIONS = (
        "operations.incident.read",
        "operations.incident.create",
        "operations.notification.create",
    )

    def __init__(
        self, foundation: FoundationWorkloadAuthorizationPort, *,
        credential_provider: AgentWorkloadCredentialProvider, projector,
    ) -> None:
        if foundation is None or credential_provider is None:
            raise ValueError("Foundation and workload credential provider are required")
        if not callable(getattr(projector, "project", None)):
            raise TypeError("A TIA reconciliation incident projector is required")
        self.foundation = foundation
        self.foundation_authorization = _require_foundation_workload_authorization_port(foundation)
        self.credential_provider = credential_provider
        self.projector = projector

    def project(self, execution_context: AgentExecutionContext, case):
        from .reconciliation import ReconciliationCase, ReconciliationStatus

        if not isinstance(execution_context, AgentExecutionContext):
            raise AgentExecutionDenied("A Foundation-authorized TIA execution context is required")
        task = execution_context.task
        if (
            not isinstance(case, ReconciliationCase)
            or case.status != ReconciliationStatus.OPEN
            or case.task_id != task.task_id
            or case.scope != task.scope
            or case.executor_role_id != execution_context.role.role_id
            or task.role_id != execution_context.role.role_id
        ):
            raise AgentExecutionDenied("Reconciliation case does not match the exact task, role and scope")
        if task.execution_policy is None:
            if case.executor_worker_id is not None or case.executor_attempt_id is not None:
                raise AgentWorkerIdentityDenied("Ungoverned reconciliation case contains worker-bound identity")
        elif (
            case.executor_worker_id != execution_context.worker_id
            or case.executor_attempt_id != execution_context.attempt_id
            or not execution_context.worker_identity_verified
        ):
            raise AgentWorkerIdentityDenied(
                "Reconciliation case does not match the exact verified worker and attempt identity"
            )
        worker_id = execution_context.worker_id if task.execution_policy is not None else None
        if task.execution_policy is not None and (
            not execution_context.worker_identity_verified
            or not isinstance(worker_id, str) or not worker_id.strip()
        ):
            raise AgentWorkerIdentityDenied("Incident projection requires the exact authenticated task worker")
        if task.execution_policy is None and execution_context.worker_id is not None:
            raise AgentExecutionDenied("Ungoverned task cannot use a worker-bound projection identity")

        trusted = None
        try:
            try:
                if worker_id is None:
                    credential = self.credential_provider.get_credential(execution_context.role.role_id)
                else:
                    get_worker_credential = getattr(self.credential_provider, "get_credential_for_worker", None)
                    if not callable(get_worker_credential):
                        raise AgentWorkerIdentityDenied("Worker-specific workload credentials are not configured")
                    credential = get_worker_credential(worker_id, execution_context.role.role_id)
                if not isinstance(credential, str) or not credential.strip():
                    raise AgentExecutionDenied("Foundation workload credential is unavailable")
                trusted = self.foundation_authorization.authenticate_virtual_agent(
                    credential, role_id=execution_context.role.role_id, scope=task.scope,
                )
                if not isinstance(trusted, TrustedRequestContext):
                    raise AgentExecutionDenied("Foundation returned an invalid trusted request context")
                if worker_id is not None and trusted.principal.employee_id != worker_id:
                    raise AgentWorkerIdentityDenied("Authenticated workload identity does not match the task worker")
                for permission in self.PERMISSIONS:
                    self.foundation_authorization.check_scope_access_as(
                        trusted, permission=permission, scope=task.scope,
                    )
            except AgentExecutionDenied:
                raise
            except (AuthenticationError, AccessDeniedError, RecordNotFoundError, ValueError, KeyError) as exc:
                raise AgentExecutionDenied(
                    "Foundation denied the exact-scope TIA incident projection"
                ) from exc
            return self.projector.project(trusted, case, scope=task.scope)
        finally:
            if trusted is not None and trusted.session_id is not None:
                try:
                    self.foundation_authorization.revoke_current_session_as(
                        trusted, reason="tia_incident_projection_complete",
                    )
                except Exception as exc:
                    raise AgentExecutionDenied(
                        "Foundation could not close the TIA incident projection session"
                    ) from exc


class FoundationTaskTrustedContextProvider:
    """Issue a fresh Foundation context for D03 attestation using the exact claimed worker.

    The short-lived context is returned only to the attestor and must be closed
    through close_context after all D03 evidence reads. It is never persisted or
    sent to a model adapter.
    """

    def __init__(
        self,
        foundation: FoundationWorkloadAuthorizationPort,
        *,
        credential_provider: AgentWorkloadCredentialProvider,
    ) -> None:
        if foundation is None or credential_provider is None:
            raise ValueError("Foundation and workload credential provider are required")
        self.foundation_authorization = _require_foundation_workload_authorization_port(foundation)
        self.credential_provider = credential_provider

    def context_for_task(
        self, task: AgentTaskEnvelope, *, execution_context: AgentExecutionContext | None = None,
    ) -> TrustedRequestContext:
        policy = getattr(task, "execution_policy", None)
        worker_id = getattr(execution_context, "worker_id", None)
        role = getattr(execution_context, "role", None)
        actor = getattr(execution_context, "actor_provenance", None)
        if (
            policy is None
            or not isinstance(worker_id, str) or not worker_id.strip()
            or getattr(execution_context, "worker_identity_verified", False) is not True
            or role is None or getattr(role, "role_id", None) != task.role_id
            or worker_id not in (policy.primary_worker_id, *policy.allowed_alternate_worker_ids)
            or task.role_id not in policy.allowed_role_ids
            or actor is None
            or actor.worker_id != worker_id
            or actor.employee_id != worker_id
            or actor.role_id != task.role_id
            or actor.scope != task.scope
            or actor.principal_type != "virtual_agent"
        ):
            raise AgentWorkerIdentityDenied(
                "D03 provenance requires the exact Foundation-authenticated task worker, role and scope"
            )
        credential = self.credential_provider.get_credential_for_worker(worker_id, task.role_id)
        if not isinstance(credential, str) or not credential.strip():
            raise AgentWorkerIdentityDenied("Foundation workload credential provider returned no D03 credential")
        context = None
        try:
            context = self.foundation_authorization.authenticate_virtual_agent(
                credential, role_id=task.role_id, scope=task.scope,
            )
            if (
                not isinstance(context, TrustedRequestContext)
                or context.principal.employee_id != worker_id
                or context.principal.principal_id != actor.principal_id
            ):
                raise AgentWorkerIdentityDenied(
                    "Fresh Foundation D03 context does not match the exact authenticated task worker"
                )
            return context
        except Exception as exc:
            if context is not None and getattr(context, "session_id", None) is not None:
                self.foundation_authorization.revoke_current_session_as(
                    context, reason="tia_d03_provenance_context_rejected",
                )
            if isinstance(exc, AgentWorkerIdentityDenied):
                raise
            raise AgentWorkerIdentityDenied(
                "Foundation could not issue the exact D03 provenance context"
            ) from exc

    def close_context(self, context: TrustedRequestContext) -> None:
        """Revoke the temporary Foundation session after D03 provenance work."""
        if not isinstance(context, TrustedRequestContext):
            raise AgentWorkerIdentityDenied("D03 provenance context is not a trusted Foundation context")
        if context.session_id is not None:
            self.foundation_authorization.revoke_current_session_as(
                context, reason="tia_d03_provenance_attestation_complete",
            )
