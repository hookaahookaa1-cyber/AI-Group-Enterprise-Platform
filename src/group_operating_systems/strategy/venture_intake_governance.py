"""Owner-controlled creator permissions for initial venture idea intake.

This is an explicit provisioning operation. It is never run during app startup
and does not grant read/update, task-dispatch, approval, spend or formation rights.
"""
from __future__ import annotations

from group_foundation.errors import AccessDeniedError, InvalidRecordError, RecordNotFoundError
from group_foundation.models import Scope

VENTURE_INTAKE_CREATE_PERMISSION = "strategy.venture_intake.create"
VENTURE_INTAKE_CREATOR_ROLES = (
    ("ROLE-AI-GROUP-CEO", "AI Group CEO"),
    ("ROLE-EMP-002-DEP-001", "D07 Strategy & Business Development Director"),
)


def provision_venture_intake_creator_permissions(
    foundation_application,
    owner_context,
    *,
    group_scope: Scope,
) -> tuple[str, ...]:
    """Provision Owner-approved creator roles for CEO and D07, exactly at Group scope.

    The enrolled Owner must explicitly invoke this operation. Existing grants are
    checked for exact role, permission and scope; conflicting mappings fail closed.
    """
    if not isinstance(group_scope, Scope) or group_scope.company_id is not None or group_scope.business_id is not None:
        raise ValueError("Venture idea creation is provisioned at the exact Group scope")
    principal = getattr(getattr(owner_context, "principal", None), "principal_id", None)
    if principal != getattr(getattr(foundation_application, "access", None), "owner_id", None):
        raise AccessDeniedError("Only the authenticated enrolled Owner may provision venture creator permissions")

    repository = foundation_application.repository
    if group_scope.group_id not in repository.groups:
        raise RecordNotFoundError("Venture creator Group scope is not registered")
    for role_id, _ in VENTURE_INTAKE_CREATOR_ROLES:
        if role_id not in repository.roles:
            raise RecordNotFoundError(f"Approved venture creator role is not registered: {role_id}")
        if not any(
            assignment.role_id == role_id
            and assignment.scope.group_id == group_scope.group_id
            and assignment.scope.company_id is None
            and assignment.scope.business_id is None
            and assignment.status.value in {"assigned", "accepted", "in_progress", "pending_review", "pending_approval"}
            for assignment in repository.assignments.values()
        ):
            raise AccessDeniedError(f"Venture creator role has no active Group-scope assignment: {role_id}")

    definition = repository.permission_catalog.get(VENTURE_INTAKE_CREATE_PERMISSION)
    if definition is None:
        foundation_application.create_permission_definition_as_owner(
            owner_context,
            permission_id=VENTURE_INTAKE_CREATE_PERMISSION,
            description="Create an initial venture idea intake brief at the authorized Group scope",
            owner_reserved=False,
        )
        foundation_application.transition_permission_definition_as_owner(
            owner_context, VENTURE_INTAKE_CREATE_PERMISSION, target="active",
        )
    elif definition.status.value == "draft":
        foundation_application.transition_permission_definition_as_owner(
            owner_context, VENTURE_INTAKE_CREATE_PERMISSION, target="active",
        )
    elif definition.status.value != "active":
        raise AccessDeniedError("Venture creator permission is retired and cannot be reactivated automatically")

    provisioned = []
    for role_id, _ in VENTURE_INTAKE_CREATOR_ROLES:
        existing = [
            mapping for mapping in repository.role_permissions.values()
            if mapping.role_id == role_id
            and mapping.permission == VENTURE_INTAKE_CREATE_PERMISSION
            and mapping.scope == group_scope
            and mapping.active
        ]
        if existing:
            if len(existing) != 1:
                raise InvalidRecordError(f"Conflicting active creator permission mappings for {role_id}")
            provisioned.append(existing[0].mapping_id)
            continue
        mapping_id = "RPM-" + role_id + "-VENTURE-INTAKE-CREATE"
        if mapping_id in repository.role_permissions:
            raise InvalidRecordError(f"Inactive mapping requires explicit Owner reconciliation: {mapping_id}")
        foundation_application.grant_role_permission_as_owner(
            owner_context, mapping_id=mapping_id, role_id=role_id,
            permission=VENTURE_INTAKE_CREATE_PERMISSION, scope=group_scope,
        )
        provisioned.append(mapping_id)
    return tuple(provisioned)
