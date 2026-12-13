"""Tests for Group/Company/Business scope-aware authorization."""

import tempfile
import unittest
from pathlib import Path

from group_foundation.access_control import AccessController
from group_foundation.errors import AccessDeniedError, AuditAppendNotConfirmedError
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group, JobRole,
    PermissionDefinition, PermissionStatus, RolePermissionGrant, Scope,
)
from group_foundation.repository import (
    ApprovalRecord, InMemoryRegistryRepository, PermissionGrant, ScopedPermissionGrant,
)
from group_foundation.sqlite_repository import SQLiteRegistryRepository


OWNER = "OWNER-PRINCIPAL"
EMPLOYEE = "EMP-001"
PERMISSION = "group.task.read"


def seeded_repository():
    repository = InMemoryRegistryRepository()
    repository.add_group(Group("GRP-001", "AI Group"))
    repository.add_group(Group("GRP-OTHER", "Other Group"))
    repository.add_company(Company("CO-001", "GRP-001", "AI Group Operations", "active"))
    repository.add_company(Company("CO-002", "GRP-001", "Other Company", "active"))
    repository.add_business(Business("BUS-001", "GRP-001", "CO-001", "TIA", "active"))
    repository.add_business(Business("BUS-002", "GRP-001", "CO-002", "Other Activity", "active"))
    repository.add_employee(Employee(EMPLOYEE, "Test Employee"))
    repository.add_role(JobRole("ROLE-001", "Operations Manager", None))
    repository.add_assignment(Assignment(
        "ASN-001", EMPLOYEE, "ROLE-001", Scope("GRP-001"),
        AssignmentStatus.ACCEPTED,
    ))
    repository.add_permission_definition(PermissionDefinition(
        PERMISSION, "Read Group tasks", False, PermissionStatus.ACTIVE, OWNER,
    ))
    repository.add_role_permission(RolePermissionGrant(
        "RPM-001", "ROLE-001", PERMISSION, Scope("GRP-001"), OWNER, True,
    ))
    repository.add_scoped_grant(ScopedPermissionGrant(
        "SGR-001", EMPLOYEE, PERMISSION, Scope("GRP-001"), OWNER, True,
    ))
    return repository


class ScopedAccessControlTests(unittest.TestCase):
    def test_authorization_read_snapshot_contains_only_exact_actor_permission_facts(self):
        repository = seeded_repository()
        snapshot = repository.get_scope_authorization_snapshot(
            EMPLOYEE, PERMISSION, Scope("GRP-001"), owner_id=OWNER,
        )
        self.assertTrue(snapshot.scope_exists)
        self.assertTrue(snapshot.employee_exists)
        self.assertEqual(PERMISSION, snapshot.permission_definition.permission_id)
        self.assertEqual(("ASN-001",), tuple(item.assignment_id for item in snapshot.assignments))
        self.assertEqual(("ROLE-001",), tuple(item.role_id for item in snapshot.roles))
        self.assertEqual(("RPM-001",), tuple(item.mapping_id for item in snapshot.role_permissions))
        self.assertEqual(("SGR-001",), tuple(item.grant_id for item in snapshot.scoped_grants))
        self.assertFalse(snapshot.owner_approval_exists)

    def test_authorization_read_snapshot_rejects_inconsistent_hierarchy_and_filters_other_actor(self):
        repository = seeded_repository()
        repository.add_employee(Employee("EMP-OTHER", "Other Employee"))
        repository.add_scoped_grant(ScopedPermissionGrant(
            "SGR-OTHER", "EMP-OTHER", PERMISSION, Scope("GRP-001"), OWNER, True,
        ))
        snapshot = repository.get_scope_authorization_snapshot(
            EMPLOYEE, PERMISSION,
            Scope("GRP-001", company_id="CO-001", business_id="BUS-002"),
            owner_id=OWNER,
        )
        self.assertFalse(snapshot.scope_exists)
        self.assertEqual(("SGR-001",), tuple(item.grant_id for item in snapshot.scoped_grants))
        self.assertEqual((), snapshot.legacy_grants)

    def test_group_wide_assignment_and_grant_authorize_group_scope(self):
        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)
        access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))
        self.assertEqual(repository.audit_events[-1].outcome, "allowed")
        self.assertEqual(repository.audit_events[-1].scope_key, "group:GRP-001")

    def test_business_scoped_assignment_cannot_access_group_scope(self):
        repository = seeded_repository()
        repository.assignments["ASN-001"] = Assignment(
            "ASN-001", EMPLOYEE, "ROLE-001",
            Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            AssignmentStatus.ACCEPTED,
        )
        access = AccessController(repository, owner_id=OWNER)
        with self.assertRaises(AccessDeniedError):
            access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))

    def test_group_grant_can_cover_child_business_but_not_another_group(self):
        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)
        access.require_scope(
            EMPLOYEE, PERMISSION,
            Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
        )
        with self.assertRaises(AccessDeniedError):
            access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-OTHER"))

    def test_company_scope_isolated_from_other_company(self):
        repository = seeded_repository()
        repository.assignments["ASN-001"] = Assignment(
            "ASN-001", EMPLOYEE, "ROLE-001",
            Scope("GRP-001", company_id="CO-001"),
            AssignmentStatus.ACCEPTED,
        )
        repository.role_permissions["RPM-001"] = RolePermissionGrant(
            "RPM-001", "ROLE-001", PERMISSION, Scope("GRP-001", company_id="CO-001"), OWNER, True,
        )
        repository.scoped_grants["SGR-001"] = ScopedPermissionGrant(
            "SGR-001", EMPLOYEE, PERMISSION, Scope("GRP-001", company_id="CO-001"), OWNER, True,
        )
        access = AccessController(repository, owner_id=OWNER)
        access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001", company_id="CO-001"))
        with self.assertRaises(AccessDeniedError):
            access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001", company_id="CO-002"))

    def test_owner_reserved_permission_requires_exact_scope_approval(self):
        repository = seeded_repository()
        repository.add_permission_definition(PermissionDefinition(
            "group.finance.approve", "Approve Group finance request", True,
            PermissionStatus.ACTIVE, OWNER,
        ))
        repository.add_role_permission(RolePermissionGrant(
            "RPM-FIN", "ROLE-001", "group.finance.approve", Scope("GRP-001"), OWNER, True,
        ))
        repository.add_scoped_grant(ScopedPermissionGrant(
            "SGR-FIN", EMPLOYEE, "group.finance.approve", Scope("GRP-001"), OWNER, True,
        ))
        access = AccessController(repository, owner_id=OWNER)
        with self.assertRaises(AccessDeniedError):
            access.require_scope(EMPLOYEE, "group.finance.approve", Scope("GRP-001"))
        repository.add_approval(ApprovalRecord(
            "APR-OWNER-001", "group.finance.approve", "group:GRP-001",
            OWNER, True, preparer_id="EMP-002",
        ))
        snapshot = repository.get_scope_authorization_snapshot(
            EMPLOYEE, "group.finance.approve", Scope("GRP-001"), owner_id=OWNER,
        )
        self.assertTrue(snapshot.owner_approval_exists)
        access.require_scope(EMPLOYEE, "group.finance.approve", Scope("GRP-001"))

    def test_scoped_grant_creation_requires_owner(self):
        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)
        with self.assertRaises(AccessDeniedError):
            access.grant_scoped_permission(
                grant_id="SGR-NEW", subject_id=EMPLOYEE, permission=PERMISSION,
                scope=Scope("GRP-001"), approved_by=EMPLOYEE,
            )
        grant = access.grant_scoped_permission(
            grant_id="SGR-NEW", subject_id=EMPLOYEE, permission=PERMISSION,
            scope=Scope("GRP-001"), approved_by=OWNER,
        )
        self.assertEqual(grant.approved_by, OWNER)
        self.assertEqual(repository.audit_events[-1].action, "permission.grant")

    def test_sqlite_scoped_grant_survives_reopen_and_can_be_revoked(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite"
            repository = SQLiteRegistryRepository(path)
            repository.add_group(Group("GRP-001", "AI Group"))
            repository.add_employee(Employee(EMPLOYEE, "Test Employee"))
            repository.add_permission_definition(PermissionDefinition(
                PERMISSION, "Read Group tasks", False, PermissionStatus.ACTIVE, OWNER,
            ))
            repository.add_scoped_grant(ScopedPermissionGrant(
                "SGR-DB", EMPLOYEE, PERMISSION, Scope("GRP-001"), OWNER, True,
            ))
            repository._connection.commit()
            repository.close()

            reopened = SQLiteRegistryRepository(path)
            self.assertTrue(reopened.scoped_grants["SGR-DB"].active)
            access = AccessController(reopened, owner_id=OWNER)
            access.revoke_scoped_permission("SGR-DB", revoked_by=OWNER)
            self.assertFalse(reopened.scoped_grants["SGR-DB"].active)
            reopened.close()


    def test_denial_audit_append_failure_preserves_scoped_access_denial_and_emits_safe_diagnostic(self):
        repository = seeded_repository()
        repository.role_permissions.clear()
        access = AccessController(repository, owner_id=OWNER)

        def unavailable_audit(_event):
            raise RuntimeError("sensitive repository detail must not be logged")

        repository.append_audit = unavailable_audit
        with self.assertLogs("group_foundation.scoped_access", level="ERROR") as captured:
            with self.assertRaises(AccessDeniedError):
                access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))

        self.assertEqual(len(captured.records), 1)
        self.assertEqual(
            captured.records[0].failure_code,
            "authorization_denial_audit_append_failed",
        )
        self.assertEqual(captured.records[0].failure_type, "AuditAppendNotConfirmedError")
        self.assertNotIn("EMP-001", captured.output[0])
        self.assertNotIn("GRP-001", captured.output[0])
        self.assertNotIn("sensitive repository detail", captured.output[0])

    def test_missing_scope_audit_append_failure_preserves_record_not_found(self):
        from group_foundation.errors import RecordNotFoundError

        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)

        def unavailable_audit(_event):
            raise RuntimeError("audit unavailable")

        repository.append_audit = unavailable_audit
        with self.assertLogs("group_foundation.scoped_access", level="ERROR"):
            with self.assertRaises(RecordNotFoundError):
                access.require_scope(EMPLOYEE, PERMISSION, Scope("MISSING-GROUP"))

    def test_legacy_business_denial_audit_append_failure_preserves_record_not_found(self):
        from group_foundation.errors import RecordNotFoundError

        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)

        def unavailable_audit(_event):
            raise RuntimeError("audit unavailable")

        repository.append_audit = unavailable_audit
        with self.assertLogs("group_foundation.scoped_access", level="ERROR"):
            with self.assertRaises(RecordNotFoundError):
                access.require(EMPLOYEE, PERMISSION, "MISSING-BUSINESS")

    def test_logging_failure_does_not_replace_primary_scoped_denial(self):
        from unittest.mock import patch

        repository = seeded_repository()
        repository.role_permissions.clear()
        access = AccessController(repository, owner_id=OWNER)

        def unavailable_audit(_event):
            raise RuntimeError("audit unavailable")

        repository.append_audit = unavailable_audit
        with patch(
            "group_foundation.scoped_access._logger.error",
            side_effect=RuntimeError("logging handler unavailable"),
        ):
            with self.assertRaises(AccessDeniedError):
                access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))


    def test_access_controller_denial_remains_primary_when_typed_append_is_unknown(self):
        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)

        def unavailable_audit(_event):
            raise RuntimeError("audit unavailable")

        repository.append_audit = unavailable_audit
        with self.assertRaises(AccessDeniedError):
            access.require("UNKNOWN-EMPLOYEE", PERMISSION, "BUS-001")

    def test_access_controller_not_found_remains_primary_when_typed_append_is_unknown(self):
        from group_foundation.errors import RecordNotFoundError
        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)

        def unavailable_audit(_event):
            raise RuntimeError("audit unavailable")

        repository.append_audit = unavailable_audit
        with self.assertRaises(RecordNotFoundError):
            access.require(EMPLOYEE, PERMISSION, "MISSING-BUSINESS")

    def test_allowed_scoped_authorization_fails_closed_when_typed_append_is_unknown(self):
        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)

        def unavailable_audit(_event):
            raise RuntimeError("audit unavailable")

        repository.append_audit = unavailable_audit
        with self.assertRaises(AuditAppendNotConfirmedError):
            access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))
        self.assertEqual(repository.audit_events, [])

    def test_allowed_scoped_authorization_accepts_append_then_error_only_after_exact_confirmation(self):
        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)
        append_audit = repository.append_audit

        def append_then_error(event):
            append_audit(event)
            raise RuntimeError("lost acknowledgement")

        repository.append_audit = append_then_error
        access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))
        self.assertEqual(len(repository.audit_events), 1)
        self.assertEqual(repository.audit_events[0].outcome, "allowed")

    def test_allowed_access_controller_authorization_fails_closed_when_typed_append_is_unknown(self):
        repository = seeded_repository()
        repository.add_grant(PermissionGrant(
            "GRANT-001", EMPLOYEE, PERMISSION, "BUS-001", OWNER, True,
        ))
        access = AccessController(repository, owner_id=OWNER)

        def unavailable_audit(_event):
            raise RuntimeError("audit unavailable")

        repository.append_audit = unavailable_audit
        with self.assertRaises(AuditAppendNotConfirmedError):
            access.require(EMPLOYEE, PERMISSION, "BUS-001")
        self.assertEqual(repository.audit_events, [])

    def _sqlite_business_scope_repository(self, path, *, include_grant):
        repository = SQLiteRegistryRepository(path)
        repository.add_group(Group("GRP-001", "AI Group"))
        repository.add_company(Company("CO-001", "GRP-001", "Operations", "active"))
        repository.add_business(Business("BUS-001", "GRP-001", "CO-001", "TIA", "active"))
        repository.add_employee(Employee(EMPLOYEE, "Test Employee"))
        repository.add_role(JobRole("ROLE-DB", "Operations", None))
        repository.add_assignment(Assignment(
            "ASN-DB", EMPLOYEE, "ROLE-DB", Scope("GRP-001"),
            AssignmentStatus.ACCEPTED,
        ))
        repository.add_role_permission(RolePermissionGrant(
            "RPM-DB", "ROLE-DB", PERMISSION, Scope("GRP-001"), OWNER, True,
        ))
        repository.add_permission_definition(PermissionDefinition(
            PERMISSION, "Read Group tasks", False, PermissionStatus.ACTIVE, OWNER,
        ))
        if include_grant:
            repository.add_scoped_grant(ScopedPermissionGrant(
                "SGR-DB", EMPLOYEE, PERMISSION,
                Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
                OWNER, True,
            ))
        return repository

    def test_sqlite_allowed_authorization_inside_caller_transaction_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite"
            repository = self._sqlite_business_scope_repository(path, include_grant=True)
            access = AccessController(repository, owner_id=OWNER)
            with repository.transaction():
                with self.assertRaises(AuditAppendNotConfirmedError):
                    access.require_scope(
                        EMPLOYEE, PERMISSION,
                        Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
                    )
            self.assertFalse(repository.connection.in_transaction)
            self.assertEqual(repository.audit_events, [])
            repository.close()

    def test_sqlite_scoped_grant_audit_rejection_rolls_back_grant(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite"
            repository = self._sqlite_business_scope_repository(path, include_grant=False)
            access = AccessController(repository, owner_id=OWNER)

            def reject_audit(_event):
                raise RuntimeError("simulated audit rejection")

            repository.append_audit = reject_audit
            with self.assertRaisesRegex(RuntimeError, "simulated audit rejection"):
                access.grant_scoped_permission(
                    grant_id="SGR-NEW", subject_id=EMPLOYEE, permission=PERMISSION,
                    scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
                    approved_by=OWNER,
                )
            self.assertFalse(repository.connection.in_transaction)
            repository.close()

            reopened = SQLiteRegistryRepository(path)
            self.assertNotIn("SGR-NEW", reopened.scoped_grants)
            self.assertEqual((), reopened.list_audit_events(
                resource_type="business", resource_id="BUS-001",
            ))
            reopened.close()

    def test_sqlite_scoped_grant_append_then_error_rolls_back_grant_and_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite"
            repository = self._sqlite_business_scope_repository(path, include_grant=False)
            access = AccessController(repository, owner_id=OWNER)
            append_audit = repository.append_audit

            def append_then_error(event):
                append_audit(event)
                raise RuntimeError("simulated lost audit acknowledgement")

            repository.append_audit = append_then_error
            with self.assertRaisesRegex(RuntimeError, "lost audit acknowledgement"):
                access.grant_scoped_permission(
                    grant_id="SGR-NEW", subject_id=EMPLOYEE, permission=PERMISSION,
                    scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
                    approved_by=OWNER,
                )
            self.assertFalse(repository.connection.in_transaction)
            repository.close()

            reopened = SQLiteRegistryRepository(path)
            self.assertNotIn("SGR-NEW", reopened.scoped_grants)
            events = reopened.list_audit_events(
                resource_type="business", resource_id="BUS-001",
            )
            self.assertEqual(0, len(events))
            reopened.close()

    def test_sqlite_scoped_revoke_audit_rejection_rolls_back_revocation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite"
            repository = self._sqlite_business_scope_repository(path, include_grant=True)
            access = AccessController(repository, owner_id=OWNER)

            def reject_audit(_event):
                raise RuntimeError("simulated audit rejection")

            repository.append_audit = reject_audit
            with self.assertRaisesRegex(RuntimeError, "simulated audit rejection"):
                access.revoke_scoped_permission("SGR-DB", revoked_by=OWNER)
            self.assertFalse(repository.connection.in_transaction)
            repository.close()

            reopened = SQLiteRegistryRepository(path)
            self.assertTrue(reopened.scoped_grants["SGR-DB"].active)
            self.assertEqual((), reopened.list_audit_events(
                resource_type="business", resource_id="BUS-001",
            ))
            reopened.close()

    def test_sqlite_scoped_revoke_append_then_error_rolls_back_revocation_and_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite"
            repository = self._sqlite_business_scope_repository(path, include_grant=True)
            access = AccessController(repository, owner_id=OWNER)
            append_audit = repository.append_audit

            def append_then_error(event):
                append_audit(event)
                raise RuntimeError("simulated lost audit acknowledgement")

            repository.append_audit = append_then_error
            with self.assertRaisesRegex(RuntimeError, "lost audit acknowledgement"):
                access.revoke_scoped_permission("SGR-DB", revoked_by=OWNER)
            self.assertFalse(repository.connection.in_transaction)
            repository.close()

            reopened = SQLiteRegistryRepository(path)
            self.assertTrue(reopened.scoped_grants["SGR-DB"].active)
            events = reopened.list_audit_events(
                resource_type="business", resource_id="BUS-001",
            )
            self.assertEqual(0, len(events))
            reopened.close()


if __name__ == "__main__":
    unittest.main()
