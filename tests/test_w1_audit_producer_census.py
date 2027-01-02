"""Fixture tests for the W1 D05 AST producer census utility."""
import tempfile
import unittest
from pathlib import Path

from scripts.w1_audit_producer_census import build_census, compare_constructor_candidate_sets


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
            self.assertEqual(report["schema_version"], 6)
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

    def test_require_scope_calls_are_classified_and_capture_arguments(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            foundation = root / "group_foundation"
            foundation.mkdir()
            (foundation / "application.py").write_text(
                """
class FoundationApplication:
    def check(self, actor_id, permission_ref, scope):
        self.access.require_scope(actor_id, permission_ref, scope)
""",
                encoding="utf-8",
            )
            platform = root / "ai_group_platform"
            platform.mkdir()
            (platform / "foundation_context.py").write_text(
                """
class Context:
    def authorize(self, actor_id, permission_ref, scope):
        self.foundation.access.require_scope(actor_id, permission_ref, scope)
""",
                encoding="utf-8",
            )
            tools_dir = root / "group_operating_systems" / "tools"
            tools_dir.mkdir(parents=True)
            (tools_dir / "foundation_context.py").write_text(
                """
class FoundationGroupToolAuthorizer:
    def require_scope(self, actor_id, permission_ref, scope):
        self.foundation.access.require_scope(actor_id, permission_ref, scope)
""",
                encoding="utf-8",
            )
            (tools_dir / "broker.py").write_text(
                """
class GroupToolBroker:
    def invoke(self, actor_id, manifest, task):
        self.authorizer.require_scope(actor_id, manifest.required_permission_ref, task.scope)
""",
                encoding="utf-8",
            )
            (root / "service.py").write_text(
                """
class Service:
    def read(self, actor_id, permission_ref, scope):
        self.authorizer.require_scope(actor_id, permission_ref, scope)
""",
                encoding="utf-8",
            )
            report = build_census(root)
            self.assertEqual(report["require_scope_call_count"], 5)
            self.assertEqual(report["require_scope_caller_file_count"], 5)
            self.assertEqual(
                report["require_scope_classification_counts"],
                {
                    "direct_foundation_access": 3,
                    "group_tool_broker_adapter": 1,
                    "injected_authorizer_port": 1,
                },
            )
            broker_call = next(
                item for item in report["require_scope_calls"]
                if item["classification"] == "group_tool_broker_adapter"
            )
            self.assertEqual(
                broker_call["positional_arguments"][1],
                "manifest.required_permission_ref",
            )
            self.assertEqual(broker_call["positional_arguments"][2], "task.scope")


    def test_authorizer_service_constructor_candidates_separate_source_and_tests(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "src"
            root.mkdir()
            (root / "service.py").write_text(
                """
class ScopedService:
    def authorize(self, actor_id, permission, scope):
        self.authorizer.require_scope(actor_id, permission, scope)

def build_service():
    return ScopedService(authorizer=object())
""",
                encoding="utf-8",
            )
            tests = Path(directory) / "tests"
            tests.mkdir()
            (tests / "test_service.py").write_text(
                """
from service import ScopedService, build_service

def test_service():
    ScopedService(authorizer=object())
    return build_service()
""",
                encoding="utf-8",
            )
            report = build_census(root, reference_roots=[tests])
            self.assertEqual(report["require_scope_target_class_count"], 1)
            self.assertEqual(report["require_scope_constructor_call_candidate_count"], 2)
            self.assertEqual(
                report["require_scope_classes_with_source_constructor_candidates"],
                ["ScopedService"],
            )
            self.assertEqual(
                report["require_scope_classes_with_reference_constructor_candidates"],
                ["ScopedService"],
            )
            self.assertEqual(report["reference_files_scanned"], 1)
            self.assertEqual(report["reference_parse_error_count"], 0)
            roots = {item["caller_root"] for item in report["require_scope_constructor_call_candidates"]}
            self.assertEqual(roots, {"source", "tests"})
            self.assertEqual(report["require_scope_source_factory_names"], ["build_service"])
            self.assertEqual(report["require_scope_factory_call_candidate_count"], 1)
            self.assertEqual(report["require_scope_source_factories_with_source_callers"], [])
            self.assertEqual(report["require_scope_source_factories_with_reference_callers"], ["build_service"])
            self.assertEqual(report["require_scope_source_factories_without_source_callers"], ["build_service"])

    def test_authorizer_constructor_and_factory_candidates_resolve_import_aliases(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "src"
            root.mkdir()
            (root / "service.py").write_text(
                """
class ScopedService:
    def authorize(self, actor_id, permission, scope):
        self.authorizer.require_scope(actor_id, permission, scope)

def build_service():
    return ScopedService(authorizer=object())
""",
                encoding="utf-8",
            )
            (root / "composition.py").write_text(
                """
from service import ScopedService as AuthorizedService
from service import build_service as compose_service

def wire():
    AuthorizedService(authorizer=object())
    return compose_service()
""",
                encoding="utf-8",
            )
            tests = Path(directory) / "tests"
            tests.mkdir()
            (tests / "test_service.py").write_text(
                """
from service import ScopedService as TestService
from service import build_service as test_factory

def test_service():
    TestService(authorizer=object())
    return test_factory()
""",
                encoding="utf-8",
            )
            report = build_census(root, reference_roots=[tests])
            self.assertEqual(report["require_scope_constructor_call_candidate_count"], 3)
            self.assertEqual(
                report["require_scope_classes_with_source_constructor_candidates"],
                ["ScopedService"],
            )
            self.assertEqual(
                report["require_scope_classes_with_reference_constructor_candidates"],
                ["ScopedService"],
            )
            self.assertEqual(
                report["require_scope_source_factories_with_source_callers"],
                ["build_service"],
            )
            self.assertEqual(
                report["require_scope_source_factories_with_reference_callers"],
                ["build_service"],
            )
            source_constructor = next(
                item for item in report["require_scope_constructor_call_candidates"]
                if item["caller_path"] == "composition.py"
            )
            self.assertEqual(source_constructor["call"], "AuthorizedService")
            self.assertEqual(source_constructor["target_class"], "ScopedService")
            source_factory = next(
                item for item in report["require_scope_factory_call_candidates"]
                if item["caller_path"] == "composition.py"
            )
            self.assertEqual(source_factory["call"], "compose_service")
            self.assertEqual(source_factory["factory_name"], "build_service")

    def test_repository_require_scope_census_matches_reviewed_source_baseline(self):
        source_root = Path(__file__).resolve().parents[1] / "src"
        report = build_census(source_root, reference_roots=[source_root.parent / "tests"])
        self.assertEqual(report["parse_error_count"], 0)
        self.assertEqual(report["require_scope_call_count"], 45)
        self.assertEqual(report["require_scope_caller_file_count"], 37)
        self.assertEqual(report["require_scope_target_class_count"], 38)
        # Reviewed baseline history (reference-side candidates only):
        # 198 -> 199: the PostgreSQL Foundation workload-auth test expansion
        # introduced one additional constructor candidate; source-side calls/classes
        # and authorization boundaries remained unchanged.
        # 199 -> 200: PR #1801 replaced an object.__new__ D03 fixture with a
        # normally constructed ResearchIntelligenceApplicationService, adding
        # one legitimate test-side constructor candidate.
        # 200 -> 201: PR #1814 replaced a synthetic D03 grant-read lambda with a
        # normally constructed ResearchIntelligenceApplicationService in the
        # PostgreSQL TIA journey, adding one legitimate test-side candidate.
        # 201 -> 203: PR #1907 adds the trusted IncidentApplicationService and
        # InternalNotificationService construction fixtures for the D01 create path.
        # 203 -> 206: PR #1910 adds the trusted TIA reconciliation incident projection
        # tests, including one incident-service and two notification-service fixtures.
        # 206 -> 208: PR #1932 adds the real PostgreSQL worker-loop recovery journey,
        # constructing one additional IncidentApplicationService and one
        # InternalNotificationService in its controlled integration fixture.
        # 208 -> 210: PR #1987 adds two managed PostgreSQL runtime lifecycle tests.
        # Both fixtures exercise the runtime composition factory and contribute
        # two additional reference-side constructor candidates; source-side
        # require_scope calls/classes and authorization boundaries are unchanged.
        # 210 -> 211: the PostgreSQL-backed D03 Research Intelligence acceptance
        # suite adds one ResearchIntelligenceApplicationService fixture in its
        # subclass setup; this is one additional test/reference constructor
        # candidate only. Source-side require_scope calls/classes and
        # authorization boundaries are unchanged.
        # 215 -> 217: PR #2181 adds two source-policy verification cases that
        # construct ResearchIntelligenceApplicationService with the complete
        # permission catalogue. These are test/reference candidates only;
        # source-side require_scope calls/classes and authorization boundaries
        # remain unchanged.
        # 44 -> 45: PR #1998 adds one explicit D03 model-processing transfer
        # permission check through the injected Foundation authorizer port.
        # This is a new source-side authorization call in the existing D03
        # application service; it does not add a new caller file or target class.
        # 211 -> 213: PR #2071 adds a local FoundationApplication test adapter
        # and PR #2072 adds a real FoundationApplication fixture over the
        # PostgreSQL workforce/identity stores. Both are reference-side
        # constructor candidates only; no source-side authorization path changes.
        # 213 -> 214: PR #2235 adds one FoundationApplication fixture exercising
        # the exact Owner-approved search-disclosure workflow. This is a
        # reference-side candidate only; source authorization paths are unchanged.
        # 214 -> 215: PR #2237 adds one TIA Foundation disclosure-preparation
        # fixture using the same FoundationApplication constructor; this is
        # another test/reference candidate only, with no source authorization change.
        # 217 -> 219: PR #2328 adds two FoundationApplication fixtures to the
        # PostgreSQL TIA settlement/reconnect acceptance test. These are
        # reference-side candidates only; no source-side require_scope calls,
        # classes or authorization boundaries change.
        # 219 -> 220: PR #2333 adds a second independent FoundationApplication
        # fixture for concurrent TIA retry execution over a separate PostgreSQL
        # connection. This is a reference-side candidate only; source-side
        # authorization paths remain unchanged.
        # These are test/reference candidates only. No automatic baseline
        # increments are permitted; each future delta must be inspected.
        self.assertEqual(
            report["require_scope_constructor_call_candidate_count"], 220,
            report["require_scope_constructor_call_candidates"],
        )
        self.assertEqual(report["require_scope_classes_with_source_constructor_candidates"], [
            "FoundationAuditAppendWitnessAuthorizer",
            "FoundationGroupToolAuthorizer",
            "GroupToolBroker",
        ])
        self.assertEqual(len(report["require_scope_classes_without_source_constructor_candidates"]), 35)
        self.assertEqual(report["require_scope_source_factory_names"], ["build_foundation_group_tool_broker"])
        self.assertEqual(report["require_scope_source_factories_with_source_callers"], [])
        self.assertEqual(report["require_scope_source_factories_with_reference_callers"], ["build_foundation_group_tool_broker"])
        self.assertEqual(report["require_scope_source_factories_without_source_callers"], ["build_foundation_group_tool_broker"])
        self.assertGreater(report["reference_files_scanned"], 0)
        self.assertEqual(report["reference_parse_error_count"], 0)
        self.assertEqual(
            report["require_scope_classification_counts"],
            {
                "direct_foundation_access": 5,
                "group_tool_broker_adapter": 1,
                "injected_authorizer_port": 39,
            },
        )


    def test_candidate_delta_reports_added_and_removed_candidates_without_line_shift_noise(self):
        stable_base = {
            "target_class": "ScopedService",
            "caller_root": "tests",
            "caller_path": "test_service.py",
            "caller_line": 12,
            "call": "ScopedService",
            "enclosing_class": "ServiceTests",
            "enclosing_callable": "test_existing",
        }
        removed = {
            "target_class": "ScopedService",
            "caller_root": "tests",
            "caller_path": "test_old.py",
            "caller_line": 8,
            "call": "ScopedService",
            "enclosing_class": "",
            "enclosing_callable": "test_removed",
        }
        stable_head = {**stable_base, "caller_line": 47}
        added = {
            "target_class": "ScopedService",
            "caller_root": "tests",
            "caller_path": "test_new.py",
            "caller_line": 5,
            "call": "ScopedService",
            "enclosing_class": "",
            "enclosing_callable": "test_added",
        }

        delta = compare_constructor_candidate_sets(
            {"require_scope_constructor_call_candidates": [stable_base, removed]},
            {"require_scope_constructor_call_candidates": [stable_head, added]},
        )

        self.assertEqual(delta["base_candidate_count"], 2)
        self.assertEqual(delta["head_candidate_count"], 2)
        self.assertEqual(delta["added_count"], 1)
        self.assertEqual(delta["removed_count"], 1)
        self.assertEqual(delta["net_delta"], 0)
        self.assertFalse(delta["line_number_is_identity"])
        self.assertEqual(delta["added"], [added])
        self.assertEqual(delta["removed"], [removed])

    def test_candidate_delta_preserves_duplicate_call_multiplicity(self):
        candidate = {
            "target_class": "ScopedService",
            "caller_root": "tests",
            "caller_path": "test_service.py",
            "caller_line": 12,
            "call": "ScopedService",
            "enclosing_class": "ServiceTests",
            "enclosing_callable": "test_existing",
        }
        delta = compare_constructor_candidate_sets(
            {"require_scope_constructor_call_candidates": [candidate]},
            {"require_scope_constructor_call_candidates": [candidate, {**candidate, "caller_line": 13}]},
        )
        self.assertEqual(delta["added_count"], 1)
        self.assertEqual(delta["removed_count"], 0)
        self.assertEqual(delta["added"][0]["caller_line"], 13)


if __name__ == "__main__":
    unittest.main()
