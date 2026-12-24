"""Tests for the Owner-approved, no-grant TIA Intake permission lifecycle."""
from dataclasses import replace
from types import SimpleNamespace
import unittest

from group_foundation.errors import AccessDeniedError, InvalidRecordError
from group_foundation.models import PermissionDefinition, PermissionStatus
from tia.intake.permission_governance import (
    TIA_INTAKE_TASK_ENQUEUE_DESCRIPTION,
    TIA_INTAKE_TASK_ENQUEUE_PERMISSION,
    ensure_tia_intake_task_enqueue_permission_active,
)


OWNER = "EMP-OWNER-TRUSTED"


class _Repository:
    def __init__(self, definition=None):
        self.definition = definition

    def get_permission_definition(self, permission_id):
        if self.definition and self.definition.permission_id == permission_id:
            return self.definition
        return None


class _FoundationApplication:
    def __init__(self, definition=None):
        self.access = SimpleNamespace(owner_id=OWNER)
        self.repository = _Repository(definition)
        self.owner_context = SimpleNamespace(
            principal=SimpleNamespace(principal_id=OWNER),
        )
        self.calls = []

    def _trusted_employee_id(self, context):
        if context is not self.owner_context:
            raise AccessDeniedError("context was not issued by Foundation")
        return OWNER

    def create_permission_definition_as_owner(self, context, **kwargs):
        if context is not self.owner_context:
            raise AccessDeniedError("Owner context required")
        self.calls.append(("create", kwargs))
        self.repository.definition = PermissionDefinition(
            kwargs["permission_id"], kwargs["description"], kwargs["owner_reserved"],
            PermissionStatus.DRAFT, OWNER,
        )

    def transition_permission_definition_as_owner(self, context, permission_id, *, target, reason=""):
        if context is not self.owner_context:
            raise AccessDeniedError("Owner context required")
        self.calls.append(("transition", permission_id, target))
        current = self.repository.get_permission_definition(permission_id)
        self.repository.definition = replace(
            current, status=PermissionStatus(target), approved_by=OWNER,
        )


class TiaIntakePermissionGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.foundation = _FoundationApplication()
        self.owner = self.foundation.owner_context

    def test_creates_and_activates_definition_without_granting_any_role(self):
        active = ensure_tia_intake_task_enqueue_permission_active(self.foundation, self.owner)
        self.assertEqual(active.permission_id, TIA_INTAKE_TASK_ENQUEUE_PERMISSION)
        self.assertEqual(active.description, TIA_INTAKE_TASK_ENQUEUE_DESCRIPTION)
        self.assertFalse(active.owner_reserved)
        self.assertEqual(active.status, PermissionStatus.ACTIVE)
        self.assertEqual(
            [call[0] for call in self.foundation.calls], ["create", "transition"],
        )
        self.assertEqual(self.foundation.calls[0][1]["owner_reserved"], False)
        self.assertFalse(hasattr(self.foundation, "grant_role_permission_as_owner"))

    def test_existing_draft_is_activated_without_redefinition(self):
        self.foundation.repository.definition = PermissionDefinition(
            TIA_INTAKE_TASK_ENQUEUE_PERMISSION,
            TIA_INTAKE_TASK_ENQUEUE_DESCRIPTION,
            False,
            PermissionStatus.DRAFT,
            OWNER,
        )
        active = ensure_tia_intake_task_enqueue_permission_active(self.foundation, self.owner)
        self.assertEqual(active.status, PermissionStatus.ACTIVE)
        self.assertEqual([call[0] for call in self.foundation.calls], ["transition"])

    def test_existing_active_definition_is_idempotent(self):
        existing = PermissionDefinition(
            TIA_INTAKE_TASK_ENQUEUE_PERMISSION,
            TIA_INTAKE_TASK_ENQUEUE_DESCRIPTION,
            False,
            PermissionStatus.ACTIVE,
            OWNER,
        )
        self.foundation.repository.definition = existing
        active = ensure_tia_intake_task_enqueue_permission_active(self.foundation, self.owner)
        self.assertEqual(active, existing)
        self.assertFalse(self.foundation.calls)

    def test_conflicting_definition_fails_closed(self):
        self.foundation.repository.definition = PermissionDefinition(
            TIA_INTAKE_TASK_ENQUEUE_PERMISSION,
            "Different permission meaning",
            False,
            PermissionStatus.DRAFT,
            OWNER,
        )
        with self.assertRaises(InvalidRecordError):
            ensure_tia_intake_task_enqueue_permission_active(self.foundation, self.owner)
        self.assertFalse(self.foundation.calls)

    def test_retired_definition_is_not_reactivated(self):
        self.foundation.repository.definition = PermissionDefinition(
            TIA_INTAKE_TASK_ENQUEUE_PERMISSION,
            TIA_INTAKE_TASK_ENQUEUE_DESCRIPTION,
            False,
            PermissionStatus.RETIRED,
            OWNER,
        )
        with self.assertRaises(AccessDeniedError):
            ensure_tia_intake_task_enqueue_permission_active(self.foundation, self.owner)
        self.assertFalse(self.foundation.calls)

    def test_non_owner_and_unissued_contexts_fail_before_writes(self):
        non_owner = SimpleNamespace(principal=SimpleNamespace(principal_id="EMP-OTHER"))
        with self.assertRaises(AccessDeniedError):
            ensure_tia_intake_task_enqueue_permission_active(self.foundation, non_owner)
        unissued = SimpleNamespace(principal=SimpleNamespace(principal_id=OWNER))
        with self.assertRaises(AccessDeniedError):
            ensure_tia_intake_task_enqueue_permission_active(self.foundation, unissued)
        self.assertFalse(self.foundation.calls)


if __name__ == "__main__":
    unittest.main()
