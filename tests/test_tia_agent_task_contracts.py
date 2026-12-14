import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from tia.agents.model_routing import DataClassification
from tia.agents.contracts import (
    AgentTaskContractError,
    AgentTaskEnvelope,
    AgentTaskResult,
    AgentTaskStatus,
    validate_result_for_task,
)


class AgentTaskContractTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)
        self.scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA")
        self.task = AgentTaskEnvelope(
            task_id="TASK-1",
            role_id="tia.agent.discovery",
            scope=self.scope,
            correlation_id="corr-123",
            request_id="REQ-1",
            input_contract="DiscoveryProfile",
            input_payload={"product": "fish oil", "countries": ["Peru", "Morocco"]},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key="discovery:REQ-1:v1",
            created_at=self.now,
            deadline_at=self.now + timedelta(minutes=10),
            attempt_limit=3,
        )

    def _result(self, **changes):
        values = {
            "task_id": self.task.task_id,
            "role_id": self.task.role_id,
            "scope": self.scope,
            "correlation_id": self.task.correlation_id,
            "status": AgentTaskStatus.SUCCEEDED,
            "output_contract": "SourcedCandidateSet",
            "output_payload": {"candidates": []},
            "evidence_ids": ("EVID-1",),
            "warnings": (),
            "started_at": self.now,
            "finished_at": self.now + timedelta(seconds=5),
        }
        values.update(changes)
        return AgentTaskResult(**values)

    def test_valid_task_matches_registered_role_contracts(self):
        self.assertEqual(self.task.role_id, "tia.agent.discovery")
        self.assertEqual(self.task.input_contract, "DiscoveryProfile")
        self.assertEqual(self.task.expected_output_contract, "SourcedCandidateSet")
        self.assertEqual(self.task.attempt_limit, 3)
        self.assertEqual(self.task.data_classification, DataClassification.BUSINESS_CONFIDENTIAL)

    def test_task_classification_requires_typed_trusted_value(self):
        with self.assertRaises(AgentTaskContractError):
            replace(self.task, data_classification="internal")
        public_task = replace(self.task, data_classification=DataClassification.PUBLIC)
        self.assertEqual(public_task.data_classification, DataClassification.PUBLIC)

    def test_execution_policy_is_bound_to_task_and_role_allowlist(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=(self.task.role_id,), max_same_worker_retries=1,
            max_failovers=1, retry_backoff_seconds=(5, 10),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        task = replace(self.task, execution_policy=policy)
        self.assertIs(task.execution_policy, policy)
        wrong_role_policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(),
            allowed_role_ids=("tia.agent.verification",),
        )
        with self.assertRaises(AgentTaskContractError):
            replace(self.task, execution_policy=wrong_role_policy)

    def test_valid_result_matches_task_identity_scope_and_contract(self):
        result = self._result()
        self.assertIsNone(validate_result_for_task(self.task, result))

    def test_result_cannot_cross_business_scope(self):
        result = self._result(scope=Scope("GROUP-1", "COMPANY-1", "OTHER-BUSINESS"))
        with self.assertRaises(AgentTaskContractError):
            validate_result_for_task(self.task, result)

    def test_result_cannot_cross_role_or_correlation(self):
        with self.assertRaises(AgentTaskContractError):
            validate_result_for_task(self.task, self._result(role_id="tia.agent.verification"))
        with self.assertRaises(AgentTaskContractError):
            validate_result_for_task(self.task, self._result(correlation_id="other-correlation"))

    def test_task_rejects_contract_not_declared_for_role(self):
        with self.assertRaises(AgentTaskContractError):
            AgentTaskEnvelope(
                task_id="TASK-2", role_id="tia.agent.discovery", scope=self.scope,
                correlation_id="corr", request_id="REQ-1", input_contract="TradeRequest",
                input_payload={}, expected_output_contract="SourcedCandidateSet",
                idempotency_key="key-2", created_at=self.now,
                deadline_at=self.now + timedelta(minutes=1),
            )

    def test_task_requires_exact_business_scope_and_bounded_attempts(self):
        with self.assertRaises(AgentTaskContractError):
            AgentTaskEnvelope(
                task_id="TASK-2", role_id="tia.agent.discovery", scope=Scope("GROUP-1"),
                correlation_id="corr", request_id="REQ-1", input_contract="DiscoveryProfile",
                input_payload={}, expected_output_contract="SourcedCandidateSet",
                idempotency_key="key-2", created_at=self.now,
                deadline_at=self.now + timedelta(minutes=1),
            )
        with self.assertRaises(AgentTaskContractError):
            AgentTaskEnvelope(
                task_id="TASK-2", role_id="tia.agent.discovery", scope=self.scope,
                correlation_id="corr", request_id="REQ-1", input_contract="DiscoveryProfile",
                input_payload={}, expected_output_contract="SourcedCandidateSet",
                idempotency_key="key-2", created_at=self.now,
                deadline_at=self.now + timedelta(minutes=1), attempt_limit=11,
            )

    def test_task_rejects_naive_or_non_increasing_deadline(self):
        with self.assertRaises(AgentTaskContractError):
            AgentTaskEnvelope(
                task_id="TASK-2", role_id="tia.agent.discovery", scope=self.scope,
                correlation_id="corr", request_id="REQ-1", input_contract="DiscoveryProfile",
                input_payload={}, expected_output_contract="SourcedCandidateSet",
                idempotency_key="key-2", created_at=datetime(2026, 1, 1),
                deadline_at=self.now + timedelta(minutes=1),
            )
        with self.assertRaises(AgentTaskContractError):
            AgentTaskEnvelope(
                task_id="TASK-2", role_id="tia.agent.discovery", scope=self.scope,
                correlation_id="corr", request_id="REQ-1", input_contract="DiscoveryProfile",
                input_payload={}, expected_output_contract="SourcedCandidateSet",
                idempotency_key="key-2", created_at=self.now, deadline_at=self.now,
            )

    def test_payload_must_be_json_compatible(self):
        with self.assertRaises(AgentTaskContractError):
            AgentTaskEnvelope(
                task_id="TASK-2", role_id="tia.agent.discovery", scope=self.scope,
                correlation_id="corr", request_id="REQ-1", input_contract="DiscoveryProfile",
                input_payload={"not_json": object()}, expected_output_contract="SourcedCandidateSet",
                idempotency_key="key-2", created_at=self.now,
                deadline_at=self.now + timedelta(minutes=1),
            )

    def test_success_requires_output_payload(self):
        with self.assertRaises(AgentTaskContractError):
            self._result(output_payload={})


if __name__ == "__main__":
    unittest.main()
