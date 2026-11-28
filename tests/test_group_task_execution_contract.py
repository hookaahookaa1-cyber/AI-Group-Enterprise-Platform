import unittest
from dataclasses import FrozenInstanceError

from group_foundation.models import AssignmentStatus, Scope
from group_operating_systems.tasks.contracts import TaskExecutionEnvelope


def envelope(**overrides):
    values = {
        "task_id": "TASK-001",
        "task_type": "market_research",
        "task_type_version": "1.0.0",
        "scope": Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001"),
        "requester_ref": "principal:owner",
        "accountable_owner_ref": "EMP-002",
        "objective": "Produce an evidence-backed market overview",
        "priority": "normal",
        "input_contract_ref": "MarketResearch.Input@1.0.0",
        "inputs": {"market": "Egypt", "filters": ["industrial", "B2B"]},
        "required_competencies": ("market_analysis", "source_verification"),
        "required_capabilities": ("market_research", "source_verification"),
        "required_permission_refs": ("research.read",),
        "allowed_tool_refs": ("research.search@1.0.0", "knowledge.read@2.0.0"),
        "workflow_ref": "market-research-playbook@1.0.0",
        "output_contract_ref": "MarketResearch.Output@1.0.0",
        "acceptance_criteria": ("Cite primary sources", "Separate facts from estimates"),
        "idempotency_key": "idem:TASK-001",
        "correlation_id": "corr:TASK-001",
        "created_at": "2026-11-28T10:00:00+02:00",
        "updated_at": "2026-11-28T10:00:00+02:00",
    }
    values.update(overrides)
    return TaskExecutionEnvelope(**values)


class TaskExecutionEnvelopeTests(unittest.TestCase):
    def test_valid_envelope_preserves_versioned_contracts_and_scope(self):
        task = envelope()
        self.assertEqual(task.task_type_version, "1.0.0")
        self.assertEqual(task.scope.business_id, "BUS-001")
        self.assertEqual(task.allowed_tool_refs[1], "knowledge.read@2.0.0")

    def test_input_data_is_copied_and_deeply_immutable(self):
        source = {"nested": {"items": [1, 2]}}
        task = envelope(inputs=source)
        source["nested"]["items"].append(3)
        self.assertEqual(task.inputs["nested"]["items"], (1, 2))
        with self.assertRaises(TypeError):
            task.inputs["new"] = "value"
        with self.assertRaises(TypeError):
            task.inputs["nested"]["new"] = "value"

    def test_output_data_is_immutable(self):
        task = envelope(output={"result": {"score": 0.9}})
        with self.assertRaises(TypeError):
            task.output["result"]["score"] = 1.0

    def test_task_and_contract_refs_require_exact_versions(self):
        for field in ("input_contract_ref", "workflow_ref", "output_contract_ref"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "exact id@version"):
                envelope(**{field: "latest"})
        with self.assertRaisesRegex(ValueError, "semantic version"):
            envelope(task_type_version="latest")
        with self.assertRaisesRegex(ValueError, "exact id@version"):
            envelope(allowed_tool_refs=("research.search",))

    def test_required_lists_cannot_be_empty_or_duplicated(self):
        for field in ("required_capabilities", "required_permission_refs", "acceptance_criteria"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                envelope(**{field: ()})
        with self.assertRaisesRegex(ValueError, "duplicates"):
            envelope(required_capabilities=("research", "research"))

    def test_untrusted_input_must_be_json_compatible(self):
        with self.assertRaisesRegex(TypeError, "JSON-compatible"):
            envelope(inputs={"object": object()})
        with self.assertRaisesRegex(ValueError, "non-finite"):
            envelope(inputs={"score": float("nan")})

    def test_pending_approval_requires_policy_reference(self):
        with self.assertRaisesRegex(ValueError, "approval policy"):
            envelope(status=AssignmentStatus.PENDING_APPROVAL)
        task = envelope(status=AssignmentStatus.PENDING_APPROVAL, approval_policy_ref="OWNER-APPROVAL")
        self.assertEqual(task.status, AssignmentStatus.PENDING_APPROVAL)

    def test_attempt_must_be_positive_integer(self):
        for value in (0, -1, True, 1.5):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "positive integer"):
                envelope(attempt=value)

    def test_optional_references_must_not_be_blank(self):
        with self.assertRaisesRegex(ValueError, "assignee_ref"):
            envelope(assignee_ref=" ")

    def test_envelope_is_immutable(self):
        task = envelope()
        with self.assertRaises(FrozenInstanceError):
            task.priority = "urgent"


if __name__ == "__main__":
    unittest.main()
