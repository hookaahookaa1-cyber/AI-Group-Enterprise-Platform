import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class OwnerWorkforceSeparationOfDutiesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repository = SQLiteRegistryRepository(
            Path(self.temp.name) / "owner-sod.sqlite3"
        )
        self.app = FoundationApplication(self.repository)
        self.app.create_group("G-SOD", "SoD Group")
        self.app.create_company("C-SOD", "G-SOD", "SoD Company")
        self.app.create_business("B-SOD", "G-SOD", "C-SOD", "SoD Business")
        for employee_id in (
            "EMP-OWNER", "EMP-REQUESTER", "EMP-PREPARER", "EMP-REVIEWER",
        ):
            self.app.create_employee(employee_id, employee_id)
        # The reserved Owner principal is linked to a workforce employee.
        self.app.create_identity("OWNER", "EMP-OWNER", status="active")
        self.app.create_permission_definition(
            permission_id="finance.commit",
            description="Owner-finalized finance action",
            owner_reserved=True,
            actor_id="OWNER",
        )
        self.app.transition_permission_definition(
            "finance.commit", target="active", actor_id="OWNER",
        )
        self.app.create_authority_rule(
            rule_id="AR-SOD", action="finance.commit",
            scope_key="business:B-SOD", approver_type="OWNER_ONLY",
            independent_review_required=True, actor_id="OWNER",
        )
        self.app.transition_authority_rule(
            "AR-SOD", target="active", actor_id="OWNER",
        )

    def tearDown(self):
        self.repository.close()
        self.temp.cleanup()

    def _create_submitted_request(self, request_id, preparer_id):
        self.app.create_approval_request(
            request_id=request_id, action="finance.commit",
            business_id="B-SOD", requester_id="EMP-REQUESTER",
            preparer_id=preparer_id,
        )
        self.app.submit_approval_request(
            request_id, actor_id="EMP-REQUESTER",
        )

    def test_owner_linked_employee_cannot_be_independent_reviewer(self):
        self._create_submitted_request("APR-OWNER-REVIEWER", "EMP-PREPARER")

        with self.assertRaises(AccessDeniedError):
            self.app.review_approval_request(
                "APR-OWNER-REVIEWER",
                reviewer_id="EMP-OWNER",
                approved=True,
            )

        self.assertEqual(
            "submitted",
            self.repository.approval_requests["APR-OWNER-REVIEWER"].status.value,
        )
        self.assertNotIn(
            "audit:approval-request:review:APR-OWNER-REVIEWER",
            {event.event_id for event in self.repository.audit_events},
        )

    def test_owner_linked_employee_cannot_prepare_action_for_owner_final_approval(self):
        self._create_submitted_request("APR-OWNER-PREPARER", "EMP-OWNER")
        self.app.review_approval_request(
            "APR-OWNER-PREPARER",
            reviewer_id="EMP-REVIEWER",
            approved=True,
        )

        with self.assertRaises(AccessDeniedError):
            self.app.decide_approval_request(
                "APR-OWNER-PREPARER", approver_id="OWNER", approved=True,
            )

        self.assertEqual(
            "reviewed",
            self.repository.approval_requests["APR-OWNER-PREPARER"].status.value,
        )
        self.assertNotIn("approval:APR-OWNER-PREPARER", self.repository.approvals)

    def test_owner_linked_employee_cannot_be_preparer_or_reviewer_in_final_record(self):
        self._create_submitted_request("APR-OWNER-REVIEWER-2", "EMP-PREPARER")
        self.app.review_approval_request(
            "APR-OWNER-REVIEWER-2",
            reviewer_id="EMP-REVIEWER",
            approved=True,
        )
        request = self.repository.approval_requests["APR-OWNER-REVIEWER-2"]
        from dataclasses import replace
        self.repository.update_approval_request(replace(
            request, reviewer_id="EMP-OWNER",
        ))

        with self.assertRaises(AccessDeniedError):
            self.app.decide_approval_request(
                "APR-OWNER-REVIEWER-2", approver_id="OWNER", approved=True,
            )

        self.assertNotIn("approval:APR-OWNER-REVIEWER-2", self.repository.approvals)


if __name__ == "__main__":
    unittest.main()
