"""D09-owned, non-activating workforce preparation after exact Owner approval."""
import unittest
import json
from dataclasses import replace

from group_foundation.organization_baseline import seed_approved_central_organization
from group_foundation.models import RolePermissionGrant, Scope
from tests.test_strategy_company_factory_owner_decision import CompanyFactoryOwnerDecisionTests
from group_operating_systems.strategy.company_factory_owner_decision import (
    COMPANY_FACTORY_OWNER_DECISION_ACTION,
)
from group_operating_systems.strategy.company_factory_workforce_preparation import (
    CompanyFactoryWorkforcePreparationError, CompanyFactoryWorkforcePreparationConflict,
    CompanyFactoryWorkforcePreparationNotFound,
    FoundationD09WorkforcePlanningAuthorizer,
    SQLiteCompanyWorkforcePreparationRepository,
    CompanyFactoryWorkforcePreparationService,
)


class CompanyFactoryWorkforcePreparationTests(unittest.TestCase):
    def setUp(self):
        # Reuse the exact persisted source-chain fixture from the preceding lifecycle.
        CompanyFactoryOwnerDecisionTests.setUp(self)
        seed_approved_central_organization(self.app, group_id="G-1")
        permission_id = FoundationD09WorkforcePlanningAuthorizer.WORKFORCE_PREPARATION_PERMISSION
        self.app.create_permission_definition(
            permission_id=permission_id,
            description="Prepare approved Company Factory workforce operating-model artifacts",
            owner_reserved=False, actor_id="OWNER",
        )
        self.app.transition_permission_definition(permission_id, target="active", actor_id="OWNER")
        hr_assignment = next(
            assignment for assignment in self.foundation_repo.assignments.values()
            if assignment.employee_id == "EMP-006"
            and self.foundation_repo.roles[assignment.role_id].department_id == "DEP-005"
        )
        self.foundation_repo.add_role_permission(RolePermissionGrant(
            mapping_id="RPM-D09-CF-WORKFORCE", role_id=hr_assignment.role_id,
            permission=permission_id, scope=Scope("G-1"), approved_by="OWNER", active=True,
        ))
        self.decision = self.service.create_request(
            decision_id="CFOD-WFP-1", approval_request_id="APR-CFOD-WFP-1",
            preflight_id="CFP-1", requester_id="EMP-REQUESTER",
            preparer_id="EMP-PREPARER",
        )
        self.preparation_repository = SQLiteCompanyWorkforcePreparationRepository(
            self.foundation_repo.connection,
        )
        self.preparation_service = CompanyFactoryWorkforcePreparationService(
            foundation_application=self.app,
            decision_repository=self.decisions,
            preparation_repository=self.preparation_repository,
            source_chain=self.source_chain,
            authorizer=FoundationD09WorkforcePlanningAuthorizer(self.foundation_repo),
        )

    def tearDown(self):
        CompanyFactoryOwnerDecisionTests.tearDown(self)

    def _approve_owner_decision(self):
        self.service.submit(self.decision.decision_id, actor_id="EMP-REQUESTER")
        self.service.review(
            self.decision.decision_id, reviewer_id="EMP-REVIEWER",
            approved=True, reason="Independent review of exact Company Factory inputs",
        )
        return self.service.decide(
            self.decision.decision_id, approver_id="OWNER", approved=True,
            reason="Approve only workforce operating-model preparation",
        )

    def test_requires_final_owner_approval_before_preparation(self):
        before = (len(self.foundation_repo.assignments), len(self.foundation_repo.identities))
        with self.assertRaises(CompanyFactoryWorkforcePreparationError):
            self.preparation_service.prepare(
                preparation_id="CWFP-DRAFT", owner_decision_id=self.decision.decision_id,
                actor_id="EMP-006",
            )
        self.assertEqual(before, (len(self.foundation_repo.assignments), len(self.foundation_repo.identities)))

    def test_d09_preparation_maps_roles_without_workforce_side_effects(self):
        self._approve_owner_decision()
        before = (
            len(self.foundation_repo.employees), len(self.foundation_repo.assignments),
            len(self.foundation_repo.identities), len(self.foundation_repo.grants),
            len(self.foundation_repo.scoped_grants), len(self.foundation_repo.role_permissions),
        )
        record = self.preparation_service.prepare(
            preparation_id="CWFP-1", owner_decision_id=self.decision.decision_id,
            actor_id="EMP-006",
        )
        after = (
            len(self.foundation_repo.employees), len(self.foundation_repo.assignments),
            len(self.foundation_repo.identities), len(self.foundation_repo.grants),
            len(self.foundation_repo.scoped_grants), len(self.foundation_repo.role_permissions),
        )
        self.assertEqual(before, after)
        self.assertEqual(record.status, "draft")
        self.assertEqual(record.group_id, "G-1")
        self.assertEqual(record.company_id, "CO-1")
        self.assertEqual(record.business_id, "BUS-1")
        self.assertEqual({role.role_title for role in record.roles}, {"Business Lead", "Operations Specialist"})
        business_lead = next(role for role in record.roles if role.role_title == "Business Lead")
        operations = next(role for role in record.roles if role.role_title == "Operations Specialist")
        self.assertEqual(business_lead.accountable_workflow_steps, ("Qualify:Q1", "Qualify:Q2"))
        self.assertEqual(business_lead.required_competency_levels, (("business_operations", "intermediate"),))
        self.assertEqual(business_lead.estimated_effort_hours, 20.0)
        self.assertEqual(business_lead.required_concurrent_task_slots, 1)
        self.assertEqual(operations.required_competency_levels, (("service_delivery", "basic"),))
        self.assertEqual(operations.estimated_effort_hours, 30.0)
        self.assertEqual(operations.required_concurrent_task_slots, 2)
        self.assertEqual(operations.accountable_workflow_steps, ("Deliver:D1",))
        self.assertEqual(business_lead.staffing_status, "not_assessed")
        self.assertEqual(business_lead.candidate_employee_ids, ())
        self.assertEqual(business_lead.candidate_principal_refs, ())
        self.assertFalse(record.assignments_created)
        self.assertFalse(record.identities_created)
        self.assertFalse(record.permissions_granted)
        self.assertFalse(record.tools_enabled)
        self.assertFalse(record.workforce_activated)
        restored = self.preparation_repository.get("CWFP-1")
        self.assertEqual(restored, record)

    def test_preparation_round_trip_preserves_new_demand_and_reads_legacy_records(self):
        self._approve_owner_decision()
        record = self.preparation_service.prepare(
            preparation_id="CWFP-DEMAND", owner_decision_id=self.decision.decision_id,
            actor_id="EMP-006",
        )
        first = replace(
            record.roles[0],
            required_qualification_refs=("cert:market-analysis@1.0.0",),
            required_experience_months=(("industrial_market", 24),),
            required_agent_capability_ids=("market_research",),
            required_agent_tool_refs=("research.search@1.0.0",),
        )
        enriched = replace(record, roles=(first, *record.roles[1:]))
        encoded = self.preparation_repository._serialize(enriched)
        restored = self.preparation_repository._deserialize(encoded)
        self.assertEqual(restored.roles[0].required_qualification_refs, ("cert:market-analysis@1.0.0",))
        self.assertEqual(restored.roles[0].required_experience_months, (("industrial_market", 24),))
        self.assertEqual(restored.roles[0].required_agent_capability_ids, ("market_research",))
        self.assertEqual(restored.roles[0].required_agent_tool_refs, ("research.search@1.0.0",))

        legacy = json.loads(encoded)
        for role_data in legacy["roles"]:
            role_data.pop("required_qualification_refs", None)
            role_data.pop("required_experience_months", None)
            role_data.pop("required_agent_capability_ids", None)
            role_data.pop("required_agent_tool_refs", None)
        legacy_restored = self.preparation_repository._deserialize(json.dumps(legacy))
        self.assertEqual(legacy_restored.roles[0].required_qualification_refs, ())
        self.assertEqual(legacy_restored.roles[0].required_experience_months, ())
        self.assertEqual(legacy_restored.roles[0].required_agent_capability_ids, ())
        self.assertEqual(legacy_restored.roles[0].required_agent_tool_refs, ())

    def test_only_group_scoped_d09_hr_assignment_can_prepare(self):
        self._approve_owner_decision()
        with self.assertRaises(CompanyFactoryWorkforcePreparationError):
            self.preparation_service.prepare(
                preparation_id="CWFP-WRONG-ACTOR", owner_decision_id=self.decision.decision_id,
                actor_id="EMP-REQUESTER",
            )

    def test_d09_assignment_without_owner_approved_permission_is_denied(self):
        self._approve_owner_decision()
        self.foundation_repo.role_permissions.clear()
        with self.assertRaises(CompanyFactoryWorkforcePreparationError):
            self.preparation_service.prepare(
                preparation_id="CWFP-NO-PERMISSION", owner_decision_id=self.decision.decision_id,
                actor_id="EMP-006",
            )

    def test_superseded_readiness_blocks_preparation(self):
        self._approve_owner_decision()
        latest = self.readiness.get_latest_for_operating_plan("COP-1")
        self.readiness.create(replace(
            latest, assessment_set_id="CRA-READY-WFP-V2", assessment_version=2,
            supersedes_assessment_set_id=latest.assessment_set_id,
            created_at="2026-12-01T00:30:00Z",
        ))
        with self.assertRaises(CompanyFactoryWorkforcePreparationError):
            self.preparation_service.prepare(
                preparation_id="CWFP-STALE", owner_decision_id=self.decision.decision_id,
                actor_id="EMP-006",
            )

    def test_duplicate_preparation_is_rejected_without_second_audit_write(self):
        self._approve_owner_decision()
        self.preparation_service.prepare(
            preparation_id="CWFP-UNIQUE", owner_decision_id=self.decision.decision_id,
            actor_id="EMP-006",
        )
        before = len(self.foundation_repo.audit_events)
        with self.assertRaises(CompanyFactoryWorkforcePreparationConflict):
            self.preparation_service.prepare(
                preparation_id="CWFP-DUPLICATE", owner_decision_id=self.decision.decision_id,
                actor_id="EMP-006",
            )
        self.assertEqual(len(self.foundation_repo.audit_events), before)


    def test_preparation_persists_exact_foundation_event_tuple(self):
        self._approve_owner_decision()
        record = self.preparation_service.prepare(
            preparation_id="CWFP-AUDIT-EXACT",
            owner_decision_id=self.decision.decision_id, actor_id="EMP-006",
        )
        events = self.foundation_repo.list_audit_events(
            resource_type="company_workforce_preparation", resource_id=record.preparation_id,
        )
        self.assertEqual(1, len(events))
        event = events[0]
        self.assertEqual(
            (
                f"audit:company-factory-workforce-preparation:create:{record.preparation_id}",
                "EMP-006", "company_factory.workforce_preparation.create",
                "company_workforce_preparation", record.preparation_id,
                "business:BUS-1", "draft",
            ),
            (event.event_id, event.actor_id, event.action, event.resource_type,
             event.resource_id, event.scope_key, event.outcome),
        )

    def test_preparation_append_rejection_rolls_back_preparation(self):
        self._approve_owner_decision()
        original_append = self.foundation_repo.append_audit
        def reject_append(event):
            raise RuntimeError("simulated Foundation audit append rejection")
        self.foundation_repo.append_audit = reject_append
        with self.assertRaisesRegex(RuntimeError, "append rejection"):
            self.preparation_service.prepare(
                preparation_id="CWFP-AUDIT-REJECT",
                owner_decision_id=self.decision.decision_id, actor_id="EMP-006",
            )
        self.foundation_repo.append_audit = original_append
        with self.assertRaises(CompanyFactoryWorkforcePreparationNotFound):
            self.preparation_repository.get("CWFP-AUDIT-REJECT")
        self.assertEqual((), self.foundation_repo.list_audit_events(
            resource_type="company_workforce_preparation", resource_id="CWFP-AUDIT-REJECT",
        ))

    def test_preparation_append_then_error_rolls_back_preparation_and_event(self):
        self._approve_owner_decision()
        original_append = self.foundation_repo.append_audit
        def append_then_raise(event):
            original_append(event)
            raise RuntimeError("simulated acknowledgement loss after append")
        self.foundation_repo.append_audit = append_then_raise
        with self.assertRaisesRegex(RuntimeError, "acknowledgement loss"):
            self.preparation_service.prepare(
                preparation_id="CWFP-AUDIT-APPEND-ERROR",
                owner_decision_id=self.decision.decision_id, actor_id="EMP-006",
            )
        self.foundation_repo.append_audit = original_append
        with self.assertRaises(CompanyFactoryWorkforcePreparationNotFound):
            self.preparation_repository.get("CWFP-AUDIT-APPEND-ERROR")
        self.assertEqual((), self.foundation_repo.list_audit_events(
            resource_type="company_workforce_preparation", resource_id="CWFP-AUDIT-APPEND-ERROR",
        ))


if __name__ == "__main__":
    unittest.main()
