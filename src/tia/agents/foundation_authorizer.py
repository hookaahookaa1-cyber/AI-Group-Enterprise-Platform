"""Foundation-backed workload authorizer for TIA agent task execution.

Credentials are obtained just-in-time from an injected runtime adapter. They
are never placed in task envelopes, prompts, logs or persisted task records.
"""
from __future__ import annotations

from typing import Mapping, Protocol

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError, RecordNotFoundError
from group_foundation.trusted_identity import AuthenticationError
from .catalog import AgentRoleSpec
from .contracts import AgentTaskEnvelope
from .execution import AgentExecutionDenied


class AgentWorkloadCredentialProvider(Protocol):
    def get_credential(self, role_id: str) -> str:
        """Return a short-lived, single-use credential for this virtual-agent role."""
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
        try:
            credential = self.credential_provider.get_credential(role.role_id)
            if not isinstance(credential, str) or not credential.strip():
                raise AgentExecutionDenied("Workload credential provider returned no credential")
            context = self.foundation.authenticate_virtual_agent(
                credential, role_id=role.role_id, scope=task.scope,
            )
            for capability in task.requested_capabilities:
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
        return frozenset(task.requested_capabilities)
