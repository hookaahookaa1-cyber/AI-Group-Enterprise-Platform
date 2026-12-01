"""Tests for draft, company-scoped workforce role package design."""
import sqlite3
import unittest
from dataclasses import replace

from group_foundation.models import Scope
from group_operating_systems.strategy.company_operating_plan import (
    CompanyOperatingPlan, CompanyReadiness,
)
from group_operating_systems.strategy.company_role_packages import (
    CompanyRolePackageError, CompanyRolePackageConflict, RolePackageSpec, SQLiteCompanyRolePackageRepository,
    build_company_role_package_set,
)


def operating_plan():
    return CompanyOperatingPlan(
        plan_id="COP-1", blueprint_id="CBP-1", blueprint_version=1,
        provisioning_id="PRV-1", group_id="G-1", company_id="CO-1",
        business_id="BUS-1", business_name="Service Business",
        scope_mode="proposed_platform_company",
        functions=("Operations", "Finance"),
        workforce_role_packages=("Business Lead", "Operations Specialist"),
        workflows=("Qualify", "Deliver"), systems=("CRM", "Task manager"),
        interfaces=("Internal workspace",), data_domains=("Customer", "Operations"),
        integration_requirements=("Approved API adapter",), risk_controls=("Least privilege",),
        central_shared_service_dependencies=("D01 operations",), readiness=CompanyReadiness(),
        evidence_refs=("EV-1",), assumptions=("Demand unverified",),
        unknowns=("Unit economics unknown",), created_by="EMP-D07",
        created_at="2026-11-30T11:00:00Z",
    )


def packages():
    return (
        RolePackageSpec("Business Lead", "Operations", "Coordinate business delivery",
                        ("business.read",), ("business_operations",), required_competency_levels=(("business_operations", "intermediate"),), estimated_effort_hours=20.0, required_concurrent_task_slots=1),
        RolePackageSpec("Operations Specialist", "Operations", "Execute approved service workflows",
                        ("workflow.execute",), ("service_delivery",), ("task_manager@1.0",), required_competency_levels=(("service_delivery", "basic"),), estimated_effort_hours=30.0, required_concurrent_task_slots=2),
    )


class CompanyRolePackageTests(unittest.TestCase):
    def test_builds_exact_company_scoped_role_package_set_without_side_effects(self):
        plan = operating_plan()
        record = build_company_role_package_set(
            plan, packages(), package_set_id="CRP-1",
            created_by="EMP-D07", created_at="2026-11-30T12:00:00Z",
        )
        self.assertEqual(record.scope, Scope("G-1", "CO-1", "BUS-1"))
        self.assertEqual(record.operating_plan_id, "COP-1")
        self.assertEqual(record.packages[0].required_competency_levels, (("business_operations", "intermediate"),))
        self.assertEqual(record.packages[0].estimated_effort_hours, 20.0)
        self.assertEqual(record.packages[0].required_concurrent_task_slots, 1)
        self.assertFalse(record.assignments_created)
        self.assertFalse(record.identities_created)
        self.assertFalse(record.permissions_granted)
        self.assertFalse(record.tools_enabled)

    def test_requires_exact_role_coverage(self):
        with self.assertRaises(CompanyRolePackageError):
            build_company_role_package_set(
                operating_plan(), packages()[:1], package_set_id="CRP-X",
                created_by="EMP-D07", created_at="now",
            )

    def test_rejects_function_not_in_company_plan(self):
        invalid = (replace(packages()[0], function="Legal"), packages()[1])
        with self.assertRaises(CompanyRolePackageError):
            build_company_role_package_set(
                operating_plan(), invalid, package_set_id="CRP-X",
                created_by="EMP-D07", created_at="now",
            )

    def test_rejects_company_or_business_scope_mismatch(self):
        with self.assertRaises(ValueError):
            replace(
                build_company_role_package_set(
                    operating_plan(), packages(), package_set_id="CRP-1",
                    created_by="EMP-D07", created_at="now",
                ),
                scope=Scope("G-1", "CO-OTHER", "BUS-1"),
            )

    def test_rejects_duplicate_role_names_and_unversioned_tools(self):
        with self.assertRaises(ValueError):
            RolePackageSpec("Role", "Operations", "Purpose",
                            ("permission",), ("competency",), ("unversioned-tool",), required_competency_levels=(("competency", "basic"),))
        duplicate = (packages()[0], replace(packages()[1], role_title="Business Lead"))
        with self.assertRaises(ValueError):
            build_company_role_package_set(
                operating_plan(), duplicate, package_set_id="CRP-X",
                created_by="EMP-D07", created_at="now",
            )

    def test_rejects_missing_or_unassessed_competency_thresholds(self):
        with self.assertRaisesRegex(ValueError, "exactly one demonstrated minimum proficiency"):
            RolePackageSpec("Role", "Operations", "Purpose", ("permission",), ("competency",))
        with self.assertRaisesRegex(ValueError, "NOT_ASSESSED"):
            RolePackageSpec(
                "Role", "Operations", "Purpose", ("permission",), ("competency",),
                required_competency_levels=(("competency", "not_assessed"),),
            )

    def test_rejects_invalid_capacity_demand(self):
        with self.assertRaisesRegex(ValueError, "finite positive"):
            RolePackageSpec(
                "Role", "Operations", "Purpose", ("permission",), ("competency",),
                required_competency_levels=(("competency", "basic"),),
                estimated_effort_hours=0,
            )
        with self.assertRaisesRegex(ValueError, "positive integer"):
            RolePackageSpec(
                "Role", "Operations", "Purpose", ("permission",), ("competency",),
                required_competency_levels=(("competency", "basic"),),
                required_concurrent_task_slots=0,
            )

    def test_preserves_qualification_and_experience_requirements_in_repository(self):
        configured = (
            replace(
                packages()[0],
                required_qualification_refs=("cert:market-analysis@1.0.0",),
                required_experience_months=(("industrial_market", 24),),
            ),
            packages()[1],
        )
        record = build_company_role_package_set(
            operating_plan(), configured, package_set_id="CRP-QUAL",
            created_by="EMP-D07", created_at="now",
        )
        self.assertEqual(record.packages[0].required_qualification_refs, ("cert:market-analysis@1.0.0",))
        self.assertEqual(record.packages[0].required_experience_months, (("industrial_market", 24),))
        db = sqlite3.connect(":memory:")
        try:
            repo = SQLiteCompanyRolePackageRepository(db)
            repo.create(record)
            self.assertEqual(repo.get("CRP-QUAL"), record)
        finally:
            db.close()

    def test_rejects_invalid_experience_requirements(self):
        with self.assertRaisesRegex(ValueError, "positive integer"):
            replace(packages()[0], required_experience_months=(("industrial_market", 0),))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            replace(packages()[0], required_experience_months=(("industrial_market", 12), ("industrial_market", 24)))

    def test_preserves_exact_agent_capability_and_tool_requirements(self):
        configured = (
            replace(
                packages()[0],
                required_agent_capability_ids=("market_research", "crm_automation"),
                required_agent_tool_refs=("research.search@1.0.0",),
            ),
            packages()[1],
        )
        record = build_company_role_package_set(
            operating_plan(), configured, package_set_id="CRP-AGENT-REQ",
            created_by="EMP-D07", created_at="now",
        )
        db = sqlite3.connect(":memory:")
        try:
            repo = SQLiteCompanyRolePackageRepository(db)
            repo.create(record)
            restored = repo.get("CRP-AGENT-REQ")
            self.assertEqual(restored.packages[0].required_agent_capability_ids, ("market_research", "crm_automation"))
            self.assertEqual(restored.packages[0].required_agent_tool_refs, ("research.search@1.0.0",))
        finally:
            db.close()

    def test_rejects_unversioned_required_agent_tool(self):
        with self.assertRaisesRegex(ValueError, "exact tool_id@version"):
            replace(packages()[0], required_agent_tool_refs=("research.search",))

    def test_repository_round_trip_and_unique_plan(self):
        db = sqlite3.connect(":memory:")
        try:
            repo = SQLiteCompanyRolePackageRepository(db)
            record = build_company_role_package_set(
                operating_plan(), packages(), package_set_id="CRP-DB",
                created_by="EMP-D07", created_at="now",
            )
            repo.create(record)
            self.assertEqual(repo.get("CRP-DB"), record)
            with self.assertRaises(CompanyRolePackageConflict):
                repo.create(replace(record, package_set_id="CRP-DUP"))
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
