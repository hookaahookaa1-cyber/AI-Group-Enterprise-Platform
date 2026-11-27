"""Foundation-backed workload authorizer for TIA agent task and tool execution.

Credentials are obtained just in time for every authorization decision. They
are never placed in task envelopes, prompts, logs or persisted task records.
"""
from __future__ import annotations

from typing import Mapping, Protocol

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError, RecordNotFoundError
from group_foundation.trusted_identity import AuthenticationError
from .catalog import AgentRoleSpec
from .contracts import AgentTaskEnvelope
from .execution import AgentExecutionContext, AgentExecutionDenied


class AgentWorkloadCredentialProvider(Protocol):
    def get_credential(self, role_id: str) -> str:
        """Return a fresh, short-lived, single-use credential for this role."""
        ...


class FoundationAgentCapabilityAuthorizer:
    """Authenticate the assigned virtual agent and ask Foundation per capability."""

    def __init__(
        self, foundation: FoundationApplication, *,
        credential_provider: AgentWorkloadCredentialProvider,
        capability_permissions: Mapping[str, str] | None = None,
    ) -> None:
        if foundation is None or credential_provider is None:
            raise ValueError("Foundation and workload credential provider are required")
        self.foundation = foundation
        self.credential_provider = credential_provider
        self.capability_permissions = dict(capability_permissions or {})

    async def authorize(
        self, task: AgentTaskEnvelope, role: AgentRoleSpec,
    ) -> frozenset[str]:
        if task.role_id != role.role_id:
            raise AgentExecutionDenied("Task role does not match the selected role profile")
        await self._authorize_capabilities(task, role, task.requested_capabilities)
        return frozenset(task.requested_capabilities)

    async def authorize_tool(
        self, context: AgentExecutionContext, capability: str,
    ) -> None:
        """Re-authenticate and re-check one capability immediately before each tool call."""
        if capability not in context.role.capabilities:
            raise AgentExecutionDenied("Tool capability is outside the role profile")
        if capability not in context.task.requested_capabilities:
            raise AgentExecutionDenied("Tool capability was not requested for this task")
        await self._authorize_capabilities(context.task, context.role, (capability,))

    async def _authorize_capabilities(
        self, task: AgentTaskEnvelope, role: AgentRoleSpec,
        capabilities: tuple[str, ...],
    ) -> None:
        context = None
        try:
            credential = self.credential_provider.get_credential(role.role_id)
            if not isinstance(credential, str) or not credential.strip():
                raise AgentExecutionDenied("Workload credential provider returned no credential")
            context = self.foundation.authenticate_virtual_agent(
                credential, role_id=role.role_id, scope=task.scope,
            )
            for capability in capabilities:
                permission = self.capability_permissions.get(capability, capability)
                if not isinstance(permission, str) or not permission.strip():
                    raise AgentExecutionDenied("Capability has no valid Foundation permission mapping")
                self.foundation.check_scope_access_as(
                    context, permission=permission, scope=task.scope,
                )
        except AgentExecutionDenied:
            raise
        except (AuthenticationError, AccessDeniedError, RecordNotFoundError, ValueError, KeyError) as exc:
            raise AgentExecutionDenied("Foundation denied workload identity or scoped capability") from exc
        finally:
            if context is not None and context.session_id is not None:
                try:
                    self.foundation.revoke_current_session_as(
                        context, reason="workload_authorization_complete",
                    )
                except Exception as exc:
                    raise AgentExecutionDenied(
                        "Foundation could not close the temporary workload authorization session",
                    ) from exc
