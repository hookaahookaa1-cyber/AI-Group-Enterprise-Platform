"""PostgreSQL source-outbox delivery and Foundation append-or-confirm tests."""
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.errors import DuplicateRecordError
from group_foundation.repository import InMemoryRegistryRepository
from tia.agents.model_usage_governance import ModelUsagePolicy
from tia.agents.postgres_model_usage_governance import PostgreSQLModelUsageGuard
from tia.agents.postgres_model_usage_audit import PostgreSQLModelUsageAuditOutboxRelay


DSN = os.environ.get("TIA_POSTGRES_DSN")


class ActorResolver:
    def resolve_actor_id(self, *, actor_role_id, scope):
        if (actor_role_id, scope.business_id) != ("researcher", "BUSINESS-A"):
            raise ValueError("unexpected role or scope")
        return "foundation-actor-a"

    def resolve_actor_id_for_worker(self, *, worker_id, actor_role_id, scope):
        if (worker_id, actor_role_id, scope.business_id) != ("EMP-1", "researcher", "BUSINESS-A"):
            raise ValueError("unexpected worker binding")
        return worker_id


class AppendThenRaiseRepository(InMemoryRegistryRepository):
    def __init__(self):
        super().__init__()
        self.raise_once = True

    def append_audit(self, event):
        super().append_audit(event)
        if self.raise_once:
            self.raise_once = False
            raise RuntimeError("simulated acknowledgement loss")


class FailingRepository(InMemoryRegistryRepository):
    def append_audit(self, event):
        raise RuntimeError("Foundation unavailable")


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLModelUsageAuditRelayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DSN)
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_reservations CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_policies CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_model_usage_event_mutation()")
            cur.execute(Path("db/migrations/tia/0015_create_tia_model_usage_guard.sql").read_text())
        cls.connection.commit()

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_reservations CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_policies CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_model_usage_event_mutation()")
            cur.execute("DROP FUNCTION IF EXISTS reject_model_usage_source_ack()")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("DROP TRIGGER IF EXISTS reject_model_usage_ack ON tia_model_usage_audit_outbox")
            cur.execute("TRUNCATE tia_model_usage_audit_outbox,tia_model_usage_events,"
                        "tia_model_usage_reservations,tia_model_usage_policies CASCADE")
        self.connection.commit()
        now = datetime.now(timezone.utc)
        guard = PostgreSQLModelUsageGuard(self.connection)
        guard.add_policy(ModelUsagePolicy(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            window_start=now-timedelta(minutes=1), window_end=now+timedelta(hours=1),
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
        self.repository = InMemoryRegistryRepository()
        self.relay = PostgreSQLModelUsageAuditOutboxRelay(
            self.connection, self.repository, ActorResolver(),
        )

    def test_append_then_transport_error_is_confirmed_without_duplicate(self):
        repository = AppendThenRaiseRepository()
        relay = PostgreSQLModelUsageAuditOutboxRelay(self.connection, repository, ActorResolver())
        item = relay.pending()[0]
        self.assertTrue(relay.relay_one(item.outbox_id))
        self.assertEqual(len(repository.audit_events), 1)
        self.assertEqual(repository.audit_events[0].event_id, item.outbox_id)
        self.assertEqual(relay.pending(), ())
        self.assertFalse(relay.relay_one(item.outbox_id))

    def test_foundation_unavailable_leaves_source_pending(self):
        relay = PostgreSQLModelUsageAuditOutboxRelay(self.connection, FailingRepository(), ActorResolver())
        item = relay.pending()[0]
        with self.assertRaisesRegex(RuntimeError, "Foundation unavailable"):
            relay.relay_one(item.outbox_id)
        self.assertEqual(len(relay.pending()), 1)
        self.assertEqual(relay.snapshot().pending_count, 1)

    def test_lost_source_ack_reconfirms_foundation_event_without_duplicate(self):
        item = self.relay.pending()[0]
        with self.connection.cursor() as cur:
            cur.execute("""
                CREATE OR REPLACE FUNCTION reject_model_usage_source_ack()
                RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN
                    IF NEW.delivery_state='DELIVERED' THEN
                        RAISE EXCEPTION 'source ack unavailable';
                    END IF;
                    RETURN NEW;
                END;
                $$
            """)
            cur.execute("""
                CREATE TRIGGER reject_model_usage_ack
                BEFORE UPDATE OF delivery_state ON tia_model_usage_audit_outbox
                FOR EACH ROW EXECUTE FUNCTION reject_model_usage_source_ack()
            """)
        self.connection.commit()
        with self.assertRaises(psycopg.errors.RaiseException):
            self.relay.relay_one(item.outbox_id)
        self.assertEqual(len(self.repository.audit_events), 1)
        self.assertEqual(len(self.relay.pending()), 1)
        with self.connection.cursor() as cur:
            cur.execute("DROP TRIGGER reject_model_usage_ack ON tia_model_usage_audit_outbox")
        self.connection.commit()
        self.assertTrue(self.relay.relay_one(item.outbox_id))
        self.assertEqual(len(self.repository.audit_events), 1)
        self.assertEqual(self.relay.pending(), ())

    def test_conflicting_or_ambiguous_foundation_event_is_never_acknowledged(self):
        item = self.relay.pending()[0]
        self.repository.append_audit(type("Event", (), {})()) if False else None
        class ConflictingRepository(InMemoryRegistryRepository):
            def list_audit_events(self, **filters):
                return (type("Conflicting", (), {
                    "event_id": item.outbox_id, "actor_id": "wrong-actor",
                    "action": "wrong", "resource_type": "tia_model_usage",
                    "resource_id": item.reservation_id, "scope_key": "business:BUSINESS-A",
                    "outcome": "RESERVED", "reason": "", "occurred_at": item.event_time.isoformat(),
                    "correlation_id": item.correlation_id,
                })(),)
        relay = PostgreSQLModelUsageAuditOutboxRelay(
            self.connection, ConflictingRepository(), ActorResolver(),
        )
        from tia.agents.model_usage_audit import ModelUsageAuditRelayError
        with self.assertRaises(ModelUsageAuditRelayError):
            relay.relay_one(item.outbox_id)
        self.assertEqual(len(relay.pending()), 1)

    def test_worker_bound_event_uses_exact_worker_identity(self):
        now = datetime.now(timezone.utc)
        guard = PostgreSQLModelUsageGuard(self.connection)
        guard.reserve(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier="local", task_id="TASK-W", correlation_id="corr-W",
            idempotency_key="attempt-W", reservation_id="reservation-W",
            occurred_at=now, actor_role_id="researcher", target_id="local-target",
            contract_version="v1", worker_id="EMP-1", task_attempt_id="claim-1",
        )
        item = next(x for x in self.relay.pending() if x.reservation_id == "reservation-W")
        self.assertTrue(self.relay.relay_one(item.outbox_id))
        event = next(x for x in self.repository.audit_events if x.event_id == item.outbox_id)
        self.assertEqual(event.actor_id, "EMP-1")
        self.assertIn("worker_id=EMP-1", event.reason)
        self.assertIn("task_attempt_id=claim-1", event.reason)


if __name__ == "__main__":
    unittest.main()
