import asyncio
import sqlite3
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from tia.agents.contracts import AgentTaskEnvelope, AgentTaskResult, AgentTaskStatus
from tia.agents.execution import AgentExecutionDeferred, AgentExecutionDenied, AgentWorkerIdentityDenied
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from tia.agents.task_store import SQLiteAgentTaskStore, StoredTaskState
from tia.agents.worker import TIAAgentTaskWorker


class Authorizer:
    def __init__(self, *, denied=False):
        self.denied = denied
        self.calls = 0

    async def authorize(self, task, role):
        self.calls += 1
        if self.denied:
            raise AgentExecutionDenied("not authorized")
        return frozenset(task.requested_capabilities)


class WorkerBoundAuthorizer:
    def __init__(self):
        self.worker_ids = []

    async def authorize(self, task, role):
        raise AssertionError("policy-bound tasks must not use role-only authorization")

    async def authorize_for_worker(self, task, role, worker_id):
        self.worker_ids.append(worker_id)
        return frozenset(task.requested_capabilities)


class DeferredExecutor:
    def __init__(self):
        self.calls = 0

    async def run(self, context):
        self.calls += 1
        raise AgentExecutionDeferred("worker-aware model usage audit is not ready")


class DeniedWorkerAuthorizer(WorkerBoundAuthorizer):
    async def authorize_for_worker(self, task, role, worker_id):
        self.worker_ids.append(worker_id)
        raise AgentWorkerIdentityDenied("worker credential mismatch")


class Executor:
    def __init__(self, *, fail=False):
        self.fail = fail
        self.calls = 0
        self.context = None

    async def run(self, context):
        self.context = context
        self.calls += 1
        if self.fail:
            raise TimeoutError("sensitive provider details")
        now = datetime.now(timezone.utc)
        return AgentTaskResult(
            task_id=context.task.task_id, role_id=context.task.role_id,
            scope=context.task.scope, correlation_id=context.task.correlation_id,
            status=AgentTaskStatus.SUCCEEDED,
            output_contract=context.task.expected_output_contract,
            output_payload={"candidates": []}, evidence_ids=("EVID-1",),
            warnings=(), started_at=now, finished_at=now,
        )


class TIAAgentTaskWorkerTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = SQLiteAgentTaskStore(self.db, lease_seconds=60, max_attempts=2)
        self.now = datetime.now(timezone.utc)
        self.task = AgentTaskEnvelope(
            task_id="WORKER-TASK-1", role_id="tia.agent.discovery",
            scope=Scope("G", "C", "B"), correlation_id="corr-worker",
            request_id="REQ-W", input_contract="DiscoveryProfile",
            input_payload={"product": "fish oil"},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key="worker:REQ-W", created_at=self.now,
            deadline_at=self.now + timedelta(minutes=5),
            requested_capabilities=("approved_source.search",),
        )
        self.store.enqueue(self.task, now=self.now)

    def tearDown(self):
        self.db.close()

    def test_worker_uses_restart_stable_supervisor_intent_source(self):
        class IntentStore:
            lease_seconds = 30

            def __init__(self):
                self.calls = []

            def get_or_create_supervisor_claim_intent(self, supervisor_id, *, worker_id, now):
                self.calls.append(("resolve", supervisor_id, worker_id))
                return "stable-intent-id"

            def prepare_claim_intent(self, claim_intent_id, *, worker_id, now):
                self.calls.append(("prepare", claim_intent_id, worker_id))
                return "PENDING"

            def claim(self, *, limit, now, worker_id, claim_intent_id):
                self.calls.append(("claim", limit, worker_id, claim_intent_id))
                return ()

        store = IntentStore()
        worker = TIAAgentTaskWorker(store, authorizer=Authorizer(), executor=Executor())
        result = asyncio.run(worker.run_once(
            worker_id="EMP-SUPERVISOR",
            supervisor_id="supervisor-stable",
            now=self.now,
        ))
        self.assertEqual(result.claimed, 0)
        self.assertEqual(store.calls, [
            ("resolve", "supervisor-stable", "EMP-SUPERVISOR"),
            ("prepare", "stable-intent-id", "EMP-SUPERVISOR"),
            ("claim", 1, "EMP-SUPERVISOR", "stable-intent-id"),
        ])

    def test_worker_executes_and_persists_successful_result(self):
        authorizer, executor = Authorizer(), Executor()
        worker = TIAAgentTaskWorker(self.store, authorizer=authorizer, executor=executor)
        result = asyncio.run(worker.run_once(now=self.now))
        self.assertEqual((result.claimed, result.succeeded, result.retried), (1, 1, 0))
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.SUCCEEDED)
        self.assertEqual((authorizer.calls, executor.calls), (1, 1))

    def test_worker_propagates_fencing_generation_into_execution_context(self):
        executor = Executor()
        worker = TIAAgentTaskWorker(self.store, authorizer=Authorizer(), executor=executor)
        result = asyncio.run(worker.run_once(now=self.now))
        self.assertEqual(result.succeeded, 1)
        self.assertEqual(executor.context.fencing_generation, 1)
        self.assertIs(executor.context.lease_validator, self.store)
        self.assertFalse(self.store.is_lease_current(
            self.task.task_id, executor.context.fencing_generation,
        ))

    def test_policy_bound_worker_claim_and_foundation_authorization_use_primary_identity(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=(self.task.role_id,), max_same_worker_retries=1,
            max_failovers=1, retry_backoff_seconds=(5,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        task = replace(
            self.task, task_id="POLICY-WORKER-TASK", idempotency_key="policy-worker-task",
            execution_policy=policy,
        )
        self.store.enqueue(task, now=self.now)
        authorizer, executor = WorkerBoundAuthorizer(), Executor()
        worker = TIAAgentTaskWorker(self.store, authorizer=authorizer, executor=executor)
        result = asyncio.run(worker.run_once(worker_id="EMP-PRIMARY", now=self.now))
        self.assertEqual((result.claimed, result.succeeded), (1, 1))
        self.assertEqual(authorizer.worker_ids, ["EMP-PRIMARY"])
        self.assertEqual(executor.context.worker_id, "EMP-PRIMARY")
        self.assertTrue(executor.context.attempt_id)
        stored = self.store.get(task.task_id)
        self.assertEqual(stored.selected_worker_id, "EMP-PRIMARY")
        self.assertEqual(stored.last_attempt_id, executor.context.attempt_id)

    def test_worker_identity_denial_retries_without_entering_executor(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(self.task.role_id,),
        )
        task = replace(
            self.task, task_id="POLICY-WORKER-DENIED", idempotency_key="policy-worker-denied",
            execution_policy=policy,
        )
        self.store.enqueue(task, now=self.now)
        authorizer, executor = DeniedWorkerAuthorizer(), Executor()
        worker = TIAAgentTaskWorker(self.store, authorizer=authorizer, executor=executor)
        result = asyncio.run(worker.run_once(worker_id="EMP-PRIMARY", now=self.now, retry_delay_seconds=3))
        stored = self.store.get(task.task_id)
        self.assertEqual(result.retried, 1)
        self.assertEqual(stored.state, StoredTaskState.PENDING)
        self.assertEqual(stored.last_error, "WORKER_IDENTITY_DENIED")
        self.assertEqual(executor.calls, 0)

    def test_known_pre_effect_execution_deferral_retries_task_safely(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(self.task.role_id,),
        )
        task = replace(
            self.task, task_id="POLICY-WORKER-DEFERRED", idempotency_key="policy-worker-deferred",
            execution_policy=policy,
        )
        self.store.enqueue(task, now=self.now)
        executor = DeferredExecutor()
        worker = TIAAgentTaskWorker(
            self.store, authorizer=WorkerBoundAuthorizer(), executor=executor,
        )
        result = asyncio.run(worker.run_once(
            worker_id="EMP-PRIMARY", now=self.now, retry_delay_seconds=4,
        ))
        stored = self.store.get(task.task_id)
        self.assertEqual(result.retried, 1)
        self.assertEqual(stored.state, StoredTaskState.PENDING)
        self.assertEqual(stored.last_error, "EXECUTION_DEPENDENCY_NOT_READY")
        self.assertEqual(executor.calls, 1)

    def test_policy_bound_task_is_not_claimed_without_primary_worker_id(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=(self.task.role_id,),
        )
        task = replace(
            self.task, task_id="POLICY-WORKER-NO-ID", idempotency_key="policy-worker-no-id",
            execution_policy=policy,
        )
        self.store.enqueue(task, now=self.now)
        worker = TIAAgentTaskWorker(self.store, authorizer=Authorizer(), executor=Executor())
        result = asyncio.run(worker.run_once(now=self.now))
        self.assertEqual(result.claimed, 1)  # only the legacy, ungoverned task
        self.assertEqual(self.store.get(task.task_id).state, StoredTaskState.PENDING)

    def test_authorization_denial_dead_letters_without_running_executor(self):
        authorizer, executor = Authorizer(denied=True), Executor()
        worker = TIAAgentTaskWorker(self.store, authorizer=authorizer, executor=executor)
        result = asyncio.run(worker.run_once(now=self.now))
        stored = self.store.get(self.task.task_id)
        self.assertEqual(result.dead_lettered, 1)
        self.assertEqual(stored.state, StoredTaskState.DEAD_LETTER)
        self.assertEqual(stored.last_error, "AUTHORIZATION_DENIED")
        self.assertEqual(executor.calls, 0)

    def test_execution_timeout_requires_review_and_is_not_replayed(self):
        executor = Executor(fail=True)
        worker = TIAAgentTaskWorker(self.store, authorizer=Authorizer(), executor=executor)
        result = asyncio.run(worker.run_once(now=self.now, retry_delay_seconds=10))
        stored = self.store.get(self.task.task_id)
        self.assertEqual(result.needs_review, 1)
        self.assertEqual(result.retried, 0)
        self.assertEqual(stored.state, StoredTaskState.NEEDS_REVIEW)
        self.assertEqual(stored.last_error, "EXECUTION_TIMEOUT_OUTCOME_UNKNOWN")
        self.assertNotIn("sensitive", stored.last_error)
        later = asyncio.run(worker.run_once(now=self.now + timedelta(seconds=20)))
        self.assertEqual(later.claimed, 0)
        self.assertEqual(executor.calls, 1)

    def test_worker_renews_lease_during_long_running_execution(self):
        class SlowExecutor(Executor):
            async def run(self, context):
                self.calls += 1
                await asyncio.sleep(1.2)
                now = datetime.now(timezone.utc)
                return AgentTaskResult(
                    task_id=context.task.task_id, role_id=context.task.role_id,
                    scope=context.task.scope, correlation_id=context.task.correlation_id,
                    status=AgentTaskStatus.SUCCEEDED,
                    output_contract=context.task.expected_output_contract,
                    output_payload={"candidates": []}, evidence_ids=("EVID-1",),
                    warnings=(), started_at=now, finished_at=now,
                )

        self.store.lease_seconds = 1
        worker = TIAAgentTaskWorker(
            self.store, authorizer=Authorizer(), executor=SlowExecutor(),
        )
        result = asyncio.run(worker.run_once())
        self.assertEqual(result.succeeded, 1)
        self.assertEqual(result.lease_lost, 0)
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.SUCCEEDED)

    def test_execution_failure_is_not_retried_after_any_delay(self):
        executor = Executor(fail=True)
        worker = TIAAgentTaskWorker(self.store, authorizer=Authorizer(), executor=executor)
        asyncio.run(worker.run_once(now=self.now, retry_delay_seconds=10))
        result = asyncio.run(worker.run_once(now=self.now + timedelta(seconds=30)))
        self.assertEqual(result.claimed, 0)
        self.assertEqual(executor.calls, 1)


if __name__ == "__main__":
    unittest.main()
