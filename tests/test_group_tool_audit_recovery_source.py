import unittest
from dataclasses import replace

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from group_operating_systems.tools.audit import PreparedGroupToolAuditEvent, SQLiteGroupToolAuditSink
from group_operating_systems.tools.audit_witness_history import TrustedCheckpoint
from group_operating_systems.tools.audit_witness_proof import ed25519_key_id
from group_operating_systems.tools.audit_recovery_source import (
    RecoveryPackage,
    RecoverySourceError,
    create_recovery_manifest,
    create_recovery_record,
    verify_recovery_package,
)


class AuditRecoverySourceVerificationTests(unittest.TestCase):
    def setUp(self):
        self.private_key = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        self.public_key = self.private_key.public_key()
        self.key_id = ed25519_key_id(self.public_key)
        self.start = TrustedCheckpoint("cp-0", "G-1", "group-tool-audit/global-v1", 1, 0, "")

    def event(self, sequence, previous_hash, event_id):
        fields = (
            event_id, "principal-1", "employee-1", f"task-{sequence}",
            f"corr-{sequence}", "G-1", "C-1", "B-1", "tool:read",
            f"idem-{sequence}", "a" * 64, "completed", None,
            f"2026-12-04T03:00:0{sequence}Z",
        )
        event_hash = SQLiteGroupToolAuditSink._hash_record(previous_hash, fields)
        return PreparedGroupToolAuditEvent(
            sequence=sequence, event_id=event_id, principal_id=fields[1],
            employee_id=fields[2], task_id=fields[3], correlation_id=fields[4],
            group_id=fields[5], company_id=fields[6], business_id=fields[7],
            tool_ref=fields[8], idempotency_key=fields[9], payload_digest=fields[10],
            outcome=fields[11], approval_ref=fields[12], occurred_at=fields[13],
            previous_hash=previous_hash, event_hash=event_hash,
        )

    def package(self):
        first_event = self.event(1, "", "event-1")
        second_event = self.event(2, first_event.event_hash, "event-2")
        records = (
            create_recovery_record(
                first_event, epoch=1, source_id="recovery-authority-A",
                created_at="2026-12-04T03:01:00Z",
                witness_intent_id="event-1", witness_receipt_digest="b" * 64,
                witness_protocol_version=1, witness_signing_key_id="witness-key-1",
            ),
            create_recovery_record(
                second_event, epoch=1, source_id="recovery-authority-A",
                created_at="2026-12-04T03:01:01Z",
                witness_intent_id="event-2", witness_receipt_digest="c" * 64,
                witness_protocol_version=1, witness_signing_key_id="witness-key-1",
            ),
        )
        manifest = create_recovery_manifest(
            records, manifest_id="manifest-1", trusted_start=self.start,
            issued_at="2026-12-04T03:02:00Z", signing_private_key=self.private_key,
        )
        return RecoveryPackage(manifest, records)

    def verify(self, package, checkpoint=None, key_id=None):
        return verify_recovery_package(
            package, self.public_key, checkpoint or self.start,
            expected_signing_key_id=key_id or self.key_id,
        )

    def test_manifest_builder_rejects_a_gap_before_signing(self):
        event = self.event(2, "f" * 64, "event-2")
        record = create_recovery_record(
            event, epoch=1, source_id="recovery-authority-A",
            created_at="2026-12-04T03:01:00Z",
        )
        with self.assertRaises(RecoverySourceError):
            create_recovery_manifest(
                (record,), manifest_id="manifest-gap", trusted_start=self.start,
                issued_at="2026-12-04T03:02:00Z", signing_private_key=self.private_key,
            )

    def test_valid_package_verifies_complete_scope_and_terminal_head(self):
        verified = self.verify(self.package())
        self.assertEqual(
            (verified.group_id, verified.stream_id, verified.epoch,
             verified.first_sequence, verified.last_sequence, verified.record_count),
            ("G-1", "group-tool-audit/global-v1", 1, 1, 2, 2),
        )

    def test_missing_record_is_rejected_even_when_manifest_is_signed(self):
        package = self.package()
        with self.assertRaises(RecoverySourceError):
            self.verify(RecoveryPackage(package.manifest, package.records[:1]))

    def test_reordered_records_are_rejected(self):
        package = self.package()
        with self.assertRaises(RecoverySourceError):
            self.verify(RecoveryPackage(package.manifest, tuple(reversed(package.records))))

    def test_duplicate_event_identity_is_rejected(self):
        package = self.package()
        duplicate = replace(package.records[1], event_id=package.records[0].event_id)
        with self.assertRaises(RecoverySourceError):
            self.verify(RecoveryPackage(package.manifest, (package.records[0], duplicate)))

    def test_record_envelope_tampering_is_rejected(self):
        package = self.package()
        changed = replace(
            package.records[0],
            event_envelope_json=package.records[0].event_envelope_json.replace("principal-1", "principal-2"),
        )
        with self.assertRaises(RecoverySourceError):
            self.verify(RecoveryPackage(package.manifest, (changed, package.records[1])))

    def test_record_scope_substitution_is_rejected(self):
        package = self.package()
        changed = replace(package.records[0], business_id="B-OTHER")
        with self.assertRaises(RecoverySourceError):
            self.verify(RecoveryPackage(package.manifest, (changed, package.records[1])))

    def test_manifest_signature_tampering_is_rejected(self):
        package = self.package()
        signature = package.manifest.signature
        changed = replace(package.manifest, signature=signature[:-1] + bytes([signature[-1] ^ 1]))
        with self.assertRaises(RecoverySourceError):
            self.verify(RecoveryPackage(changed, package.records))

    def test_wrong_trusted_checkpoint_is_rejected(self):
        package = self.package()
        wrong = replace(self.start, checkpoint_id="cp-other")
        with self.assertRaises(RecoverySourceError):
            self.verify(package, checkpoint=wrong)

    def test_untrusted_signing_key_id_is_rejected(self):
        with self.assertRaises(RecoverySourceError):
            self.verify(self.package(), key_id="ed25519-sha256:" + "0" * 64)

    def test_witness_intent_and_receipt_must_be_bound_together(self):
        event = self.event(1, "", "event-1")
        with self.assertRaises(RecoverySourceError):
            create_recovery_record(
                event, epoch=1, source_id="recovery-authority-A",
                created_at="2026-12-04T03:01:00Z",
                witness_intent_id="event-1", witness_receipt_digest="b" * 64,
            )

    def test_event_envelope_serialization_must_be_canonical(self):
        package = self.package()
        record = package.records[0]
        changed = replace(record, event_envelope_json=" " + record.event_envelope_json)
        with self.assertRaises(RecoverySourceError):
            self.verify(RecoveryPackage(package.manifest, (changed, package.records[1])))


if __name__ == "__main__":
    unittest.main()
