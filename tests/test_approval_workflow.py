import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError, InvalidRecordError
from group_foundation.models import AssignmentStatus, Scope
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class ApprovalWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "approval-workflow.sqlite3"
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
            permission_id="finance.commit", description="Owner-controlled finance action",
            owner_reserved=True, actor_id="OWNER",
        )
        self.app.transition_permission_definition(
            "finance.commit", target="active", actor_id="OWNER",
        )
        self.app.create_authority_rule(
            rule_id="AR-1", action="finance.commit", scope_key="business:B-1",
            approver_type="OWNER_ONLY", independent_review_required=True,
            actor_id="OWNER",
        )
        self.app.transition_authority_rule("AR-1", target="active", actor_id="OWNER")

    def tearDown(self):
        try:
            self.repository.close()
        except Exception:
            pass
        self.temp.cleanup()

    def _request(self):
        return self.app.create_approval_request(
            request_id="APR-REQ-1", action="finance.commit", business_id="B-1",
            requester_id="E-REQUESTER", preparer_id="E-PREPARER",
            evidence_refs=("quote:Q-1", "analysis:A-1"),
        )

    def test_submit_review_owner_decision_and_audit_trace(self):
        self._request()
        submitted = self.app.submit_approval_request(
            "APR-REQ-1", actor_id="E-REQUESTER",
        )
        self.assertEqual("submitted", submitted.status.value)
        with self.assertRaises(AccessDeniedError):
            self.app.decide_approval_request(
                "APR-REQ-1", approver_id="OWNER", approved=True,
            )
        reviewed = self.app.review_approval_request(
            "APR-REQ-1", reviewer_id="E-REVIEWER", approved=True,
            reason="Evidence reviewed independently",
        )
        self.assertEqual("reviewed", reviewed.status.value)
        approved = self.app.decide_approval_request(
            "APR-REQ-1", approver_id="OWNER", approved=True,
            reason="Owner approved after independent review",
        )
        self.assertEqual("approved", approved.status.value)
        self.assertIn("approval:APR-REQ-1", self.repository.approvals)
        events = self.repository.list_audit_events(
            resource_type="approval_request", resource_id="APR-REQ-1",
        )
        self.assertEqual(
            ["draft", "submitted", "reviewed", "approved"],
            [event.outcome for event in events],
        )

    def test_failed_final_request_update_rolls_back_owner_approval(self):
        from unittest.mock import patch

        self._request()
        self.app.submit_approval_request("APR-REQ-1", actor_id="E-REQUESTER")
        self.app.review_approval_request(
            "APR-REQ-1", reviewer_id="E-REVIEWER", approved=True,
        )
        with patch.object(
            self.repository, "update_approval_request",
            side_effect=RuntimeError("simulated persistence failure"),
        ):
            with self.assertRaisesRegex(RuntimeError, "simulated persistence failure"):
                self.app.decide_approval_request(
                    "APR-REQ-1", approver_id="OWNER", approved=True,
                    reason="Owner approved after independent review",
                )

        self.assertEqual(
            "reviewed", self.repository.approval_requests["APR-REQ-1"].status.value,
        )
        self.assertNotIn("approval:APR-REQ-1", self.repository.approvals)
        decision_events = self.repository.list_audit_events(
            resource_type="approval_request", resource_id="APR-REQ-1",
        )
        self.assertFalse(any(event.action == "approval_request.final_decision" for event in decision_events))

    def test_reviewer_rejection_and_requester_withdrawal(self):
        self._request()
        self.app.submit_approval_request("APR-REQ-1", actor_id="E-REQUESTER")
        rejected = self.app.review_approval_request(
            "APR-REQ-1", reviewer_id="E-REVIEWER", approved=False,
            reason="Missing supporting evidence",
        )
        self.assertEqual("rejected", rejected.status.value)
        with self.assertRaises(InvalidRecordError):
            self.app.decide_approval_request(
                "APR-REQ-1", approver_id="OWNER", approved=True,
            )
        self.app.create_approval_request(
            request_id="APR-REQ-2", action="finance.commit", business_id="B-1",
            requester_id="E-REQUESTER", preparer_id="E-PREPARER",
        )
        withdrawn = self.app.withdraw_approval_request(
            "APR-REQ-2", actor_id="E-REQUESTER", reason="Request no longer needed",
        )
        self.assertEqual("withdrawn", withdrawn.status.value)

    def test_requester_cannot_review_and_only_owner_can_make_final_decision(self):
        self._request()
        self.app.submit_approval_request("APR-REQ-1", actor_id="E-REQUESTER")
        with self.assertRaises(AccessDeniedError):
            self.app.review_approval_request(
                "APR-REQ-1", reviewer_id="E-REQUESTER", approved=True,
            )
        self.app.review_approval_request(
            "APR-REQ-1", reviewer_id="E-REVIEWER", approved=True,
        )
        with self.assertRaises(AccessDeniedError):
            self.app.decide_approval_request(
                "APR-REQ-1", approver_id="E-REVIEWER", approved=True,
            )

    def test_request_and_evidence_survive_sqlite_reopen(self):
        self._request()
        self.app.submit_approval_request("APR-REQ-1", actor_id="E-REQUESTER")
        self.app.review_approval_request(
            "APR-REQ-1", reviewer_id="E-REVIEWER", approved=True,
        )
        self.repository.close()
        self.repository = SQLiteRegistryRepository(self.db_path)
        persisted = self.repository.approval_requests["APR-REQ-1"]
        self.assertEqual("reviewed", persisted.status.value)
        self.assertEqual(("quote:Q-1", "analysis:A-1"), persisted.evidence_refs)
        self.assertEqual("E-REVIEWER", persisted.reviewer_id)


if __name__ == "__main__":
    unittest.main()
