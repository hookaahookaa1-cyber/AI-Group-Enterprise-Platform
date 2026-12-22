import unittest

from group_foundation.audit_contract import ExactEventLookupResult, ExactEventDisposition

from tia.agents.audit_witness import InMemoryTIAAuditWitnessStore
from tia.agents.postgres_tool_broker import build_postgres_tia_tool_broker
from tia.agents.tool_broker import ToolEffect, ToolRegistry, ToolSpec


class FakeConnection:
    def cursor(self):
        return object()

    def transaction(self):
        raise AssertionError("composition must not start a transaction")


class FakeCapabilityAuthorizer:
    async def authorize_tool(self, context, capability):
        return None


class FakeAuditSink:
    async def record_attempt(self, **event):
        return None


class FakeFoundationAppendPort:
    def __init__(self):
        self.calls = []

    def append(self, envelope, *, transaction_ref=None):
        self.calls.append((envelope, transaction_ref))
        raise AssertionError("composition must not call Foundation")

    def read_exact(self, envelope):
        raise AssertionError("composition must not read Foundation")


class PostgreSQLTIAToolBrokerCompositionTests(unittest.TestCase):
    def setUp(self):
        self.connection = FakeConnection()
        self.registry = ToolRegistry((
            ToolSpec(
                "tool.search", "approved_source.search", "SearchRequest",
                "SearchResult", effect=ToolEffect.READ_ONLY,
            ),
        ))
        self.adapters = {"tool.search": object()}
        self.authorizer = FakeCapabilityAuthorizer()
        self.audit = FakeAuditSink()
        self.foundation = FakeFoundationAppendPort()

    def test_composes_exact_shared_postgres_outbox_ledger_and_relay(self):
        components = build_postgres_tia_tool_broker(
            self.connection, self.registry, self.adapters,
            capability_authorizer=self.authorizer,
            audit_sink=self.audit,
            foundation_append_port=self.foundation,
        )
        self.assertIs(components.audit_outbox.connection, self.connection)
        self.assertIs(components.invocation_ledger.connection, self.connection)
        self.assertIs(components.invocation_ledger.audit_outbox, components.audit_outbox)
        self.assertIs(components.audit_relay.outbox, components.audit_outbox)
        self.assertIs(components.broker.invocation_ledger, components.invocation_ledger)
        self.assertIs(components.broker.typed_audit_relay, components.audit_relay)
        self.assertEqual(self.foundation.calls, [])

    def test_optional_tia_witness_store_is_composed_without_group_tool_types(self):
        witness_store = InMemoryTIAAuditWitnessStore()
        components = build_postgres_tia_tool_broker(
            self.connection, self.registry, self.adapters,
            capability_authorizer=self.authorizer,
            audit_sink=self.audit,
            foundation_append_port=self.foundation,
            witness_store=witness_store,
        )
        self.assertIsNotNone(components.witness_coordinator)
        self.assertIs(components.witness_coordinator.witness_store, witness_store)
        self.assertIs(components.witness_coordinator.foundation, self.foundation)
        self.assertIs(components.audit_relay.witness_coordinator, components.witness_coordinator)
        self.assertEqual(self.foundation.calls, [])

    def test_composition_does_not_open_transaction_or_call_foundation(self):
        build_postgres_tia_tool_broker(
            self.connection, self.registry, self.adapters,
            capability_authorizer=self.authorizer,
            audit_sink=self.audit,
            foundation_append_port=self.foundation,
        )
        self.assertEqual(self.foundation.calls, [])

    def test_requires_explicit_foundation_typed_append_port(self):
        with self.assertRaises(TypeError):
            build_postgres_tia_tool_broker(
                self.connection, self.registry, self.adapters,
                capability_authorizer=self.authorizer,
                audit_sink=self.audit,
                foundation_append_port=object(),
            )

    def test_rejects_connection_without_transaction_capability(self):
        class ConnectionWithoutTransaction:
            def cursor(self):
                return object()

        with self.assertRaisesRegex(TypeError, "transaction-capable"):
            build_postgres_tia_tool_broker(
                ConnectionWithoutTransaction(), self.registry, self.adapters,
                capability_authorizer=self.authorizer,
                audit_sink=self.audit,
                foundation_append_port=self.foundation,
            )


if __name__ == "__main__":
    unittest.main()
