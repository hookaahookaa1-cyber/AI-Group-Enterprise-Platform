import sqlite3
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch

from group_foundation.models import Scope
from group_operating_systems.workforce.company_factory_fit_service import (
    CompanyFactoryWorkforceFitAssessmentService,
)
from group_operating_systems.workforce.fit_assessment import (
    CandidateKind, FitStatus, WorkforceFitAssessmentError,
)


class FoundationRepository:
    def __init__(self, connection):
        self.connection = connection
        self.audit_events = []
        self.transaction_count = 0

    @contextmanager
    def transaction(self):
        self.transaction_count += 1
        yield

    def append_audit(self, event):
        self.audit_events.append(event)


class PreparationRepository:
    def __init__(self, connection, preparation):
        self.connection = connection
        self.preparation = preparation

    def get(self, preparation_id):
        if preparation_id != self.preparation.preparation_id:
            raise KeyError(preparation_id)
        return self.preparation


class TaxonomyRepository:
    def __init__(self, connection, taxonomy=None):
        self.connection = connection
        self.taxonomy = taxonomy
        self.calls = []

    def get_latest_approved(self, taxonomy_id):
        self.calls.append(taxonomy_id)
        if self.taxonomy is None:
            raise RuntimeError("latest taxonomy is not approved")
        return self.taxonomy


class ProfileRepository:
    def __init__(self, connection, profile):
        self.connection = connection
        self.profile = profile
        self.calls = []

    def get(self, employee_id):
        self.calls.append(employee_id)
        if employee_id != self.profile.employee_id:
            raise KeyError(employee_id)
        return self.profile


class CandidateVerifier:
    def __init__(self, repository):
        self.repository = repository
        self.calls = []

    def verify(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(employee_id=kwargs["employee_id"], evidence_ref=kwargs["evidence_ref"])


class FreshnessVerifier:
    def __init__(self, connection):
        self.connection = connection


class WorkloadReader:
    def __init__(self, connection):
        self.connection = connection


class AssessmentRepository:
    def __init__(self, connection):
        self.connection = connection
        self.records = []

    def create(self, assessment):
        if any(item.assessment_id == assessment.assessment_id for item in self.records):
            raise RuntimeError("duplicate")
        self.records.append(assessment)


class Authorizer:
    def __init__(self, repository):
        self.repository = repository
        self.calls = []

    def require_authorized_planner(self, actor_id, *, group_id, owner_employee_ids):
        self.calls.append((actor_id, group_id, owner_employee_ids))


class CompanyFactoryWorkforceFitServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = FoundationRepository(self.connection)
        self.foundation = SimpleNamespace(
            repository=self.repository,
            access=SimpleNamespace(_owner_employee_ids=lambda: frozenset({"EMP-OWNER"})),
        )
        self.role = SimpleNamespace(role_title="Market Analyst")
        self.preparation = SimpleNamespace(
            preparation_id="PREP-1", group_id="GROUP-1",
            company_id="COMPANY-1", business_id="BUSINESS-1",
            roles=(self.role,),
        )
        self.preparations = PreparationRepository(self.connection, self.preparation)
        self.taxonomy = SimpleNamespace(taxonomy_id="D09-COMPETENCIES", version="1.0.0")
        self.taxonomies = TaxonomyRepository(self.connection, self.taxonomy)
        self.human_profile = SimpleNamespace(employee_id="EMP-1")
        self.agent_profile = SimpleNamespace(employee_id="AGENT-1")
        self.human_profiles = ProfileRepository(self.connection, self.human_profile)
        self.agent_profiles = ProfileRepository(self.connection, self.agent_profile)
        self.candidate_verifier = CandidateVerifier(self.repository)
        self.freshness = FreshnessVerifier(self.connection)
        self.workload = WorkloadReader(self.connection)
        self.assessments = AssessmentRepository(self.connection)
        self.authorizer = Authorizer(self.repository)
        self.service = CompanyFactoryWorkforceFitAssessmentService(
            foundation_application=self.foundation,
            preparation_repository=self.preparations,
            human_profile_repository=self.human_profiles,
            agent_profile_repository=self.agent_profiles,
            taxonomy_repository=self.taxonomies,
            candidate_verifier=self.candidate_verifier,
            freshness_verifier=self.freshness,
            workload_reader=self.workload,
            assessment_repository=self.assessments,
            authorizer=self.authorizer,
        )
        self.result = SimpleNamespace(
            assessment_id="FIT-1", status=FitStatus.CAPABILITY_FIT_ONLY,
            reason_codes=(), employee_id="EMP-1",
        )

    def tearDown(self):
        self.connection.close()

    def request(self, **overrides):
        args = dict(
            assessment_id="FIT-1", preparation_id="PREP-1",
            role_title="Market Analyst", employee_id="EMP-1",
            candidate_kind=CandidateKind.HUMAN, taxonomy_id="D09-COMPETENCIES",
            foundation_evidence_ref="evidence://employee/fit",
            actor_id="EMP-D09", created_at="2026-12-01T10:00:00+00:00",
        )
        args.update(overrides)
        return args

    def test_assessment_composes_all_gates_and_persists_snapshot_and_audit(self):
        with patch(
            "group_operating_systems.workforce.company_factory_fit_service.assess_workforce_candidate",
            return_value=self.result,
        ) as assess:
            result = self.service.assess(**self.request())
        self.assertIs(result, self.result)
        self.assertEqual(self.human_profiles.calls, ["EMP-1"])
        self.assertEqual(self.authorizer.calls, [("EMP-D09", "GROUP-1", frozenset({"EMP-OWNER"}))])
        self.assertEqual(self.candidate_verifier.calls[0]["scope"], Scope(
            "GROUP-1", company_id="COMPANY-1", business_id="BUSINESS-1",
        ))
        self.assertEqual(len(self.assessments.records), 1)
        self.assertEqual(len(self.repository.audit_events), 1)
        self.assertEqual(self.repository.audit_events[0].resource_id, "FIT-1")
        self.assertEqual(self.repository.transaction_count, 1)
        self.assertIs(assess.call_args.kwargs["freshness_verifier"], self.freshness)
        self.assertIs(assess.call_args.kwargs["workload_reader"], self.workload)

    def test_agent_candidate_uses_only_agent_profile_repository(self):
        with patch(
            "group_operating_systems.workforce.company_factory_fit_service.assess_workforce_candidate",
            return_value=self.result,
        ):
            self.service.assess(**self.request(
                employee_id="AGENT-1", candidate_kind=CandidateKind.AI_AGENT,
            ))
        self.assertEqual(self.agent_profiles.calls, ["AGENT-1"])
        self.assertEqual(self.human_profiles.calls, [])

    def test_missing_latest_approved_taxonomy_fails_closed_before_candidate_check(self):
        self.taxonomies.taxonomy = None
        with self.assertRaisesRegex(WorkforceFitAssessmentError, "latest APPROVED"):
            self.service.assess(**self.request())
        self.assertEqual(self.candidate_verifier.calls, [])
        self.assertEqual(self.assessments.records, [])
        self.assertEqual(self.repository.audit_events, [])

    def test_unknown_prepared_role_fails_before_candidate_or_assessment(self):
        with self.assertRaises(WorkforceFitAssessmentError):
            self.service.assess(**self.request(role_title="Unknown role"))
        self.assertEqual(self.candidate_verifier.calls, [])
        self.assertEqual(self.assessments.records, [])
        self.assertEqual(self.repository.audit_events, [])

    def test_assessment_failure_creates_no_snapshot_or_audit(self):
        with patch(
            "group_operating_systems.workforce.company_factory_fit_service.assess_workforce_candidate",
            side_effect=WorkforceFitAssessmentError("stale source"),
        ):
            with self.assertRaises(WorkforceFitAssessmentError):
                self.service.assess(**self.request())
        self.assertEqual(self.assessments.records, [])
        self.assertEqual(self.repository.audit_events, [])

    def test_snapshot_persistence_failure_does_not_append_audit(self):
        self.assessments.create = lambda _assessment: (_ for _ in ()).throw(RuntimeError("duplicate"))
        with patch(
            "group_operating_systems.workforce.company_factory_fit_service.assess_workforce_candidate",
            return_value=self.result,
        ):
            with self.assertRaisesRegex(RuntimeError, "duplicate"):
                self.service.assess(**self.request())
        self.assertEqual(self.repository.audit_events, [])

    def test_all_dependencies_must_share_the_foundation_connection(self):
        other = sqlite3.connect(":memory:")
        try:
            with self.assertRaises(ValueError):
                CompanyFactoryWorkforceFitAssessmentService(
                    foundation_application=self.foundation,
                    preparation_repository=self.preparations,
                    human_profile_repository=self.human_profiles,
                    agent_profile_repository=self.agent_profiles,
                    taxonomy_repository=self.taxonomies,
                    candidate_verifier=self.candidate_verifier,
                    freshness_verifier=FreshnessVerifier(other),
                    workload_reader=self.workload,
                    assessment_repository=self.assessments,
                    authorizer=self.authorizer,
                )
        finally:
            other.close()


if __name__ == "__main__":
    unittest.main()
