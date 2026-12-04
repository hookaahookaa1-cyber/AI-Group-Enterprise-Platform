from permission_fixtures import seed_permission_catalogue
import sqlite3
import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.models import AssignmentStatus, Business, Company, Employee, Group, JobRole, LegalEntity, Scope
from group_foundation.repository import ApprovalRecord, AuditEvent, PermissionGrant
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class SQLitePersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "foundation.sqlite3"

    def tearDown(self):
        self.temp_dir.cleanup()

    def _seed(self, repository):
        app = FoundationApplication(repository)
        app.create_group("GRP-001", "AI Group")
        app.create_company("CMP-001", "GRP-001", "TIA Operating Company")
        app.create_business("BUS-TIA", "GRP-001", "CMP-001", "TIA")
        app.create_business("BUS-INV", "GRP-001", "CMP-001", "Investment Research")
        seed_permission_catalogue(app)
        app.create_employee("EMP-002", "Employee Two")
        app.create_role("ROLE-002", "Test Role")
        app.create_assignment("ASN-002", "EMP-002", "ROLE-002", Scope("GRP-001"), AssignmentStatus.ASSIGNED)
        app.grant_role_permission(
            mapping_id="RPM-002-READ", role_id="ROLE-002",
            permission="business:read", scope=Scope("GRP-001"), approved_by="OWNER",
        )
        app.create_legal_entity(
            "LE-001", "CMP-001", "Registered TIA Ltd", "EG",
            "evidence://registration/001",
        )
        return app

    def test_records_grants_approvals_and_audit_survive_reopen(self):
        repository = SQLiteRegistryRepository(self.db_path)
        app = self._seed(repository)
        app.grant_business_access(
            grant_id="GR-001", subject_id="EMP-002",
            permission="business:read", business_id="BUS-TIA", approved_by="OWNER",
        )
        app.create_approval_request(
            request_id="APR-001", action="finance.commit", business_id="BUS-TIA",
            requester_id="EMP-002", preparer_id="EMP-002",
        )
        app.submit_approval_request("APR-001", actor_id="EMP-002")
        app.decide_approval_request(
            "APR-001", approver_id="OWNER", approved=True,
            reason="Owner approved through governed workflow",
        )
        app.revoke_business_access(grant_id="GR-001", actor_id="OWNER")
        repository.close()

        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            self.assertIn("GRP-001", reopened.groups)
            self.assertIn("CMP-001", reopened.companies)
            self.assertIn("BUS-TIA", reopened.businesses)
            self.assertIn("LE-001", reopened.legal_entities)
            self.assertFalse(reopened.grants["GR-001"].active)
            self.assertIn("approval:APR-001", reopened.approvals)
            self.assertIn("APR-001", reopened.approval_requests)
            self.assertEqual("approved", reopened.approval_requests["APR-001"].status.value)
            self.assertEqual("EMP-002", reopened.approvals["approval:APR-001"].preparer_id)
            self.assertIsNone(reopened.approvals["approval:APR-001"].reviewer_id)
            self.assertTrue(any(event.action == "access.grant" for event in reopened.audit_events))
            self.assertTrue(any(event.action == "access.revoke" for event in reopened.audit_events))
            with self.assertRaises(AccessDeniedError):
                FoundationApplication(reopened).check_business_access(
                    actor_id="EMP-002", permission="business:read", business_id="BUS-TIA"
                )
        finally:
            reopened.close()

    def test_audit_snapshot_pages_are_pinned_to_one_read_view(self):
        repository = SQLiteRegistryRepository(self.db_path)
        for index in range(3):
            repository.append_audit(AuditEvent(
                event_id=f"EVT-{index}", actor_id="ACTOR", action="audit.test",
                resource_type="test", resource_id=f"RES-{index}",
                scope_key="business:BUS-TIA", outcome="success",
                occurred_at=f"2026-12-04T00:00:0{index}+00:00",
            ))

        snapshot = repository.create_audit_event_snapshot(scope_key="business:BUS-TIA")
        self.assertEqual(3, snapshot.total_count)
        self.assertEqual("COMPLETE", snapshot.enumeration_status)
        self.assertEqual(3, snapshot.high_water_mark)

        first = repository.read_audit_event_snapshot_page(snapshot, limit=2)
        self.assertEqual(["EVT-0", "EVT-1"], [event.event_id for event in first.events])
        self.assertFalse(first.is_complete)
        self.assertIsNotNone(first.next_cursor)

        repository.append_audit(AuditEvent(
            event_id="EVT-LATER", actor_id="ACTOR", action="audit.test",
            resource_type="test", resource_id="RES-LATER",
            scope_key="business:BUS-TIA", outcome="success",
        ))
        second = repository.read_audit_event_snapshot_page(
            snapshot, after_cursor=first.next_cursor, limit=2,
        )
        self.assertEqual(["EVT-2"], [event.event_id for event in second.events])
        self.assertTrue(second.is_complete)
        self.assertEqual(first.snapshot_id, second.snapshot_id)
        self.assertEqual(3, second.high_water_mark)

        filtered = repository.create_audit_event_snapshot(resource_type="missing")
        self.assertEqual(0, filtered.total_count)
        empty = repository.read_audit_event_snapshot_page(filtered)
        self.assertEqual((), empty.events)
        self.assertTrue(empty.is_complete)
        with self.assertRaises(ValueError):
            repository.read_audit_event_snapshot_page(snapshot, limit=0)
        with self.assertRaises(ValueError):
            repository.read_audit_event_snapshot_page(snapshot, after_cursor=-1)
        repository.close()

    def test_failed_multi_write_transaction_rolls_back_everything(self):
        repository = SQLiteRegistryRepository(self.db_path)
        self._seed(repository)
        grant = PermissionGrant(
            "GR-ROLLBACK", "EMP-002", "business:read", "BUS-TIA", "OWNER"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            with repository.transaction():
                repository.add_grant(grant)
                repository.add_approval(ApprovalRecord(
                    "APR-INVALID", "finance.commit", "business:BUS-MISSING", "OWNER", True
                ))
        self.assertNotIn("GR-ROLLBACK", repository.grants)
        repository.close()

        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            self.assertNotIn("GR-ROLLBACK", reopened.grants)
            self.assertFalse(any(event.resource_id == "GR-ROLLBACK" for event in reopened.audit_events))
        finally:
            reopened.close()

    def test_database_rejects_cross_group_business_parent_link(self):
        repository = SQLiteRegistryRepository(self.db_path)
        repository.add_group(Group("GRP-001", "Group One"))
        repository.add_group(Group("GRP-002", "Group Two"))
        repository.add_company(Company("CMP-002", "GRP-002", "Company Two"))
        with self.assertRaises(sqlite3.IntegrityError):
            repository.add_business(
                Business("BUS-INVALID", "GRP-001", "CMP-002", "Invalid cross-group business")
            )
        self.assertNotIn("BUS-INVALID", repository.businesses)
        repository.close()


if __name__ == "__main__":
    unittest.main()
