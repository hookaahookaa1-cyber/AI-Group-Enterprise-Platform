"""Full Company Factory -> D09 fit assessment integration over one SQLite Foundation DB."""
import unittest
from datetime import datetime

import tests.test_strategy_company_factory_workforce_preparation as preparation_fixture

from group_foundation.application import FoundationApplication
from group_foundation.evidence import InMemoryEvidenceContentStore
from group_foundation.models import AssignmentStatus, Scope
from group_operating_systems.hr.models import (
    CapacitySnapshot, CompetencyEvidence, EmploymentStatus,
    EvidenceSource, EvidenceStatus, HumanTalentProfile,
)
from group_operating_systems.hr.repository import SQLiteHumanTalentProfileRepository
from group_operating_systems.strategy.company_factory_workforce_preparation import (
    FoundationD09WorkforcePlanningAuthorizer,
)
from group_operating_systems.workforce.agent_repository import SQLiteAgentCapabilityRepository
from group_operating_systems.workforce.agent_models import (
    AgentCapabilityEvidence, AgentCapabilityProfile, AgentCapabilityStatus,
    AgentCompetencyEvidence, AgentEvidenceStatus,
)
from group_operating_systems.workforce.competency import ProficiencyLevel
from group_operating_systems.workforce.competency_taxonomy import (
    CompetencyDefinition, CompetencyTaxonomy, TaxonomyStatus,
)
from group_operating_systems.workforce.competency_taxonomy_repository import (
    SQLiteCompetencyTaxonomyRepository,
)
from group_operating_systems.workforce.company_factory_fit_freshness import (
    CompanyFactoryWorkforceFitFreshnessVerifier,
)
from group_operating_systems.workforce.company_factory_fit_service import (
    CompanyFactoryWorkforceFitAssessmentService,
)
from group_operating_systems.workforce.fit_assessment import (
    CandidateKind, FitStatus, SQLiteWorkforceFitAssessmentRepository,
    SQLiteWorkforceFitWorkloadReader,
)
from group_operating_systems.workforce.foundation_candidate_verification import (
    FoundationCandidateVerificationAdapter,
)
from group_foundation.sod_policy_registry import SQLiteSeparationOfDutiesPolicyRepository
from group_foundation.workforce_separation_of_duties import (
    FoundationSeparationOfDutiesEvaluator, SOD_EVIDENCE_MEDIA_TYPE,
    SOD_POLICY_APPROVAL_ACTION, SeparationOfDutiesPolicy,
)


NOW = "2026-12-01T00:30:00+00:00"


class CompanyFactoryD09FullEndToEndTests(unittest.TestCase):
    def setUp(self):
        preparation_fixture.CompanyFactoryWorkforcePreparationTests.setUp(self)
        preparation_fixture.CompanyFactoryWorkforcePreparationTests._approve_owner_decision(self)
        self.preparation = self.preparation_service.prepare(
            preparation_id="CWFP-D09-E2E",
            owner_decision_id=self.decision.decision_id,
            actor_id="EMP-006",
        )

        # Recompose Foundation over the same SQLite registry with a real evidence store.
        self.evidence_store = InMemoryEvidenceContentStore()
        self.app = FoundationApplication(
            self.foundation_repo, evidence_content_store=self.evidence_store,
        )
        self.app.create_employee("EMP-CANDIDATE", "D09 Candidate", workforce_type="human")
        self.app.create_identity(
            "IDENTITY-CANDIDATE", "EMP-CANDIDATE",
            principal_type="human", status="active",
        )
        self.app.create_role("ROLE-BUSINESS-LEAD-CANDIDATE", "Business Lead")
        self.app.create_assignment(
            "ASSIGN-BUSINESS-LEAD-CANDIDATE", "EMP-CANDIDATE",
            "ROLE-BUSINESS-LEAD-CANDIDATE",
            Scope("G-1", company_id="CO-1", business_id="BUS-1"),
            status=AssignmentStatus.ASSIGNED,
        )

        self._approve_sod_policy()
        self._register_candidate_evidence()

        self.human_profiles = SQLiteHumanTalentProfileRepository(self.foundation_repo.connection)
        self.agent_profiles = SQLiteAgentCapabilityRepository(self.foundation_repo.connection)
        self.workload_reader = SQLiteWorkforceFitWorkloadReader(
            human_profiles=self.human_profiles,
            agent_profiles=self.agent_profiles,
        )
        self.taxonomies = SQLiteCompetencyTaxonomyRepository(self.foundation_repo.connection)
        self.taxonomies.create(self._approved_taxonomy())
        self.assessments = SQLiteWorkforceFitAssessmentRepository(self.foundation_repo.connection)
        self._create_human_profile()

        self.sod_evaluator = FoundationSeparationOfDutiesEvaluator(
            repository=self.foundation_repo,
            policy_repository=self.sod_policies,
            policy_id="SOD-D09-E2E", group_id="G-1", owner_id="OWNER",
            evidence_integrity_verifier=self.app.evidence_integrity_verifier,
        )
        self.candidate_verifier = FoundationCandidateVerificationAdapter(
            repository=self.foundation_repo,
            separation_of_duties_verifier=self.sod_evaluator,
            evidence_integrity_verifier=self.app.evidence_integrity_verifier,
        )
        self.freshness = CompanyFactoryWorkforceFitFreshnessVerifier(
            foundation_application=self.app,
            source_chain=self.source_chain,
            decision_repository=self.decisions,
            preparation_repository=self.preparation_repository,
            human_profile_repository=self.human_profiles,
            agent_profile_repository=self.agent_profiles,
        )
        self.assessment_service = CompanyFactoryWorkforceFitAssessmentService(
            foundation_application=self.app,
            preparation_repository=self.preparation_repository,
            human_profile_repository=self.human_profiles,
            agent_profile_repository=self.agent_profiles,
            taxonomy_repository=self.taxonomies,
            candidate_verifier=self.candidate_verifier,
            freshness_verifier=self.freshness,
            workload_reader=self.workload_reader,
            assessment_repository=self.assessments,
            authorizer=FoundationD09WorkforcePlanningAuthorizer(self.foundation_repo),
        )

    def tearDown(self):
        preparation_fixture.CompanyFactoryWorkforcePreparationTests.tearDown(self)

    def _approve_sod_policy(self):
        self.app.create_permission_definition(
            permission_id=SOD_POLICY_APPROVAL_ACTION,
            description="Approve exact D09 SoD policy payload",
            owner_reserved=True, actor_id="OWNER",
        )
        self.app.transition_permission_definition(
            SOD_POLICY_APPROVAL_ACTION, target="active", actor_id="OWNER",
        )
        self.app.create_authority_rule(
            rule_id="AR-SOD-D09-E2E", action=SOD_POLICY_APPROVAL_ACTION,
            scope_key="group:G-1", approver_type="OWNER_ONLY",
            independent_review_required=True, actor_id="OWNER",
        )
        self.app.transition_authority_rule(
            "AR-SOD-D09-E2E", target="active", actor_id="OWNER",
        )
        self.sod_policy = SeparationOfDutiesPolicy(
            policy_id="SOD-D09-E2E", version="1.0", group_id="G-1",
            incompatible_role_pairs=(),
            approval_request_id="APR-SOD-D09-E2E",
            approval_evidence_ref="evidence://EV-SOD-D09-POLICY",
        )
        self.app.create_scoped_approval_request(
            request_id="APR-SOD-D09-E2E",
            action=SOD_POLICY_APPROVAL_ACTION,
            scope=Scope("G-1"),
            requester_id="EMP-REQUESTER",
            preparer_id="EMP-PREPARER",
            evidence_refs=(self.sod_policy.approval_evidence_ref,),
        )
        self.app.evidence.register(
            evidence_id="EV-SOD-D09-POLICY",
            resource_type="approval_request", resource_id="APR-SOD-D09-E2E",
            filename="sod-policy.json", declared_media_type="application/json",
            content=self.sod_policy.canonical_content(), uploaded_by="EMP-REQUESTER",
        )
        self.app.evidence.verify_integrity("EV-SOD-D09-POLICY")
        self.app.submit_approval_request("APR-SOD-D09-E2E", actor_id="EMP-REQUESTER")
        self.app.review_approval_request(
            "APR-SOD-D09-E2E", reviewer_id="EMP-REVIEWER",
            approved=True, reason="Independent D09 SoD policy review",
        )
        self.app.decide_approval_request(
            "APR-SOD-D09-E2E", approver_id="OWNER",
            approved=True, reason="Owner approves exact D09 SoD policy version",
        )
        self.sod_policies = SQLiteSeparationOfDutiesPolicyRepository(
            self.foundation_repo.connection,
        )
        self.sod_policies.create_draft(
            self.sod_policy, foundation_repository=self.foundation_repo,
            actor_id="EMP-PREPARER",
        )
        self.sod_policies.approve(
            "SOD-D09-E2E", "1.0",
            foundation_repository=self.foundation_repo, owner_id="OWNER",
            evidence_integrity_verifier=self.app.evidence_integrity_verifier,
        )

    def _register_candidate_evidence(self):
        self.app.evidence.register(
            evidence_id="EV-D09-CANDIDATE-IDENTITY",
            resource_type="employee", resource_id="EMP-CANDIDATE",
            filename="identity-assignment-review.pdf",
            declared_media_type="application/pdf",
            content=b"verified candidate identity and assignment evidence",
            uploaded_by="EMP-CANDIDATE",
        )
        self.app.evidence.verify_integrity("EV-D09-CANDIDATE-IDENTITY")
        self.app.evidence.register(
            evidence_id="EV-D09-CANDIDATE-SOD",
            resource_type="employee", resource_id="EMP-CANDIDATE",
            filename="sod-assessment.json",
            declared_media_type=SOD_EVIDENCE_MEDIA_TYPE,
            content=b'{"assessment":"no configured incompatible active roles"}',
            uploaded_by="EMP-CANDIDATE",
        )
        self.app.evidence.verify_integrity("EV-D09-CANDIDATE-SOD")

    def _approved_taxonomy(self):
        definitions = tuple(
            CompetencyDefinition(
                competency_id=competency_id,
                taxonomy_id="D09-COMPETENCIES",
                taxonomy_version="1.0.0",
                name=name, family="commercial",
                definition=definition,
                evidence_criteria=("Current independently verified proficiency evidence",),
                owner_department_id="DEP-005",
                status=TaxonomyStatus.APPROVED,
                approved_by="OWNER", approved_at=NOW,
                approval_evidence_ref="evidence://D09-COMPETENCY-TAXONOMY",
            )
            for competency_id, name, definition in (
                ("business_operations", "Business Operations", "Plan and operate commercial business activities"),
                ("service_delivery", "Service Delivery", "Coordinate and control service delivery work"),
            )
        )
        return CompetencyTaxonomy(
            taxonomy_id="D09-COMPETENCIES", version="1.0.0",
            owner_department_id="DEP-005", definitions=definitions,
            status=TaxonomyStatus.APPROVED,
            approved_by="OWNER", approved_at=NOW,
            approval_evidence_ref="evidence://D09-COMPETENCY-TAXONOMY",
        )

    def _create_human_profile(self):
        profile = HumanTalentProfile(
            employee_id="EMP-CANDIDATE", scope=Scope("G-1"),
            employment_status=EmploymentStatus.ACTIVE,
            competencies=(CompetencyEvidence(
                competency_id="business_operations",
                proficiency=ProficiencyLevel.ADVANCED,
                source=EvidenceSource.ASSESSMENT,
                status=EvidenceStatus.VERIFIED,
                evidence_refs=("evidence://hr/business-operations-assessment",),
                assessor_ref="EMP-006",
                verified_at="2026-11-30T10:00:00+00:00",
                review_at="2027-06-01T00:00:00+00:00",
            ),),
            qualifications=(), experience=(),
            capacity=CapacitySnapshot(
                period_start="2026-12-01T00:00:00+00:00",
                period_end="2027-01-01T00:00:00+00:00",
                available_hours=40, allocated_hours=0, reserved_hours=0,
                updated_at=NOW,
            ),
            version=1, updated_at=NOW,
        )
        self.human_profiles.create(profile)

    def test_full_company_factory_to_d09_ai_agent_fit_keeps_principal_and_evaluation_evidence_separate(self):
        self.app.create_employee(
            "EMP-AGENT-CANDIDATE", "D09 AI Agent Candidate",
            workforce_type="virtual_agent",
        )
        self.app.create_identity(
            "IDENTITY-AGENT-CANDIDATE", "EMP-AGENT-CANDIDATE",
            principal_type="virtual_agent", status="active",
        )
        self.app.create_assignment(
            "ASSIGN-AGENT-BUSINESS-LEAD", "EMP-AGENT-CANDIDATE",
            "ROLE-BUSINESS-LEAD-CANDIDATE",
            Scope("G-1", company_id="CO-1", business_id="BUS-1"),
            status=AssignmentStatus.ASSIGNED,
        )
        self.app.evidence.register(
            evidence_id="EV-D09-AGENT-IDENTITY",
            resource_type="employee", resource_id="EMP-AGENT-CANDIDATE",
            filename="agent-identity-assignment-review.pdf",
            declared_media_type="application/pdf",
            content=b"verified AI-agent principal and exact Company assignment",
            uploaded_by="EMP-AGENT-CANDIDATE",
        )
        self.app.evidence.verify_integrity("EV-D09-AGENT-IDENTITY")
        self.app.evidence.register(
            evidence_id="EV-D09-AGENT-SOD",
            resource_type="employee", resource_id="EMP-AGENT-CANDIDATE",
            filename="agent-sod-assessment.json",
            declared_media_type=SOD_EVIDENCE_MEDIA_TYPE,
            content=b'{"assessment":"no configured incompatible active roles"}',
            uploaded_by="EMP-AGENT-CANDIDATE",
        )
        self.app.evidence.verify_integrity("EV-D09-AGENT-SOD")

        agent_profile = AgentCapabilityProfile(
            employee_id="EMP-AGENT-CANDIDATE",
            principal_ref="principal:IDENTITY-AGENT-CANDIDATE",
            scope=Scope("G-1"),
            status=AgentCapabilityStatus.ACTIVE,
            capability_evidence=(AgentCapabilityEvidence(
                capability_id="commercial_qualification",
                evaluation_suite_ref="suite:commercial-qualification@1",
                evaluation_run_ref="run:commercial-qualification:agent-1",
                evidence_refs=("evidence://agent/commercial-qualification",),
                status=AgentEvidenceStatus.VERIFIED,
                evaluated_at="2026-11-30T10:00:00+00:00",
                expires_at="2027-06-01T00:00:00+00:00",
            ),),
            tool_evidence=(),
            competencies=(AgentCompetencyEvidence(
                competency_id="business_operations",
                proficiency=ProficiencyLevel.ADVANCED,
                evaluation_suite_ref="suite:business-operations@1",
                evaluation_run_ref="run:business-operations:agent-1",
                evidence_refs=("evidence://agent/business-operations",),
                status=AgentEvidenceStatus.VERIFIED,
                evaluated_at="2026-11-30T10:00:00+00:00",
                expires_at="2027-06-01T00:00:00+00:00",
            ),),
            supported_locales=("en",),
            max_concurrent_tasks=3,
            last_evaluated_at="2026-11-30T10:00:00+00:00",
            updated_at=NOW,
            version=1,
        )
        self.agent_profiles.create(agent_profile)
        before = (
            len(self.foundation_repo.employees),
            len(self.foundation_repo.assignments),
            len(self.foundation_repo.identities),
            len(self.foundation_repo.role_permissions),
            self.agent_profiles.active_task_count(
                "EMP-AGENT-CANDIDATE", Scope("G-1"),
            ),
        )
        result = self.assessment_service.assess(
            assessment_id="FIT-CF-D09-AGENT-E2E",
            preparation_id="CWFP-D09-E2E",
            role_title="Business Lead",
            employee_id="EMP-AGENT-CANDIDATE",
            candidate_kind=CandidateKind.AI_AGENT,
            taxonomy_id="D09-COMPETENCIES",
            foundation_evidence_ref="evidence://EV-D09-AGENT-IDENTITY",
            actor_id="EMP-006",
            created_at=NOW,
            now=datetime.fromisoformat(NOW),
        )
        self.assertEqual(result.status, FitStatus.CAPABILITY_FIT_ONLY, result.reason_codes)
        self.assertEqual(result.candidate_kind, CandidateKind.AI_AGENT)
        self.assertEqual(result.principal_ref, "principal:IDENTITY-AGENT-CANDIDATE")
        self.assertEqual(result.profile_version, 1)
        self.assertIn("evidence://EV-D09-AGENT-SOD", result.evidence_refs)
        self.assertIn(
            "foundation-sod-policy://SOD-D09-E2E@1.0",
            result.evidence_refs,
        )
        self.assertIn(
            "evidence://agent/business-operations",
            result.evidence_refs,
        )
        self.assertEqual(
            self.assessments.get("FIT-CF-D09-AGENT-E2E"),
            result,
        )
        audit_events = self.foundation_repo.list_audit_events(
            resource_type="company_workforce_fit_assessment",
            resource_id="FIT-CF-D09-AGENT-E2E",
        )
        self.assertEqual(1, len(audit_events))
        audit_event = audit_events[0]
        self.assertEqual(
            (
                "audit:company-factory-workforce-fit:FIT-CF-D09-AGENT-E2E",
                "EMP-006", "company_factory.workforce_fit.assess",
                "company_workforce_fit_assessment", "FIT-CF-D09-AGENT-E2E",
                "business:BUS-1", result.status.value,
                ";".join(result.reason_codes), NOW,
            ),
            (
                audit_event.event_id, audit_event.actor_id, audit_event.action,
                audit_event.resource_type, audit_event.resource_id,
                audit_event.scope_key, audit_event.outcome,
                audit_event.reason, audit_event.occurred_at,
            ),
        )
        after = (
            len(self.foundation_repo.employees),
            len(self.foundation_repo.assignments),
            len(self.foundation_repo.identities),
            len(self.foundation_repo.role_permissions),
            self.agent_profiles.active_task_count(
                "EMP-AGENT-CANDIDATE", Scope("G-1"),
            ),
        )
        self.assertEqual(before, after)

    def test_full_company_factory_to_d09_fit_assessment_persists_exact_source_and_policy_chain(self):
        before = (
            len(self.foundation_repo.employees),
            len(self.foundation_repo.assignments),
            len(self.foundation_repo.identities),
            len(self.foundation_repo.role_permissions),
        )
        result = self.assessment_service.assess(
            assessment_id="FIT-CF-D09-E2E",
            preparation_id="CWFP-D09-E2E",
            role_title="Business Lead",
            employee_id="EMP-CANDIDATE",
            candidate_kind=CandidateKind.HUMAN,
            taxonomy_id="D09-COMPETENCIES",
            foundation_evidence_ref="evidence://EV-D09-CANDIDATE-IDENTITY",
            actor_id="EMP-006",
            created_at=NOW,
            now=datetime.fromisoformat(NOW),
        )
        self.assertEqual(result.status, FitStatus.CAPABILITY_FIT_ONLY, result.reason_codes)
        self.assertEqual(result.preparation_id, "CWFP-D09-E2E")
        self.assertEqual(result.role_title, "Business Lead")
        self.assertEqual(result.taxonomy_id, "D09-COMPETENCIES")
        self.assertEqual(result.taxonomy_version, "1.0.0")
        self.assertIn("evidence://EV-D09-CANDIDATE-SOD", result.evidence_refs)
        self.assertIn(
            "foundation-sod-policy://SOD-D09-E2E@1.0",
            result.evidence_refs,
        )
        self.assertEqual(result.role_assignment_ref, "ASSIGN-BUSINESS-LEAD-CANDIDATE")
        self.assertEqual(self.assessments.get("FIT-CF-D09-E2E"), result)
        audit_events = self.foundation_repo.list_audit_events(
            resource_type="company_workforce_fit_assessment",
            resource_id="FIT-CF-D09-E2E",
        )
        self.assertEqual(1, len(audit_events))
        audit_event = audit_events[0]
        self.assertEqual(
            (
                "audit:company-factory-workforce-fit:FIT-CF-D09-E2E",
                "EMP-006", "company_factory.workforce_fit.assess",
                "company_workforce_fit_assessment", "FIT-CF-D09-E2E",
                "business:BUS-1", result.status.value,
                ";".join(result.reason_codes), NOW,
            ),
            (
                audit_event.event_id, audit_event.actor_id, audit_event.action,
                audit_event.resource_type, audit_event.resource_id,
                audit_event.scope_key, audit_event.outcome,
                audit_event.reason, audit_event.occurred_at,
            ),
        )
        after = (
            len(self.foundation_repo.employees),
            len(self.foundation_repo.assignments),
            len(self.foundation_repo.identities),
            len(self.foundation_repo.role_permissions),
        )
        self.assertEqual(before, after)


    def test_full_company_factory_d09_fit_audit_rejection_rolls_back_assessment(self):
        original_append = self.foundation_repo.append_audit
        def reject_append(event):
            raise RuntimeError("simulated Foundation fit-audit append rejection")
        self.foundation_repo.append_audit = reject_append
        with self.assertRaisesRegex(RuntimeError, "append rejection"):
            self.assessment_service.assess(
                assessment_id="FIT-CF-D09-AUDIT-REJECT",
                preparation_id="CWFP-D09-E2E",
                role_title="Business Lead",
                employee_id="EMP-CANDIDATE",
                candidate_kind=CandidateKind.HUMAN,
                taxonomy_id="D09-COMPETENCIES",
                foundation_evidence_ref="evidence://EV-D09-CANDIDATE-IDENTITY",
                actor_id="EMP-006",
                created_at=NOW,
            )
        self.foundation_repo.append_audit = original_append
        with self.assertRaises(KeyError):
            self.assessments.get("FIT-CF-D09-AUDIT-REJECT")
        self.assertEqual((), self.foundation_repo.list_audit_events(
            resource_type="company_workforce_fit_assessment",
            resource_id="FIT-CF-D09-AUDIT-REJECT",
        ))



    def test_full_company_factory_d09_fit_audit_append_then_error_rolls_back_assessment(self):
        original_append = self.foundation_repo.append_audit
        def append_then_raise(event):
            original_append(event)
            raise RuntimeError("simulated Foundation fit-audit failure after append")
        self.foundation_repo.append_audit = append_then_raise
        with self.assertRaisesRegex(RuntimeError, "failure after append"):
            self.assessment_service.assess(
                assessment_id="FIT-CF-D09-AUDIT-APPEND-ERROR",
                preparation_id="CWFP-D09-E2E",
                role_title="Business Lead",
                employee_id="EMP-CANDIDATE",
                candidate_kind=CandidateKind.HUMAN,
                taxonomy_id="D09-COMPETENCIES",
                foundation_evidence_ref="evidence://EV-D09-CANDIDATE-IDENTITY",
                actor_id="EMP-006",
                created_at=NOW,
            )
        self.foundation_repo.append_audit = original_append
        with self.assertRaises(KeyError):
            self.assessments.get("FIT-CF-D09-AUDIT-APPEND-ERROR")
        self.assertEqual((), self.foundation_repo.list_audit_events(
            resource_type="company_workforce_fit_assessment",
            resource_id="FIT-CF-D09-AUDIT-APPEND-ERROR",
        ))



if __name__ == "__main__":
    unittest.main()
