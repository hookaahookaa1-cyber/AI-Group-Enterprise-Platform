import sqlite3
import unittest

from group_foundation.application import FoundationApplication
from tia.agents.foundation_authorizer import FoundationAgentCapabilityAuthorizer
from tia.agents.runtime import build_tia_agent_runtime
from tia.agents.task_store import SQLiteAgentTaskStore
from tia.agents.tool_broker import ToolRegistry


class CredentialProvider:
    def get_credential(self, role_id):
        raise AssertionError("Credentials must not be requested during composition")


class RuntimeCompositionTests(unittest.TestCase):
    def test_worker_and_tool_broker_share_required_foundation_authorizer(self):
        db = sqlite3.connect(":memory:")
        try:
            store = SQLiteAgentTaskStore(db)
            runtime = build_tia_agent_runtime(
                store,
                foundation=FoundationApplication(),
                credential_provider=CredentialProvider(),
                executor=object(),
                tool_registry=ToolRegistry(()),
                tool_adapters={},
            )
            self.assertIsInstance(runtime.authorizer, FoundationAgentCapabilityAuthorizer)
            self.assertIs(runtime.worker.authorizer, runtime.authorizer)
            self.assertIs(runtime.tool_broker.capability_authorizer, runtime.authorizer)
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
