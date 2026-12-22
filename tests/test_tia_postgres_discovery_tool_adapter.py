"""PostgreSQL integration tests for the governed Discovery Candidate destination adapter."""
import asyncio
import hashlib
import json
import os
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from group_foundation.models import Scope
from group_foundation.postgres_audit_store import PostgreSQLFoundationAuditStore
from group_foundation.audit_contract import (
    AppendDisposition, ExactEventDisposition, ExactEventLookupResult,
    FoundationAuditAppendReceipt,
)
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentActorProvenance, AgentExecutionContext
from tia.agents.invocation_ledger import ToolReconciliationRequired
from tia.agents.postgres_invocation_ledger import PostgreSQLTIAToolInvocationLedger
from tia.agents.postgres_tool_broker import build_postgres_tia_tool_broker
from tia.agents.postgres_task_store import PostgreSQLAgentTaskStore
from tia.agents.tool_broker import ToolBroker, ToolRegistry, ToolSpec, ToolEffect, ToolCallResult
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from tia.companies.models import CounterpartyRole
from tia.discovery import (
    DISCOVERY_POSTGRES_MIGRATIONS,
    PostgreSQLDiscoveryCandidateToolAdapter,
    PostgreSQLDiscoveryRepository,
)
from tia.discovery.tool_adapter import (
    DISCOVERY_CANDIDATE_INPUT_CONTRACT,
    DISCOVERY_CANDIDATE_OUTPUT_CONTRACT,
    DISCOVERY_CANDIDATE_TOOL_ID,
    discovery_candidate_tool_spec,
)
from tia.requests import (
    PostgreSQLTradeRequestRepository, TradeRequestLifecycle, TradeRequestStatus,
)
from tests.test_tia_trade_requests import sample_request


DSN = os.environ.get("TIA_POSTGRES_DSN")


class _CommitAcknowledgementLossConnection:
    """Test proxy that raises after one underlying transaction commits."""

    def __init__(self, connection):
        self._connection = connection
        self.lose_next_commit = False
        self.commit_count = 0
        self.lose_on_commit_number = None

    @property
    def info(self):
        return self._connection.info

    def cursor(self, *args, **kwargs):
        return self._connection.cursor(*args, **kwargs)

    @contextmanager
    def transaction(self):
        with self._connection.transaction():
            yield
        self.commit_count += 1
        if self.lose_next_commit or self.commit_count == self.lose_on_commit_number:
            self.lose_next_commit = False
            self.lose_on_commit_number = None
            raise OSError("simulated lost commit acknowledgement")




class _PostgreSQLTestAuthorizer:
    async def authorize_tool(self, context, capability):
        if capability not in context.authorized_capabilities:
            raise PermissionError("capability denied")


class _PostgreSQLTestAudit:
    def __init__(self):
        self.events = []

    async def record_attempt(self, **event):
        self.events.append(event)

@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLDiscoveryCandidateToolAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = "tia_discovery_destination_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{cls.schema}"')
        cls.connection = psycopg.connect(DSN)
        cls.connection.execute(f'SET search_path TO "{cls.schema}"')
        cls.connection.commit()
        for migration_path in (
            "db/migrations/tia/0001_create_trade_requests.sql",
            "db/migrations/tia/0012_create_tia_tool_invocations.sql",
            "db/migrations/tia/0013_create_tia_agent_tasks.sql",
            "db/migrations/tia/0020_create_tia_tool_audit_outbox.sql",
        ):
            cls.connection.execute(Path(migration_path).read_text())
        cls.connection.commit()
        PostgresSchemaMigrationRunner(cls.connection).apply(
            "tia.discovery", DISCOVERY_POSTGRES_MIGRATIONS,
        )
        cls.connection.commit()

    @classmethod
    def tearDownClass(cls):
        cls.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{cls.schema}" CASCADE')

    def setUp(self):
        self.connection.execute("""
            TRUNCATE tia_discovery_candidates,tia_tool_invocations,tia_tool_audit_outbox,
                     tia_agent_task_attempt_events,tia_agent_tasks,tia_trade_requests CASCADE
        """)
        self.connection.commit()
        self.now = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)
        self.store = PostgreSQLAgentTaskStore(self.connection, clock=lambda: self.now)
        self.ledger = PostgreSQLTIAToolInvocationLedger(self.connection)
        self.requests = PostgreSQLTradeRequestRepository(self.connection)
        self.candidates = PostgreSQLDiscoveryRepository(self.connection)
        self.adapter = PostgreSQLDiscoveryCandidateToolAdapter(
            self.connection, task_store=self.store, invocation_ledger=self.ledger,
            request_repository=self.requests, candidate_repository=self.candidates,
        )

    def _make_request(self, request_id="REQ-PG-DISCOVERY", *, in_discovery=True):
        request = sample_request(
            request_id=request_id,
            scope=Scope("GRP-001", company_id="COMP-001", business_id="BUS-TIA"),
        )
        self.requests.create(request)
        ready = TradeRequestLifecycle.transition(
            request, target=TradeRequestStatus.READY_FOR_DISCOVERY,
            actor_id="EMP-OWNER", occurred_at="2026-12-14T10:01:00Z",
        )
        self.requests.save(ready, expected_version=1)
        if in_discovery:
            discovering = TradeRequestLifecycle.transition(
                ready, target=TradeRequestStatus.IN_DISCOVERY,
                actor_id="EMP-OWNER", occurred_at="2026-12-14T10:02:00Z",
            )
            request = self.requests.save(discovering, expected_version=2)
        else:
            request = ready
        self.connection.commit()
        return request

    def _make_task(self, request, task_id="PG-DISCOVERY-TASK"):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=("tia.agent.discovery",),
            max_same_worker_retries=1, max_failovers=0,
            retry_backoff_seconds=(0,), effect_class=AgentEffectClass.IDEMPOTENT_WRITE,
        )
        task = AgentTaskEnvelope(
            task_id=task_id, role_id="tia.agent.discovery", scope=request.scope,
            correlation_id=f"corr-{task_id}", request_id=request.request_id,
            input_contract="DiscoveryProfile", input_payload={},
            expected_output_contract="SourcedCandidateSet", idempotency_key=f"task-{task_id}",
            created_at=self.now - timedelta(seconds=1),
            deadline_at=self.now + timedelta(minutes=5),
            requested_capabilities=("candidate.create",), execution_policy=policy,
        )
        self.store.enqueue(task, now=self.now)
        self.connection.execute(
            """UPDATE tia_agent_tasks SET state='IN_PROGRESS',attempts=1,claim_token=%s,
               lease_expires_at=%s,fencing_generation=1,selected_worker_id=%s,
               last_attempt_id=%s WHERE task_id=%s""",
            ("claim-token", self.now + timedelta(minutes=2), "EMP-PRIMARY",
             f"attempt-{task_id}", task_id),
        )
        self.connection.commit()
        return task, "EMP-PRIMARY", f"attempt-{task_id}", 1

    def _payload(self, request, *, legal_name="Pacific Marine Oils S.A.", country="Peru"):
        return {
            "request_id": request.request_id, "legal_name": legal_name, "country": country,
            "roles": [CounterpartyRole.SUPPLIER.value, CounterpartyRole.MANUFACTURER.value],
            "source_url": "https://example.org/profile", "source_name": "Public company profile",
            "discovered_at": "2026-12-14T10:05:00Z", "website_url": "https://example.org",
        }

    @staticmethod
    def _tool_ref():
        return (
            f"{DISCOVERY_CANDIDATE_TOOL_ID}|{DISCOVERY_CANDIDATE_INPUT_CONTRACT}|"
            f"{DISCOVERY_CANDIDATE_OUTPUT_CONTRACT}"
        )

    def _claim(self, task, worker_id, attempt_id, generation, payload, key, *, scope=None, ledger=None, store=None):
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        (ledger or self.ledger).claim_fenced(
            task_id=task.task_id, scope=scope or task.scope, tool_ref=self._tool_ref(),
            idempotency_key=key, payload_digest=digest, allow_completed_replay=False,
            lease_validator=store or self.store, fencing_generation=generation,
            worker_id=worker_id, attempt_id=attempt_id,
        )

    async def _invoke(self, task, worker_id, attempt_id, generation, payload, key, *, scope=None, adapter=None):
        return await (adapter or self.adapter).invoke_fenced(
            payload, scope=scope or task.scope, correlation_id=task.correlation_id,
            idempotency_key=key, actor_id=task.role_id, task_id=task.task_id,
            worker_id=worker_id, attempt_id=attempt_id, fencing_generation=generation,
        )

    def test_fenced_invocation_creates_candidate_inside_exact_business_scope(self):
        request = self._make_request()
        task, worker, attempt, generation = self._make_task(request)
        self.assertTrue(self.store.is_attempt_current(
            task.task_id, worker, attempt, generation, now=self.now,
        ))
        self.assertEqual(self.connection.info.transaction_status.name, "IDLE")
        payload = self._payload(request)
        self._claim(task, worker, attempt, generation, payload, "candidate-pg-1")
        result = __import__("asyncio").run(
            self._invoke(task, worker, attempt, generation, payload, "candidate-pg-1")
        )
        self.assertTrue(result.payload["created"])
        self.assertFalse(result.payload["duplicate"])
        rows = self.candidates.list_for_request(request.request_id, business_id=request.scope.business_id)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].scope, request.scope)
        self.assertEqual(rows[0].legal_name, "Pacific Marine Oils S.A.")

    def test_natural_key_duplicate_is_suppressed_for_distinct_invocation(self):
        request = self._make_request()
        task, worker, attempt, generation = self._make_task(request)
        first = self._payload(request)
        self._claim(task, worker, attempt, generation, first, "candidate-pg-2a")
        first_result = __import__("asyncio").run(
            self._invoke(task, worker, attempt, generation, first, "candidate-pg-2a")
        )
        second = self._payload(request, legal_name="  PACIFIC   MARINE OILS S.A. ")
        self._claim(task, worker, attempt, generation, second, "candidate-pg-2b")
        second_result = __import__("asyncio").run(
            self._invoke(task, worker, attempt, generation, second, "candidate-pg-2b")
        )
        self.assertTrue(first_result.payload["created"])
        self.assertFalse(second_result.payload["created"])
        self.assertTrue(second_result.payload["duplicate"])
        self.assertEqual(len(self.candidates.list_for_request(
            request.request_id, business_id=request.scope.business_id,
        )), 1)

    def test_stale_attempt_is_rejected_after_task_generation_changes(self):
        request = self._make_request()
        task, worker, attempt, generation = self._make_task(request)
        payload = self._payload(request)
        self._claim(task, worker, attempt, generation, payload, "candidate-pg-stale")
        self.connection.execute(
            "UPDATE tia_agent_tasks SET fencing_generation=2 WHERE task_id=%s", (task.task_id,),
        )
        self.connection.commit()
        from tia.agents.tool_broker import ToolLeaseFenceRejected
        with self.assertRaises(ToolLeaseFenceRejected):
            __import__("asyncio").run(
                self._invoke(task, worker, attempt, generation, payload, "candidate-pg-stale")
            )
        self.assertEqual(self.candidates.list_for_request(
            request.request_id, business_id=request.scope.business_id,
        ), ())

    def test_wrong_scope_and_non_discovery_request_are_rejected(self):
        request = self._make_request()
        task, worker, attempt, generation = self._make_task(request)
        payload = self._payload(request)
        wrong_scope = Scope("GRP-OTHER", company_id=request.scope.company_id,
                            business_id=request.scope.business_id)
        self._claim(task, worker, attempt, generation, payload, "candidate-pg-wrong-scope", scope=wrong_scope)
        from tia.agents.tool_broker import ToolLeaseFenceRejected
        with self.assertRaises(ToolLeaseFenceRejected):
            __import__("asyncio").run(
                self._invoke(task, worker, attempt, generation, payload,
                             "candidate-pg-wrong-scope", scope=wrong_scope)
            )

        pending_request = self._make_request("REQ-PG-READY", in_discovery=False)
        pending_task, worker2, attempt2, generation2 = self._make_task(
            pending_request, task_id="PG-DISCOVERY-TASK-READY",
        )
        pending_payload = self._payload(pending_request)
        self._claim(pending_task, worker2, attempt2, generation2, pending_payload, "candidate-pg-not-ready")
        with self.assertRaises(ToolLeaseFenceRejected):
            __import__("asyncio").run(
                self._invoke(pending_task, worker2, attempt2, generation2,
                             pending_payload, "candidate-pg-not-ready")
            )

    def test_mixed_connection_repositories_are_rejected(self):
        other = psycopg.connect(DSN)
        try:
            other.execute(f'SET search_path TO "{self.schema}"')
            other.commit()
            with self.assertRaisesRegex(ValueError, "exact connection"):
                PostgreSQLDiscoveryCandidateToolAdapter(
                    self.connection, task_store=self.store, invocation_ledger=self.ledger,
                    request_repository=PostgreSQLTradeRequestRepository(other),
                    candidate_repository=self.candidates,
                )
        finally:
            other.close()

    def test_lost_commit_acknowledgement_leaves_candidate_and_non_replayable_invocation(self):
        request = self._make_request()
        task, worker, attempt, generation = self._make_task(request)
        proxy = _CommitAcknowledgementLossConnection(self.connection)
        store = PostgreSQLAgentTaskStore(proxy, clock=lambda: self.now)
        ledger = PostgreSQLTIAToolInvocationLedger(proxy)
        request_repo = PostgreSQLTradeRequestRepository(proxy)
        candidate_repo = PostgreSQLDiscoveryRepository(proxy)
        adapter = PostgreSQLDiscoveryCandidateToolAdapter(
            proxy, task_store=store, invocation_ledger=ledger,
            request_repository=request_repo, candidate_repository=candidate_repo,
        )
        payload = self._payload(request)
        self._claim(task, worker, attempt, generation, payload, "candidate-pg-ack-loss", ledger=ledger, store=store)
        proxy.lose_next_commit = True
        with self.assertRaisesRegex(OSError, "lost commit acknowledgement"):
            __import__("asyncio").run(
                self._invoke(task, worker, attempt, generation, payload,
                             "candidate-pg-ack-loss", adapter=adapter)
            )
        self.assertEqual(len(self.candidates.list_for_request(
            request.request_id, business_id=request.scope.business_id,
        )), 1)
        with self.assertRaises(ToolReconciliationRequired):
            ledger.claim(
                task_id=task.task_id, scope=task.scope, tool_ref=self._tool_ref(),
                idempotency_key="candidate-pg-ack-loss",
                payload_digest=hashlib.sha256(json.dumps(
                    payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                    allow_nan=False,
                ).encode("utf-8")).hexdigest(),
                allow_completed_replay=False,
            )


    def _broker_context(self, task, worker, attempt, generation, store):
        role = TIA_ROLE_CATALOG.get_role("tia.agent.discovery")
        return AgentExecutionContext(
            task=task, role=role,
            authorized_capabilities=frozenset({"candidate.create"}),
            fencing_generation=generation, lease_validator=store,
            worker_id=worker, attempt_id=attempt, worker_identity_verified=True,
            actor_provenance=AgentActorProvenance(
                principal_id=f"principal:{worker}", principal_type="virtual_agent",
                employee_id=worker, worker_id=worker, role_id=task.role_id,
                scope=task.scope, authenticated_at=self.now,
            ),
        )

    def _broker(self, adapter, ledger, audit=None):
        spec = discovery_candidate_tool_spec()
        audit = audit or _PostgreSQLTestAudit()
        broker = ToolBroker(
            ToolRegistry((spec,)), {DISCOVERY_CANDIDATE_TOOL_ID: adapter},
            capability_authorizer=_PostgreSQLTestAuthorizer(),
            audit_sink=audit, invocation_ledger=ledger,
        )
        return broker, audit, spec

    def _typed_broker(self, adapter, foundation_port, spec=None):
        spec = spec or discovery_candidate_tool_spec()
        components = build_postgres_tia_tool_broker(
            self.connection,
            ToolRegistry((spec,)),
            {spec.tool_id: adapter},
            capability_authorizer=_PostgreSQLTestAuthorizer(),
            audit_sink=_PostgreSQLTestAudit(),
            foundation_append_port=foundation_port,
        )
        return components, spec

    def test_typed_tool_broker_requires_witness_for_internal_write_before_adapter(self):
        request = self._make_request()
        task, worker, attempt, generation = self._make_task(request)
        context = self._broker_context(task, worker, attempt, generation, self.store)

        class FoundationPort:
            def __init__(self):
                self.events = {}
                self.append_order = []

            def read_exact(self, expected):
                existing = self.events.get(expected.identity)
                if existing is None:
                    return ExactEventLookupResult(
                        expected.identity, ExactEventDisposition.NOT_FOUND_COMPLETE,
                    )
                if existing.canonical_immutable_content() == expected.canonical_immutable_content():
                    return ExactEventLookupResult(
                        expected.identity, ExactEventDisposition.FOUND_MATCH, existing,
                    )
                return ExactEventLookupResult(
                    expected.identity, ExactEventDisposition.FOUND_CONFLICT, existing,
                )

            def append(self, envelope, *, transaction_ref=None):
                self.append_order.append(envelope.outcome)
                self.events[envelope.identity] = envelope
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.COMMITTED,
                )

        foundation = FoundationPort()
        components, spec = self._typed_broker(self.adapter, foundation)
        with self.assertRaisesRegex(Exception, "not durably COMMITTED"):
            asyncio.run(components.broker.invoke(
                context, spec.tool_id, self._payload(request),
                idempotency_key="candidate-pg-typed-audit",
            ))
        self.assertEqual(foundation.append_order, ["started"])
        self.assertEqual(
            [item.outcome for item in foundation.events.values()],
            ["started"],
        )
        self.assertEqual(
            next(iter(foundation.events.values())).policy_class_ref,
            "D05-W1-FND061-001/WITNESS_REQUIRED/INTERNAL_WRITE",
        )
        self.assertEqual(self.candidates.list_for_request(
            request.request_id, business_id=request.scope.business_id,
        ), ())
        tool_ref = f"{spec.tool_id}|{spec.input_contract}|{spec.output_contract}"
        status = self.connection.execute(
            """SELECT status FROM tia_tool_invocations
               WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s""",
            (task.task_id, tool_ref, "candidate-pg-typed-audit"),
        ).fetchone()[0]
        self.assertEqual(status, "started")
        rows = self.connection.execute(
            """SELECT delivery_state,attempt_count FROM tia_tool_audit_outbox
               ORDER BY created_at,outbox_id"""
        ).fetchall()
        self.assertEqual(rows, [("PENDING", 1)])

    def test_typed_tool_broker_full_journey_uses_real_postgres_foundation_store(self):
        request = self._make_request()
        task, worker, attempt, generation = self._make_task(request)
        context = self._broker_context(task, worker, attempt, generation, self.store)
        foundation_schema = "tia_foundation_e2e_" + uuid4().hex
        foundation_connection = psycopg.connect(DSN)
        try:
            foundation_connection.execute(f'CREATE SCHEMA "{foundation_schema}"')
            foundation_connection.commit()
            foundation_connection.execute(f'SET search_path TO "{foundation_schema}"')
            foundation_connection.commit()
            foundation = PostgreSQLFoundationAuditStore(foundation_connection)
            spec = ToolSpec(
                "tool.read.foundation", "candidate.create", "ReadRequest", "ReadResult",
                effect=ToolEffect.READ_ONLY,
            )

            class ReadOnlyAdapter:
                async def invoke(self, payload, **kwargs):
                    return ToolCallResult(
                        tool_id=spec.tool_id, output_contract=spec.output_contract,
                        payload={"read": True}, evidence_ids=(), warnings=(),
                    )

            components, spec = self._typed_broker(ReadOnlyAdapter(), foundation, spec)
            result = asyncio.run(components.broker.invoke(
                context, spec.tool_id, {"request_id": request.request_id},
                idempotency_key="candidate-pg-real-foundation",
            ))
            self.assertTrue(result.payload["read"])
            tool_ref = f"{spec.tool_id}|{spec.input_contract}|{spec.output_contract}"
            status = self.connection.execute(
                """SELECT status FROM tia_tool_invocations
                   WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s""",
                (task.task_id, tool_ref, "candidate-pg-real-foundation"),
            ).fetchone()[0]
            self.assertEqual(status, "completed")
            rows = self.connection.execute(
                """SELECT delivery_state,attempt_count FROM tia_tool_audit_outbox
                   ORDER BY created_at,outbox_id"""
            ).fetchall()
            self.assertEqual(rows, [("DELIVERED", 1), ("DELIVERED", 1)])
            intents = self.connection.execute(
                """SELECT immutable_content FROM tia_tool_audit_outbox
                   ORDER BY created_at,outbox_id"""
            ).fetchall()
            from group_foundation.audit_contract import FoundationAuditEnvelopeV1
            import json
            events = []
            for (raw,) in intents:
                payload = json.loads(bytes(raw).decode("utf-8"))
                payload["provenance_refs"] = tuple(payload["provenance_refs"])
                events.append(FoundationAuditEnvelopeV1(**payload))
            for event in events:
                self.assertEqual(
                    event.policy_class_ref,
                    "D05-W1-FND061-001/FOUNDATION_ONLY/READ_ONLY",
                )
                self.assertEqual(event.actor_kind, "worker")
                self.assertEqual(
                    foundation.read_exact(event).disposition,
                    ExactEventDisposition.FOUND_MATCH,
                )
        finally:
            foundation_connection.rollback()
            foundation_connection.execute(
                f'DROP SCHEMA IF EXISTS "{foundation_schema}" CASCADE'
            )
            foundation_connection.commit()
            foundation_connection.close()

    def test_typed_tool_broker_never_enters_adapter_when_foundation_readback_is_unknown(self):
        request = self._make_request()
        task, worker, attempt, generation = self._make_task(request)
        context = self._broker_context(task, worker, attempt, generation, self.store)

        class UnknownFoundationPort:
            def __init__(self):
                self.append_calls = 0

            def read_exact(self, expected):
                return ExactEventLookupResult(
                    expected.identity, ExactEventDisposition.UNKNOWN,
                )

            def append(self, envelope, *, transaction_ref=None):
                self.append_calls += 1
                return FoundationAuditAppendReceipt.for_envelope(
                    envelope, AppendDisposition.COMMITTED,
                )

        foundation = UnknownFoundationPort()
        components, spec = self._typed_broker(self.adapter, foundation)
        with self.assertRaisesRegex(Exception, "not durably COMMITTED"):
            asyncio.run(components.broker.invoke(
                context, spec.tool_id, self._payload(request),
                idempotency_key="candidate-pg-typed-audit-unknown",
            ))
        self.assertEqual(foundation.append_calls, 0)
        self.assertEqual(self.candidates.list_for_request(
            request.request_id, business_id=request.scope.business_id,
        ), ())
        tool_ref = f"{spec.tool_id}|{spec.input_contract}|{spec.output_contract}"
        status = self.connection.execute(
            """SELECT status FROM tia_tool_invocations
               WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s""",
            (task.task_id, tool_ref, "candidate-pg-typed-audit-unknown"),
        ).fetchone()[0]
        self.assertEqual(status, "started")
        self.assertEqual(
            self.connection.execute(
                "SELECT delivery_state FROM tia_tool_audit_outbox"
            ).fetchone()[0],
            "PENDING",
        )

    def test_tool_broker_completes_postgres_candidate_invocation(self):
        request = self._make_request()
        task, worker, attempt, generation = self._make_task(request)
        payload = self._payload(request)
        context = self._broker_context(task, worker, attempt, generation, self.store)
        broker, audit, spec = self._broker(self.adapter, self.ledger)
        result = asyncio.run(broker.invoke(
            context, spec.tool_id, payload, idempotency_key="candidate-pg-broker-success",
        ))
        self.assertTrue(result.payload["created"])
        tool_ref = f"{spec.tool_id}|{spec.input_contract}|{spec.output_contract}"
        status = self.connection.execute(
            """SELECT status FROM tia_tool_invocations
               WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s""",
            (task.task_id, tool_ref, "candidate-pg-broker-success"),
        ).fetchone()[0]
        self.assertEqual(status, "completed")
        self.assertEqual([event["outcome"] for event in audit.events], ["started", "completed"])

    def test_tool_broker_marks_unknown_after_committed_destination_loses_ack(self):
        request = self._make_request()
        task, worker, attempt, generation = self._make_task(request)
        proxy = _CommitAcknowledgementLossConnection(self.connection)
        store = PostgreSQLAgentTaskStore(proxy, clock=lambda: self.now)
        ledger = PostgreSQLTIAToolInvocationLedger(proxy)
        request_repo = PostgreSQLTradeRequestRepository(proxy)
        candidate_repo = PostgreSQLDiscoveryRepository(proxy)
        adapter = PostgreSQLDiscoveryCandidateToolAdapter(
            proxy, task_store=store, invocation_ledger=ledger,
            request_repository=request_repo, candidate_repository=candidate_repo,
        )
        context = self._broker_context(task, worker, attempt, generation, store)
        broker, audit, spec = self._broker(adapter, ledger)
        self.assertEqual(proxy.info.transaction_status.name, "IDLE")
        broker._assert_current_lease(context)
        self.assertEqual(proxy.info.transaction_status.name, "IDLE")
        proxy.lose_on_commit_number = proxy.commit_count + 4
        with self.assertRaisesRegex(OSError, "lost commit acknowledgement"):
            asyncio.run(broker.invoke(
                context, spec.tool_id, self._payload(request),
                idempotency_key="candidate-pg-broker-ack-loss",
            ))

        rows = self.candidates.list_for_request(
            request.request_id, business_id=request.scope.business_id,
        )
        self.assertEqual(len(rows), 1)
        tool_ref = f"{spec.tool_id}|{spec.input_contract}|{spec.output_contract}"
        status = self.connection.execute(
            """SELECT status FROM tia_tool_invocations
               WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s""",
            (task.task_id, tool_ref, "candidate-pg-broker-ack-loss"),
        ).fetchone()[0]
        self.assertEqual(status, "outcome_unknown")
        self.assertIn("outcome_unknown", [event["outcome"] for event in audit.events])
        self.connection.commit()
        with self.assertRaises(ToolReconciliationRequired):
            asyncio.run(broker.invoke(
                context, spec.tool_id, self._payload(request),
                idempotency_key="candidate-pg-broker-ack-loss",
            ))
        self.assertEqual(len(self.candidates.list_for_request(
            request.request_id, business_id=request.scope.business_id,
        )), 1)



if __name__ == "__main__":
    unittest.main()
