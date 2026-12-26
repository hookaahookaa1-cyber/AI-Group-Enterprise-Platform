"""PostgreSQL source-outbox delivery and Foundation append-or-confirm tests."""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys
import unittest
import socket
import struct
import threading
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.errors import DuplicateRecordError
from group_foundation.repository import AuditEvent, AuditEventLookupStatus, InMemoryRegistryRepository
from group_foundation.postgres_audit_store import PostgreSQLFoundationAuditStore
from tia.agents.model_usage_governance import ModelUsagePolicy
from tia.agents.postgres_model_usage_governance import PostgreSQLModelUsageGuard
from tia.agents.postgres_model_usage_audit import LegacyPostgreSQLModelUsageAuditOutboxRelay


DSN = os.environ.get("TIA_POSTGRES_DSN")


class CommitAckDropProxy:
    """TCP proxy that drops the PostgreSQL COMMIT response after ReadyForQuery."""

    def __init__(self, host: str, port: int, target_statement: bytes = b"INSERT INTO AUDIT_EVENTS"):
        self.host = host
        self.port = port
        self.target_statement = target_statement.upper()
        self.commit_seen = threading.Event()
        self.commit_response_dropped = threading.Event()
        self._target_statement_seen = threading.Event()
        self._closed = threading.Event()
        self._listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._listener.bind(("127.0.0.1", 0))
        self._listener.listen(1)
        self.local_port = self._listener.getsockname()[1]
        self._client = None
        self._upstream = None
        self._accept_thread = threading.Thread(target=self._serve, daemon=True)
        self._accept_thread.start()

    @staticmethod
    def _query_is_commit(payload: bytes) -> bool:
        try:
            query = payload.rstrip(b"\x00").decode("utf-8").strip().rstrip(";")
        except UnicodeDecodeError:
            return False
        return query.upper() == "COMMIT"

    def _serve(self):
        try:
            client, _ = self._listener.accept()
            self._client = client
            upstream = socket.create_connection((self.host, self.port), timeout=5)
            self._upstream = upstream
            client.settimeout(None)
            upstream.settimeout(None)

            def client_to_server():
                buffer = bytearray()
                startup = True
                while not self._closed.is_set():
                    data = client.recv(65536)
                    if not data:
                        break
                    buffer.extend(data)
                    while True:
                        if startup:
                            if len(buffer) < 4:
                                break
                            length = struct.unpack("!I", buffer[:4])[0]
                            if len(buffer) < length:
                                break
                            del buffer[:length]
                            startup = False
                            continue
                        if len(buffer) < 5:
                            break
                        message_type = buffer[0:1]
                        length = struct.unpack("!I", buffer[1:5])[0]
                        if len(buffer) < 1 + length:
                            break
                        payload = bytes(buffer[5:1 + length])
                        del buffer[:1 + length]
                        if message_type in (b"Q", b"P"):
                            normalized = payload.upper()
                            if self.target_statement in normalized:
                                self._target_statement_seen.set()
                            elif message_type == b"Q" and self._query_is_commit(payload) and self._target_statement_seen.is_set():
                                self.commit_seen.set()
                    upstream.sendall(data)
                self._close_sockets()

            def server_to_client():
                buffer = bytearray()
                while not self._closed.is_set():
                    data = upstream.recv(65536)
                    if not data:
                        break
                    buffer.extend(data)
                    drop = False
                    while len(buffer) >= 5:
                        message_type = buffer[0:1]
                        length = struct.unpack("!I", buffer[1:5])[0]
                        if len(buffer) < 1 + length:
                            break
                        del buffer[:1 + length]
                        if message_type == b"Z" and self.commit_seen.is_set():
                            drop = True
                            break
                    if drop:
                        self.commit_response_dropped.set()
                        self._close_sockets()
                        return
                    client.sendall(data)
                self._close_sockets()

            a = threading.Thread(target=client_to_server, daemon=True)
            b = threading.Thread(target=server_to_client, daemon=True)
            a.start()
            b.start()
            a.join()
            b.join()
        except OSError:
            self._close_sockets()

    def _close_sockets(self):
        if self._closed.is_set():
            return
        self._closed.set()
        for sock in (self._client, self._upstream, self._listener):
            if sock is not None:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                try:
                    sock.close()
                except OSError:
                    pass

    def wait_for_drop(self, timeout=5):
        return self.commit_response_dropped.wait(timeout)

    def close(self):
        self._close_sockets()
        self._accept_thread.join(timeout=2)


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
            cur.execute("DROP FUNCTION IF EXISTS tia_guard_model_usage_audit_outbox_update()")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_model_usage_audit_outbox_delete()")
            cur.execute(Path("db/migrations/tia/0015_create_tia_model_usage_guard.sql").read_text())
            cur.execute(Path("db/migrations/tia/0016_fnd079_audit_outbox_quarantine_and_immutability.sql").read_text())
        cls.connection.commit()

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_reservations CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_model_usage_policies CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_model_usage_event_mutation()")
            cur.execute("DROP FUNCTION IF EXISTS tia_guard_model_usage_audit_outbox_update()")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_model_usage_audit_outbox_delete()")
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
        self.relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(
            self.connection, self.repository, ActorResolver(),
        )

    def test_relay_uses_real_postgres_foundation_store_before_source_ack(self):
        foundation_connection = psycopg.connect(DSN)
        schema = "foundation_model_usage_relay_" + uuid4().hex
        try:
            foundation_connection.execute(f'CREATE SCHEMA "{schema}"')
            foundation_connection.execute(f'SET search_path TO "{schema}"')
            foundation_connection.commit()
            foundation_store = PostgreSQLFoundationAuditStore(foundation_connection)
            relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(
                self.connection, foundation_store, ActorResolver(),
            )
            item = relay.pending()[0]
            expected = AuditEvent(
                event_id=item.outbox_id,
                actor_id=relay._freeze_actor(item),
                action=relay._ACTIONS[item.event_type],
                resource_type="tia_model_usage",
                resource_id=item.reservation_id,
                scope_key=relay._scope_key(item),
                outcome=item.lifecycle_status,
                reason=relay._reason(item),
                occurred_at=item.event_time.isoformat(),
                correlation_id=item.correlation_id,
            )

            self.assertTrue(relay.relay_one(item.outbox_id))
            lookup = foundation_store.lookup_audit_event(expected)
            self.assertEqual(lookup.status, AuditEventLookupStatus.FOUND_EXACT)
            self.assertEqual(lookup.event_id, item.outbox_id)
            self.assertEqual(relay.pending(), ())
            self.assertEqual(foundation_connection.info.transaction_status, 0)
            self.assertEqual(self.connection.info.transaction_status, 0)
        finally:
            foundation_connection.rollback()
            foundation_connection.execute("SET search_path TO public")
            foundation_connection.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
            foundation_connection.commit()
            foundation_connection.close()

    def test_snapshot_reports_oldest_pending_age_and_relay_batch_carries_it(self):
        pending = self.relay.pending()
        self.assertEqual(len(pending), 1)
        observed_at = datetime.now(timezone.utc) + timedelta(minutes=5)
        snapshot = self.relay.snapshot(observed_at=observed_at)
        self.assertEqual(snapshot.pending_count, 1)
        self.assertIsNotNone(snapshot.oldest_pending_at)
        expected_age = (observed_at - snapshot.oldest_pending_at).total_seconds()
        self.assertAlmostEqual(snapshot.oldest_pending_age_seconds, expected_age, places=5)

        batch = self.relay.relay_batch(limit=10)
        self.assertEqual(batch.delivered_count, 1)
        self.assertIsNone(batch.oldest_pending_age_seconds)
        healthy = self.relay.snapshot(observed_at=observed_at)
        self.assertEqual(healthy.pending_count, 0)
        self.assertIsNone(healthy.oldest_pending_age_seconds)

    def test_snapshot_rejects_naive_observation_time(self):
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            self.relay.snapshot(observed_at=datetime(2026, 12, 14, 12, 0, 0))

    def test_append_then_transport_error_is_confirmed_without_duplicate(self):
        repository = AppendThenRaiseRepository()
        relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(self.connection, repository, ActorResolver())
        item = relay.pending()[0]
        self.assertTrue(relay.relay_one(item.outbox_id))
        self.assertEqual(len(repository.audit_events), 1)
        self.assertEqual(repository.audit_events[0].event_id, item.outbox_id)
        self.assertEqual(relay.pending(), ())
        self.assertFalse(relay.relay_one(item.outbox_id))

    def test_foundation_unavailable_quarantines_source_and_stops_scheduler_retry(self):
        relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(self.connection, FailingRepository(), ActorResolver())
        item = relay.pending()[0]
        from tia.agents.model_usage_audit import ModelUsageAuditRelayError
        with self.assertRaisesRegex(ModelUsageAuditRelayError, "outcome is unknown"):
            relay.relay_one(item.outbox_id)
        self.assertEqual(relay.pending(), ())
        self.assertEqual(relay.snapshot().pending_count, 0)
        self.assertEqual(relay.snapshot().quarantined_count, 1)
        self.assertEqual(relay.quarantined()[0][0], item.outbox_id)
        with self.assertRaisesRegex(ModelUsageAuditRelayError, "is quarantined"):
            relay.relay_one(item.outbox_id)

    def test_quarantine_is_terminal_and_does_not_block_unrelated_pending_rows(self):
        guard = PostgreSQLModelUsageGuard(self.connection)
        guard.reserve(
            policy_id="POLICY-A", group_id="GROUP-A", company_id="COMPANY-A",
            business_id="BUSINESS-A", provider_id="local-runtime", model_id="model-small",
            target_tier="local", task_id="TASK-B", correlation_id="corr-B",
            idempotency_key="attempt-B", reservation_id="reservation-B",
            occurred_at=datetime.now(timezone.utc), actor_role_id="researcher",
            target_id="local-target", contract_version="v1",
        )
        relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(self.connection, FailingRepository(), ActorResolver())
        first = relay.pending()[0]
        relay2 = relay
        from tia.agents.model_usage_audit import ModelUsageAuditRelayError
        with self.assertRaises(ModelUsageAuditRelayError):
            relay2.relay_one(first.outbox_id)
        remaining = relay.pending()
        self.assertEqual(len(remaining), 1)
        self.assertNotEqual(remaining[0].outbox_id, first.outbox_id)
        with self.assertRaises(psycopg.errors.RaiseException):
            with self.connection.cursor() as cur:
                cur.execute(
                    """UPDATE tia_model_usage_audit_outbox
                       SET delivery_state='PENDING',hold_code=NULL,held_at=NULL
                       WHERE outbox_id=%s""",
                    (first.outbox_id,),
                )
        self.connection.rollback()
        self.assertEqual(relay.snapshot().quarantined_count, 1)

    def test_incomplete_exact_lookup_is_quarantined_without_append(self):
        from group_foundation.repository import AuditEventLookupResult, AuditEventLookupStatus
        class IncompleteLookupRepository(InMemoryRegistryRepository):
            def lookup_audit_event(self, expected):
                return AuditEventLookupResult(
                    AuditEventLookupStatus.UNKNOWN_INCOMPLETE, expected.event_id,
                    result_code="LOOKUP_UNAVAILABLE",
                )
        repository = IncompleteLookupRepository()
        relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(self.connection, repository, ActorResolver())
        item = relay.pending()[0]
        from tia.agents.model_usage_audit import ModelUsageAuditRelayError
        with self.assertRaisesRegex(ModelUsageAuditRelayError, "lookup is incomplete"):
            relay.relay_one(item.outbox_id)
        self.assertEqual(repository.audit_events, [])
        self.assertEqual(relay.pending(), ())
        self.assertEqual(relay.quarantined()[0][3], "FOUNDATION_READBACK_INCOMPLETE")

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

    def test_lost_source_ack_recovers_after_relay_reconstruction_with_same_event_id(self):
        foundation_connection = psycopg.connect(DSN)
        recovery_source_connection = None
        recovery_foundation_connection = None
        schema = "foundation_model_usage_restart_" + uuid4().hex
        try:
            foundation_connection.execute(f'CREATE SCHEMA "{schema}"')
            foundation_connection.execute(f'SET search_path TO "{schema}"')
            foundation_connection.commit()
            foundation_store = PostgreSQLFoundationAuditStore(foundation_connection)
            first_relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(
                self.connection, foundation_store, ActorResolver(),
            )
            item = first_relay.pending()[0]
            expected = AuditEvent(
                event_id=item.outbox_id,
                actor_id=first_relay._freeze_actor(item),
                action=first_relay._ACTIONS[item.event_type],
                resource_type="tia_model_usage",
                resource_id=item.reservation_id,
                scope_key=first_relay._scope_key(item),
                outcome=item.lifecycle_status,
                reason=first_relay._reason(item),
                occurred_at=item.event_time.isoformat(),
                correlation_id=item.correlation_id,
            )

            self.connection.execute("""
                CREATE OR REPLACE FUNCTION reject_model_usage_source_ack()
                RETURNS trigger LANGUAGE plpgsql AS 'BEGIN
                    IF NEW.delivery_state=''DELIVERED'' THEN
                        RAISE EXCEPTION ''source ack unavailable'';
                    END IF;
                    RETURN NEW;
                END;'
            """)
            self.connection.execute("""
                CREATE TRIGGER reject_model_usage_ack
                BEFORE UPDATE OF delivery_state ON tia_model_usage_audit_outbox
                FOR EACH ROW EXECUTE FUNCTION reject_model_usage_source_ack()
            """)
            self.connection.commit()

            with self.assertRaises(psycopg.errors.RaiseException):
                first_relay.relay_one(item.outbox_id)
            self.assertEqual(len(first_relay.pending()), 1)
            self.assertEqual(
                foundation_store.lookup_audit_event(expected).status,
                AuditEventLookupStatus.FOUND_EXACT,
            )

            self.connection.execute(
                "DROP TRIGGER reject_model_usage_ack ON tia_model_usage_audit_outbox"
            )
            self.connection.commit()

            # Reconstruct both relay and store on fresh connections, as after a
            # process restart. Recovery must confirm the exact event, not append
            # a second event or replay the model invocation.
            recovery_source_connection = psycopg.connect(DSN)
            recovery_foundation_connection = psycopg.connect(DSN)
            recovery_foundation_connection.execute(f'SET search_path TO "{schema}"')
            recovery_foundation_connection.commit()
            recovery_foundation_store = PostgreSQLFoundationAuditStore(
                recovery_foundation_connection,
            )
            recovery_relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(
                recovery_source_connection, recovery_foundation_store, ActorResolver(),
            )
            self.assertTrue(recovery_relay.relay_one(item.outbox_id))
            self.assertEqual(recovery_relay.pending(), ())
            self.assertEqual(
                recovery_foundation_store.lookup_audit_event(expected).status,
                AuditEventLookupStatus.FOUND_EXACT,
            )
            count = recovery_foundation_connection.execute(
                "SELECT COUNT(*) FROM audit_events WHERE event_id=%s",
                (item.outbox_id,),
            ).fetchone()[0]
            self.assertEqual(count, 1)
        finally:
            self.connection.rollback()
            self.connection.execute(
                "DROP TRIGGER IF EXISTS reject_model_usage_ack ON tia_model_usage_audit_outbox"
            )
            self.connection.execute(
                "DROP FUNCTION IF EXISTS reject_model_usage_source_ack()"
            )
            self.connection.commit()
            for connection in (recovery_source_connection, recovery_foundation_connection):
                if connection is not None:
                    connection.close()
            foundation_connection.rollback()
            foundation_connection.execute("SET search_path TO public")
            foundation_connection.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
            foundation_connection.commit()
            foundation_connection.close()



    def test_real_tcp_loss_after_foundation_commit_ack_quarantines_until_authoritative_reconciliation(self):
        from psycopg.conninfo import conninfo_to_dict, make_conninfo
        from tia.agents.model_usage_audit import ModelUsageAuditRelayError

        item = self.relay.pending()[0]
        actor_id = self.relay._freeze_actor(item)
        expected = AuditEvent(
            event_id=item.outbox_id,
            actor_id=actor_id,
            action=self.relay._ACTIONS[item.event_type],
            resource_type="tia_model_usage",
            resource_id=item.reservation_id,
            scope_key=self.relay._scope_key(item),
            outcome=item.lifecycle_status,
            reason=self.relay._reason(item),
            occurred_at=item.event_time.isoformat(),
            correlation_id=item.correlation_id,
        )

        dsn_fields = conninfo_to_dict(DSN)
        target_host = dsn_fields.get("host") or "localhost"
        if target_host in ("localhost", "127.0.0.1", "::1"):
            target_host = "127.0.0.1"
        self.assertFalse(
            target_host.startswith("/"),
            "transport fault test requires the disposable CI PostgreSQL TCP service",
        )
        target_port = int(dsn_fields.get("port") or 5432)
        proxy = CommitAckDropProxy(target_host, target_port)
        setup_connection = None
        foundation_connection = None
        verify_connection = None
        schema = "foundation_model_usage_tcp_ack_loss_" + uuid4().hex
        try:
            setup_connection = psycopg.connect(DSN)
            setup_connection.execute(f'CREATE SCHEMA "{schema}"')
            setup_connection.commit()

            proxy_dsn = make_conninfo(
                DSN, host="127.0.0.1", port=proxy.local_port, sslmode="disable",
            )
            foundation_connection = psycopg.connect(proxy_dsn)
            foundation_connection.execute(f'SET search_path TO "{schema}"')
            foundation_connection.commit()
            foundation_store = PostgreSQLFoundationAuditStore(foundation_connection)
            # The proxy ignores setup and read-only transaction commits. It
            # only drops the ReadyForQuery response to the COMMIT following
            # INSERT INTO audit_events.
            relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(
                self.connection, foundation_store, ActorResolver(),
            )

            with self.assertRaisesRegex(ModelUsageAuditRelayError, "outcome is unknown"):
                relay.relay_one(item.outbox_id)

            self.assertTrue(proxy.commit_seen.wait(5), "proxy never observed a COMMIT query")
            self.assertTrue(
                proxy.wait_for_drop(5),
                "proxy did not drop the backend ReadyForQuery acknowledgement",
            )
            self.assertTrue(foundation_connection.closed)

            # The client saw a transport error, so the append receipt must not
            # be treated as committed. The relay fails closed and quarantines.
            source_state = self.connection.execute(
                "SELECT delivery_state,hold_code FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
                (item.outbox_id,),
            ).fetchone()
            self.assertEqual(
                source_state, ("QUARANTINED", "FOUNDATION_OUTCOME_UNKNOWN"),
            )

            # A new direct connection to the authoritative primary resolves
            # what actually happened on the server: COMMIT succeeded once,
            # but the original client never received its acknowledgement.
            verify_connection = psycopg.connect(DSN)
            verify_connection.execute(f'SET search_path TO "{schema}"')
            verify_connection.commit()
            verify_store = PostgreSQLFoundationAuditStore(verify_connection)
            lookup = verify_store.lookup_audit_event(expected)
            self.assertEqual(lookup.status, AuditEventLookupStatus.FOUND_EXACT)
            self.assertEqual(
                verify_connection.execute(
                    "SELECT COUNT(*) FROM audit_events WHERE event_id=%s",
                    (item.outbox_id,),
                ).fetchone()[0],
                1,
            )
            self.assertEqual(relay.snapshot().quarantined_count, 1)
            self.assertEqual(relay.pending(), ())
        finally:
            proxy.close()
            if foundation_connection is not None and not foundation_connection.closed:
                foundation_connection.close()
            if verify_connection is not None:
                verify_connection.close()
            if setup_connection is not None and not setup_connection.closed:
                setup_connection.rollback()
                setup_connection.execute("DROP SCHEMA IF EXISTS " + chr(34) + schema + chr(34) + " CASCADE")
                setup_connection.commit()
                setup_connection.close()


    def test_real_tcp_loss_after_source_ack_commit_recovers_as_delivered_without_duplicate(self):
        from psycopg.conninfo import conninfo_to_dict, make_conninfo

        item = self.relay.pending()[0]
        foundation_connection = psycopg.connect(DSN)
        source_connection = None
        verify_source_connection = None
        verify_foundation_connection = None
        setup_connection = None
        schema = "foundation_model_usage_source_ack_tcp_loss_" + uuid4().hex
        dsn_fields = conninfo_to_dict(DSN)
        target_host = dsn_fields.get("host") or "localhost"
        if target_host in ("localhost", "127.0.0.1", "::1"):
            target_host = "127.0.0.1"
        self.assertFalse(
            target_host.startswith("/"),
            "transport fault test requires the disposable CI PostgreSQL TCP service",
        )
        target_port = int(dsn_fields.get("port") or 5432)
        proxy = CommitAckDropProxy(
            target_host, target_port,
            target_statement=b"SET DELIVERY_STATE='DELIVERED'",
        )
        try:
            setup_connection = psycopg.connect(DSN)
            setup_connection.execute(f'CREATE SCHEMA "{schema}"')
            setup_connection.commit()

            foundation_connection.execute(f'SET search_path TO "{schema}"')
            foundation_connection.commit()
            foundation_store = PostgreSQLFoundationAuditStore(foundation_connection)
            proxy_dsn = make_conninfo(
                DSN, host="127.0.0.1", port=proxy.local_port, sslmode="disable",
            )
            source_connection = psycopg.connect(proxy_dsn)
            relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(
                source_connection, foundation_store, ActorResolver(),
            )

            # Foundation append commits normally. The proxy only drops the
            # source transaction's COMMIT response after the DELIVERED update.
            with self.assertRaises(psycopg.OperationalError):
                relay.relay_one(item.outbox_id)
            self.assertTrue(proxy.commit_seen.wait(5), "proxy never observed the source ACK COMMIT")
            self.assertTrue(
                proxy.wait_for_drop(5),
                "proxy did not drop the source ACK ReadyForQuery response",
            )

            verify_source_connection = psycopg.connect(DSN)
            source_state = verify_source_connection.execute(
                "SELECT delivery_state,foundation_event_id,delivered_at "
                "FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
                (item.outbox_id,),
            ).fetchone()
            self.assertEqual(source_state[0:2], ("DELIVERED", item.outbox_id))
            self.assertIsNotNone(source_state[2])

            verify_foundation_connection = psycopg.connect(DSN)
            verify_foundation_connection.execute(f'SET search_path TO "{schema}"')
            verify_foundation_connection.commit()
            verify_store = PostgreSQLFoundationAuditStore(verify_foundation_connection)
            expected = AuditEvent(
                event_id=item.outbox_id,
                actor_id="foundation-actor-a",
                action=self.relay._ACTIONS[item.event_type],
                resource_type="tia_model_usage",
                resource_id=item.reservation_id,
                scope_key=self.relay._scope_key(item),
                outcome=item.lifecycle_status,
                reason=self.relay._reason(item),
                occurred_at=item.event_time.isoformat(),
                correlation_id=item.correlation_id,
            )
            self.assertEqual(
                verify_store.lookup_audit_event(expected).status,
                AuditEventLookupStatus.FOUND_EXACT,
            )
            self.assertEqual(
                verify_foundation_connection.execute(
                    "SELECT COUNT(*) FROM audit_events WHERE event_id=%s",
                    (item.outbox_id,),
                ).fetchone()[0],
                1,
            )

            # A fresh relay observes the committed DELIVERED state and does
            # not append again, even though the original caller lost its ACK.
            recovery_relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(
                verify_source_connection, verify_store, ActorResolver(),
            )
            self.assertFalse(recovery_relay.relay_one(item.outbox_id))
            self.assertEqual(
                verify_foundation_connection.execute(
                    "SELECT COUNT(*) FROM audit_events WHERE event_id=%s",
                    (item.outbox_id,),
                ).fetchone()[0],
                1,
            )
        finally:
            proxy.close()
            if source_connection is not None and not source_connection.closed:
                source_connection.close()
            if verify_source_connection is not None:
                verify_source_connection.close()
            if verify_foundation_connection is not None:
                verify_foundation_connection.close()
            if foundation_connection is not None and not foundation_connection.closed:
                foundation_connection.close()
            if setup_connection is not None and not setup_connection.closed:
                setup_connection.rollback()
                setup_connection.execute("DROP SCHEMA IF EXISTS " + chr(34) + schema + chr(34) + " CASCADE")
                setup_connection.commit()
                setup_connection.close()

    def test_hard_process_exit_after_actor_freeze_recovers_without_resolving_actor_again(self):
        item = self.relay.pending()[0]
        foundation_connection = psycopg.connect(DSN)
        recovery_source_connection = None
        recovery_foundation_connection = None
        schema = "foundation_model_usage_actor_freeze_exit_" + uuid4().hex
        try:
            foundation_connection.execute(f'CREATE SCHEMA "{schema}"')
            foundation_connection.execute(f'SET search_path TO "{schema}"')
            foundation_connection.commit()
            foundation_store = PostgreSQLFoundationAuditStore(foundation_connection)

            child_script = r"""
import os
import psycopg
from group_foundation.postgres_audit_store import PostgreSQLFoundationAuditStore
from tia.agents.postgres_model_usage_audit import LegacyPostgreSQLModelUsageAuditOutboxRelay

class ActorResolver:
    def resolve_actor_id(self, *, actor_role_id, scope):
        if (actor_role_id, scope.business_id) != ("researcher", "BUSINESS-A"):
            raise ValueError("unexpected role or scope")
        return "foundation-actor-a"

    def resolve_actor_id_for_worker(self, *, worker_id, actor_role_id, scope):
        if (worker_id, actor_role_id, scope.business_id) != ("EMP-1", "researcher", "BUSINESS-A"):
            raise ValueError("unexpected worker binding")
        return worker_id

source = psycopg.connect(os.environ["TIA_POSTGRES_DSN"])
foundation = psycopg.connect(os.environ["TIA_POSTGRES_DSN"])
foundation.execute(f'SET search_path TO "{os.environ["TIA_TEST_FOUNDATION_SCHEMA"]}"')
foundation.commit()
store = PostgreSQLFoundationAuditStore(foundation)
relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(source, store, ActorResolver())
freeze_actor = relay._freeze_actor

def freeze_then_terminate(item):
    freeze_actor(item)
    os._exit(74)

relay._freeze_actor = freeze_then_terminate
relay.relay_one(os.environ["TIA_TEST_OUTBOX_ID"])
os._exit(75)
"""
            environment = os.environ.copy()
            environment["TIA_TEST_FOUNDATION_SCHEMA"] = schema
            environment["TIA_TEST_OUTBOX_ID"] = item.outbox_id
            child = subprocess.run(
                [sys.executable, "-c", child_script],
                cwd=Path(__file__).resolve().parents[1],
                env=environment,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(
                child.returncode, 74,
                msg=f"child did not terminate after the committed actor-freeze boundary: {child.stderr}",
            )

            frozen = self.connection.execute(
                "SELECT foundation_actor_id,delivery_state FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
                (item.outbox_id,),
            ).fetchone()
            self.assertEqual(frozen, ("foundation-actor-a", "PENDING"))
            expected = AuditEvent(
                event_id=item.outbox_id,
                actor_id="foundation-actor-a",
                action=self.relay._ACTIONS[item.event_type],
                resource_type="tia_model_usage",
                resource_id=item.reservation_id,
                scope_key=self.relay._scope_key(item),
                outcome=item.lifecycle_status,
                reason=self.relay._reason(item),
                occurred_at=item.event_time.isoformat(),
                correlation_id=item.correlation_id,
            )
            absent = foundation_store.lookup_audit_event(expected)
            self.assertEqual(absent.status, AuditEventLookupStatus.NOT_FOUND_COMPLETE)

            class MustNotResolveActor:
                def resolve_actor_id(self, *, actor_role_id, scope):
                    raise AssertionError("recovery must use the committed frozen actor")

                def resolve_actor_id_for_worker(self, *, worker_id, actor_role_id, scope):
                    raise AssertionError("recovery must use the committed frozen worker actor")

            recovery_source_connection = psycopg.connect(DSN)
            recovery_foundation_connection = psycopg.connect(DSN)
            recovery_foundation_connection.execute(f'SET search_path TO "{schema}"')
            recovery_foundation_connection.commit()
            recovery_store = PostgreSQLFoundationAuditStore(recovery_foundation_connection)
            recovery_relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(
                recovery_source_connection, recovery_store, MustNotResolveActor(),
            )
            self.assertTrue(recovery_relay.relay_one(item.outbox_id))
            self.assertEqual(recovery_relay.pending(), ())
            self.assertEqual(
                recovery_store.lookup_audit_event(expected).status,
                AuditEventLookupStatus.FOUND_EXACT,
            )
            self.assertEqual(
                recovery_foundation_connection.execute(
                    "SELECT COUNT(*) FROM audit_events WHERE event_id=%s",
                    (item.outbox_id,),
                ).fetchone()[0],
                1,
            )
            self.assertEqual(
                recovery_source_connection.execute(
                    "SELECT delivery_state,foundation_event_id FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
                    (item.outbox_id,),
                ).fetchone(),
                ("DELIVERED", item.outbox_id),
            )
        finally:
            self.connection.rollback()
            for connection in (recovery_source_connection, recovery_foundation_connection):
                if connection is not None:
                    connection.close()
            foundation_connection.rollback()
            foundation_connection.execute("SET search_path TO public")
            foundation_connection.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
            foundation_connection.commit()
            foundation_connection.close()

    def test_hard_process_exit_after_foundation_commit_recovers_before_source_ack(self):
        item = self.relay.pending()[0]
        actor_id = self.relay._freeze_actor(item)
        expected = AuditEvent(
            event_id=item.outbox_id,
            actor_id=actor_id,
            action=self.relay._ACTIONS[item.event_type],
            resource_type="tia_model_usage",
            resource_id=item.reservation_id,
            scope_key=self.relay._scope_key(item),
            outcome=item.lifecycle_status,
            reason=self.relay._reason(item),
            occurred_at=item.event_time.isoformat(),
            correlation_id=item.correlation_id,
        )

        foundation_connection = psycopg.connect(DSN)
        recovery_source_connection = None
        recovery_foundation_connection = None
        schema = "foundation_model_usage_process_exit_" + uuid4().hex
        try:
            foundation_connection.execute(f'CREATE SCHEMA "{schema}"')
            foundation_connection.execute(f'SET search_path TO "{schema}"')
            foundation_connection.commit()
            foundation_store = PostgreSQLFoundationAuditStore(foundation_connection)

            child_script = r"""
import os
import psycopg
from group_foundation.postgres_audit_store import PostgreSQLFoundationAuditStore
from group_foundation.repository import AuditAppendStatus
from tia.agents.postgres_model_usage_audit import LegacyPostgreSQLModelUsageAuditOutboxRelay

class ActorResolver:
    def resolve_actor_id(self, *, actor_role_id, scope):
        if (actor_role_id, scope.business_id) != ("researcher", "BUSINESS-A"):
            raise ValueError("unexpected role or scope")
        return "foundation-actor-a"

    def resolve_actor_id_for_worker(self, *, worker_id, actor_role_id, scope):
        if (worker_id, actor_role_id, scope.business_id) != ("EMP-1", "researcher", "BUSINESS-A"):
            raise ValueError("unexpected worker binding")
        return worker_id

source = psycopg.connect(os.environ["TIA_POSTGRES_DSN"])
foundation = psycopg.connect(os.environ["TIA_POSTGRES_DSN"])
foundation.execute(f'SET search_path TO "{os.environ["TIA_TEST_FOUNDATION_SCHEMA"]}"')
foundation.commit()
store = PostgreSQLFoundationAuditStore(foundation)
relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(source, store, ActorResolver())
append_once = store.append_audit_once

def commit_then_terminate(event):
    receipt = append_once(event)
    if receipt.status is AuditAppendStatus.COMMITTED:
        os._exit(73)
    return receipt

store.append_audit_once = commit_then_terminate
relay.relay_one(os.environ["TIA_TEST_OUTBOX_ID"])
os._exit(74)
"""
            environment = os.environ.copy()
            environment["TIA_TEST_FOUNDATION_SCHEMA"] = schema
            environment["TIA_TEST_OUTBOX_ID"] = item.outbox_id
            child = subprocess.run(
                [sys.executable, "-c", child_script],
                cwd=Path(__file__).resolve().parents[1],
                env=environment,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(
                child.returncode, 73,
                msg=f"child did not terminate at the post-Foundation-commit boundary: {child.stderr}",
            )

            # The child process is gone. Foundation has the immutable event,
            # while the independent source outbox remains PENDING.
            exact = foundation_store.lookup_audit_event(expected)
            self.assertEqual(exact.status, AuditEventLookupStatus.FOUND_EXACT)
            self.assertEqual(exact.event_id, item.outbox_id)
            self.assertEqual(len(self.relay.pending()), 1)

            # Reconstruct both participants over fresh connections. Recovery
            # must confirm the exact event and ACK the source without appending
            # a duplicate or replaying the model invocation.
            recovery_source_connection = psycopg.connect(DSN)
            recovery_foundation_connection = psycopg.connect(DSN)
            recovery_foundation_connection.execute(f'SET search_path TO "{schema}"')
            recovery_foundation_connection.commit()
            recovery_store = PostgreSQLFoundationAuditStore(recovery_foundation_connection)
            recovery_relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(
                recovery_source_connection, recovery_store, ActorResolver(),
            )
            self.assertTrue(recovery_relay.relay_one(item.outbox_id))
            self.assertEqual(recovery_relay.pending(), ())
            recovered = recovery_store.lookup_audit_event(expected)
            self.assertEqual(recovered.status, AuditEventLookupStatus.FOUND_EXACT)
            self.assertEqual(
                recovery_foundation_connection.execute(
                    "SELECT COUNT(*) FROM audit_events WHERE event_id=%s",
                    (item.outbox_id,),
                ).fetchone()[0],
                1,
            )
            source_state = recovery_source_connection.execute(
                "SELECT delivery_state,foundation_event_id FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
                (item.outbox_id,),
            ).fetchone()
            self.assertEqual(source_state, ("DELIVERED", item.outbox_id))
        finally:
            for connection in (recovery_source_connection, recovery_foundation_connection):
                if connection is not None:
                    connection.close()
            foundation_connection.rollback()
            foundation_connection.execute("SET search_path TO public")
            foundation_connection.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
            foundation_connection.commit()
            foundation_connection.close()

    def test_conflicting_or_ambiguous_foundation_event_is_never_acknowledged(self):
        item = self.relay.pending()[0]
        from group_foundation.repository import AuditEvent, AuditEventLookupResult, AuditEventLookupStatus
        class ConflictingRepository(InMemoryRegistryRepository):
            def lookup_audit_event(self, expected):
                conflict = AuditEvent(
                    event_id=expected.event_id, actor_id="wrong-actor",
                    action=expected.action, resource_type=expected.resource_type,
                    resource_id=expected.resource_id, scope_key=expected.scope_key,
                    outcome=expected.outcome, reason=expected.reason,
                    occurred_at=expected.occurred_at, correlation_id=expected.correlation_id,
                )
                return AuditEventLookupResult(
                    AuditEventLookupStatus.FOUND_CONFLICT, expected.event_id,
                    event=conflict, result_code="EVENT_ID_CONTENT_CONFLICT",
                )
        relay = LegacyLegacyPostgreSQLModelUsageAuditOutboxRelay(
            self.connection, ConflictingRepository(), ActorResolver(),
        )
        from tia.agents.model_usage_audit import ModelUsageAuditRelayError
        with self.assertRaises(ModelUsageAuditRelayError):
            relay.relay_one(item.outbox_id)
        self.assertEqual(len(relay.pending()), 0)
        self.assertEqual(relay.snapshot().quarantined_count, 1)
        self.assertEqual(relay.quarantined()[0][3], "FOUNDATION_EVENT_CONFLICT")

    def test_source_outbox_lifecycle_preimage_is_immutable(self):
        item = self.relay.pending()[0]
        with self.assertRaises(psycopg.errors.RaiseException):
            with self.connection.cursor() as cur:
                cur.execute(
                    "UPDATE tia_model_usage_audit_outbox SET lifecycle_status=%s WHERE outbox_id=%s",
                    ("COUNTED", item.outbox_id),
                )
        self.connection.rollback()
        current = self.relay.pending()[0]
        self.assertEqual(current.lifecycle_status, "RESERVED")
        self.assertEqual(tuple(self.repository.audit_events), ())

    def test_source_outbox_event_type_is_immutable(self):
        item = self.relay.pending()[0]
        with self.assertRaises(psycopg.errors.RaiseException):
            with self.connection.cursor() as cur:
                cur.execute(
                    "UPDATE tia_model_usage_audit_outbox SET event_type=%s WHERE outbox_id=%s",
                    ("unreviewed_event", item.outbox_id),
                )
        self.connection.rollback()
        current = self.relay.pending()[0]
        self.assertEqual(current.event_type, "reservation_created")
        self.assertEqual(tuple(self.repository.audit_events), ())

    def test_frozen_foundation_actor_cannot_be_replaced(self):
        item = self.relay.pending()[0]
        self.relay._freeze_actor(item)
        with self.assertRaises(psycopg.errors.RaiseException):
            with self.connection.cursor() as cur:
                cur.execute(
                    """UPDATE tia_model_usage_audit_outbox
                       SET foundation_actor_id='different-actor' WHERE outbox_id=%s""",
                    (item.outbox_id,),
                )
        self.connection.rollback()
        current = self.relay.pending()[0]
        self.assertEqual(current.foundation_actor_id, "foundation-actor-a")

    def test_source_outbox_history_cannot_be_deleted(self):
        item = self.relay.pending()[0]
        with self.assertRaises(psycopg.errors.RaiseException):
            with self.connection.cursor() as cur:
                cur.execute(
                    "DELETE FROM tia_model_usage_audit_outbox WHERE outbox_id=%s",
                    (item.outbox_id,),
                )
        self.connection.rollback()
        self.assertEqual(len(self.relay.pending()), 1)

    def test_reason_is_versioned_canonical_json_and_excludes_unapproved_payload(self):
        item = self.relay.pending()[0]
        reason = self.relay._reason(item)
        decoded = json.loads(reason)

        self.assertEqual(reason, json.dumps(
            decoded, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        ))
        self.assertEqual(decoded["schema"], "tia.model_usage.audit.v1")
        self.assertEqual(decoded["provider_id"], item.provider_id)
        self.assertEqual(decoded["model_id"], item.model_id)
        self.assertEqual(decoded["reservation_id"], item.reservation_id)
        self.assertEqual(decoded["idempotency_key"], item.idempotency_key)
        self.assertEqual(decoded["lifecycle_status"], item.lifecycle_status)
        self.assertNotIn("prompt", reason.lower())
        self.assertNotIn("output", reason.lower())
        self.assertNotIn("token", reason.lower())
        self.assertNotIn("cost", reason.lower())
        self.assertNotIn("details_json", decoded)
        self.assertNotIn("failure_code", decoded)

    def test_reason_includes_only_bounded_failure_code_when_present(self):
        from dataclasses import replace

        item = replace(self.relay.pending()[0], failure_code="PROVIDER_TIMEOUT")
        decoded = json.loads(self.relay._reason(item))
        self.assertEqual(decoded["failure_code"], "PROVIDER_TIMEOUT")
        self.assertEqual(
            set(decoded),
            {
                "schema", "provider_id", "model_id", "target_id", "contract_version",
                "task_id", "reservation_id", "idempotency_key", "actor_role_id",
                "worker_id", "task_attempt_id", "lifecycle_status", "failure_code",
            },
        )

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
        reason = json.loads(event.reason)
        self.assertEqual(reason["schema"], "tia.model_usage.audit.v1")
        self.assertEqual(reason["worker_id"], "EMP-1")
        self.assertEqual(reason["task_attempt_id"], "claim-1")


if __name__ == "__main__":
    unittest.main()
