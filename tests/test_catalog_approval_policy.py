"""Tests for the pure virtual catalog approval state machine."""
import unittest
from dataclasses import replace

from group_foundation.models import Scope
from group_operating_systems.catalog.approval_policy import (
    CatalogApprovalCase,
    CatalogApprovalError,
    CatalogApprovalStatus,
    record_ceo_catalog_approval,
    record_department_director_catalog_approval,
    record_independent_catalog_review,
    submit_catalog_approval,
    withdraw_catalog_approval,
)


class CatalogApprovalPolicyTests(unittest.TestCase):
    def setUp(self):
        self.case = CatalogApprovalCase(
            case_id="CAP-001",
            package_ref="D01-TASK-001@1.0.0",
            package_fingerprint="a" * 64,
            department_id="D01",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-HOLDING"),
            preparer_principal_id="AGENT-PREPARER",
            status=CatalogApprovalStatus.DRAFT,
            created_at="2026-11-29T10:00:00Z",
            updated_at="2026-11-29T10:00:00Z",
        )

    def submitted_and_reviewed(self):
        submitted = submit_catalog_approval(
            self.case, actor_principal_id="AGENT-PREPARER",
            occurred_at="2026-11-29T10:01:00Z",
        )
        return record_independent_catalog_review(
            submitted, reviewer_principal_id="AGENT-REVIEWER",
            approved=True, reason="Independent review passed",
            occurred_at="2026-11-29T10:02:00Z",
        )

    def test_submission_requires_registered_preparer_and_draft_state(self):
        with self.assertRaises(CatalogApprovalError):
            submit_catalog_approval(
                self.case, actor_principal_id="AGENT-OTHER",
                occurred_at="2026-11-29T10:01:00Z",
            )
        submitted = submit_catalog_approval(
            self.case, actor_principal_id="AGENT-PREPARER",
            occurred_at="2026-11-29T10:01:00Z",
        )
        self.assertEqual(submitted.status, CatalogApprovalStatus.IN_REVIEW)
        self.assertEqual(submitted.package_fingerprint, self.case.package_fingerprint)
        with self.assertRaises(CatalogApprovalError):
            submit_catalog_approval(
                submitted, actor_principal_id="AGENT-PREPARER",
                occurred_at="2026-11-29T10:02:00Z",
            )

    def test_preparer_cannot_be_independent_reviewer(self):
        submitted = submit_catalog_approval(
            self.case, actor_principal_id="AGENT-PREPARER",
            occurred_at="2026-11-29T10:01:00Z",
        )
        with self.assertRaises(CatalogApprovalError):
            record_independent_catalog_review(
                submitted, reviewer_principal_id="AGENT-PREPARER",
                approved=True, reason="", occurred_at="2026-11-29T10:02:00Z",
            )

    def test_review_rejection_requires_reason_and_is_terminal(self):
        submitted = submit_catalog_approval(
            self.case, actor_principal_id="AGENT-PREPARER",
            occurred_at="2026-11-29T10:01:00Z",
        )
        with self.assertRaises(CatalogApprovalError):
            record_independent_catalog_review(
                submitted, reviewer_principal_id="AGENT-REVIEWER",
                approved=False, reason="", occurred_at="2026-11-29T10:02:00Z",
            )
        rejected = record_independent_catalog_review(
            submitted, reviewer_principal_id="AGENT-REVIEWER",
            approved=False, reason="Missing evidence", occurred_at="2026-11-29T10:02:00Z",
        )
        self.assertEqual(rejected.status, CatalogApprovalStatus.REJECTED)
        with self.assertRaises(CatalogApprovalError):
            record_ceo_catalog_approval(
                rejected, ceo_principal_id="AGENT-CEO", approved=True,
                reason="", occurred_at="2026-11-29T10:03:00Z",
            )

    def test_both_ceo_and_department_director_approvals_are_required(self):
        reviewed = self.submitted_and_reviewed()
        ceo_approved = record_ceo_catalog_approval(
            reviewed, ceo_principal_id="AGENT-CEO", approved=True,
            reason="Executive approval", occurred_at="2026-11-29T10:03:00Z",
        )
        self.assertEqual(ceo_approved.status, CatalogApprovalStatus.AWAITING_APPROVALS)
        self.assertEqual(ceo_approved.ceo_outcome, "approved")
        final = record_department_director_catalog_approval(
            ceo_approved, department_director_principal_id="AGENT-DIRECTOR",
            approved=True, reason="Department approval",
            occurred_at="2026-11-29T10:04:00Z",
        )
        self.assertEqual(final.status, CatalogApprovalStatus.APPROVED)

    def test_department_director_may_approve_before_ceo_but_case_stays_pending(self):
        reviewed = self.submitted_and_reviewed()
        director_approved = record_department_director_catalog_approval(
            reviewed, department_director_principal_id="AGENT-DIRECTOR",
            approved=True, reason="", occurred_at="2026-11-29T10:03:00Z",
        )
        self.assertEqual(director_approved.status, CatalogApprovalStatus.AWAITING_APPROVALS)
        final = record_ceo_catalog_approval(
            director_approved, ceo_principal_id="AGENT-CEO", approved=True,
            reason="", occurred_at="2026-11-29T10:04:00Z",
        )
        self.assertEqual(final.status, CatalogApprovalStatus.APPROVED)

    def test_ceo_and_department_director_must_be_distinct_from_each_other(self):
        reviewed = self.submitted_and_reviewed()
        ceo_approved = record_ceo_catalog_approval(
            reviewed, ceo_principal_id="AGENT-SAME", approved=True,
            reason="", occurred_at="2026-11-29T10:03:00Z",
        )
        with self.assertRaises(CatalogApprovalError):
            record_department_director_catalog_approval(
                ceo_approved, department_director_principal_id="AGENT-SAME",
                approved=True, reason="", occurred_at="2026-11-29T10:04:00Z",
            )

    def test_ceo_and_department_director_must_be_independent_of_review_and_each_other(self):
        reviewed = self.submitted_and_reviewed()
        for actor in ("AGENT-PREPARER", "AGENT-REVIEWER"):
            with self.subTest(role="ceo", actor=actor), self.assertRaises(CatalogApprovalError):
                record_ceo_catalog_approval(
                    reviewed, ceo_principal_id=actor, approved=True,
                    reason="", occurred_at="2026-11-29T10:03:00Z",
                )
        for actor in ("AGENT-REVIEWER",):
            with self.subTest(role="director", actor=actor), self.assertRaises(CatalogApprovalError):
                record_department_director_catalog_approval(
                    reviewed, department_director_principal_id=actor,
                    approved=True, reason="", occurred_at="2026-11-29T10:03:00Z",
                )

    def test_department_director_may_be_the_package_preparer(self):
        submitted = submit_catalog_approval(
            self.case, actor_principal_id="AGENT-PREPARER",
            occurred_at="2026-11-29T10:01:00Z",
        )
        reviewed = record_independent_catalog_review(
            submitted, reviewer_principal_id="AGENT-REVIEWER",
            approved=True, reason="Independent review passed",
            occurred_at="2026-11-29T10:02:00Z",
        )
        ceo_approved = record_ceo_catalog_approval(
            reviewed, ceo_principal_id="AGENT-CEO", approved=True,
            reason="", occurred_at="2026-11-29T10:03:00Z",
        )
        final = record_department_director_catalog_approval(
            ceo_approved, department_director_principal_id="AGENT-PREPARER",
            approved=True, reason="Department owner approval",
            occurred_at="2026-11-29T10:04:00Z",
        )
        self.assertEqual(final.status, CatalogApprovalStatus.APPROVED)

    def test_rejection_by_either_approver_requires_reason(self):
        reviewed = self.submitted_and_reviewed()
        for actor_kind in ("ceo", "director"):
            with self.subTest(actor_kind=actor_kind):
                with self.assertRaises(CatalogApprovalError):
                    if actor_kind == "ceo":
                        record_ceo_catalog_approval(
                            reviewed, ceo_principal_id="AGENT-CEO", approved=False,
                            reason="", occurred_at="2026-11-29T10:03:00Z",
                        )
                    else:
                        record_department_director_catalog_approval(
                            reviewed, department_director_principal_id="AGENT-DIRECTOR",
                            approved=False, reason="", occurred_at="2026-11-29T10:03:00Z",
                        )

    def test_approval_case_is_bound_to_exact_package_version_scope_and_digest(self):
        with self.assertRaises(CatalogApprovalError):
            replace(self.case, package_fingerprint="not-a-digest")
        with self.assertRaises(CatalogApprovalError):
            replace(self.case, scope="BUS-HOLDING")
        with self.assertRaises(CatalogApprovalError):
            replace(self.case, preparer_principal_id="")

    def test_inconsistent_approved_record_is_rejected(self):
        with self.assertRaises(CatalogApprovalError):
            replace(self.case, status=CatalogApprovalStatus.APPROVED)
        reviewed = self.submitted_and_reviewed()
        with self.assertRaises(CatalogApprovalError):
            replace(
                reviewed, status=CatalogApprovalStatus.APPROVED,
                ceo_principal_id="AGENT-CEO", ceo_outcome="approved",
            )

    def test_withdrawal_requires_preparer_reason_and_nonterminal_state(self):
        with self.assertRaises(CatalogApprovalError):
            withdraw_catalog_approval(
                self.case, actor_principal_id="AGENT-OTHER",
                reason="Stop", occurred_at="2026-11-29T10:01:00Z",
            )
        withdrawn = withdraw_catalog_approval(
            self.case, actor_principal_id="AGENT-PREPARER",
            reason="Superseded", occurred_at="2026-11-29T10:01:00Z",
        )
        self.assertEqual(withdrawn.status, CatalogApprovalStatus.WITHDRAWN)
        with self.assertRaises(CatalogApprovalError):
            withdraw_catalog_approval(
                withdrawn, actor_principal_id="AGENT-PREPARER",
                reason="Again", occurred_at="2026-11-29T10:02:00Z",
            )

    def test_reviewed_package_cannot_be_reapproved_or_changed_after_terminal_state(self):
        reviewed = self.submitted_and_reviewed()
        final = record_ceo_catalog_approval(
            record_department_director_catalog_approval(
                reviewed, department_director_principal_id="AGENT-DIRECTOR",
                approved=True, reason="", occurred_at="2026-11-29T10:03:00Z",
            ),
            ceo_principal_id="AGENT-CEO", approved=True,
            reason="", occurred_at="2026-11-29T10:04:00Z",
        )
        with self.assertRaises(CatalogApprovalError):
            record_ceo_catalog_approval(
                final, ceo_principal_id="AGENT-CEO-2", approved=True,
                reason="", occurred_at="2026-11-29T10:05:00Z",
            )


if __name__ == "__main__":
    unittest.main()
