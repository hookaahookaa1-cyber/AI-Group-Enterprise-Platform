import sqlite3
import unittest
from datetime import datetime, timezone
from dataclasses import replace
from types import SimpleNamespace

from group_foundation.models import Scope
from group_operating_systems.hr.repository import SQLiteHumanTalentProfileRepository
from group_operating_systems.hr.models import (
    CapacitySnapshot, CompetencyEvidence, EmploymentStatus, EvidenceSource,
    EvidenceStatus, ExperienceEvidence, HumanTalentProfile, QualificationEvidence,
)
from group_operating_systems.workforce.competency import ProficiencyLevel
from group_operating_systems.workforce.competency_taxonomy import (
    CompetencyDefinition, CompetencyTaxonomy, TaxonomyStatus,
)
from group_operating_systems.workforce.agent_repository import SQLiteAgentCapabilityRepository
from group_operating_systems.workforce.agent_models import (
    AgentCapabilityEvidence, AgentCapabilityProfile, AgentCapabilityStatus,
    AgentCompetencyEvidence, AgentEvidenceStatus, AgentToolEvidence,
)
from group_operating_systems.workforce.fit_assessment import (
    CandidateKind, FitStatus, FoundationCandidateVerification,
    SQLiteWorkforceFitAssessmentRepository, SQLiteWorkforceFitWorkloadReader,
    WorkforceFitAssessmentConflict, WorkforceFitAssessmentError,
    assess_workforce_candidate,
)
from group_operating_systems.strategy.company_factory_workforce_preparation import (
    CompanyWorkforceRolePreparation,
)


NOW = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
NOW_ISO = "2026-12-01T10:00:00+00:00"


def role(*, competency="competency.market_analysis", effort=4.0, slots=1, qualifications=(), experience=(), agent_capabilities=(), agent_tools=()):
    return CompanyWorkforceRolePreparation(
        role_title="Market Analyst",
        function="Commercial intelligence",
        purpose="Assess market opportunities",
        required_competencies=(competency,),
        required_competency_levels=((competency, ProficiencyLevel.INTERMEDIATE),),
        proposed_permission_refs=("permission://research.read",),
        proposed_tool_refs=("research.search@1.0.0",),
        accountable_workflow_steps=("market_scan:analyze",),
        accountable_data_domains=(),
        accountable_systems=(),
        accountable_integrations=(),
        accountable_interfaces=(),
        estimated_effort_hours=effort,
        required_concurrent_task_slots=slots,
        required_qualification_refs=qualifications,
        required_experience_months=experience,
        required_agent_capability_ids=agent_capabilities,
        required_agent_tool_refs=agent_tools,
    )


def preparation(selected_role):
    return SimpleNamespace(
        preparation_id="CWFP-1", owner_decision_id="OD-1", preflight_id="PF-1",
        blueprint_id="BP-1", blueprint_version=1, operating_plan_id="OP-1",
        provisioning_id="PROV-1", role_package_set_id="RPS-1",
        workflow_spec_set_id="WSS-1", environment_plan_id="ENV-1",
        readiness_assessment_set_id="RAS-1", readiness_assessment_version=1,
        group_id="GROUP-1", company_id="COMPANY-1", business_id="BUSINESS-1",
        roles=(selected_role,),
    )


def approved_taxonomy():
    definition = CompetencyDefinition(
        competency_id="competency.market_analysis",
        taxonomy_id="D09-COMPETENCIES",
        taxonomy_version="1.0.0",
        name="Market Analysis",
        family="commercial",
        definition="Analyze market structure and demand",
        evidence_criteria=("Verified assessment or evaluation evidence",),
        owner_department_id="D09",
        status=TaxonomyStatus.APPROVED,
        approved_by="OWNER-1",
        approved_at=NOW_ISO,
        approval_evidence_ref="evidence://d09/taxonomy-approval",
    )
    return CompetencyTaxonomy(
        taxonomy_id="D09-COMPETENCIES",
        version="1.0.0",
        owner_department_id="D09",
        definitions=(definition,),
        status=TaxonomyStatus.APPROVED,
        approved_by="OWNER-1",
        approved_at=NOW_ISO,
        approval_evidence_ref="evidence://d09/taxonomy-approval",
    )


def foundation(*, assigned=True, active=True, assigned_role_title="Market Analyst", separation_evidence_ref=None, separation_policy_ref=None):
    return FoundationCandidateVerification(
        employee_id="EMP-1",
        principal_ref="principal:employee-1",
        scope=Scope("GROUP-1", company_id="COMPANY-1", business_id="BUSINESS-1"),
        identity_verified=True,
        active=active,
        role_assignment_active=assigned,
        assigned_role_title=assigned_role_title if assigned else None,
        role_assignment_ref="assignment://EMP-1/market-analyst" if assigned else None,
        separation_of_duties_clear=True,
        evidence_ref="evidence://foundation/identity-and-assignment",
        separation_of_duties_evidence_ref=separation_evidence_ref,
        separation_of_duties_policy_ref=separation_policy_ref,
    )


def human_profile(*, status=EvidenceStatus.VERIFIED, review_at="2027-01-01T00:00:00+00:00", qualifications=(), experience=()):
    return HumanTalentProfile(
        employee_id="EMP-1",
        scope=Scope("GROUP-1"),
        employment_status=EmploymentStatus.ACTIVE,
        competencies=(
            CompetencyEvidence(
                competency_id="competency.market_analysis",
                proficiency=ProficiencyLevel.ADVANCED,
                source=EvidenceSource.ASSESSMENT,
                status=status,
                evidence_refs=("evidence://hr/assessment/1",),
                assessor_ref="EMP-HR-1" if status == EvidenceStatus.VERIFIED else None,
                verified_at="2026-11-01T00:00:00+00:00" if status == EvidenceStatus.VERIFIED else None,
                review_at=review_at,
            ),
        ),
        qualifications=qualifications,
        experience=experience,
        capacity=CapacitySnapshot(
            period_start="2026-12-01T00:00:00+00:00",
            period_end="2026-12-08T00:00:00+00:00",
            available_hours=40,
            allocated_hours=8,
            reserved_hours=0,
            updated_at=NOW_ISO,
        ),
        version=3,
        updated_at=NOW_ISO,
    )


def agent_profile(*, capability_status=AgentEvidenceStatus.VERIFIED, tool_status=AgentEvidenceStatus.VERIFIED, include_tool=True):
    return AgentCapabilityProfile(
        employee_id="EMP-1",
        principal_ref="principal:employee-1",
        scope=Scope("GROUP-1"),
        status=AgentCapabilityStatus.ACTIVE,
        capability_evidence=(
            AgentCapabilityEvidence(
                capability_id="market_research",
                evaluation_suite_ref="suite:market@1",
                evaluation_run_ref="run:market:1",
                evidence_refs=("evidence://agent/capability",),
                status=capability_status,
                evaluated_at="2026-11-01T00:00:00+00:00",
                expires_at="2027-01-01T00:00:00+00:00",
            ),
        ),
        tool_evidence=(
            AgentToolEvidence(
                tool_ref="research.search@1.0.0",
                evaluation_suite_ref="suite:tool-research@1",
                evaluation_run_ref="run:tool-research:1",
                evidence_refs=("evidence://agent/tool-research",),
                status=tool_status,
                evaluated_at="2026-11-01T00:00:00+00:00",
                expires_at="2027-01-01T00:00:00+00:00",
            ),
        ) if include_tool else (),
        competencies=(
            AgentCompetencyEvidence(
                competency_id="competency.market_analysis",
                proficiency=ProficiencyLevel.ADVANCED,
                evaluation_suite_ref="suite:market@1",
                evaluation_run_ref="run:market:1",
                evidence_refs=("evidence://agent/competency",),
                status=AgentEvidenceStatus.VERIFIED,
                evaluated_at="2026-11-01T00:00:00+00:00",
                expires_at="2027-01-01T00:00:00+00:00",
            ),
        ),
        supported_locales=("en",),
        max_concurrent_tasks=3,
        last_evaluated_at="2026-11-01T00:00:00+00:00",
        updated_at=NOW_ISO,
        version=2,
    )


class FakeWorkloadReader:
    def __init__(self, *, human_reserved_hours=0.0, agent_task_count=0):
        self.human_reserved_hours = human_reserved_hours
        self.agent_task_count = agent_task_count

    def active_human_reserved_hours(self, employee_id, profile):
        return self.human_reserved_hours

    def active_agent_task_count(self, employee_id, profile):
        return self.agent_task_count


class FreshnessVerifier:
    def __init__(self, stale=False):
        self.stale = stale

    def assert_current(self, *, preparation, profile):
        if self.stale:
            raise RuntimeError("source or profile snapshot was superseded")


class WorkforceFitAssessmentTests(unittest.TestCase):
    def evaluate(self, *, selected_role=None, taxonomy=None, verified=None, profile=None,
                 kind=CandidateKind.HUMAN, assigned=True, active=True,
                 foundation_sod_evidence_ref=None, foundation_sod_policy_ref=None,
                 workload_reader='default', **kwargs):
        selected_role = selected_role or role()
        return assess_workforce_candidate(
            assessment_id="FIT-1",
            preparation=preparation(selected_role),
            role=selected_role,
            taxonomy=taxonomy or approved_taxonomy(),
            foundation=foundation(
                assigned=assigned, active=active,
                separation_evidence_ref=foundation_sod_evidence_ref,
                separation_policy_ref=foundation_sod_policy_ref,
            ),
            profile=profile or human_profile(),
            candidate_kind=kind,
            freshness_verifier=FreshnessVerifier(),
            created_at=NOW_ISO,
            now=NOW,
            workload_reader=FakeWorkloadReader() if workload_reader == 'default' else workload_reader,
            **kwargs,
        )

    def test_approved_exact_canonical_human_evidence_is_capability_fit_only(self):
        result = self.evaluate()
        self.assertEqual(result.status, FitStatus.CAPABILITY_FIT_ONLY)
        self.assertEqual(result.matched_competencies, ("competency.market_analysis",))
        self.assertEqual(result.evidence_refs[:2], (
            "evidence://foundation/identity-and-assignment",
            "evidence://hr/assessment/1",
        ))

    def test_draft_taxonomy_fails_closed_without_synonym_inference(self):
        draft = CompetencyTaxonomy(
            taxonomy_id="D09-COMPETENCIES", version="1.0.0",
            owner_department_id="D09", definitions=(),
            status=TaxonomyStatus.DRAFT,
        )
        result = self.evaluate(taxonomy=draft)
        self.assertEqual(result.status, FitStatus.UNRESOLVED_COMPETENCY)
        self.assertEqual(result.unresolved_competencies, ("competency.market_analysis",))
        self.assertIn("competency_taxonomy_unresolved", result.reason_codes)

    def test_expired_human_evidence_does_not_match(self):
        result = self.evaluate(profile=human_profile(review_at="2026-11-30T00:00:00+00:00"))
        self.assertEqual(result.status, FitStatus.NOT_FIT)
        self.assertIn("verified_competency_or_proficiency_gap", result.reason_codes)

    def test_unverified_human_evidence_does_not_match(self):
        result = self.evaluate(profile=human_profile(status=EvidenceStatus.SELF_REPORTED))
        self.assertEqual(result.status, FitStatus.NOT_FIT)
        self.assertEqual(result.matched_competencies, ())

    def test_verified_current_qualification_and_experience_satisfy_human_requirements(self):
        qualification = QualificationEvidence(
            qualification_ref="cert:market-analysis@1.0.0",
            title="Market Analysis Certificate",
            issuer="Approved Institute",
            status=EvidenceStatus.VERIFIED,
            evidence_refs=("evidence://hr/qualification/market-analysis",),
            verified_by="EMP-HR-1",
            verified_at="2026-11-01T00:00:00+00:00",
            expires_at="2027-11-01T00:00:00+00:00",
        )
        experience = ExperienceEvidence(
            domain_id="industrial_market",
            months=36,
            status=EvidenceStatus.VERIFIED,
            evidence_refs=("evidence://hr/experience/industrial-market",),
            verified_by="EMP-HR-1",
            verified_at="2026-11-01T00:00:00+00:00",
            review_at="2027-01-01T00:00:00+00:00",
        )
        selected_role = role(
            qualifications=("cert:market-analysis@1.0.0",),
            experience=(("industrial_market", 24),),
        )
        result = self.evaluate(
            selected_role=selected_role,
            profile=human_profile(qualifications=(qualification,), experience=(experience,)),
        )
        self.assertEqual(result.status, FitStatus.CAPABILITY_FIT_ONLY)
        self.assertEqual(result.qualification_gaps, ())
        self.assertEqual(result.experience_gaps, ())
        self.assertIn("evidence://hr/qualification/market-analysis", result.evidence_refs)
        self.assertIn("evidence://hr/experience/industrial-market", result.evidence_refs)

    def test_missing_or_expired_qualification_fails_closed(self):
        selected_role = role(qualifications=("cert:market-analysis@1.0.0",))
        result = self.evaluate(selected_role=selected_role)
        self.assertEqual(result.status, FitStatus.NOT_FIT)
        self.assertEqual(result.qualification_gaps, ("cert:market-analysis@1.0.0",))
        self.assertIn("required_qualification_missing_expired_or_not_applicable", result.reason_codes)

    def test_expired_or_disputed_qualification_never_qualifies(self):
        selected_role = role(qualifications=("cert:market-analysis@1.0.0",))
        expired = QualificationEvidence(
            qualification_ref="cert:market-analysis@1.0.0",
            title="Market Analysis Certificate",
            issuer="Approved Institute",
            status=EvidenceStatus.EXPIRED,
            evidence_refs=("evidence://hr/qualification/expired",),
            verified_by="EMP-HR-1",
            verified_at="2026-11-01T00:00:00+00:00",
            expires_at="2026-11-30T00:00:00+00:00",
        )
        result = self.evaluate(
            selected_role=selected_role,
            profile=human_profile(qualifications=(expired,)),
        )
        self.assertEqual(result.qualification_gaps, ("cert:market-analysis@1.0.0",))
        self.assertEqual(result.status, FitStatus.NOT_FIT)

    def test_insufficient_or_wrong_domain_experience_fails_closed(self):
        experience = ExperienceEvidence(
            domain_id="general_operations",
            months=48,
            status=EvidenceStatus.VERIFIED,
            evidence_refs=("evidence://hr/experience/general",),
            verified_by="EMP-HR-1",
            verified_at="2026-11-01T00:00:00+00:00",
        )
        selected_role = role(experience=(("industrial_market", 24),))
        result = self.evaluate(
            selected_role=selected_role,
            profile=human_profile(experience=(experience,)),
        )
        self.assertEqual(result.status, FitStatus.NOT_FIT)
        self.assertEqual(result.experience_gaps, ("industrial_market",))
        self.assertIn("verified_experience_missing_expired_or_insufficient", result.reason_codes)

    def test_expired_experience_does_not_satisfy_minimum_months(self):
        experience = ExperienceEvidence(
            domain_id="industrial_market",
            months=60,
            status=EvidenceStatus.EXPIRED,
            evidence_refs=("evidence://hr/experience/expired",),
            verified_by="EMP-HR-1",
            verified_at="2026-01-01T00:00:00+00:00",
            review_at="2026-11-30T00:00:00+00:00",
        )
        selected_role = role(experience=(("industrial_market", 24),))
        result = self.evaluate(
            selected_role=selected_role,
            profile=human_profile(experience=(experience,)),
        )
        self.assertEqual(result.experience_gaps, ("industrial_market",))
        self.assertEqual(result.status, FitStatus.NOT_FIT)

    def test_agent_requires_exact_verified_capability_and_tool_version_evidence(self):
        selected_role = role(
            agent_capabilities=("market_research",),
            agent_tools=("research.search@1.0.0",),
        )
        result = self.evaluate(
            selected_role=selected_role,
            kind=CandidateKind.AI_AGENT,
            profile=agent_profile(),
            workload_reader=FakeWorkloadReader(),
        )
        self.assertEqual(result.status, FitStatus.CAPABILITY_FIT_ONLY)
        self.assertEqual(result.agent_capability_gaps, ())
        self.assertEqual(result.agent_tool_gaps, ())
        self.assertIn("evidence://agent/capability", result.evidence_refs)
        self.assertIn("suite:tool-research@1", result.evidence_refs)
        self.assertIn("run:tool-research:1", result.evidence_refs)

    def test_missing_or_expired_agent_capability_and_tool_evidence_fails_closed(self):
        selected_role = role(
            agent_capabilities=("market_research", "crm_automation"),
            agent_tools=("research.search@1.0.0", "crm.connector@2.0.0"),
        )
        result = self.evaluate(
            selected_role=selected_role,
            kind=CandidateKind.AI_AGENT,
            profile=agent_profile(capability_status=AgentEvidenceStatus.EXPIRED, tool_status=AgentEvidenceStatus.EXPIRED),
            workload_reader=FakeWorkloadReader(),
        )
        self.assertEqual(result.status, FitStatus.NOT_FIT)
        self.assertEqual(result.agent_capability_gaps, ("market_research", "crm_automation"))
        self.assertEqual(result.agent_tool_gaps, ("research.search@1.0.0", "crm.connector@2.0.0"))
        self.assertIn("required_agent_capability_not_verified", result.reason_codes)
        self.assertIn("required_agent_tool_version_not_verified", result.reason_codes)

    def test_agent_tool_requirement_never_matches_another_version(self):
        selected_role = role(agent_tools=("research.search@2.0.0",))
        result = self.evaluate(
            selected_role=selected_role,
            kind=CandidateKind.AI_AGENT,
            profile=agent_profile(),
            active_agent_task_count=0,
        )
        self.assertEqual(result.agent_tool_gaps, ("research.search@2.0.0",))
        self.assertEqual(result.status, FitStatus.NOT_FIT)

    def test_ai_agent_cannot_substitute_for_human_qualification_or_experience(self):
        selected_role = role(
            qualifications=("cert:market-analysis@1.0.0",),
            experience=(("industrial_market", 24),),
        )
        result = self.evaluate(
            selected_role=selected_role,
            kind=CandidateKind.AI_AGENT,
            profile=agent_profile(),
            active_agent_task_count=0,
        )
        self.assertEqual(result.status, FitStatus.NOT_FIT)
        self.assertEqual(result.qualification_gaps, ("cert:market-analysis@1.0.0",))
        self.assertEqual(result.experience_gaps, ("industrial_market",))

    def test_missing_company_role_assignment_is_explicitly_ineligible(self):
        result = self.evaluate(assigned=False)
        self.assertEqual(result.status, FitStatus.ASSIGNMENT_INELIGIBLE)
        self.assertIn("company_role_assignment_missing", result.reason_codes)

    def test_assignment_for_a_different_company_role_is_ineligible(self):
        result = assess_workforce_candidate(
            assessment_id="FIT-WRONG-ROLE",
            preparation=preparation(role()),
            role=role(),
            taxonomy=approved_taxonomy(),
            foundation=foundation(assigned_role_title="Procurement Lead"),
            profile=human_profile(),
            candidate_kind=CandidateKind.HUMAN,
            freshness_verifier=FreshnessVerifier(),
            created_at=NOW_ISO,
            now=NOW,
        )
        self.assertEqual(result.status, FitStatus.ASSIGNMENT_INELIGIBLE)
        self.assertIn("company_role_assignment_missing_or_wrong_role", result.reason_codes)

    def test_inactive_foundation_identity_is_not_fit(self):
        result = self.evaluate(active=False)
        self.assertEqual(result.status, FitStatus.NOT_FIT)
        self.assertIn("foundation_identity_inactive", result.reason_codes)

    def test_human_capacity_demand_missing_blocks_positive_fit(self):
        result = self.evaluate(selected_role=role(effort=None))
        self.assertEqual(result.status, FitStatus.NOT_FIT)
        self.assertIn("human_capacity_demand_unknown", result.reason_codes)

    def test_agent_evaluation_evidence_remains_separate(self):
        result = self.evaluate(
            kind=CandidateKind.AI_AGENT, profile=agent_profile(),
            workload_reader=FakeWorkloadReader(agent_task_count=1),
        )
        self.assertEqual(result.status, FitStatus.CAPABILITY_FIT_ONLY)
        self.assertIn("evidence://agent/competency", result.evidence_refs)
        self.assertIn("run:market:1", result.evidence_refs)

    def test_superseded_source_or_profile_is_rejected_before_assessment(self):
        selected_role = role()
        with self.assertRaisesRegex(RuntimeError, "superseded"):
            assess_workforce_candidate(
                assessment_id="FIT-STALE",
                preparation=preparation(selected_role),
                role=selected_role,
                taxonomy=approved_taxonomy(),
                foundation=foundation(),
                profile=human_profile(),
                candidate_kind=CandidateKind.HUMAN,
                freshness_verifier=FreshnessVerifier(stale=True),
                created_at=NOW_ISO,
                now=NOW,
            )

    def test_agent_profile_principal_must_match_foundation_identity(self):
        with self.assertRaisesRegex(RuntimeError, "principal binding differ"):
            assess_workforce_candidate(
                assessment_id="FIT-PRINCIPAL",
                preparation=preparation(role()),
                role=role(),
                taxonomy=approved_taxonomy(),
                foundation=replace(foundation(), principal_ref="principal:other"),
                profile=agent_profile(),
                candidate_kind=CandidateKind.AI_AGENT,
                freshness_verifier=FreshnessVerifier(),
                created_at=NOW_ISO,
                now=NOW,
                workload_reader=FakeWorkloadReader(),
            )

    def test_agent_unknown_workload_blocks_positive_fit(self):
        result = self.evaluate(
            kind=CandidateKind.AI_AGENT, profile=agent_profile(),
            workload_reader=None,
        )
        self.assertEqual(result.status, FitStatus.NOT_FIT)
        self.assertIn("agent_concurrency_demand_or_workload_unknown", result.reason_codes)

    def test_live_agent_workload_blocks_when_concurrency_would_be_exceeded(self):
        selected_role = role(slots=3)
        result = self.evaluate(
            selected_role=selected_role,
            kind=CandidateKind.AI_AGENT,
            profile=agent_profile(),
            workload_reader=FakeWorkloadReader(agent_task_count=1),
        )
        self.assertEqual(result.status, FitStatus.NOT_FIT)
        self.assertIn("agent_concurrency_capacity_insufficient", result.reason_codes)

    def test_invalid_live_agent_workload_fails_closed(self):
        with self.assertRaisesRegex(WorkforceFitAssessmentError, "non-negative integer"):
            self.evaluate(
                kind=CandidateKind.AI_AGENT,
                profile=agent_profile(),
                workload_reader=FakeWorkloadReader(agent_task_count=-1),
            )

    def test_human_live_reservations_reduce_capacity(self):
        result = self.evaluate(
            selected_role=role(effort=25.0),
            workload_reader=FakeWorkloadReader(human_reserved_hours=8.0),
        )
        self.assertEqual(result.status, FitStatus.NOT_FIT)
        self.assertIn("human_capacity_insufficient", result.reason_codes)

    def test_missing_live_human_workload_blocks_positive_fit(self):
        result = self.evaluate(workload_reader=None)
        self.assertEqual(result.status, FitStatus.NOT_FIT)
        self.assertIn("human_live_workload_unknown", result.reason_codes)

    def test_invalid_live_workload_values_fail_closed(self):
        with self.assertRaisesRegex(WorkforceFitAssessmentError, "finite and non-negative"):
            self.evaluate(workload_reader=FakeWorkloadReader(human_reserved_hours=-1))

    def test_sqlite_workload_reader_uses_live_shared_repositories_without_side_effects(self):
        connection = sqlite3.connect(":memory:")
        human_repository = SQLiteHumanTalentProfileRepository(connection)
        agent_repository = SQLiteAgentCapabilityRepository(connection)
        reader = SQLiteWorkforceFitWorkloadReader(
            human_profiles=human_repository, agent_profiles=agent_repository,
        )
        human = replace(human_profile(), version=1)
        agent = replace(agent_profile(), version=1)
        human_repository.create(human)
        agent_repository.create(agent)
        self.assertTrue(human_repository.reserve_capacity(
            employee_id="EMP-1", task_id="HR-ACTIVE-1", scope=Scope("GROUP-1"),
            effort_hours=8.0, updated_at=NOW_ISO,
        ))
        self.assertTrue(agent_repository.reserve_task_slot(
            employee_id="EMP-1", task_id="AGENT-ACTIVE-1", scope=Scope("GROUP-1"),
            updated_at=NOW_ISO,
        ))
        self.assertEqual(reader.active_human_reserved_hours("EMP-1", human), 8.0)
        self.assertEqual(reader.active_agent_task_count("EMP-1", agent), 1)
        self.assertEqual(agent_repository.active_task_count("EMP-1", Scope("GROUP-1")), 1)
        self.assertEqual(human_repository.active_reserved_hours("EMP-1", human), 8.0)
        connection.close()

    def test_sqlite_workload_reader_rejects_separate_repository_connections(self):
        human_connection = sqlite3.connect(":memory:")
        agent_connection = sqlite3.connect(":memory:")
        with self.assertRaisesRegex(ValueError, "share one transaction connection"):
            SQLiteWorkforceFitWorkloadReader(
                human_profiles=SQLiteHumanTalentProfileRepository(human_connection),
                agent_profiles=SQLiteAgentCapabilityRepository(agent_connection),
            )
        human_connection.close()
        agent_connection.close()

    def test_snapshot_repository_is_append_only_and_round_trips(self):
        result = self.evaluate()
        connection = sqlite3.connect(":memory:")
        repository = SQLiteWorkforceFitAssessmentRepository(connection)
        repository.create(result)
        connection.commit()
        self.assertEqual(repository.get("FIT-1"), result)
        with self.assertRaises(WorkforceFitAssessmentConflict):
            repository.create(result)
        connection.close()


    def test_separation_of_duties_evidence_is_included_in_immutable_snapshot(self):
        result = self.evaluate(
            foundation_sod_evidence_ref="evidence://foundation/sod-review",
            foundation_sod_policy_ref="foundation-sod-policy://SOD-POLICY@1.0",
        )
        self.assertIn("evidence://foundation/sod-review", result.evidence_refs)
        self.assertIn("foundation-sod-policy://SOD-POLICY@1.0", result.evidence_refs)
        connection = sqlite3.connect(":memory:")
        repository = SQLiteWorkforceFitAssessmentRepository(connection)
        repository.create(result)
        self.assertEqual(repository.get("FIT-1"), result)
        connection.close()


if __name__ == "__main__":
    unittest.main()
