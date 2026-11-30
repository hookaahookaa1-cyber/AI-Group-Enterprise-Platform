import asyncio
import sqlite3
import time
import tempfile
import unittest
from datetime import datetime, timezone, timedelta

from group_foundation.application import FoundationApplication
from group_foundation.models import (
    AssignmentStatus, PermissionDefinition, PermissionStatus, RolePermissionGrant, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository, ScopedPermissionGrant
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims
from group_operating_systems.tools.audit import (
    AuditIntegrityError, PreparedGroupToolAuditEvent, SQLiteGroupToolAuditSink,
)
from group_operating_systems.tools.audit_anchor import (
    AuditChainAnchorCoordinator, AuditAnchorConflict, AuditAnchorError,
)
from group_operating_systems.tools.foundation_context import FoundationGroupToolContextVerifier


class CredentialVerifier:
    def verify(self, credential):
        if credential != "valid-credential":
            raise ValueError("invalid test credential")
        now = int(time.time())
        return VerifiedIdentityClaims(
            "https://issuer.example", "audit-anchor-owner", "group-tool-api",
            now - 60, now + 3600, now - 30,
        )


class InMemoryAnchorStore:
    def __init__(self):
        self.anchor = None
        self.fail_compare_and_set = False
        self.compare_and_set_calls = 0
        self.raise_after_commit = False

    def read_latest_anchor(self):
        return self.anchor

    def compare_and_set_anchor(self, *, expected_sequence, anchor):
        self.compare_and_set_calls += 1
        current = self.anchor.sequence if self.anchor else None
        if self.fail_compare_and_set or current != expected_sequence:
            return False
        self.anchor = anchor
        if self.raise_after_commit:
            self.raise_after_commit = False
            raise ConnectionError("simulated lost response after durable anchor write")
        return True


class GroupToolAuditAnchorTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.sink = SQLiteGroupToolAuditSink(self.db)
        repository = InMemoryRegistryRepository()
        self.foundation = FoundationApplication(
            repository, credential_verifier=CredentialVerifier(),
            expected_issuer="https://issuer.example", expected_audience="group-tool-api",
        )
        self.foundation.create_group("G-ANCHOR", "Anchor Group")
        self.foundation.create_employee("EMP-OWNER", "Audit Owner")
        self.foundation.create_role("ROLE-OWNER", "Audit Owner")
        scope = Scope("G-ANCHOR")
        self.foundation.create_assignment(
            "ASN-OWNER", "EMP-OWNER", "ROLE-OWNER", scope, AssignmentStatus.ACCEPTED,
        )
        self.foundation.create_identity(
            "PRINCIPAL-OWNER", "EMP-OWNER", principal_type="human", status="active",
        )
        self.foundation.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "audit-anchor-owner", "PRINCIPAL-OWNER", "EMP-OWNER",
        ))
        for permission in ("group.tool.audit.anchor", "group.tool.audit.integrity.read"):
            self.foundation.repository.add_permission_definition(PermissionDefinition(
                permission, "Owner-controlled Group Tool audit integrity permission",
                False, PermissionStatus.ACTIVE, "OWNER",
            ))
            self.foundation.repository.add_role_permission(RolePermissionGrant(
                "RPM-" + permission, "ROLE-OWNER", permission, scope, "OWNER", True,
            ))
            self.foundation.repository.add_scoped_grant(ScopedPermissionGrant(
                "GRANT-" + permission, "EMP-OWNER", permission, scope, "OWNER", True,
            ))
        self.context = self.foundation.authenticate("valid-credential")
        self.store = InMemoryAnchorStore()
        self.coordinator = AuditChainAnchorCoordinator(
            self.sink, self.store, FoundationGroupToolContextVerifier(self.foundation),
            self.foundation.access, group_id="G-ANCHOR",
            clock=lambda: datetime(2026, 11, 29, 12, tzinfo=timezone.utc),
        )
        self.scope = Scope("G-ANCHOR", company_id="C-1", business_id="B-1")

    def append(self, task_id):
        asyncio.run(self.sink.record_attempt(
            principal_id="PRINCIPAL-OWNER", employee_id="EMP-OWNER",
            task_id=task_id, correlation_id="corr:" + task_id, scope=self.scope,
            tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:" + task_id, payload_digest="d" * 64,
            outcome="completed", approval_ref=None,
        ))

    def test_external_anchor_detects_tail_deletion_and_reports_unanchored_events(self):
        self.append("TASK-1")
        self.append("TASK-2")
        unanchored = self.coordinator.verify(self.context)
        self.assertFalse(unanchored.anchored)
        self.assertEqual(unanchored.reason_code, "AUDIT_CHAIN_NOT_ANCHORED")

        anchor = self.coordinator.anchor_current(self.context)
        self.assertEqual(anchor.sequence, 2)
        verified = self.coordinator.verify(self.context)
        self.assertTrue(verified.valid)
        self.assertEqual(verified.unanchored_events, 0)

        self.append("TASK-3")
        pending = self.coordinator.verify(self.context)
        self.assertTrue(pending.valid)
        self.assertEqual(pending.unanchored_events, 1)
        advanced_anchor = self.coordinator.anchor_current(self.context)
        self.assertEqual(advanced_anchor.sequence, 3)

        last_id = self.db.execute(
            "SELECT event_id FROM group_tool_audit_events ORDER BY rowid DESC LIMIT 1"
        ).fetchone()[0]
        self.db.execute("DELETE FROM group_tool_audit_events WHERE event_id=?", (last_id,))
        self.db.commit()
        tampered = self.coordinator.verify(self.context)
        self.assertFalse(tampered.valid)
        self.assertEqual(tampered.reason_code, "AUDIT_ANCHOR_MISMATCH")

    def test_anchor_cas_conflict_is_explicit(self):
        self.append("TASK-1")
        self.store.fail_compare_and_set = True
        with self.assertRaises(AuditAnchorConflict):
            self.coordinator.anchor_current(self.context)

    def test_anchor_and_integrity_reads_are_foundation_permission_gated(self):
        self.append("TASK-1")
        self.foundation.sessions.revoke(self.context.session_id, reason="test_revocation")
        from group_foundation.trusted_identity import AuthenticationError
        with self.assertRaises(AuthenticationError):
            self.coordinator.verify(self.context)



    def test_restoring_older_local_backup_is_detected_against_newer_external_anchor(self):
        self.append("TASK-1")
        self.append("TASK-2")
        stale_backup = sqlite3.connect(":memory:")
        self.db.backup(stale_backup)

        first_anchor = self.coordinator.anchor_current(self.context)
        self.assertEqual(first_anchor.sequence, 2)
        self.append("TASK-3")
        latest_anchor = self.coordinator.anchor_current(self.context)
        self.assertEqual(latest_anchor.sequence, 3)

        # Restore the local database snapshot from before sequence 3 was recorded.
        stale_backup.backup(self.db)
        stale_backup.close()

        restored = self.coordinator.verify(self.context)
        self.assertFalse(restored.valid)
        self.assertEqual(restored.anchor_sequence, 3)
        self.assertEqual(restored.current_sequence, 2)
        self.assertEqual(restored.reason_code, "AUDIT_ANCHOR_MISMATCH")

        # A stale restore must not be allowed to roll back the independent anchor.
        with self.assertRaises(AuditAnchorError):
            self.coordinator.anchor_current(self.context)
        self.assertEqual(self.store.read_latest_anchor().sequence, 3)

    def test_backup_restore_with_matching_anchor_remains_verifiable(self):
        self.append("TASK-1")
        self.append("TASK-2")
        anchor = self.coordinator.anchor_current(self.context)
        backup = sqlite3.connect(":memory:")
        self.db.backup(backup)

        self.append("TASK-3")
        self.assertEqual(self.coordinator.verify(self.context).unanchored_events, 1)

        # Restoring a snapshot whose chain head still matches the trusted checkpoint is valid.
        backup.backup(self.db)
        backup.close()
        restored = self.coordinator.verify(self.context)
        self.assertTrue(restored.valid)
        self.assertEqual(restored.anchor_sequence, anchor.sequence)
        self.assertEqual(restored.current_sequence, anchor.sequence)
        self.assertEqual(restored.unanchored_events, 0)


    def test_relay_resume_preserves_pending_events_and_anchors_them_once(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = directory + "/audit.sqlite3"
            self.db.close()
            self.db = sqlite3.connect(database_path)
            self.sink = SQLiteGroupToolAuditSink(self.db)
            self.coordinator = AuditChainAnchorCoordinator(
                self.sink, self.store, FoundationGroupToolContextVerifier(self.foundation),
                self.foundation.access, group_id="G-ANCHOR",
                clock=lambda: datetime(2026, 11, 29, 12, tzinfo=timezone.utc),
            )

            self.append("TASK-1")
            self.append("TASK-2")
            initial_anchor = self.coordinator.anchor_current(self.context)
            self.assertEqual(initial_anchor.sequence, 2)
            self.append("TASK-3")
            self.append("TASK-4")
            self.assertEqual(self.coordinator.verify(self.context).unanchored_events, 2)

            # Simulate process restart while two committed events await anchoring.
            self.db.close()
            self.db = sqlite3.connect(database_path)
            self.sink = SQLiteGroupToolAuditSink(self.db)
            self.coordinator = AuditChainAnchorCoordinator(
                self.sink, self.store, FoundationGroupToolContextVerifier(self.foundation),
                self.foundation.access, group_id="G-ANCHOR",
                clock=lambda: datetime(2026, 11, 29, 12, tzinfo=timezone.utc),
            )

            pending = self.coordinator.verify(self.context)
            self.assertTrue(pending.valid)
            self.assertEqual(pending.current_sequence, 4)
            self.assertEqual(pending.unanchored_events, 2)

            resumed_anchor = self.coordinator.anchor_current(self.context)
            self.assertEqual(resumed_anchor.sequence, 4)
            self.assertEqual(self.coordinator.verify(self.context).unanchored_events, 0)
            self.assertEqual(self.coordinator.anchor_current(self.context).anchor_ref,
                             resumed_anchor.anchor_ref)
            self.assertEqual(self.sink.chain_head()[0], 4)
            self.assertEqual(self.store.compare_and_set_calls, 2)

    def test_unknown_anchor_write_result_is_safe_to_retry_without_duplicate_anchor(self):
        self.append("TASK-1")
        self.store.raise_after_commit = True
        with self.assertRaises(ConnectionError):
            self.coordinator.anchor_current(self.context)

        committed_anchor = self.store.read_latest_anchor()
        self.assertIsNotNone(committed_anchor)
        self.assertEqual(committed_anchor.sequence, 1)

        # The caller cannot know whether the first write committed; reread resolves it.
        retried_anchor = self.coordinator.anchor_current(self.context)
        self.assertEqual(retried_anchor.anchor_ref, committed_anchor.anchor_ref)
        self.assertEqual(retried_anchor.sequence, 1)
        self.assertEqual(self.store.compare_and_set_calls, 1)
        self.assertEqual(self.sink.chain_head()[0], 1)


    def test_missing_middle_event_is_detected_as_chain_gap_with_unanchored_tail(self):
        self.append("TASK-1")
        self.append("TASK-2")
        self.append("TASK-3")
        anchor = self.coordinator.anchor_current(self.context)
        self.assertEqual(anchor.sequence, 3)
        self.append("TASK-4")

        middle_event_id = self.db.execute(
            "SELECT event_id FROM group_tool_audit_events ORDER BY rowid LIMIT 1 OFFSET 1"
        ).fetchone()[0]
        self.db.execute(
            "DELETE FROM group_tool_audit_events WHERE event_id=?", (middle_event_id,)
        )
        self.db.commit()

        # The surviving later event still references the deleted event's hash.
        # Chain verification must fail rather than compacting the row positions.
        integrity = self.sink.verify_chain()
        self.assertFalse(integrity.valid)
        restored = self.coordinator.verify(self.context)
        self.assertFalse(restored.valid)
        self.assertEqual(restored.reason_code, "AUDIT_CHAIN_INVALID")
        self.assertEqual(self.store.read_latest_anchor().sequence, 3)


    def test_prepared_event_envelope_can_be_witnessed_before_local_append(self):
        event = self.sink.prepare_attempt(
            principal_id="PRINCIPAL-OWNER", employee_id="EMP-OWNER",
            task_id="TASK-PREP", correlation_id="corr:TASK-PREP",
            scope=self.scope, tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:TASK-PREP", payload_digest="d" * 64,
            outcome="completed", approval_ref=None,
        )
        self.assertIsInstance(event, PreparedGroupToolAuditEvent)
        self.assertEqual(event.sequence, 1)
        self.assertEqual(event.previous_hash, "")
        self.assertEqual(self.sink.chain_head(), (0, ""))
        envelope = event.canonical_envelope()
        self.assertEqual(envelope["event_hash"], event.event_hash)
        self.assertEqual(envelope["stream_id"], "group-tool-audit/global-v1")
        self.assertNotIn("raw_payload", envelope)
        self.sink.append_prepared(event)
        self.assertEqual(self.sink.chain_head(), (1, event.event_hash))
        self.assertTrue(self.sink.verify_chain().valid)

    def test_prepared_event_rejects_hash_tampering(self):
        from dataclasses import replace
        event = self.sink.prepare_attempt(
            principal_id="PRINCIPAL-OWNER", employee_id="EMP-OWNER",
            task_id="TASK-PREP", correlation_id="corr:TASK-PREP",
            scope=self.scope, tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:TASK-PREP", payload_digest="d" * 64,
            outcome="completed", approval_ref=None,
        )
        with self.assertRaises(ValueError):
            replace(event, event_hash="0" * 64)

    def test_stale_prepared_event_cannot_append_after_stream_advances(self):
        stale = self.sink.prepare_attempt(
            principal_id="PRINCIPAL-OWNER", employee_id="EMP-OWNER",
            task_id="TASK-STALE", correlation_id="corr:TASK-STALE",
            scope=self.scope, tool_ref="ops.service_catalog.read@1.0.0",
            idempotency_key="idem:TASK-STALE", payload_digest="d" * 64,
            outcome="completed", approval_ref=None,
        )
        self.append("TASK-WINNER")
        with self.assertRaises(AuditIntegrityError):
            self.sink.append_prepared(stale)
        self.assertEqual(self.sink.chain_head()[0], 1)
        self.assertTrue(self.sink.verify_chain().valid)

if __name__ == "__main__":
    unittest.main()
