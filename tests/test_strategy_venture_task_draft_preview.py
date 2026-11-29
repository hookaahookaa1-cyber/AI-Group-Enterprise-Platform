"""Acceptance tests for non-persistent venture task-draft previews."""
import unittest
from dataclasses import replace

from group_foundation.models import Scope
from group_operating_systems.strategy.venture_evaluation import (
    VentureProfile,
    build_venture_evaluation_plan,
)
from group_operating_systems.strategy.venture_intake import (
    VentureIntakeBrief,
    VentureIntakeStatus,
)
from group_operating_systems.strategy.venture_task_draft_preview import (
    VentureTaskDraftPreview,
    VentureTaskDraftPreviewSet,
    build_venture_task_draft_preview,
)


class VentureTaskDraftPreviewTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-HOLDING")
        brief = VentureIntakeBrief(
            brief_id="VBI-PREVIEW", scope=self.scope, title="Preview venture",
            initial_description="Synthetic preview test", created_by="EMP-STRATEGY",
            created_at="2026-11-29T09:00:00Z", updated_by="EMP-STRATEGY",
            updated_at="2026-11-29T09:00:00Z",
            problem_hypothesis="Problem", target_customer_hypothesis="Customer",
            proposed_solution_hypothesis="Solution", geography_hypothesis="Geography",
            revenue_hypothesis="Revenue", status=VentureIntakeStatus.READY_FOR_DISCOVERY,
        )
        self.plan = build_venture_evaluation_plan(
            brief, VentureProfile("digital marketplace", ("marketplace", "ai")),
            plan_id="VEP-PREVIEW",
        )

    def test_builds_one_preview_per_work_package_without_creating_tasks(self):
        preview = build_venture_task_draft_preview(self.plan)
        self.assertEqual(len(preview.proposals), len(self.plan.work_packages))
        self.assertFalse(preview.persisted)
        self.assertFalse(preview.task_creation_authorized)
        self.assertFalse(preview.assignment_authorized)
        self.assertFalse(preview.dispatch_authorized)
        self.assertTrue(all(item.task_id is None for item in preview.proposals))
        self.assertTrue(all(item.assignee_ref is None for item in preview.proposals))
        self.assertTrue(all(item.task_type is None for item in preview.proposals))

    def test_preserves_scope_deliverables_evidence_and_dependencies(self):
        preview = build_venture_task_draft_preview(self.plan)
        proposals = {item.source_work_package_id: item for item in preview.proposals}
        self.assertEqual(proposals["D06-WORK"].scope, self.scope)
        self.assertEqual(
            proposals["D06-WORK"].deliverable_contracts,
            next(item for item in self.plan.work_packages if item.package_id == "D06-WORK").deliverable_contracts,
        )
        self.assertEqual(
            proposals["D06-WORK"].depends_on_proposal_refs,
            ("VEP-PREVIEW:D03-WORK",),
        )
        self.assertIn("D07-INTAKE", {
            ref.split(":", 1)[1] for ref in proposals["D03-WORK"].depends_on_proposal_refs
        })

    def test_all_dependencies_resolve_inside_preview(self):
        preview = build_venture_task_draft_preview(self.plan)
        refs = {item.proposal_ref for item in preview.proposals}
        for proposal in preview.proposals:
            self.assertTrue(set(proposal.depends_on_proposal_refs).issubset(refs))

    def test_rejects_wrong_input_type(self):
        with self.assertRaises(ValueError):
            build_venture_task_draft_preview(object())

    def test_preview_cannot_be_changed_to_authorize_creation_or_dispatch(self):
        preview = build_venture_task_draft_preview(self.plan)
        with self.assertRaises(ValueError):
            replace(preview, task_creation_authorized=True)
        with self.assertRaises(ValueError):
            replace(preview.proposals[0], assignee_ref="EMP-001")

    def test_rejects_duplicate_or_unresolved_dependencies(self):
        preview = build_venture_task_draft_preview(self.plan)
        with self.assertRaises(ValueError):
            replace(preview, proposals=(preview.proposals[0], preview.proposals[0]))
        proposal = replace(
            preview.proposals[0],
            depends_on_proposal_refs=("VEP-PREVIEW:MISSING",),
        )
        with self.assertRaises(ValueError):
            replace(preview, proposals=(proposal, *preview.proposals[1:]))


if __name__ == "__main__":
    unittest.main()
