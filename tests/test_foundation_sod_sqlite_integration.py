import tempfile
import unittest
from pathlib import Path
from dataclasses import replace

from group_foundation.application import FoundationApplication
from group_foundation.evidence import InMemoryEvidenceContentStore
from group_foundation.models import AssignmentStatus, Scope
from group_foundation.sod_policy_registry import (
    SQLiteSeparationOfDutiesPolicyRepository, SoDPolicyNotFound,
)
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.workforce_separation_of_duties import (
    FoundationSeparationOfDutiesEvaluator,
    SOD_EVIDENCE_MEDIA_TYPE,
    SOD_POLICY_APPROVAL_ACTION,
    SeparationOfDutiesPolicy,
)
from group_operating_systems.workforce.foundation_candidate_verification import (
    FoundationCandidateVerificationAdapter,
)


class FoundationSoDSQLiteIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repository = SQLiteRegistryRepository(Path(self.temp.name) / "foundation.sqlite3")
        self.evidence_store = InMemoryEvidenceContentStore()
        self.app = FoundationApplication(
            self.repository, evidence_content_store=self.evidence_store,
        )
        self.app.create_group("G-SOD", "SoD Group")
        self.app.create_company("C-SOD", "G-SOD", "SoD Company")
        self.app.create_business("B-SOD", "G-SOD", "C-SOD", "SoD Business")
        for employee_id in (
            "EMP-OWNER", "EMP-REQUESTER", "EMP-PREPARER", "EMP-REVIEWER", "EMP-CANDIDATE",
        ):
            self.app.create_employee(employee_id, employee_id, workforce_type="human")
        self.app.create_identity("OWNER", "EMP-OWNER", principal_type="human", status="active")
        self.app.create_identity(
            "IDENTITY-CANDIDATE", "EMP-CANDIDATE",
            principal_type="human", status="active",
        )
        self.app.create_role("ROLE-ANALYST", "Market Analyst")
        self.app.create_role("ROLE-APPROVER", "Payment Approver")
        self.app.create_assignment(
            "ASSIGN-ANALYST", "EMP-CANDIDATE", "ROLE-ANALYST",
            Scope("G-SOD", company_id="C-SOD", business_id="B-SOD"),
            status=AssignmentStatus.ASSIGNED,
        )
        self.app.create_assignment(
            "ASSIGN-APPROVER", "EMP-CANDIDATE", "ROLE-APPROVER",
            Scope("G-SOD", company_id="C-SOD", business_id="B-SOD"),
            status=AssignmentStatus.ACCEPTED,
        )

        self.app.create_permission_definition(
            permission_id=SOD_POLICY_APPROVAL_ACTION,
            description="Owner approval of exact SoD policy payload",
            owner_reserved=True, actor_id="OWNER",
        )
        self.app.transition_permission_definition(
            SOD_POLICY_APPROVAL_ACTION, target="active", actor_id="OWNER",
        )
        self.app.create_authority_rule(
            rule_id="AR-SOD-GROUP", action=SOD_POLICY_APPROVAL_ACTION,
            scope_key="group:G-SOD", approver_type="OWNER_ONLY",
            independent_review_required=True, actor_id="OWNER",
        )
        self.app.transition_authority_rule(
            "AR-SOD-GROUP", target="active", actor_id="OWNER",
        )

        self.policy = SeparationOfDutiesPolicy(
            policy_id="SOD-POLICY", version="1.0", group_id="G-SOD",
            incompatible_role_pairs=(("ROLE-ANALYST", "ROLE-APPROVER"),),
            approval_request_id="APR-SOD-POLICY",
            approval_evidence_ref="evidence://EV-SOD-POLICY",
        )
        self.app.create_scoped_approval_request(
            request_id="APR-SOD-POLICY",
            action=SOD_POLICY_APPROVAL_ACTION,
            scope=Scope("G-SOD"),
            requester_id="EMP-REQUESTER",
            preparer_id="EMP-PREPARER",
            evidence_refs=(self.policy.approval_evidence_ref,),
        )
        self.app.evidence.register(
            evidence_id="EV-SOD-POLICY",
            resource_type="approval_request", resource_id="APR-SOD-POLICY",
            filename="sod-policy.json", declared_media_type="application/json",
            content=self.policy.canonical_content(), uploaded_by="EMP-REQUESTER",
        )
        self.app.evidence.verify_integrity("EV-SOD-POLICY")
        self.app.submit_approval_request(
            "APR-SOD-POLICY", actor_id="EMP-REQUESTER",
        )
        self.app.review_approval_request(
            "APR-SOD-POLICY", reviewer_id="EMP-REVIEWER",
            approved=True, reason="Independent SoD policy review completed",
        )
        self.app.decide_approval_request(
            "APR-SOD-POLICY", approver_id="OWNER",
            approved=True, reason="Owner approves exact SoD policy version",
        )

        self.policy_repository = SQLiteSeparationOfDutiesPolicyRepository(
            self.repository.connection,
        )
        self.policy_repository.create_draft(
            self.policy, foundation_repository=self.repository,
            actor_id="EMP-PREPARER",
        )
        self.policy_repository.approve(
            "SOD-POLICY", "1.0",
            foundation_repository=self.repository, owner_id="OWNER",
            evidence_integrity_verifier=self.app.evidence_integrity_verifier,
        )

        self.app.evidence.register(
            evidence_id="EV-CANDIDATE-IDENTITY",
            resource_type="employee", resource_id="EMP-CANDIDATE",
            filename="identity-assignment-review.pdf",
            declared_media_type="application/pdf",
            content=b"identity and assignment evidence",
            uploaded_by="EMP-CANDIDATE",
        )
        self.app.evidence.verify_integrity("EV-CANDIDATE-IDENTITY")
        self.app.evidence.register(
            evidence_id="EV-CANDIDATE-SOD",
            resource_type="employee", resource_id="EMP-CANDIDATE",
            filename="sod-assessment.json",
            declared_media_type=SOD_EVIDENCE_MEDIA_TYPE,
            content=b'{"review":"SoD assessment evidence"}',
            uploaded_by="EMP-CANDIDATE",
        )
        self.app.evidence.verify_integrity("EV-CANDIDATE-SOD")

        self.evaluator = FoundationSeparationOfDutiesEvaluator(
            repository=self.repository,
            policy_repository=self.policy_repository,
            policy_id="SOD-POLICY", group_id="G-SOD", owner_id="OWNER",
            evidence_integrity_verifier=self.app.evidence_integrity_verifier,
        )
        self.adapter = FoundationCandidateVerificationAdapter(
            repository=self.repository,
            separation_of_duties_verifier=self.evaluator,
            evidence_integrity_verifier=self.app.evidence_integrity_verifier,
        )

    def tearDown(self):
        self.repository.close()
        self.temp.cleanup()

    def test_real_sqlite_owner_approval_policy_and_candidate_adapter_integrate_read_only(self):
        before_assignments = dict(self.repository.assignments)
        before_evidence = dict(self.repository.evidence_records)
        before_audit = tuple(self.repository.audit_events)

        result = self.adapter.verify(
            employee_id="EMP-CANDIDATE",
            role_title="Market Analyst",
            scope=Scope("G-SOD", company_id="C-SOD", business_id="B-SOD"),
            evidence_ref="evidence://EV-CANDIDATE-IDENTITY",
        )

        self.assertTrue(result.identity_verified)
        self.assertTrue(result.active)
        self.assertTrue(result.role_assignment_active)
        self.assertFalse(result.separation_of_duties_clear)
        self.assertEqual(result.role_assignment_ref, "ASSIGN-ANALYST")
        self.assertEqual(
            result.separation_of_duties_evidence_ref,
            "evidence://EV-CANDIDATE-SOD",
        )
        self.assertEqual(
            result.separation_of_duties_policy_ref,
            "foundation-sod-policy://SOD-POLICY@1.0",
        )
        self.assertEqual(self.repository.assignments, before_assignments)
        self.assertEqual(self.repository.evidence_records, before_evidence)
        self.assertEqual(tuple(self.repository.audit_events), before_audit)


    def test_sod_policy_draft_append_then_error_rolls_back_insert_and_audit_after_reopen(self):
        policy = replace(self.policy, version="2.0")
        original_append = self.repository.append_audit

        def append_then_raise(event):
            original_append(event)
            if event.action == "foundation.sod_policy.create_draft":
                raise RuntimeError("SoD draft append completed then acknowledgement failed")

        self.repository.append_audit = append_then_raise
        try:
            with self.assertRaisesRegex(RuntimeError, "acknowledgement failed"):
                self.policy_repository.create_draft(
                    policy, foundation_repository=self.repository,
                    actor_id="EMP-PREPARER",
                )
        finally:
            self.repository.append_audit = original_append

        with self.assertRaises(SoDPolicyNotFound):
            self.policy_repository.get("SOD-POLICY", "2.0")
        self.assertFalse(any(
            event.action == "foundation.sod_policy.create_draft"
            and event.resource_id == "SOD-POLICY@2.0"
            for event in self.repository.audit_events
        ))
        self.assertFalse(self.repository.connection.in_transaction)

        self.repository.close()
        self.repository = SQLiteRegistryRepository(Path(self.temp.name) / "foundation.sqlite3")
        self.policy_repository = SQLiteSeparationOfDutiesPolicyRepository(
            self.repository.connection,
        )
        with self.assertRaises(SoDPolicyNotFound):
            self.policy_repository.get("SOD-POLICY", "2.0")
        self.assertFalse(any(
            event.action == "foundation.sod_policy.create_draft"
            and event.resource_id == "SOD-POLICY@2.0"
            for event in self.repository.audit_events
        ))

    def test_sod_policy_approval_append_then_error_rolls_back_status_and_audit_after_reopen(self):
        policy = replace(
            self.policy, version="2.0",
            approval_request_id="APR-SOD-POLICY-V2",
            approval_evidence_ref="evidence://EV-SOD-POLICY-V2",
        )
        self.app.create_scoped_approval_request(
            request_id=policy.approval_request_id,
            action=SOD_POLICY_APPROVAL_ACTION,
            scope=Scope("G-SOD"),
            requester_id="EMP-REQUESTER",
            preparer_id="EMP-PREPARER",
            evidence_refs=(policy.approval_evidence_ref,),
        )
        self.app.evidence.register(
            evidence_id="EV-SOD-POLICY-V2",
            resource_type="approval_request", resource_id=policy.approval_request_id,
            filename="sod-policy-v2.json", declared_media_type="application/json",
            content=policy.canonical_content(), uploaded_by="EMP-REQUESTER",
        )
        self.app.evidence.verify_integrity("EV-SOD-POLICY-V2")
        self.app.submit_approval_request(
            policy.approval_request_id, actor_id="EMP-REQUESTER",
        )
        self.app.review_approval_request(
            policy.approval_request_id, reviewer_id="EMP-REVIEWER",
            approved=True, reason="Independent review of SoD policy v2 completed",
        )
        self.app.decide_approval_request(
            policy.approval_request_id, approver_id="OWNER",
            approved=True, reason="Owner approves exact SoD policy v2",
        )
        self.policy_repository.create_draft(
            policy, foundation_repository=self.repository,
            actor_id="EMP-PREPARER",
        )

        original_append = self.repository.append_audit

        def append_then_raise(event):
            original_append(event)
            if event.action == "foundation.sod_policy.approve":
                raise RuntimeError("SoD approval append completed then acknowledgement failed")

        self.repository.append_audit = append_then_raise
        try:
            with self.assertRaisesRegex(RuntimeError, "acknowledgement failed"):
                self.policy_repository.approve(
                    "SOD-POLICY", "2.0",
                    foundation_repository=self.repository, owner_id="OWNER",
                    evidence_integrity_verifier=self.app.evidence_integrity_verifier,
                )
        finally:
            self.repository.append_audit = original_append

        self.assertEqual(
            "draft", self.policy_repository.get("SOD-POLICY", "2.0").status.value,
        )
        self.assertFalse(any(
            event.action == "foundation.sod_policy.approve"
            and event.resource_id == "SOD-POLICY@2.0"
            for event in self.repository.audit_events
        ))
        self.assertFalse(self.repository.connection.in_transaction)

        self.repository.close()
        self.repository = SQLiteRegistryRepository(Path(self.temp.name) / "foundation.sqlite3")
        self.policy_repository = SQLiteSeparationOfDutiesPolicyRepository(
            self.repository.connection,
        )
        self.assertEqual(
            "draft", self.policy_repository.get("SOD-POLICY", "2.0").status.value,
        )
        self.assertFalse(any(
            event.action == "foundation.sod_policy.approve"
            and event.resource_id == "SOD-POLICY@2.0"
            for event in self.repository.audit_events
        ))


if __name__ == "__main__":
    unittest.main()
