import sqlite3
import unittest
from contextlib import nullcontext

from group_foundation.models import (
    Assignment as FoundationAssignment,
    AssignmentStatus as FoundationAssignmentStatus,
    Business, Company, Employee, Group, IdentityStatus, JobRole,
    PrincipalIdentity, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository
from group_foundation.workforce_identity import FoundationActiveWorkforceAssignmentVerifier
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tasks.sla_escalation import SQLiteSLAReviewCaseRepository
from group_operating_systems.tasks.sla_review_workflow import (
    SLAReviewCaseWorkflowService, SQLiteSLAReviewWorkflowRepository,
    SLAReviewWorkflowError, SLAReviewWorkflowConflict,
    FoundationGatedSLAReviewerVerifier,
)


def actor(employee="EMP-REVIEWER", principal="principal:reviewer"):
    return TrustedRequestContext(
        TrustedPrincipal(principal, employee, "https://identity.example", principal),
        "2026-11-28T10:00:00+00:00", "verified_external_credential",
    )


class ContextVerifier:
    def verify(self, context): return context


class Authorizer:
    def __init__(self, denied=False): self.denied = denied; self.calls = []
    def require_scope(self, employee, permission, scope):
        self.calls.append((employee, permission, scope))
        if self.denied: raise PermissionError("denied")


class ReviewerVerifier:
    def __init__(self, eligible=True): self.eligible = eligible
    def verify_independent_reviewer(self, employee, *, task_id, scope):
        return self.eligible and employee != "EMP-ASSIGNEE"


class EvidenceVerifier:
    def __init__(self, valid=True): self.valid = valid; self.calls = []
    def verify_sla_review_evidence(self, refs, *, case_id, task_id, scope):
        self.calls.append((refs, case_id, task_id, scope))
        return self.valid


class Audit:
    def __init__(self): self.events = []
    def record_sla_review_case_event(self, **event): self.events.append(event)


class SLAReviewCaseWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        self.cases = SQLiteSLAReviewCaseRepository(self.db)
        self.workflows = SQLiteSLAReviewWorkflowRepository(self.db)
        self.case, _ = self.cases.create_or_get(
            business_id="BUS-001", group_id="GROUP-001", company_id="COMP-001",
            service_id="OPS-SVC-001", sla_id="SLA-001", task_id="TASK-001",
            review_type="TARGET_DUE_REVIEW", first_seen_at="2026-11-28T09:00:00+00:00",
            source_event_id="scan-001",
        )
        self.authorizer = Authorizer()
        self.reviewer = ReviewerVerifier()
        self.foundation_registry = InMemoryRegistryRepository()
        self.foundation_registry.add_group(Group("GROUP-001", "AI Group"))
        self.foundation_registry.add_company(Company("COMP-001", "GROUP-001", "Operating Company"))
        self.foundation_registry.add_business(Business("BUS-001", "GROUP-001", "COMP-001", "Operations"))
        self.foundation_registry.add_employee(Employee("EMP-REVIEWER", "SLA reviewer"))
        self.foundation_registry.add_role(JobRole("ROLE-OPS-REVIEW", "Operations SLA reviewer", "D01"))
        self.foundation_registry.add_identity(PrincipalIdentity(
            "IDENTITY-REVIEWER", "EMP-REVIEWER", "human", IdentityStatus.ACTIVE,
        ))
        self.foundation_registry.add_assignment(FoundationAssignment(
            "ASSIGN-REVIEWER", "EMP-REVIEWER", "ROLE-OPS-REVIEW", self.scope,
            FoundationAssignmentStatus.ASSIGNED,
        ))
        self.foundation_assignment_verifier = FoundationActiveWorkforceAssignmentVerifier(
            self.foundation_registry,
        )
        self.gated_reviewer = FoundationGatedSLAReviewerVerifier(
            foundation_assignment_verifier=self.foundation_assignment_verifier,
            independence_verifier=self.reviewer,
            allowed_role_ids=("ROLE-OPS-REVIEW",),
        )
        self.evidence = EvidenceVerifier()
        self.audit = Audit()
        self.now = "2026-11-28T10:00:00+00:00"
        self.service = SLAReviewCaseWorkflowService(
            context_verifier=ContextVerifier(), authorizer=self.authorizer,
            reviewer_verifier=self.gated_reviewer, evidence_verifier=self.evidence,
            case_repository=self.cases, workflow_repository=self.workflows,
            audit_sink=self.audit, transaction_context=lambda: self.db,
            permission_refs={"claim":"operations.sla.review.claim",
                             "decide":"operations.sla.review.decide"},
            clock=lambda: self.now,
        )

    def tearDown(self): self.db.close()

    def test_claim_and_evidence_backed_disposition_are_audited_and_replay_safe(self):
        claimed = self.service.claim(actor(), self.case.case_id, expected_version=1,
                                     idempotency_key="claim-1", correlation_id="corr-1")
        self.assertEqual(claimed.status, "IN_REVIEW")
        self.assertEqual(claimed.reviewer_employee_id, "EMP-REVIEWER")
        self.assertEqual(self.service.claim(actor(), self.case.case_id, expected_version=1,
                         idempotency_key="claim-1", correlation_id="corr-1"), claimed)
        decision = self.service.decide(
            actor(), self.case.case_id, expected_version=2, decision="BREACH_CONFIRMED",
            reason="Verified target failure", evidence_refs=("evidence://sla/001",),
            idempotency_key="decision-1", correlation_id="corr-2",
        )
        self.assertEqual(decision.status, "BREACH_CONFIRMED")
        self.assertEqual(decision.version, 3)
        self.assertEqual(self.service.decide(
            actor(), self.case.case_id, expected_version=2, decision="BREACH_CONFIRMED",
            reason="Verified target failure", evidence_refs=("evidence://sla/001",),
            idempotency_key="decision-1", correlation_id="corr-2"), decision)
        self.assertEqual([e["action"] for e in self.audit.events],
                         ["sla.review_case.claimed", "sla.review_case.dispositioned"])

    def test_independent_reviewer_and_exact_scope_authorization_are_required(self):
        self.reviewer.eligible = False
        with self.assertRaisesRegex(SLAReviewWorkflowError, "not independently eligible"):
            self.service.claim(actor("EMP-ASSIGNEE", "principal:assignee"),
                               self.case.case_id, expected_version=1,
                               idempotency_key="claim-bad", correlation_id="corr")
        self.assertEqual(self.audit.events, [])
        self.assertEqual(self.authorizer.calls[0][2], self.scope)


    def test_suspended_foundation_reviewer_cannot_claim_sla_review_case(self):
        self.foundation_registry.identities["IDENTITY-REVIEWER"] = PrincipalIdentity(
            "IDENTITY-REVIEWER", "EMP-REVIEWER", "human", IdentityStatus.SUSPENDED,
        )
        with self.assertRaisesRegex(SLAReviewWorkflowError, "not independently eligible"):
            self.service.claim(actor(), self.case.case_id, expected_version=1,
                               idempotency_key="claim-suspended", correlation_id="corr")
        self.assertIsNone(self.workflows.get(self.case.case_id))
        self.assertEqual(self.audit.events, [])

    def test_reviewer_without_explicit_foundation_role_cannot_claim(self):
        self.foundation_registry.assignments["ASSIGN-REVIEWER"] = FoundationAssignment(
            "ASSIGN-REVIEWER", "EMP-REVIEWER", "ROLE-OTHER", self.scope,
            FoundationAssignmentStatus.ASSIGNED,
        )
        with self.assertRaisesRegex(SLAReviewWorkflowError, "not independently eligible"):
            self.service.claim(actor(), self.case.case_id, expected_version=1,
                               idempotency_key="claim-wrong-role", correlation_id="corr")
        self.assertIsNone(self.workflows.get(self.case.case_id))
        self.assertEqual(self.audit.events, [])

    def test_evidence_failure_and_stale_version_do_not_disposition_case(self):
        claimed = self.service.claim(actor(), self.case.case_id, expected_version=1,
                                     idempotency_key="claim-1", correlation_id="corr-1")
        self.evidence.valid = False
        with self.assertRaisesRegex(SLAReviewWorkflowError, "unverified"):
            self.service.decide(actor(), self.case.case_id, expected_version=claimed.version,
                decision="NO_BREACH_CONFIRMED", reason="Not substantiated",
                evidence_refs=("evidence://invalid",), idempotency_key="decision-1",
                correlation_id="corr-2")
        self.evidence.valid = True
        with self.assertRaises(SLAReviewWorkflowConflict):
            self.service.decide(actor(), self.case.case_id, expected_version=1,
                decision="NO_BREACH_CONFIRMED", reason="Not substantiated",
                evidence_refs=("evidence://valid",), idempotency_key="decision-2",
                correlation_id="corr-3")
        self.assertEqual(self.workflows.get(self.case.case_id).status, "IN_REVIEW")

    def test_permission_denial_and_empty_evidence_fail_closed(self):
        self.authorizer.denied = True
        with self.assertRaises(PermissionError):
            self.service.claim(actor(), self.case.case_id, expected_version=1,
                               idempotency_key="claim-1", correlation_id="corr")
        self.authorizer.denied = False
        self.service.claim(actor(), self.case.case_id, expected_version=1,
                           idempotency_key="claim-1", correlation_id="corr")
        with self.assertRaisesRegex(ValueError, "Evidence references"):
            self.service.decide(actor(), self.case.case_id, expected_version=2,
                decision="NO_BREACH_CONFIRMED", reason="No breach",
                evidence_refs=(), idempotency_key="decision-1", correlation_id="corr")
        self.assertEqual(self.workflows.get(self.case.case_id).status, "IN_REVIEW")


if __name__ == "__main__":
    unittest.main()
