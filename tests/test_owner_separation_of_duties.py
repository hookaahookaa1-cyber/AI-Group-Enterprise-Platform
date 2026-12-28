import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class OwnerOnlyApprovalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repository = SQLiteRegistryRepository(
            Path(self.temp.name) / "owner-only-approval.sqlite3"
        )
        self.app = FoundationApplication(self.repository)
        self.app.create_group("G-SOD", "Owner-only Group")
        self.app.create_company("C-SOD", "G-SOD", "Owner-only Company")
        self.app.create_business("B-SOD", "G-SOD", "C-SOD", "Owner-only Business")
        self.app.create_employee("EMP-OWNER", "Owner Workforce Record")
        self.app.create_employee("EMP-REQUESTER", "Requester")
        self.app.create_identity("OWNER", "EMP-OWNER", status="active")
        self.app.create_permission_definition(
            permission_id="finance.commit",
            description="Owner-finalized finance action",
            owner_reserved=True, actor_id="OWNER",
        )
        self.app.transition_permission_definition(
            "finance.commit", target="active", actor_id="OWNER",
        )
        self.app.create_authority_rule(
            rule_id="AR-OWNER", action="finance.commit",
            scope_key="business:B-SOD", approver_type="OWNER_ONLY",
            independent_review_required=True, actor_id="OWNER",
        )
        self.app.transition_authority_rule(
            "AR-OWNER", target="active", actor_id="OWNER",
        )

    def tearDown(self):
        self.repository.close()
        self.temp.cleanup()

    def test_owner_can_directly_approve_without_reviewer_or_separate_preparer(self):
        request = self.app.create_approval_request(
            request_id="APR-OWNER-DIRECT", action="finance.commit",
            business_id="B-SOD", requester_id="EMP-OWNER",
            preparer_id="EMP-OWNER",
        )
        submitted = self.app.submit_approval_request(
            request.request_id, actor_id="EMP-OWNER",
        )
        self.assertEqual("submitted", submitted.status.value)
        approved = self.app.decide_approval_request(
            request.request_id, approver_id="OWNER", approved=True,
            reason="Owner directly approves the exact scoped action",
        )
        self.assertEqual("approved", approved.status.value)
        self.assertIsNone(approved.reviewer_id)
        approval = self.repository.approvals["approval:APR-OWNER-DIRECT"]
        self.assertEqual("OWNER", approval.approver_id)
        self.assertIsNone(approval.reviewer_id)


if __name__ == "__main__":
    unittest.main()
