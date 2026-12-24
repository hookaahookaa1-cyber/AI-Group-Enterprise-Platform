"""Foundation-backed D03 evidence byte read-back adapter tests."""
from __future__ import annotations

from dataclasses import replace
import hashlib
import unittest

from group_foundation.evidence import InMemoryEvidenceContentStore
from group_foundation.models import (
    Business, EvidenceRecord, EvidenceStatus, Scope,
)
from group_operating_systems.research.foundation_evidence_storage import (
    FoundationBusinessEvidenceObjectReader,
    FoundationEvidenceReadBackError,
)


class _FoundationRepository:
    def __init__(self, business, evidence):
        self.business = business
        self.evidence = evidence

    def get_business(self, business_id):
        return self.business if self.business.business_id == business_id else None

    def get_evidence_record_by_ref(self, evidence_ref):
        return self.evidence if self.evidence.evidence_ref == evidence_ref else None


class FoundationBusinessEvidenceObjectReaderTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GRP-READBACK", company_id="CO-READBACK", business_id="BUS-READBACK")
        self.business = Business(
            "BUS-READBACK", "GRP-READBACK", "CO-READBACK", "Synthetic D03 Business",
        )
        self.content = b"Foundation stored evidence bytes for D03 verification"
        self.storage_key = "evidence/d03-readback-001"
        self.store = InMemoryEvidenceContentStore()
        metadata = self.store.put_scoped(
            "business:BUS-READBACK", self.storage_key, self.content,
        )
        self.record = EvidenceRecord(
            evidence_id="EVD-READBACK-001",
            evidence_ref="evidence://EVD-READBACK-001",
            resource_type="business",
            resource_id="BUS-READBACK",
            filename="source-record.pdf",
            declared_media_type="application/pdf",
            size_bytes=metadata.size_bytes,
            sha256=metadata.sha256,
            storage_key=self.storage_key,
            uploaded_by="EMP-RESEARCHER",
            status=EvidenceStatus.INTEGRITY_VERIFIED,
            created_at="2026-12-24T10:00:00Z",
            verified_at="2026-12-24T10:05:00Z",
        )
        self.repository = _FoundationRepository(self.business, self.record)
        self.reader = FoundationBusinessEvidenceObjectReader(
            repository=self.repository, content_store=self.store,
        )

    def test_verified_business_evidence_reads_and_verifies_exact_bytes(self):
        self.assertTrue(self.reader.verify_evidence_object(
            self.record.evidence_ref,
            content_hash=hashlib.sha256(self.content).hexdigest(),
            scope=self.scope,
        ))
        self.assertTrue(self.reader.verify_evidence_object(
            self.record.evidence_ref,
            content_hash="sha256:" + hashlib.sha256(self.content).hexdigest(),
            scope=self.scope,
        ))
        self.assertEqual(
            self.reader.read_evidence_object(self.record.evidence_ref, scope=self.scope),
            self.content,
        )

    def test_wrong_business_company_or_group_scope_fails_closed(self):
        wrong_scopes = (
            Scope("GRP-OTHER", company_id="CO-READBACK", business_id="BUS-READBACK"),
            Scope("GRP-READBACK", company_id="CO-OTHER", business_id="BUS-READBACK"),
            Scope("GRP-READBACK", company_id="CO-READBACK", business_id="BUS-OTHER"),
            Scope("GRP-READBACK", company_id=None, business_id="BUS-READBACK"),
        )
        for scope in wrong_scopes:
            with self.subTest(scope=scope):
                self.assertFalse(self.reader.verify_evidence_object(
                    self.record.evidence_ref,
                    content_hash=self.record.sha256,
                    scope=scope,
                ))
                with self.assertRaises(FoundationEvidenceReadBackError):
                    self.reader.read_evidence_object(self.record.evidence_ref, scope=scope)

    def test_unverified_foundation_metadata_is_not_accepted(self):
        self.repository.evidence = replace(
            self.record, status=EvidenceStatus.STORED_UNVERIFIED, verified_at=None,
        )
        self.assertFalse(self.reader.verify_evidence_object(
            self.record.evidence_ref, content_hash=self.record.sha256, scope=self.scope,
        ))
        with self.assertRaises(FoundationEvidenceReadBackError):
            self.reader.read_evidence_object(self.record.evidence_ref, scope=self.scope)

    def test_corrupt_bytes_and_mismatched_digest_fail_closed(self):
        self.assertFalse(self.reader.verify_evidence_object(
            self.record.evidence_ref, content_hash="0" * 64, scope=self.scope,
        ))
        self.store.delete_scoped("business:BUS-READBACK", self.storage_key)
        self.store.put_scoped(
            "business:BUS-READBACK", self.storage_key, b"tampered evidence bytes",
        )
        self.assertFalse(self.reader.verify_evidence_object(
            self.record.evidence_ref, content_hash=self.record.sha256, scope=self.scope,
        ))
        with self.assertRaises(FoundationEvidenceReadBackError):
            self.reader.read_evidence_object(self.record.evidence_ref, scope=self.scope)

    def test_non_business_foundation_evidence_is_rejected(self):
        self.repository.evidence = replace(
            self.record, resource_type="company", resource_id="CO-READBACK",
        )
        self.assertFalse(self.reader.verify_evidence_object(
            self.record.evidence_ref, content_hash=self.record.sha256, scope=self.scope,
        ))


if __name__ == "__main__":
    unittest.main()
