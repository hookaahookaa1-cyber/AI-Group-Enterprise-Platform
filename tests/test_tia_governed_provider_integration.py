from tia.website_intelligence.postgres_retrieval_limiter import InMemoryRetrievalReservationLimiter
"""Integration tests proving registered TIA providers execute only via ToolBroker."""
import asyncio
from dataclasses import replace
import sqlite3
import unittest
import threading
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentExecutionContext
from tia.agents.invocation_ledger import (
    SQLiteTIAToolInvocationLedger, ToolReconciliationRequired,
)
from tia.agents.sqlite_reconciliation import SQLiteTIAReconciliationStore
from tia.agents.tool_broker import ToolAccessDenied, ToolBroker, ToolRegistry
from tia.discovery.ingestion import DiscoveryIngestionService
from tia.discovery.sqlite_repository import SQLiteDiscoveryRepository
from tia.provider_registry import (
    ProviderContract, ProviderKind, ProviderRegistration, TIAProviderRegistry,
)
from tia.provider_tool_adapters import build_provider_tool_bindings
from group_operating_systems.research.retrieval_policy import RetrievalAuthorizationDisposition
from tia.website_intelligence.inspection import WebsiteInspectionError, WebsiteInspectionService
from tia.website_intelligence.pinned_http import PinnedWebsiteHTTPFetcher
from tia.website_intelligence.models import WebsiteInspectionContent
from tia.evidence.sqlite_repository import SQLiteTIAEvidenceRepository
from tests.test_tia_discovery import ready_request, seed
from tests.test_tia_website_intelligence import authorized_retrieval, counterparty, inspection_result
from ai_group_platform.provider_execution import GovernedProviderExecutor, ProviderOperationFailed, ProviderUsageReceipt
from ai_group_platform.usage import SQLiteProviderUsageGuard, ProviderUsagePolicy
from tia.provider_tool_adapters import ProviderAdapterResponse, ProviderUsageBinding


class FakeAuthorizer:
    def __init__(self, accepted=True):
        self.accepted = accepted
        self.calls = []

    async def authorize_tool(self, context, capability):
        self.calls.append((context.task.task_id, capability))
        if not self.accepted:
            raise PermissionError("Foundation grant revoked")


class FakeAudit:
    def __init__(self):
        self.events = []

    async def record_attempt(self, **event):
        self.events.append(event)


class FailUsageReservedAudit(FakeAudit):
    async def record_attempt(self, **event):
        if event.get("outcome") == "usage_reserved":
            raise RuntimeError("Foundation usage reservation audit unavailable")
        await super().record_attempt(**event)


class FakeDiscoveryProvider:
    def __init__(self, *, fail=False):
        self.calls = []
        self.fail = fail

    def discover(self, request, *, idempotency_key):
        self.calls.append(request)
        if self.fail:
            raise TimeoutError("provider timed out after request")
        return ProviderAdapterResponse(
            result=(seed(),),
            usage_receipt=ProviderUsageReceipt(
                provider_id=self.provider_id, service_id="company-search",
                attempt_id=idempotency_key,
                provider_request_id=f"search-{len(self.calls)}", units=1,
                actual_cost=0, currency="USD", provider_receipt_ref=f"receipt-{len(self.calls)}",
            ),
        )


class FakeOverrunDiscoveryProvider(FakeDiscoveryProvider):
    def discover(self, request, *, idempotency_key):
        self.calls.append(request)
        return ProviderAdapterResponse(
            result=(seed(),),
            usage_receipt=ProviderUsageReceipt(
                provider_id=self.provider_id, service_id="company-search",
                attempt_id=idempotency_key,
                provider_request_id=f"search-{len(self.calls)}", units=2,
                actual_cost=0, currency="USD", provider_receipt_ref=f"receipt-{len(self.calls)}",
            ),
        )


class FakeWebsiteProvider:
    def __init__(self):
        self.calls = []
    def inspect_document(self, document, *, idempotency_key):
        self.calls.append(document)
        original = inspection_result()
        return ProviderAdapterResponse(
            result=WebsiteInspectionContent(
                page_title=original.page_title,
                inspected_at=original.inspected_at,
                facts=original.facts,
            ),
            usage_receipt=ProviderUsageReceipt(
                provider_id=self.provider_id, service_id="website-inspection",
                attempt_id=idempotency_key,
                provider_request_id=f"browser-{len(self.calls)}", units=1,
                actual_cost=0, currency="USD", provider_receipt_ref=f"receipt-{len(self.calls)}",
            ),
        )


def context(role_id, scope, request_id, capability, input_payload=None):
    now = datetime.now(timezone.utc)
    role = TIA_ROLE_CATALOG.get_role(role_id)
    task = AgentTaskEnvelope(
        task_id=f"TASK-{role_id}", role_id=role_id, scope=scope,
        correlation_id="corr-governed-provider", request_id=request_id,
        input_contract=role.input_contracts[0],
        input_payload=(input_payload if input_payload is not None else (
            {"public_search_terms": "fish oil supplier", "public_target_countries": ["Peru", "Morocco"]}
            if role_id == "tia.agent.discovery" else {}
        )),
        expected_output_contract=role.output_contracts[0],
        idempotency_key=f"idem-{role_id}", created_at=now - timedelta(seconds=1),
        deadline_at=now + timedelta(minutes=2), requested_capabilities=(capability,),
        constraints=("provider.data_classification:public", "provider.external_transfer:approved"),
    )
    return AgentExecutionContext(task, role, frozenset({capability}))


def broker_for(registry, *, accepted=True, website_fetcher=None, usage_audit_sink=None):
    audit = FakeAudit()
    shared_connection = sqlite3.connect(":memory:")
    guard = SQLiteProviderUsageGuard(shared_connection)
    bindings = {}
    now = datetime.now(timezone.utc)
    for registration in registry.list_registrations():
        service_id = (
            "company-search" if registration.contract.kind == ProviderKind.DISCOVERY
            else "website-inspection"
        )
        policy_id = f"POLICY-{registration.provider_id}"
        guard.add_policy(ProviderUsagePolicy(
            policy_id=policy_id, business_id="BUS-TIA",
            provider_id=registration.provider_id, service_id=service_id,
            window_start=now - timedelta(minutes=5), window_end=now + timedelta(minutes=5),
            unit_limit=20, spend_limit=0, currency="USD",
        ))
        bindings[registration.provider_id] = ProviderUsageBinding(
            policy_id=policy_id, service_id=service_id, reserved_units=1,
            reserved_cost=0, currency="USD",
        )
    invocation_ledger = SQLiteTIAToolInvocationLedger(shared_connection)
    reconciliation_store = SQLiteTIAReconciliationStore(
        shared_connection, invocation_ledger=invocation_ledger, usage_guard=guard,
    )
    specs, adapters = build_provider_tool_bindings(
        registry, usage_executor=GovernedProviderExecutor(guard),
        usage_bindings=bindings, usage_audit_sink=(usage_audit_sink or audit),
        reconciliation_case_store=reconciliation_store,
        website_fetcher=website_fetcher or PinnedWebsiteHTTPFetcher(
            automated_retrieval_enabled=True, activated_source_ids={"SRC-TEST"},
            retrieval_limiter=InMemoryRetrievalReservationLimiter(),
            retrieval_limiter=InMemoryRetrievalReservationLimiter(),
        ),
    )
    broker = ToolBroker(
        ToolRegistry(specs), adapters,
        capability_authorizer=FakeAuthorizer(accepted),
        audit_sink=audit,
        invocation_ledger=invocation_ledger,
    )
    return broker, audit, reconciliation_store


def register(registry, kind, provider_id, adapter, capability):
    adapter.provider_id = provider_id
    adapter.contract_version = "1.0"
    registry.register(ProviderRegistration(
        provider_id=provider_id,
        contract=ProviderContract(
            kind=kind, contract_version="1.0",
            capabilities=frozenset({capability}),
            accepted_data_classifications=frozenset({"public"}),
        ),
        adapter=adapter, enabled=True, ready=True, health="healthy",
        conformance_passed=True,
    ))


class GovernedProviderIntegrationTests(unittest.TestCase):
    def test_discovery_provider_runs_through_broker_and_replay_does_not_repeat_search(self):
        request = replace(ready_request(), scope=Scope("GRP-001", "COMP-TIA", "BUS-TIA"))
        provider = FakeDiscoveryProvider()
        registry = TIAProviderRegistry()
        register(registry, ProviderKind.DISCOVERY, "fake-search", provider, "company_search")
        broker, audit, reconciliation_store = broker_for(registry)
        self.addCleanup(reconciliation_store.connection.close)
        connection = sqlite3.connect(":memory:")
        service = DiscoveryIngestionService(SQLiteDiscoveryRepository(connection))
        ctx = context("tia.agent.discovery", request.scope, request.request_id, "approved_source.search")

        first = asyncio.run(service.run_with_provider(
            request, registry, provider_id="fake-search", contract_version="1.0",
            broker=broker, context=ctx,
        ))
        second = asyncio.run(service.run_with_provider(
            request, registry, provider_id="fake-search", contract_version="1.0",
            broker=broker, context=ctx,
        ))
        self.assertEqual((first.accepted_count, second.duplicate_count), (1, 1))
        self.assertEqual(len(provider.calls), 1)
        self.assertEqual(
            [event["outcome"] for event in audit.events if event["outcome"] in {"started", "completed", "idempotent_replay"}],
            ["started", "completed", "idempotent_replay"],
        )
        self.assertEqual(
            [event["outcome"] for event in audit.events if event["outcome"].startswith("usage_")],
            ["usage_reserved"],
        )
        usage_outbox = reconciliation_store.connection.execute(
            "SELECT outcome,reservation_id FROM provider_usage_audit_outbox ORDER BY outcome"
        ).fetchall()
        self.assertEqual([row["outcome"] for row in usage_outbox], ["reservation_recorded", "usage_settled"])
        connection.close()

    def test_foundation_denial_prevents_discovery_provider_call(self):
        request = replace(ready_request(), scope=Scope("GRP-001", "COMP-TIA", "BUS-TIA"))
        provider = FakeDiscoveryProvider()
        registry = TIAProviderRegistry()
        register(registry, ProviderKind.DISCOVERY, "fake-search", provider, "company_search")
        broker, _, store = broker_for(registry, accepted=False)
        self.addCleanup(store.connection.close)
        service = DiscoveryIngestionService(SQLiteDiscoveryRepository(sqlite3.connect(":memory:")))
        ctx = context("tia.agent.discovery", request.scope, request.request_id, "approved_source.search")
        with self.assertRaises(ToolAccessDenied):
            asyncio.run(service.run_with_provider(
                request, registry, provider_id="fake-search", contract_version="1.0",
                broker=broker, context=ctx,
            ))
        self.assertEqual(provider.calls, [])

    def test_scope_mismatch_prevents_discovery_provider_call(self):
        request = replace(ready_request(), scope=Scope("GRP-001", "COMP-TIA", "BUS-TIA"))
        provider = FakeDiscoveryProvider()
        registry = TIAProviderRegistry()
        register(registry, ProviderKind.DISCOVERY, "fake-search", provider, "company_search")
        broker, _, store = broker_for(registry)
        self.addCleanup(store.connection.close)
        service = DiscoveryIngestionService(SQLiteDiscoveryRepository(sqlite3.connect(":memory:")))
        wrong = context(
            "tia.agent.discovery", Scope("GRP-001", "COMP-TIA", "BUS-OTHER"),
            request.request_id, "approved_source.search",
        )
        with self.assertRaisesRegex(ValueError, "scope and request identity"):
            asyncio.run(service.run_with_provider(
                request, registry, provider_id="fake-search", contract_version="1.0",
                broker=broker, context=wrong,
            ))
        self.assertEqual(provider.calls, [])

    def test_unknown_discovery_outcome_is_not_replayed(self):
        request = replace(ready_request(), scope=Scope("GRP-001", "COMP-TIA", "BUS-TIA"))
        provider = FakeDiscoveryProvider(fail=True)
        registry = TIAProviderRegistry()
        register(registry, ProviderKind.DISCOVERY, "fake-search", provider, "company_search")
        broker, _, store = broker_for(registry)
        self.addCleanup(store.connection.close)
        service = DiscoveryIngestionService(SQLiteDiscoveryRepository(sqlite3.connect(":memory:")))
        ctx = context("tia.agent.discovery", request.scope, request.request_id, "approved_source.search")
        call = lambda: asyncio.run(service.run_with_provider(
            request, registry, provider_id="fake-search", contract_version="1.0",
            broker=broker, context=ctx,
        ))
        from ai_group_platform.provider_execution import ProviderOperationFailed
        with self.assertRaises(ProviderOperationFailed):
            call()
        with self.assertRaises(ToolReconciliationRequired):
            call()
        cases = asyncio.run(store.list_open(scope=request.scope))
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].provider_id, "fake-search")
        self.assertEqual(cases[0].usage_reservation_id.startswith("tia-usage-reservation:"), True)
        self.assertEqual(len(provider.calls), 1)

    def test_cancellation_after_provider_entry_retains_reservation_and_blocks_replay(self):
        class BlockingDiscoveryProvider(FakeDiscoveryProvider):
            def __init__(self):
                super().__init__()
                self.started = threading.Event()
                self.release = threading.Event()
                self.finished = threading.Event()

            def discover(self, request, *, idempotency_key):
                self.calls.append(request)
                self.started.set()
                try:
                    self.release.wait(timeout=5)
                    return ProviderAdapterResponse(
                        result=(seed(),),
                        usage_receipt=ProviderUsageReceipt(
                            provider_id=self.provider_id, service_id="company-search",
                            attempt_id=idempotency_key,
                            provider_request_id="cancelled-search", units=1,
                            actual_cost=0, currency="USD", provider_receipt_ref="cancelled-receipt",
                        ),
                    )
                finally:
                    self.finished.set()

        request = replace(ready_request(), scope=Scope("GRP-001", "COMP-TIA", "BUS-TIA"))
        provider = BlockingDiscoveryProvider()
        registry = TIAProviderRegistry()
        register(registry, ProviderKind.DISCOVERY, "fake-search", provider, "company_search")
        broker, _, store = broker_for(registry)
        service = DiscoveryIngestionService(SQLiteDiscoveryRepository(sqlite3.connect(":memory:")))
        ctx = context("tia.agent.discovery", request.scope, request.request_id, "approved_source.search")

        async def cancel_after_entry():
            running = asyncio.create_task(service.run_with_provider(
                request, registry, provider_id="fake-search", contract_version="1.0",
                broker=broker, context=ctx,
            ))
            entered = await asyncio.to_thread(provider.started.wait, 2)
            self.assertTrue(entered, "provider operation must have been entered before cancellation")
            running.cancel()
            with self.assertRaises(ProviderOperationFailed):
                await running
            provider.release.set()
            await asyncio.to_thread(provider.finished.wait, 2)

        try:
            asyncio.run(cancel_after_entry())
            self.assertEqual(len(provider.calls), 1)
            invocation = store.connection.execute(
                "SELECT status FROM tia_tool_invocations WHERE task_id=?", (ctx.task.task_id,),
            ).fetchone()
            self.assertEqual(invocation["status"], "outcome_unknown")
            reservation = store.connection.execute(
                "SELECT status FROM provider_usage_reservations",
            ).fetchone()
            self.assertEqual(reservation["status"], "RESERVED")
            cases = asyncio.run(store.list_open(scope=request.scope))
            self.assertEqual(len(cases), 1)
            with self.assertRaises(ToolReconciliationRequired):
                asyncio.run(service.run_with_provider(
                    request, registry, provider_id="fake-search", contract_version="1.0",
                    broker=broker, context=ctx,
                ))
            self.assertEqual(len(provider.calls), 1)
        finally:
            provider.release.set()
            store.connection.close()

    def test_usage_reserved_audit_failure_is_terminal_non_execution_not_unknown(self):
        request = replace(ready_request(), scope=Scope("GRP-001", "COMP-TIA", "BUS-TIA"))
        provider = FakeDiscoveryProvider()
        registry = TIAProviderRegistry()
        register(registry, ProviderKind.DISCOVERY, "fake-search", provider, "company_search")
        broker, audit, store = broker_for(registry, usage_audit_sink=FailUsageReservedAudit())
        service = DiscoveryIngestionService(SQLiteDiscoveryRepository(sqlite3.connect(":memory:")))
        ctx = context("tia.agent.discovery", request.scope, request.request_id, "approved_source.search")
        from ai_group_platform.provider_execution import ProviderInvocationNotStarted
        call = lambda: asyncio.run(service.run_with_provider(
            request, registry, provider_id="fake-search", contract_version="1.0", broker=broker, context=ctx,
        ))
        with self.assertRaises(ProviderInvocationNotStarted):
            call()
        self.assertEqual(provider.calls, [])
        invocation = store.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=?", (ctx.task.task_id,),
        ).fetchone()
        self.assertEqual(invocation["status"], "not_executed_before_provider")
        usage = store.connection.execute("SELECT status FROM provider_usage_reservations").fetchone()
        self.assertEqual(usage["status"], "RELEASED")
        outbox = store.connection.execute("SELECT outcome FROM provider_usage_audit_outbox ORDER BY outcome").fetchall()
        self.assertEqual([row["outcome"] for row in outbox], ["released_before_invocation", "reservation_recorded"])
        with self.assertRaises(ToolReconciliationRequired):
            call()
        self.assertEqual(provider.calls, [])
        self.assertIn("not_executed_before_provider", [event["outcome"] for event in audit.events])

    def test_usage_overrun_creates_separate_case_after_invocation_is_unknown(self):
        request = replace(ready_request(), scope=Scope("GRP-001", "COMP-TIA", "BUS-TIA"))
        provider = FakeOverrunDiscoveryProvider()
        registry = TIAProviderRegistry()
        register(registry, ProviderKind.DISCOVERY, "fake-search", provider, "company_search")
        broker, _, store = broker_for(registry)
        service = DiscoveryIngestionService(SQLiteDiscoveryRepository(sqlite3.connect(":memory:")))
        ctx = context("tia.agent.discovery", request.scope, request.request_id, "approved_source.search")
        from ai_group_platform.provider_execution import ProviderAccountingFailed
        with self.assertRaises(ProviderAccountingFailed):
            asyncio.run(service.run_with_provider(
                request, registry, provider_id="fake-search", contract_version="1.0",
                broker=broker, context=ctx,
            ))
        tool_ref = (
            "tia.provider.discovery:fake-search@1.0|"
            "TIA.DiscoveryRequest.v1|TIA.CandidateSeedSet.v1"
        )
        import hashlib
        suffix = hashlib.sha256(
            f"fake-search|1.0|{request.request_id}|{request.version}".encode()
        ).hexdigest()[:24]
        provider_idempotency = f"{ctx.task.idempotency_key}:discovery:{suffix}"
        digest = hashlib.sha256(
            f"{ctx.task.task_id}|{tool_ref}|{provider_idempotency}|receipt-1".encode()
        ).hexdigest()
        case_id = f"tia-usage-overrun:{digest}"
        case = asyncio.run(store.get(case_id, scope=request.scope))
        queue = asyncio.run(store.list_open(scope=request.scope))
        self.assertIn(case_id, {item.case_id for item in queue})
        self.assertEqual(case.status, "OPEN")
        self.assertEqual(case.actual_units, 2)
        self.assertEqual(case.reserved_units, 1)
        self.assertEqual(case.executor_role_id, "tia.agent.discovery")
        self.assertEqual(
            store.connection.execute(
                "SELECT status FROM tia_tool_invocations WHERE task_id=?",
                (ctx.task.task_id,),
            ).fetchone()["status"],
            "outcome_unknown",
        )
        self.assertEqual(
            store.connection.execute(
                "SELECT status FROM provider_usage_reservations WHERE reservation_id=?",
                (case.reservation_id,),
            ).fetchone()["status"],
            "RECONCILIATION_REQUIRED",
        )
        self.assertEqual(len(provider.calls), 1)

    def test_website_provider_runs_through_broker_and_persists_typed_evidence(self):
        target = replace(counterparty(), scope=Scope("GRP-001", "COMP-TIA", "BUS-TIA"))
        provider = FakeWebsiteProvider()
        registry = TIAProviderRegistry()
        register(registry, ProviderKind.WEBSITE_INSPECTION, "fake-parser", provider, "public_website_inspection")
        fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: ("93.184.216.34",), automated_retrieval_enabled=True,
            activated_source_ids={"SRC-TEST"},
            retrieval_limiter=InMemoryRetrievalReservationLimiter(),
        )
        fetcher._request_once = lambda url, ip, *, deadline: (
            200, {"content-type": "text/html"}, b"<html>bounded public content</html>",
        )
        broker, audit, reconciliation_store = broker_for(registry, website_fetcher=fetcher)
        self.addCleanup(reconciliation_store.connection.close)
        connection = sqlite3.connect(":memory:")
        service = WebsiteInspectionService(SQLiteTIAEvidenceRepository(connection))
        ctx = context(
            "tia.agent.website_intelligence", target.scope, "REQ-WEB-1",
            "public_page.inspect", {"counterparty_id": target.counterparty_id, "public_website_url": target.website_url},
        )
        records = asyncio.run(service.inspect_with_provider(
            target, registry, provider_id="fake-parser", contract_version="1.0",
            broker=broker, context=ctx,
            retrieval_authorizer=lambda target, _context: authorized_retrieval(target),
        ))
        replayed = asyncio.run(service.inspect_with_provider(
            target, registry, provider_id="fake-parser", contract_version="1.0",
            broker=broker, context=ctx,
            retrieval_authorizer=lambda target, _context: authorized_retrieval(target),
        ))
        self.assertEqual(len(records), 2)
        self.assertEqual(tuple(item.evidence_id for item in records), tuple(item.evidence_id for item in replayed))
        self.assertEqual(len(provider.calls), 1)
        self.assertEqual(provider.calls[0].body, b"<html>bounded public content</html>")
        self.assertFalse(hasattr(provider.calls[0], "requested_url"))
        self.assertEqual(
            next(event for event in audit.events if event["outcome"] == "started")["tool_id"],
            "tia.provider.website_inspection:fake-parser@1.0",
        )
        self.assertIn("usage_reserved", [event["outcome"] for event in audit.events])
        self.assertNotIn("usage_settled", [event["outcome"] for event in audit.events])
        usage_outbox = reconciliation_store.connection.execute(
            "SELECT outcome FROM provider_usage_audit_outbox ORDER BY outcome"
        ).fetchall()
        self.assertEqual([row["outcome"] for row in usage_outbox], ["reservation_recorded", "usage_settled"])
        self.assertEqual(audit.events[-1]["outcome"], "idempotent_replay")
        connection.close()

    def test_website_provider_fails_closed_without_d03_retrieval_grant(self):
        target = replace(counterparty(), scope=Scope("GRP-001", "COMP-TIA", "BUS-TIA"))
        provider = FakeWebsiteProvider()
        registry = TIAProviderRegistry()
        register(registry, ProviderKind.WEBSITE_INSPECTION, "fake-parser", provider, "public_website_inspection")
        broker, _, reconciliation_store = broker_for(registry)
        self.addCleanup(reconciliation_store.connection.close)
        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        service = WebsiteInspectionService(SQLiteTIAEvidenceRepository(connection))
        ctx = context(
            "tia.agent.website_intelligence", target.scope, "REQ-WEB-NO-GRANT",
            "public_page.inspect",
            {"counterparty_id": target.counterparty_id, "public_website_url": target.website_url},
        )
        with self.assertRaisesRegex(WebsiteInspectionError, "D03 source-specific retrieval authorization is required"):
            asyncio.run(service.inspect_with_provider(
                target, registry, provider_id="fake-parser", contract_version="1.0",
                broker=broker, context=ctx,
            ))
        self.assertEqual(provider.calls, [])

    def test_external_browser_without_verified_security_contract_is_rejected(self):
        class FakeExternalBrowser:
            def __init__(self):
                self.calls = []

            def inspect(self, url, *, idempotency_key):
                self.calls.append(url)

        provider = FakeExternalBrowser()
        registry = TIAProviderRegistry()
        register(
            registry, ProviderKind.WEBSITE_INSPECTION,
            "unverified-browser", provider, "public_website_inspection",
        )
        with self.assertRaisesRegex(ValueError, "disabled pending a separately verified network-security contract"):
            broker_for(registry)
        self.assertEqual(provider.calls, [])

    def test_tool_broker_fetch_rejects_private_dns_before_parser_invocation(self):
        target = replace(counterparty(), scope=Scope("GRP-001", "COMP-TIA", "BUS-TIA"))
        provider = FakeWebsiteProvider()
        registry = TIAProviderRegistry()
        register(registry, ProviderKind.WEBSITE_INSPECTION, "fake-parser", provider, "public_website_inspection")
        fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _host: ("127.0.0.1",), automated_retrieval_enabled=True,
            activated_source_ids={"SRC-TEST"},
            retrieval_limiter=InMemoryRetrievalReservationLimiter(),
        )
        fetcher._request_once = lambda url, ip, *, deadline: self.fail(
            "unsafe destinations must be rejected before connecting"
        )
        broker, _, reconciliation_store = broker_for(registry, website_fetcher=fetcher)
        self.addCleanup(reconciliation_store.connection.close)
        evidence_connection = sqlite3.connect(":memory:")
        self.addCleanup(evidence_connection.close)
        service = WebsiteInspectionService(SQLiteTIAEvidenceRepository(evidence_connection))
        ctx = context(
            "tia.agent.website_intelligence", target.scope, "REQ-WEB-PRIVATE",
            "public_page.inspect",
            {"counterparty_id": target.counterparty_id, "public_website_url": target.website_url},
        )
        from tia.website_intelligence.url_policy import UnsafeWebsiteURLError
        with self.assertRaises(UnsafeWebsiteURLError):
            asyncio.run(service.inspect_with_provider(
                target, registry, provider_id="fake-parser", contract_version="1.0",
                broker=broker, context=ctx,
                retrieval_authorizer=lambda target, _context: authorized_retrieval(target),
            ))
        self.assertEqual(provider.calls, [])

    def test_provider_contract_version_is_bound_to_tool_identity(self):
        registry = TIAProviderRegistry()
        provider = FakeDiscoveryProvider()
        register(registry, ProviderKind.DISCOVERY, "fake-search", provider, "company_search")
        specs, _ = build_provider_tool_bindings(
            registry, usage_executor=object(),
            usage_bindings={"fake-search": ProviderUsageBinding("P", "company-search", 1, 0, "USD")},
            usage_audit_sink=FakeAudit(),
        )
        self.assertEqual(specs[0].tool_id, "tia.provider.discovery:fake-search@1.0")
        self.assertEqual(specs[0].input_contract, "TIA.DiscoveryRequest.v1")
        self.assertEqual(specs[0].output_contract, "TIA.CandidateSeedSet.v1")


    def test_provider_adapter_identity_mismatch_is_rejected_at_binding_time(self):
        registry = TIAProviderRegistry()
        provider = FakeDiscoveryProvider()
        provider.provider_id = "different-provider"
        provider.contract_version = "1.0"
        registry.register(ProviderRegistration(
            provider_id="fake-search",
            contract=ProviderContract(
                kind=ProviderKind.DISCOVERY, contract_version="1.0",
                capabilities=frozenset({"company_search"}),
                accepted_data_classifications=frozenset({"public"}),
            ),
            adapter=provider, enabled=True, ready=True, health="healthy",
            conformance_passed=True,
        ))
        with self.assertRaisesRegex(ValueError, "identity does not match"):
            build_provider_tool_bindings(
                registry, usage_executor=object(), usage_bindings={},
                usage_audit_sink=FakeAudit(),
            )

    def test_non_public_classification_is_rejected_before_provider_call(self):
        request = replace(ready_request(), scope=Scope("GRP-001", "COMP-TIA", "BUS-TIA"))
        provider = FakeDiscoveryProvider()
        registry = TIAProviderRegistry()
        register(registry, ProviderKind.DISCOVERY, "fake-search", provider, "company_search")
        broker, _, store = broker_for(registry)
        self.addCleanup(store.connection.close)
        service = DiscoveryIngestionService(SQLiteDiscoveryRepository(sqlite3.connect(":memory:")))
        ctx = context("tia.agent.discovery", request.scope, request.request_id, "approved_source.search")
        with self.assertRaisesRegex(ValueError, "Only public trade-request"):
            asyncio.run(service.run_with_provider(
                request, registry, provider_id="fake-search", contract_version="1.0",
                broker=broker, context=ctx, data_classification="confidential",
            ))
        self.assertEqual(provider.calls, [])



if __name__ == "__main__":
    unittest.main()
