import tempfile
from hashlib import sha256
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError, InvalidRecordError, RecordNotFoundError
from group_foundation.evidence import EvidenceRegistryService, InMemoryEvidenceContentStore
from group_foundation.filesystem_evidence_store import FileSystemEvidenceContentStore
from group_foundation.models import EvidenceStatus
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class EvidenceRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "evidence.sqlite3"
        self.repository = SQLiteRegistryRepository(self.db_path)
        self.app = FoundationApplication(self.repository)
        self.app.create_group("G-1", "Group")
        self.app.create_company("C-1", "G-1", "Company")
        self.app.create_business("B-1", "G-1", "C-1", "Business")
        self.app.create_employee("EMP-1", "Uploader")
        self.store = InMemoryEvidenceContentStore()
        self.service = EvidenceRegistryService(self.repository, self.store, max_bytes=32)

    def tearDown(self):
        self.repository.close()
        self.temp.cleanup()

    def test_evidence_objects_are_isolated_by_resource_scope(self):
        record = self.service.register(
            evidence_id="EV-SCOPE", resource_type="business", resource_id="B-1",
            filename="scoped.pdf", declared_media_type="application/pdf",
            content=b"business one content", uploaded_by="EMP-1",
        )
        self.assertEqual(b"business one content", self.store.get_scoped("business:B-1", record.storage_key))
        with self.assertRaises(RecordNotFoundError):
            self.store.get_scoped("business:B-2", record.storage_key)
        with self.assertRaises(RecordNotFoundError):
            self.store.get_scoped("company:C-1", record.storage_key)

    def test_object_listing_returns_integrity_metadata_within_scope_only(self):
        first = self.service.register(
            evidence_id="EV-LIST-1", resource_type="business", resource_id="B-1",
            filename="one.pdf", declared_media_type="application/pdf",
            content=b"one", uploaded_by="EMP-1",
        )
        second = self.service.register(
            evidence_id="EV-LIST-2", resource_type="business", resource_id="B-1",
            filename="two.pdf", declared_media_type="application/pdf",
            content=b"two", uploaded_by="EMP-1",
        )
        self.service.register(
            evidence_id="EV-LIST-3", resource_type="company", resource_id="C-1",
            filename="other.pdf", declared_media_type="application/pdf",
            content=b"other", uploaded_by="EMP-1",
        )
        listed = self.service.list_content_objects(resource_type="business", resource_id="B-1")
        self.assertEqual(2, len(listed))
        self.assertEqual({first.storage_key, second.storage_key}, {item.storage_key for item in listed})
        self.assertEqual({3}, {item.size_bytes for item in listed})
        self.assertTrue(all(len(item.sha256) == 64 for item in listed))

    def test_production_encryption_requirement_fails_closed_for_reference_store(self):
        with self.assertRaises(ValueError):
            EvidenceRegistryService(self.repository, self.store, require_encryption_at_rest=True)
        with self.assertRaises(ValueError):
            EvidenceRegistryService(self.repository, self.store, require_retention_enforcement=True)

    def test_foundation_composition_can_require_storage_security_capabilities(self):
        with self.assertRaises(ValueError):
            FoundationApplication(
                self.repository, evidence_content_store=self.store,
                evidence_require_encryption_at_rest=True,
            )
        with self.assertRaises(ValueError):
            FoundationApplication(
                self.repository, evidence_content_store=self.store,
                evidence_require_retention_enforcement=True,
            )

    def test_register_compensates_content_object_on_base_exception(self):
        class SimulatedCancellation(BaseException):
            pass

        original_add = self.repository.add_evidence_record

        def fail_before_metadata_write(record):
            raise SimulatedCancellation("cancel metadata persistence")

        self.repository.add_evidence_record = fail_before_metadata_write
        audit_before = tuple(self.repository.audit_events)
        try:
            with self.assertRaises(SimulatedCancellation):
                self.service.register(
                    evidence_id="EV-CANCELLED", resource_type="business",
                    resource_id="B-1", filename="cancelled.pdf",
                    declared_media_type="application/pdf",
                    content=b"content requiring compensation", uploaded_by="EMP-1",
                )
        finally:
            self.repository.add_evidence_record = original_add

        self.assertNotIn("EV-CANCELLED", self.repository.evidence_records)
        self.assertEqual(audit_before, tuple(self.repository.audit_events))
        self.assertEqual((), self.store.list_scoped(
            "business:B-1", prefix="evidence/",
        ))
        self.assertFalse(self.repository.connection.in_transaction)

    def test_failed_compensation_preserves_primary_error_and_reports_scoped_orphan(self):
        class SimulatedCancellation(BaseException):
            pass

        class FailsDeleteStore(InMemoryEvidenceContentStore):
            def delete_scoped(self, scope_key, storage_key):
                raise RuntimeError("simulated object-store delete outage")

        failing_store = FailsDeleteStore()
        service = EvidenceRegistryService(self.repository, failing_store, max_bytes=128)
        original_add = self.repository.add_evidence_record

        def fail_metadata_write(record):
            raise SimulatedCancellation("cancel metadata persistence")

        self.repository.add_evidence_record = fail_metadata_write
        try:
            with self.assertRaises(SimulatedCancellation) as raised:
                service.register(
                    evidence_id="EV-ORPHAN", resource_type="business",
                    resource_id="B-1", filename="orphan.pdf",
                    declared_media_type="application/pdf",
                    content=b"content requiring failed compensation", uploaded_by="EMP-1",
                )
        finally:
            self.repository.add_evidence_record = original_add

        self.assertIsInstance(raised.exception.__cause__, RuntimeError)
        self.assertIn("simulated object-store delete outage", str(raised.exception.__cause__))
        self.assertNotIn("EV-ORPHAN", self.repository.evidence_records)
        self.assertFalse(self.repository.connection.in_transaction)
        orphans = service.list_orphaned_content_objects(
            resource_type="business", resource_id="B-1",
        )
        self.assertEqual(1, len(orphans))
        self.assertEqual("evidence/", orphans[0].storage_key.rsplit("/", 1)[0] + "/")
        self.assertEqual((), service.list_orphaned_content_objects(
            resource_type="company", resource_id="C-1",
        ))
        # Discovery is diagnostic only; the object remains untouched for review.
        self.assertEqual(
            orphans[0].sha256,
            failing_store.list_scoped("business:B-1", prefix="evidence/")[0].sha256,
        )


    def test_register_audit_append_failure_rolls_back_metadata_and_compensates_content(self):
        original_append = self.repository.append_audit

        def fail_registration_audit(event):
            if event.action == "evidence.register":
                raise RuntimeError("simulated evidence registration audit failure")
            return original_append(event)

        self.repository.append_audit = fail_registration_audit
        try:
            with self.assertRaisesRegex(RuntimeError, "registration audit failure"):
                self.service.register(
                    evidence_id="EV-REGISTER-AUDIT-FAIL", resource_type="business",
                    resource_id="B-1", filename="audit-failure.pdf",
                    declared_media_type="application/pdf", content=b"registration bytes",
                    uploaded_by="EMP-1",
                )
        finally:
            self.repository.append_audit = original_append

        self.assertNotIn("EV-REGISTER-AUDIT-FAIL", self.repository.evidence_records)
        self.assertFalse(any(
            event.action == "evidence.register"
            and event.resource_id == "EV-REGISTER-AUDIT-FAIL"
            for event in self.repository.audit_events
        ))
        self.assertEqual(
            (),
            self.store.list_scoped("business:B-1", prefix="evidence/"),
        )

        # Reopen SQLite to verify the metadata/audit rollback beyond cached state.
        self.repository.close()
        self.repository = SQLiteRegistryRepository(self.db_path)
        self.assertNotIn("EV-REGISTER-AUDIT-FAIL", self.repository.evidence_records)
        self.assertFalse(any(
            event.action == "evidence.register"
            and event.resource_id == "EV-REGISTER-AUDIT-FAIL"
            for event in self.repository.audit_events
        ))
        self.assertEqual(
            (),
            self.store.list_scoped("business:B-1", prefix="evidence/"),
        )

    def test_register_records_digest_and_starts_unverified(self):
        record = self.service.register(
            evidence_id="EV-1", resource_type="business",
            resource_id="B-1", filename="quote.pdf",
            declared_media_type="application/pdf", content=b"verified quote",
            uploaded_by="EMP-1",
        )
        self.assertEqual("evidence://EV-1", record.evidence_ref)
        self.assertEqual(EvidenceStatus.STORED_UNVERIFIED, record.status)
        self.assertEqual(14, record.size_bytes)
        self.assertEqual(64, len(record.sha256))
        self.assertIn("EV-1", self.repository.evidence_records)
        self.assertTrue(any(e.action == "evidence.register" for e in self.repository.audit_events))

    def test_integrity_verification_succeeds_for_unchanged_content(self):
        self.service.register(
            evidence_id="EV-2", resource_type="business", resource_id="B-1",
            filename="invoice.pdf", declared_media_type="application/pdf",
            content=b"invoice bytes", uploaded_by="EMP-1",
        )
        verified = self.service.verify_integrity("EV-2")
        self.assertEqual(EvidenceStatus.INTEGRITY_VERIFIED, verified.status)
        self.assertIsNotNone(verified.verified_at)
        self.assertEqual("Byte length and SHA-256 match", verified.verification_note)

    def test_integrity_mismatch_is_recorded_as_failed_not_verified(self):
        record = self.service.register(
            evidence_id="EV-3", resource_type="business", resource_id="B-1",
            filename="invoice.pdf", declared_media_type="application/pdf",
            content=b"original", uploaded_by="EMP-1",
        )
        stored, created_at = self.store._objects[("business:B-1", record.storage_key)]
        self.store._objects[("business:B-1", record.storage_key)] = (b"tampered", created_at)
        failed = self.service.verify_integrity("EV-3")
        self.assertEqual(EvidenceStatus.INTEGRITY_FAILED, failed.status)
        self.assertTrue(any(e.outcome == "integrity_failed" for e in self.repository.audit_events))

    def test_rejects_path_traversal_empty_content_and_oversize(self):
        for filename in ("../secret.pdf", "folder/file.pdf", "..", "bad\\name.pdf"):
            with self.subTest(filename=filename), self.assertRaises(InvalidRecordError):
                self.service.register(
                    evidence_id="EV-X", resource_type="business", resource_id="B-1",
                    filename=filename, declared_media_type="application/pdf",
                    content=b"ok", uploaded_by="EMP-1",
                )
        with self.assertRaises(InvalidRecordError):
            self.service.register(
                evidence_id="EV-EMPTY", resource_type="business", resource_id="B-1",
                filename="empty.pdf", declared_media_type="application/pdf",
                content=b"", uploaded_by="EMP-1",
            )
        with self.assertRaises(InvalidRecordError):
            self.service.register(
                evidence_id="EV-LARGE", resource_type="business", resource_id="B-1",
                filename="large.pdf", declared_media_type="application/pdf",
                content=b"x" * 33, uploaded_by="EMP-1",
            )

    def test_unknown_or_unsupported_target_resource_is_rejected(self):
        for resource_type, resource_id in (("business", "B-MISSING"), ("unknown", "B-1")):
            with self.subTest(resource_type=resource_type), self.assertRaises(RecordNotFoundError):
                self.service.register(
                    evidence_id="EV-TARGET", resource_type=resource_type,
                    resource_id=resource_id, filename="quote.pdf",
                    declared_media_type="application/pdf", content=b"quote",
                    uploaded_by="EMP-1",
                )

    def test_unregistered_uploader_is_denied(self):
        with self.assertRaises(AccessDeniedError):
            self.service.register(
                evidence_id="EV-4", resource_type="business", resource_id="B-1",
                filename="quote.pdf", declared_media_type="application/pdf",
                content=b"quote", uploaded_by="UNKNOWN",
            )

    def test_registered_evidence_identity_and_digest_metadata_are_immutable(self):
        from dataclasses import replace

        record = self.service.register(
            evidence_id="EV-IMMUTABLE", resource_type="business", resource_id="B-1",
            filename="source.pdf", declared_media_type="application/pdf",
            content=b"original source bytes", uploaded_by="EMP-1",
        )
        with self.assertRaises(InvalidRecordError):
            self.repository.update_evidence_record(replace(
                record, sha256="0" * 64,
            ))
        with self.assertRaises(InvalidRecordError):
            self.repository.update_evidence_record(replace(
                record, uploaded_by="EMP-OTHER",
            ))
        with self.assertRaises(InvalidRecordError):
            self.repository.update_evidence_record(replace(
                record, storage_key="evidence/redirected",
            ))

        unchanged = self.repository.evidence_records["EV-IMMUTABLE"]
        self.assertEqual(record.sha256, unchanged.sha256)
        self.assertEqual("EMP-1", unchanged.uploaded_by)
        self.assertEqual(record.storage_key, unchanged.storage_key)

        self.repository.close()
        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            persisted = reopened.evidence_records["EV-IMMUTABLE"]
            self.assertEqual(record.sha256, persisted.sha256)
            self.assertEqual("EMP-1", persisted.uploaded_by)
            self.assertEqual(record.storage_key, persisted.storage_key)
        finally:
            reopened.close()
            # Rebind the fixture repository so tearDown closes the live handle.
            self.repository = SQLiteRegistryRepository(self.db_path)

    def test_evidence_metadata_survives_sqlite_reopen(self):
        self.service.register(
            evidence_id="EV-5", resource_type="business", resource_id="B-1",
            filename="contract.pdf", declared_media_type="application/pdf",
            content=b"contract evidence", uploaded_by="EMP-1",
        )
        self.repository.close()
        reopened = SQLiteRegistryRepository(self.db_path)
        try:
            loaded = reopened.evidence_records["EV-5"]
            self.assertEqual("evidence://EV-5", loaded.evidence_ref)
            self.assertEqual(EvidenceStatus.STORED_UNVERIFIED, loaded.status)
            self.assertEqual(64, len(loaded.sha256))
            self.assertEqual("EMP-1", loaded.uploaded_by)
        finally:
            reopened.close()


    def test_filesystem_content_and_sqlite_metadata_survive_full_restart(self):
        storage_root = Path(self.temp.name) / "evidence-content"
        durable_store = FileSystemEvidenceContentStore(storage_root)
        service = EvidenceRegistryService(self.repository, durable_store, max_bytes=128)
        original = service.register(
            evidence_id="EV-DURABLE", resource_type="business", resource_id="B-1",
            filename="supplier-quote.pdf", declared_media_type="application/pdf",
            content=b"durable supplier quote", uploaded_by="EMP-1",
        )
        self.repository.close()

        reopened_repository = SQLiteRegistryRepository(self.db_path)
        try:
            reopened_store = FileSystemEvidenceContentStore(storage_root)
            reopened_service = EvidenceRegistryService(
                reopened_repository, reopened_store, max_bytes=128,
            )
            loaded = reopened_service.get("EV-DURABLE")
            self.assertEqual(original.sha256, loaded.sha256)
            listed = reopened_service.list_content_objects(resource_type="business", resource_id="B-1")
            self.assertEqual([loaded.storage_key], [item.storage_key for item in listed])
            self.assertEqual(
                EvidenceStatus.INTEGRITY_VERIFIED,
                reopened_service.verify_integrity("EV-DURABLE").status,
            )
            self.assertTrue(any(
                event.action == "evidence.integrity_check"
                and event.resource_id == "EV-DURABLE"
                for event in reopened_repository.audit_events
            ))
        finally:
            reopened_repository.close()


    def test_missing_stored_content_is_recorded_as_integrity_failure(self):
        record = self.service.register(
            evidence_id="EV-MISSING-CONTENT", resource_type="business",
            resource_id="B-1", filename="missing.pdf",
            declared_media_type="application/pdf", content=b"registered bytes",
            uploaded_by="EMP-1",
        )
        self.store.delete_scoped("business:B-1", record.storage_key)
        failed = self.service.verify_integrity(record.evidence_id)
        self.assertEqual(EvidenceStatus.INTEGRITY_FAILED, failed.status)
        self.assertEqual(
            "Stored evidence content is missing or unsafe to access in its resource scope",
            failed.verification_note,
        )
        self.assertTrue(any(
            event.action == "evidence.integrity_check"
            and event.resource_id == record.evidence_id
            and event.outcome == "integrity_failed"
            for event in self.repository.audit_events
        ))


    def test_filesystem_symlink_substitution_fails_integrity_without_reading_target(self):
        import os
        if os.name != "posix":
            self.skipTest("POSIX symlink semantics are required")
        storage_root = Path(self.temp.name) / "evidence-secure"
        external_file = Path(self.temp.name) / "external-secret"
        external_file.write_bytes(b"external secret")
        filesystem_store = FileSystemEvidenceContentStore(storage_root)
        service = EvidenceRegistryService(self.repository, filesystem_store, max_bytes=128)
        record = service.register(
            evidence_id="EV-SYMLINK-TAMPER", resource_type="business",
            resource_id="B-1", filename="evidence.pdf",
            declared_media_type="application/pdf", content=b"original evidence",
            uploaded_by="EMP-1",
        )
        stored_path = storage_root / "tenants" / sha256(b"business:B-1").hexdigest() / record.storage_key
        stored_path.unlink()
        stored_path.symlink_to(external_file)
        failed = service.verify_integrity(record.evidence_id)
        self.assertEqual(EvidenceStatus.INTEGRITY_FAILED, failed.status)
        self.assertEqual(b"external secret", external_file.read_bytes())


    def test_foundation_application_exposes_read_only_integrity_verifier_only_with_store(self):
        self.assertIsNone(self.app.evidence_integrity_verifier)
        app = FoundationApplication(
            self.repository, evidence_content_store=self.store,
        )
        record = app.evidence.register(
            evidence_id="EV-APP-VERIFIER", resource_type="business", resource_id="B-1",
            filename="application.pdf", declared_media_type="application/pdf",
            content=b"application verifier", uploaded_by="EMP-1",
        )
        self.assertTrue(callable(app.evidence_integrity_verifier))
        before = self.repository.evidence_records[record.evidence_id]
        audit_before = tuple(self.repository.audit_events)
        self.assertTrue(app.evidence_integrity_verifier(record.evidence_id))
        self.assertEqual(self.repository.evidence_records[record.evidence_id], before)
        self.assertEqual(tuple(self.repository.audit_events), audit_before)

    def test_read_only_integrity_check_does_not_mutate_evidence_or_audit(self):
        record = self.service.register(
            evidence_id="EV-READONLY", resource_type="business", resource_id="B-1",
            filename="read-only.pdf", declared_media_type="application/pdf",
            content=b"read only evidence", uploaded_by="EMP-1",
        )
        before_record = self.repository.evidence_records["EV-READONLY"]
        before_audit = tuple(self.repository.audit_events)
        self.assertTrue(self.service.check_integrity("EV-READONLY"))
        self.assertEqual(self.repository.evidence_records["EV-READONLY"], before_record)
        self.assertEqual(tuple(self.repository.audit_events), before_audit)

    def test_read_only_integrity_check_detects_tampering_without_mutation(self):
        record = self.service.register(
            evidence_id="EV-READONLY-TAMPER", resource_type="business", resource_id="B-1",
            filename="tamper.pdf", declared_media_type="application/pdf",
            content=b"original bytes", uploaded_by="EMP-1",
        )
        stored, created_at = self.store._objects[("business:B-1", record.storage_key)]
        self.store._objects[("business:B-1", record.storage_key)] = (b"tampered bytes", created_at)
        before_record = self.repository.evidence_records["EV-READONLY-TAMPER"]
        before_audit = tuple(self.repository.audit_events)
        self.assertFalse(self.service.check_integrity("EV-READONLY-TAMPER"))
        self.assertEqual(self.repository.evidence_records["EV-READONLY-TAMPER"], before_record)
        self.assertEqual(tuple(self.repository.audit_events), before_audit)


    def test_receipt_mismatch_cleanup_failure_preserves_primary_error_and_reports_orphan(self):
        from dataclasses import replace
        from group_foundation.errors import InvalidRecordError

        class MismatchedReceiptAndFailedDeleteStore(InMemoryEvidenceContentStore):
            def put_scoped(self, scope_key, storage_key, content):
                receipt = super().put_scoped(scope_key, storage_key, content)
                return replace(receipt, sha256="0" * 64)

            def delete_scoped(self, scope_key, storage_key):
                raise RuntimeError("simulated cleanup failure after receipt mismatch")

        store = MismatchedReceiptAndFailedDeleteStore()
        service = EvidenceRegistryService(self.repository, store, max_bytes=128)
        audit_before = tuple(self.repository.audit_events)

        with self.assertRaisesRegex(
            InvalidRecordError, "receipt does not match submitted content"
        ) as raised:
            service.register(
                evidence_id="EV-RECEIPT-MISMATCH", resource_type="business",
                resource_id="B-1", filename="receipt.pdf",
                declared_media_type="application/pdf", content=b"receipt mismatch",
                uploaded_by="EMP-1",
            )

        self.assertIsInstance(raised.exception.__cause__, RuntimeError)
        self.assertIn("simulated cleanup failure", str(raised.exception.__cause__))
        self.assertNotIn("EV-RECEIPT-MISMATCH", self.repository.evidence_records)
        self.assertEqual(audit_before, tuple(self.repository.audit_events))
        # Cleanup failure is not disguised as successful deletion; the scoped
        # object remains visible to the existing read-only orphan inventory.
        self.assertEqual(1, len(store.list_scoped("business:B-1", prefix="evidence/")))

    def test_integrity_status_and_audit_roll_back_together_on_sqlite_append_failure(self):
        record = self.service.register(
            evidence_id="EV-INTEGRITY-ROLLBACK", resource_type="business",
            resource_id="B-1", filename="rollback.pdf",
            declared_media_type="application/pdf", content=b"verified bytes",
            uploaded_by="EMP-1",
        )
        original_append = self.repository.append_audit

        def fail_integrity_audit(event):
            if event.action == "evidence.integrity_check":
                raise RuntimeError("simulated integrity audit append failure")
            return original_append(event)

        self.repository.append_audit = fail_integrity_audit
        try:
            with self.assertRaisesRegex(RuntimeError, "integrity audit append failure"):
                self.service.verify_integrity(record.evidence_id, actor_id="EMP-1")
        finally:
            self.repository.append_audit = original_append

        self.assertEqual(
            EvidenceStatus.STORED_UNVERIFIED,
            self.repository.evidence_records[record.evidence_id].status,
        )
        self.assertFalse(any(
            event.action == "evidence.integrity_check"
            and event.resource_id == record.evidence_id
            for event in self.repository.audit_events
        ))

        # Reopen the SQLite repository to verify persisted state independently.
        self.repository.close()
        self.repository = SQLiteRegistryRepository(self.db_path)
        reopened = EvidenceRegistryService(self.repository, self.store, max_bytes=32)
        self.assertEqual(
            EvidenceStatus.STORED_UNVERIFIED,
            reopened.get(record.evidence_id).status,
        )
        self.assertFalse(any(
            event.action == "evidence.integrity_check"
            and event.resource_id == record.evidence_id
            for event in self.repository.audit_events
        ))

    def test_orphan_discovery_default_limit_is_bounded_without_cursor(self):
        for index in range(101):
            self.store.put_scoped(
                "business:B-1", f"evidence/orphan-{index:03d}", b"orphan",
            )

        discovered = self.service.list_orphaned_content_objects(
            resource_type="business", resource_id="B-1",
        )

        # The current API has a limit but no continuation cursor. This proves
        # only the bounded reference-store result, not complete orphan inventory.
        self.assertEqual(100, len(discovered))
        self.assertEqual(101, len(self.store.list_scoped(
            "business:B-1", prefix="evidence/", limit=200,
        )))


    def test_register_append_then_error_rolls_back_metadata_audit_and_content(self):
        original_append = self.repository.append_audit

        def append_then_raise(event):
            original_append(event)
            if event.action == "evidence.register":
                raise RuntimeError("registration append completed then acknowledgement failed")

        self.repository.append_audit = append_then_raise
        try:
            with self.assertRaisesRegex(RuntimeError, "acknowledgement failed"):
                self.service.register(
                    evidence_id="EV-REGISTER-APPEND-THEN-ERROR",
                    resource_type="business", resource_id="B-1",
                    filename="append-then-error.pdf",
                    declared_media_type="application/pdf",
                    content=b"append then error registration",
                    uploaded_by="EMP-1",
                )
        finally:
            self.repository.append_audit = original_append

        self.assertNotIn("EV-REGISTER-APPEND-THEN-ERROR", self.repository.evidence_records)
        self.assertFalse(any(
            event.action == "evidence.register"
            and event.resource_id == "EV-REGISTER-APPEND-THEN-ERROR"
            for event in self.repository.audit_events
        ))
        self.assertEqual((), self.store.list_scoped("business:B-1", prefix="evidence/"))
        self.assertFalse(self.repository.connection.in_transaction)

        self.repository.close()
        self.repository = SQLiteRegistryRepository(self.db_path)
        self.assertNotIn("EV-REGISTER-APPEND-THEN-ERROR", self.repository.evidence_records)
        self.assertFalse(any(
            event.action == "evidence.register"
            and event.resource_id == "EV-REGISTER-APPEND-THEN-ERROR"
            for event in self.repository.audit_events
        ))
        self.assertEqual((), self.store.list_scoped("business:B-1", prefix="evidence/"))

    def test_integrity_append_then_error_rolls_back_status_and_audit(self):
        record = self.service.register(
            evidence_id="EV-INTEGRITY-APPEND-THEN-ERROR",
            resource_type="business", resource_id="B-1",
            filename="integrity-append-then-error.pdf",
            declared_media_type="application/pdf",
            content=b"integrity append then error",
            uploaded_by="EMP-1",
        )
        original_append = self.repository.append_audit

        def append_then_raise(event):
            original_append(event)
            if event.action == "evidence.integrity_check":
                raise RuntimeError("integrity append completed then acknowledgement failed")

        self.repository.append_audit = append_then_raise
        try:
            with self.assertRaisesRegex(RuntimeError, "acknowledgement failed"):
                self.service.verify_integrity(record.evidence_id, actor_id="EMP-1")
        finally:
            self.repository.append_audit = original_append

        self.assertEqual(
            EvidenceStatus.STORED_UNVERIFIED,
            self.repository.evidence_records[record.evidence_id].status,
        )
        self.assertFalse(any(
            event.action == "evidence.integrity_check"
            and event.resource_id == record.evidence_id
            for event in self.repository.audit_events
        ))
        self.assertFalse(self.repository.connection.in_transaction)

        self.repository.close()
        self.repository = SQLiteRegistryRepository(self.db_path)
        self.assertEqual(
            EvidenceStatus.STORED_UNVERIFIED,
            self.repository.evidence_records[record.evidence_id].status,
        )
        self.assertFalse(any(
            event.action == "evidence.integrity_check"
            and event.resource_id == record.evidence_id
            for event in self.repository.audit_events
        ))


if __name__ == "__main__":
    unittest.main()
