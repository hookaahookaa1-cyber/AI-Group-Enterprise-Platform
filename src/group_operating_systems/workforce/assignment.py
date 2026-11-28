"""Route task assignment to distinct human or AI-agent capability systems."""
from __future__ import annotations

from typing import Protocol

from group_foundation.models import Scope
from group_operating_systems.catalog.task_binding import BoundDepartmentTaskPackage


class PrincipalKindResolver(Protocol):
    def resolve_kind(self, principal_ref: str) -> str:
        """Resolve principal kind from trusted Foundation identity metadata."""
        ...


class WorkforceAssigneeVerifier(Protocol):
    def resolve_eligible_assignee(
        self,
        assignee_ref: str,
        *,
        package: BoundDepartmentTaskPackage,
        scope: Scope,
        task_id: str,
    ) -> str:
        ...

    def release_capacity(self, task_id: str) -> None:
        ...


class WorkforceAssigneeRoutingError(PermissionError):
    pass


class CompositeWorkforceAssigneeVerifier:
    """No fallback between human HR and AI-agent capability records."""

    def __init__(
        self,
        *,
        principal_kind_resolver: PrincipalKindResolver,
        human_verifier: WorkforceAssigneeVerifier,
        agent_verifier: WorkforceAssigneeVerifier,
    ) -> None:
        if any(item is None for item in (principal_kind_resolver, human_verifier, agent_verifier)):
            raise ValueError("Principal kind, human and AI-agent verifiers are mandatory")
        human_connection = getattr(human_verifier, "connection", None)
        agent_connection = getattr(agent_verifier, "connection", None)
        if human_connection is None or agent_connection is None or human_connection is not agent_connection:
            raise ValueError("Human and AI-agent capacity repositories must share one transaction connection")
        self.principal_kind_resolver = principal_kind_resolver
        self.human_verifier = human_verifier
        self.agent_verifier = agent_verifier
        self._connection = human_connection

    @property
    def connection(self):
        return self._connection

    def resolve_eligible_assignee(
        self,
        assignee_ref: str,
        *,
        package: BoundDepartmentTaskPackage,
        scope: Scope,
        task_id: str,
    ) -> str:
        kind = self.principal_kind_resolver.resolve_kind(assignee_ref)
        if kind == "human":
            verifier = self.human_verifier
        elif kind in {"ai_agent", "agent"}:
            verifier = self.agent_verifier
        else:
            raise WorkforceAssigneeRoutingError("Principal kind is unknown or unsupported")
        return verifier.resolve_eligible_assignee(
            assignee_ref,
            package=package,
            scope=scope,
            task_id=task_id,
        )

    def release_capacity(self, task_id: str) -> None:
        self.human_verifier.release_capacity(task_id)
        self.agent_verifier.release_capacity(task_id)
