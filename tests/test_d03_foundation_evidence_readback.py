"""Foundation-backed D03 evidence byte read-back adapter tests."""
from __future__ import annotations

from dataclasses import replace
import hashlib
import os
import tempfile
import unittest
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.evidence import EvidenceRegistryService, InMemoryEvidenceContentStore
from group_foundation.filesystem_evidence_store import FileSystemEvidenceContentStore
from group_foundation.postgres_workforce_repository import PostgreSQLFoundationWorkforceRepository
from group_foundation.models import (
    Business, Company, Employee, EvidenceRecord, EvidenceStatus, Group, Scope,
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



    def test_wrong_foundation_evidence_reference_fails_closed(self):
        wrong_ref = "evidence://EVD-READBACK-OTHER"
        self.assertFalse(self.reader.verify_evidence_object(
            wrong_ref,
            content_hash=self.record.sha256,
            scope=self.scope,
        ))
        with self.assertRaises(FoundationEvidenceReadBackError):
            self.reader.read_evidence_object(wrong_ref, scope=self.scope)

    def test_stale_replaced_metadata_digest_fails_closed(self):
        # Keep the requested evidence reference and stored bytes unchanged, but
        # simulate a stale/replaced registry snapshot with a different digest.
        # D03 must not treat the reference alone or INTEGRITY_VERIFIED status as
        # sufficient when the bytes do not match the currently read metadata.
        self.repository.evidence = replace(
            self.record, sha256="0" * 64,
        )
        self.assertFalse(self.reader.verify_evidence_object(
            self.record.evidence_ref,
            content_hash=self.record.sha256,
            scope=self.scope,
        ))
        with self.assertRaises(FoundationEvidenceReadBackError):
            self.reader.read_evidence_object(self.record.evidence_ref, scope=self.scope)

if __name__ == "__main__":
    unittest.main()


_POSTGRES_DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")


@unittest.skipUnless(_POSTGRES_DSN and psycopg, "requires disposable PostgreSQL and AI_GROUP_POSTGRES_DSN")
class PostgreSQLFoundationEvidenceReadBackIntegrationTests(unittest.TestCase):
    """Exercise the reader against Foundation's actual PostgreSQL metadata repository."""

    def setUp(self):
        self.schema = "foundation_evidence_readback_" + uuid4().hex
        self.connection = psycopg.connect(_POSTGRES_DSN)
        self.connection.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        self.repository = PostgreSQLFoundationWorkforceRepository(self.connection)
        self.connection.autocommit = True
        self.content_directory = tempfile.TemporaryDirectory(prefix="foundation-evidence-pg-")
        self.content_store = FileSystemEvidenceContentStore(self.content_directory.name)
        with self.connection.transaction():
            self.repository.add_group(Group("GRP-READBACK-PG", "Readback Group"))
            self.repository.add_company(Company(
                "CO-READBACK-PG", "GRP-READBACK-PG", "Readback Company", "active",
            ))
            self.repository.add_business(Business(
                "BUS-READBACK-PG", "GRP-READBACK-PG", "CO-READBACK-PG",
                "Readback Business", "active",
            ))
            self.repository.add_employee(Employee("EMP-READBACK-PG", "Evidence Uploader"))
        self.registry = EvidenceRegistryService(self.repository, self.content_store)

    def tearDown(self):
        if getattr(self, "content_store", None) is not None:
            self.content_store.close()
        if getattr(self, "content_directory", None) is not None:
            self.content_directory.cleanup()
        self.connection.rollback()
        self.connection.execute("SET search_path TO public")
        self.connection.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
        self.connection.commit()
        self.connection.close()

    def test_postgres_foundation_registry_metadata_and_content_read_back(self):
        payload = b"PostgreSQL Foundation registry evidence bytes"
        record = self.registry.register(
            evidence_id="FOUNDATION-EVD-POSTGRES-001",
            resource_type="business",
            resource_id="BUS-READBACK-PG",
            filename="registry-record.pdf",
            declared_media_type="application/pdf",
            content=payload,
            uploaded_by="EMP-READBACK-PG",
        )
        verified = self.registry.verify_integrity(
            record.evidence_id, actor_id="EMP-READBACK-PG",
        )
        self.assertEqual(verified.status, EvidenceStatus.INTEGRITY_VERIFIED)
        self.assertEqual(
            self.repository.get_evidence_record_by_ref(record.evidence_ref), verified,
        )

        reader = FoundationBusinessEvidenceObjectReader(
            repository=self.repository, content_store=self.content_store,
        )
        scope = Scope(
            "GRP-READBACK-PG", company_id="CO-READBACK-PG",
            business_id="BUS-READBACK-PG",
        )
        self.assertTrue(reader.verify_evidence_object(
            record.evidence_ref, content_hash=record.sha256, scope=scope,
        ))
        self.assertEqual(reader.read_evidence_object(record.evidence_ref, scope=scope), payload)

        # Recreate the storage adapter to prove byte read-back survives adapter
        # lifecycle restart while metadata remains in the actual PostgreSQL repo.
        self.content_store.close()
        self.content_store = FileSystemEvidenceContentStore(self.content_directory.name)
        reader = FoundationBusinessEvidenceObjectReader(
            repository=self.repository, content_store=self.content_store,
        )
        self.assertTrue(reader.verify_evidence_object(
            record.evidence_ref, content_hash=record.sha256, scope=scope,
        ))
        self.assertEqual(reader.read_evidence_object(record.evidence_ref, scope=scope), payload)

        # The PostgreSQL metadata remains integrity-verified, but changed bytes
        # and missing bytes must never be returned as verified D03 evidence.
        self.content_store.delete_scoped("business:BUS-READBACK-PG", verified.storage_key)
        self.content_store.put_scoped(
            "business:BUS-READBACK-PG", verified.storage_key, b"tampered PostgreSQL evidence",
        )
        self.assertFalse(reader.verify_evidence_object(
            record.evidence_ref, content_hash=record.sha256, scope=scope,
        ))
        with self.assertRaises(FoundationEvidenceReadBackError):
            reader.read_evidence_object(record.evidence_ref, scope=scope)

        self.content_store.delete_scoped("business:BUS-READBACK-PG", verified.storage_key)
        self.assertFalse(reader.verify_evidence_object(
            record.evidence_ref, content_hash=record.sha256, scope=scope,
        ))
        with self.assertRaises(FoundationEvidenceReadBackError):
            reader.read_evidence_object(record.evidence_ref, scope=scope)

        wrong_scope = Scope(
            "GRP-OTHER", company_id="CO-READBACK-PG",
            business_id="BUS-READBACK-PG",
        )
        self.assertFalse(reader.verify_evidence_object(
            record.evidence_ref, content_hash=record.sha256, scope=wrong_scope,
        ))
