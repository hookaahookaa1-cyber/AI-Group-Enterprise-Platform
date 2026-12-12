"""Fixture tests for the W1 D05 AST producer census utility."""
import tempfile
import unittest
from pathlib import Path

from scripts.w1_audit_producer_census import build_census


class W1AuditProducerCensusTests(unittest.TestCase):
    def test_counts_foundation_alias_and_qualified_constructors_separately(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.py").write_text(
                """
from group_foundation.models import AuditEvent as FoundationEvent
from group_operating_systems.tools.audit import PreparedGroupToolAuditEvent
from group_foundation.secrets import SecretAccessAuditEvent
from typing import Protocol
import group_foundation.models as foundation_models

class TaskOutputAuditSink(Protocol):
    def append(self, event):
        ...

class AuditReconciliationReport:
    pass

class Service:
    def _audit(self, actor):
        return FoundationEvent(
            event_id="evt-1", actor=actor, action="request.read",
            resource_type="request", resource_id="REQ-1",
            scope_ref="BUS-1", outcome="ALLOWED",
        )

    def run(self):
        self._audit("employee:1")
        PreparedGroupToolAuditEvent(event_id="tool-1")
        SecretAccessAuditEvent(secret_ref="secret:1")

class Unrelated:
    def run(self, service):
        service._audit("employee:2")

def second():
    return foundation_models.AuditEvent(event_id="evt-2")
""",
                encoding="utf-8",
            )
            report = build_census(root)
            self.assertEqual(report["files_scanned"], 1)
            self.assertEqual(report["foundation_constructor_count"], 2)
            self.assertEqual(report["non_foundation_audit_event_constructor_count"], 2)
            self.assertEqual(report["constructor_callable_count"], 2)
            self.assertEqual(report["constructor_callable_caller_candidate_count"], 1)
            self.assertEqual(report["audit_like_port_declaration_count"], 1)
            self.assertNotIn(
                "AuditReconciliationReport",
                {item["class_name"] for item in report["audit_like_port_declarations"]},
            )
            self.assertEqual(report["parse_error_count"], 0)
            self.assertEqual(
                report["foundation_constructors"][0]["keyword_expressions"]["action"],
                '"request.read"',
            )

    def test_local_foundation_auditevent_definition_is_counted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "group_foundation"
            root.mkdir()
            (root / "events.py").write_text(
                """
class AuditEvent:
    pass

def emit():
    return AuditEvent(event_id="local-1")
""",
                encoding="utf-8",
            )
            report = build_census(root)
            self.assertEqual(report["foundation_constructor_count"], 1)
            self.assertEqual(report["foundation_constructors"][0]["constructor"], "AuditEvent")

    def test_parse_errors_are_reported_and_never_silently_omitted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "broken.py").write_text("def broken(:\n    pass\n", encoding="utf-8")
            report = build_census(root)
            self.assertEqual(report["parse_error_count"], 1)
            self.assertEqual(report["parse_errors"][0]["path"], "broken.py")

    def test_results_are_deterministic(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "z.py").write_text("value = 1\n", encoding="utf-8")
            (root / "a.py").write_text("value = 2\n", encoding="utf-8")
            self.assertEqual(build_census(root), build_census(root))


if __name__ == "__main__":
    unittest.main()
