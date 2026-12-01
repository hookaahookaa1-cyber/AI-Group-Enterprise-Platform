import sqlite3
import unittest

from group_foundation.application import FoundationApplication
from tia.agents.foundation_authorizer import FoundationAgentCapabilityAuthorizer
from tia.agents.model_usage_audit import SQLiteModelUsageAuditOutboxRelay
from tia.agents.runtime import build_tia_agent_runtime
from tia.agents.invocation_ledger import SQLiteTIAToolInvocationLedger
from tia.agents.audit_sink import FoundationRegistryToolAuditSink
from tia.agents.task_store import SQLiteAgentTaskStore
from tia.agents.tool_broker import ToolRegistry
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
            )
            self.assertIsInstance(runtime.authorizer, FoundationAgentCapabilityAuthorizer)
            self.assertIs(runtime.worker.authorizer, runtime.authorizer)
            self.assertIs(runtime.tool_broker.capability_authorizer, runtime.authorizer)
            self.assertIs(runtime.tool_broker.invocation_ledger, ledger)
            self.assertIs(runtime.model_invocation_ledger, model_ledger)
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


if __name__ == "__main__":
    unittest.main()
