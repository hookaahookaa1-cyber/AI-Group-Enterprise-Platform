import sqlite3
import unittest

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tasks.sla_escalation import SQLiteSLAReviewCaseRepository
from group_operating_systems.tasks.sla_review_workflow import (
    SLAReviewCaseWorkflow, SQLiteSLAReviewWorkflowRepository,
)
from group_operating_systems.tasks.sla_repository import SQLiteSLARepository
from group_operating_systems.tasks.sla_models import SLAProfile, TaskSLARecord
from group_operating_systems.tasks.sla_review_reporting import (
    SLAReviewOperationalReportService,
)


def context():
    return TrustedRequestContext(
        TrustedPrincipal("principal:reporter", "EMP-REPORTER",
                         "https://identity.example", "principal:reporter"),
        "2026-11-28T12:00:00+00:00", "verified_external_credential",
    )


class ContextVerifier:
    def verify(self, value): return value


class Authorizer:
    def __init__(self, deny=False): self.deny = deny; self.calls = []
    def require_scope(self, employee, permission, scope):
        self.calls.append((employee, permission, scope))
        if self.deny: raise PermissionError("denied")


class Audit:
    def __init__(self): self.events = []
    def record_sla_review_report_event(self, **event): self.events.append(event)


class SLAReviewOperationalReportingTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.other_scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-002")
        self.cases = SQLiteSLAReviewCaseRepository(self.db)
        self.workflows = SQLiteSLAReviewWorkflowRepository(self.db)
        self.slas = SQLiteSLARepository(self.db)
        self.slas.create_profile(SLAProfile(
            "PROFILE-001", self.scope, "OPS-001", "normal", 60, 120,
            "EMP-OWNER", "2026-11-28T00:00:00+00:00", "approval://sla/001",
        ))
        self.slas.create_record(TaskSLARecord(
            "SLA-001", "TASK-001", self.scope, "OPS-001", "normal",
            "2026-11-28T08:00:00+00:00", "2026-11-28T09:00:00+00:00",
            "2026-11-28T10:00:00+00:00",
        ))
        self.case, _ = self.cases.create_or_get(
            business_id="BUS-001", group_id="GROUP-001", company_id="COMP-001",
            service_id="OPS-001", sla_id="SLA-001", task_id="TASK-001",
            review_type="TARGET_DUE_REVIEW",
            first_seen_at="2026-11-28T09:30:00+00:00", source_event_id="event-001",
        )
        self.other, _ = self.cases.create_or_get(
            business_id="BUS-002", group_id="GROUP-001", company_id="COMP-001",
            service_id="OPS-001", sla_id="SLA-OTHER", task_id="TASK-OTHER",
            review_type="TARGET_DUE_REVIEW",
            first_seen_at="2026-11-28T09:30:00+00:00", source_event_id="event-002",
        )
        self.authorizer = Authorizer()
        self.audit = Audit()
        self.now = "2026-11-28T11:00:00+00:00"
        self.service = SLAReviewOperationalReportService(
            context_verifier=ContextVerifier(), authorizer=self.authorizer,
            case_repository=self.cases, workflow_repository=self.workflows,
            sla_repository=self.slas, audit_sink=self.audit,
            clock=lambda: self.now,
        )

    def tearDown(self): self.db.close()

    def test_exact_scope_counts_age_and_profile_backed_overdue_without_mutation(self):
        before = self.db.total_changes
        report = self.service.build(context(), scope=self.scope, correlation_id="corr-001")
        self.assertEqual(report.total_cases, 1)
        self.assertEqual(report.status_counts, (("REVIEW_REQUIRED", 1),))
        self.assertEqual(report.open_cases, 1)
        self.assertEqual(report.overdue_cases, 1)
        self.assertEqual(report.cases[0].age_seconds, 5400)
        self.assertEqual(report.cases[0].overdue_basis, "profile_escalation_target")
        self.assertEqual(self.db.total_changes, before)
        self.assertEqual(self.authorizer.calls[0][1], "operations.sla.review.report")
        self.assertEqual(self.audit.events[0]["case_count"], 1)

    def test_no_profile_or_record_means_no_inferred_overdue_deadline(self):
        report = self.service.build(context(), scope=self.other_scope, correlation_id="corr-002")
        self.assertEqual(report.total_cases, 1)
        self.assertEqual(report.overdue_cases, 0)
        self.assertIsNone(report.cases[0].overdue_basis)

    def test_denial_and_naive_timestamp_fail_closed(self):
        self.authorizer.deny = True
        with self.assertRaises(PermissionError):
            self.service.build(context(), scope=self.scope, correlation_id="corr-003")
        self.authorizer.deny = False
        self.now = "2026-11-28T11:00:00"
        with self.assertRaises(ValueError):
            self.service.build(context(), scope=self.scope, correlation_id="corr-004")

    def test_workflow_status_and_reviewer_are_reflected(self):
        self.workflows.save(SLAReviewCaseWorkflow(
            self.case.case_id, "BUS-001", "EMP-REVIEWER", "IN_REVIEW",
            "", (), "2026-11-28T10:00:00+00:00", 1,
        ), expected_version=None)
        report = self.service.build(context(), scope=self.scope, correlation_id="corr-005")
        self.assertEqual(report.status_counts, (("IN_REVIEW", 1),))
        self.assertEqual(report.cases[0].reviewer_employee_id, "EMP-REVIEWER")


if __name__ == "__main__":
    unittest.main()
