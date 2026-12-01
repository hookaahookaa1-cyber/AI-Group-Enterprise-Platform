"""Foundation repository integration tests for TIA payload-free audit events."""
import asyncio
import tempfile
import unittest
from pathlib import Path

from group_foundation.models import Scope
from group_foundation.repository import InMemoryRegistryRepository
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from tia.agents.audit_sink import FoundationRegistryToolAuditSink


class FoundationRegistryToolAuditSinkTests(unittest.TestCase):
    def _record(self, sink, *, attempt_id=None):
        asyncio.run(sink.record_attempt(
            actor_id="tia.agent.discovery",
            task_id="TASK-AUDIT-1",
            correlation_id="corr-audit-1",
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA"),
            tool_id="search-provider@1.0",
            idempotency_key="idem-audit-1",
            approval_ref=None,
            payload_digest="sha256:abc123",
            outcome="completed",
            attempt_id=attempt_id,
        ))

    def test_appends_payload_free_event_to_foundation_repository(self):
        repository = InMemoryRegistryRepository()
        self._record(FoundationRegistryToolAuditSink(repository))
        events = repository.list_audit_events(
            correlation_id="corr-audit-1",
            resource_type="tia_tool_invocation",
            resource_id="TASK-AUDIT-1",
        )
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.actor_id, "tia.agent.discovery")
        self.assertEqual(event.action, "tia.tool.invoke")
        self.assertEqual(event.scope_key, "business:BUSINESS-TIA")
        self.assertEqual(event.outcome, "completed")
        self.assertIn("sha256:abc123", event.reason)
        self.assertNotIn("raw-secret-or-payload", event.reason)

    def test_records_policy_bound_attempt_identity_without_payload(self):
        repository = InMemoryRegistryRepository()
        self._record(FoundationRegistryToolAuditSink(repository), attempt_id="attempt-123")
        events = repository.list_audit_events(
            correlation_id="corr-audit-1", resource_type="tia_tool_invocation",
            resource_id="TASK-AUDIT-1",
        )
        self.assertEqual(len(events), 1)
        self.assertIn("attempt_id=attempt-123", events[0].reason)
        self.assertNotIn("raw-secret-or-payload", events[0].reason)

    def test_sqlite_foundation_repository_persists_audit_event_across_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "foundation.sqlite3"
            first = SQLiteRegistryRepository(path)
            self._record(FoundationRegistryToolAuditSink(first))
            first.close()

            reopened = SQLiteRegistryRepository(path)
            try:
                events = reopened.list_audit_events(
                    correlation_id="corr-audit-1",
                    resource_type="tia_tool_invocation",
                    resource_id="TASK-AUDIT-1",
                )
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0].actor_id, "tia.agent.discovery")
                self.assertEqual(events[0].scope_key, "business:BUSINESS-TIA")
                self.assertEqual(events[0].outcome, "completed")
            finally:
                reopened.close()

    def test_requires_a_foundation_scope_and_metadata(self):
        repository = InMemoryRegistryRepository()
        sink = FoundationRegistryToolAuditSink(repository)
        with self.assertRaisesRegex(TypeError, "Foundation Scope"):
            asyncio.run(sink.record_attempt(
                actor_id="tia.agent.discovery", task_id="TASK-AUDIT-2",
                correlation_id="corr-audit-2", scope=None, tool_id="search",
                idempotency_key="idem-2", approval_ref=None,
                payload_digest="digest", outcome="started",
            ))


if __name__ == "__main__":
    unittest.main()
