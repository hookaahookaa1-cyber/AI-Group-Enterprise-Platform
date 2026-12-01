"""Tests for company workflow specifications and approval/evidence gates."""
import sqlite3
import unittest
from dataclasses import replace

from group_foundation.models import Scope
from group_operating_systems.strategy.company_operating_plan import CompanyOperatingPlan, CompanyReadiness
from group_operating_systems.strategy.company_role_packages import (
    RolePackageSpec, CompanyRolePackageSet,
)
from group_operating_systems.strategy.company_workflow_specs import (
    CompanyWorkflowStep, CompanyWorkflowSpec, CompanyWorkflowSpecError,
    CompanyWorkflowSpecConflict, WorkflowApprovalGate,
    SQLiteCompanyWorkflowSpecRepository, build_company_workflow_spec_set,
)


def plan():
    return CompanyOperatingPlan(
        plan_id="COP-1", blueprint_id="CBP-1", blueprint_version=1,
        provisioning_id="PRV-1", group_id="G-1", company_id="CO-1",
        business_id="BUS-1", business_name="Service Business",
        scope_mode="proposed_platform_company", functions=("Operations", "Finance"),
        workforce_role_packages=("Business Lead", "Operations Specialist"),
        workflows=("Qualify", "Deliver"), systems=("CRM", "Task manager"),
        interfaces=("Internal workspace",), data_domains=("Customer", "Operations"),
        integration_requirements=("Approved API adapter",), risk_controls=("Least privilege",),
        central_shared_service_dependencies=("D01 operations",), readiness=CompanyReadiness(),
        evidence_refs=("EV-1",), assumptions=("Demand unverified",),
        unknowns=("Unit economics unknown",), created_by="EMP-D07", created_at="now",
    )


def role_set():
    return CompanyRolePackageSet(
        package_set_id="CRP-1", operating_plan_id="COP-1", blueprint_id="CBP-1",
        blueprint_version=1, group_id="G-1", company_id="CO-1", business_id="BUS-1",
        scope=Scope("G-1", "CO-1", "BUS-1"),
        packages=(
            RolePackageSpec("Business Lead", "Operations", "Coordinate delivery",
                            ("business.read",), ("business_operations",), required_competency_levels=(("business_operations", "intermediate"),), estimated_effort_hours=20.0, required_concurrent_task_slots=1),
            RolePackageSpec("Operations Specialist", "Operations", "Execute service",
                            ("workflow.execute",), ("service_delivery",), required_competency_levels=(("service_delivery", "basic"),), estimated_effort_hours=30.0, required_concurrent_task_slots=2),
        ), created_by="EMP-D07", created_at="now",
    )


def workflows():
    return (
        CompanyWorkflowSpec("Qualify", (
            CompanyWorkflowStep("Q1", "Capture request", "Business Lead",
                                ("customer request",), ("qualified request",),
                                ("request record",)),
            CompanyWorkflowStep("Q2", "Review qualification", "Business Lead",
                                ("qualified request",), ("qualification decision",),
                                ("review evidence",), ("Q1",),
                                WorkflowApprovalGate.DIRECTOR_REVIEW),
        )),
        CompanyWorkflowSpec("Deliver", (
            CompanyWorkflowStep("D1", "Plan delivery", "Operations Specialist",
                                ("approved request",), ("delivery plan",),
                                ("delivery plan evidence",)),
        )),
    )


class CompanyWorkflowSpecTests(unittest.TestCase):
    def test_builds_exactly_scoped_draft_workflows_and_preserves_gates(self):
        record = build_company_workflow_spec_set(
            plan(), role_set(), workflows(), spec_set_id="CWS-1",
            created_by="EMP-D07", created_at="now",
        )
        self.assertEqual(record.scope, Scope("G-1", "CO-1", "BUS-1"))
        self.assertEqual(record.workflows[0].steps[1].approval_gate, WorkflowApprovalGate.DIRECTOR_REVIEW)
        self.assertFalse(record.activated)
        self.assertFalse(record.external_triggers_enabled)
        self.assertFalse(record.scheduled_execution_enabled)

    def test_requires_exact_workflow_coverage(self):
        with self.assertRaises(CompanyWorkflowSpecError):
            build_company_workflow_spec_set(
                plan(), role_set(), workflows()[:1], spec_set_id="CWS-X",
                created_by="EMP-D07", created_at="now",
            )

    def test_rejects_role_not_in_role_package_set(self):
        bad = (CompanyWorkflowSpec("Qualify", (
            CompanyWorkflowStep("Q1", "Capture", "Unapproved Role", (), ("result",), ("evidence",)),
        )), workflows()[1])
        with self.assertRaises(CompanyWorkflowSpecError):
            build_company_workflow_spec_set(
                plan(), role_set(), bad, spec_set_id="CWS-X",
                created_by="EMP-D07", created_at="now",
            )

    def test_rejects_forward_or_cyclic_dependencies(self):
        with self.assertRaises(ValueError):
            CompanyWorkflowSpec("Bad", (
                CompanyWorkflowStep("A", "A", "Business Lead", (), ("a",), ("e",), ("B",)),
                CompanyWorkflowStep("B", "B", "Business Lead", (), ("b",), ("e",), ("A",)),
            ))

    def test_repository_round_trip_and_append_only_uniqueness(self):
        db = sqlite3.connect(":memory:")
        try:
            repo = SQLiteCompanyWorkflowSpecRepository(db)
            record = build_company_workflow_spec_set(
                plan(), role_set(), workflows(), spec_set_id="CWS-DB",
                created_by="EMP-D07", created_at="now",
            )
            repo.create(record)
            self.assertEqual(repo.get("CWS-DB"), record)
            with self.assertRaises(CompanyWorkflowSpecConflict):
                repo.create(replace(record, spec_set_id="CWS-DUP"))
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
