"""Framework-independent contracts for queued TIA agent work.

These records describe work and results. They do not execute a model, authorize
a principal, grant a tool, or dispatch a message.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
import json
from types import MappingProxyType
from typing import Mapping

from group_foundation.models import Scope
from .catalog import TIA_ROLE_CATALOG
from .recovery import AgentExecutionPolicy
from .model_routing import DataClassification


class AgentTaskContractError(ValueError):
    """Raised when a task or result violates its declared contract."""


class AgentTaskStatus(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    NEEDS_REVIEW = "needs_review"
    BLOCKED = "blocked"


def _aware(value: datetime, field_name: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise AgentTaskContractError(f"{field_name} must be a timezone-aware datetime")


def _payload(value: Mapping[str, object], field_name: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise AgentTaskContractError(f"{field_name} must be a mapping")
    copied = deepcopy(dict(value))
    try:
        json.dumps(copied, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise AgentTaskContractError(f"{field_name} must contain JSON-compatible values") from exc
    return MappingProxyType(copied)


@dataclass(frozen=True, slots=True)
class AgentTaskEnvelope:
    task_id: str
    role_id: str
    scope: Scope
    correlation_id: str
    request_id: str
    input_contract: str
    input_payload: Mapping[str, object]
    expected_output_contract: str
    idempotency_key: str
    created_at: datetime
    deadline_at: datetime
    attempt_limit: int = 3
    constraints: tuple[str, ...] = ()
    requested_capabilities: tuple[str, ...] = ()
    execution_policy: AgentExecutionPolicy | None = None
    # Set only by the trusted intake/classification boundary. Defaults conservatively.
    data_classification: DataClassification = DataClassification.BUSINESS_CONFIDENTIAL

    def __post_init__(self) -> None:
        for field_name in (
            "task_id", "role_id", "correlation_id", "request_id",
            "input_contract", "expected_output_contract", "idempotency_key",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise AgentTaskContractError(f"{field_name} is required")
        if (not isinstance(self.scope, Scope) or not isinstance(self.scope.group_id, str) or not self.scope.group_id.strip() or not isinstance(self.scope.company_id, str) or not self.scope.company_id.strip() or not isinstance(self.scope.business_id, str) or not self.scope.business_id.strip()):
            raise AgentTaskContractError("TIA agent tasks require an exact Group and Business scope")
        if isinstance(self.attempt_limit, bool) or not isinstance(self.attempt_limit, int) or not 1 <= self.attempt_limit <= 10:
            raise AgentTaskContractError("attempt_limit must be an integer from 1 to 10")
        _aware(self.created_at, "created_at")
        _aware(self.deadline_at, "deadline_at")
        if self.deadline_at <= self.created_at:
            raise AgentTaskContractError("deadline_at must be later than created_at")
        if any(not isinstance(item, str) or not item.strip() for item in self.constraints):
            raise AgentTaskContractError("constraints must contain non-empty strings")
        if any(not isinstance(item, str) or not item.strip() for item in self.requested_capabilities):
            raise AgentTaskContractError("requested_capabilities must contain non-empty strings")
        try:
            role = TIA_ROLE_CATALOG.get_role(self.role_id)
        except KeyError as exc:
            raise AgentTaskContractError("role_id is not present in the TIA role catalogue") from exc
        if self.input_contract not in role.input_contracts:
            raise AgentTaskContractError("input_contract is not declared for this role")
        if self.expected_output_contract not in role.output_contracts:
            raise AgentTaskContractError("expected_output_contract is not declared for this role")
        if not set(self.requested_capabilities).issubset(set(role.capabilities)):
            raise AgentTaskContractError("requested capabilities exceed the role capability profile")
        if len(set(self.requested_capabilities)) != len(self.requested_capabilities):
            raise AgentTaskContractError("requested_capabilities must be unique")
        if not isinstance(self.data_classification, DataClassification):
            raise AgentTaskContractError("data_classification must be assigned by the trusted intake classification boundary")
        if self.execution_policy is not None:
            if not isinstance(self.execution_policy, AgentExecutionPolicy):
                raise AgentTaskContractError("execution_policy must be an AgentExecutionPolicy")
            if self.role_id not in self.execution_policy.allowed_role_ids:
                raise AgentTaskContractError("task role is outside the execution policy role allowlist")
        object.__setattr__(self, "input_payload", _payload(self.input_payload, "input_payload"))
        object.__setattr__(self, "constraints", tuple(self.constraints))
        object.__setattr__(self, "requested_capabilities", tuple(self.requested_capabilities))


@dataclass(frozen=True, slots=True)
class AgentTaskResult:
    task_id: str
    role_id: str
    scope: Scope
    correlation_id: str
    status: AgentTaskStatus
    output_contract: str
    output_payload: Mapping[str, object]
    evidence_ids: tuple[str, ...]
    warnings: tuple[str, ...]
    started_at: datetime
    finished_at: datetime
    usage_metadata: Mapping[str, object] | None = None

    def __post_init__(self) -> None:
        for field_name in ("task_id", "role_id", "correlation_id", "output_contract"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise AgentTaskContractError(f"{field_name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id:
            raise AgentTaskContractError("TIA agent results require an exact Group and Business scope")
        try:
            status = AgentTaskStatus(self.status)
            role = TIA_ROLE_CATALOG.get_role(self.role_id)
        except (ValueError, KeyError) as exc:
            raise AgentTaskContractError("Unknown task status or TIA role") from exc
        if self.output_contract not in role.output_contracts:
            raise AgentTaskContractError("output_contract is not declared for this role")
        _aware(self.started_at, "started_at")
        _aware(self.finished_at, "finished_at")
        if self.finished_at < self.started_at:
            raise AgentTaskContractError("finished_at cannot precede started_at")
        if status == AgentTaskStatus.SUCCEEDED and not self.output_payload:
            raise AgentTaskContractError("successful results require a non-empty output payload")
        if any(not isinstance(item, str) or not item.strip() for item in (*self.evidence_ids, *self.warnings)):
            raise AgentTaskContractError("evidence_ids and warnings must contain non-empty strings")
        object.__setattr__(self, "status", status)
        object.__setattr__(self, "output_payload", _payload(self.output_payload, "output_payload"))
        object.__setattr__(self, "evidence_ids", tuple(self.evidence_ids))
        object.__setattr__(self, "warnings", tuple(self.warnings))
        object.__setattr__(self, "usage_metadata", _payload(self.usage_metadata or {}, "usage_metadata"))


def validate_result_for_task(task: AgentTaskEnvelope, result: AgentTaskResult) -> None:
    """Reject cross-task, cross-role, cross-scope or wrong-contract handoffs."""
    if not isinstance(task, AgentTaskEnvelope) or not isinstance(result, AgentTaskResult):
        raise TypeError("task and result must be TIA agent contract records")
    if result.task_id != task.task_id:
        raise AgentTaskContractError("result task_id does not match the dispatched task")
    if result.role_id != task.role_id:
        raise AgentTaskContractError("result role_id does not match the assigned role")
    if result.scope != task.scope:
        raise AgentTaskContractError("result scope does not match the task scope")
    if result.correlation_id != task.correlation_id:
        raise AgentTaskContractError("result correlation_id does not match the task")
    if result.output_contract != task.expected_output_contract:
        raise AgentTaskContractError("result output contract does not match the task expectation")
