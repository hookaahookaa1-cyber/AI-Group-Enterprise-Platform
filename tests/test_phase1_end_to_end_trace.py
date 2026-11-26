from permission_fixtures import seed_permission_catalogue
import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.governance import DecisionStatus, PolicyStatus
from group_foundation.models import AssignmentStatus, Scope
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class PhaseOneEndToEndTraceTests(unittest.TestCase):
    def test_one_operation_traces_registry_access_decision_and_policy_after_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "phase1-end-to-end.sqlite3"
            repository = SQLiteRegistryRepository(database)
            app = FoundationApplication(repository)
            seed_permission_catalogue(app)

            with app.correlation("phase1-operation-001"):
                app.create_group("G-E2E", "End-to-end Group")
                app.create_company("C-E2E", "G-E2E", "End-to-end Company")
                app.create_business("B-E2E", "G-E2E", "C-E2E", "End-to-end Business")
                app.create_employee("EMP-001", "Employee One")
                app.create_role("ROLE-001", "Test Role")
                app.create_assignment("ASN-001", "EMP-001", "ROLE-001", Scope("G-E2E"), AssignmentStatus.ASSIGNED)
                app.grant_role_permission(
                    mapping_id="RPM-E2E-READ", role_id="ROLE-001",
                    permission="business:read", scope=Scope("G-E2E"), approved_by="OWNER",
                )

                app.grant_business_access(
                    grant_id="GR-E2E", subject_id="EMP-001",
                    permission="business:read", business_id="B-E2E",
                    approved_by="OWNER",
                )
                app.check_business_access(
                    actor_id="EMP-001", permission="business:read",
                    business_id="B-E2E",
                )

                decision = app.create_decision(
                    decision_id="DEC-E2E", decision_type="operating",
                    scope_key="business:B-E2E", requester_id="EMP-002",
                    preparer_id="EMP-003", content="Adopt the controlled process",
                    rationale="End-to-end acceptance evidence",
                    evidence_refs=("acceptance://e2e",),
                    linked_requirement_ids=("TR-E2E",),
                )
                self.assertEqual(DecisionStatus.DRAFT, decision.status)
                app.transition_decision(
                    "DEC-E2E", target="submitted", actor_id="EMP-003"
                )
                app.transition_decision(
                    "DEC-E2E", target="under_review", actor_id="EMP-004"
                )
                approved = app.transition_decision(
                    "DEC-E2E", target="approved", actor_id="OWNER",
                    rationale="Owner accepted the test decision",
                )
                self.assertEqual(DecisionStatus.APPROVED, approved.status)

                app.create_policy(
                    policy_id="POL-E2E", title="End-to-end Policy",
                    scope_key="business:B-E2E", owner_id="EMP-005",
                    statement="Apply controlled access",
                    rationale="End-to-end acceptance evidence",
                )
                active = app.transition_policy(
                    "POL-E2E", target="active", actor_id="OWNER"
                )
                self.assertEqual(PolicyStatus.ACTIVE, active.status)

            events = app.audit_history(correlation_id="phase1-operation-001")
            actions = {event.action for event in events}
            self.assertTrue(any(action.startswith("registry.create.") for action in actions))
            self.assertIn("access.grant", actions)
            self.assertTrue(any(event.action == "business:read" and event.outcome == "allowed" for event in events))
            self.assertTrue(any(action.startswith("decision.") for action in actions))
            self.assertTrue(any(action.startswith("policy.") for action in actions))
            self.assertTrue(all(
                event.correlation_id == "phase1-operation-001"
                for event in events
            ))
            self.assertTrue(all(event.occurred_at for event in events))

            repository.close()
            reopened = SQLiteRegistryRepository(database)
            try:
                reopened_app = FoundationApplication(reopened)
                persisted = reopened_app.audit_history(
                    correlation_id="phase1-operation-001"
                )
                persisted_actions = {event.action for event in persisted}
                self.assertEqual(
                    [event.event_id for event in events],
                    [event.event_id for event in persisted],
                )
                self.assertIn("access.grant", persisted_actions)
                self.assertTrue(any(event.action == "business:read" and event.outcome == "allowed" for event in persisted))
                self.assertTrue(any(a.startswith("decision.") for a in persisted_actions))
                self.assertTrue(any(a.startswith("policy.") for a in persisted_actions))
                self.assertEqual("approved", reopened.decisions["DEC-E2E"].status.value)
                self.assertEqual("active", reopened.policies["POL-E2E"].status.value)
            finally:
                reopened.close()

    def test_operation_trace_does_not_include_another_operation(self):
        with tempfile.TemporaryDirectory() as directory:
            repository = SQLiteRegistryRepository(
                Path(directory) / "isolated-traces.sqlite3"
            )
            app = FoundationApplication(repository)
            with app.correlation("operation-A"):
                app.create_group("G-A", "Group A")
            with app.correlation("operation-B"):
                app.create_group("G-B", "Group B")

            events = app.audit_history(correlation_id="operation-A")
            self.assertEqual(["G-A"], [event.resource_id for event in events])
            self.assertEqual({"operation-A"}, {
                event.correlation_id for event in events
            })
            repository.close()


if __name__ == "__main__":
    unittest.main()
