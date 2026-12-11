"""Provider-neutral, read-only authorization snapshot contract.

The snapshot carries the records needed by the existing scoped authorization
policy. It does not decide or grant permissions; adapters only retrieve facts.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, TYPE_CHECKING

from .models import (
    Assignment, JobRole, PermissionDefinition, PrincipalIdentity,
    RolePermissionGrant, Scope,
)

if TYPE_CHECKING:
    from .repository import ApprovalRecord, PermissionGrant, ScopedPermissionGrant


@dataclass(frozen=True, slots=True)
class ScopeAuthorizationSnapshot:
    scope_exists: bool
    permission_definition: PermissionDefinition | None
    employee_exists: bool
    assignments: tuple[Assignment, ...]
    roles: tuple[JobRole, ...]
    department_ids: frozenset[str]
    role_permissions: tuple[RolePermissionGrant, ...]
    scoped_grants: tuple[ScopedPermissionGrant, ...]
    legacy_grants: tuple[PermissionGrant, ...]
    identity: PrincipalIdentity | None
    owner_approval_exists: bool


class FoundationAuthorizationReadPort(Protocol):
    """Read-only facts for one exact Group/Company/Business authorization check.

    Implementations must return one coherent authorization snapshot, not
    independently refreshed facts that could describe different grant states.
    Returned collections must have deterministic ordering.
    """

    def get_scope_authorization_snapshot(
        self, actor_id: str, permission: str, scope: Scope, *, owner_id: str,
    ) -> ScopeAuthorizationSnapshot: ...
