import sqlite3
import unittest
from dataclasses import replace

from group_foundation.models import (
    ApprovalAuthorityRule, ApprovalRequestStatus, AuthorityRuleStatus,
    Employee, EvidenceRecord, EvidenceStatus, Group, IdentityStatus,
    PermissionDefinition, PermissionStatus, PrincipalIdentity,
)
from group_foundation.repository import ApprovalRecord, ApprovalRequest, InMemoryRegistryRepository
from group_foundation.sod_policy_registry import (
    SQLiteSeparationOfDutiesPolicyRepository,
    SoDPolicyConflict, SoDPolicyNotApproved,
)
from group_foundation.workforce_separation_of_duties import (
    SOD_POLICY_APPROVAL_ACTION, SeparationOfDutiesPolicy,
)


POLICY_REF = "evidence://approval-request/APR-SOD/policy"


class SQLiteSeparationOfDutiesPolicyRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.foundation = InMemoryRegistryRepository()
        self.foundation.connection = self.connection
        self.foundation.add_group(Group("GROUP-1", "Group"))
        for employee_id in ("EMP-OWNER", "EMP-REQUESTER", "EMP-PREPARER", "EMP-REVIEWER"):
            self.foundation.add_employee(Employee(employee_id, employee_id))
        self.foundation.add_identity(PrincipalIdentity(
            "OWNER", "EMP-OWNER", "human", IdentityStatus.ACTIVE,
        ))
        self.foundation.add_permission_definition(PermissionDefinition(
            SOD_POLICY_APPROVAL_ACTION, "Approve SoD policy", True,
            PermissionStatus.ACTIVE, "OWNER",
        ))
        self.foundation.add_authority_rule(ApprovalAuthorityRule(
            "AR-SOD", SOD_POLICY_APPROVAL_ACTION, "group:GROUP-1",
            "OWNER_ONLY", True, AuthorityRuleStatus.ACTIVE, "OWNER",
        ))
        self.policy = SeparationOfDutiesPolicy(
            policy_id="SOD-POLICY", version="1.0", group_id="GROUP-1",
            incompatible_role_pairs=(("ROLE-A", "ROLE-B"),),
            approval_request_id="APR-SOD", approval_evidence_ref=POLICY_REF,
        )
        self.foundation.add_approval_request(ApprovalRequest(
            "APR-SOD", SOD_POLICY_APPROVAL_ACTION, "group:GROUP-1",
            "EMP-REQUESTER", "EMP-PREPARER", ApprovalRequestStatus.APPROVED,
            reviewer_id="EMP-REVIEWER", reviewer_outcome="approved",
            approver_id="OWNER", decision_reason="approved",
            evidence_refs=(POLICY_REF,),
            created_at="2026-12-01T00:00:00+00:00",
            updated_at="2026-12-01T00:05:00+00:00",
        ))
        self.foundation.add_approval(ApprovalRecord(
            "approval:APR-SOD", SOD_POLICY_APPROVAL_ACTION, "group:GROUP-1",
            "OWNER", True, "EMP-PREPARER", "EMP-REVIEWER",
        ))
        self.foundation.add_evidence_record(EvidenceRecord(
            "EV-POLICY", POLICY_REF, "approval_request", "APR-SOD",
            "sod-policy.json", "application/json", 30,
            self.policy.content_sha256(), "evidence/policy", "EMP-REQUESTER",
            EvidenceStatus.INTEGRITY_VERIFIED,
            "2026-12-01T00:00:00+00:00", "2026-12-01T00:01:00+00:00",
        ))
        self.repository = SQLiteSeparationOfDutiesPolicyRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_draft_requires_exact_foundation_owner_approval_before_activation(self):
        draft = self.repository.create_draft(
            self.policy, foundation_repository=self.foundation, actor_id="EMP-PREPARER",
        )
        self.assertEqual(draft.status.value, "draft")
        with self.assertRaises(SoDPolicyNotApproved):
            self.repository.get_latest_approved("SOD-POLICY", group_id="GROUP-1")

        approved = self.repository.approve(
            "SOD-POLICY", "1.0",
            foundation_repository=self.foundation,
            owner_id="OWNER",
            evidence_integrity_verifier=lambda _evidence_id: True,
        )
        self.assertEqual(approved.status.value, "approved")
        self.assertEqual(
            self.repository.get_latest_approved("SOD-POLICY", group_id="GROUP-1"),
            self.policy,
        )
        self.assertEqual(self.foundation.audit_events[-1].action, "foundation.sod_policy.approve")

    def test_unapproved_or_stale_foundation_request_cannot_activate_policy(self):
        self.repository.create_draft(
            self.policy, foundation_repository=self.foundation, actor_id="EMP-PREPARER",
        )
        request = self.foundation.approval_requests["APR-SOD"]
        self.foundation.update_approval_request(replace(
            request, status=ApprovalRequestStatus.SUBMITTED,
        ))
        with self.assertRaises(Exception):
            self.repository.approve(
                "SOD-POLICY", "1.0",
                foundation_repository=self.foundation,
                owner_id="OWNER",
                evidence_integrity_verifier=lambda _evidence_id: True,
            )
        self.assertEqual(self.repository.get("SOD-POLICY", "1.0").status.value, "draft")

    def test_newer_draft_blocks_fallback_to_older_approved_policy(self):
        self.repository.create_draft(
            self.policy, foundation_repository=self.foundation, actor_id="EMP-PREPARER",
        )
        self.repository.approve(
            "SOD-POLICY", "1.0", foundation_repository=self.foundation,
            owner_id="OWNER", evidence_integrity_verifier=lambda _evidence_id: True,
        )
        newer = replace(self.policy, version="2.0")
        self.repository.create_draft(
            newer, foundation_repository=self.foundation, actor_id="EMP-PREPARER",
        )
        with self.assertRaises(SoDPolicyNotApproved):
            self.repository.get_latest_approved("SOD-POLICY", group_id="GROUP-1")

    def test_duplicate_policy_version_is_rejected(self):
        self.repository.create_draft(
            self.policy, foundation_repository=self.foundation, actor_id="EMP-PREPARER",
        )
        with self.assertRaises(SoDPolicyConflict):
            self.repository.create_draft(
            self.policy, foundation_repository=self.foundation, actor_id="EMP-PREPARER",
        )

    def test_policy_and_foundation_must_share_connection_for_approval(self):
        self.repository.create_draft(
            self.policy, foundation_repository=self.foundation, actor_id="EMP-PREPARER",
        )
        other = sqlite3.connect(":memory:")
        try:
            with self.assertRaises(ValueError):
                self.repository.approve(
                    "SOD-POLICY", "1.0",
                    foundation_repository=type("OtherFoundation", (), {
                        "connection": other,
                    })(),
                    owner_id="OWNER",
                    evidence_integrity_verifier=lambda _evidence_id: True,
                )
        finally:
            other.close()


if __name__ == "__main__":
    unittest.main()
