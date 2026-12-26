"""Typed Foundation append/read-back conformance for the FND-079 PostgreSQL relay."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import unittest
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.audit_contract import (
    ExactEventDisposition,
    ExactEventLookupResult,
)
from group_foundation.postgres_audit_store import PostgreSQLFoundationAuditStore
from tia.agents.model_usage_governance import ModelUsagePolicy
from tia.agents.postgres_model_usage_governance import PostgreSQLModelUsageGuard
from tia.agents.postgres_model_usage_typed_audit import (
    PostgreSQLModelUsageAuditOutboxRelay,
)


DSN = os.environ.get("TIA_POSTGRES_DSN")


class ActorResolver:
    def resolve_actor_id(self, *, actor_role_id, scope):
        if (actor_role_id, scope.group_id, scope.company_id, scope.business_id) != (
            "researcher", "GROUP-A", "COMPANY-A", "BUSINESS-A",
        ):
            raise ValueError("unexpected role or exact scope")
        return "foundation-actor-a"

    def resolve_actor_id_for_worker(self, *, worker_id, actor_role_id, scope):
        if (worker_id, actor_role_id, scope.group_id, scope.company_id, scope.business_id) != (
            "EMP-1", "researcher", "GROUP-A", "COMPANY-A", "BUSINESS-A",
        ):
            raise ValueError("unexpected worker binding")
        return worker_id


class AppendThenRaisePort:
    """Simulate a lost append response after the Foundation commit succeeded."""

    def __init__(self, delegate):
        self.delegate = delegate
        self.connection = delegate.connection
        self.raise_once = True

    def append(self, envelope, *, transaction_ref=None):
        receipt = self.delegate.append(envelope, transaction_ref=transaction_ref)
        if self.raise_once:
            self.raise_once = False
            raise RuntimeError("simulated lost append acknowledgement")
        return receipt

    def read_exact(self, expected):
        return self.delegate.read_exact(expected)


class UnknownReadPort:
    def __init__(self, delegate):
        self.delegate = delegate
        self.connection = delegate.connection
        self.append_calls = 0

    def append(self, envelope, *, transaction_ref=None):
        self.append_calls += 1
        return self.delegate.append(envelope, transaction_ref=transaction_ref)

    def read_exact(self, expected):
        return ExactEventLookupResult(
            expected.identity, ExactEventDisposition.UNKNOWN,
        )


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLModelUsageTypedAuditRelayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source_schema = "tia_model_usage_typed_" + uuid4().hex
        cls.foundation_schema = "foundation_model_usage_typed_" + uuid4().hex
        cls.source_connection = psycopg.connect(DSN)
        cls.foundation_connection = psycopg.connect(DSN)
        cls.source_connection.execute(f'CREATE SCHEMA "{cls.source_schema}"')
        cls.source_connection.execute(f'SET search_path TO "{cls.source_schema}"')
        cls.source_connection.commit()
        cls.foundation_connection.execute(f'CREATE SCHEMA "{cls.foundation_schema}"')
        cls.foundation_connection.execute(f'SET search_path TO "{cls.foundation_schema}"')
        cls.foundation_connection.commit()
        with cls.source_connection.cursor() as cur:
            cur.execute(Path("db/migrations/tia/0015_create_tia_model_usage_guard.sql").read_text())
            cur.execute(Path("db/migrations/tia/0016_fnd079_audit_outbox_quarantine_and_immutability.sql").read_text())
        cls.source_connection.commit()
        cls.foundation_store = PostgreSQLFoundationAuditStore(cls.foundation_connection)

    @classmethod
    def tearDownClass(cls):
        for connection, schema in (
            (cls.source_connection, cls.source_schema),
            (cls.foundation_connection, cls.foundation_schema),
        ):
            if not connection.closed:
                connection.rollback()
                connection.execute("SET search_path TO public")
                connection.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
                connection.commit()
                connection.close()

    def setUp(self):
        with self.source_connection.cursor() as cur:
            cur.execute(
                "TRUNCATE tia_model_usage_audit_outbox,tia_model_usage_events,"
                "tia_model_usage_reservations,tia_model_usage_policies CASCADE"
            )
        self.source_connection.commit()
        now = datetime.now(timezone.utc)
        guard = PostgreSQLModelUsageGuard(self.source_connection)
        guard.add_policy(ModelUsagePolicy(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            window_start=now - timedelta(minutes=1), window_end=now + timedelta(hours=1),
            invocation_limit=5,
        ))
        guard.reserve(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier="local", task_id="TASK-A", correlation_id="corr-A",
            idempotency_key="attempt-A", reservation_id="reservation-A",
            occurred_at=now, actor_role_id="researcher", target_id="local-target",
            contract_version="v1",
        )
        self.relay = PostgreSQLModelUsageAuditOutboxRelay(
            self.source_connection, self.foundation_store, ActorResolver(),
        )

    def _foundation_count(self, outbox_id):
        return self.foundation_connection.execute(
            "SELECT COUNT(*) FROM audit_events WHERE source_system=%s AND source_event_id=%s",
            ("tia.model_usage", outbox_id),
        ).fetchone()[0]

    def test_typed_append_exact_primary_readback_precedes_source_ack(self):
        item = self.relay.pending()[0]
        expected = self.relay._envelope(
            item, actor_id=self.relay._freeze_actor(item),
        )
        self.assertTrue(self.relay.relay_one(item.outbox_id))
        lookup = self.foundation_store.read_exact(expected)
        self.assertEqual(lookup.disposition, ExactEventDisposition.FOUND_MATCH)
        self.assertEqual(lookup.stored_envelope, expected)
        source = self.source_connection.execute(
            "SELECT delivery_state,foundation_event_id FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
            (item.outbox_id,),
        ).fetchone()
        self.assertEqual(source, ("DELIVERED", item.outbox_id))
        self.assertEqual(self._foundation_count(item.outbox_id), 1)

    def test_lost_append_ack_is_resolved_by_exact_readback_without_duplicate(self):
        item = self.relay.pending()[0]
        port = AppendThenRaisePort(self.foundation_store)
        relay = PostgreSQLModelUsageAuditOutboxRelay(
            self.source_connection, port, ActorResolver(),
        )
        self.assertTrue(relay.relay_one(item.outbox_id))
        self.assertEqual(self._foundation_count(item.outbox_id), 1)
        self.assertEqual(relay.pending(), ())

    def test_identity_conflict_is_quarantined_and_never_acknowledged(self):
        item = self.relay.pending()[0]
        expected = self.relay._envelope(
            item, actor_id=self.relay._freeze_actor(item),
        )
        self.foundation_store.append(replace(expected, actor_ref="different-actor"))
        with self.assertRaisesRegex(RuntimeError, "different immutable content"):
            self.relay.relay_one(item.outbox_id)
        state = self.source_connection.execute(
            "SELECT delivery_state,hold_code,foundation_event_id FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
            (item.outbox_id,),
        ).fetchone()
        self.assertEqual(state, ("QUARANTINED", "FOUNDATION_EVENT_CONFLICT", None))
        self.assertEqual(self.relay.pending(), ())

    def test_incomplete_exact_lookup_is_held_without_append(self):
        item = self.relay.pending()[0]
        port = UnknownReadPort(self.foundation_store)
        relay = PostgreSQLModelUsageAuditOutboxRelay(
            self.source_connection, port, ActorResolver(),
        )
        with self.assertRaisesRegex(RuntimeError, "read-back is incomplete"):
            relay.relay_one(item.outbox_id)
        self.assertEqual(port.append_calls, 0)
        state = self.source_connection.execute(
            "SELECT delivery_state,hold_code FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
            (item.outbox_id,),
        ).fetchone()
        self.assertEqual(state, ("QUARANTINED", "FOUNDATION_READBACK_INCOMPLETE"))

    def test_source_ack_failure_recovers_by_same_identity_after_reconstruction(self):
        item = self.relay.pending()[0]
        with self.source_connection.cursor() as cur:
            cur.execute("""
                CREATE OR REPLACE FUNCTION reject_typed_model_usage_ack()
                RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN
                    IF NEW.delivery_state='DELIVERED' THEN
                        RAISE EXCEPTION 'source ack unavailable';
                    END IF;
                    RETURN NEW;
                END;
                $$;
            """)
            cur.execute("""
                CREATE TRIGGER reject_typed_model_usage_ack
                BEFORE UPDATE OF delivery_state ON tia_model_usage_audit_outbox
                FOR EACH ROW EXECUTE FUNCTION reject_typed_model_usage_ack()
            """)
        self.source_connection.commit()
        with self.assertRaises(psycopg.errors.RaiseException):
            self.relay.relay_one(item.outbox_id)
        self.assertEqual(self._foundation_count(item.outbox_id), 1)
        self.assertEqual(len(self.relay.pending()), 1)

        self.source_connection.execute(
            "DROP TRIGGER reject_typed_model_usage_ack ON tia_model_usage_audit_outbox"
        )
        self.source_connection.execute("DROP FUNCTION reject_typed_model_usage_ack()")
        self.source_connection.commit()
        fresh_source = psycopg.connect(DSN)
        try:
            fresh_source.execute(f'SET search_path TO "{self.source_schema}"')
            fresh_source.commit()
            recovered = PostgreSQLModelUsageAuditOutboxRelay(
                fresh_source, self.foundation_store, ActorResolver(),
            )
            self.assertTrue(recovered.relay_one(item.outbox_id))
            self.assertEqual(recovered.pending(), ())
            self.assertEqual(self._foundation_count(item.outbox_id), 1)
        finally:
            fresh_source.close()

    def test_worker_actor_and_d04_reason_are_preserved_in_typed_envelope(self):
        now = datetime.now(timezone.utc)
        guard = PostgreSQLModelUsageGuard(self.source_connection)
        guard.reserve(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier="local", task_id="TASK-W", correlation_id="corr-W",
            idempotency_key="attempt-W", reservation_id="reservation-W",
            occurred_at=now, actor_role_id="researcher", target_id="local-target",
            contract_version="v1", worker_id="EMP-1", task_attempt_id="claim-1",
        )
        item = next(x for x in self.relay.pending() if x.reservation_id == "reservation-W")
        expected = self.relay._envelope(
            item, actor_id=self.relay._freeze_actor(item),
        )
        self.assertEqual(expected.actor_ref, "EMP-1")
        self.assertEqual(expected.actor_kind, "worker_employee")
        reason_ref = next(x for x in expected.provenance_refs if x.startswith("model_usage_reason_json:"))
        self.assertIn('"schema":"tia.model_usage.audit.v1"', reason_ref)
        self.assertIn('"worker_id":"EMP-1"', reason_ref)
        self.assertIn('"task_attempt_id":"claim-1"', reason_ref)
        self.assertIn("decision:D05-W1-EC09-001", expected.provenance_refs)


    def test_witness_required_outcomes_remain_pending_and_outside_foundation_only_relay(self):
        now = datetime.now(timezone.utc)
        guard = PostgreSQLModelUsageGuard(self.source_connection)
        guard.reserve(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier="local", task_id="TASK-COUNTED", correlation_id="corr-counted",
            idempotency_key="attempt-counted", reservation_id="reservation-counted",
            occurred_at=now, actor_role_id="researcher", target_id="local-target",
            contract_version="v1",
        )
        guard.count_invocation("reservation-counted", business_id="BUSINESS-A")
        guard.reserve(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier="local", task_id="TASK-UNCERTAIN", correlation_id="corr-uncertain",
            idempotency_key="attempt-uncertain", reservation_id="reservation-uncertain",
            occurred_at=now, actor_role_id="researcher", target_id="local-target",
            contract_version="v1",
        )
        guard.mark_outcome_uncertain(
            "reservation-uncertain", business_id="BUSINESS-A",
            failure_code="PROVIDER_TIMEOUT",
        )

        eligible = self.relay.pending()
        witness = self.relay.witness_required()
        self.assertEqual(len(eligible), 3)
        self.assertEqual(
            {item.event_type for item in eligible},
            {"reservation_created"},
        )
        self.assertEqual(len(witness), 2)
        self.assertEqual(
            {item.event_type for item in witness},
            {"invocation_counted", "invocation_outcome_uncertain"},
        )

        batch = self.relay.relay_batch(limit=10)
        self.assertEqual(batch.attempted_count, 3)
        self.assertEqual(batch.delivered_count, 3)
        self.assertEqual(batch.pending_count, 2)
        snapshot = self.relay.snapshot()
        self.assertEqual(snapshot.pending_count, 2)
        self.assertEqual(snapshot.witness_required_count, 2)

        counted = next(item for item in witness if item.event_type == "invocation_counted")
        with self.assertRaisesRegex(RuntimeError, "EC-10 witness"):
            self.relay.relay_one(counted.outbox_id)
        for item in witness:
            state = self.source_connection.execute(
                "SELECT delivery_state,foundation_event_id FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
                (item.outbox_id,),
            ).fetchone()
            self.assertEqual(state, ("PENDING", None))
            self.assertEqual(self._foundation_count(item.outbox_id), 0)


if __name__ == "__main__":
    unittest.main()
