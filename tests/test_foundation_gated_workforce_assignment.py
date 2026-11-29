"""Acceptance tests for Foundation-gated human and AI-agent assignment."""
import unittest
from types import SimpleNamespace

from group_foundation.models import Scope
from group_operating_systems.workforce.assignment import (
    FoundationGatedWorkforceAssigneeVerifier,
    WorkforceAssigneeRoutingError,
)


class Foundation:
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.calls = []

    def has_active_assignment(self, employee_id, *, scope, allowed_role_ids):
        self.calls.append((employee_id, scope, allowed_role_ids))
        return self.allowed


class Capability:
    def __init__(self, fail=False):
        self.fail = fail
        self.calls = []
        self.reservations = set()
        self.releases = []
        self.resolved_override = None

    def resolve_eligible_assignee(self, assignee_ref, *, package, scope, task_id):
        self.calls.append((assignee_ref, scope, task_id))
        if self.fail:
            raise RuntimeError("capacity reservation failed")
        self.reservations.add(task_id)
        if self.resolved_override is not None:
            return self.resolved_override
        return {"human:001": "EMP-001", "agent:001": "EMP-AGENT-001"}.get(assignee_ref, "")

    def release_capacity(self, task_id):
        self.releases.append(task_id)
        self.reservations.discard(task_id)


class FoundationGatedAssignmentTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.foundation = Foundation()
        self.capability = Capability()
        self.package = SimpleNamespace(task=SimpleNamespace(allowed_role_ids=(
            "ROLE-HUMAN-OPS", "ROLE-AGENT-OPS",
        )))
        self.gated = FoundationGatedWorkforceAssigneeVerifier(
            capability_verifier=self.capability,
            foundation_verifier=self.foundation,
            employee_id_resolver=lambda ref: {
                "human:001": "EMP-001", "agent:001": "EMP-AGENT-001",
            }.get(ref, ""),
            allowed_role_ids_resolver=lambda ref, package: (
                "ROLE-HUMAN-OPS" if ref.startswith("human:")
                else "ROLE-AGENT-OPS" if ref.startswith("agent:") else ()
            ,),
        )

    def test_human_and_ai_agent_use_foundation_gate_before_capability_reservation(self):
        self.assertEqual(self.gated.resolve_eligible_assignee(
            "human:001", package=self.package, scope=self.scope, task_id="TASK-H",
        ), "EMP-001")
        self.assertEqual(self.gated.resolve_eligible_assignee(
            "agent:001", package=self.package, scope=self.scope, task_id="TASK-A",
        ), "EMP-AGENT-001")
        self.assertEqual([call[0] for call in self.foundation.calls],
                         ["EMP-001", "EMP-AGENT-001"])
        self.assertEqual({call[0] for call in self.capability.calls},
                         {"human:001", "agent:001"})
        self.assertEqual(self.capability.reservations, {"TASK-H", "TASK-A"})

    def test_inactive_or_wrong_scope_foundation_assignment_never_reserves_capacity(self):
        self.foundation.allowed = False
        with self.assertRaises(WorkforceAssigneeRoutingError):
            self.gated.resolve_eligible_assignee(
                "human:001", package=self.package, scope=self.scope, task_id="TASK-DENIED",
            )
        self.assertEqual(self.capability.calls, [])
        self.assertEqual(self.capability.reservations, set())

    def test_missing_identity_or_role_mapping_fails_closed(self):
        with self.assertRaises(WorkforceAssigneeRoutingError):
            self.gated.resolve_eligible_assignee(
                "unknown", package=self.package, scope=self.scope, task_id="TASK-UNKNOWN",
            )
        self.assertEqual(self.capability.calls, [])


    def test_resolver_cannot_widen_task_package_role_allowlist(self):
        self.gated.allowed_role_ids_resolver = lambda ref, package: ("ROLE-GROUP-ADMIN",)
        with self.assertRaisesRegex(
            WorkforceAssigneeRoutingError, "exceed or do not match",
        ):
            self.gated.resolve_eligible_assignee(
                "agent:001", package=self.package, scope=self.scope, task_id="TASK-ROLE-ESCALATION",
            )
        self.assertEqual(self.foundation.calls, [])
        self.assertEqual(self.capability.calls, [])
        self.assertEqual(self.capability.reservations, set())

    def test_task_without_approved_role_allowlist_fails_closed(self):
        package = SimpleNamespace(task=SimpleNamespace(allowed_role_ids=()))
        with self.assertRaisesRegex(WorkforceAssigneeRoutingError, "exceed or do not match"):
            self.gated.resolve_eligible_assignee(
                "agent:001", package=package, scope=self.scope, task_id="TASK-NO-ROLE",
            )
        self.assertEqual(self.foundation.calls, [])
        self.assertEqual(self.capability.calls, [])

    def test_capability_source_cannot_substitute_a_different_employee(self):
        self.capability.resolved_override = "EMP-UNRELATED"
        with self.assertRaisesRegex(WorkforceAssigneeRoutingError, "different from the Foundation identity"):
            self.gated.resolve_eligible_assignee(
                "human:001", package=self.package, scope=self.scope, task_id="TASK-SUBSTITUTION",
            )
        self.assertEqual(self.capability.reservations, set())
        self.assertEqual(self.capability.releases, ["TASK-SUBSTITUTION"])

    def test_capacity_failure_is_retryable_without_phantom_reservation(self):
        self.capability.fail = True
        with self.assertRaisesRegex(RuntimeError, "capacity reservation failed"):
            self.gated.resolve_eligible_assignee(
                "agent:001", package=self.package, scope=self.scope, task_id="TASK-RETRY",
            )
        self.assertEqual(self.capability.reservations, set())
        self.capability.fail = False
        self.assertEqual(self.gated.resolve_eligible_assignee(
            "agent:001", package=self.package, scope=self.scope, task_id="TASK-RETRY",
        ), "EMP-AGENT-001")
        self.assertEqual(self.capability.reservations, {"TASK-RETRY"})
        self.gated.release_capacity("TASK-RETRY")
        self.assertEqual(self.capability.reservations, set())
        self.assertEqual(self.capability.releases, ["TASK-RETRY"])


if __name__ == "__main__":
    unittest.main()
