import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError, RecordNotFoundError
from group_foundation.evidence import InMemoryEvidenceContentStore
from group_foundation.models import EvidenceStatus
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class ApprovalEvidenceLinkageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "approval-evidence.sqlite3"
        self.repository = SQLiteRegistryRepository(self.db_path)
        self.store = InMemoryEvidenceContentStore()
        self.app = FoundationApplication(self.repository, evidence_content_store=self.store)
        self.app.create_group("G-1", "Group")
        self.app.create_company("C-1", "G-1", "Company")
        self.app.create_business("B-1", "G-1", "C-1", "Business")
        for employee_id in ("EMP-REQUESTER", "EMP-PREPARER", "EMP-REVIEWER", "EMP-OTHER"):
            self.app.create_employee(employee_id, employee_id)
        self.app.create_permission_definition(
            permission_id="finance.commit", description="Owner-controlled action",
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
        self.app.create_approval_request(
            request_id="APR-1", action="finance.commit", business_id="B-1",
            requester_id="EMP-REQUESTER", preparer_id="EMP-PREPARER",
        )

    def tearDown(self):
        try:
            self.repository.close()
        except Exception:
            pass
        self.temp.cleanup()

    def _register(self, evidence_id="EV-1", resource_id="APR-1", uploader="EMP-REQUESTER"):
        record = self.app.evidence.register(
            evidence_id=evidence_id, resource_type="approval_request",
            resource_id=resource_id, filename="supporting-quote.pdf",
            declared_media_type="application/pdf", content=b"quote-content",
            uploaded_by=uploader,
        )
        return self.app.evidence.verify_integrity(evidence_id)

    def test_verified_evidence_can_be_attached_and_survives_sqlite_reopen(self):
        verified = self._register()
        attached = self.app.attach_approval_evidence(
            "APR-1", evidence_ref=verified.evidence_ref, actor_id="EMP-REQUESTER",
        )
        self.assertIn(verified.evidence_ref, attached.evidence_refs)
        submitted = self.app.submit_approval_request("APR-1", actor_id="EMP-REQUESTER")
        self.assertEqual("submitted", submitted.status.value)
        self.repository.close()
        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            self.assertIn(verified.evidence_ref, reopened.approval_requests["APR-1"].evidence_refs)
            self.assertEqual(
                EvidenceStatus.INTEGRITY_VERIFIED,
                reopened.evidence_records["EV-1"].status,
            )
        finally:
            reopened.close()

    def test_unverified_evidence_cannot_be_attached(self):
        record = self.app.evidence.register(
            evidence_id="EV-2", resource_type="approval_request",
            resource_id="APR-1", filename="quote.pdf",
            declared_media_type="application/pdf", content=b"quote",
            uploaded_by="EMP-REQUESTER",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.attach_approval_evidence(
                "APR-1", evidence_ref=record.evidence_ref, actor_id="EMP-REQUESTER",
            )

    def test_evidence_for_another_request_cannot_be_attached(self):
        self.app.create_approval_request(
            request_id="APR-2", action="finance.commit", business_id="B-1",
            requester_id="EMP-REQUESTER", preparer_id="EMP-PREPARER",
        )
        verified = self._register(evidence_id="EV-3", resource_id="APR-2")
        with self.assertRaises(AccessDeniedError):
            self.app.attach_approval_evidence(
                "APR-1", evidence_ref=verified.evidence_ref, actor_id="EMP-REQUESTER",
            )

    def test_only_requester_can_attach_evidence(self):
        verified = self._register(evidence_id="EV-4")
        with self.assertRaises(AccessDeniedError):
            self.app.attach_approval_evidence(
                "APR-1", evidence_ref=verified.evidence_ref, actor_id="EMP-OTHER",
            )

    def test_submission_rejects_registered_evidence_that_later_fails_integrity(self):
        verified = self._register(evidence_id="EV-5")
        self.app.attach_approval_evidence(
            "APR-1", evidence_ref=verified.evidence_ref, actor_id="EMP-REQUESTER",
        )
        stored, created_at = self.store._objects[("approval_request:APR-1", verified.storage_key)]
        self.store._objects[("approval_request:APR-1", verified.storage_key)] = (b"tampered", created_at)
        failed = self.app.evidence.verify_integrity("EV-5")
        self.assertEqual(EvidenceStatus.INTEGRITY_FAILED, failed.status)
        with self.assertRaises(AccessDeniedError):
            self.app.submit_approval_request("APR-1", actor_id="EMP-REQUESTER")

    def test_requester_cannot_submit_evidence_uploaded_by_another_employee(self):
        self.app.create_approval_request(
            request_id="APR-4", action="finance.commit", business_id="B-1",
            requester_id="EMP-REQUESTER", preparer_id="EMP-PREPARER",
        )
        verified = self._register(
            evidence_id="EV-6", resource_id="APR-4", uploader="EMP-OTHER",
        )
        from dataclasses import replace
        request = self.repository.approval_requests["APR-4"]
        self.repository.update_approval_request(replace(
            request, evidence_refs=(verified.evidence_ref,),
        ))
        with self.assertRaises(AccessDeniedError):
            self.app.submit_approval_request("APR-4", actor_id="EMP-REQUESTER")

    def test_unregistered_evidence_scheme_reference_cannot_be_submitted(self):
        self.app.withdraw_approval_request(
            "APR-1", actor_id="EMP-REQUESTER", reason="reset test request",
        )
        self.app.create_approval_request(
            request_id="APR-3", action="finance.commit", business_id="B-1",
            requester_id="EMP-REQUESTER", preparer_id="EMP-PREPARER",
            evidence_refs=("evidence://missing",),
        )
        with self.assertRaises(RecordNotFoundError):
            self.app.submit_approval_request("APR-3", actor_id="EMP-REQUESTER")


    def test_submission_rehashes_content_even_when_last_status_is_still_verified(self):
        verified = self._register(evidence_id="EV-LIVE-1")
        self.app.attach_approval_evidence(
            "APR-1", evidence_ref=verified.evidence_ref, actor_id="EMP-REQUESTER",
        )
        # Tamper the backing bytes without updating the persisted status.
        stored, created_at = self.store._objects[("approval_request:APR-1", verified.storage_key)]
        self.store._objects[("approval_request:APR-1", verified.storage_key)] = (b"changed after verification", created_at)
        with self.assertRaises(AccessDeniedError):
            self.app.submit_approval_request("APR-1", actor_id="EMP-REQUESTER")
        self.assertEqual(
            EvidenceStatus.INTEGRITY_FAILED,
            self.repository.evidence_records["EV-LIVE-1"].status,
        )

    def test_final_owner_decision_rechecks_integrity_after_independent_review(self):
        verified = self._register(evidence_id="EV-LIVE-2")
        self.app.attach_approval_evidence(
            "APR-1", evidence_ref=verified.evidence_ref, actor_id="EMP-REQUESTER",
        )
        self.app.submit_approval_request("APR-1", actor_id="EMP-REQUESTER")
        self.app.review_approval_request(
            "APR-1", reviewer_id="EMP-REVIEWER", approved=True,
        )
        stored, created_at = self.store._objects[("approval_request:APR-1", verified.storage_key)]
        self.store._objects[("approval_request:APR-1", verified.storage_key)] = (b"changed after review", created_at)
        with self.assertRaises(AccessDeniedError):
            self.app.decide_approval_request(
                "APR-1", approver_id="OWNER", approved=True,
            )
        self.assertEqual(
            EvidenceStatus.INTEGRITY_FAILED,
            self.repository.evidence_records["EV-LIVE-2"].status,
        )


    def test_wrong_request_binding_is_rejected_before_live_content_read(self):
        self.app.create_approval_request(
            request_id="APR-SEC-1", action="finance.commit", business_id="B-1",
            requester_id="EMP-REQUESTER", preparer_id="EMP-PREPARER",
        )
        verified = self._register(evidence_id="EV-SEC-1", resource_id="APR-SEC-1")
        calls = []
        self.app.access.evidence_integrity_verifier = lambda evidence_id: calls.append(evidence_id) or True
        with self.assertRaises(AccessDeniedError):
            self.app.attach_approval_evidence(
                "APR-1", evidence_ref=verified.evidence_ref, actor_id="EMP-REQUESTER",
            )
        self.assertEqual([], calls)

    def test_wrong_uploader_is_rejected_before_live_content_read(self):
        self.app.create_approval_request(
            request_id="APR-SEC-2", action="finance.commit", business_id="B-1",
            requester_id="EMP-REQUESTER", preparer_id="EMP-PREPARER",
        )
        verified = self._register(
            evidence_id="EV-SEC-2", resource_id="APR-SEC-2", uploader="EMP-OTHER",
        )
        from dataclasses import replace
        request = self.repository.approval_requests["APR-SEC-2"]
        self.repository.update_approval_request(replace(
            request, evidence_refs=(verified.evidence_ref,),
        ))
        calls = []
        self.app.access.evidence_integrity_verifier = lambda evidence_id: calls.append(evidence_id) or True
        with self.assertRaises(AccessDeniedError):
            self.app.submit_approval_request("APR-SEC-2", actor_id="EMP-REQUESTER")
        self.assertEqual([], calls)


if __name__ == "__main__":
    unittest.main()
