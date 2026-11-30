import tempfile
import unittest
from datetime import datetime, timezone
from dataclasses import FrozenInstanceError
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError, InvalidRecordError
from group_foundation.models import AssignmentStatus, Scope
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.usage_overrun_approval import (
    ProviderUsageOverrunApproval,
    UsageOverrunApprovalState,
    USAGE_OVERRUN_APPROVAL_ACTION,
    FoundationProviderUsageOverrunApprovalVerifier,
)


class FoundationUsageOverrunWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "usage-overrun.sqlite3"
        self.repository = SQLiteRegistryRepository(self.db_path)
        self.app = FoundationApplication(self.repository)
        self.app.create_group("G-1", "Group")
        self.app.create_company("C-1", "G-1", "Company")
        self.app.create_business("B-1", "G-1", "C-1", "Business")
        for employee_id in ("E-REQUESTER", "E-PREPARER", "E-REVIEWER"):
            self.app.create_employee(employee_id, employee_id)
        self.app.create_role("R-1", "Role")
        self.app.create_assignment(
            "A-1", "E-REQUESTER", "R-1", Scope("G-1", "C-1", "B-1"),
            AssignmentStatus.ASSIGNED,
        )
        self.app.create_permission_definition(
            permission_id=USAGE_OVERRUN_APPROVAL_ACTION,
            description="Owner-controlled exact-case provider usage overrun",
            owner_reserved=True, actor_id="OWNER",
        )
        self.app.transition_permission_definition(
            USAGE_OVERRUN_APPROVAL_ACTION, target="active", actor_id="OWNER",
        )
        self.app.create_authority_rule(
            rule_id="AR-OVERRUN", action=USAGE_OVERRUN_APPROVAL_ACTION,
            scope_key="business:B-1", approver_type="OWNER_ONLY",
            independent_review_required=True, actor_id="OWNER",
        )
        self.app.transition_authority_rule("AR-OVERRUN", target="active", actor_id="OWNER")

    def tearDown(self):
        try:
            self.repository.close()
        except Exception:
            pass
        self.temp.cleanup()

    def _artifact(self):
        return ProviderUsageOverrunApproval(
            artifact_id="caller-placeholder-is-replaced",
            approval_request_id="APR-OVERRUN-1",
            group_id="G-1", company_id="C-1", business_id="B-1",
            case_id="CASE-1", reservation_id="RES-1",
            task_id="TASK-1", executor_role_id="ROLE-AGENT-1",
            provider_id="provider-fake", provider_contract_version="v1",
            service_id="search", tool_id="tia.search",
            tool_contract_version="v1", tool_contract_ref="tia.search@v1|input-v1|output-v1",
            idempotency_key="TASK-1:search:1",
            payload_digest="a" * 64, receipt_digest="b" * 64,
            reserved_units=10, reserved_cost="1.00",
            actual_units=12, actual_cost="1.25",
            approved_max_units=15, approved_max_cost="2.00",
            currency="USD", created_at="2026-01-01T00:00:00Z",
            expires_at="2027-01-01T00:00:00Z",
            state=UsageOverrunApprovalState.PENDING,
        )

    def _create_and_review(self):
        request, artifact = self.app.create_provider_usage_overrun_approval_request(
            request_id="APR-OVERRUN-1", artifact=self._artifact(),
            requester_id="E-REQUESTER", preparer_id="E-PREPARER",
        )
        self.assertTrue(artifact.artifact_id.startswith("foundation-usage-overrun:"))
        self.app.submit_approval_request("APR-OVERRUN-1", actor_id="E-REQUESTER")
        self.app.review_approval_request(
            "APR-OVERRUN-1", reviewer_id="E-REVIEWER",
            approved=True, reason="Independent review completed",
        )
        return artifact

    def test_only_final_owner_decision_activates_artifact_and_owner_can_revoke(self):
        artifact = self._create_and_review()
        self.assertEqual(
            UsageOverrunApprovalState.PENDING,
            self.repository.provider_usage_overrun_approvals[artifact.artifact_id].state,
        )
        with self.assertRaises(AccessDeniedError):
            self.app.decide_approval_request(
                "APR-OVERRUN-1", approver_id="E-REVIEWER", approved=True,
            )
        approved = self.app.decide_approval_request(
            "APR-OVERRUN-1", approver_id="OWNER", approved=True,
            reason="Owner approves this exact case ceiling",
        )
        self.assertEqual("approved", approved.status.value)
        active = self.repository.provider_usage_overrun_approvals[artifact.artifact_id]
        self.assertEqual(UsageOverrunApprovalState.APPROVED, active.state)
        self.assertTrue(active.is_usable())
        verifier = FoundationProviderUsageOverrunApprovalVerifier(
            self.repository, owner_id="OWNER",
        )
        self.assertTrue(verifier.verify(artifact.artifact_id, expected=active))
        self.assertFalse(verifier.verify(
            artifact.artifact_id,
            expected=replace(active, actual_cost="1.99"),
        ))

        with self.assertRaises(AccessDeniedError):
            self.app.revoke_provider_usage_overrun_approval(
                artifact.artifact_id, actor_id="E-REVIEWER", reason="Not Owner",
            )
        revoked = self.app.revoke_provider_usage_overrun_approval(
            artifact.artifact_id, actor_id="OWNER", reason="Owner revoked exception",
        )
        self.assertEqual(UsageOverrunApprovalState.REVOKED, revoked.state)
        self.assertFalse(revoked.is_usable())
        self.assertFalse(verifier.verify(artifact.artifact_id, expected=revoked))

        self.repository.close()
        self.repository = SQLiteRegistryRepository(self.db_path)
        self.assertEqual(
            UsageOverrunApprovalState.REVOKED,
            self.repository.provider_usage_overrun_approvals[artifact.artifact_id].state,
        )

    def test_overrun_verifier_rejects_a_withdrawn_live_approval_request(self):
        from dataclasses import replace
        from group_foundation.models import ApprovalRequestStatus

        artifact = self._create_and_review()
        self.app.decide_approval_request(
            "APR-OVERRUN-1", approver_id="OWNER", approved=True,
            reason="Owner approves this exact case ceiling",
        )
        approved = self.repository.provider_usage_overrun_approvals[artifact.artifact_id]
        verifier = FoundationProviderUsageOverrunApprovalVerifier(
            self.repository, owner_id="OWNER",
        )
        self.assertTrue(verifier.verify(artifact.artifact_id, expected=approved))
        request = self.repository.approval_requests["APR-OVERRUN-1"]
        with self.repository.transaction():
            self.repository.update_approval_request(replace(
                request, status=ApprovalRequestStatus.WITHDRAWN, approver_id=None,
            ))
        self.assertFalse(verifier.verify(artifact.artifact_id, expected=approved))

    def test_overrun_verifier_rejects_retired_permission_and_authority(self):
        artifact = self._create_and_review()
        self.app.decide_approval_request(
            "APR-OVERRUN-1", approver_id="OWNER", approved=True,
            reason="Owner approves this exact case ceiling",
        )
        approved = self.repository.provider_usage_overrun_approvals[artifact.artifact_id]
        verifier = FoundationProviderUsageOverrunApprovalVerifier(
            self.repository, owner_id="OWNER",
        )
        self.app.transition_permission_definition(
            USAGE_OVERRUN_APPROVAL_ACTION, target="retired", actor_id="OWNER",
            reason="Approval permission retired",
        )
        self.assertFalse(verifier.verify(artifact.artifact_id, expected=approved))

    def test_overrun_verifier_rejects_retired_authority_rule(self):
        artifact = self._create_and_review()
        self.app.decide_approval_request(
            "APR-OVERRUN-1", approver_id="OWNER", approved=True,
            reason="Owner approves this exact case ceiling",
        )
        approved = self.repository.provider_usage_overrun_approvals[artifact.artifact_id]
        verifier = FoundationProviderUsageOverrunApprovalVerifier(
            self.repository, owner_id="OWNER",
        )
        self.app.transition_authority_rule(
            "AR-OVERRUN", target="retired", actor_id="OWNER",
            reason="Approval authority rule retired",
        )
        self.assertFalse(verifier.verify(artifact.artifact_id, expected=approved))

    def test_overrun_artifact_is_required_before_submission(self):
        self.app.create_approval_request(
            request_id="APR-OVERRUN-1", action=USAGE_OVERRUN_APPROVAL_ACTION,
            business_id="B-1", requester_id="E-REQUESTER", preparer_id="E-PREPARER",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.submit_approval_request("APR-OVERRUN-1", actor_id="E-REQUESTER")

    def test_final_owner_decision_and_artifact_activation_roll_back_together(self):
        artifact = self._create_and_review()
        with patch.object(
            self.repository, "update_provider_usage_overrun_approval",
            side_effect=RuntimeError("simulated artifact persistence failure"),
        ):
            with self.assertRaisesRegex(RuntimeError, "simulated artifact persistence failure"):
                self.app.decide_approval_request(
                    "APR-OVERRUN-1", approver_id="OWNER", approved=True,
                    reason="Owner approved exact case",
                )
        self.assertEqual("reviewed", self.repository.approval_requests["APR-OVERRUN-1"].status.value)
        self.assertNotIn("approval:APR-OVERRUN-1", self.repository.approvals)
        self.assertEqual(
            UsageOverrunApprovalState.PENDING,
            self.repository.provider_usage_overrun_approvals[artifact.artifact_id].state,
        )

    def test_artifact_rejects_invalid_units_and_preserves_immutability(self):
        item = self._artifact()
        with self.assertRaises(FrozenInstanceError):
            item.approved_max_cost = "100.00"
        for invalid in (True, 0, -1, 1.5):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    replace(item, reserved_units=invalid)

    def test_artifact_money_currency_digest_and_expiry_are_strict(self):
        item = self._artifact()
        with self.assertRaises(ValueError):
            replace(item, actual_cost="NaN")
        with self.assertRaises(ValueError):
            replace(item, currency="usd")
        with self.assertRaises(ValueError):
            replace(item, receipt_digest="bad")
        expired = replace(item, expires_at="2026-01-02T00:00:00Z")
        self.assertFalse(expired.is_usable(now=datetime(2026, 1, 3, tzinfo=timezone.utc)))

    def test_stale_sqlite_approval_transition_is_rejected(self):
        pending = self._artifact()
        request, artifact = self.app.create_provider_usage_overrun_approval_request(
            request_id="APR-OVERRUN-1", artifact=pending,
            requester_id="E-REQUESTER", preparer_id="E-PREPARER",
        )
        stale = SQLiteRegistryRepository(self.db_path)
        self.app.submit_approval_request("APR-OVERRUN-1", actor_id="E-REQUESTER")
        self.app.review_approval_request(
            "APR-OVERRUN-1", reviewer_id="E-REVIEWER", approved=True,
            reason="Independent review completed",
        )
        current = self.app.decide_approval_request(
            "APR-OVERRUN-1", approver_id="OWNER", approved=True,
            reason="Owner approved exact case",
        )
        approved_artifact = self.repository.provider_usage_overrun_approvals[artifact.artifact_id]
        with self.assertRaises(InvalidRecordError):
            stale.update_provider_usage_overrun_approval(approved_artifact)
        self.assertEqual(
            UsageOverrunApprovalState.APPROVED,
            stale.provider_usage_overrun_approvals[artifact.artifact_id].state,
        )
        stale.close()

    def test_wrong_business_hierarchy_is_rejected(self):
        with self.assertRaises(InvalidRecordError):
            self.app.create_provider_usage_overrun_approval_request(
                request_id="APR-OVERRUN-1",
                artifact=replace(self._artifact(), group_id="OTHER-GROUP"),
                requester_id="E-REQUESTER", preparer_id="E-PREPARER",
            )


if __name__ == "__main__":
    unittest.main()
