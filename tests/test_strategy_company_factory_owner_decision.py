"""Post-preflight Owner decision linkage; exact source revalidation and no activation."""
import sqlite3
import unittest
from dataclasses import replace

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_operating_systems.strategy.company_blueprint import (
    CompanyBlueprintRecord, CompanyBlueprintScopeMode, CompanyBlueprintStatus,
    SQLiteCompanyBlueprintRepository,
)
from group_operating_systems.strategy.company_provisioning import (
    CompanyProvisioningRecord, CompanyProvisioningStatus,
    SQLiteCompanyProvisioningRepository,
)
from group_operating_systems.strategy.company_operating_plan import (
    build_company_operating_plan, SQLiteCompanyOperatingPlanRepository,
)
from group_operating_systems.strategy.company_role_packages import (
    build_company_role_package_set, SQLiteCompanyRolePackageRepository,
)
from group_operating_systems.strategy.company_workflow_specs import (
    build_company_workflow_spec_set, SQLiteCompanyWorkflowSpecRepository,
)
from group_operating_systems.strategy.company_environment_plan import (
    build_company_environment_plan, SQLiteCompanyEnvironmentPlanRepository,
)
from group_operating_systems.strategy.company_readiness import (
    SQLiteCompanyReadinessAssessmentRepository,
)
from group_operating_systems.strategy.company_factory_preflight import (
    CompanyFactoryPreflightState, SQLiteCompanyFactoryPreflightRepository,
    build_company_factory_preflight,
)
from group_operating_systems.strategy.company_factory_owner_decision import (
    COMPANY_FACTORY_OWNER_DECISION_ACTION, COMPANY_FACTORY_NEXT_STAGE,
    CompanyFactoryOwnerDecisionError, CompanyFactoryOwnerDecisionNotFound, CompanyFactorySourceChainReader,
    SQLiteCompanyFactoryOwnerDecisionRepository, CompanyFactoryOwnerDecisionService,
)
from tests.test_strategy_company_factory_preflight import ready_assessment_set
from tests.test_strategy_company_workflow_specs import role_set, workflows
from tests.test_strategy_company_environment_plan import environment_specs


class CompanyFactoryOwnerDecisionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.foundation_repo = SQLiteRegistryRepository(connection=self.db)
        self.app = FoundationApplication(self.foundation_repo)
        self.app.create_group("G-1", "Group")
        self.app.create_company("CO-1", "G-1", "Planned Company")
        self.app.create_business("BUS-1", "G-1", "CO-1", "Planned Business")
        for employee_id in ("EMP-REQUESTER", "EMP-PREPARER", "EMP-REVIEWER"):
            self.app.create_employee(employee_id, employee_id)

        self.app.create_permission_definition(
            permission_id=COMPANY_FACTORY_OWNER_DECISION_ACTION,
            description="Approve the exact post-preflight Company Factory next stage",
            owner_reserved=True, actor_id="OWNER",
        )
        self.app.transition_permission_definition(
            COMPANY_FACTORY_OWNER_DECISION_ACTION, target="active", actor_id="OWNER",
        )
        self.app.create_authority_rule(
            rule_id="AR-CF-OWNER-1", action=COMPANY_FACTORY_OWNER_DECISION_ACTION,
            scope_key="business:BUS-1", approver_type="OWNER_ONLY",
            independent_review_required=True, actor_id="OWNER",
        )
        self.app.transition_authority_rule("AR-CF-OWNER-1", target="active", actor_id="OWNER")

        self.blueprints = SQLiteCompanyBlueprintRepository(self.db)
        self.provisionings = SQLiteCompanyProvisioningRepository(self.db)
        self.operating_plans = SQLiteCompanyOperatingPlanRepository(self.db)
        self.role_packages = SQLiteCompanyRolePackageRepository(self.db)
        self.workflow_specs = SQLiteCompanyWorkflowSpecRepository(self.db)
        self.environment_plans = SQLiteCompanyEnvironmentPlanRepository(self.db)
        self.readiness = SQLiteCompanyReadinessAssessmentRepository(self.db)
        self.preflights = SQLiteCompanyFactoryPreflightRepository(self.db)
        self.decisions = SQLiteCompanyFactoryOwnerDecisionRepository(self.db)

        blueprint = CompanyBlueprintRecord(
            blueprint_id="CBP-1", brief_id="VBI-1", report_id="VER-1",
            classification_id="VCL-1", owner_decision_id="VOD-1",
            scope=Scope("G-1"), scope_mode=CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY,
            business_proposition="Deliver a recurring managed service.",
            target_customers=("SME customers",), products_services=("Managed service",),
            value_streams=("Onboarding", "Delivery", "Renewal"),
            workflows=("Qualify", "Deliver"), functions=("Operations", "Finance"),
            workforce_roles=("Business Lead", "Operations Specialist"),
            systems=("CRM", "Task manager"), interfaces=("Internal workspace",),
            data_domains=("Customer", "Operations"), integrations=("Approved API adapter",),
            risk_controls=("Least privilege",), dependencies=("D01 operations",),
            budget_assumptions=("Budget remains a proposal.",), evidence_refs=("EV-1",),
            assumptions=("Demand is unverified.",), unknowns=("Unit economics require review.",),
            proposed_company_name="Planned Service Company", pilot_scope="",
            pilot_success_criteria=(), source_refs_independently_verified=False,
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
        packages = build_company_role_package_set(
            plan, role_set().packages, package_set_id="CRP-1",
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

        self.blueprints.create(blueprint)
        self.provisionings.create(provisioning)
        self.operating_plans.create(plan)
        self.role_packages.create(packages)
        self.workflow_specs.create(workflow_set)
        self.environment_plans.create(environment)
        self.readiness.create(readiness)
        preflight = build_company_factory_preflight(
            plan, provisioning, packages, workflow_set, environment,
            readiness, self.readiness, preflight_id="CFP-1",
        )
        self.assertEqual(preflight.state, CompanyFactoryPreflightState.READY_FOR_OWNER_DECISION)
        self.preflights.create(preflight)

        self.source_chain = CompanyFactorySourceChainReader(
            blueprint_repository=self.blueprints,
            provisioning_repository=self.provisionings,
            operating_plan_repository=self.operating_plans,
            role_package_repository=self.role_packages,
            workflow_spec_repository=self.workflow_specs,
            environment_plan_repository=self.environment_plans,
            readiness_repository=self.readiness,
            preflight_repository=self.preflights,
        )
        self.service = CompanyFactoryOwnerDecisionService(
            foundation_application=self.app,
            decision_repository=self.decisions,
            source_chain=self.source_chain,
        )

    def tearDown(self):
        self.foundation_repo.close()

    def test_exact_preflight_requires_independent_review_and_owner_decision(self):
        decision = self.service.create_request(
            decision_id="CFOD-1", approval_request_id="APR-CFOD-1",
            preflight_id="CFP-1", requester_id="EMP-REQUESTER",
            preparer_id="EMP-PREPARER",
        )
        self.assertEqual(decision.authorized_next_stage, COMPANY_FACTORY_NEXT_STAGE)
        self.assertEqual(decision.readiness_assessment_set_id, "CRA-READY")
        submitted = self.service.submit(decision.decision_id, actor_id="EMP-REQUESTER")
        self.assertEqual(submitted.status.value, "submitted")
        with self.assertRaises(AccessDeniedError):
            self.service.decide(decision.decision_id, approver_id="OWNER", approved=True)
        reviewed = self.service.review(
            decision.decision_id, reviewer_id="EMP-REVIEWER",
            approved=True, reason="Independent review of exact source chain",
        )
        self.assertEqual(reviewed.status.value, "reviewed")
        approved = self.service.decide(
            decision.decision_id, approver_id="OWNER", approved=True,
            reason="Owner approves only the named next Company Factory stage",
        )
        self.assertEqual(approved.status.value, "approved")
        self.assertIn("approval:APR-CFOD-1", self.foundation_repo.approvals)
        audit = self.foundation_repo.list_audit_events(
            resource_type="approval_request", resource_id="APR-CFOD-1",
        )
        self.assertEqual(
            ["draft", "submitted", "reviewed", "approved"],
            [event.outcome for event in audit],
        )
        self.assertFalse(self.foundation_repo.grants)
        self.assertFalse(self.foundation_repo.scoped_grants)
        self.assertFalse(self.foundation_repo.identities)
        self.assertFalse(self.foundation_repo.legal_entities)
        self.assertFalse(approved.action == "company.registry.create")

    def test_superseded_readiness_blocks_submission(self):
        decision = self.service.create_request(
            decision_id="CFOD-STALE", approval_request_id="APR-CFOD-STALE",
            preflight_id="CFP-1", requester_id="EMP-REQUESTER",
            preparer_id="EMP-PREPARER",
        )
        latest = self.readiness.get_latest_for_operating_plan("COP-1")
        newer = replace(
            latest, assessment_set_id="CRA-READY-V2", assessment_version=2,
            supersedes_assessment_set_id=latest.assessment_set_id,
            created_at="2026-12-01T00:00:00Z",
        )
        self.readiness.create(newer)
        with self.assertRaises(CompanyFactoryOwnerDecisionError):
            self.service.submit(decision.decision_id, actor_id="EMP-REQUESTER")

    def test_requester_and_preparer_must_be_distinct(self):
        with self.assertRaises(CompanyFactoryOwnerDecisionError):
            self.service.create_request(
                decision_id="CFOD-SOD", approval_request_id="APR-CFOD-SOD",
                preflight_id="CFP-1", requester_id="EMP-REQUESTER",
                preparer_id="EMP-REQUESTER",
            )

    def test_non_owner_cannot_make_final_decision(self):
        decision = self.service.create_request(
            decision_id="CFOD-NON-OWNER", approval_request_id="APR-CFOD-NON-OWNER",
            preflight_id="CFP-1", requester_id="EMP-REQUESTER",
            preparer_id="EMP-PREPARER",
        )
        self.service.submit(decision.decision_id, actor_id="EMP-REQUESTER")
        self.service.review(
            decision.decision_id, reviewer_id="EMP-REVIEWER", approved=True,
            reason="Independent review",
        )
        with self.assertRaises(AccessDeniedError):
            self.service.decide(
                decision.decision_id, approver_id="EMP-REVIEWER", approved=True,
                reason="Not Owner",
            )


    def test_create_request_persists_exact_foundation_event_tuple(self):
        decision = self.service.create_request(
            decision_id="CFOD-AUDIT-EXACT", approval_request_id="APR-CFOD-AUDIT-EXACT",
            preflight_id="CFP-1", requester_id="EMP-REQUESTER",
            preparer_id="EMP-PREPARER",
        )
        events = self.foundation_repo.list_audit_events(
            resource_type="company_factory_owner_decision",
            resource_id=decision.decision_id,
        )
        self.assertEqual(1, len(events))
        event = events[0]
        self.assertEqual(
            (
                f"audit:company-factory-owner-decision:create:{decision.decision_id}",
                "EMP-REQUESTER", "company_factory.owner_decision.create",
                "company_factory_owner_decision", decision.decision_id,
                "business:BUS-1", "draft",
            ),
            (event.event_id, event.actor_id, event.action, event.resource_type,
             event.resource_id, event.scope_key, event.outcome),
        )

    def test_create_request_append_then_error_rolls_back_decision_and_approval_request(self):
        original_append = self.foundation_repo.append_audit
        def append_then_raise(event):
            original_append(event)
            raise RuntimeError("simulated acknowledgement loss after append")
        self.foundation_repo.append_audit = append_then_raise
        with self.assertRaisesRegex(RuntimeError, "acknowledgement loss"):
            self.service.create_request(
                decision_id="CFOD-AUDIT-ROLLBACK",
                approval_request_id="APR-CFOD-AUDIT-ROLLBACK",
                preflight_id="CFP-1", requester_id="EMP-REQUESTER",
                preparer_id="EMP-PREPARER",
            )
        self.foundation_repo.append_audit = original_append
        with self.assertRaises(CompanyFactoryOwnerDecisionNotFound):
            self.decisions.get("CFOD-AUDIT-ROLLBACK")
        self.assertNotIn("APR-CFOD-AUDIT-ROLLBACK", self.foundation_repo.approval_requests)
        self.assertEqual((), self.foundation_repo.list_audit_events(
            resource_type="company_factory_owner_decision",
            resource_id="CFOD-AUDIT-ROLLBACK",
        ))


    def test_create_request_append_rejection_rolls_back_decision_and_approval_request(self):
        def reject_append(event):
            raise RuntimeError("simulated Foundation audit append rejection")
        self.foundation_repo.append_audit = reject_append
        with self.assertRaisesRegex(RuntimeError, "append rejection"):
            self.service.create_request(
                decision_id="CFOD-AUDIT-REJECT",
                approval_request_id="APR-CFOD-AUDIT-REJECT",
                preflight_id="CFP-1", requester_id="EMP-REQUESTER",
                preparer_id="EMP-PREPARER",
            )
        with self.assertRaises(CompanyFactoryOwnerDecisionNotFound):
            self.decisions.get("CFOD-AUDIT-REJECT")
        self.assertNotIn("APR-CFOD-AUDIT-REJECT", self.foundation_repo.approval_requests)
        self.assertEqual((), self.foundation_repo.list_audit_events(
            resource_type="company_factory_owner_decision",
            resource_id="CFOD-AUDIT-REJECT",
        ))



if __name__ == "__main__":
    unittest.main()
