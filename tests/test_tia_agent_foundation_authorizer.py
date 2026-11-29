import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from group_foundation.models import Scope
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentExecutionDenied
from tia.agents.foundation_authorizer import FoundationAgentCapabilityAuthorizer
from tia.agents.recovery import AgentExecutionPolicy


class _CredentialProvider:
    def __init__(self):
        self.requests = []

    def get_credential(self, role_id):
        return "legacy-role-credential"

    def get_credential_for_worker(self, worker_id, role_id):
        self.requests.append((worker_id, role_id))
        return f"credential:{worker_id}:{role_id}"


class _Foundation:
    def __init__(self, employee_id):
        self.employee_id = employee_id
        self.authenticated_credentials = []

    def authenticate_virtual_agent(self, credential, *, role_id, scope):
        self.authenticated_credentials.append((credential, role_id, scope))
        return SimpleNamespace(
            principal=SimpleNamespace(employee_id=self.employee_id),
            session_id=None,
        )

    def check_scope_access_as(self, context, *, permission, scope):
        return True


class FoundationWorkerAuthorizationTests(unittest.IsolatedAsyncioTestCase):
    def _task(self):
        now = datetime.now(timezone.utc)
        scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",),
        )
        return AgentTaskEnvelope(
            task_id="TASK-AUTH", role_id="tia.agent.discovery", scope=scope,
            correlation_id="CORR-AUTH", request_id="REQ-AUTH",
            input_contract="DiscoveryProfile", input_payload={"product": "fish oil"},
            expected_output_contract="SourcedCandidateSet", idempotency_key="auth:1",
            created_at=now, deadline_at=now + timedelta(minutes=5),
            requested_capabilities=("approved_source.search",),
            execution_policy=policy,
        )

    async def test_worker_credential_must_authenticate_as_exact_claimed_employee(self):
        task = self._task()
        provider = _CredentialProvider()
        foundation = _Foundation("EMP-ALTERNATE")
        authorizer = FoundationAgentCapabilityAuthorizer(
            foundation, credential_provider=provider,
        )
        role = TIA_ROLE_CATALOG.get_role(task.role_id)

        with self.assertRaises(AgentExecutionDenied):
            await authorizer.authorize(task, role)
        granted = await authorizer.authorize_for_worker(task, role, "EMP-ALTERNATE")
        self.assertEqual(granted, frozenset(task.requested_capabilities))
        self.assertEqual(provider.requests, [("EMP-ALTERNATE", task.role_id)])

        with self.assertRaises(AgentExecutionDenied):
            await authorizer.authorize_for_worker(task, role, "EMP-PRIMARY")

    async def test_role_only_credential_provider_cannot_authorize_worker_bound_task(self):
        task = self._task()
        foundation = _Foundation("EMP-PRIMARY")
        provider = SimpleNamespace(get_credential=lambda role_id: "role-only")
        authorizer = FoundationAgentCapabilityAuthorizer(
            foundation, credential_provider=provider,
        )
        with self.assertRaises(AgentExecutionDenied):
            await authorizer.authorize_for_worker(
                task, TIA_ROLE_CATALOG.get_role(task.role_id), "EMP-PRIMARY",
            )


if __name__ == "__main__":
    unittest.main()
