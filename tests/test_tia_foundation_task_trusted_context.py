from datetime import datetime, timezone
from types import SimpleNamespace
import unittest

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from tia.agents.execution import AgentActorProvenance, AgentWorkerIdentityDenied
from tia.agents.foundation_authorizer import FoundationTaskTrustedContextProvider
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy


SCOPE = Scope("G-1", "C-1", "B-1")
WORKER = "EMP-TIA-1"
ROLE = "tia.agent.discovery"
PRINCIPAL = "PRINCIPAL-TIA-1"


class CredentialProvider:
    def __init__(self):
        self.calls = []

    def get_credential_for_worker(self, worker_id, role_id):
        self.calls.append((worker_id, role_id))
        return "one-time-credential"


class Foundation:
    def __init__(self, context):
        self.context = context
        self.auth_calls = []
        self.revocations = []

    def authenticate_virtual_agent(self, credential, *, role_id, scope):
        self.auth_calls.append((credential, role_id, scope))
        return self.context

    def check_scope_access_as(self, context, *, permission, scope):
        raise AssertionError("scope policy is evaluated by the D03 application service")

    def revoke_current_session_as(self, context, *, reason):
        self.revocations.append((context.session_id, reason))


def make_task():
    return SimpleNamespace(
        role_id=ROLE,
        scope=SCOPE,
        execution_policy=AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id=WORKER,
            allowed_alternate_worker_ids=(),
            allowed_role_ids=(ROLE,),
            effect_class=AgentEffectClass.READ_ONLY,
        ),
    )


def make_context(principal_id=PRINCIPAL, employee_id=WORKER):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id=principal_id,
            employee_id=employee_id,
            issuer="https://workload.example",
            subject="tia-worker-1",
        ),
        authenticated_at=datetime.now(timezone.utc).isoformat(),
        authentication_method="workload_identity",
        session_id="session-d03-1",
    )


def make_execution_context(task, *, worker_id=WORKER):
    actor = AgentActorProvenance(
        principal_id=PRINCIPAL,
        principal_type="virtual_agent",
        employee_id=worker_id,
        worker_id=worker_id,
        role_id=ROLE,
        scope=SCOPE,
        authenticated_at=datetime.now(timezone.utc),
    )
    return SimpleNamespace(
        task=task,
        worker_id=worker_id,
        role=SimpleNamespace(role_id=ROLE),
        worker_identity_verified=True,
        actor_provenance=actor,
    )


class FoundationTaskTrustedContextProviderTests(unittest.TestCase):
    def test_issues_fresh_context_for_exact_verified_worker_and_revokes_it(self):
        task = make_task()
        execution = make_execution_context(task)
        credentials = CredentialProvider()
        foundation = Foundation(make_context())
        provider = FoundationTaskTrustedContextProvider(
            foundation, credential_provider=credentials,
        )

        context = provider.context_for_task(task, execution_context=execution)

        self.assertIsInstance(context, TrustedRequestContext)
        self.assertEqual(credentials.calls, [(WORKER, ROLE)])
        self.assertEqual(foundation.auth_calls, [("one-time-credential", ROLE, SCOPE)])
        provider.close_context(context)
        self.assertEqual(
            foundation.revocations,
            [("session-d03-1", "tia_d03_provenance_attestation_complete")],
        )

    def test_rejects_unverified_or_wrong_worker_before_credential_lookup(self):
        task = make_task()
        execution = make_execution_context(task)
        execution.worker_identity_verified = False
        credentials = CredentialProvider()
        foundation = Foundation(make_context())
        provider = FoundationTaskTrustedContextProvider(
            foundation, credential_provider=credentials,
        )

        with self.assertRaises(AgentWorkerIdentityDenied):
            provider.context_for_task(task, execution_context=execution)

        self.assertEqual(credentials.calls, [])
        self.assertEqual(foundation.auth_calls, [])

    def test_revokes_fresh_session_when_foundation_identity_does_not_match(self):
        task = make_task()
        execution = make_execution_context(task)
        credentials = CredentialProvider()
        foundation = Foundation(make_context(principal_id="WRONG-PRINCIPAL"))
        provider = FoundationTaskTrustedContextProvider(
            foundation, credential_provider=credentials,
        )

        with self.assertRaises(AgentWorkerIdentityDenied):
            provider.context_for_task(task, execution_context=execution)

        self.assertEqual(
            foundation.revocations,
            [("session-d03-1", "tia_d03_provenance_context_rejected")],
        )


if __name__ == "__main__":
    unittest.main()
