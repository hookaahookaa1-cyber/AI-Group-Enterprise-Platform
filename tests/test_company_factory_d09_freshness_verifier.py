import sqlite3
import unittest
from types import SimpleNamespace

from group_foundation.models import Scope
from group_operating_systems.hr.models import (
    CapacitySnapshot, EmploymentStatus, HumanTalentProfile,
)
from group_operating_systems.workforce.company_factory_fit_freshness import (
    CompanyFactoryWorkforceFitFreshnessVerifier,
)
from group_operating_systems.workforce.fit_assessment import WorkforceFitAssessmentError
from group_operating_systems.strategy.company_factory_owner_decision import (
    COMPANY_FACTORY_OWNER_DECISION_ACTION, COMPANY_FACTORY_NEXT_STAGE,
)


NOW = "2026-12-01T10:00:00+00:00"


class Repository:
    def __init__(self, connection):
        self.connection = connection


class SourceChain(Repository):
    def __init__(self, connection, preflight, readiness):
        super().__init__(connection)
        self.preflight = preflight
        self.readiness = readiness
        self.stale = False

    def verify(self, preflight_id):
        if self.stale:
            raise RuntimeError("source superseded")
        if preflight_id != self.preflight.preflight_id:
            raise KeyError(preflight_id)
        return self.preflight, self.readiness


class PreparationRepository(Repository):
    def __init__(self, connection, record):
        super().__init__(connection)
        self.record = record

    def get(self, preparation_id):
        if preparation_id != self.record.preparation_id:
            raise KeyError(preparation_id)
        return self.record


class DecisionRepository(Repository):
    def __init__(self, connection, decision):
        super().__init__(connection)
        self.decision = decision

    def get(self, decision_id):
        if decision_id != self.decision.decision_id:
            raise KeyError(decision_id)
        return self.decision

    def get_for_request(self, request_id):
        if request_id != self.decision.approval_request_id:
            raise KeyError(request_id)
        return self.decision


class ProfileRepository(Repository):
    def __init__(self, connection, profile):
        super().__init__(connection)
        self.profile = profile

    def get(self, employee_id):
        if employee_id != self.profile.employee_id:
            raise KeyError(employee_id)
        return self.profile


class FoundationAccess:
    def _active_authority_rule(self, action, scope_key):
        if action != COMPANY_FACTORY_OWNER_DECISION_ACTION or scope_key != "business:BUSINESS-1":
            raise PermissionError("wrong authority scope")
        return SimpleNamespace(independent_review_required=True)


class CompanyFactoryWorkforceFitFreshnessTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.preparation = SimpleNamespace(
            preparation_id="PREP-1", owner_decision_id="DEC-1",
            preflight_id="PF-1", blueprint_id="BP-1", blueprint_version=2,
            operating_plan_id="OP-1", provisioning_id="PROV-1",
            role_package_set_id="RPS-1", workflow_spec_set_id="WSS-1",
            environment_plan_id="ENV-1", readiness_assessment_set_id="RAS-1",
            readiness_assessment_version=4, group_id="GROUP-1",
            company_id="COMPANY-1", business_id="BUSINESS-1",
        )
        self.preflight = SimpleNamespace(
            preflight_id="PF-1", blueprint_id="BP-1", blueprint_version=2,
            operating_plan_id="OP-1", provisioning_id="PROV-1",
            role_package_set_id="RPS-1", workflow_spec_set_id="WSS-1",
            environment_plan_id="ENV-1", readiness_assessment_set_id="RAS-1",
        )
        self.readiness = SimpleNamespace(
            assessment_set_id="RAS-1", assessment_version=4,
        )
        self.decision = SimpleNamespace(
            decision_id="DEC-1", approval_request_id="REQ-1",
            preflight_id="PF-1", blueprint_id="BP-1", blueprint_version=2,
            operating_plan_id="OP-1", provisioning_id="PROV-1",
            role_package_set_id="RPS-1", workflow_spec_set_id="WSS-1",
            environment_plan_id="ENV-1", readiness_assessment_set_id="RAS-1",
            readiness_assessment_version=4, group_id="GROUP-1",
            company_id="COMPANY-1", business_id="BUSINESS-1",
            authorized_next_stage=COMPANY_FACTORY_NEXT_STAGE,
            requester_id="EMP-REQUESTER", preparer_id="EMP-PREPARER",
        )
        self.request = SimpleNamespace(
            request_id="REQ-1", action=COMPANY_FACTORY_OWNER_DECISION_ACTION,
            status="approved", scope_key="business:BUSINESS-1",
            requester_id="EMP-REQUESTER", preparer_id="EMP-PREPARER",
            reviewer_id="EMP-REVIEWER", approver_id="EMP-OWNER",
        )
        self.approval = SimpleNamespace(
            approved=True, approver_id="EMP-OWNER", reviewer_id="EMP-REVIEWER",
        )
        self.profile = HumanTalentProfile(
            employee_id="EMP-CANDIDATE", scope=Scope("GROUP-1"),
            employment_status=EmploymentStatus.ACTIVE, competencies=(),
            qualifications=(), experience=(),
            capacity=CapacitySnapshot(
                period_start="2026-12-01T00:00:00+00:00",
                period_end="2026-12-08T00:00:00+00:00",
                available_hours=40, allocated_hours=4, reserved_hours=0,
                updated_at=NOW,
            ),
            version=3, updated_at=NOW,
        )
        self.foundation_repository = SimpleNamespace(
            connection=self.connection,
            approval_requests={"REQ-1": self.request},
            approvals={"approval:REQ-1": self.approval},
            businesses={"BUSINESS-1": SimpleNamespace(
                group_id="GROUP-1", company_id="COMPANY-1",
            )},
        )
        self.foundation = SimpleNamespace(
            repository=self.foundation_repository, access=FoundationAccess(),
        )
        self.source_chain = SourceChain(self.connection, self.preflight, self.readiness)
        self.preparations = PreparationRepository(self.connection, self.preparation)
        self.decisions = DecisionRepository(self.connection, self.decision)
        self.human_profiles = ProfileRepository(self.connection, self.profile)
        self.agent_profiles = ProfileRepository(self.connection, self.profile)
        self.verifier = CompanyFactoryWorkforceFitFreshnessVerifier(
            foundation_application=self.foundation,
            source_chain=self.source_chain,
            decision_repository=self.decisions,
            preparation_repository=self.preparations,
            human_profile_repository=self.human_profiles,
            agent_profile_repository=self.agent_profiles,
        )

    def tearDown(self):
        self.connection.close()

    def test_exact_latest_source_chain_owner_approval_and_profile_pass(self):
        self.verifier.assert_current(preparation=self.preparation, profile=self.profile)

    def test_superseded_source_chain_fails_closed(self):
        self.source_chain.stale = True
        with self.assertRaises(WorkforceFitAssessmentError):
            self.verifier.assert_current(preparation=self.preparation, profile=self.profile)

    def test_superseded_preparation_fails_closed(self):
        self.preparations.record = SimpleNamespace(**{
            **self.preparation.__dict__, "blueprint_version": 3,
        })
        with self.assertRaises(WorkforceFitAssessmentError):
            self.verifier.assert_current(preparation=self.preparation, profile=self.profile)

    def test_superseded_profile_fails_closed(self):
        self.human_profiles.profile = HumanTalentProfile(
            employee_id="EMP-CANDIDATE", scope=Scope("GROUP-1"),
            employment_status=EmploymentStatus.ACTIVE, competencies=(),
            qualifications=(), experience=(),
            capacity=self.profile.capacity, version=4, updated_at=NOW,
        )
        with self.assertRaises(WorkforceFitAssessmentError):
            self.verifier.assert_current(preparation=self.preparation, profile=self.profile)

    def test_non_approved_owner_request_fails_closed(self):
        self.request.status = "submitted"
        with self.assertRaises(WorkforceFitAssessmentError):
            self.verifier.assert_current(preparation=self.preparation, profile=self.profile)

    def test_colliding_approval_participants_fail_closed(self):
        self.request.approver_id = self.request.reviewer_id
        with self.assertRaises(WorkforceFitAssessmentError):
            self.verifier.assert_current(preparation=self.preparation, profile=self.profile)

    def test_shared_foundation_connection_is_mandatory(self):
        other = sqlite3.connect(":memory:")
        try:
            with self.assertRaises(ValueError):
                CompanyFactoryWorkforceFitFreshnessVerifier(
                    foundation_application=self.foundation,
                    source_chain=self.source_chain,
                    decision_repository=self.decisions,
                    preparation_repository=self.preparations,
                    human_profile_repository=ProfileRepository(other, self.profile),
                    agent_profile_repository=self.agent_profiles,
                )
        finally:
            other.close()


if __name__ == "__main__":
    unittest.main()
