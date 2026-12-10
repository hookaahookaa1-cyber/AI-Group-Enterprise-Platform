from permission_fixtures import seed_permission_catalogue
import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.models import AssignmentStatus, Scope
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class RolePermissionRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repository = SQLiteRegistryRepository(Path(self.temp.name) / "rbac.sqlite3")
        self.app = FoundationApplication(self.repository)
        self.app.create_group("G-1", "Group")
        self.app.create_company("C-1", "G-1", "Company")
        self.app.create_business("B-A", "G-1", "C-1", "Business A")
        self.app.create_business("B-B", "G-1", "C-1", "Business B")
        seed_permission_catalogue(self.app)
        self.app.create_employee("EMP-1", "Employee")
        self.app.create_role("ROLE-1", "Scoped Role")
        self.app.create_assignment(
            "ASN-1", "EMP-1", "ROLE-1", Scope("G-1", "C-1", "B-A"),
            AssignmentStatus.ASSIGNED,
        )

    def tearDown(self):
        self.repository.close()
        self.temp.cleanup()


    def test_authority_rules_persist_across_sqlite_reopen(self):
        rule_id = "AR-finance.commit-B-A"
        self.assertEqual("active", self.repository.authority_rules[rule_id].status.value)
        self.repository.close()
        self.repository = SQLiteRegistryRepository(
            Path(self.temp.name) / "rbac.sqlite3"
        )
        persisted = self.repository.authority_rules[rule_id]
        self.assertEqual("finance.commit", persisted.action)
        self.assertEqual("business:B-A", persisted.scope_key)
        self.assertFalse(persisted.independent_review_required)
        self.assertEqual("active", persisted.status.value)

    def test_permission_requires_owner_mapping_and_active_assignment_scope(self):
        with self.assertRaises(AccessDeniedError):
            self.app.grant_business_access(
                grant_id="GR-1", subject_id="EMP-1", permission="business:read",
                business_id="B-A", approved_by="OWNER",
            )
        with self.assertRaises(AccessDeniedError):
            self.app.grant_role_permission(
                mapping_id="RPM-WIDE", role_id="ROLE-1",
                permission="business:read", scope=Scope("G-1"), approved_by="OWNER",
            )
        with self.assertRaises(AccessDeniedError):
            self.app.grant_role_permission(
                mapping_id="RPM-OTHER", role_id="ROLE-1",
                permission="business:read", scope=Scope("G-1", "C-1", "B-B"),
                approved_by="OWNER",
            )
        with self.assertRaises(AccessDeniedError):
            self.app.grant_role_permission(
                mapping_id="RPM-NONOWNER", role_id="ROLE-1",
                permission="business:read", scope=Scope("G-1", "C-1", "B-A"),
                approved_by="EMP-1",
            )

        self.app.grant_role_permission(
            mapping_id="RPM-A-READ", role_id="ROLE-1",
            permission="business:read", scope=Scope("G-1", "C-1", "B-A"),
            approved_by="OWNER",
        )
        self.app.grant_business_access(
            grant_id="GR-1", subject_id="EMP-1", permission="business:read",
            business_id="B-A", approved_by="OWNER",
        )
        self.app.check_business_access(
            actor_id="EMP-1", permission="business:read", business_id="B-A"
        )
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access(
                actor_id="EMP-1", permission="business:read", business_id="B-B"
            )

        self.app.revoke_role_permission(mapping_id="RPM-A-READ", actor_id="OWNER")
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access(
                actor_id="EMP-1", permission="business:read", business_id="B-A"
            )
        self.assertTrue(any(
            event.action == "role_permission.revoke"
            and event.resource_id == "RPM-A-READ"
            for event in self.repository.audit_events
        ))

    def test_role_permission_mapping_survives_sqlite_reopen(self):
        self.app.grant_role_permission(
            mapping_id="RPM-A-READ", role_id="ROLE-1",
            permission="business:read", scope=Scope("G-1", "C-1", "B-A"),
            approved_by="OWNER",
        )
        self.repository.close()
        self.repository = SQLiteRegistryRepository(self.repository.database_path)
        self.app = FoundationApplication(self.repository)
        self.assertIn("RPM-A-READ", self.repository.role_permissions)
        self.assertEqual("active", self.repository.permission_catalog["business:read"].status.value)
        self.app.revoke_role_permission(mapping_id="RPM-A-READ", actor_id="OWNER")
        self.repository.close()
        self.repository = SQLiteRegistryRepository(self.repository.database_path)
        self.assertFalse(self.repository.role_permissions["RPM-A-READ"].active)


    def test_unknown_business_and_inactive_permission_denials_are_audited(self):
        from group_foundation.errors import RecordNotFoundError

        with self.assertRaises(RecordNotFoundError):
            self.app.check_business_access(
                actor_id="EMP-1", permission="business:read",
                business_id="B-NOT-REGISTERED",
            )
        missing_business_event = self.repository.audit_events[-1]
        self.assertEqual("business:read", missing_business_event.action)
        self.assertEqual("B-NOT-REGISTERED", missing_business_event.resource_id)
        self.assertEqual("denied", missing_business_event.outcome)
        self.assertEqual("Target business does not exist", missing_business_event.reason)

        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access(
                actor_id="EMP-1", permission="unregistered:permission",
                business_id="B-A",
            )
        inactive_permission_event = self.repository.audit_events[-1]
        self.assertEqual("unregistered:permission", inactive_permission_event.action)
        self.assertEqual("B-A", inactive_permission_event.resource_id)
        self.assertEqual("denied", inactive_permission_event.outcome)
        self.assertIn("permission catalogue", inactive_permission_event.reason)


    def test_role_permission_grant_rolls_back_when_audit_append_rejects(self):
        def reject_audit(_event):
            raise RuntimeError("audit append rejected")

        self.repository.append_audit = reject_audit
        with self.assertRaisesRegex(RuntimeError, "audit append rejected"):
            self.app.grant_role_permission(
                mapping_id="RPM-APPEND-REJECT", role_id="ROLE-1",
                permission="business:read", scope=Scope("G-1", "C-1", "B-A"),
                approved_by="OWNER",
            )

        self.assertNotIn("RPM-APPEND-REJECT", self.repository.role_permissions)
        self.assertEqual(
            0,
            self.repository.connection.execute(
                "SELECT COUNT(*) FROM role_permission_grants WHERE mapping_id = ?",
                ("RPM-APPEND-REJECT",),
            ).fetchone()[0],
        )
        self.repository.close()
        self.repository = SQLiteRegistryRepository(Path(self.temp.name) / "rbac.sqlite3")
        self.assertNotIn("RPM-APPEND-REJECT", self.repository.role_permissions)
        self.assertFalse(any(
            event.action == "role_permission.grant"
            and event.resource_id == "RPM-APPEND-REJECT"
            for event in self.repository.audit_events
        ))

    def test_role_permission_grant_rolls_back_append_then_error_before_commit(self):
        append_audit = self.repository.append_audit

        def append_then_raise(event):
            append_audit(event)
            raise RuntimeError("append succeeded then raised before transaction commit")

        self.repository.append_audit = append_then_raise
        with self.assertRaisesRegex(RuntimeError, "append succeeded then raised"):
            self.app.grant_role_permission(
                mapping_id="RPM-APPEND-THEN-ERROR", role_id="ROLE-1",
                permission="business:read", scope=Scope("G-1", "C-1", "B-A"),
                approved_by="OWNER",
            )

        self.assertNotIn("RPM-APPEND-THEN-ERROR", self.repository.role_permissions)
        self.assertFalse(any(
            event.action == "role_permission.grant"
            and event.resource_id == "RPM-APPEND-THEN-ERROR"
            for event in self.repository.audit_events
        ))
        self.repository.close()
        self.repository = SQLiteRegistryRepository(Path(self.temp.name) / "rbac.sqlite3")
        self.assertNotIn("RPM-APPEND-THEN-ERROR", self.repository.role_permissions)
        self.assertFalse(any(
            event.action == "role_permission.grant"
            and event.resource_id == "RPM-APPEND-THEN-ERROR"
            for event in self.repository.audit_events
        ))

    def test_role_permission_revoke_rolls_back_when_audit_append_rejects(self):
        self.app.grant_role_permission(
            mapping_id="RPM-REVOKE-APPEND-REJECT", role_id="ROLE-1",
            permission="business:read", scope=Scope("G-1", "C-1", "B-A"),
            approved_by="OWNER",
        )

        def reject_audit(_event):
            raise RuntimeError("revoke audit append rejected")

        self.repository.append_audit = reject_audit
        with self.assertRaisesRegex(RuntimeError, "revoke audit append rejected"):
            self.app.revoke_role_permission(
                mapping_id="RPM-REVOKE-APPEND-REJECT", actor_id="OWNER",
            )

        self.assertTrue(
            self.repository.role_permissions["RPM-REVOKE-APPEND-REJECT"].active
        )
        self.assertEqual(
            1,
            self.repository.connection.execute(
                "SELECT active FROM role_permission_grants WHERE mapping_id = ?",
                ("RPM-REVOKE-APPEND-REJECT",),
            ).fetchone()[0],
        )
        self.assertFalse(any(
            event.action == "role_permission.revoke"
            and event.resource_id == "RPM-REVOKE-APPEND-REJECT"
            for event in self.repository.audit_events
        ))
        self.repository.close()
        self.repository = SQLiteRegistryRepository(Path(self.temp.name) / "rbac.sqlite3")
        self.assertTrue(
            self.repository.role_permissions["RPM-REVOKE-APPEND-REJECT"].active
        )


    def test_role_permission_revoke_rolls_back_append_then_error_before_commit(self):
        self.app.grant_role_permission(
            mapping_id="RPM-REVOKE-APPEND-THEN-ERROR", role_id="ROLE-1",
            permission="business:read", scope=Scope("G-1", "C-1", "B-A"),
            approved_by="OWNER",
        )
        append_audit = self.repository.append_audit

        def append_then_raise(event):
            append_audit(event)
            if event.action == "role_permission.revoke":
                raise RuntimeError("revoke append succeeded then raised before transaction commit")

        self.repository.append_audit = append_then_raise
        with self.assertRaisesRegex(RuntimeError, "revoke append succeeded then raised"):
            self.app.revoke_role_permission(
                mapping_id="RPM-REVOKE-APPEND-THEN-ERROR", actor_id="OWNER",
            )

        self.assertTrue(
            self.repository.role_permissions["RPM-REVOKE-APPEND-THEN-ERROR"].active
        )
        self.assertFalse(any(
            event.action == "role_permission.revoke"
            and event.resource_id == "RPM-REVOKE-APPEND-THEN-ERROR"
            for event in self.repository.audit_events
        ))
        self.repository.close()
        self.repository = SQLiteRegistryRepository(Path(self.temp.name) / "rbac.sqlite3")
        self.assertTrue(
            self.repository.role_permissions["RPM-REVOKE-APPEND-THEN-ERROR"].active
        )
        self.assertFalse(any(
            event.action == "role_permission.revoke"
            and event.resource_id == "RPM-REVOKE-APPEND-THEN-ERROR"
            for event in self.repository.audit_events
        ))


if __name__ == "__main__":
    unittest.main()
