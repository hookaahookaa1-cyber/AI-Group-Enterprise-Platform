from permission_fixtures import seed_permission_catalogue
import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError, InvalidRecordError
from group_foundation.models import AssignmentStatus, IdentityStatus, Scope
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.repository import PermissionGrant


class IdentityLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repository = SQLiteRegistryRepository(Path(self.temp.name) / "identity.sqlite3")
        self.app = FoundationApplication(self.repository)
        seed_permission_catalogue(self.app)
        self.app.create_group("G-1", "Group")
        self.app.create_company("C-1", "G-1", "Company")
        self.app.create_business("B-1", "G-1", "C-1", "Business")
        self.app.create_employee("EMP-X", "Test Principal")
        self.app.create_role("ROLE-X", "Test Role")
        self.app.create_assignment("ASN-X", "EMP-X", "ROLE-X", Scope("G-1"), AssignmentStatus.ASSIGNED)
        self.app.create_identity("ID-EMP-X", "EMP-X")
        self.app.grant_role_permission(
            mapping_id="RPM-EMP-X-READ", role_id="ROLE-X",
            permission="business:read", scope=Scope("G-1"), approved_by="OWNER",
        )

    def tearDown(self):
        self.repository.close()
        self.temp.cleanup()

    def transition(self, target, reason=""):
        return self.app.transition_identity(
            "ID-EMP-X", target=target, actor_id="OWNER", reason=reason
        )

    def test_identity_lifecycle_and_terminal_revocation_persist(self):
        self.assertEqual(IdentityStatus.PLANNED, self.repository.identities["ID-EMP-X"].status)
        self.transition("provisioned")
        self.transition("active")
        self.app.grant_business_access(
            grant_id="GR-X", subject_id="EMP-X", permission="business:read",
            business_id="B-1", approved_by="OWNER",
        )
        self.app.check_business_access(
            actor_id="EMP-X", permission="business:read", business_id="B-1"
        )
        self.transition("suspended", reason="Security review")
        self.assertFalse(self.repository.grants["GR-X"].active)
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access(
                actor_id="EMP-X", permission="business:read", business_id="B-1"
            )
        self.transition("active")
        self.assertFalse(self.repository.grants["GR-X"].active)
        self.transition("suspended", reason="Final offboarding")
        self.transition("revoked", reason="Principal retired")
        self.repository.close()

        self.repository = SQLiteRegistryRepository(self.repository.database_path)
        try:
            self.assertEqual(IdentityStatus.REVOKED, self.repository.identities["ID-EMP-X"].status)
            self.assertFalse(self.repository.grants["GR-X"].active)
            self.assertTrue(any(
                event.action == "identity.lifecycle.transition"
                and event.outcome == "revoked"
                for event in self.repository.audit_events
            ))
        finally:
            self.repository.close()

    def test_planned_and_provisioned_identities_cannot_receive_or_use_grants(self):
        # A stale grant must not become usable merely because an identity record
        # exists in a non-active lifecycle state.
        self.repository.add_grant(PermissionGrant(
            "GR-STALE", "EMP-X", "business:read", "B-1", "OWNER",
        ))
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access(
                actor_id="EMP-X", permission="business:read", business_id="B-1",
            )

        with self.assertRaises(AccessDeniedError):
            self.app.grant_business_access(
                grant_id="GR-PLANNED", subject_id="EMP-X",
                permission="business:read", business_id="B-1", approved_by="OWNER",
            )

        self.transition("provisioned")
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access(
                actor_id="EMP-X", permission="business:read", business_id="B-1",
            )
        with self.assertRaises(AccessDeniedError):
            self.app.grant_business_access(
                grant_id="GR-PROVISIONED", subject_id="EMP-X",
                permission="business:read", business_id="B-1", approved_by="OWNER",
            )

        denials = [
            event for event in self.repository.audit_events
            if event.actor_id == "EMP-X" and event.action == "business:read"
            and event.outcome == "denied"
        ]
        self.assertGreaterEqual(len(denials), 2)

    def test_only_owner_can_change_identity_lifecycle(self):
        with self.assertRaises(AccessDeniedError):
            self.app.transition_identity(
                "ID-EMP-X", target="provisioned", actor_id="EMP-001"
            )
        self.assertEqual(IdentityStatus.PLANNED, self.repository.identities["ID-EMP-X"].status)

    def test_invalid_transitions_and_missing_reasons_are_rejected(self):
        with self.assertRaises(InvalidRecordError):
            self.transition("active")
        with self.assertRaises(InvalidRecordError):
            self.transition("suspended")
        self.transition("provisioned")
        self.transition("active")
        self.transition("revoked", reason="Offboarded")
        with self.assertRaises(InvalidRecordError):
            self.transition("active")

    def test_suspended_or_revoked_identity_cannot_receive_new_grants(self):
        self.transition("provisioned")
        self.transition("active")
        self.app.grant_business_access(
            grant_id="GR-BEFORE", subject_id="EMP-X", permission="business:read",
            business_id="B-1", approved_by="OWNER",
        )
        self.transition("suspended", reason="Security review")
        with self.assertRaises(AccessDeniedError):
            self.app.grant_business_access(
                grant_id="GR-DURING", subject_id="EMP-X", permission="business:read",
                business_id="B-1", approved_by="OWNER",
            )
        self.transition("active")
        self.app.grant_business_access(
            grant_id="GR-AFTER", subject_id="EMP-X", permission="business:read",
            business_id="B-1", approved_by="OWNER",
        )
        self.transition("revoked", reason="Permanent offboarding")
        with self.assertRaises(AccessDeniedError):
            self.app.grant_business_access(
                grant_id="GR-AFTER-REVOKED", subject_id="EMP-X",
                permission="business:read", business_id="B-1", approved_by="OWNER",
            )

    def test_suspension_revokes_all_active_grants_for_employee(self):
        self.transition("provisioned")
        self.transition("active")
        for grant_id, business_id in (("GR-A", "B-1"),):
            self.app.grant_business_access(
                grant_id=grant_id, subject_id="EMP-X", permission="business:read",
                business_id=business_id, approved_by="OWNER",
            )
        self.transition("suspended", reason="Temporary suspension")
        self.assertFalse(self.repository.grants["GR-A"].active)
        self.assertTrue(any(
            event.action == "access.revoke.identity_lifecycle"
            and event.resource_id == "GR-A"
            for event in self.repository.audit_events
        ))


    def _prepare_active_identity_with_grant(self):
        self.transition("provisioned")
        self.transition("active")
        self.app.grant_business_access(
            grant_id="GR-FAULT", subject_id="EMP-X", permission="business:read",
            business_id="B-1", approved_by="OWNER",
        )
        return len(self.repository.list_audit_events())

    def _reopen_repository(self):
        database_path = self.repository.database_path
        self.repository.close()
        self.temp.cleanup()
        self.temp = tempfile.TemporaryDirectory()
        # Preserve the original database outside the temporary directory before reopening.
        return database_path

    def test_identity_lifecycle_revoke_append_then_error_rolls_back_status_grant_and_audit(self):
        baseline_audit_count = self._prepare_active_identity_with_grant()
        append_audit = self.repository.append_audit

        def append_then_raise(event):
            append_audit(event)
            if event.action == "access.revoke.identity_lifecycle":
                raise RuntimeError("simulated grant-revoke audit acknowledgement loss")

        self.repository.append_audit = append_then_raise
        with self.assertRaisesRegex(RuntimeError, "acknowledgement loss"):
            self.transition("suspended", reason="Security review")
        self.repository.append_audit = append_audit

        database_path = self.repository.database_path
        self.repository.close()
        reopened = SQLiteRegistryRepository(database_path)
        try:
            self.assertEqual(IdentityStatus.ACTIVE, reopened.identities["ID-EMP-X"].status)
            self.assertTrue(reopened.grants["GR-FAULT"].active)
            self.assertEqual(baseline_audit_count, len(reopened.list_audit_events()))
            self.assertFalse(reopened.connection.in_transaction)
        finally:
            reopened.close()

    def test_identity_lifecycle_terminal_append_then_error_rolls_back_both_audit_events(self):
        baseline_audit_count = self._prepare_active_identity_with_grant()
        append_audit = self.repository.append_audit

        def append_then_raise(event):
            append_audit(event)
            if event.action == "identity.lifecycle.transition":
                raise RuntimeError("simulated lifecycle audit acknowledgement loss")

        self.repository.append_audit = append_then_raise
        with self.assertRaisesRegex(RuntimeError, "acknowledgement loss"):
            self.transition("revoked", reason="Permanent offboarding")
        self.repository.append_audit = append_audit

        database_path = self.repository.database_path
        self.repository.close()
        reopened = SQLiteRegistryRepository(database_path)
        try:
            self.assertEqual(IdentityStatus.ACTIVE, reopened.identities["ID-EMP-X"].status)
            self.assertTrue(reopened.grants["GR-FAULT"].active)
            self.assertEqual(baseline_audit_count, len(reopened.list_audit_events()))
            self.assertFalse(reopened.connection.in_transaction)
        finally:
            reopened.close()


if __name__ == "__main__":
    unittest.main()
