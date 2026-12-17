"""Test-only receipt outcome matrix for Foundation denial-audit handling.

These tests characterize the existing fail-closed denial path. They do not
implement or claim a durable operational exception channel.
"""

import unittest
from unittest.mock import patch

from group_foundation.access_control import AccessController
from group_foundation.errors import AccessDeniedError
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group,
    JobRole, PermissionDefinition, PermissionStatus, Scope,
)
from group_foundation.repository import (
    AuditAppendReceipt, AuditAppendStatus, InMemoryRegistryRepository,
    RolePermissionGrant, ScopedPermissionGrant, audit_event_content_sha256,
)


OWNER = "OWNER-PRINCIPAL"
EMPLOYEE = "EMP-001"
PERMISSION = "group.task.read"


def _denial_repository():
    repository = InMemoryRegistryRepository()
    repository.add_group(Group("GRP-001", "AI Group"))
    repository.add_company(Company("CO-001", "GRP-001", "Operations", "active"))
    repository.add_business(Business("BUS-001", "GRP-001", "CO-001", "TIA", "active"))
    repository.add_employee(Employee(EMPLOYEE, "Test Employee"))
    repository.add_role(JobRole("ROLE-001", "Operations Manager", None))
    repository.add_assignment(Assignment(
        "ASN-001", EMPLOYEE, "ROLE-001", Scope("GRP-001"),
        AssignmentStatus.ACCEPTED,
    ))
    repository.add_permission_definition(PermissionDefinition(
        PERMISSION, "Read Group tasks", False, PermissionStatus.ACTIVE, OWNER,
    ))
    repository.add_scoped_grant(ScopedPermissionGrant(
        "SGR-001", EMPLOYEE, PERMISSION, Scope("GRP-001"), OWNER, True,
    ))
    # Deliberately deny at the role-permission gate, after scope/actor/catalogue checks.
    return repository


class DenialReceiptOutcomeMatrixTests(unittest.TestCase):
    def _receipt(self, event, status, result_code, *, fingerprint=None, schema=None):
        return AuditAppendReceipt(
            status=status,
            event_id=event.event_id,
            content_sha256=(
                audit_event_content_sha256(event) if fingerprint is None else fingerprint
            ),
            result_code=result_code,
            schema=(
                "tia.foundation.audit-append.v1" if schema is None else schema
            ),
        )

    def test_unconfirmed_typed_receipts_preserve_primary_denial_and_log_only_safe_diagnostic(self):
        cases = (
            (AuditAppendStatus.UNKNOWN, "COMMIT_OUTCOME_UNKNOWN"),
            (AuditAppendStatus.UNKNOWN, "LOOKUP_UNAVAILABLE"),
            (AuditAppendStatus.UNKNOWN, "CALLER_TRANSACTION_ACTIVE"),
            (AuditAppendStatus.STAGED, "STAGED_IN_CALLER_UNIT_OF_WORK"),
            (AuditAppendStatus.REJECTED, "PREWRITE_VALIDATION_REJECTED"),
            (AuditAppendStatus.CONFLICT, "EVENT_ID_CONTENT_CONFLICT"),
        )
        for status, result_code in cases:
            with self.subTest(status=status, result_code=result_code):
                repository = _denial_repository()
                access = AccessController(repository, owner_id=OWNER)

                def append_once(event):
                    return self._receipt(event, status, result_code)

                repository.append_audit_once = append_once
                with self.assertLogs("group_foundation.scoped_access", level="ERROR") as captured:
                    with self.assertRaises(AccessDeniedError):
                        access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))

                self.assertEqual(len(captured.records), 1)
                self.assertEqual(
                    captured.records[0].failure_code,
                    "authorization_denial_audit_append_failed",
                )
                self.assertEqual(captured.records[0].failure_type, "UnconfirmedReceipt")
                self.assertNotIn(EMPLOYEE, captured.output[0])
                self.assertNotIn("GRP-001", captured.output[0])

    def test_invalid_receipt_fingerprint_or_schema_preserves_primary_denial(self):
        cases = (
            {"fingerprint": "0" * 64},
            {"schema": "unexpected.audit.receipt.v9"},
        )
        for overrides in cases:
            with self.subTest(overrides=overrides):
                repository = _denial_repository()
                access = AccessController(repository, owner_id=OWNER)

                def append_once(event):
                    return self._receipt(
                        event, AuditAppendStatus.COMMITTED, "COMMITTED_INSERTED",
                        **overrides,
                    )

                repository.append_audit_once = append_once
                with self.assertLogs("group_foundation.scoped_access", level="ERROR") as captured:
                    with self.assertRaises(AccessDeniedError):
                        access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))
                self.assertEqual(captured.records[0].failure_type, "InvalidReceipt")

    def test_exact_committed_receipt_does_not_emit_denial_append_failure_diagnostic(self):
        repository = _denial_repository()
        access = AccessController(repository, owner_id=OWNER)

        def append_once(event):
            return self._receipt(
                event, AuditAppendStatus.COMMITTED, "ACK_LOSS_CONFIRMED",
            )

        repository.append_audit_once = append_once
        with patch("group_foundation.scoped_access._logger.error") as log_error:
            with self.assertRaises(AccessDeniedError):
                access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))
        log_error.assert_not_called()


if __name__ == "__main__":
    unittest.main()
