import unittest
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from tia.agents.execution import AgentExecutionContext, AgentExecutionDenied, AgentWorkerIdentityDenied
from tia.agents.foundation_authorizer import FoundationTIAIncidentProjectionInvoker
from tia.agents.reconciliation import ReconciliationCase


SCOPE = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
ROLE_ID = "tia.agent.discovery"
EMPLOYEE = "EMP-DISCOVERY"


def case(scope=SCOPE, task_id="TASK-1", role_id=ROLE_ID):
    return ReconciliationCase(
        case_id="tia-reconciliation:" + "a" * 64,
        scope=scope,
        task_id=task_id,
        executor_role_id=role_id,
        provider_id="PROVIDER-1",
        provider_contract_version="1.0",
        service_id="company-search",
        tool_id="tia.provider.discovery:PROVIDER-1@1.0",
        tool_contract_ref="contract:1",
        invocation_idempotency_key="invoke-1",
        usage_reservation_id="reservation-1",
        usage_policy_id="policy-1",
        payload_digest="b" * 64,
        reserved_units=1,
        reserved_cost=Decimal("0"),
        currency="USD",
    )


def execution_context(*, execution_policy=None, worker_id=None, attempt_id=None, worker_identity_verified=False):
    task = SimpleNamespace(
        task_id="TASK-1", role_id=ROLE_ID, scope=SCOPE,
        execution_policy=execution_policy,
    )
    role = SimpleNamespace(role_id=ROLE_ID)
    return AgentExecutionContext(
        task=task, role=role, authorized_capabilities=frozenset(),
        worker_id=worker_id, attempt_id=attempt_id, worker_identity_verified=worker_identity_verified,
    )


class CredentialProvider:
    def __init__(self):
        self.calls = []

    def get_credential(self, role_id):
        self.calls.append(("role", role_id))
        return "workload-token"

    def get_credential_for_worker(self, worker_id, role_id):
        self.calls.append(("worker", worker_id, role_id))
        return "worker-token"


class FoundationPort:
    def __init__(self, *, denied_permission=None, employee_id=EMPLOYEE):
        self.denied_permission = denied_permission
        self.context = TrustedRequestContext(
            TrustedPrincipal("principal-1", employee_id, "https://id.example", "subject-1"),
            "2026-12-21T10:00:00+00:00", "workload", session_id="session-1",
        )
        self.calls = []

    def authenticate_virtual_agent(self, credential, *, role_id, scope):
        self.calls.append(("authenticate", credential, role_id, scope))
        return self.context

    def check_scope_access_as(self, context, *, permission, scope):
        self.calls.append(("authorize", permission, scope))
        if permission == self.denied_permission:
            raise AccessDeniedError("denied")

    def revoke_current_session_as(self, context, *, reason):
        self.calls.append(("revoke", reason))


class Projector:
    def __init__(self, foundation):
        self.foundation = foundation
        self.calls = []

    def project(self, context, reconciliation_case, *, scope):
        self.calls.append((context, reconciliation_case, scope))
        self.foundation.calls.append(("project", context.session_id))
        return "PROJECTED"


class FoundationTIAIncidentProjectionInvokerTests(unittest.TestCase):
    def setUp(self):
        self.foundation = FoundationPort()
        self.credentials = CredentialProvider()
        self.projector = Projector(self.foundation)
        self.invoker = FoundationTIAIncidentProjectionInvoker(
            self.foundation, credential_provider=self.credentials,
            projector=self.projector,
        )

    def test_projection_uses_short_lived_foundation_session_and_fixed_permissions(self):
        result = self.invoker.project(execution_context(), case())
        self.assertEqual(result, "PROJECTED")
        self.assertEqual(
            [item[0] for item in self.foundation.calls],
            ["authenticate", "authorize", "authorize", "authorize", "project", "revoke"],
        )
        self.assertEqual(
            [item[1] for item in self.foundation.calls if item[0] == "authorize"],
            [
                "operations.incident.read",
                "operations.incident.create",
                "operations.notification.create",
            ],
        )
        self.assertEqual(
            self.foundation.calls[-1],
            ("revoke", "tia_incident_projection_complete"),
        )
        self.assertEqual(self.credentials.calls, [("role", ROLE_ID)])
        self.assertEqual(self.projector.calls[0][2], SCOPE)

    def test_foundation_denial_fails_closed_and_still_revokes_session(self):
        self.foundation.denied_permission = "operations.notification.create"
        with self.assertRaises(AgentExecutionDenied):
            self.invoker.project(execution_context(), case())
        self.assertEqual(len(self.projector.calls), 0)
        self.assertEqual(self.foundation.calls[-1], ("revoke", "tia_incident_projection_complete"))

    def test_case_task_role_or_scope_mismatch_is_rejected_before_authentication(self):
        with self.assertRaises(AgentExecutionDenied):
            self.invoker.project(execution_context(), case(task_id="TASK-OTHER"))
        with self.assertRaises(AgentExecutionDenied):
            self.invoker.project(
                execution_context(),
                case(scope=Scope("OTHER", "OTHER", "OTHER")),
            )
        self.assertEqual(self.foundation.calls, [])

    def test_policy_bound_projection_requires_exact_worker_identity(self):
        policy = object()
        context = execution_context(
            execution_policy=policy, worker_id=EMPLOYEE, attempt_id="attempt-1",
            worker_identity_verified=True,
        )
        self.foundation.context = TrustedRequestContext(
            TrustedPrincipal("principal-other", "EMP-OTHER", "https://id.example", "subject-other"),
            "2026-12-21T10:00:00+00:00", "workload", session_id="session-2",
        )
        with self.assertRaises(AgentWorkerIdentityDenied):
            self.invoker.project(
                context,
                __import__("dataclasses").replace(
                    case(), executor_worker_id=EMPLOYEE, executor_attempt_id="attempt-1",
                ),
            )
        self.assertEqual(len(self.projector.calls), 0)
        self.assertEqual(self.foundation.calls[-1], ("revoke", "tia_incident_projection_complete"))

    def test_policy_bound_projection_uses_worker_specific_credential(self):
        context = execution_context(
            execution_policy=object(), worker_id=EMPLOYEE, attempt_id="attempt-2",
            worker_identity_verified=True,
        )
        from dataclasses import replace
        result = self.invoker.project(
            context, replace(case(), executor_worker_id=EMPLOYEE, executor_attempt_id="attempt-2"),
        )
        self.assertEqual(result, "PROJECTED")
        self.assertEqual(self.credentials.calls, [("worker", EMPLOYEE, ROLE_ID)])


class FoundationRevocationDuringRecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_executor_assignment_revoked_after_scope_enumeration_blocks_projection(self):
        from group_foundation.models import IdentityStatus
        from tia.agents.foundation_workforce_port import (
            FoundationWorkerDirectoryRecord, FoundationWorkerIdentity,
        )
        from tia.agents.incident_projection_recovery import TIAIncidentProjectionRecoveryWorker
        from tia.agents.incident_projection_scope import (
            TIAFoundationIncidentProjectionScopeProvider, TIAIncidentProjectionRecoveryRunner,
        )

        class RevocationAwareFoundation(FoundationPort):
            def __init__(self):
                super().__init__()
                self.executor_assignment_revoked = False

            def check_scope_access_as(self, context, *, permission, scope):
                self.calls.append(("authorize", permission, scope))
                if self.executor_assignment_revoked:
                    raise AccessDeniedError("originating executor assignment revoked")
                if permission == self.denied_permission:
                    raise AccessDeniedError("denied")

        foundation = RevocationAwareFoundation()
        credentials = CredentialProvider()
        projector = Projector(foundation)
        invoker = FoundationTIAIncidentProjectionInvoker(
            foundation, credential_provider=credentials, projector=projector,
        )

        reconciliation_case = case()
        class CaseRepository:
            async def list_open(self, *, scope):
                self.scope = scope
                return (reconciliation_case,)

        class FreshContextResolver:
            def __init__(self):
                self.calls = []

            async def resolve(self, item):
                self.calls.append(item.case_id)
                return execution_context()

        class WorkforcePort:
            def get_worker_directory_record(self, worker_id):
                return FoundationWorkerDirectoryRecord(
                    employee_id=worker_id,
                    workforce_type="virtual",
                    identities=(FoundationWorkerIdentity(
                        "RECOVERY-IDENTITY", worker_id, "virtual_agent", IdentityStatus.ACTIVE,
                    ),),
                )

            def list_active_business_scopes(self, worker_id, *, role_id):
                self.worker_id = worker_id
                self.role_id = role_id
                return (SCOPE,)

            def has_active_assignment(self, worker_id, *, scope, allowed_role_ids):
                # The recovery worker's own scope assignment is still valid.
                # The originating task executor's assignment is revoked after
                # enumeration but before the case is resolved/projected.
                foundation.executor_assignment_revoked = True
                return True

        resolver = FreshContextResolver()
        recovery = TIAIncidentProjectionRecoveryWorker(
            cases=CaseRepository(), context_resolver=resolver, invoker=invoker,
        )
        scope_provider = TIAFoundationIncidentProjectionScopeProvider(
            WorkforcePort(), worker_role_id="tia.agent.orchestrator",
        )
        runner = TIAIncidentProjectionRecoveryRunner(
            scope_provider=scope_provider, recovery_worker=recovery,
        )

        report = await runner.run_once(worker_id="RECOVERY-WORKER")

        self.assertEqual(report.scope_count, 1)
        self.assertEqual(report.denied_scopes, 0)
        self.assertEqual(report.failed, 1)
        self.assertEqual(resolver.calls, [reconciliation_case.case_id])
        self.assertEqual(credentials.calls, [("role", ROLE_ID)])
        self.assertEqual(
            [call[0] for call in foundation.calls],
            ["authenticate", "authorize", "revoke"],
        )
        self.assertEqual(projector.calls, [])
        self.assertEqual(reconciliation_case.status.value, "open")



if __name__ == "__main__":
    unittest.main()
