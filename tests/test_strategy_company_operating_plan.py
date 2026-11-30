"""Acceptance tests for the draft Company Factory operating-plan stage."""
import sqlite3
import unittest
from dataclasses import replace

from group_operating_systems.strategy.company_blueprint import (
    CompanyBlueprintScopeMode, CompanyBlueprintStatus, CompanyBlueprintRecord,
)
from group_operating_systems.strategy.company_provisioning import (
    CompanyProvisioningRecord, CompanyProvisioningStatus,
)
from group_operating_systems.strategy.company_operating_plan import (
    CompanyOperatingPlanError, CompanyReadiness, ReadinessState,
    SQLiteCompanyOperatingPlanRepository, build_company_operating_plan,
)
from group_foundation.models import Scope


def blueprint(mode=CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY):
    return CompanyBlueprintRecord(
        blueprint_id="CBP-1", brief_id="VBI-1", report_id="VER-1",
        classification_id="VCL-1", owner_decision_id="VOD-1",
        scope=Scope("G-1"), scope_mode=mode,
        business_proposition="Recurring service proposition",
        target_customers=("SMEs",), products_services=("Managed service",),
        value_streams=("Onboarding", "Delivery"), workflows=("Qualify", "Deliver"),
        functions=("Operations", "Finance"), workforce_roles=("Business lead", "Operations agent"),
        systems=("CRM", "Task manager"), interfaces=("Internal workspace", "Customer portal"),
        data_domains=("Customer", "Operations"), integrations=("Approved API adapter",),
        risk_controls=("Least privilege", "Audit"), dependencies=("D01 operations", "D06 finance"),
        budget_assumptions=("Budget proposal only",), evidence_refs=("EV-1",),
        assumptions=("Demand unverified",), unknowns=("Unit economics unknown",),
        proposed_company_name="New Co", pilot_scope="", pilot_success_criteria=(),
        source_refs_independently_verified=False, status=CompanyBlueprintStatus.DRAFT,
        version=1, created_by="EMP-D07", created_at="2026-11-30T10:00:00Z",
        proposed_business_name="Service Business",
    )


def provisioning(bp, *, company_created=True):
    return CompanyProvisioningRecord(
        provisioning_id="PRV-1", blueprint_id=bp.blueprint_id,
        blueprint_version=bp.version, approval_request_id="APR-1",
        scope_mode=bp.scope_mode, group_id=bp.scope.group_id,
        company_id="CO-1", business_id="BUS-1", company_created=company_created,
        business_created=True, status=CompanyProvisioningStatus.REGISTERED_PLANNED,
        created_by="EMP-OWNER", created_at="2026-11-30T10:30:00Z",
    )


class CompanyOperatingPlanTests(unittest.TestCase):
    def test_builds_company_specific_plan_without_side_effects(self):
        bp = blueprint()
        record = build_company_operating_plan(
            bp, provisioning(bp), plan_id="COP-1",
            created_by="EMP-D07", created_at="2026-11-30T11:00:00Z",
        )
        self.assertEqual(record.company_id, "CO-1")
        self.assertEqual(record.business_id, "BUS-1")
        self.assertEqual(record.functions, bp.functions)
        self.assertEqual(record.workforce_role_packages, bp.workforce_roles)
        self.assertEqual(record.workflows, bp.workflows)
        self.assertEqual(record.systems, bp.systems)
        self.assertEqual(record.interfaces, bp.interfaces)
        self.assertEqual(record.readiness, CompanyReadiness())
        self.assertFalse(record.assignments_created)
        self.assertFalse(record.permissions_granted)
        self.assertFalse(record.systems_deployed)
        self.assertFalse(record.interfaces_published)
        self.assertFalse(record.legal_entity_created)
        self.assertFalse(record.launch_authorized)

    def test_existing_company_plan_never_creates_second_company(self):
        bp = blueprint(CompanyBlueprintScopeMode.EXISTING_COMPANY)
        record = build_company_operating_plan(
            bp, provisioning(bp, company_created=False), plan_id="COP-EX",
            created_by="EMP-D07", created_at="2026-11-30T11:00:00Z",
        )
        self.assertFalse(record.company_id == "")
        with self.assertRaises(CompanyOperatingPlanError):
            build_company_operating_plan(
                bp, provisioning(bp, company_created=True), plan_id="COP-BAD",
                created_by="EMP-D07", created_at="2026-11-30T11:00:00Z",
            )

    def test_rejects_mismatched_blueprint_version_or_scope(self):
        bp = blueprint()
        with self.assertRaises(CompanyOperatingPlanError):
            build_company_operating_plan(
                bp, replace(provisioning(bp), blueprint_version=2),
                plan_id="COP-BAD", created_by="EMP-D07", created_at="now",
            )
        with self.assertRaises(CompanyOperatingPlanError):
            build_company_operating_plan(
                bp, replace(provisioning(bp), group_id="G-OTHER"),
                plan_id="COP-BAD2", created_by="EMP-D07", created_at="now",
            )

    def test_rejects_provisioning_with_side_effects_or_nonplanned_state(self):
        bp = blueprint()
        with self.assertRaises(ValueError):
            replace(provisioning(bp), permissions_granted=True)
        with self.assertRaises((ValueError, CompanyOperatingPlanError)):
            build_company_operating_plan(
                bp, replace(provisioning(bp), status="registered_active"),
                plan_id="COP-BAD", created_by="EMP-D07", created_at="now",
            )

    def test_readiness_dimensions_remain_independent(self):
        readiness = CompanyReadiness(
            digital=ReadinessState.READY,
            operational=ReadinessState.BLOCKED,
            commercial=ReadinessState.NOT_ASSESSED,
            legal_regulatory=ReadinessState.IN_PROGRESS,
        )
        self.assertEqual(readiness.digital, ReadinessState.READY)
        self.assertEqual(readiness.operational, ReadinessState.BLOCKED)
        self.assertEqual(readiness.commercial, ReadinessState.NOT_ASSESSED)
        self.assertEqual(readiness.legal_regulatory, ReadinessState.IN_PROGRESS)

    def test_repository_round_trip_and_append_only_uniqueness(self):
        db = sqlite3.connect(":memory:")
        try:
            repo = SQLiteCompanyOperatingPlanRepository(db)
            bp = blueprint()
            plan = build_company_operating_plan(
                bp, provisioning(bp), plan_id="COP-DB",
                created_by="EMP-D07", created_at="2026-11-30T11:00:00Z",
            )
            repo.create(plan)
            self.assertEqual(repo.get("COP-DB"), plan)
            self.assertEqual(repo.get_for_blueprint("CBP-1", 1), plan)
            with self.assertRaises(Exception):
                repo.create(replace(plan, plan_id="COP-DUP"))
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
