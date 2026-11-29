"""Route task assignment to distinct human or AI-agent capability systems."""
from __future__ import annotations

from typing import Callable, Protocol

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


class FoundationAssignmentVerifier(Protocol):
    def has_active_assignment(
        self, employee_id: str, *, scope: Scope, allowed_role_ids: tuple[str, ...],
    ) -> bool:
        ...


class WorkforceAssigneeRoutingError(PermissionError):
    pass


class FoundationGatedWorkforceAssigneeVerifier:
    """Apply Foundation identity/role/scope checks before capability matching reserves capacity.

    The resolver callbacks must read trusted workforce metadata. Human HR and AI-agent
    capability records remain separate; this adapter only adds the Foundation gate.
    """

    def __init__(
        self,
        *,
        capability_verifier: WorkforceAssigneeVerifier,
        foundation_verifier: FoundationAssignmentVerifier,
        employee_id_resolver: Callable[[str], str],
        allowed_role_ids_resolver: Callable[[str, BoundDepartmentTaskPackage], tuple[str, ...]],
    ) -> None:
        if any(item is None for item in (
            capability_verifier, foundation_verifier, employee_id_resolver,
            allowed_role_ids_resolver,
        )):
            raise ValueError("Capability, Foundation, employee and role resolvers are mandatory")
        self.capability_verifier = capability_verifier
        self.foundation_verifier = foundation_verifier
        self.employee_id_resolver = employee_id_resolver
        self.allowed_role_ids_resolver = allowed_role_ids_resolver

    @property
    def connection(self):
        return getattr(self.capability_verifier, "connection", None)

    def resolve_eligible_assignee(
        self,
        assignee_ref: str,
        *,
        package: BoundDepartmentTaskPackage,
        scope: Scope,
        task_id: str,
    ) -> str:
        employee_id = self.employee_id_resolver(assignee_ref)
        role_ids = self.allowed_role_ids_resolver(assignee_ref, package)
        if not isinstance(employee_id, str) or not employee_id.strip():
            raise WorkforceAssigneeRoutingError("Assignee has no trusted Foundation workforce mapping")
        if not isinstance(role_ids, tuple) or not role_ids or any(
            not isinstance(role_id, str) or not role_id.strip() for role_id in role_ids
        ) or len(set(role_ids)) != len(role_ids):
            raise WorkforceAssigneeRoutingError("Assignee has no explicit allowed Foundation role mapping")
        # The task package is the authority for which roles may perform this task.
        # A workforce resolver may narrow that set for a principal kind, never widen it.
        task_allowed_roles = getattr(getattr(package, "task", None), "allowed_role_ids", None)
        if (
            not isinstance(task_allowed_roles, tuple)
            or not task_allowed_roles
            or not set(role_ids).issubset(set(task_allowed_roles))
        ):
            raise WorkforceAssigneeRoutingError(
                "Resolved workforce roles exceed or do not match the approved task role allowlist"
            )
        if not self.foundation_verifier.has_active_assignment(
            employee_id, scope=scope, allowed_role_ids=role_ids,
        ):
            raise WorkforceAssigneeRoutingError(
                "Assignee lacks an active Foundation identity and exact-scope role assignment"
            )
        # Capacity is considered only after Foundation eligibility is established.
        resolved_employee_id = self.capability_verifier.resolve_eligible_assignee(
            assignee_ref, package=package, scope=scope, task_id=task_id,
        )
        if resolved_employee_id != employee_id:
            # A capability source must not substitute another employee after Foundation
            # has authorized the requested principal. Release any reservation it made.
            self.capability_verifier.release_capacity(task_id)
            raise WorkforceAssigneeRoutingError(
                "Capability verifier resolved an employee different from the Foundation identity mapping"
            )
        return resolved_employee_id

    def release_capacity(self, task_id: str) -> None:
        self.capability_verifier.release_capacity(task_id)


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
            assignee_ref, package=package, scope=scope, task_id=task_id,
        )

    def release_capacity(self, task_id: str) -> None:
        self.human_verifier.release_capacity(task_id)
        self.agent_verifier.release_capacity(task_id)
