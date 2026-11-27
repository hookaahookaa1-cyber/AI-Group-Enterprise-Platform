"""Owner-managed permission catalogue for Group Operating Systems.

Definitions are registered as DRAFT only. This module never activates a
permission or grants it to a role/employee automatically.
"""

from __future__ import annotations

from dataclasses import dataclass

from group_foundation.models import PermissionStatus
from group_foundation.trusted_identity import TrustedRequestContext


@dataclass(frozen=True, slots=True)
class PermissionSpec:
    permission_id: str
    description: str
    owner_reserved: bool = False


GROUP_OS_PERMISSION_SPECS = (
    PermissionSpec("group.task.create", "Create a Group/Company/Business task"),
    PermissionSpec("group.task.read", "Read tasks within an authorized scope"),
    PermissionSpec("group.task.assign", "Assign a task to an active workforce member"),
    PermissionSpec("group.task.accept", "Accept an assigned task"),
    PermissionSpec("group.task.start", "Start an accepted task"),
    PermissionSpec("group.task.submit_review", "Submit task work for review"),
    PermissionSpec("group.task.submit_approval", "Submit a business-scoped task for Owner approval"),
    PermissionSpec("group.task.complete", "Complete a task after required review/approval"),
    PermissionSpec("group.task.block", "Block a task with a recorded reason"),
    PermissionSpec("group.task.cancel", "Cancel a task with a recorded reason"),
    PermissionSpec("group.meeting.create", "Create a scoped meeting"),
    PermissionSpec("group.meeting.read", "Read meetings within an authorized scope"),
    PermissionSpec("group.meeting.manage", "Start, complete or cancel a scoped meeting"),
    PermissionSpec("group.knowledge.create", "Create scoped knowledge metadata"),
    PermissionSpec("group.knowledge.read", "Read scoped knowledge metadata"),
    PermissionSpec("group.knowledge.review", "Review knowledge metadata against evidence references"),
    PermissionSpec("group.knowledge.archive", "Archive scoped knowledge metadata"),
    PermissionSpec("group.report.create", "Create a scoped operational report"),
    PermissionSpec("group.report.read", "Read scoped operational reports"),
    PermissionSpec("group.report.review", "Review an operational report"),
    PermissionSpec("group.finance.create", "Create budget, cost or commitment control records"),
    PermissionSpec("group.finance.read", "Read scoped financial control records"),
    PermissionSpec("group.finance.submit_approval", "Submit a business-scoped finance request for approval"),
    PermissionSpec("group.finance.review", "Review financial control requests", owner_reserved=True),
    PermissionSpec("group.dashboard.read", "Read the scoped mobile executive dashboard"),
)


def register_draft_permissions_as_owner(
    foundation,
    context: TrustedRequestContext,
) -> tuple:
    """Register missing Group OS permissions as DRAFT; no activation or grants."""
    foundation._require_owner_context(context)
    registered = []
    for spec in GROUP_OS_PERMISSION_SPECS:
        existing = foundation.repository.permission_catalog.get(spec.permission_id)
        if existing is not None:
            registered.append(existing)
            continue
        registered.append(
            foundation.create_permission_definition_as_owner(
                context,
                permission_id=spec.permission_id,
                description=spec.description,
                owner_reserved=spec.owner_reserved,
            )
        )
    return tuple(registered)


def activate_permissions_as_owner(
    foundation,
    context: TrustedRequestContext,
    permission_ids: tuple[str, ...],
) -> tuple:
    """Explicit Owner action; activation is never part of catalogue registration."""
    foundation._require_owner_context(context)
    if not isinstance(permission_ids, tuple) or not permission_ids:
        raise ValueError("permission_ids must be a non-empty tuple")
    activated = []
    for permission_id in permission_ids:
        definition = foundation.repository.permission_catalog.get(permission_id)
        if definition is None:
            raise ValueError(f"Permission is not registered: {permission_id}")
        if PermissionStatus(definition.status) == PermissionStatus.DRAFT:
            activated.append(
                foundation.transition_permission_definition_as_owner(
                    context, permission_id, target=PermissionStatus.ACTIVE,
                    reason="Owner activated Group Operating Systems permission",
                )
            )
        elif PermissionStatus(definition.status) == PermissionStatus.ACTIVE:
            activated.append(definition)
        else:
            raise ValueError(f"Retired permission cannot be reactivated: {permission_id}")
    return tuple(activated)
