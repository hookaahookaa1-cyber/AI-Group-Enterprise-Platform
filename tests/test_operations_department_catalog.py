import unittest
from dataclasses import replace

from group_operating_systems.catalog.catalog import CatalogReferenceError, DepartmentCapabilityCatalog
from group_operating_systems.catalog.models import CatalogStatus, ToolEffect
from group_operating_systems.catalog.seeds.operations import (
    DEPARTMENT_ID,
    EVALUATIONS,
    OPERATIONS_ROLE_IDS,
    PROMPTS,
    SERVICES,
    TASKS,
    TOOLS,
    build_operations_catalog,
)


class OperationsDepartmentCatalogTests(unittest.TestCase):
    def test_operations_catalog_cross_validates_all_draft_packages(self):
        catalog = build_operations_catalog()
        self.assertEqual(len(SERVICES), 4)
        self.assertEqual(len(TASKS), 4)
        self.assertEqual(len(PROMPTS), 4)
        self.assertEqual(len(EVALUATIONS), 4)
        self.assertEqual(len(TOOLS), 18)
        self.assertEqual(catalog.get_task("OPS-TASK-001", "1.0.0").department_id, DEPARTMENT_ID)
        self.assertEqual(catalog.get_task("OPS-TASK-004", "1.0.0").task_type, "sla_monitoring_and_escalation")

    def test_every_seed_entry_is_draft_and_not_live_executable(self):
        catalog = build_operations_catalog()
        self.assertTrue(all(item.status == CatalogStatus.DRAFT for item in catalog.services.values()))
        self.assertTrue(all(item.status == CatalogStatus.DRAFT for item in catalog.tasks.values()))
        self.assertTrue(all(item.status == CatalogStatus.DRAFT for item in catalog.prompts.values()))
        self.assertTrue(all(item.status == CatalogStatus.DRAFT for item in catalog.tools.values()))
        self.assertTrue(all(item.status == CatalogStatus.DRAFT for item in catalog.evaluations.values()))
        self.assertTrue(all(item.effect != ToolEffect.EXTERNAL_SIDE_EFFECT for item in TOOLS))

    def test_task_requirements_have_complete_competency_thresholds_and_effort(self):
        for task in TASKS:
            self.assertEqual(set(task.required_competencies), set(task.required_competency_levels))
            self.assertGreater(task.estimated_effort_hours, 0)
            self.assertTrue(task.required_capabilities)
            self.assertTrue(task.required_permission_refs)
            self.assertTrue(task.allowed_tool_refs)
            self.assertTrue(set(task.allowed_role_ids).issuperset({OPERATIONS_ROLE_IDS[0]}))

    def test_prompt_allowlists_are_exact_task_ceilings(self):
        for task in TASKS:
            prompt = next(item for item in PROMPTS if item.prompt_package_id == task.prompt_package_id)
            self.assertEqual(prompt.tool_allowlist, task.allowed_tool_refs)
            self.assertEqual(prompt.permission_refs, task.required_permission_refs)
            self.assertIn(prompt.role_id, task.allowed_role_ids)

    def test_all_tool_references_are_exact_versioned_manifests(self):
        catalog = build_operations_catalog()
        for task in TASKS:
            for tool_ref in task.allowed_tool_refs:
                tool_id, version = tool_ref.rsplit("@", 1)
                self.assertEqual(catalog.get_tool(tool_id, version).status, CatalogStatus.DRAFT)

    def test_approved_task_cannot_use_draft_dependencies(self):
        catalog = build_operations_catalog()
        original = TASKS[0]
        approved = replace(original, status=CatalogStatus.APPROVED)
        with self.assertRaisesRegex(CatalogReferenceError, "approved service"):
            DepartmentCapabilityCatalog(
                services=SERVICES,
                tasks=(approved,),
                prompts=PROMPTS,
                tools=TOOLS,
                evaluations=EVALUATIONS,
            )

    def test_every_operations_task_can_submit_evidence_backed_output(self):
        output_tool = "ops.task.submit_output@1.0.0"
        for task in TASKS:
            self.assertIn("task.output.submit", task.required_capabilities)
            self.assertIn("group.task.output.submit", task.required_permission_refs)
            self.assertIn(output_tool, task.allowed_tool_refs)
            self.assertEqual(task.reviewer_ref, task.owner_ref)

    def test_all_execution_contract_references_are_explicitly_versioned(self):
        for service in SERVICES:
            for ref in (*service.input_contract_refs, *service.output_contract_refs):
                self.assertIn("@", ref)
        for task in TASKS:
            for ref in (task.input_contract_ref, task.output_contract_ref, task.workflow_ref):
                self.assertIn("@", ref)
        for tool in TOOLS:
            self.assertIn("@", tool.input_contract_ref)
            self.assertIn("@", tool.output_contract_ref)

    def test_operations_roles_are_proposals_not_implicit_foundation_grants(self):
        self.assertIn("group.agent.operations", OPERATIONS_ROLE_IDS)
        self.assertIn("group.human.operations_manager", OPERATIONS_ROLE_IDS)
        self.assertTrue(all(task.status == CatalogStatus.DRAFT for task in TASKS))


if __name__ == "__main__":
    unittest.main()
