from datetime import datetime, timezone
from types import SimpleNamespace
import unittest

from group_foundation.models import Scope
from group_operating_systems.research.models import ResearchEvidenceObjectReadReceipt
from tia.agents.d03_evidence_readback import D03ResearchEvidenceReadBackAdapter
from tia.agents.task_payload_provenance import TaskPayloadProvenanceError


class _D03Service:
    def __init__(self, receipt):
        self.receipts = (receipt,)
        self.calls = []

    def read_model_processing_evidence_object(self, context, **kwargs):
        self.calls.append((context, kwargs))
        return self.receipts[0]

    def read_model_processing_evidence_objects(self, context, **kwargs):
        self.calls.append((context, kwargs))
        return self.receipts


class D03ResearchEvidenceReadBackAdapterTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope(group_id="g1", company_id="c1", business_id="b1")
        self.context = object()
        self.kwargs = dict(
            evidence_id="EVD-1",
            evidence_version=3,
            project_id="PROJ-1",
            source_id="SRC-1",
            source_version=5,
            document_ref="object://d03/evidence/1",
            content_hash="a" * 64,
            scope=self.scope,
            context=self.context,
            correlation_id="corr-1",
        )
        self.receipt = ResearchEvidenceObjectReadReceipt(
            evidence_id="EVD-1",
            evidence_version=3,
            project_id="PROJ-1",
            source_id="SRC-1",
            source_record_version=5,
            document_ref="object://d03/evidence/1",
            content_hash="a" * 64,
            size_bytes=128,
            scope=self.scope,
            verifier_id="d03-storage-reader",
            verification_ref="d03-readback-1",
            policy_verification_ref="policy-verification-1",
            transfer_authorization_ref="transfer-authorization-1",
            purpose="model_processing",
            destination_class="unpaid_external_model",
            verified_at="2026-12-23T12:00:00Z",
        )
        self.service = _D03Service(self.receipt)
        self.adapter = D03ResearchEvidenceReadBackAdapter(self.service)

    def test_translates_exact_d03_receipt_and_forwards_scope_authorization_context(self):
        translated = self.adapter.read_and_verify_evidence_object(**self.kwargs)
        self.assertEqual(translated.evidence_id, "EVD-1")
        self.assertEqual(translated.evidence_version, 3)
        self.assertEqual(translated.source_version, 5)
        self.assertEqual(translated.document_ref, self.kwargs["document_ref"])
        self.assertEqual(translated.content_hash, self.kwargs["content_hash"])
        self.assertEqual(translated.size_bytes, 128)
        self.assertEqual(translated.scope, self.scope)
        self.assertEqual(translated.policy_verification_ref, "policy-verification-1")
        self.assertEqual(translated.transfer_authorization_ref, "transfer-authorization-1")
        self.assertEqual(translated.purpose, "model_processing")
        self.assertEqual(translated.destination_class, "unpaid_external_model")
        self.assertEqual(translated.verified_at, datetime(2026, 12, 23, 12, tzinfo=timezone.utc))
        context, forwarded = self.service.calls[0]
        self.assertIs(context, self.context)
        self.assertEqual(forwarded["evidence_id"], "EVD-1")
        self.assertEqual(forwarded["evidence_version"], 3)
        self.assertEqual(forwarded["source_version"], 5)
        self.assertEqual(forwarded["scope"], self.scope)

    def test_rejects_receipt_for_different_evidence_or_document(self):
        self.service.receipts = (ResearchEvidenceObjectReadReceipt(
            evidence_id="EVD-OTHER",
            evidence_version=3,
            project_id="PROJ-1",
            source_id="SRC-1",
            source_record_version=5,
            document_ref="object://d03/evidence/1",
            content_hash="a" * 64,
            size_bytes=128,
            scope=self.scope,
            verifier_id="d03-storage-reader",
            verification_ref="d03-readback-1",
            policy_verification_ref="policy-verification-1",
            transfer_authorization_ref="transfer-authorization-1",
            purpose="model_processing",
            destination_class="unpaid_external_model",
            verified_at="2026-12-23T12:00:00Z",
        ),)
        with self.assertRaises(TaskPayloadProvenanceError):
            self.adapter.read_and_verify_evidence_object(**self.kwargs)

    def test_batch_uses_one_policy_and_transfer_decision_for_exact_evidence_set(self):
        second_request = type(self.kwargs and __import__(
            "tia.agents.d03_evidence_readback", fromlist=["D03EvidenceReadBackRequest"]
        ).D03EvidenceReadBackRequest)(
            evidence_id="EVD-2",
            evidence_version=4,
            project_id="PROJ-1",
            source_id="SRC-1",
            source_version=5,
            document_ref="object://d03/evidence/2",
            content_hash="b" * 64,
        )
        second_receipt = ResearchEvidenceObjectReadReceipt(
            evidence_id="EVD-2",
            evidence_version=4,
            project_id="PROJ-1",
            source_id="SRC-1",
            source_record_version=5,
            document_ref="object://d03/evidence/2",
            content_hash="b" * 64,
            size_bytes=256,
            scope=self.scope,
            verifier_id="d03-storage-reader",
            verification_ref="d03-readback-2",
            policy_verification_ref="policy-verification-1",
            transfer_authorization_ref="transfer-authorization-1",
            purpose="model_processing",
            destination_class="unpaid_external_model",
            verified_at="2026-12-23T12:00:00Z",
        )
        self.service.receipts = (self.receipt, second_receipt)
        from tia.agents.d03_evidence_readback import D03EvidenceReadBackRequest
        first_request = D03EvidenceReadBackRequest(
            evidence_id="EVD-1", evidence_version=3, project_id="PROJ-1",
            source_id="SRC-1", source_version=5,
            document_ref="object://d03/evidence/1", content_hash="a" * 64,
        )
        receipts = self.adapter.read_and_verify_evidence_objects(
            (first_request, second_request),
            scope=self.scope,
            context=self.context,
            correlation_id="batch-corr",
        )
        self.assertEqual(tuple(item.evidence_id for item in receipts), ("EVD-1", "EVD-2"))
        self.assertEqual(len({item.transfer_authorization_ref for item in receipts}), 1)
        self.assertEqual(len(self.service.calls), 1)
        self.assertEqual(self.service.calls[0][1]["evidence_ids"], ("EVD-1", "EVD-2"))

    def test_rejects_non_model_processing_destination(self):
        with self.assertRaises(TaskPayloadProvenanceError):
            self.adapter.read_and_verify_evidence_object(
                **{**self.kwargs, "destination_class": "internal_only"},
            )


if __name__ == "__main__":
    unittest.main()
