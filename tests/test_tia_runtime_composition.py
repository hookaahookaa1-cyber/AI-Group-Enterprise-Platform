import sqlite3
import unittest

from group_foundation.application import FoundationApplication
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_operating_systems.workforce.agent_repository import SQLiteAgentCapabilityRepository
from tia.agents.foundation_authorizer import FoundationAgentCapabilityAuthorizer
from tia.agents.model_usage_audit import SQLiteModelUsageAuditOutboxRelay
from tia.agents.runtime import build_tia_agent_runtime
from tia.agents.invocation_ledger import SQLiteTIAToolInvocationLedger
from tia.agents.audit_sink import FoundationRegistryToolAuditSink
from tia.agents.task_store import SQLiteAgentTaskStore
from tia.agents.tool_broker import ToolRegistry
from tia.discovery import SQLiteDiscoveryRepository
from tia.discovery.tool_adapter import (
    DISCOVERY_CANDIDATE_TOOL_ID,
    SQLiteDiscoveryCandidateToolAdapter,
    discovery_candidate_tool_spec,
)
from tia.requests.sqlite_repository import SQLiteTradeRequestRepository
from tia.agents.model_invocation_ledger import SQLiteModelInvocationLedger
from tia.agents.model_provider_registry import RoutedLLMRoleExecutor, ModelProviderAdapterRegistry
from tia.agents.model_routing import ConfiguredModelRouter
from tia.agents.model_runtime import DEFAULT_PROMPTS
from tia.agents.model_usage_governance import SQLiteModelUsageGuard


class CredentialProvider:
    def get_credential(self, role_id):
        raise AssertionError("Credentials must not be requested during composition")


class RuntimeCompositionTests(unittest.TestCase):
    def test_worker_and_tool_broker_share_required_foundation_authorizer(self):
        db = sqlite3.connect(":memory:")
        try:
            store = SQLiteAgentTaskStore(db)
            foundation = FoundationApplication()
            ledger = SQLiteTIAToolInvocationLedger(db)
            model_ledger = SQLiteModelInvocationLedger(db)
            # The reference composition can accept a caller-owned recovery runner;
            # no scheduler or production activation is created by the factory.
            class RecoveryRunner:
                async def run_once(self, *, worker_id): return None
            recovery_runner = RecoveryRunner()
            runtime = build_tia_agent_runtime(
                store,
                foundation=foundation,
                credential_provider=CredentialProvider(),
                executor=object(),
                tool_registry=ToolRegistry(()),
                tool_adapters={},
                invocation_ledger=ledger,
                model_invocation_ledger=model_ledger,
                audit_sink=FoundationRegistryToolAuditSink(foundation.repository),
                incident_projection_recovery_runner=recovery_runner,
            )
            self.assertIsInstance(runtime.authorizer, FoundationAgentCapabilityAuthorizer)
            self.assertIs(runtime.worker.authorizer, runtime.authorizer)
            self.assertIs(runtime.worker.incident_projection_recovery_runner, recovery_runner)
            self.assertIs(runtime.tool_broker.capability_authorizer, runtime.authorizer)
            self.assertIs(runtime.tool_broker.invocation_ledger, ledger)
            self.assertIs(runtime.model_invocation_ledger, model_ledger)
        finally:
            db.close()


    def test_discovery_candidate_adapter_is_opt_in_and_requires_explicit_injection(self):
        db = sqlite3.connect(":memory:")
        try:
            store = SQLiteAgentTaskStore(db)
            foundation = FoundationApplication()
            tool_ledger = SQLiteTIAToolInvocationLedger(db)
            model_ledger = SQLiteModelInvocationLedger(db)
            spec = discovery_candidate_tool_spec()

            # A registered contract alone does not cause the composition root
            # to discover or auto-enable the concrete write adapter.
            without_adapter = build_tia_agent_runtime(
                store,
                foundation=foundation,
                credential_provider=CredentialProvider(),
                executor=object(),
                tool_registry=ToolRegistry((spec,)),
                tool_adapters={},
                invocation_ledger=tool_ledger,
                model_invocation_ledger=model_ledger,
                audit_sink=FoundationRegistryToolAuditSink(foundation.repository),
            )
            self.assertNotIn(
                DISCOVERY_CANDIDATE_TOOL_ID,
                without_adapter.tool_broker.adapters,
            )

            adapter = SQLiteDiscoveryCandidateToolAdapter(
                db,
                task_store=store,
                invocation_ledger=tool_ledger,
                request_repository=SQLiteTradeRequestRepository(db),
                candidate_repository=SQLiteDiscoveryRepository(db),
            )
            explicitly_injected = build_tia_agent_runtime(
                store,
                foundation=foundation,
                credential_provider=CredentialProvider(),
                executor=object(),
                tool_registry=ToolRegistry((spec,)),
                tool_adapters={DISCOVERY_CANDIDATE_TOOL_ID: adapter},
                invocation_ledger=tool_ledger,
                model_invocation_ledger=model_ledger,
                audit_sink=FoundationRegistryToolAuditSink(foundation.repository),
            )
            self.assertIs(
                explicitly_injected.tool_broker.adapters[DISCOVERY_CANDIDATE_TOOL_ID],
                adapter,
            )
        finally:
            db.close()

    def test_routed_executor_requires_model_usage_guard_at_runtime_composition(self):
        db = sqlite3.connect(":memory:")
        try:
            foundation = FoundationApplication()
            model_ledger = SQLiteModelInvocationLedger(db)
            executor = RoutedLLMRoleExecutor(
                router=ConfiguredModelRouter(targets=(), routes=()),
                registry=ModelProviderAdapterRegistry(()),
                validator=object(), prompts=DEFAULT_PROMPTS, invocation_ledger=model_ledger,
            )
            with self.assertRaisesRegex(ValueError, "requires a Business-scoped LOCAL/FREE model usage guard"):
                build_tia_agent_runtime(
                    SQLiteAgentTaskStore(db), foundation=foundation,
                    credential_provider=CredentialProvider(), executor=executor,
                    tool_registry=ToolRegistry(()), tool_adapters={},
                    invocation_ledger=SQLiteTIAToolInvocationLedger(db),
                    model_invocation_ledger=model_ledger,
                    audit_sink=FoundationRegistryToolAuditSink(foundation.repository),
                )
        finally:
            db.close()

    def test_routed_executor_accepts_usage_guard_only_on_shared_runtime_connection(self):
        db = sqlite3.connect(":memory:")
        try:
            foundation = FoundationApplication()
            model_ledger = SQLiteModelInvocationLedger(db)
            usage_guard = SQLiteModelUsageGuard(db)
            executor = RoutedLLMRoleExecutor(
                router=ConfiguredModelRouter(targets=(), routes=()),
                registry=ModelProviderAdapterRegistry(()),
                validator=object(), prompts=DEFAULT_PROMPTS, invocation_ledger=model_ledger,
                model_usage_guard=usage_guard, model_usage_policy_ids={},
            )
            runtime = build_tia_agent_runtime(
                SQLiteAgentTaskStore(db), foundation=foundation,
                credential_provider=CredentialProvider(), executor=executor,
                tool_registry=ToolRegistry(()), tool_adapters={},
                invocation_ledger=SQLiteTIAToolInvocationLedger(db),
                model_invocation_ledger=model_ledger,
                audit_sink=FoundationRegistryToolAuditSink(foundation.repository),
            )
            self.assertIs(runtime.model_invocation_ledger, model_ledger)
            self.assertIsInstance(runtime.model_usage_audit_relay, SQLiteModelUsageAuditOutboxRelay)
            self.assertIs(runtime.model_usage_audit_relay.connection, db)
            self.assertEqual(runtime.model_usage_audit_relay.pending(), ())
        finally:
            db.close()

    def test_routed_executor_must_share_runtime_model_invocation_ledger(self):
        db = sqlite3.connect(":memory:")
        other_db = sqlite3.connect(":memory:")
        try:
            foundation = FoundationApplication()
            model_ledger = SQLiteModelInvocationLedger(db)
            different_ledger = SQLiteModelInvocationLedger(other_db)
            executor = RoutedLLMRoleExecutor(
                router=ConfiguredModelRouter(targets=(), routes=()),
                registry=ModelProviderAdapterRegistry(()),
                validator=object(),
                prompts=DEFAULT_PROMPTS,
                invocation_ledger=model_ledger,
            )
            with self.assertRaisesRegex(ValueError, "share the same model invocation ledger"):
                build_tia_agent_runtime(
                    SQLiteAgentTaskStore(db),
                    foundation=foundation,
                    credential_provider=CredentialProvider(),
                    executor=executor,
                    tool_registry=ToolRegistry(()),
                    tool_adapters={},
                    invocation_ledger=SQLiteTIAToolInvocationLedger(db),
                    model_invocation_ledger=different_ledger,
                    audit_sink=FoundationRegistryToolAuditSink(foundation.repository),
                )
        finally:
            other_db.close()
            db.close()


    def test_optional_strict_workforce_composition_requires_and_wires_one_shared_connection(self):
        db = sqlite3.connect(":memory:", isolation_level=None)
        try:
            foundation_repository = SQLiteRegistryRepository(connection=db)
            foundation = FoundationApplication(repository=foundation_repository)
            store = SQLiteAgentTaskStore(db)
            profiles = SQLiteAgentCapabilityRepository(db)
            runtime = build_tia_agent_runtime(
                store,
                foundation=foundation,
                credential_provider=CredentialProvider(),
                executor=object(),
                tool_registry=ToolRegistry(()),
                tool_adapters={},
                invocation_ledger=SQLiteTIAToolInvocationLedger(db),
                model_invocation_ledger=SQLiteModelInvocationLedger(db),
                audit_sink=FoundationRegistryToolAuditSink(foundation.repository),
                agent_capability_repository=profiles,
            )
            self.assertIs(runtime.worker.store, store)
            self.assertTrue(store.require_governed_candidate_resolution)
            self.assertFalse(store.allow_initial_alternate_claims)
            self.assertIs(store.workforce_candidate_resolver.profile_repository, profiles)
            self.assertIs(store.workforce_candidate_resolver.foundation_workforce_port.connection, db)

            opted_in_store = SQLiteAgentTaskStore(db)
            build_tia_agent_runtime(
                opted_in_store,
                foundation=foundation,
                credential_provider=CredentialProvider(),
                executor=object(),
                tool_registry=ToolRegistry(()),
                tool_adapters={},
                invocation_ledger=SQLiteTIAToolInvocationLedger(db),
                model_invocation_ledger=SQLiteModelInvocationLedger(db),
                audit_sink=FoundationRegistryToolAuditSink(foundation.repository),
                agent_capability_repository=profiles,
                allow_initial_alternate_claims=True,
            )
            self.assertTrue(opted_in_store.allow_initial_alternate_claims)
        finally:
            db.close()


    def test_runtime_rejects_alternate_claim_opt_in_without_workforce_resolution(self):
        db = sqlite3.connect(":memory:")
        try:
            foundation = FoundationApplication()
            with self.assertRaisesRegex(ValueError, "require authoritative workforce composition"):
                build_tia_agent_runtime(
                    SQLiteAgentTaskStore(db),
                    foundation=foundation,
                    credential_provider=CredentialProvider(),
                    executor=object(),
                    tool_registry=ToolRegistry(()),
                    tool_adapters={},
                    invocation_ledger=SQLiteTIAToolInvocationLedger(db),
                    model_invocation_ledger=SQLiteModelInvocationLedger(db),
                    audit_sink=FoundationRegistryToolAuditSink(foundation.repository),
                    allow_initial_alternate_claims=True,
                )
        finally:
            db.close()

    def test_strict_workforce_composition_rejects_split_tool_invocation_ledger(self):
        db = sqlite3.connect(":memory:", isolation_level=None)
        other_db = sqlite3.connect(":memory:")
        try:
            foundation = FoundationApplication(repository=SQLiteRegistryRepository(connection=db))
            store = SQLiteAgentTaskStore(db)
            profiles = SQLiteAgentCapabilityRepository(db)
            with self.assertRaisesRegex(ValueError, "tool invocation ledger and task store"):
                build_tia_agent_runtime(
                    store,
                    foundation=foundation,
                    credential_provider=CredentialProvider(),
                    executor=object(),
                    tool_registry=ToolRegistry(()),
                    tool_adapters={},
                    invocation_ledger=SQLiteTIAToolInvocationLedger(other_db),
                    model_invocation_ledger=SQLiteModelInvocationLedger(db),
                    audit_sink=FoundationRegistryToolAuditSink(foundation.repository),
                    agent_capability_repository=profiles,
                )
        finally:
            other_db.close()
            db.close()

    def test_strict_workforce_composition_rejects_split_foundation_task_and_profile_databases(self):
        db = sqlite3.connect(":memory:", isolation_level=None)
        other_db = sqlite3.connect(":memory:")
        try:
            foundation = FoundationApplication(repository=SQLiteRegistryRepository(connection=db))
            store = SQLiteAgentTaskStore(db)
            profiles = SQLiteAgentCapabilityRepository(other_db)
            with self.assertRaisesRegex(ValueError, "capability profiles and task store"):
                build_tia_agent_runtime(
                    store,
                    foundation=foundation,
                    credential_provider=CredentialProvider(),
                    executor=object(),
                    tool_registry=ToolRegistry(()),
                    tool_adapters={},
                    invocation_ledger=SQLiteTIAToolInvocationLedger(db),
                    model_invocation_ledger=SQLiteModelInvocationLedger(db),
                    audit_sink=FoundationRegistryToolAuditSink(foundation.repository),
                    agent_capability_repository=profiles,
                )
        finally:
            other_db.close()
            db.close()

if __name__ == "__main__":
    unittest.main()
