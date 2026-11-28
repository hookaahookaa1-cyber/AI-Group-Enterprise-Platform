"""D01 Operations adapters composed only from governed application services."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from group_foundation.models import AssignmentStatus
from group_operating_systems.catalog.catalog import DepartmentCapabilityCatalog
from group_operating_systems.catalog.models import CatalogStatus, ToolManifestDefinition
from group_operating_systems.tasks.application import TaskCreationApplicationService
from group_operating_systems.tasks.contracts import TaskExecutionEnvelope
from group_operating_systems.tasks.handoffs import (
    HandoffStatus,
    TaskHandoffApplicationService,
)
from group_operating_systems.tasks.lifecycle_application import TaskLifecycleApplicationService
from group_operating_systems.tasks.models import TaskRecord
from group_operating_systems.tasks.outputs import TaskOutputApplicationService
from group_operating_systems.tools.broker import (
    GroupToolCallResult,
    GroupToolExecutionContext,
)


@dataclass(frozen=True, slots=True)
class _ContractShape:
    required: Mapping[str, type]
    optional: Mapping[str, type]


_INPUT_SHAPES = {
    "ops.task.read": _ContractShape({"task_id": str}, {}),
    "ops.task.create_draft": _ContractShape(
        {"task_type": str, "task_type_version": str, "title": str, "objective": str,
         "inputs": Mapping, "priority": str},
        {"due_at": str},
    ),
    "ops.service_catalog.read": _ContractShape({}, {"department_id": str}),
    "ops.task.assign": _ContractShape(
        {"task_id": str, "expected_version": int, "assignee_ref": str}, {"reason": str},
    ),
    "ops.task.accept": _ContractShape({"task_id": str, "expected_version": int}, {"reason": str}),
    "ops.task.start": _ContractShape({"task_id": str, "expected_version": int}, {"reason": str}),
    "ops.task.submit_output": _ContractShape(
        {"task_id": str, "expected_task_version": int, "payload": Mapping,
         "evidence_refs": (list, tuple)},
        {},
    ),
    "ops.task.submit_review": _ContractShape({"task_id": str, "expected_version": int}, {"reason": str}),
    "ops.task.complete": _ContractShape({"task_id": str, "expected_version": int}, {"reason": str}),
    "ops.task.block": _ContractShape({"task_id": str, "expected_version": int, "reason": str}, {}),
    "ops.task.cancel": _ContractShape({"task_id": str, "expected_version": int, "reason": str}, {}),
    "ops.task.request_approval": _ContractShape(
        {"task_id": str, "expected_version": int, "approval_request_id": str}, {"reason": str},
    ),
    "ops.handoff.read": _ContractShape({"handoff_id": str}, {}),
    "ops.handoff.propose": _ContractShape(
        {"handoff_id": str, "source_task_id": str, "target_task_id": str,
         "evidence_refs": (list, tuple), "acceptance_criteria": (list, tuple), "sla_due_at": str},
        {},
    ),
    "ops.handoff.accept": _ContractShape({"handoff_id": str, "expected_version": int}, {"reason": str}),
    "ops.handoff.reject": _ContractShape(
        {"handoff_id": str, "expected_version": int, "reason": str}, {},
    ),
    "ops.handoff.escalate": _ContractShape(
        {"handoff_id": str, "expected_version": int, "reason": str}, {},
    ),
    "ops.report.read": _ContractShape({}, {}),
}

_OUTPUT_SHAPES = {
    "ops.task.read": _ContractShape({"task": Mapping, "execution_contract": Mapping}, {}),
    "ops.task.create_draft": _ContractShape(
        {"task_id": str, "status": str, "version": int, "task_type": str}, {},
    ),
    "ops.service_catalog.read": _ContractShape({"services": list, "tasks": list}, {}),
    "ops.task.assign": _ContractShape({"task_id": str, "status": str, "version": int}, {}),
    "ops.task.accept": _ContractShape({"task_id": str, "status": str, "version": int}, {}),
    "ops.task.start": _ContractShape({"task_id": str, "status": str, "version": int}, {}),
    "ops.task.submit_output": _ContractShape(
        {"task_id": str, "status": str, "output_version": int, "content_digest": str, "evidence_count": int},
        {},
    ),
    "ops.task.submit_review": _ContractShape({"task_id": str, "status": str, "version": int}, {}),
    "ops.task.complete": _ContractShape({"task_id": str, "status": str, "version": int}, {}),
    "ops.task.block": _ContractShape({"task_id": str, "status": str, "version": int}, {}),
    "ops.task.cancel": _ContractShape({"task_id": str, "status": str, "version": int}, {}),
    "ops.task.request_approval": _ContractShape({"task_id": str, "status": str, "version": int}, {}),
    "ops.handoff.read": _ContractShape({"handoff": Mapping}, {}),
    "ops.handoff.propose": _ContractShape({"handoff_id": str, "status": str, "version": int}, {}),
    "ops.handoff.accept": _ContractShape({"handoff_id": str, "status": str, "version": int}, {}),
    "ops.handoff.reject": _ContractShape({"handoff_id": str, "status": str, "version": int}, {}),
    "ops.handoff.escalate": _ContractShape({"handoff_id": str, "status": str, "version": int}, {}),
    "ops.report.read": _ContractShape(
        {"generated_at": str, "total_tasks": int, "tasks_by_status": Mapping,
         "overdue_tasks": list, "open_handoffs": int, "escalated_handoffs": int},
        {},
    ),
}


class OperationsToolContractValidator:
    """Strict key/type validation for the versioned D01 tool input/output contracts."""

    def __init__(self, manifests: tuple[ToolManifestDefinition, ...]) -> None:
        self._shapes: dict[str, _ContractShape] = {}
        for manifest in manifests:
            if manifest.tool_id not in _INPUT_SHAPES or manifest.tool_id not in _OUTPUT_SHAPES:
                raise ValueError(f"No Operations contract shape exists for {manifest.tool_id}")
            for ref, shape in (
                (manifest.input_contract_ref, _INPUT_SHAPES[manifest.tool_id]),
                (manifest.output_contract_ref, _OUTPUT_SHAPES[manifest.tool_id]),
            ):
                if ref in self._shapes:
                    raise ValueError(f"Duplicate Operations contract reference: {ref}")
                self._shapes[ref] = shape

    def validate(self, contract_ref: str, payload: Mapping[str, object]) -> None:
        shape = self._shapes.get(contract_ref)
        if shape is None:
            raise ValueError("Contract reference is not registered in the Operations contract set")
        if not isinstance(payload, Mapping):
            raise ValueError("Tool payload must be a JSON object")
        keys = set(payload)
        required = set(shape.required)
        allowed = required | set(shape.optional)
        if not required.issubset(keys) or not keys.issubset(allowed):
            raise ValueError("Tool payload keys do not match the registered contract")
        for key, expected in (*shape.required.items(), *shape.optional.items()):
            if key not in payload:
                continue
            value = payload[key]
            expected_types = expected if isinstance(expected, tuple) else (expected,)
            if int in expected_types and isinstance(value, bool):
                raise ValueError(f"Tool field {key} must be an integer, not boolean")
            if not isinstance(value, expected_types):
                raise ValueError(f"Tool field {key} has an invalid type")


@dataclass(frozen=True, slots=True)
class OperationsToolServices:
    catalog: DepartmentCapabilityCatalog
    task_creation: TaskCreationApplicationService
    task_lifecycle: TaskLifecycleApplicationService
    outputs: TaskOutputApplicationService
    handoffs: TaskHandoffApplicationService
    queries: object
    id_factory: object
    clock: object


class OperationsToolAdapter:
    """Single dispatch adapter; all mutations delegate to governed application services."""

    _TASK_TRANSITIONS = {
        "ops.task.assign": AssignmentStatus.ASSIGNED,
        "ops.task.accept": AssignmentStatus.ACCEPTED,
        "ops.task.start": AssignmentStatus.IN_PROGRESS,
        "ops.task.submit_review": AssignmentStatus.PENDING_REVIEW,
        "ops.task.complete": AssignmentStatus.COMPLETED,
        "ops.task.block": AssignmentStatus.BLOCKED,
        "ops.task.cancel": AssignmentStatus.CANCELLED,
        "ops.task.request_approval": AssignmentStatus.PENDING_APPROVAL,
    }

    def __init__(self, manifest: ToolManifestDefinition, services: OperationsToolServices) -> None:
        self.manifest = manifest
        self.services = services

    @staticmethod
    def _task_record(task: TaskRecord) -> dict[str, object]:
        return {
            "task_id": task.task_id,
            "title": task.title,
            "description": task.description,
            "created_by": task.created_by,
            "assignee_id": task.assignee_id,
            "status": task.status.value,
            "due_at": task.due_at,
            "approval_request_id": task.approval_request_id,
            "version": task.version,
            "created_at": task.created_at,
            "updated_at": task.updated_at,
        }

    @staticmethod
    def _envelope(envelope: TaskExecutionEnvelope) -> dict[str, object]:
        return {
            "task_id": envelope.task_id,
            "task_type": envelope.task_type,
            "task_type_version": envelope.task_type_version,
            "requester_ref": envelope.requester_ref,
            "accountable_owner_ref": envelope.accountable_owner_ref,
            "objective": envelope.objective,
            "priority": envelope.priority,
            "inputs": dict(envelope.inputs),
            "required_competencies": list(envelope.required_competencies),
            "required_capabilities": list(envelope.required_capabilities),
            "required_permission_refs": list(envelope.required_permission_refs),
            "allowed_tool_refs": list(envelope.allowed_tool_refs),
            "workflow_ref": envelope.workflow_ref,
            "acceptance_criteria": list(envelope.acceptance_criteria),
            "due_at": envelope.due_at,
            "status": envelope.status.value,
        }

    @staticmethod
    def _handoff(record) -> dict[str, object]:
        return {
            "handoff_id": record.handoff_id,
            "source_task_id": record.source_task_id,
            "target_task_id": record.target_task_id,
            "source_department_id": record.source_department_id,
            "target_department_id": record.target_department_id,
            "target_service_id": record.target_service_id,
            "recipient_owner_ref": record.recipient_owner_ref,
            "evidence_refs": list(record.evidence_refs),
            "acceptance_criteria": list(record.acceptance_criteria),
            "sla_due_at": record.sla_due_at,
            "status": record.status.value,
            "version": record.version,
            "response_reason": record.response_reason,
        }

    async def invoke(
        self,
        payload: Mapping[str, object],
        *,
        scope,
        correlation_id: str,
        idempotency_key: str,
        execution_context: GroupToolExecutionContext,
    ) -> GroupToolCallResult:
        tool_id = self.manifest.tool_id
        actor = execution_context.trusted_context
        output: dict[str, object]
        evidence: tuple[str, ...] = ()

        if tool_id == "ops.task.read":
            view = self.services.queries.read_task(
                actor, payload["task_id"], correlation_id=correlation_id,
            )
            output = {
                "task": self._task_record(view.task),
                "execution_contract": self._envelope(view.execution_contract),
            }
        elif tool_id == "ops.task.create_draft":
            task_type = payload["task_type"]
            version = payload["task_type_version"]
            matches = tuple(
                item for item in self.services.catalog.tasks.values()
                if item.task_type == task_type and item.version == version
                and item.status == CatalogStatus.APPROVED
            )
            if len(matches) != 1:
                raise ValueError("Target task type/version must resolve to one approved department task")
            definition = matches[0]
            now = self.services.clock()
            task_id = self.services.id_factory()
            if not isinstance(task_id, str) or not task_id.strip():
                raise ValueError("Operations task ID factory returned an invalid ID")
            due_at = payload.get("due_at")
            task = TaskRecord(
                task_id=task_id,
                scope=scope,
                title=payload["title"],
                description=payload["objective"],
                created_by=actor.principal.employee_id,
                due_at=due_at,
                created_at=now,
                updated_at=now,
            )
            envelope = TaskExecutionEnvelope(
                task_id=task_id,
                task_type=definition.task_type,
                task_type_version=definition.version,
                scope=scope,
                requester_ref=actor.principal.principal_id,
                accountable_owner_ref=definition.owner_ref,
                objective=payload["objective"],
                priority=payload["priority"],
                input_contract_ref=definition.input_contract_ref,
                inputs=payload["inputs"],
                required_competencies=definition.required_competencies,
                required_capabilities=definition.required_capabilities,
                required_permission_refs=definition.required_permission_refs,
                allowed_tool_refs=definition.allowed_tool_refs,
                workflow_ref=definition.workflow_ref,
                output_contract_ref=definition.output_contract_ref,
                acceptance_criteria=definition.acceptance_criteria,
                idempotency_key=idempotency_key,
                correlation_id=correlation_id,
                created_at=now,
                updated_at=now,
                due_at=due_at,
                approval_policy_ref=definition.approval_policy_ref,
                reviewer_ref=definition.reviewer_ref,
            )
            created = self.services.task_creation.create_task(actor, task, envelope)
            output = {
                "task_id": created.task_id,
                "status": created.status.value,
                "version": created.version,
                "task_type": definition.task_type,
            }
        elif tool_id == "ops.task.submit_output":
            if payload["task_id"] != execution_context.task.task_id:
                raise ValueError("An agent may submit output only for its currently assigned task")
            record = self.services.outputs.submit_output(
                actor,
                payload["task_id"],
                expected_task_version=payload["expected_task_version"],
                payload=payload["payload"],
                evidence_refs=tuple(payload["evidence_refs"]),
                idempotency_key=idempotency_key,
                correlation_id=correlation_id,
            )
            output = {
                "task_id": record.task_id,
                "status": record.status.value,
                "output_version": record.version,
                "content_digest": record.content_digest,
                "evidence_count": len(record.evidence_refs),
            }
            evidence = record.evidence_refs
        elif tool_id in self._TASK_TRANSITIONS:
            kwargs = {
                "reason": payload.get("reason", ""),
            }
            if tool_id == "ops.task.assign":
                kwargs["assignee_ref"] = payload["assignee_ref"]
            if tool_id == "ops.task.request_approval":
                kwargs["approval_request_id"] = payload["approval_request_id"]
            updated = self.services.task_lifecycle.transition(
                actor,
                payload["task_id"],
                target=self._TASK_TRANSITIONS[tool_id],
                expected_version=payload["expected_version"],
                **kwargs,
            )
            output = {
                "task_id": updated.task_id,
                "status": updated.status.value,
                "version": updated.version,
            }
        elif tool_id == "ops.handoff.read":
            record = self.services.queries.read_handoff(
                actor, payload["handoff_id"], correlation_id=correlation_id,
            )
            output = {"handoff": self._handoff(record)}
            evidence = record.evidence_refs
        elif tool_id == "ops.handoff.propose":
            record = self.services.handoffs.create_handoff(
                actor,
                handoff_id=payload["handoff_id"],
                source_task_id=payload["source_task_id"],
                target_task_id=payload["target_task_id"],
                evidence_refs=tuple(payload["evidence_refs"]),
                acceptance_criteria=tuple(payload["acceptance_criteria"]),
                sla_due_at=payload["sla_due_at"],
                idempotency_key=idempotency_key,
                correlation_id=correlation_id,
            )
            output = {"handoff_id": record.handoff_id, "status": record.status.value, "version": record.version}
            evidence = record.evidence_refs
        elif tool_id in {"ops.handoff.accept", "ops.handoff.reject"}:
            decision = HandoffStatus.ACCEPTED if tool_id.endswith(".accept") else HandoffStatus.REJECTED
            record = self.services.handoffs.respond(
                actor, payload["handoff_id"], decision=decision,
                expected_version=payload["expected_version"], reason=payload.get("reason", ""),
            )
            output = {"handoff_id": record.handoff_id, "status": record.status.value, "version": record.version}
        elif tool_id == "ops.handoff.escalate":
            record = self.services.handoffs.escalate(
                actor, payload["handoff_id"], expected_version=payload["expected_version"],
                reason=payload["reason"],
            )
            output = {"handoff_id": record.handoff_id, "status": record.status.value, "version": record.version}
        elif tool_id == "ops.service_catalog.read":
            services, tasks = self.services.queries.read_service_catalog(
                actor, scope, correlation_id=correlation_id,
                department_id=payload.get("department_id"),
            )
            output = {
                "services": [
                    {"service_id": item.service_id, "department_id": item.department_id,
                     "name": item.name, "purpose": item.purpose, "owner_ref": item.owner_ref,
                     "scope_policy": item.scope_policy.value}
                    for item in services
                ],
                "tasks": [
                    {"task_definition_id": item.task_definition_id, "version": item.version,
                     "department_id": item.department_id, "service_id": item.service_id,
                     "task_type": item.task_type, "purpose": item.purpose,
                     "owner_ref": item.owner_ref}
                    for item in tasks
                ],
            }
        elif tool_id == "ops.report.read":
            report = self.services.queries.workload_report(
                actor, scope, correlation_id=correlation_id,
            )
            output = {
                "generated_at": report.generated_at,
                "total_tasks": report.total_tasks,
                "tasks_by_status": dict(report.tasks_by_status),
                "overdue_tasks": list(report.overdue_tasks),
                "open_handoffs": report.open_handoffs,
                "escalated_handoffs": report.escalated_handoffs,
            }
        else:
            raise ValueError("No Operations adapter implementation exists for this manifest")

        return GroupToolCallResult(
            tool_id=self.manifest.tool_id,
            tool_version=self.manifest.version,
            output_contract_ref=self.manifest.output_contract_ref,
            payload=output,
            evidence_refs=evidence,
        )


def build_operations_tool_adapters(
    catalog: DepartmentCapabilityCatalog,
    services: OperationsToolServices,
) -> Mapping[str, OperationsToolAdapter]:
    """Compose only approved D01 manifests; Draft tools remain unavailable."""
    if not isinstance(catalog, DepartmentCapabilityCatalog):
        raise TypeError("A validated DepartmentCapabilityCatalog is required")
    adapters = {}
    for manifest in catalog.tools.values():
        if manifest.owner_department_id != "D01" or manifest.status != CatalogStatus.APPROVED:
            continue
        if not manifest.adapter_ref.startswith("group.ops."):
            raise ValueError("Operations adapter reference is outside the approved namespace")
        reference = f"{manifest.tool_id}@{manifest.version}"
        adapters[reference] = OperationsToolAdapter(manifest, services)
    return MappingProxyType(adapters)
