import sqlite3
import unittest
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from tia.agents.contracts import AgentTaskEnvelope, AgentTaskResult, AgentTaskStatus
from tia.agents.task_store import (
    AgentTaskConflict, AgentTaskLeaseError, SQLiteAgentTaskStore, StoredTaskState,
)
from tia.agents.recovery import (
    AgentEffectClass, AgentExecutionPolicy, AgentFailureClass, AgentWorkerCandidate,
)


class SQLiteAgentTaskStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = SQLiteAgentTaskStore(self.db, lease_seconds=10, max_attempts=2)
        self.now = datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)
        self.task = AgentTaskEnvelope(
            task_id="TASK-1", role_id="tia.agent.discovery",
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA"),
            correlation_id="corr-1", request_id="REQ-1",
            input_contract="DiscoveryProfile", input_payload={"product": "fish oil"},
            expected_output_contract="SourcedCandidateSet", idempotency_key="discover:REQ-1",
            created_at=self.now, deadline_at=self.now + timedelta(minutes=5),
            requested_capabilities=("approved_source.search",),
        )

    def tearDown(self):
        self.db.close()

    def _result(self):
        return AgentTaskResult(
            task_id=self.task.task_id, role_id=self.task.role_id, scope=self.task.scope,
            correlation_id=self.task.correlation_id, status=AgentTaskStatus.SUCCEEDED,
            output_contract=self.task.expected_output_contract, output_payload={"candidates": []},
            evidence_ids=("EVID-1",), warnings=(),
            started_at=self.now, finished_at=self.now + timedelta(seconds=1),
            usage_metadata={"input_tokens": 10},
        )

    def test_enqueue_is_idempotent_for_identical_task(self):
        self.assertTrue(self.store.enqueue(self.task, now=self.now))
        self.assertFalse(self.store.enqueue(self.task, now=self.now))
        self.assertEqual(self.store.get("TASK-1").state, StoredTaskState.PENDING)

    def test_idempotency_key_cannot_be_reused_for_different_payload(self):
        self.store.enqueue(self.task, now=self.now)
        changed = AgentTaskEnvelope(
            task_id="TASK-2", role_id=self.task.role_id, scope=self.task.scope,
            correlation_id=self.task.correlation_id, request_id=self.task.request_id,
            input_contract=self.task.input_contract, input_payload={"product": "other"},
            expected_output_contract=self.task.expected_output_contract,
            idempotency_key=self.task.idempotency_key, created_at=self.task.created_at,
            deadline_at=self.task.deadline_at,
            requested_capabilities=self.task.requested_capabilities,
        )
        with self.assertRaises(AgentTaskConflict):
            self.store.enqueue(changed, now=self.now)

    def test_claim_and_complete_persist_validated_result(self):
        self.store.enqueue(self.task, now=self.now)
        lease = self.store.claim(now=self.now)[0]
        self.assertEqual(lease.attempts, 1)
        self.store.complete(self.task.task_id, lease.claim_token, self._result(), now=self.now + timedelta(seconds=2))
        stored = self.store.get(self.task.task_id)
        self.assertEqual(stored.state, StoredTaskState.SUCCEEDED)
        self.assertEqual(stored.result.output_payload["candidates"], [])
        self.assertEqual(stored.result.usage_metadata["input_tokens"], 10)

    def test_live_lease_can_be_renewed_but_expired_lease_cannot(self):
        self.store.enqueue(self.task, now=self.now)
        lease = self.store.claim(now=self.now)[0]
        renewed = self.store.renew(
            self.task.task_id, lease.claim_token,
            now=self.now + timedelta(seconds=5),
        )
        self.assertEqual(renewed, self.now + timedelta(seconds=15))
        with self.assertRaises(AgentTaskLeaseError):
            self.store.renew(
                self.task.task_id, lease.claim_token,
                now=self.now + timedelta(seconds=16),
            )

    def test_cross_business_result_is_rejected(self):
        self.store.enqueue(self.task, now=self.now)
        lease = self.store.claim(now=self.now)[0]
        bad = AgentTaskResult(
            task_id=self.task.task_id, role_id=self.task.role_id,
            scope=Scope("GROUP-1", "COMPANY-1", "OTHER-BUSINESS"),
            correlation_id=self.task.correlation_id, status=AgentTaskStatus.SUCCEEDED,
            output_contract=self.task.expected_output_contract, output_payload={"candidates": []},
            evidence_ids=("EVID-1",), warnings=(), started_at=self.now,
            finished_at=self.now + timedelta(seconds=1),
        )
        with self.assertRaises(ValueError):
            self.store.complete(self.task.task_id, lease.claim_token, bad, now=self.now + timedelta(seconds=1))
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.IN_PROGRESS)

    def test_expired_lease_is_reclaimed_without_duplicate_active_owner(self):
        self.store.enqueue(self.task, now=self.now)
        first = self.store.claim(now=self.now)[0]
        second = self.store.claim(now=self.now + timedelta(seconds=11))[0]
        self.assertNotEqual(first.claim_token, second.claim_token)
        with self.assertRaises(AgentTaskLeaseError):
            self.store.complete(self.task.task_id, first.claim_token, self._result(), now=self.now + timedelta(seconds=12))

    def test_policy_bound_claim_requires_primary_identity_and_retries_same_worker(self):
        policy = AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",),
            max_same_worker_retries=1,
            max_failovers=1,
        )
        governed_task = AgentTaskEnvelope(
            task_id=self.task.task_id, role_id=self.task.role_id, scope=self.task.scope,
            correlation_id=self.task.correlation_id, request_id=self.task.request_id,
            input_contract=self.task.input_contract, input_payload=dict(self.task.input_payload),
            expected_output_contract=self.task.expected_output_contract,
            idempotency_key=self.task.idempotency_key, created_at=self.task.created_at,
            deadline_at=self.task.deadline_at,
            requested_capabilities=self.task.requested_capabilities,
            execution_policy=policy,
        )
        self.store.enqueue(governed_task, now=self.now)
        self.assertEqual(self.store.claim(now=self.now), ())
        self.assertEqual(self.store.claim(now=self.now, worker_id="EMP-ALTERNATE"), ())

        first = self.store.claim(now=self.now, worker_id="EMP-PRIMARY")[0]
        self.assertEqual(first.worker_id, "EMP-PRIMARY")
        self.assertEqual(self.store.get(self.task.task_id).task.execution_policy, policy)

        second = self.store.claim(now=self.now + timedelta(seconds=11), worker_id="EMP-ALTERNATE")
        self.assertEqual(second, ())
        retry = self.store.claim(now=self.now + timedelta(seconds=11), worker_id="EMP-PRIMARY")[0]
        self.assertEqual(retry.worker_id, "EMP-PRIMARY")
        attempts = self.store.get_attempts(self.task.task_id)
        self.assertEqual([item.worker_id for item in attempts], ["EMP-PRIMARY", "EMP-PRIMARY"])

    def test_failover_requires_eligible_alternate_and_claims_same_task_as_alternate(self):
        policy = AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",),
            max_same_worker_retries=1,
            max_failovers=1,
        )
        governed_task = AgentTaskEnvelope(
            task_id=self.task.task_id, role_id=self.task.role_id, scope=self.task.scope,
            correlation_id=self.task.correlation_id, request_id=self.task.request_id,
            input_contract=self.task.input_contract, input_payload=dict(self.task.input_payload),
            expected_output_contract=self.task.expected_output_contract,
            idempotency_key=self.task.idempotency_key, created_at=self.task.created_at,
            deadline_at=self.task.deadline_at,
            requested_capabilities=self.task.requested_capabilities,
            execution_policy=policy,
        )
        self.store.enqueue(governed_task, now=self.now)
        primary = self.store.claim(now=self.now, worker_id="EMP-PRIMARY")[0]
        alternate = AgentWorkerCandidate(
            worker_id="EMP-ALTERNATE", role_id=self.task.role_id, scope=self.task.scope,
            principal_kind="virtual_agent",
            verified_capabilities=frozenset(self.task.requested_capabilities),
            identity_active=True, capability_evidence_current=True,
            concurrency_available=True,
        )
        self.assertEqual(
            self.store.failover(
                self.task.task_id, primary.claim_token, alternate,
                failure_class=AgentFailureClass.WORKER_UNAVAILABLE,
                now=self.now + timedelta(seconds=1),
                fencing_generation=primary.fencing_generation,
            ),
            StoredTaskState.PENDING,
        )
        self.assertEqual(self.store.get(self.task.task_id).failover_count, 1)
        self.assertEqual(
            self.store.get_attempts(self.task.task_id)[0].state, "FAILED_OVER",
        )
        self.assertEqual(
            self.store.claim(now=self.now + timedelta(seconds=2), worker_id="EMP-PRIMARY"),
            (),
        )
        recovered = self.store.claim(now=self.now + timedelta(seconds=2), worker_id="EMP-ALTERNATE")[0]
        self.assertEqual(recovered.worker_id, "EMP-ALTERNATE")

    def test_expired_non_idempotent_task_requires_reconciliation_not_replay(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",),
            max_same_worker_retries=2, max_failovers=1,
            effect_class=AgentEffectClass.EXTERNAL_NON_IDEMPOTENT,
        )
        governed_task = AgentTaskEnvelope(
            task_id=self.task.task_id, role_id=self.task.role_id, scope=self.task.scope,
            correlation_id=self.task.correlation_id, request_id=self.task.request_id,
            input_contract=self.task.input_contract, input_payload=dict(self.task.input_payload),
            expected_output_contract=self.task.expected_output_contract,
            idempotency_key=self.task.idempotency_key, created_at=self.task.created_at,
            deadline_at=self.task.deadline_at,
            requested_capabilities=self.task.requested_capabilities,
            execution_policy=policy,
        )
        self.store.enqueue(governed_task, now=self.now)
        lease = self.store.claim(now=self.now, worker_id="EMP-PRIMARY")[0]
        self.assertTrue(
            self.store.mark_expired_needs_review(
                self.task.task_id, now=self.now + timedelta(seconds=11),
            )
        )
        stored = self.store.get(self.task.task_id)
        self.assertEqual(stored.state, StoredTaskState.RECONCILIATION_REQUIRED)
        self.assertEqual(
            self.store.get_attempts(self.task.task_id)[0].state,
            StoredTaskState.RECONCILIATION_REQUIRED.value,
        )
        self.assertEqual(
            self.store.claim(now=self.now + timedelta(seconds=12), worker_id="EMP-PRIMARY"),
            (),
        )

    def test_policy_bounds_same_worker_retries(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",),
            max_same_worker_retries=1, max_failovers=1,
        )
        governed_task = AgentTaskEnvelope(
            task_id=self.task.task_id, role_id=self.task.role_id, scope=self.task.scope,
            correlation_id=self.task.correlation_id, request_id=self.task.request_id,
            input_contract=self.task.input_contract, input_payload=dict(self.task.input_payload),
            expected_output_contract=self.task.expected_output_contract,
            idempotency_key=self.task.idempotency_key, created_at=self.task.created_at,
            deadline_at=self.task.deadline_at,
            requested_capabilities=self.task.requested_capabilities,
            execution_policy=policy,
        )
        self.store.enqueue(governed_task, now=self.now)
        first = self.store.claim(now=self.now, worker_id="EMP-PRIMARY")[0]
        self.assertEqual(
            self.store.retry(
                self.task.task_id, first.claim_token, error_code="TRANSIENT",
                now=self.now + timedelta(seconds=1),
                fencing_generation=first.fencing_generation,
            ),
            StoredTaskState.PENDING,
        )
        second = self.store.claim(now=self.now + timedelta(seconds=1), worker_id="EMP-PRIMARY")[0]
        self.assertEqual(
            self.store.retry(
                self.task.task_id, second.claim_token, error_code="TRANSIENT",
                now=self.now + timedelta(seconds=2),
                fencing_generation=second.fencing_generation,
            ),
            StoredTaskState.DEAD_LETTER,
        )

    def test_failover_rejects_ineligible_candidate_and_non_failover_failure(self):
        policy = AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",),
            max_failovers=1,
        )
        governed_task = AgentTaskEnvelope(
            task_id=self.task.task_id, role_id=self.task.role_id, scope=self.task.scope,
            correlation_id=self.task.correlation_id, request_id=self.task.request_id,
            input_contract=self.task.input_contract, input_payload=dict(self.task.input_payload),
            expected_output_contract=self.task.expected_output_contract,
            idempotency_key=self.task.idempotency_key, created_at=self.task.created_at,
            deadline_at=self.task.deadline_at,
            requested_capabilities=self.task.requested_capabilities,
            execution_policy=policy,
        )
        self.store.enqueue(governed_task, now=self.now)
        primary = self.store.claim(now=self.now, worker_id="EMP-PRIMARY")[0]
        invalid = AgentWorkerCandidate(
            worker_id="EMP-ALTERNATE", role_id=self.task.role_id,
            scope=Scope("GROUP-OTHER", "COMPANY-1", "BUSINESS-TIA"),
            principal_kind="virtual_agent",
            verified_capabilities=frozenset(self.task.requested_capabilities),
            identity_active=True, capability_evidence_current=True,
            concurrency_available=True,
        )
        with self.assertRaises(AgentTaskLeaseError):
            self.store.failover(
                self.task.task_id, primary.claim_token, invalid,
                failure_class=AgentFailureClass.WORKER_UNAVAILABLE,
                now=self.now + timedelta(seconds=1),
                fencing_generation=primary.fencing_generation,
            )
        with self.assertRaises(AgentTaskLeaseError):
            self.store.failover(
                self.task.task_id, primary.claim_token, invalid,
                failure_class=AgentFailureClass.FOUNDATION_PERMISSION,
                now=self.now + timedelta(seconds=1),
                fencing_generation=primary.fencing_generation,
            )
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.IN_PROGRESS)

    def test_fencing_generation_increments_and_attempt_history_is_durable(self):
        self.store.enqueue(self.task, now=self.now)
        first = self.store.claim(now=self.now)[0]
        self.assertEqual(first.fencing_generation, 1)
        self.assertEqual(len(self.store.get_attempts(self.task.task_id)), 1)
        self.assertEqual(self.store.get_attempts(self.task.task_id)[0].attempt_id, first.attempt_id)

        second = self.store.claim(now=self.now + timedelta(seconds=11))[0]
        self.assertEqual(second.fencing_generation, 2)
        attempts = self.store.get_attempts(self.task.task_id)
        self.assertEqual([item.fencing_generation for item in attempts], [1, 2])
        self.assertEqual(attempts[0].state, "LEASE_EXPIRED")
        self.assertEqual(attempts[1].state, "IN_PROGRESS")

    def test_stale_fencing_generation_cannot_renew_or_complete_reclaimed_task(self):
        self.store.enqueue(self.task, now=self.now)
        first = self.store.claim(now=self.now)[0]
        second = self.store.claim(now=self.now + timedelta(seconds=11))[0]
        with self.assertRaises(AgentTaskLeaseError):
            self.store.renew(
                self.task.task_id, second.claim_token,
                now=self.now + timedelta(seconds=12),
                fencing_generation=first.fencing_generation,
            )
        with self.assertRaises(AgentTaskLeaseError):
            self.store.complete(
                self.task.task_id, second.claim_token, self._result(),
                now=self.now + timedelta(seconds=12),
                fencing_generation=first.fencing_generation,
            )
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.IN_PROGRESS)

    def test_retry_is_bounded_and_dead_letters_after_max_attempts(self):
        self.store.enqueue(self.task, now=self.now)
        first = self.store.claim(now=self.now)[0]
        self.assertEqual(self.store.retry(self.task.task_id, first.claim_token, error_code="MODEL_TIMEOUT", now=self.now + timedelta(seconds=1)), StoredTaskState.PENDING)
        second = self.store.claim(now=self.now + timedelta(seconds=1))[0]
        self.assertEqual(self.store.retry(self.task.task_id, second.claim_token, error_code="MODEL_TIMEOUT", now=self.now + timedelta(seconds=2)), StoredTaskState.DEAD_LETTER)
        stored = self.store.get(self.task.task_id)
        self.assertEqual(stored.attempts, 2)
        self.assertEqual(stored.last_error, "MODEL_TIMEOUT")

    def test_task_attempt_limit_caps_store_retry_policy(self):
        limited = AgentTaskEnvelope(
            task_id="TASK-LIMIT", role_id=self.task.role_id, scope=self.task.scope,
            correlation_id=self.task.correlation_id, request_id=self.task.request_id,
            input_contract=self.task.input_contract, input_payload=dict(self.task.input_payload),
            expected_output_contract=self.task.expected_output_contract,
            idempotency_key="limited-task", created_at=self.now,
            deadline_at=self.task.deadline_at, attempt_limit=1,
            requested_capabilities=self.task.requested_capabilities,
        )
        self.store.enqueue(limited, now=self.now)
        lease = self.store.claim(now=self.now)[0]
        self.assertEqual(self.store.retry(limited.task_id, lease.claim_token, error_code="FAILED", now=self.now + timedelta(seconds=1)), StoredTaskState.DEAD_LETTER)

    def test_expired_task_deadline_is_not_executed(self):
        self.store.enqueue(self.task, now=self.now)
        leases = self.store.claim(now=self.now + timedelta(minutes=6))
        self.assertEqual(leases, ())
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.DEAD_LETTER)


    def test_retry_rejects_expired_lease_and_stale_fencing_generation(self):
        self.store.enqueue(self.task, now=self.now)
        first = self.store.claim(now=self.now)[0]
        second = self.store.claim(now=self.now + timedelta(seconds=11))[0]

        with self.assertRaises(AgentTaskLeaseError):
            self.store.retry(
                self.task.task_id, second.claim_token, error_code="STALE_ATTEMPT",
                now=self.now + timedelta(seconds=12),
                fencing_generation=first.fencing_generation,
            )
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.IN_PROGRESS)

        with self.assertRaises(AgentTaskLeaseError):
            self.store.retry(
                self.task.task_id, second.claim_token, error_code="LEASE_EXPIRED",
                now=self.now + timedelta(seconds=22),
                fencing_generation=second.fencing_generation,
            )
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.IN_PROGRESS)


if __name__ == "__main__":
    unittest.main()
