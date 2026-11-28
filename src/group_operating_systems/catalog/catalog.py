"""Immutable, cross-validated department capability catalog composition."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from .models import (
    DepartmentServiceDefinition,
    DepartmentTaskDefinition,
    EvaluationSuiteDefinition,
    PromptPackageDefinition,
    ToolManifestDefinition,
)


class CatalogReferenceError(ValueError):
    """Raised when a catalog entry references a missing or incompatible item."""


def _index(items: tuple, key_fn, name: str) -> Mapping:
    if not isinstance(items, tuple):
        raise TypeError(f"{name} must be a tuple")
    mapping = {key_fn(item): item for item in items}
    if len(mapping) != len(items):
        raise ValueError(f"duplicate {name} key")
    return MappingProxyType(mapping)


@dataclass(frozen=True, slots=True, init=False)
class DepartmentCapabilityCatalog:
    """Validate service, task, prompt, tool and evaluation references.

    This catalog is declarative metadata only. Foundation remains the authority
    for identity, permission grants, approvals and every tool invocation.
    """

    services: Mapping
    tasks: Mapping
    prompts: Mapping
    tools: Mapping
    evaluations: Mapping

    def __init__(
        self,
        *,
        services: tuple[DepartmentServiceDefinition, ...],
        tasks: tuple[DepartmentTaskDefinition, ...],
        prompts: tuple[PromptPackageDefinition, ...],
        tools: tuple[ToolManifestDefinition, ...],
        evaluations: tuple[EvaluationSuiteDefinition, ...],
    ) -> None:
        object.__setattr__(self, "services", _index(services, lambda item: item.service_id, "service_id"))
        object.__setattr__(self, "tasks", _index(tasks, lambda item: (item.task_definition_id, item.version), "task definition"))
        object.__setattr__(self, "prompts", _index(prompts, lambda item: (item.prompt_package_id, item.version), "prompt package"))
        object.__setattr__(self, "tools", _index(tools, lambda item: (item.tool_id, item.version), "tool manifest"))
        object.__setattr__(self, "evaluations", _index(evaluations, lambda item: (item.evaluation_suite_id, item.version), "evaluation suite"))
        self._validate_references()

    def _validate_references(self) -> None:
        for task in self.tasks.values():
            service = self.services.get(task.service_id)
            if service is None:
                raise CatalogReferenceError(f"unknown service_id: {task.service_id}")
            if service.department_id != task.department_id:
                raise CatalogReferenceError("task department does not match owning service")
            if service.scope_policy != task.scope_policy:
                raise CatalogReferenceError("task scope policy does not match owning service")
            if task.input_contract_ref not in service.input_contract_refs:
                raise CatalogReferenceError("task input contract is not declared by its service")
            if task.output_contract_ref not in service.output_contract_refs:
                raise CatalogReferenceError("task output contract is not declared by its service")

            prompt = self.prompts.get((task.prompt_package_id, task.prompt_package_version))
            if prompt is None:
                raise CatalogReferenceError("task references an unknown prompt package")
            if (prompt.department_id != task.department_id
                    or prompt.task_definition_id != task.task_definition_id
                    or prompt.task_definition_version != task.version):
                raise CatalogReferenceError("prompt package does not match task definition")
            if prompt.role_id not in task.allowed_role_ids:
                raise CatalogReferenceError("prompt role is not allowed by the task definition")
            if prompt.input_contract_ref != task.input_contract_ref or prompt.output_contract_ref != task.output_contract_ref:
                raise CatalogReferenceError("prompt package contracts do not match task definition")
            if not set(prompt.tool_allowlist).issubset(set(task.allowed_tool_refs)):
                raise CatalogReferenceError("prompt tool allowlist exceeds task definition")
            if not set(prompt.permission_refs).issubset(set(task.required_permission_refs)):
                raise CatalogReferenceError("prompt permission references exceed task definition")

            evaluation = self.evaluations.get((task.evaluation_suite_id, task.evaluation_suite_version))
            if evaluation is None:
                raise CatalogReferenceError("task references an unknown evaluation suite")
            if (evaluation.department_id != task.department_id
                    or evaluation.task_definition_id != task.task_definition_id
                    or evaluation.task_definition_version != task.version):
                raise CatalogReferenceError("evaluation suite does not match task definition")

            for tool_ref in task.allowed_tool_refs:
                if "@" not in tool_ref:
                    raise CatalogReferenceError("tool references must include an exact version as tool_id@version")
                tool_id, tool_version = tool_ref.rsplit("@", 1)
                tool = self.tools.get((tool_id, tool_version))
                if tool is None:
                    raise CatalogReferenceError(f"task references unknown tool manifest: {tool_ref}")
                if tool.required_permission_ref not in task.required_permission_refs:
                    raise CatalogReferenceError(f"task does not declare the permission required by tool: {tool_ref}")
                if tool.capability not in task.required_capabilities:
                    raise CatalogReferenceError(f"task does not declare the capability required by tool: {tool_ref}")
                if tool.requires_human_approval and task.approval_policy_ref is None:
                    raise CatalogReferenceError(f"approval-gated tool requires task approval policy: {tool_ref}")
                if tool.requires_human_approval and task.approval_policy_ref != tool.approval_policy_ref:
                    raise CatalogReferenceError(f"task approval policy does not match tool policy: {tool_ref}")

            if task.status.value == "approved":
                if service.status.value != "approved":
                    raise CatalogReferenceError("approved task requires an approved service")
                if prompt.status.value != "approved":
                    raise CatalogReferenceError("approved task requires an approved prompt package")
                if evaluation.status.value != "approved":
                    raise CatalogReferenceError("approved task requires an approved evaluation suite")
                for tool_ref in task.allowed_tool_refs:
                    tool_id, tool_version = tool_ref.rsplit("@", 1)
                    if self.tools[(tool_id, tool_version)].status.value != "approved":
                        raise CatalogReferenceError(f"approved task references a non-approved tool: {tool_ref}")

    def get_service(self, service_id: str) -> DepartmentServiceDefinition:
        try:
            return self.services[service_id]
        except KeyError as exc:
            raise CatalogReferenceError("unknown service") from exc

    def get_task(self, task_definition_id: str, version: str) -> DepartmentTaskDefinition:
        try:
            return self.tasks[(task_definition_id, version)]
        except KeyError as exc:
            raise CatalogReferenceError("unknown task definition version") from exc

    def get_prompt(self, prompt_package_id: str, version: str) -> PromptPackageDefinition:
        try:
            return self.prompts[(prompt_package_id, version)]
        except KeyError as exc:
            raise CatalogReferenceError("unknown prompt package version") from exc

    def get_tool(self, tool_id: str, version: str) -> ToolManifestDefinition:
        try:
            return self.tools[(tool_id, version)]
        except KeyError as exc:
            raise CatalogReferenceError("unknown tool manifest version") from exc

    def get_evaluation(self, evaluation_suite_id: str, version: str) -> EvaluationSuiteDefinition:
        try:
            return self.evaluations[(evaluation_suite_id, version)]
        except KeyError as exc:
            raise CatalogReferenceError("unknown evaluation suite version") from exc
