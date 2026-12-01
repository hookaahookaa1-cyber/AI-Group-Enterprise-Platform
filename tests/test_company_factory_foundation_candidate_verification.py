import unittest

from group_foundation.models import (
    ApprovalAuthorityRule, ApprovalRequestStatus, Assignment, AssignmentStatus,
    AuthorityRuleStatus, Business, Company, Employee, EvidenceRecord,
    EvidenceStatus, Group, IdentityStatus, JobRole, PermissionDefinition,
    PermissionStatus, PrincipalIdentity, Scope,
)
from group_foundation.repository import ApprovalRecord, ApprovalRequest, InMemoryRegistryRepository
from group_operating_systems.workforce.foundation_candidate_verification import (
    FoundationCandidateVerificationAdapter, SeparationOfDutiesResult,
)
from group_foundation.workforce_separation_of_duties import (
    FoundationSeparationOfDutiesEvaluator,
    SOD_EVIDENCE_MEDIA_TYPE,
    SOD_POLICY_APPROVAL_ACTION,
    SeparationOfDutiesPolicy,
)
from group_operating_systems.workforce.fit_assessment import WorkforceFitAssessmentError


SCOPE = Scope("GROUP-1", company_id="COMPANY-1", business_id="BUSINESS-1")
EVIDENCE_REF = "evidence://employee/verification-bundle"


class MemorySoDPolicyRepository:
    def __init__(self, policy):
        self.policy = policy

    def get_latest_approved(self, policy_id, *, group_id):
        if self.policy.policy_id != policy_id or self.policy.group_id != group_id:
            raise KeyError(policy_id)
        return self.policy


class ClearSeparationOfDuties:
    def __init__(self, *, clear=True, evidence_ref=EVIDENCE_REF):
        self.clear = clear
        self.evidence_ref = evidence_ref
        self.calls = []

    def verify(self, *, employee_id, role_id, scope):
        self.calls.append((employee_id, role_id, scope))
        return SeparationOfDutiesResult(self.clear, self.evidence_ref)


class FoundationCandidateVerificationAdapterTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryRegistryRepository()
        self.repository.add_group(Group("GROUP-1", "Group"))
        self.repository.add_company(Company("COMPANY-1", "GROUP-1", "Company"))
        self.repository.add_business(Business("BUSINESS-1", "GROUP-1", "COMPANY-1", "Business"))
        self.repository.add_employee(Employee("EMP-1", "Candidate"))
        self.repository.add_role(JobRole("ROLE-1", "Market Analyst", None))
        self.repository.add_identity(PrincipalIdentity(
            "IDENTITY-1", "EMP-1", "human", IdentityStatus.ACTIVE,
        ))
        self.repository.add_assignment(Assignment(
            "ASSIGN-1", "EMP-1", "ROLE-1", SCOPE, AssignmentStatus.ASSIGNED,
        ))
        self.repository.add_evidence_record(EvidenceRecord(
            evidence_id="EV-1", evidence_ref=EVIDENCE_REF,
            resource_type="employee", resource_id="EMP-1",
            filename="verification.pdf", declared_media_type="application/pdf",
            size_bytes=10, sha256="a" * 64, storage_key="evidence/ev-1",
            uploaded_by="EMP-1", status=EvidenceStatus.INTEGRITY_VERIFIED,
            created_at="2026-12-01T00:00:00+00:00",
            verified_at="2026-12-01T00:01:00+00:00",
        ))
        self.repository.add_evidence_record(EvidenceRecord(
            evidence_id="EV-SOD", evidence_ref="evidence://employee/sod-review",
            resource_type="employee", resource_id="EMP-1",
            filename="sod-assessment.json", declared_media_type=SOD_EVIDENCE_MEDIA_TYPE,
            size_bytes=12, sha256="b" * 64, storage_key="evidence/ev-sod",
            uploaded_by="EMP-1", status=EvidenceStatus.INTEGRITY_VERIFIED,
            created_at="2026-12-01T00:02:00+00:00",
            verified_at="2026-12-01T00:03:00+00:00",
        ))
        self.sod = ClearSeparationOfDuties(evidence_ref="evidence://employee/sod-review")
        self.integrity_verifier = lambda _evidence_id: True
        self.adapter = FoundationCandidateVerificationAdapter(
            repository=self.repository, separation_of_duties_verifier=self.sod,
            evidence_integrity_verifier=self.integrity_verifier,
        )

    def verify(self, **overrides):
        args = dict(
            employee_id="EMP-1", role_title="Market Analyst",
            scope=SCOPE, evidence_ref=EVIDENCE_REF,
        )
        args.update(overrides)
        return self.adapter.verify(**args)

    def test_resolves_active_identity_and_exact_company_assignment_read_only(self):
        before = (
            dict(self.repository.identities), dict(self.repository.assignments),
            dict(self.repository.evidence_records),
        )
        result = self.verify()
        self.assertTrue(result.identity_verified)
        self.assertTrue(result.active)
        self.assertTrue(result.role_assignment_active)
        self.assertEqual(result.principal_ref, "principal:IDENTITY-1")
        self.assertEqual(result.role_assignment_ref, "ASSIGN-1")
        self.assertTrue(result.separation_of_duties_clear)
        self.assertEqual(result.evidence_ref, EVIDENCE_REF)
        self.assertEqual(
            result.separation_of_duties_evidence_ref,
            "evidence://employee/sod-review",
        )
        self.assertEqual(before, (
            self.repository.identities, self.repository.assignments,
            self.repository.evidence_records,
        ))
        self.assertEqual(self.sod.calls, [("EMP-1", "ROLE-1", SCOPE)])

    def test_group_level_assignment_does_not_satisfy_exact_company_scope(self):
        self.repository.assignments["ASSIGN-1"] = Assignment(
            "ASSIGN-1", "EMP-1", "ROLE-1", Scope("GROUP-1"),
            AssignmentStatus.ASSIGNED,
        )
        result = self.verify()
        self.assertFalse(result.role_assignment_active)
        self.assertIsNone(result.role_assignment_ref)

    def test_inactive_identity_blocks_assignment_eligibility(self):
        self.repository.identities["IDENTITY-1"] = PrincipalIdentity(
            "IDENTITY-1", "EMP-1", "human", IdentityStatus.SUSPENDED,
        )
        result = self.verify()
        self.assertFalse(result.active)
        self.assertFalse(result.role_assignment_active)

    def test_unverified_or_wrong_employee_evidence_fails_closed(self):
        record = self.repository.evidence_records["EV-1"]
        from dataclasses import replace
        self.repository.evidence_records["EV-1"] = replace(
            record, status=EvidenceStatus.STORED_UNVERIFIED,
        )
        with self.assertRaises(WorkforceFitAssessmentError):
            self.verify()

    def test_unknown_or_ambiguous_role_title_fails_closed(self):
        self.repository.add_role(JobRole("ROLE-2", "Market Analyst", None))
        with self.assertRaises(WorkforceFitAssessmentError):
            self.verify()

    def test_missing_separation_of_duties_port_fails_closed(self):
        with self.assertRaises(ValueError):
            FoundationCandidateVerificationAdapter(
                repository=self.repository, separation_of_duties_verifier=None,
            )

    def test_foundation_canonical_evaluator_is_consumed_by_candidate_adapter(self):
        for employee_id in ("EMP-OWNER", "EMP-REQUESTER", "EMP-PREPARER", "EMP-REVIEWER"):
            self.repository.add_employee(Employee(employee_id, employee_id))
        self.repository.add_identity(PrincipalIdentity(
            "OWNER", "EMP-OWNER", "human", IdentityStatus.ACTIVE,
        ))
        self.repository.add_permission_definition(PermissionDefinition(
            SOD_POLICY_APPROVAL_ACTION, "Approve exact SoD policy", True,
            PermissionStatus.ACTIVE, "OWNER",
        ))
        self.repository.add_authority_rule(ApprovalAuthorityRule(
            "AR-SOD-POLICY", SOD_POLICY_APPROVAL_ACTION, "group:GROUP-1",
            "OWNER_ONLY", True, AuthorityRuleStatus.ACTIVE, "OWNER",
        ))
        policy = SeparationOfDutiesPolicy(
            policy_id="SOD-1", version="1", group_id="GROUP-1",
            incompatible_role_pairs=(("ROLE-1", "ROLE-2"),),
            approval_request_id="APR-SOD",
            approval_evidence_ref="evidence://approval-request/APR-SOD/policy",
        )
        self.repository.add_approval_request(ApprovalRequest(
            "APR-SOD", SOD_POLICY_APPROVAL_ACTION, "group:GROUP-1",
            "EMP-REQUESTER", "EMP-PREPARER", ApprovalRequestStatus.APPROVED,
            reviewer_id="EMP-REVIEWER", reviewer_outcome="approved",
            approver_id="OWNER", decision_reason="Approved exact policy",
            evidence_refs=(policy.approval_evidence_ref,),
            created_at="2026-12-01T00:04:00+00:00",
            updated_at="2026-12-01T00:05:00+00:00",
        ))
        self.repository.add_approval(ApprovalRecord(
            "approval:APR-SOD", SOD_POLICY_APPROVAL_ACTION, "group:GROUP-1",
            "OWNER", True, "EMP-PREPARER", "EMP-REVIEWER",
        ))
        self.repository.add_evidence_record(EvidenceRecord(
            evidence_id="EV-POLICY", evidence_ref=policy.approval_evidence_ref,
            resource_type="approval_request", resource_id="APR-SOD",
            filename="sod-policy.json", declared_media_type="application/json",
            size_bytes=20, sha256=policy.content_sha256(),
            storage_key="evidence/ev-policy", uploaded_by="EMP-REQUESTER",
            status=EvidenceStatus.INTEGRITY_VERIFIED,
            created_at="2026-12-01T00:04:00+00:00",
            verified_at="2026-12-01T00:05:00+00:00",
        ))
        self.repository.add_role(JobRole("ROLE-2", "Payment Approver", None))
        self.repository.add_assignment(Assignment(
            "ASSIGN-2", "EMP-1", "ROLE-2", SCOPE, AssignmentStatus.ASSIGNED,
        ))
        evaluator = FoundationSeparationOfDutiesEvaluator(
            repository=self.repository,
            policy_repository=MemorySoDPolicyRepository(policy),
            policy_id="SOD-1", group_id="GROUP-1", owner_id="OWNER",
            evidence_integrity_verifier=self.integrity_verifier,
        )
        adapter = FoundationCandidateVerificationAdapter(
            repository=self.repository, separation_of_duties_verifier=evaluator,
            evidence_integrity_verifier=self.integrity_verifier,
        )
        result = adapter.verify(
            employee_id="EMP-1", role_title="Market Analyst",
            scope=SCOPE, evidence_ref=EVIDENCE_REF,
        )
        self.assertFalse(result.separation_of_duties_clear)
        self.assertEqual(
            result.separation_of_duties_evidence_ref,
            "evidence://employee/sod-review",
        )
        self.assertEqual(
            result.separation_of_duties_policy_ref,
            "foundation-sod-policy://SOD-1@1",
        )

    def test_conflicted_separation_of_duties_is_reported_not_overridden(self):
        self.sod.clear = False
        result = self.verify()
        self.assertFalse(result.separation_of_duties_clear)


if __name__ == "__main__":
    unittest.main()
