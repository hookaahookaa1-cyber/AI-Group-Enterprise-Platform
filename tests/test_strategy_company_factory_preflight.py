"""Cross-artifact Company Factory preflight tests; no activation or authority side effects."""
import sqlite3
import unittest
from dataclasses import replace

from group_foundation.models import Scope
from group_operating_systems.strategy.company_blueprint import CompanyBlueprintScopeMode
from group_operating_systems.strategy.company_provisioning import (
    CompanyProvisioningRecord, CompanyProvisioningStatus,
)
from group_operating_systems.strategy.company_operating_plan import ReadinessState
from group_operating_systems.strategy.company_readiness import (
    ReadinessDimension, ReadinessGateAssessment, CompanyReadinessAssessmentSet,
    SQLiteCompanyReadinessAssessmentRepository,
)
from group_operating_systems.strategy.company_environment_plan import (
    build_company_environment_plan,
)
from group_operating_systems.strategy.company_factory_preflight import (
    CompanyFactoryPreflightState, CompanyFactoryPreflightConflict,
    SQLiteCompanyFactoryPreflightRepository, build_company_factory_preflight,
)
from tests.test_strategy_company_workflow_specs import plan, role_set, workflows
from tests.test_strategy_company_environment_plan import environment_specs


def ready_assessment_set():
    dimensions = tuple(
        ReadinessGateAssessment(
            dimension, ReadinessState.READY,
            (f"{dimension.value}.criteria.v1",),
            (f"{dimension.value}.evidence.v1",), (),
            "ASSESSOR", "2026-11-30T12:00:00Z",
            "INDEPENDENT-REVIEWER", "2026-11-30T12:05:00Z",
            f"{dimension.value}.approval.v1",
        )
        for dimension in ReadinessDimension
    )
    return CompanyReadinessAssessmentSet(
        assessment_set_id="CRA-READY", operating_plan_id="COP-1",
        blueprint_id="CBP-1", blueprint_version=1, assessment_version=1,
        assessments=dimensions, created_by="ASSESSOR",
        created_at="2026-11-30T12:10:00Z",
    )


def fixture_records():
    operating_plan = plan()
    provisioning = CompanyProvisioningRecord(
        provisioning_id="PRV-1", blueprint_id="CBP-1", blueprint_version=1,
        approval_request_id="APR-REGISTRY", scope_mode="proposed_platform_company",
        group_id="G-1", company_id="CO-1", business_id="BUS-1",
        company_created=True, business_created=True,
        status=CompanyProvisioningStatus.REGISTERED_PLANNED,
        created_by="OWNER", created_at="2026-11-30T11:00:00Z",
    )
    roles = role_set()
    data, systems, integrations, interfaces = environment_specs()
    environment = build_company_environment_plan(
        operating_plan, roles, data_domains=data, systems=systems,
        integrations=integrations, interfaces=interfaces,
        security_controls=("least_privilege", "tenant_isolation", "audit_trail"),
        environment_plan_id="CEP-1", created_by="EMP-D02", created_at="2026-11-30T11:30:00Z",
    )
    from group_operating_systems.strategy.company_workflow_specs import build_company_workflow_spec_set
    workflow_set = build_company_workflow_spec_set(
        operating_plan, roles, workflows(), spec_set_id="CWS-1",
        created_by="EMP-D01", created_at="2026-11-30T11:20:00Z",
    )
    readiness = ready_assessment_set()
    readiness_repository = SQLiteCompanyReadinessAssessmentRepository(sqlite3.connect(":memory:"))
    readiness_repository.create(readiness)
    return operating_plan, provisioning, roles, workflow_set, environment, readiness, readiness_repository


class CompanyFactoryPreflightTests(unittest.TestCase):
    def test_consistent_ready_records_produce_owner_decision_gate_only(self):
        records = fixture_records()
        result = build_company_factory_preflight(*records, preflight_id="CFP-1")
        self.assertEqual(result.state, CompanyFactoryPreflightState.READY_FOR_OWNER_DECISION)
        self.assertGreaterEqual(len(result.checks_passed), 10)
        self.assertEqual(result.blockers, ())
        self.assertFalse(result.owner_launch_authorization_present)
        self.assertFalse(result.activation_performed)
        self.assertFalse(result.permissions_granted)
        self.assertFalse(result.workforce_activated)
        self.assertFalse(result.systems_deployed)
        self.assertFalse(result.interfaces_published)
        self.assertFalse(result.launch_authorized)

    def test_cross_company_role_scope_mismatch_blocks_preflight(self):
        records = list(fixture_records())
        records[2] = replace(records[2], company_id="CO-OTHER", scope=Scope("G-1", "CO-OTHER", "BUS-1"))
        result = build_company_factory_preflight(*records, preflight_id="CFP-SCOPE")
        self.assertEqual(result.state, CompanyFactoryPreflightState.BLOCKED)
        self.assertTrue(any("Role package set" in item for item in result.blockers))

    def test_stale_readiness_blueprint_version_blocks_preflight(self):
        records = list(fixture_records())
        records[5] = replace(records[5], blueprint_version=2)
        result = build_company_factory_preflight(*records, preflight_id="CFP-STALE")
        self.assertEqual(result.state, CompanyFactoryPreflightState.BLOCKED)
        self.assertTrue(any("Readiness snapshot" in item for item in result.blockers))

    def test_stale_superseded_ready_snapshot_blocks_preflight(self):
        records = list(fixture_records())
        current = records[5]
        blocked_dimensions = tuple(
            replace(item, state=ReadinessState.BLOCKED, blockers=("new blocker",),
                    evidence_refs=(), independent_reviewer="", reviewed_at="", approval_ref="")
            if item.dimension == ReadinessDimension.COMMERCIAL else item
            for item in current.assessments
        )
        newer = replace(
            current, assessment_set_id="CRA-BLOCKED-V2", assessment_version=2,
            assessments=blocked_dimensions, supersedes_assessment_set_id=current.assessment_set_id,
        )
        records[6].create(newer)
        result = build_company_factory_preflight(*records, preflight_id="CFP-STALE-SNAPSHOT")
        self.assertEqual(result.state, CompanyFactoryPreflightState.BLOCKED)
        self.assertTrue(any("latest persisted readiness snapshot" in item for item in result.blockers))

    def test_unpersisted_readiness_snapshot_blocks_preflight(self):
        records = list(fixture_records())
        records[5] = replace(records[5], assessment_set_id="CRA-UNPERSISTED")
        result = build_company_factory_preflight(*records, preflight_id="CFP-UNPERSISTED")
        self.assertEqual(result.state, CompanyFactoryPreflightState.BLOCKED)
        self.assertTrue(any("latest persisted readiness snapshot" in item for item in result.blockers))

    def test_any_non_ready_dimension_blocks_preflight(self):
        records = list(fixture_records())
        snapshot = records[5]
        changed = tuple(
            replace(item, state=ReadinessState.BLOCKED, blockers=("unresolved",),
                    evidence_refs=(), independent_reviewer="", reviewed_at="", approval_ref="")
            if item.dimension == ReadinessDimension.COMMERCIAL else item
            for item in snapshot.assessments
        )
        records[5] = replace(snapshot, assessments=changed)
        result = build_company_factory_preflight(*records, preflight_id="CFP-BLOCKED")
        self.assertEqual(result.state, CompanyFactoryPreflightState.BLOCKED)
        self.assertTrue(any("four independent readiness" in item for item in result.blockers))

    def test_workflow_cannot_reference_role_outside_company_scope(self):
        records = list(fixture_records())
        bad_workflows = tuple(
            replace(workflow, steps=tuple(
                replace(step, accountable_role_title="Unscoped Role")
                for step in workflow.steps
            ))
            for workflow in records[3].workflows
        )
        records[3] = replace(records[3], workflows=bad_workflows)
        result = build_company_factory_preflight(*records, preflight_id="CFP-ROLE")
        self.assertEqual(result.state, CompanyFactoryPreflightState.BLOCKED)
        self.assertTrue(any("workflow step" in item for item in result.blockers))


    def test_preflight_evidence_repository_is_append_only_and_round_trips(self):
        records = fixture_records()
        result = build_company_factory_preflight(*records, preflight_id="CFP-PERSIST")
        connection = sqlite3.connect(":memory:")
        try:
            repository = SQLiteCompanyFactoryPreflightRepository(connection)
            repository.create(result)
            self.assertEqual(repository.get("CFP-PERSIST"), result)
            with self.assertRaises(CompanyFactoryPreflightConflict):
                repository.create(result)
        finally:
            connection.close()


    def test_existing_company_service_line_does_not_create_a_second_company(self):
        records = list(fixture_records())
        records[0] = replace(records[0], scope_mode=CompanyBlueprintScopeMode.EXISTING_COMPANY)
        records[1] = replace(
            records[1], scope_mode=CompanyBlueprintScopeMode.EXISTING_COMPANY,
            company_created=False,
        )
        result = build_company_factory_preflight(*records, preflight_id="CFP-EXISTING")
        self.assertEqual(result.state, CompanyFactoryPreflightState.READY_FOR_OWNER_DECISION)
        self.assertIn("registry_scope_mode", result.checks_passed)
        self.assertFalse(result.activation_performed)
        self.assertFalse(result.launch_authorized)

    def test_registry_scope_mode_mismatch_blocks_preflight(self):
        records = list(fixture_records())
        records[1] = replace(records[1], company_created=False)
        result = build_company_factory_preflight(*records, preflight_id="CFP-REGISTRY-MISMATCH")
        self.assertEqual(result.state, CompanyFactoryPreflightState.BLOCKED)
        self.assertTrue(any("Registry scope mode and Company/Business creation flags" in item for item in result.blockers))

    def test_registry_scope_mode_must_equal_operating_plan_scope_mode(self):
        records = list(fixture_records())
        records[0] = replace(records[0], scope_mode=CompanyBlueprintScopeMode.EXISTING_COMPANY)
        records[1] = replace(records[1], company_created=False)
        result = build_company_factory_preflight(*records, preflight_id="CFP-REGISTRY-MODE-EQUALITY")
        self.assertEqual(result.state, CompanyFactoryPreflightState.BLOCKED)
        self.assertNotIn("registry_scope_mode", result.checks_passed)

    def test_all_environment_component_categories_require_a_scoped_role(self):
        for category in ("data_domains", "systems", "integrations", "interfaces"):
            with self.subTest(category=category):
                records = list(fixture_records())
                environment = records[4]
                components = getattr(environment, category)
                malformed = (
                    replace(components[0], accountable_role_title="Unscoped Role"),
                    *components[1:],
                )
                records[4] = replace(environment, **{category: malformed})
                result = build_company_factory_preflight(
                    *records, preflight_id=f"CFP-UNSCOPED-{category.upper()}"
                )
                self.assertEqual(result.state, CompanyFactoryPreflightState.BLOCKED)
                self.assertNotIn("environment_role_accountability", result.checks_passed)
                self.assertTrue(any("outside the scoped role package set" in item for item in result.blockers))

    def test_preflight_rejects_wrong_input_types(self):
        records = list(fixture_records())
        records[0] = object()
        with self.assertRaises(TypeError):
            build_company_factory_preflight(*records, preflight_id="CFP-TYPE")


if __name__ == "__main__":
    unittest.main()
