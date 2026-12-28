import unittest
from dataclasses import replace

from group_foundation.models import (
    ApprovalAuthorityRule, ApprovalRequestStatus, Assignment, AssignmentStatus,
    AuthorityRuleStatus, Business, Company, Employee, EvidenceRecord,
    EvidenceStatus, Group, IdentityStatus, PermissionDefinition,
    PermissionStatus, PrincipalIdentity, Scope,
)
from group_foundation.repository import ApprovalRecord, ApprovalRequest, InMemoryRegistryRepository
from group_foundation.workforce_separation_of_duties import (
    FoundationSeparationOfDutiesError,
    FoundationSeparationOfDutiesEvaluator,
    SOD_EVIDENCE_MEDIA_TYPE,
    SOD_POLICY_APPROVAL_ACTION,
    SeparationOfDutiesPolicy,
)


SCOPE = Scope("GROUP-1", company_id="COMPANY-1", business_id="BUSINESS-1")
POLICY_REF = "evidence://approval-request/APR-SOD/policy"
EMPLOYEE_SOD_REF = "evidence://employee/sod-assessment"


def evidence(evidence_id, evidence_ref, resource_type, resource_id, media_type,
             *, uploaded_by="EMP-1", digest="a" * 64):
    return EvidenceRecord(
        evidence_id=evidence_id, evidence_ref=evidence_ref,
        resource_type=resource_type, resource_id=resource_id,
        filename=f"{evidence_id}.json", declared_media_type=media_type,
        size_bytes=20, sha256=digest, storage_key=f"evidence/{evidence_id}",
        uploaded_by=uploaded_by, status=EvidenceStatus.INTEGRITY_VERIFIED,
        created_at="2026-12-01T00:00:00+00:00",
        verified_at="2026-12-01T00:01:00+00:00",
    )


class MemorySoDPolicyRepository:
    def __init__(self, policy):
        self.policy = policy
        self.status = "approved"

    def get_latest_approved(self, policy_id, *, group_id):
        if self.status != "approved":
            raise RuntimeError("latest policy is not approved")
        if self.policy.policy_id != policy_id or self.policy.group_id != group_id:
            raise KeyError(policy_id)
        return self.policy


class FoundationSeparationOfDutiesEvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryRegistryRepository()
        self.repository.add_group(Group("GROUP-1", "Group"))
        self.repository.add_company(Company("COMPANY-1", "GROUP-1", "Company"))
        self.repository.add_business(Business("BUSINESS-1", "GROUP-1", "COMPANY-1", "Business"))
        for employee_id in ("EMP-1", "EMP-OWNER", "EMP-REQUESTER", "EMP-PREPARER", "EMP-REVIEWER"):
            self.repository.add_employee(Employee(employee_id, employee_id))
        self.repository.add_identity(PrincipalIdentity(
            "OWNER", "EMP-OWNER", "human", IdentityStatus.ACTIVE,
        ))
        self.repository.add_permission_definition(PermissionDefinition(
            SOD_POLICY_APPROVAL_ACTION, "Approve exact Group-scoped SoD policy",
            True, PermissionStatus.ACTIVE, "OWNER",
        ))
        self.repository.add_authority_rule(ApprovalAuthorityRule(
            "AR-SOD-POLICY", SOD_POLICY_APPROVAL_ACTION, "group:GROUP-1",
            "OWNER_ONLY", True, AuthorityRuleStatus.ACTIVE, "OWNER",
        ))
        self.repository.add_evidence_record(evidence(
            "EV-SOD", EMPLOYEE_SOD_REF, "employee", "EMP-1",
            SOD_EVIDENCE_MEDIA_TYPE,
        ))
        self.policy = SeparationOfDutiesPolicy(
            policy_id="POLICY-SOD", version="1.0",
            group_id="GROUP-1",
            incompatible_role_pairs=(("ROLE-PAYMENT-APPROVER", "ROLE-PAYMENT-PREPARER"),),
            approval_request_id="APR-SOD",
            approval_evidence_ref=POLICY_REF,
        )
        request = ApprovalRequest(
            "APR-SOD", SOD_POLICY_APPROVAL_ACTION, "group:GROUP-1",
            "EMP-REQUESTER", "EMP-PREPARER", ApprovalRequestStatus.APPROVED,
            reviewer_id="EMP-REVIEWER", reviewer_outcome="approved",
            approver_id="OWNER", decision_reason="Owner approved exact policy version",
            evidence_refs=(POLICY_REF,),
            created_at="2026-12-01T00:00:00+00:00",
            updated_at="2026-12-01T00:05:00+00:00",
        )
        self.repository.add_approval_request(request)
        self.repository.add_approval(ApprovalRecord(
            "approval:APR-SOD", SOD_POLICY_APPROVAL_ACTION, "group:GROUP-1",
            "OWNER", True, "EMP-PREPARER", "EMP-REVIEWER",
        ))
        self.repository.add_evidence_record(evidence(
            "EV-POLICY", POLICY_REF, "approval_request", "APR-SOD",
            "application/json", uploaded_by="EMP-REQUESTER",
            digest=self.policy.content_sha256(),
        ))
        self.policy_repository = MemorySoDPolicyRepository(self.policy)
        self.evaluator = FoundationSeparationOfDutiesEvaluator(
            repository=self.repository, policy_repository=self.policy_repository,
            policy_id="POLICY-SOD", group_id="GROUP-1", owner_id="OWNER",
            evidence_integrity_verifier=lambda _evidence_id: True,
        )

    def test_no_conflict_returns_employee_evidence_and_does_not_mutate_foundation(self):
        before = (
            dict(self.repository.assignments),
            dict(self.repository.evidence_records),
            tuple(self.repository.audit_events),
        )
        result = self.evaluator.verify(
            employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
        )
        self.assertTrue(result.clear)
        self.assertEqual(result.evidence_ref, EMPLOYEE_SOD_REF)
        self.assertEqual(before, (
            self.repository.assignments,
            self.repository.evidence_records,
            tuple(self.repository.audit_events),
        ))

    def test_exact_incompatible_active_role_is_a_conflict(self):
        self.repository.add_assignment(Assignment(
            "ASSIGN-APPROVER", "EMP-1", "ROLE-PAYMENT-APPROVER",
            SCOPE, AssignmentStatus.ASSIGNED,
        ))
        result = self.evaluator.verify(
            employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
        )
        self.assertFalse(result.clear)

    def test_group_scope_assignment_overlaps_company_business_scope(self):
        self.repository.add_assignment(Assignment(
            "ASSIGN-APPROVER", "EMP-1", "ROLE-PAYMENT-APPROVER",
            Scope("GROUP-1"), AssignmentStatus.ACCEPTED,
        ))
        result = self.evaluator.verify(
            employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
        )
        self.assertFalse(result.clear)

    def test_inactive_or_non_overlapping_assignments_do_not_conflict(self):
        self.repository.add_assignment(Assignment(
            "ASSIGN-INACTIVE", "EMP-1", "ROLE-PAYMENT-APPROVER",
            SCOPE, AssignmentStatus.CANCELLED,
        ))
        self.repository.add_assignment(Assignment(
            "ASSIGN-OTHER-COMPANY", "EMP-1", "ROLE-PAYMENT-APPROVER",
            Scope("GROUP-1", company_id="COMPANY-OTHER"),
            AssignmentStatus.ASSIGNED,
        ))
        result = self.evaluator.verify(
            employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
        )
        self.assertTrue(result.clear)

    def test_unconfigured_or_similar_role_ids_are_not_inferred_as_conflicts(self):
        self.repository.add_assignment(Assignment(
            "ASSIGN-SIMILAR", "EMP-1", "PAYMENT_APPROVER",
            SCOPE, AssignmentStatus.ASSIGNED,
        ))
        result = self.evaluator.verify(
            employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
        )
        self.assertTrue(result.clear)

    def test_missing_employee_sod_evidence_fails_closed(self):
        self.repository.evidence_records.pop("EV-SOD")
        with self.assertRaises(FoundationSeparationOfDutiesError):
            self.evaluator.verify(
                employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
            )

    def test_policy_evidence_must_be_exact_request_evidence_and_match_policy_digest(self):
        record = self.repository.evidence_records["EV-POLICY"]
        self.repository.evidence_records["EV-POLICY"] = replace(
            record, sha256="f" * 64,
        )
        with self.assertRaises(FoundationSeparationOfDutiesError):
            FoundationSeparationOfDutiesEvaluator(
                repository=self.repository, policy_repository=self.policy_repository,
                policy_id="POLICY-SOD", group_id="GROUP-1", owner_id="OWNER",
                evidence_integrity_verifier=lambda _evidence_id: True,
            )

    def test_policy_requires_actual_owner_approved_request(self):
        request = self.repository.approval_requests["APR-SOD"]
        self.repository.update_approval_request(replace(
            request, status=ApprovalRequestStatus.SUBMITTED,
        ))
        with self.assertRaises(FoundationSeparationOfDutiesError):
            FoundationSeparationOfDutiesEvaluator(
                repository=self.repository, policy_repository=self.policy_repository,
                policy_id="POLICY-SOD", group_id="GROUP-1", owner_id="OWNER",
                evidence_integrity_verifier=lambda _evidence_id: True,
            )

    def test_legacy_reviewer_field_is_non_authoritative_for_owner_approval(self):
        request = self.repository.approval_requests["APR-SOD"]
        self.repository.update_approval_request(replace(
            request, reviewer_id="EMP-OWNER", reviewer_outcome="approved",
        ))
        evaluator = FoundationSeparationOfDutiesEvaluator(
            repository=self.repository, policy_repository=self.policy_repository,
            policy_id="POLICY-SOD", group_id="GROUP-1", owner_id="OWNER",
            evidence_integrity_verifier=lambda _evidence_id: True,
        )
        result = evaluator.verify(
            employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
        )
        self.assertTrue(result.clear)

    def test_live_integrity_verifier_failure_blocks_policy_and_employee_evidence(self):
        with self.assertRaises(FoundationSeparationOfDutiesError):
            FoundationSeparationOfDutiesEvaluator(
                repository=self.repository, policy_repository=self.policy_repository,
                policy_id="POLICY-SOD", group_id="GROUP-1", owner_id="OWNER",
                evidence_integrity_verifier=lambda _evidence_id: False,
            )

    def test_newer_draft_policy_blocks_fallback_to_previous_approved_policy(self):
        self.policy_repository.status = "draft"
        with self.assertRaises(FoundationSeparationOfDutiesError):
            self.evaluator.verify(
                employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
            )

    def test_policy_rejects_duplicate_and_self_conflict_pairs(self):
        with self.assertRaises(ValueError):
            SeparationOfDutiesPolicy(
                policy_id="P", version="1", group_id="GROUP-1",
                incompatible_role_pairs=(("A", "B"), ("B", "A")),
                approval_request_id="APR-SOD",
                approval_evidence_ref=POLICY_REF,
            )
        with self.assertRaises(ValueError):
            SeparationOfDutiesPolicy(
                policy_id="P", version="1", group_id="GROUP-1",
                incompatible_role_pairs=(("A", "A"),),
                approval_request_id="APR-SOD",
                approval_evidence_ref=POLICY_REF,
            )


if __name__ == "__main__":
    unittest.main()
