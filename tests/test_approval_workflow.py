import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError, InvalidRecordError, RecordNotFoundError
from group_foundation.models import AssignmentStatus, Scope
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class ApprovalWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "approval-workflow.sqlite3"
        self.repository = SQLiteRegistryRepository(self.db_path)
        self.app = FoundationApplication(self.repository)
        self.app.create_group("G-1", "Group")
        self.app.create_group("G-2", "Other Group")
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
        self.app.create_permission_definition(
            permission_id="company.registry.create",
            description="Create a platform Company record after separate Owner approval",
            owner_reserved=True, actor_id="OWNER",
        )
        self.app.transition_permission_definition(
            "company.registry.create", target="active", actor_id="OWNER",
        )
        for index, scope_key in enumerate(("group:G-1", "company:C-1", "business:B-1"), start=1):
            rule_id = f"AR-COMPANY-{index}"
            self.app.create_authority_rule(
                rule_id=rule_id, action="company.registry.create",
                scope_key=scope_key, approver_type="OWNER_ONLY",
                independent_review_required=True, actor_id="OWNER",
            )
            self.app.transition_authority_rule(rule_id, target="active", actor_id="OWNER")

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

    def test_group_and_company_scoped_approval_requests_preserve_exact_hierarchy(self):
        group_request = self.app.create_scoped_approval_request(
            request_id="APR-GROUP-COMPANY", action="company.registry.create",
            scope=Scope("G-1"), requester_id="E-REQUESTER",
            preparer_id="E-PREPARER",
            evidence_refs=("company-blueprint://CBP-001@1",),
        )
        company_request = self.app.create_scoped_approval_request(
            request_id="APR-COMPANY-COMPANY", action="company.registry.create",
            scope=Scope("G-1", "C-1"), requester_id="E-REQUESTER",
            preparer_id="E-PREPARER",
        )
        self.assertEqual(group_request.scope_key, "group:G-1")
        self.assertEqual(company_request.scope_key, "company:C-1")
        submitted = self.app.submit_approval_request(
            group_request.request_id, actor_id="E-REQUESTER",
        )
        self.assertEqual(submitted.status.value, "submitted")
        reviewed = self.app.review_approval_request(
            group_request.request_id, reviewer_id="E-REVIEWER",
            approved=True, reason="Independent Company Factory review",
        )
        self.assertEqual(reviewed.status.value, "reviewed")
        approved = self.app.decide_approval_request(
            group_request.request_id, approver_id="OWNER", approved=True,
            reason="Owner approved exact Group-scoped Company provisioning",
        )
        self.assertEqual(approved.status.value, "approved")
        snapshot = self.repository.get_approval_verification_snapshot(
            group_request.request_id, action="company.registry.create",
            scope_key="group:G-1", owner_id="OWNER",
        )
        self.assertEqual(snapshot.request.scope_key, "group:G-1")
        self.assertTrue(snapshot.approval.approved)
        with self.assertRaises(InvalidRecordError):
            self.app.create_scoped_approval_request(
                request_id="APR-CROSS-GROUP", action="company.registry.create",
                scope=Scope("G-2", "C-1"), requester_id="E-REQUESTER",
                preparer_id="E-PREPARER",
            )
        with self.assertRaises(InvalidRecordError):
            self.app.create_scoped_approval_request(
                request_id="APR-BUSINESS-WITHOUT-COMPANY", action="company.registry.create",
                scope=Scope("G-1", business_id="B-1"), requester_id="E-REQUESTER",
                preparer_id="E-PREPARER",
            )
        with self.assertRaises(RecordNotFoundError):
            self.app.create_scoped_approval_request(
                request_id="APR-MISSING-COMPANY", action="company.registry.create",
                scope=Scope("G-1", "C-MISSING"), requester_id="E-REQUESTER",
                preparer_id="E-PREPARER",
            )

    def test_group_scoped_approval_request_survives_sqlite_reopen(self):
        request = self.app.create_scoped_approval_request(
            request_id="APR-GROUP-PERSIST", action="company.registry.create",
            scope=Scope("G-1"), requester_id="E-REQUESTER",
            preparer_id="E-PREPARER",
            evidence_refs=("company-blueprint://CBP-PERSIST@1",),
        )
        self.app.submit_approval_request(request.request_id, actor_id="E-REQUESTER")
        self.app.review_approval_request(
            request.request_id, reviewer_id="E-REVIEWER", approved=True,
            reason="Independent review completed",
        )
        self.app.decide_approval_request(
            request.request_id, approver_id="OWNER", approved=True,
            reason="Owner approved Group-scoped request",
        )
        self.repository.close()
        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            restored = reopened.approval_requests[request.request_id]
            self.assertEqual(restored.scope_key, "group:G-1")
            self.assertEqual(restored.status.value, "approved")
            self.assertEqual(restored.evidence_refs, ("company-blueprint://CBP-PERSIST@1",))
            self.assertTrue(reopened.approvals["approval:" + request.request_id].approved)
            snapshot = reopened.get_approval_verification_snapshot(
                request.request_id, action="company.registry.create",
                scope_key="group:G-1", owner_id="OWNER",
            )
            self.assertTrue(snapshot.approval.approved)
        finally:
            reopened.close()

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


    def test_final_decision_audit_rejection_rolls_back_nested_owner_approval(self):
        self._request()
        self.app.submit_approval_request("APR-REQ-1", actor_id="E-REQUESTER")
        self.app.review_approval_request(
            "APR-REQ-1", reviewer_id="E-REVIEWER", approved=True,
            reason="Independent review completed",
        )

        append_audit = self.repository.append_audit

        def reject_final_decision(event):
            if event.action == "approval_request.final_decision":
                raise RuntimeError("final decision audit append rejected")
            append_audit(event)

        self.repository.append_audit = reject_final_decision
        with self.assertRaisesRegex(RuntimeError, "final decision audit append rejected"):
            self.app.decide_approval_request(
                "APR-REQ-1", approver_id="OWNER", approved=True,
                reason="Owner approved after independent review",
            )

        self.assertEqual(
            "reviewed", self.repository.approval_requests["APR-REQ-1"].status.value,
        )
        self.assertNotIn("approval:APR-REQ-1", self.repository.approvals)
        self.assertFalse(any(
            event.action in {"approval.record", "approval_request.final_decision"}
            for event in self.repository.audit_events
            if event.resource_id in {"APR-REQ-1", "approval:APR-REQ-1"}
        ))

        self.repository.close()
        self.repository = SQLiteRegistryRepository(self.db_path)
        self.assertEqual(
            "reviewed", self.repository.approval_requests["APR-REQ-1"].status.value,
        )
        self.assertNotIn("approval:APR-REQ-1", self.repository.approvals)
        self.assertFalse(any(
            event.action in {"approval.record", "approval_request.final_decision"}
            and event.resource_id in {"APR-REQ-1", "approval:APR-REQ-1"}
            for event in self.repository.audit_events
        ))

    def test_final_decision_append_then_error_rolls_back_nested_approval_and_audit(self):
        self._request()
        self.app.submit_approval_request("APR-REQ-1", actor_id="E-REQUESTER")
        self.app.review_approval_request(
            "APR-REQ-1", reviewer_id="E-REVIEWER", approved=True,
            reason="Independent review completed",
        )

        append_audit = self.repository.append_audit

        def append_then_raise_final_decision(event):
            append_audit(event)
            if event.action == "approval_request.final_decision":
                raise RuntimeError("final decision append succeeded then raised")

        self.repository.append_audit = append_then_raise_final_decision
        with self.assertRaisesRegex(RuntimeError, "append succeeded then raised"):
            self.app.decide_approval_request(
                "APR-REQ-1", approver_id="OWNER", approved=True,
                reason="Owner approved after independent review",
            )

        self.assertEqual(
            "reviewed", self.repository.approval_requests["APR-REQ-1"].status.value,
        )
        self.assertNotIn("approval:APR-REQ-1", self.repository.approvals)
        self.assertFalse(any(
            event.action in {"approval.record", "approval_request.final_decision"}
            and event.resource_id in {"APR-REQ-1", "approval:APR-REQ-1"}
            for event in self.repository.audit_events
        ))

        self.repository.close()
        self.repository = SQLiteRegistryRepository(self.db_path)
        self.assertEqual(
            "reviewed", self.repository.approval_requests["APR-REQ-1"].status.value,
        )
        self.assertNotIn("approval:APR-REQ-1", self.repository.approvals)
        self.assertFalse(any(
            event.action in {"approval.record", "approval_request.final_decision"}
            and event.resource_id in {"APR-REQ-1", "approval:APR-REQ-1"}
            for event in self.repository.audit_events
        ))


    def test_approval_request_create_append_then_error_rolls_back_request_and_audit(self):
        append_audit = self.repository.append_audit

        def append_then_raise_create(event):
            append_audit(event)
            if event.action == "approval_request.create":
                raise RuntimeError("approval request create append succeeded then raised")

        self.repository.append_audit = append_then_raise_create
        with self.assertRaisesRegex(
            RuntimeError, "approval request create append succeeded then raised",
        ):
            self._request()

        self.assertNotIn("APR-REQ-1", self.repository.approval_requests)
        self.assertFalse(any(
            event.action == "approval_request.create"
            and event.resource_id == "APR-REQ-1"
            for event in self.repository.audit_events
        ))

        self.repository.close()
        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            self.assertNotIn("APR-REQ-1", reopened.approval_requests)
            self.assertFalse(any(
                event.action == "approval_request.create"
                and event.resource_id == "APR-REQ-1"
                for event in reopened.audit_events
            ))
        finally:
            reopened.close()


    def test_approval_request_submit_append_then_error_rolls_back_status_and_audit(self):
        self._request()
        append_audit = self.repository.append_audit

        def append_then_raise_submit(event):
            append_audit(event)
            if event.action == "approval_request.submit":
                raise RuntimeError("approval request submit append succeeded then raised")

        self.repository.append_audit = append_then_raise_submit
        with self.assertRaisesRegex(
            RuntimeError, "approval request submit append succeeded then raised",
        ):
            self.app.submit_approval_request("APR-REQ-1", actor_id="E-REQUESTER")

        self.assertEqual(
            "draft", self.repository.approval_requests["APR-REQ-1"].status.value,
        )
        self.assertFalse(any(
            event.action == "approval_request.submit"
            and event.resource_id == "APR-REQ-1"
            for event in self.repository.audit_events
        ))

        self.repository.close()
        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            self.assertEqual(
                "draft", reopened.approval_requests["APR-REQ-1"].status.value,
            )
            self.assertFalse(any(
                event.action == "approval_request.submit"
                and event.resource_id == "APR-REQ-1"
                for event in reopened.audit_events
            ))
        finally:
            reopened.close()


    def test_approval_request_review_append_then_error_rolls_back_review_and_audit(self):
        self._request()
        self.app.submit_approval_request("APR-REQ-1", actor_id="E-REQUESTER")
        append_audit = self.repository.append_audit

        def append_then_raise_review(event):
            append_audit(event)
            if event.action == "approval_request.review":
                raise RuntimeError("approval request review append succeeded then raised")

        self.repository.append_audit = append_then_raise_review
        with self.assertRaisesRegex(
            RuntimeError, "approval request review append succeeded then raised",
        ):
            self.app.review_approval_request(
                "APR-REQ-1", reviewer_id="E-REVIEWER", approved=True,
                reason="Independent review completed",
            )

        request = self.repository.approval_requests["APR-REQ-1"]
        self.assertEqual("submitted", request.status.value)
        self.assertIsNone(request.reviewer_id)
        self.assertFalse(any(
            event.action == "approval_request.review"
            and event.resource_id == "APR-REQ-1"
            for event in self.repository.audit_events
        ))

        self.repository.close()
        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            request = reopened.approval_requests["APR-REQ-1"]
            self.assertEqual("submitted", request.status.value)
            self.assertIsNone(request.reviewer_id)
            self.assertFalse(any(
                event.action == "approval_request.review"
                and event.resource_id == "APR-REQ-1"
                for event in reopened.audit_events
            ))
        finally:
            reopened.close()


    def test_approval_request_withdraw_append_then_error_rolls_back_withdrawal_and_audit(self):
        self._request()
        append_audit = self.repository.append_audit

        def append_then_raise_withdraw(event):
            append_audit(event)
            if event.action == "approval_request.withdraw":
                raise RuntimeError("approval request withdraw append succeeded then raised")

        self.repository.append_audit = append_then_raise_withdraw
        with self.assertRaisesRegex(
            RuntimeError, "approval request withdraw append succeeded then raised",
        ):
            self.app.withdraw_approval_request(
                "APR-REQ-1", actor_id="E-REQUESTER",
                reason="Requester no longer needs this approval",
            )

        request = self.repository.approval_requests["APR-REQ-1"]
        self.assertEqual("draft", request.status.value)
        self.assertFalse(any(
            event.action == "approval_request.withdraw"
            and event.resource_id == "APR-REQ-1"
            for event in self.repository.audit_events
        ))

        self.repository.close()
        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            request = reopened.approval_requests["APR-REQ-1"]
            self.assertEqual("draft", request.status.value)
            self.assertFalse(any(
                event.action == "approval_request.withdraw"
                and event.resource_id == "APR-REQ-1"
                for event in reopened.audit_events
            ))
        finally:
            reopened.close()


if __name__ == "__main__":
    unittest.main()
