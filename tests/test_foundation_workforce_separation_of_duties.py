import unittest

from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, EvidenceRecord,
    EvidenceStatus, Group, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository
from group_foundation.workforce_separation_of_duties import (
    FoundationEmployeeSoDEvidenceResolver,
    FoundationSeparationOfDutiesError,
    FoundationSeparationOfDutiesEvaluator,
    SOD_EVIDENCE_MEDIA_TYPE,
    SeparationOfDutiesPolicy,
)


SCOPE = Scope("GROUP-1", company_id="COMPANY-1", business_id="BUSINESS-1")
POLICY_REF = "evidence://group/sod-policy"
EMPLOYEE_SOD_REF = "evidence://employee/sod-assessment"


def evidence(evidence_id, evidence_ref, resource_type, resource_id, media_type):
    return EvidenceRecord(
        evidence_id=evidence_id, evidence_ref=evidence_ref,
        resource_type=resource_type, resource_id=resource_id,
        filename=f"{evidence_id}.json", declared_media_type=media_type,
        size_bytes=20, sha256="a" * 64, storage_key=f"evidence/{evidence_id}",
        uploaded_by="EMP-1", status=EvidenceStatus.INTEGRITY_VERIFIED,
        created_at="2026-12-01T00:00:00+00:00",
        verified_at="2026-12-01T00:01:00+00:00",
    )


class FoundationSeparationOfDutiesEvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryRegistryRepository()
        self.repository.add_group(Group("GROUP-1", "Group"))
        self.repository.add_company(Company("COMPANY-1", "GROUP-1", "Company"))
        self.repository.add_business(Business("BUSINESS-1", "GROUP-1", "COMPANY-1", "Business"))
        self.repository.add_employee(Employee("EMP-1", "Candidate"))
        self.repository.add_evidence_record(evidence(
            "EV-POLICY", POLICY_REF, "group", "GROUP-1", "application/pdf",
        ))
        self.repository.add_evidence_record(evidence(
            "EV-SOD", EMPLOYEE_SOD_REF, "employee", "EMP-1", SOD_EVIDENCE_MEDIA_TYPE,
        ))
        self.policy = SeparationOfDutiesPolicy(
            policy_id="POLICY-SOD", version="1.0",
            group_id="GROUP-1",
            incompatible_role_pairs=(("ROLE-PAYMENT-APPROVER", "ROLE-PAYMENT-PREPARER"),),
            approved_by="OWNER",
            approved_at="2026-12-01T00:00:00+00:00",
            approval_evidence_ref=POLICY_REF,
        )
        self.evaluator = FoundationSeparationOfDutiesEvaluator(
            repository=self.repository, policy=self.policy,
        )

    def test_no_conflict_returns_employee_evidence_and_does_not_mutate_foundation(self):
        before = (
            dict(self.repository.assignments),
            dict(self.repository.evidence_records),
            tuple(self.repository.audit_events),
        )
        result = self.evaluator.verify(
            employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
        )
        self.assertTrue(result.clear)
        self.assertEqual(result.evidence_ref, EMPLOYEE_SOD_REF)
        self.assertEqual(before, (
            self.repository.assignments,
            self.repository.evidence_records,
            tuple(self.repository.audit_events),
        ))

    def test_exact_incompatible_active_role_is_a_conflict(self):
        self.repository.add_assignment(Assignment(
            "ASSIGN-APPROVER", "EMP-1", "ROLE-PAYMENT-APPROVER",
            SCOPE, AssignmentStatus.ASSIGNED,
        ))
        result = self.evaluator.verify(
            employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
        )
        self.assertFalse(result.clear)

    def test_group_scope_assignment_overlaps_company_business_scope(self):
        self.repository.add_assignment(Assignment(
            "ASSIGN-APPROVER", "EMP-1", "ROLE-PAYMENT-APPROVER",
            Scope("GROUP-1"), AssignmentStatus.ACCEPTED,
        ))
        result = self.evaluator.verify(
            employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
        )
        self.assertFalse(result.clear)

    def test_inactive_or_non_overlapping_assignments_do_not_conflict(self):
        self.repository.add_assignment(Assignment(
            "ASSIGN-INACTIVE", "EMP-1", "ROLE-PAYMENT-APPROVER",
            SCOPE, AssignmentStatus.CANCELLED,
        ))
        self.repository.add_assignment(Assignment(
            "ASSIGN-OTHER-COMPANY", "EMP-1", "ROLE-PAYMENT-APPROVER",
            Scope("GROUP-1", company_id="COMPANY-OTHER"),
            AssignmentStatus.ASSIGNED,
        ))
        result = self.evaluator.verify(
            employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
        )
        self.assertTrue(result.clear)

    def test_unconfigured_or_similar_role_ids_are_not_inferred_as_conflicts(self):
        self.repository.add_assignment(Assignment(
            "ASSIGN-SIMILAR", "EMP-1", "PAYMENT_APPROVER",
            SCOPE, AssignmentStatus.ASSIGNED,
        ))
        result = self.evaluator.verify(
            employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
        )
        self.assertTrue(result.clear)

    def test_missing_employee_sod_evidence_fails_closed(self):
        self.repository.evidence_records.pop("EV-SOD")
        with self.assertRaises(FoundationSeparationOfDutiesError):
            self.evaluator.verify(
                employee_id="EMP-1", role_id="ROLE-PAYMENT-PREPARER", scope=SCOPE,
            )

    def test_policy_approval_evidence_must_be_verified_and_group_scoped(self):
        self.repository.evidence_records["EV-POLICY"] = evidence(
            "EV-POLICY", POLICY_REF, "company", "COMPANY-1", "application/pdf",
        )
        with self.assertRaises(FoundationSeparationOfDutiesError):
            FoundationSeparationOfDutiesEvaluator(
                repository=self.repository, policy=self.policy,
            )

    def test_policy_rejects_duplicate_and_self_conflict_pairs(self):
        with self.assertRaises(ValueError):
            SeparationOfDutiesPolicy(
                policy_id="P", version="1", group_id="GROUP-1",
                incompatible_role_pairs=(("A", "B"), ("B", "A")),
                approved_by="OWNER", approved_at="2026-12-01T00:00:00+00:00",
                approval_evidence_ref=POLICY_REF,
            )
        with self.assertRaises(ValueError):
            SeparationOfDutiesPolicy(
                policy_id="P", version="1", group_id="GROUP-1",
                incompatible_role_pairs=(("A", "A"),),
                approved_by="OWNER", approved_at="2026-12-01T00:00:00+00:00",
                approval_evidence_ref=POLICY_REF,
            )


if __name__ == "__main__":
    unittest.main()
