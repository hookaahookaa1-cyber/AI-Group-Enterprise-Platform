"""Tests for the local, destination-fenced discovery candidate adapter."""

import asyncio
from dataclasses import replace
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from group_foundation.models import Scope
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.invocation_ledger import SQLiteTIAToolInvocationLedger, ToolReconciliationRequired
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from tia.agents.task_store import SQLiteAgentTaskStore
from tia.agents.execution import AgentExecutionContext
from tia.agents.tool_broker import ToolBroker, ToolRegistry, ToolLeaseFenceRejected, ToolAccessDenied
from tia.companies.models import CounterpartyRole
from tia.discovery import CandidateSeed, DiscoveryCandidate, SQLiteDiscoveryRepository
from tia.discovery.tool_adapter import (
    DISCOVERY_CANDIDATE_TOOL_ID,
    DISCOVERY_CANDIDATE_INPUT_CONTRACT,
    DISCOVERY_CANDIDATE_OUTPUT_CONTRACT,
    SQLiteDiscoveryCandidateToolAdapter,
    discovery_candidate_tool_spec,
)
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest, TradeRequestStatus
from tia.requests.lifecycle import TradeRequestLifecycle
from tia.requests.sqlite_repository import SQLiteTradeRequestRepository, TradeRequestNotFound


class _Authorizer:
    async def authorize_tool(self, context, capability):
        if capability not in context.authorized_capabilities:
            raise PermissionError("capability denied")


class _Audit:
    async def record_attempt(self, **event):
        return None


class SQLiteDiscoveryCandidateToolAdapterTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.task_store = SQLiteAgentTaskStore(self.connection)
        self.ledger = SQLiteTIAToolInvocationLedger(self.connection)
        self.requests = SQLiteTradeRequestRepository(self.connection)
        self.candidates = SQLiteDiscoveryRepository(self.connection)
        self.request = self._make_request()
        self.lease, self.context = self._make_context()
        self.adapter = SQLiteDiscoveryCandidateToolAdapter(
            self.connection,
            task_store=self.task_store,
            invocation_ledger=self.ledger,
            request_repository=self.requests,
            candidate_repository=self.candidates,
        )
        self.spec = discovery_candidate_tool_spec()
        self.broker = ToolBroker(
            ToolRegistry((self.spec,)),
            {DISCOVERY_CANDIDATE_TOOL_ID: self.adapter},
            capability_authorizer=_Authorizer(),
            audit_sink=_Audit(),
            invocation_ledger=self.ledger,
        )

    def tearDown(self):
        self.connection.close()

    def _make_request(self):
        scope = Scope("GRP-TIA", company_id="COMP-TIA", business_id="BUS-TIA")
        request = TradeRequest(
            request_id="REQ-LOCAL-CANDIDATE",
            scope=scope,
            title="Find fish oil suppliers",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements(
                product_name="Crude Fish Oil",
                grade_or_intended_use="Food-grade raw material",
                epa_dha_min_pct=Decimal("25"),
            ),
            target_countries=("Peru",),
            annual_quantity_tonnes=Decimal("30000"),
            created_by="EMP-OWNER",
            created_at="2026-12-01T10:00:00Z",
        )
        self.requests.create(request)
        ready = TradeRequestLifecycle.transition(
            request, target=TradeRequestStatus.READY_FOR_DISCOVERY,
            actor_id="EMP-OWNER", occurred_at="2026-12-01T10:01:00Z",
        )
        self.requests.save(ready, expected_version=1)
        discovering = TradeRequestLifecycle.transition(
            ready, target=TradeRequestStatus.IN_DISCOVERY,
            actor_id="EMP-OWNER", occurred_at="2026-12-01T10:02:00Z",
        )
        return self.requests.save(discovering, expected_version=2)

    def _make_context(self, effect_class=AgentEffectClass.IDEMPOTENT_WRITE, *, task_id="TASK-LOCAL-CANDIDATE", request_id=None):
        now = datetime.now(timezone.utc)
        role = TIA_ROLE_CATALOG.get_role("tia.agent.discovery")
        policy = AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(),
            allowed_role_ids=(role.role_id,),
            max_same_worker_retries=1,
            max_failovers=0,
            retry_backoff_seconds=(0,),
            effect_class=effect_class,
        )
        task = AgentTaskEnvelope(
            task_id=task_id,
            role_id=role.role_id,
            scope=self.request.scope,
            correlation_id=f"corr-{task_id.lower()}",
            request_id=request_id or self.request.request_id,
            input_contract="DiscoveryProfile",
            input_payload={},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key=f"task-{task_id.lower()}",
            created_at=now - timedelta(seconds=1),
            deadline_at=now + timedelta(minutes=5),
            requested_capabilities=("candidate.create",),
            execution_policy=policy,
        )
        self.task_store.enqueue(task, now=now)
        leases = self.task_store.claim(now=now, worker_id="EMP-PRIMARY")
        self.assertEqual(len(leases), 1)
        lease = leases[0]
        context = AgentExecutionContext(
            task=lease.task,
            role=role,
            authorized_capabilities=frozenset({"candidate.create"}),
            fencing_generation=lease.fencing_generation,
            lease_validator=self.task_store,
            worker_id=lease.worker_id,
            attempt_id=lease.attempt_id,
            worker_identity_verified=True,
        )
        return lease, context

    def _payload(self, *, name="Pacific Marine Oils S.A.", country="Peru"):
        return {
            "request_id": self.request.request_id,
            "legal_name": name,
            "country": country,
            "roles": [CounterpartyRole.SUPPLIER.value, CounterpartyRole.MANUFACTURER.value],
            "source_url": "https://example.org/profile",
            "source_name": "Public company profile",
            "discovered_at": "2026-12-01T10:05:00Z",
            "website_url": "https://example.org",
        }

    def test_broker_creates_candidate_inside_exact_business_scope(self):
        result = asyncio.run(self.broker.invoke(
            self.context, self.spec.tool_id, self._payload(),
            idempotency_key="candidate-create-1",
        ))
        self.assertEqual(result.output_contract, DISCOVERY_CANDIDATE_OUTPUT_CONTRACT)
        self.assertEqual(
            set(result.payload),
            {"request_id", "candidate_id", "created", "duplicate"},
        )
        self.assertEqual(result.payload["request_id"], self.request.request_id)
        self.assertIsInstance(result.payload["candidate_id"], str)
        self.assertIs(result.payload["created"], True)
        self.assertIs(result.payload["duplicate"], False)
        self.assertEqual(result.warnings, ())
        rows = self.candidates.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].scope, self.request.scope)
        self.assertEqual(rows[0].legal_name, "Pacific Marine Oils S.A.")

    def test_natural_key_duplicate_is_suppressed_for_a_distinct_invocation(self):
        first = asyncio.run(self.broker.invoke(
            self.context, self.spec.tool_id, self._payload(),
            idempotency_key="candidate-create-2a",
        ))
        second = asyncio.run(self.broker.invoke(
            self.context, self.spec.tool_id, self._payload(name="  PACIFIC   MARINE OILS S.A. "),
            idempotency_key="candidate-create-2b",
        ))
        self.assertTrue(first.payload["created"])
        self.assertFalse(second.payload["created"])
        self.assertTrue(second.payload["duplicate"])
        self.assertEqual(len(self.candidates.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        )), 1)

    def test_destination_accepts_only_approved_alternate_selected_for_exact_attempt(self):
        from tia.agents.task_store import _encode_task
        alternate_policy = replace(
            self.context.task.execution_policy,
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            max_failovers=1,
        )
        alternate_task = replace(
            self.context.task, execution_policy=alternate_policy,
        )
        alternate_attempt = "attempt-approved-alternate"
        self.connection.execute(
            """
            UPDATE tia_agent_tasks
               SET task_json=?, selected_worker_id=?, last_attempt_id=?
             WHERE task_id=?
            """,
            (_encode_task(alternate_task), "EMP-ALTERNATE", alternate_attempt,
             alternate_task.task_id),
        )
        self.connection.commit()
        context = replace(
            self.context, task=alternate_task,
            worker_id="EMP-ALTERNATE", attempt_id=alternate_attempt,
        )
        result = asyncio.run(self.broker.invoke(
            context, self.spec.tool_id, self._payload(),
            idempotency_key="candidate-approved-alternate",
        ))
        self.assertTrue(result.payload["created"])
        self.assertEqual(len(self.candidates.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        )), 1)

    def test_country_case_and_spacing_variants_are_duplicate_candidates(self):
        first = asyncio.run(self.broker.invoke(
            self.context, self.spec.tool_id, self._payload(country="Peru"),
            idempotency_key="candidate-country-normalization-first",
        ))
        second = asyncio.run(self.broker.invoke(
            self.context, self.spec.tool_id, self._payload(country=" PERU "),
            idempotency_key="candidate-country-normalization-second",
        ))
        self.assertTrue(first.payload["created"])
        self.assertTrue(second.payload["duplicate"])
        self.assertEqual(len(self.candidates.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        )), 1)

    def test_duplicate_result_preserves_the_same_output_contract_shape(self):
        asyncio.run(self.broker.invoke(
            self.context, self.spec.tool_id, self._payload(),
            idempotency_key="candidate-output-contract-first",
        ))
        result = asyncio.run(self.broker.invoke(
            self.context, self.spec.tool_id, self._payload(name="PACIFIC MARINE OILS S.A."),
            idempotency_key="candidate-output-contract-duplicate",
        ))
        self.assertEqual(result.output_contract, DISCOVERY_CANDIDATE_OUTPUT_CONTRACT)
        self.assertEqual(
            set(result.payload),
            {"request_id", "candidate_id", "created", "duplicate"},
        )
        self.assertEqual(result.payload["request_id"], self.request.request_id)
        self.assertIsNone(result.payload["candidate_id"])
        self.assertIs(result.payload["created"], False)
        self.assertIs(result.payload["duplicate"], True)
        self.assertEqual(len(result.warnings), 1)

    def test_stale_generation_is_rejected_at_destination_transaction(self):
        payload = self._payload()
        import hashlib
        import json
        digest = hashlib.sha256(json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        ).encode("utf-8")).hexdigest()
        tool_ref = (
            f"{DISCOVERY_CANDIDATE_TOOL_ID}|{DISCOVERY_CANDIDATE_INPUT_CONTRACT}|"
            f"{DISCOVERY_CANDIDATE_OUTPUT_CONTRACT}"
        )
        self.ledger.claim(
            task_id=self.context.task.task_id,
            scope=self.context.task.scope,
            tool_ref=tool_ref,
            idempotency_key="candidate-stale-destination",
            payload_digest=digest,
            allow_completed_replay=False,
        )
        self.connection.execute(
            "UPDATE tia_agent_tasks SET fencing_generation=fencing_generation+1 WHERE task_id=?",
            (self.context.task.task_id,),
        )
        self.connection.commit()
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(self.adapter.invoke_fenced(
                payload,
                scope=self.context.task.scope,
                correlation_id=self.context.task.correlation_id,
                idempotency_key="candidate-stale-destination",
                actor_id=self.context.role.role_id,
                task_id=self.context.task.task_id,
                worker_id=self.context.worker_id,
                attempt_id=self.context.attempt_id,
                fencing_generation=self.context.fencing_generation,
            ))
        self.assertEqual(self.candidates.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        ), ())


    def test_destination_rejects_wrong_attempt_even_with_current_generation(self):
        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(self.adapter.invoke_fenced(
                self._payload(),
                scope=self.context.task.scope,
                correlation_id=self.context.task.correlation_id,
                idempotency_key="candidate-wrong-attempt-destination",
                actor_id=self.context.role.role_id,
                task_id=self.context.task.task_id,
                worker_id=self.context.worker_id,
                attempt_id="different-attempt-id",
                fencing_generation=self.context.fencing_generation,
            ))
        self.assertEqual(self.candidates.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        ), ())

    def test_read_only_task_policy_cannot_create_discovery_candidate(self):
        read_only_policy = replace(
            self.context.task.execution_policy,
            effect_class=AgentEffectClass.READ_ONLY,
        )
        read_only_task = replace(
            self.context.task, execution_policy=read_only_policy,
        )
        read_only_context = replace(self.context, task=read_only_task)
        with self.assertRaises(ToolAccessDenied):
            asyncio.run(self.broker.invoke(
                read_only_context, self.spec.tool_id, self._payload(),
                idempotency_key="candidate-read-only-denied",
            ))
        self.assertEqual(self.candidates.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        ), ())

    def test_crash_after_destination_commit_remains_ambiguous_after_reopen(self):
        payload = self._payload()
        import hashlib
        import json
        digest = hashlib.sha256(json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        ).encode("utf-8")).hexdigest()
        tool_ref = (
            f"{DISCOVERY_CANDIDATE_TOOL_ID}|{DISCOVERY_CANDIDATE_INPUT_CONTRACT}|"
            f"{DISCOVERY_CANDIDATE_OUTPUT_CONTRACT}"
        )
        key = "candidate-crash-after-commit"
        self.ledger.claim(
            task_id=self.context.task.task_id,
            scope=self.context.task.scope,
            tool_ref=tool_ref,
            idempotency_key=key,
            payload_digest=digest,
            allow_completed_replay=False,
        )
        # Simulate process death after destination commit but before ledger completion.
        result = asyncio.run(self.adapter.invoke_fenced(
            payload,
            scope=self.context.task.scope,
            correlation_id=self.context.task.correlation_id,
            idempotency_key=key,
            actor_id=self.context.role.role_id,
            task_id=self.context.task.task_id,
            worker_id=self.context.worker_id,
            attempt_id=self.context.attempt_id,
            fencing_generation=self.context.fencing_generation,
        ))
        self.assertTrue(result.payload["created"])

        with tempfile.TemporaryDirectory() as directory:
            path = directory + "/tia-crash-recovery.sqlite"
            persisted = sqlite3.connect(path)
            self.connection.backup(persisted)
            persisted.close()

            reopened = sqlite3.connect(path)
            try:
                reopened.row_factory = sqlite3.Row
                recovered_ledger = SQLiteTIAToolInvocationLedger(reopened)
                recovered_candidates = SQLiteDiscoveryRepository(reopened)
                rows = recovered_candidates.list_for_request(
                    self.request.request_id, business_id="BUS-TIA",
                )
                self.assertEqual(len(rows), 1)
                with self.assertRaises(ToolReconciliationRequired):
                    recovered_ledger.claim(
                        task_id=self.context.task.task_id,
                        scope=self.context.task.scope,
                        tool_ref=tool_ref,
                        idempotency_key=key,
                        payload_digest=digest,
                        allow_completed_replay=False,
                    )
            finally:
                reopened.close()


    def test_file_backed_two_connection_race_persists_one_natural_key_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            path = directory + "/tia-candidate-race.sqlite"
            initializer = sqlite3.connect(path)
            try:
                SQLiteDiscoveryRepository(initializer)
            finally:
                initializer.close()

            first_candidate = DiscoveryCandidate.from_seed(
                candidate_id="candidate-race-a",
                request=self.request,
                seed=CandidateSeed(
                    legal_name="Pacific Marine Oils S.A.",
                    country="Peru",
                    roles=(CounterpartyRole.SUPPLIER,),
                    source_url="https://example.org/a",
                    source_name="Public company profile",
                    discovered_at="2026-12-01T10:05:00Z",
                ),
            )
            second_candidate = DiscoveryCandidate.from_seed(
                candidate_id="candidate-race-b",
                request=self.request,
                seed=CandidateSeed(
                    legal_name="  PACIFIC   MARINE OILS S.A. ",
                    country="Peru",
                    roles=(CounterpartyRole.SUPPLIER,),
                    source_url="https://example.org/b",
                    source_name="Public company profile",
                    discovered_at="2026-12-01T10:06:00Z",
                ),
            )
            barrier = Barrier(2)

            def insert(candidate):
                # Each worker creates and owns its independent connection.
                connection = sqlite3.connect(path, timeout=10)
                try:
                    repository = SQLiteDiscoveryRepository(connection)
                    barrier.wait(timeout=5)
                    created = repository.add(candidate)
                    connection.commit()
                    return created
                finally:
                    connection.close()

            with ThreadPoolExecutor(max_workers=2) as executor:
                first = executor.submit(insert, first_candidate)
                second = executor.submit(insert, second_candidate)
                outcomes = (first.result(timeout=10), second.result(timeout=10))

            verification = sqlite3.connect(path)
            try:
                stored = SQLiteDiscoveryRepository(verification).list_for_request(
                    self.request.request_id, business_id="BUS-TIA",
                )
                self.assertEqual(sum(outcomes), 1)
                self.assertEqual(len(stored), 1)
                self.assertEqual(stored[0].normalized_name, first_candidate.normalized_name)
            finally:
                verification.close()



    def test_request_id_existing_only_under_another_business_is_not_retrieved(self):
        foreign_request = TradeRequest(
            request_id="REQ-FOREIGN-BUSINESS",
            scope=Scope("GRP-TIA", company_id="COMP-OTHER", business_id="BUS-OTHER"),
            title="Foreign business request",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements(
                product_name="Crude Fish Oil",
                grade_or_intended_use="Food-grade raw material",
            ),
            target_countries=("Peru",),
            created_by="EMP-OTHER",
            created_at="2026-12-01T10:00:00Z",
        )
        self.requests.create(foreign_request)
        _, foreign_context = self._make_context(
            task_id="TASK-CROSS-BUSINESS",
            request_id=foreign_request.request_id,
        )
        payload = self._payload()
        payload["request_id"] = foreign_request.request_id
        import hashlib
        import json
        digest = hashlib.sha256(json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        ).encode("utf-8")).hexdigest()
        tool_ref = (
            f"{DISCOVERY_CANDIDATE_TOOL_ID}|{DISCOVERY_CANDIDATE_INPUT_CONTRACT}|"
            f"{DISCOVERY_CANDIDATE_OUTPUT_CONTRACT}"
        )
        key = "candidate-cross-business-request"
        self.ledger.claim(
            task_id=foreign_context.task.task_id,
            scope=foreign_context.task.scope,
            tool_ref=tool_ref,
            idempotency_key=key,
            payload_digest=digest,
            allow_completed_replay=False,
        )
        with self.assertRaises(TradeRequestNotFound):
            asyncio.run(self.adapter.invoke_fenced(
                payload,
                scope=foreign_context.task.scope,
                correlation_id=foreign_context.task.correlation_id,
                idempotency_key=key,
                actor_id=foreign_context.role.role_id,
                task_id=foreign_context.task.task_id,
                worker_id=foreign_context.worker_id,
                attempt_id=foreign_context.attempt_id,
                fencing_generation=foreign_context.fencing_generation,
            ))
        self.assertEqual(self.candidates.list_for_request(
            foreign_request.request_id, business_id="BUS-TIA",
        ), ())
        self.assertEqual(self.candidates.list_for_request(
            foreign_request.request_id, business_id="BUS-OTHER",
        ), ())

    def test_malformed_candidate_payload_types_are_rejected_before_transaction(self):
        invalid_values = {
            "request_id": 17,
            "legal_name": None,
            "country": 7,
            "source_url": "https://",
            "source_name": [],
            "discovered_at": "2026-12-01T10:05:00",
            "website_url": 42,
            "roles": ["not-a-counterparty-role"],
        }
        for field, value in invalid_values.items():
            with self.subTest(field=field):
                payload = self._payload()
                payload[field] = value
                with self.assertRaises(ValueError):
                    asyncio.run(self.adapter.invoke_fenced(
                        payload,
                        scope=self.context.task.scope,
                        correlation_id=self.context.task.correlation_id,
                        idempotency_key=f"candidate-invalid-{field}",
                        actor_id=self.context.role.role_id,
                        task_id=self.context.task.task_id,
                        worker_id=self.context.worker_id,
                        attempt_id=self.context.attempt_id,
                        fencing_generation=self.context.fencing_generation,
                    ))
        invalid_url = self._payload()
        invalid_url["website_url"] = "https://user:secret@example.org/profile"
        with self.assertRaisesRegex(ValueError, "embedded credentials"):
            asyncio.run(self.adapter.invoke_fenced(
                invalid_url,
                scope=self.context.task.scope,
                correlation_id=self.context.task.correlation_id,
                idempotency_key="candidate-url-with-credentials",
                actor_id=self.context.role.role_id,
                task_id=self.context.task.task_id,
                worker_id=self.context.worker_id,
                attempt_id=self.context.attempt_id,
                fencing_generation=self.context.fencing_generation,
            ))
        self.assertEqual(self.candidates.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        ), ())

    def test_non_string_role_entries_and_wrong_business_scope_fail_closed(self):
        payload = self._payload()
        payload["roles"] = [1]
        with self.assertRaisesRegex(ValueError, "role strings"):
            asyncio.run(self.adapter.invoke_fenced(
                payload,
                scope=self.context.task.scope,
                correlation_id=self.context.task.correlation_id,
                idempotency_key="candidate-invalid-role-type",
                actor_id=self.context.role.role_id,
                task_id=self.context.task.task_id,
                worker_id=self.context.worker_id,
                attempt_id=self.context.attempt_id,
                fencing_generation=self.context.fencing_generation,
            ))

        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(self.adapter.invoke_fenced(
                self._payload(),
                scope=self.context.task.scope,
                correlation_id=self.context.task.correlation_id,
                idempotency_key="candidate-wrong-actor-role",
                actor_id="tia.agent.outreach",
                task_id=self.context.task.task_id,
                worker_id=self.context.worker_id,
                attempt_id=self.context.attempt_id,
                fencing_generation=self.context.fencing_generation,
            ))

        with self.assertRaises(ToolLeaseFenceRejected):
            asyncio.run(self.adapter.invoke_fenced(
                self._payload(),
                scope=Scope("GRP-TIA", company_id="COMP-TIA", business_id="BUS-OTHER"),
                correlation_id=self.context.task.correlation_id,
                idempotency_key="candidate-wrong-business-scope",
                actor_id=self.context.role.role_id,
                task_id=self.context.task.task_id,
                worker_id=self.context.worker_id,
                attempt_id=self.context.attempt_id,
                fencing_generation=self.context.fencing_generation,
            ))
        self.assertEqual(self.candidates.list_for_request(
            self.request.request_id, business_id="BUS-TIA",
        ), ())

    def test_all_repositories_must_share_the_exact_connection(self):
        other = sqlite3.connect(":memory:")
        try:
            with self.assertRaisesRegex(ValueError, "exact SQLite connection"):
                SQLiteDiscoveryCandidateToolAdapter(
                    self.connection,
                    task_store=self.task_store,
                    invocation_ledger=self.ledger,
                    request_repository=self.requests,
                    candidate_repository=SQLiteDiscoveryRepository(other),
                )
        finally:
            other.close()


if __name__ == "__main__":
    unittest.main()
