import unittest
from dataclasses import replace

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from group_operating_systems.tools.audit import PreparedGroupToolAuditEvent, SQLiteGroupToolAuditSink
from group_operating_systems.tools.audit_witness_history import (
    CommittedHistoryEntry,
    TrustedCheckpoint,
    VerifiedHistory,
)
from group_operating_systems.tools.audit_witness_proof import ProofDomain, ed25519_key_id, sign_record
from group_operating_systems.tools.audit_witness_trust import EpochTransition, verify_epoch_transition
from group_operating_systems.tools.audit_recovery_reader import load_and_verify_recovery_package
from group_operating_systems.tools.audit_recovery_source import (
    RecoveryLookupState,
    RecoveryPackage,
    RecoveryRecordPage,
    RecoverySourceConflict,
    RecoverySourceError,
    RecoveryWriteResolutionState,
    RecoveryCheckpoint,
    RestoreState,
    assess_restore_state,
    create_recovery_checkpoint,
    create_recovery_manifest,
    create_recovery_record,
    create_recovery_write_receipt,
    reconcile_recovery_with_witness,
    recovery_write_idempotency_key,
    resolve_recovery_write_outcome,
    verify_recovery_checkpoint,
    verify_recovery_package,
    verify_recovery_write_receipt,
)


class SimulatedLostResponse(Exception):
    pass


class DeterministicRecoverySourceFake:
    """Test-only fault-injection fake; it is not an independent or durable source."""

    def __init__(self, signing_private_key):
        self.signing_private_key = signing_private_key
        self.records = {}
        self.by_event_id = {}
        self.receipts = {}
        self.manifests = {}
        self.latest_manifest = {}
        self.lose_next_response_after_durable = False

    def put_recovery_record(self, record, idempotency_key):
        expected_key = recovery_write_idempotency_key(record)
        if idempotency_key != expected_key:
            raise RecoverySourceError("wrong idempotency key")
        identity = (record.group_id, record.stream_id, record.epoch, record.sequence, record.event_id)
        existing = self.records.get(identity)
        if existing is not None:
            if existing != record:
                raise RecoverySourceConflict("same stable event identity has conflicting immutable content")
            return self.receipts[identity]
        receipt = create_recovery_write_receipt(
            record,
            receipt_id=f"receipt:{record.event_id}",
            issued_at="2026-12-04T04:00:00Z",
            signing_private_key=self.signing_private_key,
        )
        self.records[identity] = record
        self.by_event_id[record.event_id] = record
        self.receipts[identity] = receipt
        if self.lose_next_response_after_durable:
            self.lose_next_response_after_durable = False
            raise SimulatedLostResponse("record persisted but response was lost")
        return receipt

    def read_recovery_record(self, stream_id, epoch, sequence):
        matches = [
            record for record in self.records.values()
            if record.stream_id == stream_id and record.epoch == epoch and record.sequence == sequence
        ]
        if len(matches) > 1:
            raise RecoverySourceConflict("ambiguous sequence identity")
        return matches[0] if matches else None

    def read_by_event_id(self, event_id):
        return self.by_event_id.get(event_id)

    def publish_manifest(self, records, trusted_start, manifest_id):
        manifest = create_recovery_manifest(
            tuple(records), manifest_id=manifest_id, trusted_start=trusted_start,
            issued_at="2026-12-04T04:01:00Z", signing_private_key=self.signing_private_key,
        )
        self.manifests[manifest_id] = (manifest, tuple(records))
        self.latest_manifest[(manifest.stream_id, manifest.epoch)] = manifest_id
        return manifest

    def list_recovery_records(self, stream_id, epoch, manifest_id, after_sequence, limit):
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise RecoverySourceError("page limit must be positive")
        snapshot = self.manifests.get(manifest_id)
        if snapshot is None:
            raise RecoverySourceError("unknown immutable manifest")
        manifest, records = snapshot
        if (manifest.stream_id, manifest.epoch) != (stream_id, epoch):
            raise RecoverySourceError("manifest scope mismatch")
        remaining = tuple(record for record in records if record.sequence > after_sequence)
        page_records = remaining[:limit]
        more = len(remaining) > len(page_records)
        return RecoveryRecordPage(
            manifest_id=manifest_id, source_id=manifest.source_id,
            stream_id=stream_id, epoch=epoch, after_sequence=after_sequence,
            records=page_records,
            next_after_sequence=page_records[-1].sequence if more and page_records else None,
            end_of_range=not more,
        )

    def read_manifest(self, stream_id, epoch):
        manifest_id = self.latest_manifest.get((stream_id, epoch))
        return self.manifests[manifest_id][0] if manifest_id else None

    def export_recovery_package(self, stream_id, epoch, manifest_id, first_sequence, last_sequence):
        snapshot = self.manifests.get(manifest_id)
        if snapshot is None:
            raise RecoverySourceError("unknown immutable manifest")
        manifest, records = snapshot
        if (
            (manifest.stream_id, manifest.epoch) != (stream_id, epoch)
            or (manifest.first_sequence, manifest.last_sequence) != (first_sequence, last_sequence)
        ):
            raise RecoverySourceError("export range must match the signed immutable manifest")
        return RecoveryPackage(manifest, records)


class AuditRecoverySourceVerificationTests(unittest.TestCase):
    def setUp(self):
        self.private_key = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        self.public_key = self.private_key.public_key()
        self.key_id = ed25519_key_id(self.public_key)
        self.root_private = Ed25519PrivateKey.from_private_bytes(bytes(range(10, 42)))
        self.root_public = self.root_private.public_key()
        self.root_key_id = ed25519_key_id(self.root_public)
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

    def witness_entries(self, package):
        return tuple(
            CommittedHistoryEntry(
                intent_id=record.event_id,
                event_id=record.event_id,
                group_id=record.group_id,
                company_id=record.company_id,
                business_id=record.business_id,
                stream_id=record.stream_id,
                epoch=record.epoch,
                sequence=record.sequence,
                previous_hash=record.previous_hash,
                event_hash=record.event_hash,
                envelope_digest="d" * 64,
                state="COMMITTED",
                witness_version=2,
                manifest_id="witness-manifest-1",
            )
            for record in package.records
        )

    def test_signed_write_receipt_binds_exact_durable_record(self):
        package = self.package()
        record = package.records[0]
        receipt = create_recovery_write_receipt(
            record, receipt_id="write-receipt-1",
            issued_at="2026-12-04T03:03:00Z", signing_private_key=self.private_key,
        )
        verify_recovery_write_receipt(
            receipt, record, self.public_key, expected_signing_key_id=self.key_id,
        )

    def test_write_receipt_signature_tampering_is_rejected(self):
        package = self.package()
        record = package.records[0]
        receipt = create_recovery_write_receipt(
            record, receipt_id="write-receipt-1",
            issued_at="2026-12-04T03:03:00Z", signing_private_key=self.private_key,
        )
        changed = replace(receipt, durability_state="PENDING")
        with self.assertRaises(RecoverySourceError):
            verify_recovery_write_receipt(
                changed, record, self.public_key, expected_signing_key_id=self.key_id,
            )

    def test_write_receipt_cannot_be_replayed_for_another_record(self):
        package = self.package()
        receipt = create_recovery_write_receipt(
            package.records[0], receipt_id="write-receipt-1",
            issued_at="2026-12-04T03:03:00Z", signing_private_key=self.private_key,
        )
        with self.assertRaises(RecoverySourceError):
            verify_recovery_write_receipt(
                receipt, package.records[1], self.public_key,
                expected_signing_key_id=self.key_id,
            )

    def test_manifest_key_id_must_match_the_supplied_public_key(self):
        package = self.package()
        other = Ed25519PrivateKey.from_private_bytes(bytes(range(2, 34))).public_key()
        with self.assertRaises(RecoverySourceError):
            verify_recovery_package(
                package, other, self.start, expected_signing_key_id=self.key_id,
            )

    def test_write_receipt_key_id_must_match_the_supplied_public_key(self):
        record = self.package().records[0]
        receipt = create_recovery_write_receipt(
            record, receipt_id="write-receipt-1",
            issued_at="2026-12-04T03:03:00Z", signing_private_key=self.private_key,
        )
        other = Ed25519PrivateKey.from_private_bytes(bytes(range(2, 34))).public_key()
        with self.assertRaises(RecoverySourceError):
            verify_recovery_write_receipt(
                receipt, record, other, expected_signing_key_id=self.key_id,
            )

    def test_recovery_records_match_independently_verified_witness_history(self):
        package = self.package()
        verified_recovery = self.verify(package)
        verified_witness = VerifiedHistory(
            group_id="G-1", stream_id="group-tool-audit/global-v1", epoch=1,
            first_sequence=1, last_sequence=2, record_count=2, page_count=1,
            ordered_history_root="e" * 64,
            terminal_event_hash=package.manifest.final_event_hash,
        )
        result = reconcile_recovery_with_witness(
            package, verified_recovery, self.witness_entries(package), verified_witness,
        )
        self.assertEqual(result.matched_record_count, 2)
        self.assertEqual(result.terminal_event_hash, package.manifest.final_event_hash)

    def test_recovery_reconciliation_rejects_mixed_witness_manifests(self):
        package = self.package()
        verified_recovery = self.verify(package)
        entries = list(self.witness_entries(package))
        entries[1] = replace(entries[1], manifest_id="another-witness-manifest")
        verified_witness = VerifiedHistory(
            group_id="G-1", stream_id="group-tool-audit/global-v1", epoch=1,
            first_sequence=1, last_sequence=2, record_count=2, page_count=1,
            ordered_history_root="e" * 64,
            terminal_event_hash=package.manifest.final_event_hash,
        )
        with self.assertRaises(RecoverySourceError):
            reconcile_recovery_with_witness(
                package, verified_recovery, tuple(entries), verified_witness,
            )

    def test_recovery_witness_event_conflict_is_rejected(self):
        package = self.package()
        verified_recovery = self.verify(package)
        entries = list(self.witness_entries(package))
        entries[1] = replace(entries[1], event_hash="f" * 64)
        verified_witness = VerifiedHistory(
            group_id="G-1", stream_id="group-tool-audit/global-v1", epoch=1,
            first_sequence=1, last_sequence=2, record_count=2, page_count=1,
            ordered_history_root="e" * 64,
            terminal_event_hash=package.manifest.final_event_hash,
        )
        with self.assertRaises(RecoverySourceError):
            reconcile_recovery_with_witness(
                package, verified_recovery, tuple(entries), verified_witness,
            )

    def test_recovery_witness_high_water_mismatch_is_rejected(self):
        package = self.package()
        verified_recovery = self.verify(package)
        verified_witness = VerifiedHistory(
            group_id="G-1", stream_id="group-tool-audit/global-v1", epoch=1,
            first_sequence=1, last_sequence=1, record_count=1, page_count=1,
            ordered_history_root="e" * 64,
            terminal_event_hash=package.records[0].event_hash,
        )
        with self.assertRaises(RecoverySourceError):
            reconcile_recovery_with_witness(
                package, verified_recovery, self.witness_entries(package), verified_witness,
            )

    def test_recovery_witness_reconciliation_requires_receipt_provenance(self):
        first = self.event(1, "", "event-1")
        records = (create_recovery_record(
            first, epoch=1, source_id="recovery-authority-A",
            created_at="2026-12-04T03:01:00Z",
        ),)
        manifest = create_recovery_manifest(
            records, manifest_id="manifest-no-witness", trusted_start=self.start,
            issued_at="2026-12-04T03:02:00Z", signing_private_key=self.private_key,
        )
        package = RecoveryPackage(manifest, records)
        verified_recovery = self.verify(package)
        verified_witness = VerifiedHistory(
            group_id="G-1", stream_id="group-tool-audit/global-v1", epoch=1,
            first_sequence=1, last_sequence=1, record_count=1, page_count=1,
            ordered_history_root="e" * 64, terminal_event_hash=first.event_hash,
        )
        with self.assertRaises(RecoverySourceError):
            reconcile_recovery_with_witness(
                package, verified_recovery, self.witness_entries(package), verified_witness,
            )

    def verified_witness_history(self, package):
        return VerifiedHistory(
            group_id=package.manifest.group_id,
            stream_id=package.manifest.stream_id,
            epoch=package.manifest.epoch,
            first_sequence=package.manifest.first_sequence,
            last_sequence=package.manifest.last_sequence,
            record_count=package.manifest.record_count,
            page_count=1,
            ordered_history_root="e" * 64,
            terminal_event_hash=package.manifest.final_event_hash,
        )

    def local_events(self, package):
        return tuple(
            SQLiteGroupToolAuditSink._deserialize_prepared_event(record.event_envelope_json)
            for record in package.records
        )

    def assess(self, package, local_events, witness_entries=None, witness_history=None):
        return assess_restore_state(
            local_events,
            package,
            self.verify(package),
            self.witness_entries(package) if witness_entries is None else witness_entries,
            self.verified_witness_history(package) if witness_history is None else witness_history,
        )

    def test_verified_restore_match_still_blocks_append(self):
        package = self.package()
        result = self.assess(package, self.local_events(package))
        self.assertEqual(result.classification, RestoreState.VERIFIED_MATCH)
        self.assertEqual(result.matched_event_count, 2)
        self.assertTrue(result.append_blocked)
        self.assertTrue(result.requires_authorized_restore_decision)

    def test_stale_local_backup_is_classified_behind_trusted_high_water(self):
        package = self.package()
        result = self.assess(package, self.local_events(package)[:1])
        self.assertEqual(result.classification, RestoreState.LOCAL_BEHIND_TRUSTED_HIGH_WATER)
        self.assertTrue(result.append_blocked)

    def test_local_events_ahead_of_trusted_high_water_are_quarantined(self):
        package = self.package()
        local = self.local_events(package)
        third = self.event(3, package.records[-1].event_hash, "event-3")
        result = self.assess(package, local + (third,))
        self.assertEqual(result.classification, RestoreState.LOCAL_AHEAD_OF_TRUSTED_HIGH_WATER)
        self.assertTrue(result.append_blocked)

    def test_local_sequence_gap_is_classified_and_append_remains_blocked(self):
        package = self.package()
        local = self.local_events(package)
        third = self.event(3, package.records[-1].event_hash, "event-3")
        result = self.assess(package, (local[0], third))
        self.assertEqual(result.classification, RestoreState.LOCAL_HISTORY_GAP)
        self.assertTrue(result.append_blocked)

    def test_local_event_hash_conflict_is_classified(self):
        package = self.package()
        local = list(self.local_events(package))
        conflicting = self.event(2, package.records[0].event_hash, "different-event-2")
        local[1] = conflicting
        result = self.assess(package, tuple(local))
        self.assertEqual(result.classification, RestoreState.LOCAL_RECOVERY_CONFLICT)
        self.assertTrue(result.append_blocked)

    def test_witness_and_recovery_high_water_skew_is_classified(self):
        package = self.package()
        witness = replace(
            self.verified_witness_history(package),
            last_sequence=1, record_count=1,
            terminal_event_hash=package.records[0].event_hash,
        )
        result = self.assess(package, self.local_events(package), witness_history=witness)
        self.assertEqual(result.classification, RestoreState.WITNESS_RECOVERY_MISMATCH)
        self.assertTrue(result.append_blocked)

    def test_witness_record_conflict_is_classified(self):
        package = self.package()
        entries = list(self.witness_entries(package))
        entries[0] = replace(entries[0], event_hash="f" * 64)
        result = self.assess(package, self.local_events(package), witness_entries=tuple(entries))
        self.assertEqual(result.classification, RestoreState.RECOVERY_WITNESS_CONFLICT)
        self.assertTrue(result.append_blocked)

    def test_duplicate_local_event_identity_is_classified(self):
        package = self.package()
        local = self.local_events(package)
        result = self.assess(package, (local[0], local[0]))
        self.assertEqual(result.classification, RestoreState.LOCAL_DUPLICATE)
        self.assertTrue(result.append_blocked)

    def test_recovery_write_idempotency_key_is_stable_and_record_bound(self):
        record = self.package().records[0]
        key = recovery_write_idempotency_key(record)
        self.assertEqual(key, recovery_write_idempotency_key(record))
        changed_event = self.event(1, "", "different-event")
        changed_record = create_recovery_record(
            changed_event, epoch=1, source_id="recovery-authority-A",
            created_at="2026-12-04T03:01:00Z",
        )
        self.assertNotEqual(key, recovery_write_idempotency_key(changed_record))

    def test_authoritative_not_found_allows_only_same_identity_retry(self):
        record = self.package().records[0]
        key = recovery_write_idempotency_key(record)
        result = resolve_recovery_write_outcome(
            record, idempotency_key=key, lookup_state=RecoveryLookupState.NOT_FOUND,
        )
        self.assertEqual(result.state, RecoveryWriteResolutionState.RETRY_SAME_IDENTITY)
        self.assertTrue(result.retry_same_identity)
        self.assertEqual(result.idempotency_key, key)
        self.assertTrue(result.append_blocked)

    def test_unavailable_lookup_preserves_unknown_outcome_without_retry(self):
        record = self.package().records[0]
        result = resolve_recovery_write_outcome(
            record, idempotency_key=recovery_write_idempotency_key(record),
            lookup_state=RecoveryLookupState.UNAVAILABLE,
        )
        self.assertEqual(result.state, RecoveryWriteResolutionState.OUTCOME_UNKNOWN)
        self.assertFalse(result.retry_same_identity)
        self.assertTrue(result.append_blocked)

    def test_exact_found_record_requires_signed_durable_receipt(self):
        record = self.package().records[0]
        result = resolve_recovery_write_outcome(
            record, idempotency_key=recovery_write_idempotency_key(record),
            lookup_state=RecoveryLookupState.FOUND, lookup_record=record,
        )
        self.assertEqual(result.state, RecoveryWriteResolutionState.RECEIPT_REQUIRED)
        self.assertFalse(result.durable_acknowledged)
        self.assertTrue(result.append_blocked)

    def test_exact_signed_receipt_resolves_found_write(self):
        record = self.package().records[0]
        receipt = create_recovery_write_receipt(
            record, receipt_id="write-receipt-1",
            issued_at="2026-12-04T03:03:00Z", signing_private_key=self.private_key,
        )
        result = resolve_recovery_write_outcome(
            record, idempotency_key=recovery_write_idempotency_key(record),
            lookup_state=RecoveryLookupState.FOUND, lookup_record=record,
            receipt=receipt, receipt_public_key=self.public_key,
            expected_signing_key_id=self.key_id,
        )
        self.assertEqual(result.state, RecoveryWriteResolutionState.DURABLE_ACKNOWLEDGED)
        self.assertTrue(result.durable_acknowledged)
        self.assertTrue(result.append_blocked)

    def test_signed_receipt_can_resolve_temporarily_unavailable_lookup(self):
        record = self.package().records[0]
        receipt = create_recovery_write_receipt(
            record, receipt_id="write-receipt-1",
            issued_at="2026-12-04T03:03:00Z", signing_private_key=self.private_key,
        )
        result = resolve_recovery_write_outcome(
            record, idempotency_key=recovery_write_idempotency_key(record),
            lookup_state=RecoveryLookupState.UNAVAILABLE,
            receipt=receipt, receipt_public_key=self.public_key,
            expected_signing_key_id=self.key_id,
        )
        self.assertEqual(result.state, RecoveryWriteResolutionState.DURABLE_ACKNOWLEDGED)
        self.assertTrue(result.append_blocked)

    def test_conflicting_found_record_is_quarantined(self):
        record = self.package().records[0]
        conflicting_event = self.event(1, "", "different-event")
        conflicting = create_recovery_record(
            conflicting_event, epoch=1, source_id="recovery-authority-A",
            created_at="2026-12-04T03:01:00Z",
        )
        result = resolve_recovery_write_outcome(
            record, idempotency_key=recovery_write_idempotency_key(record),
            lookup_state=RecoveryLookupState.FOUND, lookup_record=conflicting,
        )
        self.assertEqual(result.state, RecoveryWriteResolutionState.QUARANTINED)
        self.assertTrue(result.append_blocked)

    def test_changed_idempotency_key_is_quarantined(self):
        record = self.package().records[0]
        result = resolve_recovery_write_outcome(
            record, idempotency_key="recovery-write-v1:wrong",
            lookup_state=RecoveryLookupState.NOT_FOUND,
        )
        self.assertEqual(result.state, RecoveryWriteResolutionState.QUARANTINED)
        self.assertFalse(result.retry_same_identity)

    def test_invalid_durable_receipt_is_quarantined(self):
        record = self.package().records[0]
        receipt = create_recovery_write_receipt(
            record, receipt_id="write-receipt-1",
            issued_at="2026-12-04T03:03:00Z", signing_private_key=self.private_key,
        )
        receipt = replace(receipt, durability_state="PENDING")
        result = resolve_recovery_write_outcome(
            record, idempotency_key=recovery_write_idempotency_key(record),
            lookup_state=RecoveryLookupState.FOUND, lookup_record=record,
            receipt=receipt, receipt_public_key=self.public_key,
            expected_signing_key_id=self.key_id,
        )
        self.assertEqual(result.state, RecoveryWriteResolutionState.QUARANTINED)
        self.assertTrue(result.append_blocked)

    def test_not_found_conflicting_with_receipt_is_quarantined(self):
        record = self.package().records[0]
        receipt = create_recovery_write_receipt(
            record, receipt_id="write-receipt-1",
            issued_at="2026-12-04T03:03:00Z", signing_private_key=self.private_key,
        )
        result = resolve_recovery_write_outcome(
            record, idempotency_key=recovery_write_idempotency_key(record),
            lookup_state=RecoveryLookupState.NOT_FOUND,
            receipt=receipt, receipt_public_key=self.public_key,
            expected_signing_key_id=self.key_id,
        )
        self.assertEqual(result.state, RecoveryWriteResolutionState.QUARANTINED)

    def test_found_without_record_is_quarantined(self):
        record = self.package().records[0]
        result = resolve_recovery_write_outcome(
            record, idempotency_key=recovery_write_idempotency_key(record),
            lookup_state=RecoveryLookupState.FOUND,
        )
        self.assertEqual(result.state, RecoveryWriteResolutionState.QUARANTINED)

    def test_lost_response_after_durable_write_is_resolved_by_same_identity_retry(self):
        record = self.package().records[0]
        source = DeterministicRecoverySourceFake(self.private_key)
        source.lose_next_response_after_durable = True
        key = recovery_write_idempotency_key(record)
        with self.assertRaises(SimulatedLostResponse):
            source.put_recovery_record(record, key)
        found = source.read_by_event_id(record.event_id)
        unknown = resolve_recovery_write_outcome(
            record, idempotency_key=key, lookup_state=RecoveryLookupState.FOUND,
            lookup_record=found,
        )
        self.assertEqual(unknown.state, RecoveryWriteResolutionState.RECEIPT_REQUIRED)
        receipt = source.put_recovery_record(record, key)
        resolved = resolve_recovery_write_outcome(
            record, idempotency_key=key, lookup_state=RecoveryLookupState.FOUND,
            lookup_record=found, receipt=receipt, receipt_public_key=self.public_key,
            expected_signing_key_id=self.key_id,
        )
        self.assertEqual(resolved.state, RecoveryWriteResolutionState.DURABLE_ACKNOWLEDGED)
        self.assertTrue(resolved.append_blocked)

    def test_test_source_rejects_same_event_identity_with_different_content(self):
        record = self.package().records[0]
        source = DeterministicRecoverySourceFake(self.private_key)
        source.put_recovery_record(record, recovery_write_idempotency_key(record))
        conflicting = replace(record, source_id="different-source-id")
        with self.assertRaises(RecoverySourceConflict):
            source.put_recovery_record(conflicting, recovery_write_idempotency_key(conflicting))

    def test_retrying_identical_write_returns_the_original_receipt(self):
        record = self.package().records[0]
        source = DeterministicRecoverySourceFake(self.private_key)
        key = recovery_write_idempotency_key(record)
        first = source.put_recovery_record(record, key)
        second = source.put_recovery_record(record, key)
        self.assertEqual(first, second)

    def test_manifest_pinned_pagination_does_not_expand_after_later_append(self):
        package = self.package()
        source = DeterministicRecoverySourceFake(self.private_key)
        for record in package.records:
            source.put_recovery_record(record, recovery_write_idempotency_key(record))
        old_manifest = source.publish_manifest(package.records, self.start, "manifest-old")
        first_page = source.list_recovery_records(
            old_manifest.stream_id, old_manifest.epoch, old_manifest.manifest_id, 0, 1,
        )
        self.assertEqual(tuple(x.sequence for x in first_page.records), (1,))
        self.assertEqual(first_page.next_after_sequence, 1)
        self.assertFalse(first_page.end_of_range)

        third_event = self.event(3, package.records[-1].event_hash, "event-3")
        third_record = create_recovery_record(
            third_event, epoch=1, source_id="recovery-authority-A",
            created_at="2026-12-04T04:02:00Z",
        )
        source.put_recovery_record(third_record, recovery_write_idempotency_key(third_record))
        source.publish_manifest(package.records + (third_record,), self.start, "manifest-new")
        old_second_page = source.list_recovery_records(
            old_manifest.stream_id, old_manifest.epoch, old_manifest.manifest_id, 1, 2,
        )
        self.assertEqual(tuple(x.sequence for x in old_second_page.records), (2,))
        self.assertTrue(old_second_page.end_of_range)

    def epoch_transition(self, prior):
        unsigned = EpochTransition(
            schema_version=1,
            transition_id="recovery-epoch-transition-2",
            group_id=prior.group_id,
            stream_id=prior.stream_id,
            prior_epoch=prior.epoch,
            new_epoch=prior.epoch + 1,
            prior_checkpoint_id=prior.checkpoint_id,
            prior_sequence=prior.sequence,
            prior_hash=prior.event_hash,
            new_epoch_start_sequence=0,
            new_epoch_start_hash=prior.event_hash,
            reason_code="RECOVERY_EPOCH_ROTATION",
            authority_id="root-recovery-authority",
            effective_at="2026-12-04T04:30:00Z",
            root_key_id=self.root_key_id,
            signature_algorithm="ed25519-v1",
            signature=bytes(64),
        )
        return replace(
            unsigned,
            signature=sign_record(
                self.root_private, unsigned.body(), ProofDomain.EPOCH_TRANSITION,
            ),
        )

    def test_signed_recovery_checkpoint_advances_monotonically(self):
        package = self.package()
        verified = self.verify(package)
        checkpoint = create_recovery_checkpoint(
            package.manifest, self.start, checkpoint_id="recovery-cp-2",
            issued_at="2026-12-04T04:10:00Z", signing_private_key=self.private_key,
        )
        trusted = verify_recovery_checkpoint(
            checkpoint, package.manifest, verified, self.start, self.public_key,
            expected_signing_key_id=self.key_id,
        )
        self.assertEqual((trusted.epoch, trusted.sequence, trusted.event_hash),
                         (1, 2, package.manifest.final_event_hash))

    def test_recovery_checkpoint_rejects_rollback_to_older_start_checkpoint(self):
        package = self.package()
        later = TrustedCheckpoint(
            "recovery-cp-later", "G-1", "group-tool-audit/global-v1",
            1, 3, "f" * 64,
        )
        with self.assertRaises(RecoverySourceError):
            create_recovery_checkpoint(
                package.manifest, later, checkpoint_id="rollback-cp",
                issued_at="2026-12-04T04:10:00Z", signing_private_key=self.private_key,
            )

    def test_recovery_checkpoint_signature_tampering_is_rejected(self):
        package = self.package()
        verified = self.verify(package)
        checkpoint = create_recovery_checkpoint(
            package.manifest, self.start, checkpoint_id="recovery-cp-2",
            issued_at="2026-12-04T04:10:00Z", signing_private_key=self.private_key,
        )
        changed = replace(checkpoint, sequence=1)
        with self.assertRaises(RecoverySourceError):
            verify_recovery_checkpoint(
                changed, package.manifest, verified, self.start, self.public_key,
                expected_signing_key_id=self.key_id,
            )

    def test_recovery_checkpoint_requires_exact_resolved_public_key(self):
        package = self.package()
        verified = self.verify(package)
        checkpoint = create_recovery_checkpoint(
            package.manifest, self.start, checkpoint_id="recovery-cp-2",
            issued_at="2026-12-04T04:10:00Z", signing_private_key=self.private_key,
        )
        other = Ed25519PrivateKey.from_private_bytes(bytes(range(2, 34))).public_key()
        with self.assertRaises(RecoverySourceError):
            verify_recovery_checkpoint(
                checkpoint, package.manifest, verified, self.start, other,
                expected_signing_key_id=self.key_id,
            )

    def test_new_epoch_checkpoint_requires_separately_verified_transition(self):
        prior_hash = "a" * 64
        prior = TrustedCheckpoint(
            "recovery-cp-9", "G-1", "group-tool-audit/global-v1", 1, 9, prior_hash,
        )
        transition = self.epoch_transition(prior)
        transition_checkpoint = verify_epoch_transition(
            transition, self.root_public, expected_root_key_id=self.root_key_id,
            trusted_prior_checkpoint=prior,
        )
        event = self.event(1, prior_hash, "event-epoch-2")
        record = create_recovery_record(
            event, epoch=2, source_id="recovery-authority-A",
            created_at="2026-12-04T04:31:00Z",
        )
        manifest = create_recovery_manifest(
            (record,), manifest_id="manifest-epoch-2",
            trusted_start=transition_checkpoint, issued_at="2026-12-04T04:32:00Z",
            signing_private_key=self.private_key,
        )
        package = RecoveryPackage(manifest, (record,))
        verified = verify_recovery_package(
            package, self.public_key, transition_checkpoint,
            expected_signing_key_id=self.key_id,
        )
        checkpoint = create_recovery_checkpoint(
            manifest, prior, checkpoint_id="recovery-cp-epoch-2",
            issued_at="2026-12-04T04:33:00Z", signing_private_key=self.private_key,
            transition_checkpoint=transition_checkpoint,
        )
        trusted = verify_recovery_checkpoint(
            checkpoint, manifest, verified, prior, self.public_key,
            expected_signing_key_id=self.key_id,
            transition_checkpoint=transition_checkpoint,
        )
        self.assertEqual((trusted.epoch, trusted.sequence), (2, 1))

    def test_recovery_checkpoint_cannot_skip_epochs(self):
        prior = TrustedCheckpoint(
            "recovery-cp-9", "G-1", "group-tool-audit/global-v1", 1, 9, "a" * 64,
        )
        skipped_start = TrustedCheckpoint(
            "unverified-transition-3", "G-1", "group-tool-audit/global-v1",
            3, 0, prior.event_hash,
        )
        event = self.event(1, prior.event_hash, "event-epoch-3")
        record = create_recovery_record(
            event, epoch=3, source_id="recovery-authority-A",
            created_at="2026-12-04T04:31:00Z",
        )
        manifest = create_recovery_manifest(
            (record,), manifest_id="manifest-epoch-3",
            trusted_start=skipped_start, issued_at="2026-12-04T04:32:00Z",
            signing_private_key=self.private_key,
        )
        with self.assertRaises(RecoverySourceError):
            create_recovery_checkpoint(
                manifest, prior, checkpoint_id="recovery-cp-epoch-3",
                issued_at="2026-12-04T04:33:00Z", signing_private_key=self.private_key,
                transition_checkpoint=skipped_start,
            )

    def test_new_epoch_checkpoint_without_transition_is_rejected(self):
        prior = TrustedCheckpoint(
            "recovery-cp-9", "G-1", "group-tool-audit/global-v1", 1, 9, "a" * 64,
        )
        event = self.event(1, prior.event_hash, "event-epoch-2")
        record = create_recovery_record(
            event, epoch=2, source_id="recovery-authority-A",
            created_at="2026-12-04T04:31:00Z",
        )
        manifest = create_recovery_manifest(
            (record,), manifest_id="manifest-epoch-2",
            trusted_start=TrustedCheckpoint(
                "unverified-transition", "G-1", "group-tool-audit/global-v1",
                2, 0, prior.event_hash,
            ),
            issued_at="2026-12-04T04:32:00Z", signing_private_key=self.private_key,
        )
        with self.assertRaises(RecoverySourceError):
            create_recovery_checkpoint(
                manifest, prior, checkpoint_id="recovery-cp-epoch-2",
                issued_at="2026-12-04T04:33:00Z", signing_private_key=self.private_key,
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


    def test_read_only_recovery_loader_reads_manifest_pinned_pages_and_verifies(self):
        package = self.package()
        source = DeterministicRecoverySourceFake(self.private_key)
        for record in package.records:
            source.put_recovery_record(record, recovery_write_idempotency_key(record))
        source.publish_manifest(package.records, self.start, package.manifest.manifest_id)
        loaded = load_and_verify_recovery_package(
            source, manifest_id=package.manifest.manifest_id,
            stream_id=package.manifest.stream_id, epoch=package.manifest.epoch,
            trusted_checkpoint=self.start, public_key=self.public_key,
            expected_signing_key_id=self.key_id, page_size=1,
        )
        self.assertEqual(loaded.verified, self.verify(package))
        self.assertEqual(loaded.pages_read, 2)

    def test_read_only_recovery_loader_rejects_manifest_substitution(self):
        package = self.package()
        source = DeterministicRecoverySourceFake(self.private_key)
        source.publish_manifest(package.records, self.start, "different-manifest")
        with self.assertRaises(RecoverySourceError):
            load_and_verify_recovery_package(
                source, manifest_id=package.manifest.manifest_id,
                stream_id=package.manifest.stream_id, epoch=package.manifest.epoch,
                trusted_checkpoint=self.start, public_key=self.public_key,
                expected_signing_key_id=self.key_id,
            )

    def test_read_only_recovery_loader_rejects_non_advancing_page_cursor(self):
        package = self.package()
        source = DeterministicRecoverySourceFake(self.private_key)
        source.publish_manifest(package.records, self.start, package.manifest.manifest_id)
        original = source.list_recovery_records
        def repeated_cursor(stream_id, epoch, manifest_id, after_sequence, limit):
            page = original(stream_id, epoch, manifest_id, after_sequence, limit)
            return replace(page, end_of_range=False, next_after_sequence=after_sequence)
        source.list_recovery_records = repeated_cursor
        with self.assertRaises(RecoverySourceError):
            load_and_verify_recovery_package(
                source, manifest_id=package.manifest.manifest_id,
                stream_id=package.manifest.stream_id, epoch=package.manifest.epoch,
                trusted_checkpoint=self.start, public_key=self.public_key,
                expected_signing_key_id=self.key_id, page_size=1,
            )

    def test_read_only_recovery_loader_rejects_incomplete_terminal_page(self):
        package = self.package()
        source = DeterministicRecoverySourceFake(self.private_key)
        source.publish_manifest(package.records, self.start, package.manifest.manifest_id)
        original = source.list_recovery_records
        def truncated_terminal(stream_id, epoch, manifest_id, after_sequence, limit):
            page = original(stream_id, epoch, manifest_id, after_sequence, limit)
            if page.end_of_range:
                return replace(page, records=())
            return page
        source.list_recovery_records = truncated_terminal
        with self.assertRaises(RecoverySourceError):
            load_and_verify_recovery_package(
                source, manifest_id=package.manifest.manifest_id,
                stream_id=package.manifest.stream_id, epoch=package.manifest.epoch,
                trusted_checkpoint=self.start, public_key=self.public_key,
                expected_signing_key_id=self.key_id, page_size=1,
            )

if __name__ == "__main__":
    unittest.main()
