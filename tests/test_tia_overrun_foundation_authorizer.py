"""Direct authorization tests for the TIA overrun resolver Foundation boundary."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from tia.agents.execution import AgentExecutionDenied
from tia.agents.foundation_authorizer import FoundationProviderUsageOverrunAuthorizer


SCOPE = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
CAPABILITY = FoundationProviderUsageOverrunAuthorizer.CAPABILITY


class Credentials:
    def __init__(self, value="short-lived-test-credential", error=None):
        self.value = value
        self.error = error
        self.roles = []

    def get_credential(self, role_id):
        self.roles.append(role_id)
        if self.error:
            raise self.error
        return self.value


class FoundationProviderUsageOverrunAuthorizerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.foundation = Mock()
        self.foundation.authenticate_virtual_agent.return_value = SimpleNamespace(
            session_id="session-1",
        )
        self.credentials = Credentials()
        self.authorizer = FoundationProviderUsageOverrunAuthorizer(
            self.foundation, credential_provider=self.credentials,
        )

    async def test_authorizes_exact_role_scope_and_capability_then_revokes_session(self):
        await self.authorizer.authorize(
            actor_role_id="tia.agent.finance", scope=SCOPE, capability=CAPABILITY,
        )

        self.assertEqual(self.credentials.roles, ["tia.agent.finance"])
        self.foundation.authenticate_virtual_agent.assert_called_once_with(
            "short-lived-test-credential", role_id="tia.agent.finance", scope=SCOPE,
        )
        self.foundation.check_scope_access_as.assert_called_once_with(
            self.foundation.authenticate_virtual_agent.return_value,
            permission=CAPABILITY, scope=SCOPE,
        )
        self.foundation.revoke_current_session_as.assert_called_once_with(
            self.foundation.authenticate_virtual_agent.return_value,
            reason="provider_usage_overrun_authorization_complete",
        )

    async def test_rejects_any_other_capability_before_credential_access(self):
        with self.assertRaises(AgentExecutionDenied):
            await self.authorizer.authorize(
                actor_role_id="tia.agent.finance", scope=SCOPE,
                capability="tia.provider_usage_overrun.approve",
            )

        self.assertEqual(self.credentials.roles, [])
        self.foundation.authenticate_virtual_agent.assert_not_called()

    async def test_rejects_incomplete_hierarchy_scope_before_credential_access(self):
        incomplete = SimpleNamespace(
            group_id="GROUP-1", company_id="COMPANY-1", business_id="",
        )
        with self.assertRaises(AgentExecutionDenied):
            await self.authorizer.authorize(
                actor_role_id="tia.agent.finance", scope=incomplete, capability=CAPABILITY,
            )

        self.assertEqual(self.credentials.roles, [])
        self.foundation.authenticate_virtual_agent.assert_not_called()

    async def test_empty_credential_denies_without_authentication(self):
        self.credentials.value = "  "
        with self.assertRaises(AgentExecutionDenied):
            await self.authorizer.authorize(
                actor_role_id="tia.agent.finance", scope=SCOPE, capability=CAPABILITY,
            )

        self.foundation.authenticate_virtual_agent.assert_not_called()
        self.foundation.check_scope_access_as.assert_not_called()

    async def test_scope_permission_denial_still_revokes_temporary_session(self):
        self.foundation.check_scope_access_as.side_effect = AccessDeniedError("wrong Business")
        with self.assertRaises(AgentExecutionDenied):
            await self.authorizer.authorize(
                actor_role_id="tia.agent.finance", scope=SCOPE, capability=CAPABILITY,
            )

        self.foundation.revoke_current_session_as.assert_called_once()

    async def test_authentication_failure_does_not_check_or_revoke_nonexistent_session(self):
        self.foundation.authenticate_virtual_agent.side_effect = AccessDeniedError("invalid credential")
        with self.assertRaises(AgentExecutionDenied):
            await self.authorizer.authorize(
                actor_role_id="tia.agent.finance", scope=SCOPE, capability=CAPABILITY,
            )

        self.foundation.check_scope_access_as.assert_not_called()
        self.foundation.revoke_current_session_as.assert_not_called()

    async def test_session_revocation_failure_denies_authorization(self):
        self.foundation.revoke_current_session_as.side_effect = RuntimeError("session store unavailable")
        with self.assertRaises(AgentExecutionDenied):
            await self.authorizer.authorize(
                actor_role_id="tia.agent.finance", scope=SCOPE, capability=CAPABILITY,
            )

        self.foundation.check_scope_access_as.assert_called_once()


if __name__ == "__main__":
    unittest.main()
