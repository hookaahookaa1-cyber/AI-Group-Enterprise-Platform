import asyncio
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from tia.agents.contracts import AgentTaskEnvelope, AgentTaskResult, AgentTaskStatus
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from tia.agents.execution import (
    AgentActorProvenance,
    AgentAuthorizationResult,
    AgentExecutionDenied,
    AgentExecutionService,
    AgentExecutionTimeout,
)


class FakeAuthorizer:
    def __init__(self, granted):
        self.granted = frozenset(granted)

    async def authorize(self, task, role):
        return self.granted


class StaticLeaseValidator:
    def __init__(self, current=True):
        self.current = current

    def is_lease_current(self, task_id, fencing_generation, *, now=None):
        return self.current

    def is_attempt_current(self, task_id, worker_id, attempt_id, fencing_generation, *, now=None):
        return self.current


class SequenceLeaseValidator:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)

    def is_lease_current(self, task_id, fencing_generation, *, now=None):
        return self.outcomes.pop(0) if self.outcomes else False

    def is_attempt_current(self, task_id, worker_id, attempt_id, fencing_generation, *, now=None):
        return self.outcomes.pop(0) if self.outcomes else False


class WorkerAuthorizer(FakeAuthorizer):
    def __init__(self, granted):
        super().__init__(granted)
        self.worker_ids = []

    async def authorize_for_worker(self, task, role, worker_id):
        self.worker_ids.append(worker_id)
        return self.granted


class FakeExecutor:
    def __init__(self, *, delay=0, wrong_scope=False):
        self.delay = delay
        self.wrong_scope = wrong_scope
        self.context = None

    async def run(self, context):
        self.context = context
        if self.delay:
            await asyncio.sleep(self.delay)
        now = datetime.now(timezone.utc)
        scope = context.task.scope
        if self.wrong_scope:
            scope = Scope(scope.group_id, scope.company_id, "OTHER-BUSINESS")
        return AgentTaskResult(
            task_id=context.task.task_id,
            role_id=context.task.role_id,
            scope=scope,
            correlation_id=context.task.correlation_id,
            status=AgentTaskStatus.SUCCEEDED,
            output_contract=context.task.expected_output_contract,
            output_payload={"candidates": []},
            evidence_ids=("EVIDENCE-1",),
            warnings=(),
            started_at=now,
            finished_at=now,
        )


class AgentExecutionBoundaryTests(unittest.TestCase):
    def _task(self, *, deadline_seconds=60):
        now = datetime.now(timezone.utc)
        return AgentTaskEnvelope(
            task_id="TASK-EXEC-1",
            role_id="tia.agent.discovery",
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA"),
            correlation_id="corr-exec-1",
            request_id="REQ-1",
            input_contract="DiscoveryProfile",
            input_payload={"product": "fish oil"},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key="discover:REQ-1:1",
            created_at=now - timedelta(seconds=1),
            deadline_at=now + timedelta(seconds=deadline_seconds),
            requested_capabilities=("approved_source.search", "candidate.create"),
        )

    def test_executor_receives_only_exact_authorized_capabilities(self):
        task = self._task()
        executor = FakeExecutor()
        result = asyncio.run(AgentExecutionService().execute(
            task,
            authorizer=FakeAuthorizer({"approved_source.search", "candidate.create"}),
            executor=executor,
        ))
        self.assertEqual(result.status, AgentTaskStatus.SUCCEEDED)
        self.assertEqual(executor.context.authorized_capabilities, frozenset(task.requested_capabilities))

    def test_missing_capability_grant_blocks_execution(self):
        task = self._task()
        executor = FakeExecutor()
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(AgentExecutionService().execute(
                task,
                authorizer=FakeAuthorizer({"approved_source.search"}),
                executor=executor,
            ))
        self.assertIsNone(executor.context)

    def test_grant_outside_role_profile_blocks_execution(self):
        task = self._task()
        executor = FakeExecutor()
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(AgentExecutionService().execute(
                task,
                authorizer=FakeAuthorizer({"approved_source.search", "candidate.create", "outreach.send"}),
                executor=executor,
            ))
        self.assertIsNone(executor.context)

    def test_execution_context_receives_fencing_generation_and_validator(self):
        task = self._task()
        executor = FakeExecutor()
        validator = StaticLeaseValidator()
        asyncio.run(AgentExecutionService().execute(
            task,
            authorizer=FakeAuthorizer(task.requested_capabilities),
            executor=executor,
            fencing_generation=9,
            lease_validator=validator,
        ))
        self.assertEqual(executor.context.fencing_generation, 9)
        self.assertIs(executor.context.lease_validator, validator)

    def test_execution_rejects_invalid_lease_validator_contract(self):
        task = self._task()
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(AgentExecutionService().execute(
                task, authorizer=FakeAuthorizer(task.requested_capabilities),
                executor=FakeExecutor(), fencing_generation=1, lease_validator=object(),
            ))

    def test_execution_rejects_incomplete_fencing_context(self):
        task = self._task()
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(AgentExecutionService().execute(
                task,
                authorizer=FakeAuthorizer(task.requested_capabilities),
                executor=FakeExecutor(),
                fencing_generation=1,
            ))

    def test_role_only_execution_does_not_claim_typed_worker_actor_provenance(self):
        task = self._task()
        executor = FakeExecutor()
        asyncio.run(AgentExecutionService().execute(
            task, authorizer=FakeAuthorizer(task.requested_capabilities),
            executor=executor,
        ))
        self.assertIsNone(executor.context.actor_provenance)
        self.assertFalse(executor.context.worker_identity_verified)

    def test_policy_bound_execution_requires_primary_worker_and_attempt_identity(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        task = replace(self._task(), execution_policy=policy)
        executor, authorizer = FakeExecutor(), WorkerAuthorizer(task.requested_capabilities)
        asyncio.run(AgentExecutionService().execute(
            task, authorizer=authorizer, executor=executor,
            worker_id="EMP-PRIMARY", attempt_id="attempt-1",
            fencing_generation=1, lease_validator=StaticLeaseValidator(),
        ))
        self.assertEqual(authorizer.worker_ids, ["EMP-PRIMARY"])
        self.assertEqual(executor.context.worker_id, "EMP-PRIMARY")
        self.assertEqual(executor.context.attempt_id, "attempt-1")

    def test_policy_bound_execution_rejects_mismatched_foundation_actor_provenance(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=("tia.agent.discovery",),
        )
        task = replace(self._task(), execution_policy=policy)

        class MismatchedProvenanceAuthorizer(WorkerAuthorizer):
            async def authorize_for_worker_with_provenance(self, task, role, worker_id):
                proof = AgentActorProvenance(
                    principal_id="PRINCIPAL-OTHER",
                    principal_type="virtual_agent",
                    employee_id="EMP-OTHER",
                    worker_id="EMP-OTHER",
                    role_id=role.role_id,
                    scope=task.scope,
                    authenticated_at=datetime.now(timezone.utc),
                )
                return AgentAuthorizationResult(self.granted, proof)

        executor = FakeExecutor()
        with self.assertRaisesRegex(AgentExecutionDenied, "actor provenance"):
            asyncio.run(AgentExecutionService().execute(
                task, authorizer=MismatchedProvenanceAuthorizer(task.requested_capabilities),
                executor=executor, worker_id="EMP-PRIMARY", attempt_id="attempt-1",
                fencing_generation=1, lease_validator=StaticLeaseValidator(),
            ))
        self.assertIsNone(executor.context)

    def test_policy_bound_execution_rejects_missing_or_unapproved_worker_identity(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",),
        )
        task = replace(self._task(), execution_policy=policy)
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(AgentExecutionService().execute(
                task, authorizer=FakeAuthorizer(task.requested_capabilities),
                executor=FakeExecutor(), fencing_generation=1, lease_validator=StaticLeaseValidator(),
            ))
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(AgentExecutionService().execute(
                task, authorizer=WorkerAuthorizer(task.requested_capabilities),
                executor=FakeExecutor(), worker_id="EMP-UNAPPROVED", attempt_id="attempt-2",
                fencing_generation=1, lease_validator=StaticLeaseValidator(),
            ))

    def test_policy_bound_execution_accepts_approved_alternate_with_exact_attempt(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=("tia.agent.discovery",),
        )
        task = replace(self._task(), execution_policy=policy)
        executor, authorizer = FakeExecutor(), WorkerAuthorizer(task.requested_capabilities)
        asyncio.run(AgentExecutionService().execute(
            task, authorizer=authorizer, executor=executor,
            worker_id="EMP-ALTERNATE", attempt_id="alternate-attempt-1",
            fencing_generation=1, lease_validator=StaticLeaseValidator(),
        ))
        self.assertEqual(authorizer.worker_ids, ["EMP-ALTERNATE"])
        self.assertEqual(executor.context.worker_id, "EMP-ALTERNATE")
        self.assertEqual(executor.context.attempt_id, "alternate-attempt-1")

    def test_policy_bound_execution_requires_exact_attempt_validator(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=("tia.agent.discovery",),
        )
        task = replace(self._task(), execution_policy=policy)
        class LegacyLeaseValidator:
            def is_lease_current(self, task_id, fencing_generation, *, now=None):
                return True
        with self.assertRaisesRegex(AgentExecutionDenied, "exact worker/attempt"):
            asyncio.run(AgentExecutionService().execute(
                task, authorizer=WorkerAuthorizer(task.requested_capabilities),
                executor=FakeExecutor(), worker_id="EMP-PRIMARY", attempt_id="attempt-1",
                fencing_generation=1, lease_validator=LegacyLeaseValidator(),
            ))

    def test_stale_worker_attempt_is_rejected_before_foundation_authorization(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=("tia.agent.discovery",),
        )
        task = replace(self._task(), execution_policy=policy)
        authorizer, executor = WorkerAuthorizer(task.requested_capabilities), FakeExecutor()
        with self.assertRaisesRegex(AgentExecutionDenied, "worker/attempt lease is stale"):
            asyncio.run(AgentExecutionService().execute(
                task, authorizer=authorizer, executor=executor,
                worker_id="EMP-PRIMARY", attempt_id="stale-attempt",
                fencing_generation=1, lease_validator=SequenceLeaseValidator([False]),
            ))
        self.assertEqual(authorizer.worker_ids, [])
        self.assertIsNone(executor.context)

    def test_stale_lease_after_authorization_blocks_executor_entry(self):
        task = self._task()
        executor = FakeExecutor()
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(AgentExecutionService().execute(
                task, authorizer=FakeAuthorizer(task.requested_capabilities),
                executor=executor, fencing_generation=1,
                lease_validator=SequenceLeaseValidator([True, False]),
            ))
        self.assertIsNone(executor.context)

    def test_policy_bound_execution_requires_live_lease_fence(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=("tia.agent.discovery",),
        )
        task = replace(self._task(), execution_policy=policy)
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(AgentExecutionService().execute(
                task, authorizer=WorkerAuthorizer(task.requested_capabilities),
                executor=FakeExecutor(), worker_id="EMP-PRIMARY", attempt_id="attempt-no-fence",
            ))

    def test_ungoverned_task_rejects_worker_identity(self):
        task = self._task()
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(AgentExecutionService().execute(
                task, authorizer=FakeAuthorizer(task.requested_capabilities),
                executor=FakeExecutor(), worker_id="EMP-PRIMARY", attempt_id="attempt-3",
            ))

    def test_execution_rejects_cross_business_result(self):
        task = self._task()
        with self.assertRaises(ValueError):
            asyncio.run(AgentExecutionService().execute(
                task,
                authorizer=FakeAuthorizer(task.requested_capabilities),
                executor=FakeExecutor(wrong_scope=True),
            ))

    def test_execution_is_bounded_by_task_deadline(self):
        task = self._task(deadline_seconds=0.02)
        with self.assertRaises(AgentExecutionTimeout):
            asyncio.run(AgentExecutionService().execute(
                task,
                authorizer=FakeAuthorizer(task.requested_capabilities),
                executor=FakeExecutor(delay=0.1),
            ))


if __name__ == "__main__":
    unittest.main()
