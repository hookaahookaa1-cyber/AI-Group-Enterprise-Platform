"""Tests for company-scoped non-production system/data/interface plans."""
import sqlite3
import unittest
from dataclasses import replace

from group_operating_systems.strategy.company_operating_plan import CompanyOperatingPlan, CompanyReadiness
from group_operating_systems.strategy.company_role_packages import RolePackageSpec, CompanyRolePackageSet
from group_foundation.models import Scope
from group_operating_systems.strategy.company_environment_plan import (
    DataClassification, CompanyDataDomainSpec, CompanySystemSpec,
    CompanyIntegrationSpec, CompanyInterfaceSpec, CompanyEnvironmentPlanError,
    CompanyEnvironmentPlanConflict, SQLiteCompanyEnvironmentPlanRepository,
    build_company_environment_plan,
)


def plan():
    return CompanyOperatingPlan(
        plan_id="COP-1", blueprint_id="CBP-1", blueprint_version=1,
        provisioning_id="PRV-1", group_id="G-1", company_id="CO-1",
        business_id="BUS-1", business_name="Service Business",
        scope_mode="proposed_platform_company", functions=("Operations", "Finance"),
        workforce_role_packages=("Business Lead", "Operations Specialist"),
        workflows=("Qualify",), systems=("CRM", "Task manager"),
        interfaces=("Internal workspace",), data_domains=("Customer", "Operations"),
        integration_requirements=("Approved API adapter",), risk_controls=("Least privilege",),
        central_shared_service_dependencies=("D01 operations",), readiness=CompanyReadiness(),
        evidence_refs=("EV-1",), assumptions=("Demand unverified",),
        unknowns=("Unit economics unknown",), created_by="EMP-D07", created_at="now",
    )


def roles():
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


def environment_specs():
    data = (
        CompanyDataDomainSpec("Customer", "Business Lead", DataClassification.CONFIDENTIAL,
                              "retention.customer.v1", "company_and_business_partition"),
        CompanyDataDomainSpec("Operations", "Operations Specialist", DataClassification.INTERNAL,
                              "retention.operations.v1", "company_and_business_partition"),
    )
    systems = (
        CompanySystemSpec("CRM", "Manage customer records", "Business Lead",
                          ("Customer",), ("Approved API adapter",)),
        CompanySystemSpec("Task manager", "Coordinate delivery tasks", "Operations Specialist",
                          ("Operations",), ()),
    )
    integrations = (
        CompanyIntegrationSpec("Approved API adapter", "Operations Specialist",
                               "Connect approved service", ("Operations",),
                               "external_provider_boundary", "managed_secret_reference_only"),
    )
    interfaces = (
        CompanyInterfaceSpec("Internal workspace", "internal", "Operate the business",
                             "Business Lead", ("Customer", "Operations"),
                             "authenticated_scoped_session", ("data_purpose_notice",)),
    )
    return data, systems, integrations, interfaces


class CompanyEnvironmentPlanTests(unittest.TestCase):
    def test_builds_exactly_scoped_nonproduction_plan_without_side_effects(self):
        data, systems, integrations, interfaces = environment_specs()
        record = build_company_environment_plan(
            plan(), roles(), data_domains=data, systems=systems,
            integrations=integrations, interfaces=interfaces,
            security_controls=("least_privilege", "audit_trail", "tenant_isolation"),
            environment_plan_id="CEP-1", created_by="EMP-D02", created_at="now",
        )
        self.assertEqual(record.scope, Scope("G-1", "CO-1", "BUS-1"))
        self.assertEqual(record.environment, "non_production")
        self.assertFalse(record.systems_deployed)
        self.assertFalse(record.integrations_connected)
        self.assertFalse(record.interfaces_published)
        self.assertFalse(record.production_enabled)

    def test_rejects_missing_system_or_interface_coverage(self):
        data, systems, integrations, interfaces = environment_specs()
        with self.assertRaises(CompanyEnvironmentPlanError):
            build_company_environment_plan(
                plan(), roles(), data_domains=data, systems=systems[:1],
                integrations=integrations, interfaces=interfaces,
                security_controls=("least_privilege",), environment_plan_id="CEP-X",
                created_by="EMP-D02", created_at="now",
            )

    def test_rejects_unapproved_role_and_undeclared_data_exposure(self):
        data, systems, integrations, interfaces = environment_specs()
        bad = (replace(interfaces[0], accountable_role_title="Unapproved"),)
        with self.assertRaises(CompanyEnvironmentPlanError):
            build_company_environment_plan(
                plan(), roles(), data_domains=data, systems=systems,
                integrations=integrations, interfaces=bad,
                security_controls=("least_privilege",), environment_plan_id="CEP-X",
                created_by="EMP-D02", created_at="now",
            )
        bad = (replace(interfaces[0], exposed_data_domains=("Secret",)),)
        with self.assertRaises(CompanyEnvironmentPlanError):
            build_company_environment_plan(
                plan(), roles(), data_domains=data, systems=systems,
                integrations=integrations, interfaces=bad,
                security_controls=("least_privilege",), environment_plan_id="CEP-X",
                created_by="EMP-D02", created_at="now",
            )

    def test_rejects_production_environment_and_publication(self):
        with self.assertRaises(ValueError):
            CompanySystemSpec("CRM", "Manage customers", "Business Lead",
                              ("Customer",), (), target_environment="production")
        data, systems, integrations, interfaces = environment_specs()
        with self.assertRaises(ValueError):
            replace(interfaces[0], publication_state="published")

    def test_requires_explicit_data_classification_and_retention(self):
        with self.assertRaises(ValueError):
            CompanyDataDomainSpec("Customer", "Business Lead", DataClassification.CONFIDENTIAL,
                                  "", "company_partition")

    def test_repository_round_trip_and_unique_plan(self):
        db = sqlite3.connect(":memory:")
        try:
            repo = SQLiteCompanyEnvironmentPlanRepository(db)
            data, systems, integrations, interfaces = environment_specs()
            record = build_company_environment_plan(
                plan(), roles(), data_domains=data, systems=systems,
                integrations=integrations, interfaces=interfaces,
                security_controls=("least_privilege",), environment_plan_id="CEP-DB",
                created_by="EMP-D02", created_at="now",
            )
            repo.create(record)
            self.assertEqual(repo.get("CEP-DB"), record)
            with self.assertRaises(CompanyEnvironmentPlanConflict):
                repo.create(replace(record, environment_plan_id="CEP-DUP"))
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
