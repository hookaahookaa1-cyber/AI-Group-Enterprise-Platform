"""Integrated Company Factory planning lifecycle acceptance; no activation side effects."""
import sqlite3
import unittest

from group_foundation.models import Scope
from group_operating_systems.strategy.company_blueprint import (
    CompanyBlueprintRecord, CompanyBlueprintScopeMode, CompanyBlueprintStatus,
)
from group_operating_systems.strategy.company_provisioning import (
    CompanyProvisioningRecord, CompanyProvisioningStatus,
)
from group_operating_systems.strategy.company_operating_plan import build_company_operating_plan
from group_operating_systems.strategy.company_role_packages import build_company_role_package_set
from group_operating_systems.strategy.company_workflow_specs import build_company_workflow_spec_set
from group_operating_systems.strategy.company_environment_plan import build_company_environment_plan
from group_operating_systems.strategy.company_readiness import SQLiteCompanyReadinessAssessmentRepository
from group_operating_systems.strategy.company_factory_preflight import (
    CompanyFactoryPreflightState, build_company_factory_preflight,
    SQLiteCompanyFactoryPreflightRepository,
)
from tests.test_strategy_company_workflow_specs import role_set, workflows
from tests.test_strategy_company_environment_plan import environment_specs
from tests.test_strategy_company_factory_preflight import ready_assessment_set


class CompanyFactoryLifecycleAcceptanceTests(unittest.TestCase):
    def test_blueprint_to_owner_decision_preflight_is_exactly_bound_and_non_activating(self):
        blueprint = CompanyBlueprintRecord(
            blueprint_id="CBP-1", brief_id="VBI-1", report_id="VER-1",
            classification_id="VCL-1", owner_decision_id="VOD-1",
            scope=Scope("G-1"),
            scope_mode=CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY,
            business_proposition="Deliver a recurring managed service.",
            target_customers=("SME customers",),
            products_services=("Managed service",),
            value_streams=("Onboarding", "Delivery", "Renewal"),
            workflows=("Qualify", "Deliver"),
            functions=("Operations", "Finance"),
            workforce_roles=("Business Lead", "Operations Specialist"),
            systems=("CRM", "Task manager"),
            interfaces=("Internal workspace",),
            data_domains=("Customer", "Operations"),
            integrations=("Approved API adapter",),
            risk_controls=("Least privilege",),
            dependencies=("D01 operations",),
            budget_assumptions=("Budget remains a proposal.",),
            evidence_refs=("EV-1",), assumptions=("Demand is unverified.",),
            unknowns=("Unit economics require review.",),
            proposed_company_name="Planned Service Company",
            pilot_scope="", pilot_success_criteria=(),
            source_refs_independently_verified=False,
            status=CompanyBlueprintStatus.DRAFT, version=1,
            created_by="EMP-D07", created_at="2026-11-30T12:00:00Z",
            proposed_business_name="Managed Service Business",
        )
        provisioning = CompanyProvisioningRecord(
            provisioning_id="PRV-1", blueprint_id="CBP-1", blueprint_version=1,
            approval_request_id="APR-REGISTRY", scope_mode=CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY,
            group_id="G-1", company_id="CO-1", business_id="BUS-1",
            company_created=True, business_created=True,
            status=CompanyProvisioningStatus.REGISTERED_PLANNED,
            created_by="OWNER", created_at="2026-11-30T12:05:00Z",
        )
        plan = build_company_operating_plan(
            blueprint, provisioning, plan_id="COP-1",
            created_by="EMP-D07", created_at="2026-11-30T12:10:00Z",
        )
        package_templates = role_set().packages
        packages = build_company_role_package_set(
            plan, package_templates, package_set_id="CRP-1",
            created_by="EMP-D07", created_at="2026-11-30T12:15:00Z",
        )
        workflow_set = build_company_workflow_spec_set(
            plan, packages, workflows(), spec_set_id="CWS-1",
            created_by="EMP-D01", created_at="2026-11-30T12:20:00Z",
        )
        data, systems, integrations, interfaces = environment_specs()
        environment = build_company_environment_plan(
            plan, packages, data_domains=data, systems=systems,
            integrations=integrations, interfaces=interfaces,
            security_controls=("least_privilege", "tenant_isolation", "audit_trail"),
            environment_plan_id="CEP-1", created_by="EMP-D02",
            created_at="2026-11-30T12:25:00Z",
        )
        readiness = ready_assessment_set()
        readiness_db = sqlite3.connect(":memory:")
        readiness_repo = SQLiteCompanyReadinessAssessmentRepository(readiness_db)
        readiness_repo.create(readiness)

        result = build_company_factory_preflight(
            plan, provisioning, packages, workflow_set, environment, readiness,
            readiness_repo, preflight_id="CFP-LIFECYCLE-1",
        )
        self.assertEqual(result.state, CompanyFactoryPreflightState.READY_FOR_OWNER_DECISION)
        self.assertEqual(result.blueprint_id, blueprint.blueprint_id)
        self.assertEqual(result.blueprint_version, blueprint.version)
        self.assertEqual(result.operating_plan_id, plan.plan_id)
        self.assertEqual(result.role_package_set_id, packages.package_set_id)
        self.assertEqual(result.workflow_spec_set_id, workflow_set.spec_set_id)
        self.assertEqual(result.environment_plan_id, environment.environment_plan_id)
        self.assertIn("registry_scope_mode", result.checks_passed)
        self.assertIn("environment_role_accountability", result.checks_passed)
        self.assertFalse(result.owner_launch_authorization_present)
        self.assertFalse(result.activation_performed)
        self.assertFalse(result.permissions_granted)
        self.assertFalse(result.workforce_activated)
        self.assertFalse(result.systems_deployed)
        self.assertFalse(result.integrations_connected)
        self.assertFalse(result.interfaces_published)
        self.assertFalse(result.legal_entity_created)
        self.assertFalse(result.launch_authorized)

        evidence_db = sqlite3.connect(":memory:")
        evidence_repo = SQLiteCompanyFactoryPreflightRepository(evidence_db)
        evidence_repo.create(result)
        self.assertEqual(evidence_repo.get("CFP-LIFECYCLE-1"), result)
        evidence_db.close()
        readiness_db.close()


if __name__ == "__main__":
    unittest.main()
