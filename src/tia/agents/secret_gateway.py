"""Foundation-gated, Business-scoped JIT secret access for TIA adapters.

The agent task carries only a logical secret alias. A deployment composition
registers the alias-to-reference mapping; the task cannot supply a vault path.
Every retrieval first re-authenticates the workload through Foundation.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from group_foundation.secrets import (
    SecretAccessContext,
    SecretAccessService,
    SecretMaterial,
    SecretReference,
)

from .execution import AgentExecutionContext
from .tool_broker import ToolAdapterNotStarted, ToolCapabilityAuthorizer


class TIASecretAccessDenied(ToolAdapterNotStarted):
    """Raised when a task cannot retrieve a registered Business secret."""


@dataclass(frozen=True, slots=True)
class TIASecretGrant:
    """Static composition-time mapping; never populated from task payloads."""

    alias: str
    reference: SecretReference

    def __post_init__(self) -> None:
        if not isinstance(self.alias, str) or not self.alias.strip() or len(self.alias) > 128:
            raise ValueError("A bounded secret alias is required")
        if not isinstance(self.reference, SecretReference):
            raise TypeError("A SecretReference is required")


class TIAFoundationSecretGateway:
    """Retrieve only allowlisted Business secrets after a fresh Foundation check.

    The SecretAccessService policy is a second, explicit deny-by-default gate.
    Its principal key is the validated TIA role ID; Foundation independently
    verifies the actual workload identity, active assignment, scope and the
    `secret.read` permission on every retrieval.
    """

    def __init__(
        self,
        access: SecretAccessService,
        capability_authorizer: ToolCapabilityAuthorizer,
        grants: tuple[TIASecretGrant, ...],
        *,
        capability: str = "secret.read",
    ) -> None:
        if access is None or capability_authorizer is None:
            raise ValueError("Secret access service and Foundation authorizer are required")
        if not isinstance(capability, str) or not capability.strip():
            raise ValueError("A Foundation secret-read capability is required")
        mapping = {(item.alias, item.reference.scope_key): item.reference for item in grants}
        if len(mapping) != len(grants):
            raise ValueError("Secret alias and Business scope pairs must be unique")
        self._access = access
        self._authorizer = capability_authorizer
        self._references: Mapping[tuple[str, str], SecretReference] = MappingProxyType(mapping)
        self._capability = capability

    async def retrieve_for_adapter(
        self, context: AgentExecutionContext, alias: str,
    ) -> SecretMaterial:
        """Return JIT material to a trusted adapter, never to task/model state."""
        if not isinstance(context, AgentExecutionContext):
            raise TIASecretAccessDenied("A validated TIA execution context is required")
        if not isinstance(alias, str) or not alias.strip():
            raise TIASecretAccessDenied("A registered secret alias is required")
        if self._capability not in context.authorized_capabilities:
            raise TIASecretAccessDenied("Task did not request the secret-read capability")
        if self._capability not in context.role.capabilities:
            raise TIASecretAccessDenied("Role profile does not permit secret retrieval")

        scope = context.task.scope
        if not scope.business_id:
            raise TIASecretAccessDenied("An exact Business scope is required")
        expected_scope_key = f"business:{scope.business_id}"
        reference = self._references.get((alias, expected_scope_key))
        if reference is None:
            raise TIASecretAccessDenied("Secret alias is not registered for the task Business")

        # Fresh credential + Foundation identity/assignment/permission check.
        foundation_denied = False
        try:
            await self._authorizer.authorize_tool(context, self._capability)
        except Exception:
            # Leave the exception handler before raising the normalized denial:
            # "from None" hides formatted context but retains __context__.
            foundation_denied = True
        if foundation_denied:
            raise TIASecretAccessDenied("Foundation denied secret retrieval")

        # This second policy gate must have an explicit grant for role, secret,
        # exact Business and action. It cannot override a Foundation denial.
        access_context = SecretAccessContext(
            principal_id=context.role.role_id,
            scope_key=expected_scope_key,
        )
        material = None
        secret_access_denied = False
        try:
            material = self._access.retrieve_jit(access_context, reference)
        except Exception:
            # Leave the exception handler before raising so raw exception
            # objects are not retained as implicit __context__.
            secret_access_denied = True
        if secret_access_denied:
            raise TIASecretAccessDenied("Secret retrieval was denied or unavailable")
        return material
