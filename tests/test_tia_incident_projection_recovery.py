import asyncio
import unittest
from decimal import Decimal
from types import SimpleNamespace

from group_foundation.models import Scope
from tia.agents.incident_projection_recovery import TIAIncidentProjectionRecoveryWorker
from tia.agents.reconciliation import ReconciliationCase


SCOPE = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")


def make_case(case_id, *, scope=SCOPE):
    return ReconciliationCase(
        case_id=case_id, scope=scope, task_id="TASK-" + case_id,
        executor_role_id="tia.agent.discovery", provider_id="PROVIDER-1",
        provider_contract_version="1.0", service_id="company-search",
        tool_id="tia.provider.discovery:PROVIDER-1@1.0",
        tool_contract_ref="contract:1", invocation_idempotency_key="invoke-" + case_id,
        usage_reservation_id="reservation-" + case_id, usage_policy_id="policy-1",
        payload_digest="a" * 64, reserved_units=1, reserved_cost=Decimal("0"),
        currency="USD",
    )


class CaseRepository:
    def __init__(self, cases):
        self.cases = tuple(cases)
        self.calls = []

    async def list_open(self, *, scope):
        self.calls.append(scope)
        return self.cases


class ContextResolver:
    def __init__(self):
        self.calls = []

    async def resolve(self, case):
        self.calls.append(case.case_id)
        return SimpleNamespace(task=SimpleNamespace(task_id=case.task_id))


class Invoker:
    def __init__(self, *, fail_once_for=()):
        self.fail_once_for = set(fail_once_for)
        self.calls = []

    def project(self, context, case):
        self.calls.append((context, case.case_id))
        if case.case_id in self.fail_once_for:
            self.fail_once_for.remove(case.case_id)
            raise RuntimeError("injected projection failure")
        return "PROJECTED"


class TIAIncidentProjectionRecoveryWorkerTests(unittest.IsolatedAsyncioTestCase):
    async def test_replays_open_cases_and_retries_failed_case_on_next_scan(self):
        first = make_case("case-1")
        second = make_case("case-2")
        non_standard = SimpleNamespace(case_id="overrun-1")
        repository = CaseRepository((first, second, non_standard))
        resolver = ContextResolver()
        invoker = Invoker(fail_once_for=("case-2",))
        worker = TIAIncidentProjectionRecoveryWorker(
            cases=repository, context_resolver=resolver, invoker=invoker,
        )

        first_report = await worker.run_once(scope=SCOPE)
        self.assertEqual(first_report.examined, 3)
        self.assertEqual(first_report.projected_case_ids, ("case-1",))
        self.assertEqual(first_report.failed_case_ids, ("case-2",))
        self.assertEqual(first_report.skipped_case_ids, ("overrun-1",))
        self.assertEqual(resolver.calls, ["case-1", "case-2"])

        second_report = await worker.run_once(scope=SCOPE)
        self.assertEqual(second_report.projected_case_ids, ("case-1", "case-2"))
        self.assertEqual(second_report.failed_case_ids, ())
        self.assertEqual(resolver.calls, ["case-1", "case-2", "case-1", "case-2"])
        self.assertEqual(repository.calls, [SCOPE, SCOPE])
        # Existing projector identity is stable; retries use the same case IDs.
        self.assertEqual(
            [case_id for _, case_id in invoker.calls],
            ["case-1", "case-2", "case-1", "case-2"],
        )

    async def test_wrong_scope_case_is_skipped_before_context_resolution(self):
        wrong = make_case("wrong-scope", scope=Scope("OTHER", "OTHER", "OTHER"))
        repository = CaseRepository((wrong,))
        resolver = ContextResolver()
        invoker = Invoker()
        worker = TIAIncidentProjectionRecoveryWorker(
            cases=repository, context_resolver=resolver, invoker=invoker,
        )
        report = await worker.run_once(scope=SCOPE)
        self.assertEqual(report.skipped_case_ids, ("wrong-scope",))
        self.assertEqual(resolver.calls, [])
        self.assertEqual(invoker.calls, [])

    async def test_invalid_scope_is_rejected_before_repository_access(self):
        repository = CaseRepository(())
        worker = TIAIncidentProjectionRecoveryWorker(
            cases=repository, context_resolver=ContextResolver(), invoker=Invoker(),
        )
        with self.assertRaisesRegex(ValueError, "exact Group"):
            await worker.run_once(scope=Scope("GROUP-1", None, "BUSINESS-1"))
        self.assertEqual(repository.calls, [])

    async def test_cancellation_is_not_swallowed_as_a_case_failure(self):
        class CancellingResolver:
            async def resolve(self, case):
                raise asyncio.CancelledError()

        worker = TIAIncidentProjectionRecoveryWorker(
            cases=CaseRepository((make_case("case-1"),)),
            context_resolver=CancellingResolver(), invoker=Invoker(),
        )
        with self.assertRaises(asyncio.CancelledError):
            await worker.run_once(scope=SCOPE)




class TIAReconciliationCaseExecutionContextResolverTests(unittest.IsolatedAsyncioTestCase):
    async def test_resolves_exact_policy_bound_worker_and_attempt_from_case(self):
        from tia.agents.incident_projection_context import TIAReconciliationCaseExecutionContextResolver
        from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
        from types import SimpleNamespace

        task = SimpleNamespace(
            task_id="TASK-case-1", role_id="tia.agent.discovery", scope=SCOPE,
            requested_capabilities=(),
            execution_policy=AgentExecutionPolicy(
                policy_version="1", primary_worker_id="worker-1",
                allowed_alternate_worker_ids=("worker-2",),
                allowed_role_ids=("tia.agent.discovery",), max_same_worker_retries=1,
                max_failovers=1, retry_backoff_seconds=(1,), effect_class=AgentEffectClass.READ_ONLY,
            ),
        )
        case = make_case("case-1")
        from dataclasses import replace
        case = replace(case, executor_worker_id="worker-2", executor_attempt_id="attempt-7")
        class Store:
            def get(self, task_id):
                self.task_id = task_id
                return SimpleNamespace(task=task)
        resolver = TIAReconciliationCaseExecutionContextResolver(Store())
        context = await resolver.resolve(case)
        self.assertEqual(context.worker_id, "worker-2")
        self.assertEqual(context.attempt_id, "attempt-7")
        self.assertTrue(context.worker_identity_verified)
        self.assertEqual(context.task.task_id, case.task_id)

    async def test_policy_bound_case_without_identity_fails_closed(self):
        from tia.agents.incident_projection_context import TIAReconciliationCaseExecutionContextResolver
        from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
        from tia.agents.execution import AgentWorkerIdentityDenied
        from types import SimpleNamespace

        task = SimpleNamespace(
            task_id="TASK-case-1", role_id="tia.agent.discovery", scope=SCOPE,
            requested_capabilities=(),
            execution_policy=AgentExecutionPolicy(
                policy_version="1", primary_worker_id="worker-1",
                allowed_alternate_worker_ids=(), allowed_role_ids=("tia.agent.discovery",),
                max_same_worker_retries=1, max_failovers=0, retry_backoff_seconds=(1,),
                effect_class=AgentEffectClass.READ_ONLY,
            ),
        )
        case = make_case("case-1")
        class Store:
            def get(self, task_id):
                return SimpleNamespace(task=task)
        resolver = TIAReconciliationCaseExecutionContextResolver(Store())
        with self.assertRaises(AgentWorkerIdentityDenied):
            await resolver.resolve(case)




class TIAFoundationIncidentProjectionScopeProviderTests(unittest.TestCase):
    def test_lists_only_active_virtual_worker_scopes_and_revalidates_each_scope(self):
        from tia.agents.foundation_workforce_port import FoundationWorkerDirectoryRecord, FoundationWorkerIdentity
        from tia.agents.incident_projection_scope import TIAFoundationIncidentProjectionScopeProvider
        from group_foundation.models import IdentityStatus

        second = Scope("GROUP-2", "COMPANY-2", "BUSINESS-2")
        class Port:
            def get_worker_directory_record(self, worker_id):
                return FoundationWorkerDirectoryRecord(
                    employee_id=worker_id, workforce_type="virtual",
                    identities=(FoundationWorkerIdentity(
                        "ID-1", worker_id, "virtual_agent", IdentityStatus.ACTIVE,
                    ),),
                )
            def list_active_business_scopes(self, worker_id, *, role_id):
                self.role_id = role_id
                return (second, SCOPE)
            def has_active_assignment(self, worker_id, *, scope, allowed_role_ids):
                return scope == SCOPE and allowed_role_ids == ("tia.agent.orchestrator",)

        provider = TIAFoundationIncidentProjectionScopeProvider(
            Port(), worker_role_id="tia.agent.orchestrator",
        )
        self.assertEqual(provider.list_scopes("WORKER-1"), (SCOPE, second))
        self.assertTrue(provider.is_currently_authorized("WORKER-1", SCOPE))
        self.assertFalse(provider.is_currently_authorized("WORKER-1", second))

    def test_missing_inactive_or_ambiguous_identity_fails_closed(self):
        from tia.agents.foundation_workforce_port import FoundationWorkerDirectoryRecord, FoundationWorkerIdentity
        from tia.agents.incident_projection_scope import TIAFoundationIncidentProjectionScopeProvider
        from tia.agents.execution import AgentWorkerIdentityDenied
        from group_foundation.models import IdentityStatus

        class Port:
            record = None
            def get_worker_directory_record(self, worker_id): return self.record
            def list_active_business_scopes(self, worker_id, *, role_id): return (SCOPE,)
            def has_active_assignment(self, worker_id, *, scope, allowed_role_ids): return True

        port = Port()
        provider = TIAFoundationIncidentProjectionScopeProvider(port, worker_role_id="tia.agent.orchestrator")
        with self.assertRaises(AgentWorkerIdentityDenied):
            provider.list_scopes("WORKER-1")
        port.record = FoundationWorkerDirectoryRecord(
            "WORKER-1", "virtual", (FoundationWorkerIdentity(
                "ID-1", "WORKER-1", "virtual_agent", IdentityStatus.REVOKED,
            ),),
        )
        with self.assertRaises(AgentWorkerIdentityDenied):
            provider.list_scopes("WORKER-1")
        port.record = FoundationWorkerDirectoryRecord(
            "WORKER-1", "virtual", (
                FoundationWorkerIdentity("ID-1", "WORKER-1", "virtual_agent", IdentityStatus.ACTIVE),
                FoundationWorkerIdentity("ID-2", "WORKER-1", "virtual_agent", IdentityStatus.ACTIVE),
            ),
        )
        with self.assertRaises(AgentWorkerIdentityDenied):
            provider.list_scopes("WORKER-1")

    def test_runner_revalidates_scope_and_runs_injected_recovery_worker(self):
        from tia.agents.incident_projection_recovery import TIAIncidentProjectionRecoveryWorker
        from tia.agents.incident_projection_scope import TIAIncidentProjectionRecoveryRunner

        second = Scope("GROUP-2", "COMPANY-2", "BUSINESS-2")
        class ScopeProvider:
            def list_scopes(self, worker_id): return (SCOPE, second)
            def is_currently_authorized(self, worker_id, scope): return scope == SCOPE
        cases = CaseRepository(())
        recovery = TIAIncidentProjectionRecoveryWorker(
            cases=cases, context_resolver=ContextResolver(), invoker=Invoker(),
        )
        runner = TIAIncidentProjectionRecoveryRunner(
            scope_provider=ScopeProvider(), recovery_worker=recovery,
        )
        result = awaitable_result = asyncio.run(runner.run_once(worker_id="WORKER-1"))
        self.assertEqual(result.scope_count, 1)
        self.assertEqual(result.denied_scopes, 1)
        self.assertEqual(result.examined, 0)
        self.assertEqual(result.skipped, 1)
        self.assertEqual(cases.calls, [SCOPE])

    def test_task_worker_runs_recovery_after_the_bounded_task_batch_and_reports_metrics(self):
        from tia.agents.worker import TIAAgentTaskWorker

        events = []
        class Store:
            def claim(self, *, limit, now, worker_id):
                events.append(("claim", worker_id))
                return ()
        class RecoveryRunner:
            async def run_once(self, *, worker_id):
                events.append(("recovery", worker_id))
                return SimpleNamespace(
                    scope_count=2, examined=3, projected=1, failed=1, skipped=1,
                )
        worker = TIAAgentTaskWorker(
            Store(), authorizer=object(), executor=object(),
            incident_projection_recovery_runner=RecoveryRunner(),
        )
        result = asyncio.run(worker.run_once(worker_id="WORKER-1"))
        self.assertEqual(events, [("claim", "WORKER-1"), ("recovery", "WORKER-1")])
        self.assertEqual(result.incident_projection_scopes, 2)
        self.assertEqual(result.incident_projection_examined, 3)
        self.assertEqual(result.incident_projection_projected, 1)
        self.assertEqual(result.incident_projection_failed, 1)
        self.assertEqual(result.incident_projection_skipped, 1)

    def test_task_worker_requires_identity_before_claim_when_recovery_is_configured(self):
        from tia.agents.worker import TIAAgentTaskWorker
        class Store:
            def claim(self, **kwargs): raise AssertionError("must not claim without recovery identity")
        class RecoveryRunner:
            async def run_once(self, *, worker_id): return SimpleNamespace()
        worker = TIAAgentTaskWorker(
            Store(), authorizer=object(), executor=object(),
            incident_projection_recovery_runner=RecoveryRunner(),
        )
        with self.assertRaisesRegex(RuntimeError, "exact worker_id"):
            asyncio.run(worker.run_once())


if __name__ == "__main__":
    unittest.main()
