"""Bind a task instance to an approved department capability package.

This performs metadata consistency checks only. It is not an authorization,
approval, prompt execution or tool invocation boundary.
"""
from __future__ import annotations

from dataclasses import dataclass

from group_operating_systems.tasks.contracts import TaskExecutionEnvelope

from .catalog import CatalogReferenceError, DepartmentCapabilityCatalog
from .models import (
    CatalogStatus,
    DepartmentTaskDefinition,
    EvaluationSuiteDefinition,
    PromptPackageDefinition,
    ScopePolicy,
    ToolManifestDefinition,
)


class TaskPackageBindingError(ValueError):
    """Raised when an execution envelope exceeds or mismatches its approved package."""


@dataclass(frozen=True, slots=True)
class BoundDepartmentTaskPackage:
    task: DepartmentTaskDefinition
    prompt: PromptPackageDefinition
    evaluation: EvaluationSuiteDefinition
    tools: tuple[ToolManifestDefinition, ...]


class TaskEnvelopeCatalogBinder:
    """Resolve and validate the approved package for one execution envelope."""

    def __init__(self, catalog: DepartmentCapabilityCatalog) -> None:
        if not isinstance(catalog, DepartmentCapabilityCatalog):
            raise TypeError("catalog must be a DepartmentCapabilityCatalog")
        self.catalog = catalog

    @staticmethod
    def _validate_scope(policy: ScopePolicy, envelope: TaskExecutionEnvelope) -> None:
        scope = envelope.scope
        if policy == ScopePolicy.GROUP and (scope.company_id is not None or scope.business_id is not None):
            raise TaskPackageBindingError("Task requires Group-only scope")
        if policy == ScopePolicy.COMPANY and (scope.company_id is None or scope.business_id is not None):
            raise TaskPackageBindingError("Task requires exact Company scope")
        if policy == ScopePolicy.BUSINESS and (scope.company_id is None or scope.business_id is None):
            raise TaskPackageBindingError("Task requires exact Business scope")

    def bind(self, envelope: TaskExecutionEnvelope) -> BoundDepartmentTaskPackage:
        if not isinstance(envelope, TaskExecutionEnvelope):
            raise TypeError("envelope must be a TaskExecutionEnvelope")

        matches = tuple(
            item for item in self.catalog.tasks.values()
            if item.task_type == envelope.task_type and item.version == envelope.task_type_version
        )
        if len(matches) != 1:
            raise TaskPackageBindingError(
                "Task type and version must resolve to exactly one registered task definition"
            )
        task = matches[0]
        if task.status != CatalogStatus.APPROVED:
            raise TaskPackageBindingError("Task definition is not approved")

        service = self.catalog.get_service(task.service_id)
        prompt = self.catalog.get_prompt(task.prompt_package_id, task.prompt_package_version)
        evaluation = self.catalog.get_evaluation(
            task.evaluation_suite_id, task.evaluation_suite_version
        )
        if service.status != CatalogStatus.APPROVED:
            raise TaskPackageBindingError("Task service is not approved")
        if service.scope_policy != task.scope_policy:
            raise TaskPackageBindingError("Task scope policy does not match its service")
        if prompt.status != CatalogStatus.APPROVED:
            raise TaskPackageBindingError("Task prompt package is not approved")
        if evaluation.status != CatalogStatus.APPROVED:
            raise TaskPackageBindingError("Task evaluation suite is not approved")

        if envelope.input_contract_ref != task.input_contract_ref:
            raise TaskPackageBindingError("Execution input contract does not match task definition")
        if envelope.output_contract_ref != task.output_contract_ref:
            raise TaskPackageBindingError("Execution output contract does not match task definition")
        if envelope.workflow_ref != task.workflow_ref:
            raise TaskPackageBindingError("Execution workflow does not match task definition")
        if envelope.accountable_owner_ref != task.owner_ref:
            raise TaskPackageBindingError("Accountable owner does not match task definition")
        if tuple(envelope.required_competencies) != tuple(task.required_competencies):
            raise TaskPackageBindingError("Execution competencies do not exactly match task requirements")
        if tuple(envelope.required_capabilities) != tuple(task.required_capabilities):
            raise TaskPackageBindingError("Execution capabilities do not exactly match task requirements")
        if tuple(envelope.required_permission_refs) != tuple(task.required_permission_refs):
            raise TaskPackageBindingError("Execution permissions do not exactly match task requirements")
        if not set(envelope.allowed_tool_refs).issubset(set(task.allowed_tool_refs)):
            raise TaskPackageBindingError("Execution tool allowlist exceeds task definition")
        if not set(envelope.allowed_tool_refs).issubset(set(prompt.tool_allowlist)):
            raise TaskPackageBindingError("Execution tool allowlist exceeds prompt package")
        if not set(task.acceptance_criteria).issubset(set(envelope.acceptance_criteria)):
            raise TaskPackageBindingError("Execution acceptance criteria weaken the approved task definition")
        if task.approval_policy_ref is not None and envelope.approval_policy_ref != task.approval_policy_ref:
            raise TaskPackageBindingError("Execution approval policy does not match task definition")
        if task.reviewer_ref is not None and envelope.reviewer_ref != task.reviewer_ref:
            raise TaskPackageBindingError("Execution reviewer does not match task definition")

        self._validate_scope(task.scope_policy, envelope)
        if envelope.input_contract_ref not in service.input_contract_refs:
            raise TaskPackageBindingError("Task input contract is not declared by its service")
        if envelope.output_contract_ref not in service.output_contract_refs:
            raise TaskPackageBindingError("Task output contract is not declared by its service")
        if prompt.input_contract_ref != task.input_contract_ref or prompt.output_contract_ref != task.output_contract_ref:
            raise TaskPackageBindingError("Prompt package contracts do not match task definition")
        if (
            evaluation.task_definition_id != task.task_definition_id
            or evaluation.task_definition_version != task.version
        ):
            raise TaskPackageBindingError("Evaluation suite does not match task definition")

        tools = []
        for reference in envelope.allowed_tool_refs:
            tool_id, version = reference.rsplit("@", 1)
            tool = self.catalog.get_tool(tool_id, version)
            if tool.status != CatalogStatus.APPROVED:
                raise TaskPackageBindingError(f"Tool manifest is not approved: {reference}")
            if tool.capability not in task.required_capabilities:
                raise TaskPackageBindingError(f"Tool capability is outside task requirements: {reference}")
            if tool.required_permission_ref not in task.required_permission_refs:
                raise TaskPackageBindingError(f"Tool permission is outside task requirements: {reference}")
            if tool.approval_policy_ref is not None and task.approval_policy_ref != tool.approval_policy_ref:
                raise TaskPackageBindingError(f"Tool approval policy does not match task definition: {reference}")
            tools.append(tool)

        return BoundDepartmentTaskPackage(
            task=task,
            prompt=prompt,
            evaluation=evaluation,
            tools=tuple(tools),
        )
