"""Tests for Group/Company/Business scope-aware authorization."""

import tempfile
import unittest
from pathlib import Path

from group_foundation.access_control import AccessController
from group_foundation.correlation import correlation_context
from group_foundation.errors import AccessDeniedError, AuditAppendNotConfirmedError, RecordNotFoundError
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group, JobRole,
    IdentityStatus, PermissionDefinition, PermissionStatus, PrincipalIdentity, RolePermissionGrant, Scope,
)
from group_foundation.repository import (
    ApprovalRecord, InMemoryRegistryRepository, ScopedPermissionGrant,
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

    def test_all_scoped_authorization_branches_emit_exact_event_tuples(self):
        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        def assert_event(actor_id, permission, outcome, reason, business_id="BUS-001"):
            event = repository.audit_events[-1]
            self.assertTrue(event.event_id.startswith(
                "scope-authz-allowed:" if outcome == "allowed" else "scope-authz-denied:"
            ))
            self.assertEqual(event.actor_id, actor_id)
            self.assertEqual(event.action, permission)
            self.assertEqual(event.resource_type, "business")
            self.assertEqual(event.resource_id, business_id)
            self.assertEqual(event.scope_key, f"business:{business_id}")
            self.assertEqual(event.outcome, outcome)
            self.assertEqual(event.reason, reason)

        with self.assertRaises(RecordNotFoundError):
            access.require_scope(
                EMPLOYEE, PERMISSION,
                Scope("GRP-001", company_id="CO-001", business_id="BUS-MISSING"),
            )
        assert_event(
            EMPLOYEE, PERMISSION, "denied",
            "Requested Group/Company/Business scope does not exist or is inconsistent",
            business_id="BUS-MISSING",
        )

        with self.assertRaises(AccessDeniedError):
            access.require_scope(EMPLOYEE, "missing.permission", scope)
        assert_event(
            EMPLOYEE, "missing.permission", "denied",
            "Permission is missing from or inactive in the permission catalogue",
        )

        with self.assertRaises(AccessDeniedError):
            access.require_scope("EMP-UNKNOWN", PERMISSION, scope)
        assert_event(
            "EMP-UNKNOWN", PERMISSION, "denied", "Actor is not a registered employee",
        )

        repository.add_employee(Employee("EMP-NO-ASG", "No Assignment"))
        with self.assertRaises(AccessDeniedError):
            access.require_scope("EMP-NO-ASG", PERMISSION, scope)
        assert_event(
            "EMP-NO-ASG", PERMISSION, "denied",
            "No active role assignment covers the requested scope",
        )

        access.create_permission_definition(
            permission_id="test.unmapped", description="No role mapping",
            owner_reserved=False, actor_id=OWNER,
        )
        access.transition_permission_definition(
            "test.unmapped", target="active", actor_id=OWNER,
        )
        with self.assertRaises(AccessDeniedError):
            access.require_scope(EMPLOYEE, "test.unmapped", scope)
        assert_event(
            EMPLOYEE, "test.unmapped", "denied",
            "No Owner-approved role-permission mapping covers this action and scope",
        )

        repository.add_identity(PrincipalIdentity(
            "ID-EMP-001", EMPLOYEE, status=IdentityStatus.SUSPENDED,
        ))
        with self.assertRaises(AccessDeniedError):
            access.require_scope(EMPLOYEE, PERMISSION, scope)
        assert_event(
            EMPLOYEE, PERMISSION, "denied",
            "Workforce identity is not Active",
        )

        repository.add_employee(Employee("EMP-NO-GRANT", "No Grant"))
        repository.add_assignment(Assignment(
            "ASN-NO-GRANT", "EMP-NO-GRANT", "ROLE-001", Scope("GRP-001"),
            AssignmentStatus.ACCEPTED,
        ))
        with self.assertRaises(AccessDeniedError):
            access.require_scope("EMP-NO-GRANT", PERMISSION, scope)
        assert_event(
            "EMP-NO-GRANT", PERMISSION, "denied",
            "No active subject permission grant covers this scope",
        )

        repository.update_identity(PrincipalIdentity(
            "ID-EMP-001", EMPLOYEE, status=IdentityStatus.ACTIVE,
        ))
        access.create_permission_definition(
            permission_id="finance.commit", description="Owner reserved",
            owner_reserved=True, actor_id=OWNER,
        )
        access.transition_permission_definition(
            "finance.commit", target="active", actor_id=OWNER,
        )
        repository.add_role_permission(RolePermissionGrant(
            "RPM-FINANCE", "ROLE-001", "finance.commit", Scope("GRP-001"), OWNER, True,
        ))
        repository.add_scoped_grant(ScopedPermissionGrant(
            "SGR-FINANCE", EMPLOYEE, "finance.commit", Scope("GRP-001"), OWNER, True,
        ))
        with self.assertRaises(AccessDeniedError):
            access.require_scope(EMPLOYEE, "finance.commit", scope)
        assert_event(
            EMPLOYEE, "finance.commit", "denied",
            "Explicit Owner approval is missing",
        )

        access.require_scope(EMPLOYEE, PERMISSION, scope)
        assert_event(EMPLOYEE, PERMISSION, "allowed", "")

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
        self.assertEqual(captured.records[0].failure_type, "UnconfirmedReceipt")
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

    def test_invalid_authorization_audit_metadata_fails_closed_for_allowed_scoped_access(self):
        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        with correlation_context("C" * 129):
            with self.assertRaises(AuditAppendNotConfirmedError):
                access.require_scope(EMPLOYEE, PERMISSION, scope)

        self.assertFalse(any(
            event.outcome == "allowed" for event in repository.audit_events
        ))

    def test_invalid_authorization_audit_metadata_preserves_primary_denial(self):
        repository = seeded_repository()
        repository.role_permissions.clear()
        access = AccessController(repository, owner_id=OWNER)

        with correlation_context("C" * 129):
            with self.assertLogs("group_foundation.scoped_access", level="ERROR") as captured:
                with self.assertRaises(AccessDeniedError):
                    access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))

        self.assertEqual(repository.audit_events, [])
        self.assertEqual(captured.records[0].failure_type, "InvalidEvent")
        self.assertNotIn("EMP-001", captured.output[0])
        self.assertNotIn("GRP-001", captured.output[0])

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


    def _sqlite_business_scope_repository(self, path, *, include_grant):
        repository = SQLiteRegistryRepository(path)
        repository.add_group(Group("GRP-001", "AI Group"))
        repository.add_company(Company("CO-001", "GRP-001", "Operations", "active"))
        repository.add_business(Business("BUS-001", "GRP-001", "CO-001", "TIA", "active"))
        repository.add_employee(Employee(EMPLOYEE, "Test Employee"))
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


    def test_scoped_allowed_path_fails_closed_on_unknown_typed_append(self):
        from group_foundation.errors import AuditAppendNotConfirmedError
        from group_foundation.repository import AuditAppendReceipt, AuditAppendStatus, audit_event_content_sha256

        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)

        def unknown_receipt(event):
            return AuditAppendReceipt(
                AuditAppendStatus.UNKNOWN, event.event_id,
                audit_event_content_sha256(event), "CALLER_TRANSACTION_ACTIVE",
            )

        repository.append_audit_once = unknown_receipt
        with self.assertRaises(AuditAppendNotConfirmedError):
            access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))
        self.assertEqual([], repository.audit_events)

    def test_scoped_allowed_path_rejects_staged_receipt_from_non_atomic_adapter(self):
        from group_foundation.errors import AuditAppendNotConfirmedError
        from group_foundation.repository import AuditAppendReceipt, AuditAppendStatus, audit_event_content_sha256

        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)
        repository.append_audit_once = lambda event: AuditAppendReceipt(
            AuditAppendStatus.STAGED, event.event_id, audit_event_content_sha256(event),
            "STAGED_IN_CALLER_UNIT_OF_WORK", transaction_ref="123456",
        )
        with self.assertRaises(AuditAppendNotConfirmedError):
            access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))
        self.assertEqual([], repository.audit_events)

    def test_scoped_allowed_path_rejects_staged_result_code_as_committed(self):
        from group_foundation.errors import AuditAppendNotConfirmedError
        from group_foundation.repository import AuditAppendReceipt, AuditAppendStatus, audit_event_content_sha256

        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)
        repository.append_audit_once = lambda event: AuditAppendReceipt(
            AuditAppendStatus.COMMITTED, event.event_id, audit_event_content_sha256(event),
            "STAGED_IN_CALLER_UNIT_OF_WORK", transaction_ref="123456",
        )
        with self.assertRaises(AuditAppendNotConfirmedError):
            access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))
        self.assertEqual([], repository.audit_events)

    def test_scoped_allowed_path_rejects_malformed_or_mismatched_receipt(self):
        from group_foundation.errors import AuditAppendNotConfirmedError
        from group_foundation.repository import AuditAppendReceipt, AuditAppendStatus

        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)
        repository.append_audit_once = lambda event: AuditAppendReceipt(
            AuditAppendStatus.COMMITTED, event.event_id, "0" * 64,
            "COMMITTED_INSERTED",
        )
        with self.assertRaises(AuditAppendNotConfirmedError):
            access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))
        self.assertEqual([], repository.audit_events)

    def test_scoped_allowed_path_accepts_exact_committed_receipt_after_append_then_error(self):
        repository = seeded_repository()
        access = AccessController(repository, owner_id=OWNER)
        original_append = repository.append_audit

        def append_then_error(event):
            original_append(event)
            raise RuntimeError("acknowledgement lost after append")

        repository.append_audit = append_then_error
        access.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-001"))
        allowed = [event for event in repository.audit_events if event.outcome == "allowed"]
        self.assertEqual(1, len(allowed))


if __name__ == "__main__":
    unittest.main()
