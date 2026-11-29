"""Acceptance tests for non-authorizing venture task catalog readiness."""
import unittest
from dataclasses import replace

from group_foundation.models import Scope
from group_operating_systems.catalog import (
    CatalogStatus,
    DepartmentCapabilityCatalog,
)
from group_operating_systems.catalog.seeds.operations import build_operations_catalog
from group_operating_systems.strategy.venture_evaluation import (
    VentureProfile,
    build_venture_evaluation_plan,
)
from group_operating_systems.strategy.venture_intake import (
    VentureIntakeBrief,
    VentureIntakeStatus,
)
from group_operating_systems.strategy.venture_task_draft_preview import (
    build_venture_task_draft_preview,
)
from group_operating_systems.strategy.venture_task_catalog_readiness import (
    VentureTaskCatalogReadinessStatus,
    assess_venture_task_catalog_readiness,
)


class VentureTaskCatalogReadinessTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-HOLDING")
        brief = VentureIntakeBrief(
            brief_id="VBI-CATALOG-READINESS",
            scope=self.scope,
            title="Catalog readiness venture",
            initial_description="Synthetic catalog readiness test",
            created_by="EMP-STRATEGY",
            created_at="2026-11-29T09:00:00Z",
            updated_by="EMP-STRATEGY",
            updated_at="2026-11-29T09:00:00Z",
            problem_hypothesis="Problem",
            target_customer_hypothesis="Customer",
            proposed_solution_hypothesis="Solution",
            geography_hypothesis="Geography",
            revenue_hypothesis="Revenue",
            status=VentureIntakeStatus.READY_FOR_DISCOVERY,
        )
        plan = build_venture_evaluation_plan(
            brief,
            VentureProfile("digital marketplace", ("marketplace", "ai")),
            plan_id="VEP-CATALOG-READINESS",
        )
        self.preview = build_venture_task_draft_preview(plan)

    def test_missing_department_catalog_is_reported_without_inference(self):
        report = assess_venture_task_catalog_readiness(self.preview, {})
        self.assertEqual(len(report.items), len(self.preview.proposals))
        self.assertTrue(all(
            item.status == VentureTaskCatalogReadinessStatus.CATALOG_NOT_SUPPLIED
            for item in report.items
        ))

    def test_d01_draft_catalog_is_not_mistaken_for_an_approved_package(self):
        report = assess_venture_task_catalog_readiness(
            self.preview, {"D01": build_operations_catalog()},
        )
        operations_item = next(item for item in report.items if item.department_id == "D01")
        self.assertEqual(
            operations_item.status,
            VentureTaskCatalogReadinessStatus.NO_APPROVED_TASK_PACKAGE,
        )
        self.assertEqual(len(operations_item.department_task_definition_refs), 4)
        self.assertEqual(operations_item.approved_task_package_refs, ())

    def test_catalog_without_department_task_definitions_is_reported(self):
        empty_catalog = DepartmentCapabilityCatalog(
            services=(), tasks=(), prompts=(), tools=(), evaluations=(),
        )
        report = assess_venture_task_catalog_readiness(
            self.preview, {"D01": empty_catalog},
        )
        operations_item = next(item for item in report.items if item.department_id == "D01")
        self.assertEqual(
            operations_item.status,
            VentureTaskCatalogReadinessStatus.TASK_DEFINITIONS_MISSING,
        )

    def test_approved_catalog_package_still_requires_explicit_work_package_binding(self):
        draft = build_operations_catalog()
        approved_catalog = DepartmentCapabilityCatalog(
            services=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.services.values()),
            tasks=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.tasks.values()),
            prompts=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.prompts.values()),
            tools=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.tools.values()),
            evaluations=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.evaluations.values()),
        )
        report = assess_venture_task_catalog_readiness(
            self.preview, {"D01": approved_catalog},
        )
        operations_item = next(item for item in report.items if item.department_id == "D01")
        self.assertEqual(
            operations_item.status,
            VentureTaskCatalogReadinessStatus.EXPLICIT_BINDING_REQUIRED,
        )
        self.assertEqual(len(operations_item.approved_task_package_refs), 4)
        self.assertFalse(report.task_creation_authorized)
        self.assertFalse(report.assignment_authorized)
        self.assertFalse(report.dispatch_authorized)

    def test_rejects_invalid_catalog_mapping_and_tampered_authority_flags(self):
        with self.assertRaises(ValueError):
            assess_venture_task_catalog_readiness(self.preview, {"D01": object()})
        report = assess_venture_task_catalog_readiness(self.preview, {})
        with self.assertRaises(ValueError):
            replace(report, task_creation_authorized=True)
        with self.assertRaises(ValueError):
            replace(report.items[0], approved_task_package_refs=("UNKNOWN@1.0.0",))


if __name__ == "__main__":
    unittest.main()
