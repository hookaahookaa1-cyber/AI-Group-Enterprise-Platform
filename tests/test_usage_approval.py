import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from ai_group_platform.usage import PaidUsageNotApproved, ProviderUsagePolicy, SQLiteProviderUsageGuard
from dataclasses import replace
from group_foundation.models import (
    ApprovalAuthorityRule, ApprovalRequestStatus, AuthorityRuleStatus,
    PermissionDefinition, PermissionStatus,
)
from group_foundation.repository import ApprovalRecord, ApprovalRequest, InMemoryRegistryRepository
from group_foundation.usage_approval import (
    FoundationProviderUsageApprovalVerifier,
    provider_usage_approval_action,
)


class FoundationProviderUsageApprovalTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryRegistryRepository()
        self.verifier = FoundationProviderUsageApprovalVerifier(self.repository, owner_id="OWNER-001")
        self.now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
        self.policy = ProviderUsagePolicy(
            policy_id="POLICY-PAID", business_id="BUS-001", provider_id="AI-01",
            service_id="classification", window_start=self.now - timedelta(hours=1),
            window_end=self.now + timedelta(hours=1), unit_limit=5,
            spend_limit=Decimal("5.00"), paid_usage_approved=True,
            approval_reference="APR-001",
        )

    def add_request(self, **overrides):
        values = dict(
            request_id="APR-001",
            action=provider_usage_approval_action("AI-01", "classification"),
            scope_key="business:BUS-001", requester_id="EMP-PREP",
            preparer_id="EMP-PREP", status=ApprovalRequestStatus.APPROVED,
            reviewer_id="EMP-REVIEW", reviewer_outcome="approved",
            approver_id="OWNER-001",
        )
        values.update(overrides)
        request = ApprovalRequest(**values)
        self.repository.add_approval_request(request)
        if request.action not in self.repository.permission_catalog:
            self.repository.add_permission_definition(PermissionDefinition(
                permission_id=request.action, description="Paid provider use",
                owner_reserved=True, status=PermissionStatus.ACTIVE,
                approved_by="OWNER-001",
            ))
        rule_id = f"AR-{len(self.repository.authority_rules) + 1}"
        self.repository.add_authority_rule(ApprovalAuthorityRule(
            rule_id=rule_id, action=request.action, scope_key=request.scope_key,
            approver_type="OWNER_ONLY", independent_review_required=True,
            status=AuthorityRuleStatus.ACTIVE, approved_by="OWNER-001",
        ))
        if request.status == ApprovalRequestStatus.APPROVED and request.approver_id:
            self.repository.add_approval(ApprovalRecord(
                approval_id=f"approval:{request.request_id}", action=request.action,
                scope_key=request.scope_key, approver_id=request.approver_id,
                approved=True, preparer_id=request.preparer_id,
                reviewer_id=request.reviewer_id,
            ))

    def test_approved_owner_request_authorizes_matching_business_provider_and_service(self):
        self.add_request()
        self.assertTrue(self.verifier(self.policy))

    def test_pending_or_rejected_request_does_not_authorize_paid_usage(self):
        self.add_request(status=ApprovalRequestStatus.SUBMITTED, approver_id=None)
        self.assertFalse(self.verifier(self.policy))

    def test_wrong_business_provider_service_or_owner_does_not_authorize(self):
        self.add_request(scope_key="business:BUS-OTHER")
        self.assertFalse(self.verifier(self.policy))
        self.repository.approval_requests.clear()
        self.repository.approvals.clear()
        self.add_request(action="provider_usage:OTHER:classification")
        self.assertFalse(self.verifier(self.policy))
        self.repository.approval_requests.clear()
        self.repository.approvals.clear()
        self.add_request(approver_id="NOT-OWNER")
        self.assertFalse(self.verifier(self.policy))

    def test_independent_preparer_reviewer_and_owner_are_required(self):
        self.add_request(reviewer_id="OWNER-001")
        self.assertFalse(self.verifier(self.policy))
        self.repository.approval_requests.clear()
        self.repository.approvals.clear()
        self.add_request(preparer_id="EMP-REVIEW")
        self.assertFalse(self.verifier(self.policy))

    def test_retired_authority_or_permission_no_longer_authorizes_paid_usage(self):
        self.add_request()
        rule_id, rule = next(iter(self.repository.authority_rules.items()))
        self.repository.authority_rules[rule_id] = replace(
            rule, status=AuthorityRuleStatus.RETIRED,
        )
        self.assertFalse(self.verifier(self.policy))
        self.repository.authority_rules[rule_id] = rule
        definition = self.repository.permission_catalog[self.policy.approval_reference and provider_usage_approval_action("AI-01", "classification")]
        self.repository.permission_catalog[definition.permission_id] = replace(
            definition, status=PermissionStatus.RETIRED,
        )
        self.assertFalse(self.verifier(self.policy))

    def test_usage_guard_rechecks_foundation_approval_for_every_paid_reservation(self):
        import sqlite3
        db = sqlite3.connect(":memory:")
        guard = SQLiteProviderUsageGuard(db, approval_verifier=self.verifier)
        guard.add_policy(self.policy)
        with self.assertRaises(PaidUsageNotApproved):
            guard.reserve(
                policy_id=self.policy.policy_id, business_id=self.policy.business_id,
                idempotency_key="paid-without-record", units=1,
                reserved_cost=Decimal("0.10"), currency="USD", occurred_at=self.now,
                reservation_id="RSV-001",
            )
        self.add_request()
        approved = guard.reserve(
            policy_id=self.policy.policy_id, business_id=self.policy.business_id,
            idempotency_key="paid-with-approved-record", units=1,
            reserved_cost=Decimal("0.10"), currency="USD", occurred_at=self.now,
            reservation_id="RSV-002",
        )
        self.assertEqual(approved.reservation_id, "RSV-002")
        db.close()


if __name__ == "__main__":
    unittest.main()
