import asyncio
import sqlite3
import time
import unittest
from datetime import datetime, timezone, timedelta

from group_foundation.application import FoundationApplication
from group_foundation.models import (
    AssignmentStatus, PermissionDefinition, PermissionStatus, RolePermissionGrant, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository, PermissionGrant
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims
from group_operating_systems.tools.audit import AuditIntegrityError, SQLiteGroupToolAuditReader, SQLiteGroupToolAuditSink
from group_operating_systems.tools.foundation_context import FoundationGroupToolContextVerifier


class CredentialVerifier:
    def verify(self, credential):
        if credential != "valid-credential":
            raise ValueError("invalid test credential")
        now = int(time.time())
        return VerifiedIdentityClaims(
            "https://issuer.example", "audit-reader", "group-tool-api",
            now - 60, now + 3600, now - 30,
        )


class GroupToolAuditReaderTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.foundation = FoundationApplication(
            InMemoryRegistryRepository(), credential_verifier=CredentialVerifier(),
            expected_issuer="https://issuer.example", expected_audience="group-tool-api",
        )
        self.foundation.create_group("G-AUDIT", "Audit Group")
        self.foundation.create_company("C-AUDIT-1", "G-AUDIT", "Company 1", "active")
        self.foundation.create_company("C-AUDIT-2", "G-AUDIT", "Company 2", "active")
        self.foundation.create_business("B-AUDIT-1", "G-AUDIT", "C-AUDIT-1", "Business 1", "active")
        self.foundation.create_business("B-AUDIT-2", "G-AUDIT", "C-AUDIT-2", "Business 2", "active")
        self.foundation.create_employee("EMP-AUDIT", "Audit Reader")
        self.foundation.create_role("ROLE-AUDIT", "Audit Reader")
        self.scope1 = Scope("G-AUDIT", company_id="C-AUDIT-1", business_id="B-AUDIT-1")
        self.scope2 = Scope("G-AUDIT", company_id="C-AUDIT-2", business_id="B-AUDIT-2")
        self.foundation.create_assignment(
            "ASN-AUDIT", "EMP-AUDIT", "ROLE-AUDIT", self.scope1,
            AssignmentStatus.ACCEPTED,
        )
        self.foundation.create_identity(
            "PRINCIPAL-AUDIT", "EMP-AUDIT", principal_type="human", status="active",
        )
        self.foundation.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "audit-reader", "PRINCIPAL-AUDIT", "EMP-AUDIT",
        ))
        permission = "group.tool.audit.read"
        self.foundation.repository.add_permission_definition(PermissionDefinition(
            permission, "Read Group Tool audit metadata", False,
            PermissionStatus.ACTIVE, "OWNER",
        ))
        self.foundation.repository.add_role_permission(RolePermissionGrant(
            "RPM-AUDIT", "ROLE-AUDIT", permission,
            Scope("G-AUDIT", company_id="C-AUDIT-1"), "OWNER", True,
        ))
        self.foundation.repository.add_grant(PermissionGrant(
            "GRANT-AUDIT", "EMP-AUDIT", permission, "B-AUDIT-1", "OWNER", True,
        ))
        self.context = self.foundation.authenticate("valid-credential")
        ticks = iter(range(3))
        base = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)
        self.sink = SQLiteGroupToolAuditSink(
            self.db, clock=lambda: base + timedelta(seconds=next(ticks)),
        )
        for scope, task_id in ((self.scope1, "TASK-A1"), (self.scope1, "TASK-A2"), (self.scope2, "TASK-B1")):
            asyncio.run(self.sink.record_attempt(
                principal_id="PRINCIPAL-AUDIT", employee_id="EMP-AUDIT",
                task_id=task_id, correlation_id="corr:" + task_id,
                scope=scope, tool_ref="ops.service_catalog.read@1.0.0",
                idempotency_key="idem:" + task_id,
                payload_digest="a" * 64, outcome="completed", approval_ref=None,
            ))
        self.reader = SQLiteGroupToolAuditReader(
            self.db, FoundationGroupToolContextVerifier(self.foundation),
            self.foundation.access,
        )

    def test_reads_only_exact_authorized_business_scope_and_returns_metadata(self):
        records = self.reader.list_events(self.context, scope=self.scope1, limit=10)
        self.assertEqual({item.task_id for item in records}, {"TASK-A1", "TASK-A2"})
        self.assertTrue(all(item.scope == self.scope1 for item in records))
        self.assertTrue(all(item.tool_ref == "ops.service_catalog.read@1.0.0" for item in records))
        self.assertFalse(hasattr(records[0], "payload"))
        self.assertFalse(hasattr(records[0], "payload_digest"))
        self.assertFalse(hasattr(records[0], "idempotency_key"))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM group_tool_audit_events").fetchone()[0], 3)

    def test_reader_fails_closed_when_audit_chain_is_modified(self):
        event_id = self.db.execute(
            "SELECT event_id FROM group_tool_audit_events ORDER BY rowid LIMIT 1"
        ).fetchone()[0]
        self.db.execute(
            "UPDATE group_tool_audit_events SET outcome='failed' WHERE event_id=?",
            (event_id,),
        )
        self.db.commit()
        with self.assertRaises(AuditIntegrityError):
            self.reader.list_events(self.context, scope=self.scope1, limit=10)

    def test_foundation_denies_other_business_scope(self):
        from group_foundation.errors import AccessDeniedError
        with self.assertRaises(AccessDeniedError):
            self.reader.list_events(self.context, scope=self.scope2, limit=10)

    def test_limit_and_cursor_are_bounded_and_timezone_aware(self):
        with self.assertRaises(ValueError):
            self.reader.list_events(self.context, scope=self.scope1, limit=0)
        with self.assertRaises(ValueError):
            self.reader.list_events(self.context, scope=self.scope1, limit=101)
        with self.assertRaises(ValueError):
            self.reader.list_events(
                self.context, scope=self.scope1, before=datetime(2026, 11, 29, 12),
            )
        one = self.reader.list_events(self.context, scope=self.scope1, limit=1)
        self.assertEqual(len(one), 1)
        self.assertEqual(one[0].task_id, "TASK-A2")
        before = datetime(2026, 11, 29, 12, 0, 1, tzinfo=timezone.utc)
        older = self.reader.list_events(self.context, scope=self.scope1, before=before)
        self.assertEqual({item.task_id for item in older}, {"TASK-A1"})


if __name__ == "__main__":
    unittest.main()
