"""Owner-controlled activation of TIA's narrow Intake task-enqueue permission.

This operation activates only the catalogue definition. It deliberately does
not create role mappings, Business grants, task execution rights, model-transfer
rights, or external-provider permissions.
"""
from __future__ import annotations

from group_foundation.errors import AccessDeniedError, InvalidRecordError
from group_foundation.models import PermissionDefinition, PermissionStatus
from group_foundation.permission_ids import is_valid_permission_id

TIA_INTAKE_TASK_ENQUEUE_PERMISSION = "tia.intake.task.enqueue"
TIA_INTAKE_TASK_ENQUEUE_DESCRIPTION = (
    "Submit a TIA Intake request to enqueue a task with immutable D03 provenance "
    "for the exact authorized Business scope. This permission does not authorize "
    "model processing, evidence transfer, provider invocation, or task execution."
)


def ensure_tia_intake_task_enqueue_permission_active(
    foundation_application,
    owner_context,
) -> PermissionDefinition:
    """Create/activate the Owner-approved permission definition idempotently.

    Requires an application-issued, current TrustedRequestContext for the
    enrolled Owner. No beneficiary or scope is inferred, and no grant is made.
    """
    permission_id = TIA_INTAKE_TASK_ENQUEUE_PERMISSION
    owner_id = getattr(getattr(foundation_application, "access", None), "owner_id", None)
    principal_id = getattr(getattr(owner_context, "principal", None), "principal_id", None)
    if not isinstance(owner_id, str) or not owner_id or principal_id != owner_id:
        raise AccessDeniedError("Only the authenticated enrolled Owner may activate the TIA Intake permission")

    trusted_employee_check = getattr(foundation_application, "_trusted_employee_id", None)
    if not callable(trusted_employee_check):
        raise AccessDeniedError("A Foundation-issued trusted Owner context is required")
    trusted_employee_check(owner_context)

    if not is_valid_permission_id(permission_id):
        raise InvalidRecordError("TIA Intake permission identifier is invalid")

    repository = foundation_application.repository
    current = repository.get_permission_definition(permission_id)
    if current is None:
        foundation_application.create_permission_definition_as_owner(
            owner_context,
            permission_id=permission_id,
            description=TIA_INTAKE_TASK_ENQUEUE_DESCRIPTION,
            owner_reserved=False,
        )
        current = repository.get_permission_definition(permission_id)
        if current is None:
            raise InvalidRecordError("Foundation did not persist the TIA Intake permission definition")

    if (
        current.permission_id != permission_id
        or current.description != TIA_INTAKE_TASK_ENQUEUE_DESCRIPTION
        or current.owner_reserved is not False
        or current.approved_by != owner_id
    ):
        raise InvalidRecordError("Existing TIA Intake permission definition conflicts with the approved contract")

    try:
        status = PermissionStatus(current.status)
    except (TypeError, ValueError):
        raise InvalidRecordError("Existing TIA Intake permission has an unknown lifecycle state") from None

    if status == PermissionStatus.DRAFT:
        foundation_application.transition_permission_definition_as_owner(
            owner_context, permission_id, target=PermissionStatus.ACTIVE.value,
        )
        current = repository.get_permission_definition(permission_id)
        if current is None or PermissionStatus(current.status) != PermissionStatus.ACTIVE:
            raise InvalidRecordError("Foundation did not activate the TIA Intake permission definition")
        if current.description != TIA_INTAKE_TASK_ENQUEUE_DESCRIPTION or current.owner_reserved is not False:
            raise InvalidRecordError("Activated TIA Intake permission no longer matches its approved contract")
        if current.approved_by != owner_id:
            raise InvalidRecordError("Activated TIA Intake permission lacks Owner approval")
        return current

    if status == PermissionStatus.ACTIVE:
        return current

    raise AccessDeniedError("Retired TIA Intake permission cannot be reactivated automatically")
