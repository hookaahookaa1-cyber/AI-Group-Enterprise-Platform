from __future__ import annotations

from dataclasses import replace
import hashlib
import os
from pathlib import Path
import unittest
from uuid import uuid4

import psycopg

from group_foundation.audit_contract import (
    AppendDisposition,
    ExactEventDisposition,
    ExactEventLookupResult,
    FoundationAuditAppendReceipt,
    FoundationAuditEnvelopeV1,
)
from group_foundation.postgres_audit_store import PostgreSQLFoundationAuditStore
from tia.agents.audit_witness import (
    InMemoryTIAAuditWitnessStore,
    TIAAuditWitnessCoordinator,
)
from tia.agents.postgres_tool_audit_outbox import (
    PostgreSQLTIAFoundationAuditOutboxRelay,
    PostgreSQLTIAToolAuditOutbox,
    TIAAuditOutboxConflict,
    TIAAuditOutboxState,
    source_event_id_for_transition_key,
    transition_key_sha256,
)


DSN = os.getenv("TIA_POSTGRES_DSN")


@unittest.skipUnless(DSN, "TIA_POSTGRES_DSN is required for PostgreSQL source outbox conformance")
class PostgreSQLTIAToolAuditOutboxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = f"test_tia_tool_audit_outbox_{uuid4().hex}"
        cls.connection = psycopg.connect(DSN)
        cls.connection.execute(f'CREATE SCHEMA "{cls.schema}"')
        cls.connection.commit()
        cls.connection.execute(f'SET search_path TO "{cls.schema}"')
        cls.connection.commit()
        migration = (
            Path(__file__).resolve().parents[1]
            / "db/migrations/tia/0020_create_tia_tool_audit_outbox.sql"
        ).read_text(encoding="utf-8")
        cls.connection.execute(migration)
        cls.connection.commit()
        witness_quarantine_migration = (
            Path(__file__).resolve().parents[1]
            / "db/migrations/tia/0021_allow_tia_witness_conflict_quarantine.sql"
        ).read_text(encoding="utf-8")
        cls.connection.execute(witness_quarantine_migration)
        cls.connection.commit()

    @classmethod
    def tearDownClass(cls):
        cls.connection.execute(f'DROP SCHEMA IF EXISTS "{cls.schema}" CASCADE')
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        self.connection.execute("TRUNCATE TABLE tia_tool_audit_outbox")
        self.connection.commit()
        self.outbox = PostgreSQLTIAToolAuditOutbox(self.connection)

    def tearDown(self):
        self.connection.rollback()
        self.connection.close()

    @staticmethod
    def envelope(transition_key: str, event_class: str = "started", **changes):
        base = FoundationAuditEnvelopeV1(
            source_system="tia.tool_broker",
            source_event_id=source_event_id_for_transition_key(transition_key),
            producer_event_name="tia.tool.invoke",
            actor_ref="worker:EMP-1",
            actor_kind="worker",
            scope_ref="business:BUS-1",
            resource_type="tia_tool_invocation",
            resource_id="tia-invocation:v1:abc123",
            outcome=event_class,
            occurred_at="2026-12-22T02:00:00+00:00",
            correlation_id="attempt:ATTEMPT-1",
            policy_class_ref="D05-W1-FND061-001/FOUNDATION_ONLY/READ_ONLY",
            provenance_refs=(
                "task:TASK-1",
                "tool:TOOL-1",
                "worker:WORKER-1",
                "role:ROLE-1",
                "business:BUS-1",
            ),
        )
        return replace(base, **changes)

    def test_transition_identity_is_stable_and_namespace_scoped(self):
        key = "started|TASK-1|TOOL-1|IDEMPOTENCY-1"
        self.assertEqual(transition_key_sha256(key), transition_key_sha256(key))
        self.assertEqual(
            source_event_id_for_transition_key(key),
            source_event_id_for_transition_key(key),
        )
        self.assertNotEqual(
            source_event_id_for_transition_key(key),
            source_event_id_for_transition_key(key + "|other"),
        )
        self.assertRegex(
            source_event_id_for_transition_key(key),
            r"^tia[.]tool[.]invoke:v1:[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
        )
        with self.assertRaises(ValueError):
            transition_key_sha256("")

    def test_persist_requires_caller_transaction_and_is_idempotent(self):
        key = "started|TASK-1|TOOL-1|IDEMPOTENCY-1"
        event = self.envelope(key)
        with self.assertRaisesRegex(RuntimeError, "active caller transaction"):
            self.outbox.persist_in_current_transaction(event, transition_key=key)

        with self.connection.transaction():
            first = self.outbox.persist_in_current_transaction(event, transition_key=key)
            second = self.outbox.persist_in_current_transaction(event, transition_key=key)
            self.assertEqual(first.outbox_id, second.outbox_id)
            self.assertEqual(first.envelope.canonical_immutable_content(),
                             second.envelope.canonical_immutable_content())
            self.assertEqual(first.delivery_state, TIAAuditOutboxState.PENDING)

        stored = self.outbox.get_by_transition_key(key)
        self.assertIsNotNone(stored)
        self.assertEqual(stored.outbox_id, event.source_event_id)
        self.assertEqual(stored.envelope.canonical_immutable_content(),
                         event.canonical_immutable_content())

    def test_caller_rollback_removes_source_intent_atomically(self):
        key = "started|TASK-ROLLBACK|TOOL-1|IDEMPOTENCY-1"
        event = self.envelope(key)
        with self.assertRaisesRegex(RuntimeError, "rollback source intent"):
            with self.connection.transaction():
                self.outbox.persist_in_current_transaction(event, transition_key=key)
                raise RuntimeError("rollback source intent")
        self.assertIsNone(self.outbox.get_by_transition_key(key))

    def test_same_transition_key_with_different_immutable_content_conflicts(self):
        key = "completed|TASK-1|TOOL-1|IDEMPOTENCY-1"
        event = self.envelope(key, "completed")
        stored = self.outbox.record(event, transition_key=key)
        conflict = replace(event, correlation_id="attempt:ATTEMPT-OTHER")
        with self.assertRaises(TIAAuditOutboxConflict):
            self.outbox.record(conflict, transition_key=key)
        self.assertEqual(self.outbox.get(stored.outbox_id).envelope.outcome, "completed")

    def test_exactly_eight_owner_selected_event_classes_are_allowed(self):
        selected = (
            "not_executed_destination_fence_unavailable",
            "not_executed_fence_unavailable",
            "not_executed_stale_lease",
            "idempotent_replay",
            "started",
            "not_executed_before_provider",
            "outcome_unknown",
            "completed",
        )
        for index, event_class in enumerate(selected):
            key = f"selected|TASK-{index}|TOOL-1|IDEMPOTENCY-1"
            record = self.outbox.record(
                self.envelope(key, event_class), transition_key=key,
            )
            self.assertEqual(record.envelope.producer_event_name, "tia.tool.invoke")
            self.assertEqual(record.envelope.outcome, event_class)

        for event_class in (
            "denied_before_claim",
            "start_audit_rejected",
            "terminal_audit_rejected",
            "claim_conflict",
        ):
            key = f"deferred|{event_class}|TASK-1"
            with self.assertRaisesRegex(ValueError, "eight D02-selected semantic rows"):
                self.outbox.record(
                    self.envelope(key, event_class), transition_key=key,
                )

    def test_unrecognized_d05_policy_reference_is_rejected(self):
        key = "policy|TASK-1|TOOL-1|IDEMPOTENCY-1"
        event = replace(self.envelope(key), policy_class_ref="D05:UNRECOGNIZED")
        with self.assertRaisesRegex(ValueError, "exact D05 FND061"):
            self.outbox.record(event, transition_key=key)

    def test_wrong_source_event_id_or_event_name_is_rejected(self):
        key = "started|TASK-1|TOOL-1|IDEMPOTENCY-1"
        event = self.envelope(key)
        with self.assertRaisesRegex(ValueError, "stable transition identity"):
            self.outbox.record(
                replace(event, source_event_id="tia.tool.invoke:v1:00000000-0000-5000-8000-000000000000"),
                transition_key=key,
            )
        with self.assertRaisesRegex(ValueError, "fixed TIA producer action"):
            self.outbox.record(
                replace(event, producer_event_name="tia.tool.invoke.unapproved"),
                transition_key=key,
            )
        with self.assertRaisesRegex(ValueError, "eight D02-selected semantic rows"):
            self.outbox.record(
                replace(event, outcome="not_selected"),
                transition_key=key,
            )

    def test_pending_attempt_and_delivered_acknowledgement_are_idempotent(self):
        key = "completed|TASK-1|TOOL-1|IDEMPOTENCY-1"
        event = self.envelope(key, "completed")
        record = self.outbox.record(event, transition_key=key)
        attempted = self.outbox.record_attempt(record.outbox_id)
        self.assertEqual(attempted.attempt_count, 1)
        self.assertIsNotNone(attempted.last_attempt_at)

        content_hash = hashlib.sha256(
            event.canonical_immutable_content().encode("utf-8")
        ).hexdigest()
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.outbox.mark_delivered(
                record.outbox_id, foundation_content_sha256="0" * 64,
            )
        delivered = self.outbox.mark_delivered(
            record.outbox_id, foundation_content_sha256=content_hash,
        )
        self.assertEqual(delivered.delivery_state, TIAAuditOutboxState.DELIVERED)
        self.assertEqual(delivered.foundation_content_sha256, content_hash)
        self.assertIsNotNone(delivered.delivered_at)
        again = self.outbox.mark_delivered(
            record.outbox_id, foundation_content_sha256=content_hash,
        )
        self.assertEqual(again.delivery_state, TIAAuditOutboxState.DELIVERED)
        self.assertEqual(again.attempt_count, 1)
        self.assertEqual(self.outbox.pending(), ())

    def test_quarantine_is_bounded_terminal_and_owner_visible(self):
        key = "outcome_unknown|TASK-1|TOOL-1|IDEMPOTENCY-1"
        event = self.envelope(key, "outcome_unknown")
        record = self.outbox.record(event, transition_key=key)
        self.outbox.record_attempt(record.outbox_id)
        with self.assertRaises(ValueError):
            self.outbox.quarantine(record.outbox_id, hold_code="RAW_EXCEPTION_TEXT")
        held = self.outbox.quarantine(
            record.outbox_id, hold_code="FOUNDATION_OUTCOME_UNKNOWN",
        )
        self.assertEqual(held.delivery_state, TIAAuditOutboxState.QUARANTINED)
        self.assertEqual(held.hold_code, "FOUNDATION_OUTCOME_UNKNOWN")
        self.assertIsNotNone(held.held_at)
        self.assertEqual(len(self.outbox.quarantined()), 1)
        self.assertEqual(
            self.outbox.quarantine(
                record.outbox_id, hold_code="FOUNDATION_OUTCOME_UNKNOWN",
            ).delivery_state,
            TIAAuditOutboxState.QUARANTINED,
        )
        with self.assertRaises(TIAAuditOutboxConflict):
            self.outbox.mark_delivered(
                record.outbox_id,
                foundation_content_sha256=hashlib.sha256(
                    event.canonical_immutable_content().encode("utf-8")
                ).hexdigest(),
            )

    def test_database_rejects_source_preimage_mutation_and_delete(self):
        key = "started|TASK-IMMUTABLE|TOOL-1|IDEMPOTENCY-1"
        record = self.outbox.record(self.envelope(key), transition_key=key)
        with self.assertRaises(psycopg.Error):
            with self.connection.transaction():
                self.connection.execute(
                    "UPDATE tia_tool_audit_outbox SET immutable_content=%s WHERE outbox_id=%s",
                    (b"tampered", record.outbox_id),
                )
        self.connection.rollback()
        with self.assertRaises(psycopg.Error):
            with self.connection.transaction():
                self.connection.execute(
                    "DELETE FROM tia_tool_audit_outbox WHERE outbox_id=%s",
                    (record.outbox_id,),
                )
        self.connection.rollback()
        self.assertIsNotNone(self.outbox.get(record.outbox_id))

    def test_delivery_lock_serializes_two_relay_processes(self):
        key = "started|TASK-LOCK|TOOL-1|IDEMPOTENCY-1"
        record = self.outbox.record(self.envelope(key), transition_key=key)
        second_connection = psycopg.connect(DSN)
        try:
            second_connection.execute(f'SET search_path TO "{self.schema}"')
            second_connection.commit()
            second_outbox = PostgreSQLTIAToolAuditOutbox(second_connection)
            with self.outbox.delivery_lock(record.outbox_id) as first_acquired:
                self.assertTrue(first_acquired)
                with second_outbox.delivery_lock(record.outbox_id) as second_acquired:
                    self.assertFalse(second_acquired)
            with second_outbox.delivery_lock(record.outbox_id) as acquired_after_release:
                self.assertTrue(acquired_after_release)
        finally:
            second_connection.rollback()
            second_connection.close()

    def test_foundation_only_relay_does_not_enter_append_for_d05_witness_required_event(self):
        key = "internal_write|TASK-WITNESS|TOOL-1|IDEMPOTENCY-1"
        event = replace(
            self.envelope(key),
            policy_class_ref="D05-W1-FND061-001/WITNESS_REQUIRED/INTERNAL_WRITE",
        )
        record = self.outbox.record(event, transition_key=key)

        class FoundationOnlyPort:
            def __init__(self):
                self.stored = None
                self.append_calls = 0

            def read_exact(self, expected):
                if self.stored is None:
                    return ExactEventLookupResult(
                        expected.identity, ExactEventDisposition.NOT_FOUND_COMPLETE,
                    )
                return ExactEventLookupResult(
                    expected.identity, ExactEventDisposition.FOUND_MATCH, self.stored,
                )

            def append(self, envelope):
                self.append_calls += 1
                self.stored = envelope
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.COMMITTED,
                )

        port = FoundationOnlyPort()
        relay = PostgreSQLTIAFoundationAuditOutboxRelay(self.outbox, port)
        result = relay.deliver_one(record.outbox_id)
        self.assertEqual(result.delivery_state, TIAAuditOutboxState.PENDING)
        self.assertEqual(result.hold_code, "FOUNDATION_WITNESS_REQUIRED")
        self.assertEqual(port.append_calls, 0)
        self.assertEqual(
            self.outbox.get(record.outbox_id).delivery_state,
            TIAAuditOutboxState.PENDING,
        )
        # Without a TIA witness coordinator, no Foundation append is attempted.
        again = relay.deliver_one(record.outbox_id)
        self.assertEqual(again.delivery_state, TIAAuditOutboxState.PENDING)
        self.assertEqual(again.hold_code, "FOUNDATION_WITNESS_REQUIRED")
        self.assertEqual(port.append_calls, 0)

    def test_witness_required_relay_acknowledges_only_after_tia_committed_receipt(self):
        key = "internal_write|TASK-WITNESS-ACK|TOOL-1|IDEMPOTENCY-1"
        event = replace(
            self.envelope(key),
            policy_class_ref="D05-W1-FND061-001/WITNESS_REQUIRED/INTERNAL_WRITE",
        )
        record = self.outbox.record(event, transition_key=key)
        witness = InMemoryTIAAuditWitnessStore()

        class OrderedFoundationPort:
            def __init__(self):
                self.stored = None
                self.append_calls = 0

            def read_exact(self, expected):
                if self.stored is None:
                    return ExactEventLookupResult(
                        expected.identity, ExactEventDisposition.NOT_FOUND_COMPLETE,
                    )
                return ExactEventLookupResult(
                    expected.identity, ExactEventDisposition.FOUND_MATCH, self.stored,
                )

            def append(self, envelope):
                intent = witness.read_intent(
                    f"tia.ec08.witness:v1:{envelope.source_event_id}",
                )
                if intent is None or intent.state != "PREPARED":
                    raise AssertionError("Foundation append must follow TIA witness PREPARED")
                self.append_calls += 1
                self.stored = envelope
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.COMMITTED,
                )

        foundation = OrderedFoundationPort()
        coordinator = TIAAuditWitnessCoordinator(foundation, witness)
        relay = PostgreSQLTIAFoundationAuditOutboxRelay(
            self.outbox, foundation, witness_coordinator=coordinator,
        )
        result = relay.deliver_one(record.outbox_id)
        self.assertEqual(result.delivery_state, TIAAuditOutboxState.DELIVERED)
        self.assertEqual(foundation.append_calls, 1)
        intent = witness.read_intent(coordinator._intent_id(event))
        self.assertEqual(intent.state, "COMMITTED")
        self.assertEqual(
            self.outbox.get(record.outbox_id).foundation_content_sha256,
            hashlib.sha256(event.canonical_immutable_content().encode("utf-8")).hexdigest(),
        )

    def test_tia_witness_conflict_is_quarantined_with_bounded_migration_code(self):
        key = "internal_write|TASK-WITNESS-CONFLICT|TOOL-1|IDEMPOTENCY-1"
        event = replace(
            self.envelope(key),
            policy_class_ref="D05-W1-FND061-001/WITNESS_REQUIRED/INTERNAL_WRITE",
        )
        record = self.outbox.record(event, transition_key=key)
        conflicting = replace(event, outcome="completed")
        witness = InMemoryTIAAuditWitnessStore()

        class ConflictFoundationPort:
            def read_exact(self, expected):
                return ExactEventLookupResult(
                    expected.identity, ExactEventDisposition.FOUND_CONFLICT, conflicting,
                )

            def append(self, envelope):
                raise AssertionError("Foundation conflict must block append")

        foundation = ConflictFoundationPort()
        coordinator = TIAAuditWitnessCoordinator(foundation, witness)
        relay = PostgreSQLTIAFoundationAuditOutboxRelay(
            self.outbox, foundation, witness_coordinator=coordinator,
        )
        result = relay.deliver_one(record.outbox_id)
        self.assertEqual(result.delivery_state, TIAAuditOutboxState.QUARANTINED)
        self.assertEqual(result.hold_code, "TIA_WITNESS_CONFLICT")
        self.assertEqual(
            self.outbox.get(record.outbox_id).hold_code,
            "TIA_WITNESS_CONFLICT",
        )

    def test_relay_requires_authoritative_exact_readback_port(self):
        class AppendOnlyPort:
            def append(self, envelope):
                raise AssertionError("append must not be called")

        with self.assertRaisesRegex(TypeError, "authoritative exact read-back"):
            PostgreSQLTIAFoundationAuditOutboxRelay(self.outbox, AppendOnlyPort())

    def test_typed_foundation_relay_acknowledges_only_committed_exact_event(self):
        key = "started|TASK-RELAY|TOOL-1|IDEMPOTENCY-1"
        event = self.envelope(key)
        record = self.outbox.record(event, transition_key=key)

        foundation_schema = f"test_foundation_for_tia_outbox_{uuid4().hex}"
        foundation_connection = psycopg.connect(DSN)
        try:
            foundation_connection.execute(f'CREATE SCHEMA "{foundation_schema}"')
            foundation_connection.commit()
            foundation_connection.execute(f'SET search_path TO "{foundation_schema}"')
            foundation_connection.commit()
            foundation = PostgreSQLFoundationAuditStore(foundation_connection)
            relay = PostgreSQLTIAFoundationAuditOutboxRelay(self.outbox, foundation)
            result = relay.deliver_one(record.outbox_id)
            self.assertEqual(result.delivery_state, TIAAuditOutboxState.DELIVERED)
            self.assertEqual(
                foundation.read_exact(event).disposition,
                ExactEventDisposition.FOUND_MATCH,
            )
            again = relay.deliver_one(record.outbox_id)
            self.assertEqual(again.delivery_state, TIAAuditOutboxState.DELIVERED)
            self.assertEqual(self.outbox.get(record.outbox_id).attempt_count, 1)
        finally:
            foundation_connection.execute(
                f'DROP SCHEMA IF EXISTS "{foundation_schema}" CASCADE'
            )
            foundation_connection.commit()
            foundation_connection.close()

    def test_unknown_foundation_append_stays_pending_until_exact_readback_resolves(self):
        key = "started|TASK-UNKNOWN|TOOL-1|IDEMPOTENCY-1"
        event = self.envelope(key)
        record = self.outbox.record(event, transition_key=key)

        class UnknownPort:
            def __init__(self):
                self.append_calls = 0
                self.lookup_state = ExactEventDisposition.NOT_FOUND_COMPLETE

            def read_exact(self, expected):
                return ExactEventLookupResult(expected.identity, self.lookup_state)

            def append(self, envelope):
                self.append_calls += 1
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.UNKNOWN,
                )

        port = UnknownPort()
        relay = PostgreSQLTIAFoundationAuditOutboxRelay(self.outbox, port)
        first = relay.deliver_one(record.outbox_id)
        self.assertEqual(first.delivery_state, TIAAuditOutboxState.PENDING)
        self.assertEqual(first.hold_code, "FOUNDATION_OUTCOME_UNKNOWN")
        self.assertEqual(port.append_calls, 1)

        # The append outcome was unknown and the lookup could not yet prove
        # presence or complete absence. A later exact match resolves the same ID.
        port.lookup_state = ExactEventDisposition.FOUND_MATCH
        port.read_exact = lambda expected: ExactEventLookupResult(
            expected.identity, ExactEventDisposition.FOUND_MATCH, expected,
        )
        recovered = relay.deliver_one(record.outbox_id)
        self.assertEqual(recovered.delivery_state, TIAAuditOutboxState.DELIVERED)
        self.assertEqual(port.append_calls, 1)
        self.assertEqual(self.outbox.get(record.outbox_id).attempt_count, 2)

    def test_append_then_exception_is_confirmed_by_exact_readback_without_duplicate_append(self):
        key = "started|TASK-ACK-LOSS|TOOL-1|IDEMPOTENCY-1"
        event = self.envelope(key)
        record = self.outbox.record(event, transition_key=key)

        class AppendThenRaisePort:
            def __init__(self):
                self.stored = None
                self.append_calls = 0

            def read_exact(self, expected):
                if self.stored is None:
                    return ExactEventLookupResult(
                        expected.identity, ExactEventDisposition.NOT_FOUND_COMPLETE,
                    )
                return ExactEventLookupResult(
                    expected.identity, ExactEventDisposition.FOUND_MATCH, self.stored,
                )

            def append(self, envelope):
                self.append_calls += 1
                self.stored = envelope
                raise ConnectionError("acknowledgement lost after commit")

        port = AppendThenRaisePort()
        relay = PostgreSQLTIAFoundationAuditOutboxRelay(self.outbox, port)
        result = relay.deliver_one(record.outbox_id)
        self.assertEqual(result.delivery_state, TIAAuditOutboxState.DELIVERED)
        self.assertEqual(port.append_calls, 1)
        self.assertEqual(self.outbox.get(record.outbox_id).attempt_count, 1)

    def test_exact_readback_conflict_quarantines_without_append(self):
        key = "started|TASK-CONFLICT|TOOL-1|IDEMPOTENCY-1"
        event = self.envelope(key)
        record = self.outbox.record(event, transition_key=key)
        conflicting = replace(event, correlation_id="attempt:OTHER")

        class ConflictPort:
            def __init__(self):
                self.append_calls = 0

            def read_exact(self, expected):
                return ExactEventLookupResult(
                    expected.identity, ExactEventDisposition.FOUND_CONFLICT, conflicting,
                )

            def append(self, envelope):
                self.append_calls += 1
                raise AssertionError("conflict must block append")

        port = ConflictPort()
        result = PostgreSQLTIAFoundationAuditOutboxRelay(
            self.outbox, port,
        ).deliver_one(record.outbox_id)
        self.assertEqual(result.delivery_state, TIAAuditOutboxState.QUARANTINED)
        self.assertEqual(result.hold_code, "FOUNDATION_EVENT_CONFLICT")
        self.assertEqual(port.append_calls, 0)




if __name__ == "__main__":
    unittest.main()
