import sqlite3
import unittest
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from tia.agents.contracts import AgentTaskEnvelope, AgentTaskResult, AgentTaskStatus
from tia.agents.recovery import (
    AgentEffectClass, AgentExecutionPolicy, AgentFailureClass, AgentWorkerCandidate,
)
from tia.agents.task_store import SQLiteAgentTaskStore, StoredTaskState
from tia.agents.worker import TIAAgentTaskWorker


class _WorkerBoundAuthorizer:
    def __init__(self):
        self.worker_ids = []

    async def authorize_for_worker(self, task, role, worker_id):
        self.worker_ids.append(worker_id)
        return frozenset(task.requested_capabilities)


class _PrimaryUnavailableExecutor:
    async def run(self, context):
        if context.worker_id == "EMP-PRIMARY":
            raise RuntimeError("primary worker process unavailable")
        now = datetime.now(timezone.utc)
        return AgentTaskResult(
            task_id=context.task.task_id, role_id=context.task.role_id,
            scope=context.task.scope, correlation_id=context.task.correlation_id,
            status=AgentTaskStatus.SUCCEEDED,
            output_contract=context.task.expected_output_contract,
            output_payload={"candidates": ["candidate-1"]},
            evidence_ids=("EVID-1",), warnings=(),
            started_at=now, finished_at=now + timedelta(seconds=1),
        )


class TIAAgentWorkerFailoverTests(unittest.IsolatedAsyncioTestCase):
    async def test_expired_primary_lease_is_recovered_by_alternate_worker(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        now = datetime.now(timezone.utc)
        scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",), max_same_worker_retries=1,
            max_failovers=1, retry_backoff_seconds=(0,),
        )
        task = AgentTaskEnvelope(
            task_id="TASK-EXPIRED-FAILOVER", role_id="tia.agent.discovery", scope=scope,
            correlation_id="CORR-EXPIRED", request_id="REQ-EXPIRED",
            input_contract="DiscoveryProfile", input_payload={"product": "fish oil"},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key="discover:EXPIRED",
            created_at=now, deadline_at=now + timedelta(minutes=5),
            requested_capabilities=("approved_source.search",), execution_policy=policy,
        )
        store = SQLiteAgentTaskStore(db, lease_seconds=1, max_attempts=3)
        store.enqueue(task, now=now)
        primary_lease = store.claim(now=now, worker_id="EMP-PRIMARY")[0]
        self.assertEqual(primary_lease.worker_id, "EMP-PRIMARY")
        alternate = AgentWorkerCandidate(
            worker_id="EMP-ALTERNATE", role_id=task.role_id, scope=scope,
            principal_kind="virtual_agent",
            verified_capabilities=frozenset(task.requested_capabilities),
            identity_active=True, capability_evidence_current=True,
            concurrency_available=True,
        )
        authorizer = _WorkerBoundAuthorizer()
        worker = TIAAgentTaskWorker(
            store, authorizer=authorizer, executor=_PrimaryUnavailableExecutor(),
            clock=lambda: now + timedelta(seconds=2),
            alternate_candidate_resolver=lambda queued_task, failed_worker: alternate,
        )
        recovered = await worker.run_once(worker_id="EMP-ALTERNATE")
        self.assertEqual(recovered.succeeded, 1)
        self.assertEqual(store.get(task.task_id).failover_count, 1)
        self.assertEqual(
            [attempt.worker_id for attempt in store.get_attempts(task.task_id)],
            ["EMP-PRIMARY", "EMP-ALTERNATE"],
        )
        self.assertEqual(
            store.get_attempts(task.task_id)[0].state, "LEASE_EXPIRED",
        )

    async def test_unknown_non_idempotent_effect_stops_for_reconciliation(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        now = datetime.now(timezone.utc)
        scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA")
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",), max_same_worker_retries=1,
            max_failovers=1, retry_backoff_seconds=(0,),
            effect_class=AgentEffectClass.EXTERNAL_NON_IDEMPOTENT,
        )
        task = AgentTaskEnvelope(
            task_id="TASK-UNKNOWN-EFFECT", role_id="tia.agent.discovery", scope=scope,
            correlation_id="CORR-UNKNOWN", request_id="REQ-UNKNOWN",
            input_contract="DiscoveryProfile", input_payload={"product": "fish oil"},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key="discover:UNKNOWN",
            created_at=now, deadline_at=now + timedelta(minutes=5),
            requested_capabilities=("approved_source.search",), execution_policy=policy,
        )
        store = SQLiteAgentTaskStore(db, lease_seconds=30, max_attempts=3)
        store.enqueue(task, now=now)
        alternate = AgentWorkerCandidate(
            worker_id="EMP-ALTERNATE", role_id=task.role_id, scope=scope,
            principal_kind="virtual_agent",
            verified_capabilities=frozenset(task.requested_capabilities),
            identity_active=True, capability_evidence_current=True,
            concurrency_available=True,
        )
        worker = TIAAgentTaskWorker(
            store, authorizer=_WorkerBoundAuthorizer(),
            executor=_PrimaryUnavailableExecutor(),
            failure_classifier=lambda exc: AgentFailureClass.EXTERNAL_EFFECT_UNKNOWN,
            alternate_candidate_resolver=lambda queued_task, failed_worker: alternate,
        )
        result = await worker.run_once(worker_id="EMP-PRIMARY")
        self.assertEqual(result.needs_review, 1)
        self.assertEqual(result.failed_over, 0)
        self.assertEqual(
            store.get(task.task_id).state, StoredTaskState.RECONCILIATION_REQUIRED,
        )

    async def test_worker_unavailable_fails_over_to_qualified_alternate(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        now = datetime.now(timezone.utc)
        scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA")
        policy = AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",),
            max_same_worker_retries=1,
            max_failovers=1, retry_backoff_seconds=(0,),
        )
        task = AgentTaskEnvelope(
            task_id="TASK-FAILOVER", role_id="tia.agent.discovery", scope=scope,
            correlation_id="CORR-FAILOVER", request_id="REQ-FAILOVER",
            input_contract="DiscoveryProfile", input_payload={"product": "fish oil"},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key="discover:FAILOVER",
            created_at=now, deadline_at=now + timedelta(minutes=5),
            requested_capabilities=("approved_source.search",),
            execution_policy=policy,
        )
        store = SQLiteAgentTaskStore(db, lease_seconds=30, max_attempts=3)
        store.enqueue(task, now=now)
        alternate = AgentWorkerCandidate(
            worker_id="EMP-ALTERNATE", role_id=task.role_id, scope=scope,
            principal_kind="virtual_agent",
            verified_capabilities=frozenset(task.requested_capabilities),
            identity_active=True, capability_evidence_current=True,
            concurrency_available=True,
        )
        authorizer = _WorkerBoundAuthorizer()
        worker = TIAAgentTaskWorker(
            store, authorizer=authorizer, executor=_PrimaryUnavailableExecutor(),
            failure_classifier=lambda exc: AgentFailureClass.WORKER_UNAVAILABLE,
            alternate_candidate_resolver=lambda queued_task, failed_worker: alternate,
        )

        first = await worker.run_once(worker_id="EMP-PRIMARY")
        self.assertEqual(first.failed_over, 1)
        self.assertEqual(first.succeeded, 0)
        self.assertEqual(store.get(task.task_id).state, StoredTaskState.PENDING)
        self.assertEqual(store.get(task.task_id).failover_count, 1)

        second = await worker.run_once(worker_id="EMP-ALTERNATE")
        self.assertEqual(second.succeeded, 1)
        self.assertEqual(authorizer.worker_ids, ["EMP-PRIMARY", "EMP-ALTERNATE"])
        self.assertEqual(store.get(task.task_id).state, StoredTaskState.SUCCEEDED)
        self.assertEqual(
            [attempt.worker_id for attempt in store.get_attempts(task.task_id)],
            ["EMP-PRIMARY", "EMP-ALTERNATE"],
        )


if __name__ == "__main__":
    unittest.main()
