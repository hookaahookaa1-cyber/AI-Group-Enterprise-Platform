"""Canonical, immutable execution envelope for department tasks.

This is a domain contract, not an authorization or execution mechanism.
Trusted application services must derive scope and actor identity and authorize
every operation through Group Foundation before reading or mutating task data.
"""
from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from group_foundation.models import AssignmentStatus, Scope


_VERSIONED_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]*@[A-Za-z0-9][A-Za-z0-9.+-]*$")
_SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")


def _required_text(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} is required")
    return value.strip()


def _unique_texts(values: tuple[str, ...], field_name: str, *, allow_empty: bool = True) -> tuple[str, ...]:
    if not isinstance(values, tuple):
        raise TypeError(f"{field_name} must be a tuple")
    normalized = tuple(_required_text(value, field_name) for value in values)
    if not allow_empty and not normalized:
        raise ValueError(f"{field_name} cannot be empty")
    if len(set(normalized)) != len(normalized):
        raise ValueError(f"{field_name} must not contain duplicates")
    return normalized


def _semantic_version(value: str, field_name: str) -> str:
    normalized = _required_text(value, field_name)
    if not _SEMVER.fullmatch(normalized):
        raise ValueError(f"{field_name} must be a semantic version")
    return normalized


def _versioned_ref(value: str, field_name: str) -> str:
    normalized = _required_text(value, field_name)
    if not _VERSIONED_REF.fullmatch(normalized):
        raise ValueError(f"{field_name} must use an exact id@version reference")
    return normalized


def _freeze_json(value: Any, field_name: str) -> Any:
    """Copy JSON-compatible values into immutable containers."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{field_name} must not contain non-finite numbers")
        return value
    if isinstance(value, Mapping):
        frozen = {}
        for key, item in value.items():
            if not isinstance(key, str) or not key:
                raise ValueError(f"{field_name} object keys must be non-empty strings")
            frozen[key] = _freeze_json(item, field_name)
        return MappingProxyType(frozen)
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json(item, field_name) for item in value)
    raise TypeError(f"{field_name} must contain JSON-compatible values")


@dataclass(frozen=True, slots=True)
class TaskExecutionEnvelope:
    """Versioned task instance contract shared by all departments.

    The envelope describes the task's declared requirements. It does not
    confer permissions: Foundation authorization, approval workflow, Tool
    Broker checks and task lifecycle services remain authoritative.
    """

    task_id: str
    task_type: str
    task_type_version: str
    scope: Scope
    requester_ref: str
    accountable_owner_ref: str
    objective: str
    priority: str
    input_contract_ref: str
    inputs: Mapping[str, Any]
    required_competencies: tuple[str, ...]
    required_capabilities: tuple[str, ...]
    required_permission_refs: tuple[str, ...]
    allowed_tool_refs: tuple[str, ...]
    workflow_ref: str
    output_contract_ref: str
    acceptance_criteria: tuple[str, ...]
    idempotency_key: str
    correlation_id: str
    created_at: str
    updated_at: str
    status: AssignmentStatus = AssignmentStatus.DRAFT
    assignee_ref: str | None = None
    due_at: str | None = None
    evidence_refs: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    reviewer_ref: str | None = None
    approval_policy_ref: str | None = None
    output: Mapping[str, Any] | None = None
    attempt: int = 1

    def __post_init__(self) -> None:
        for field_name in (
            "task_id", "task_type", "requester_ref", "accountable_owner_ref",
            "objective", "priority", "idempotency_key", "correlation_id",
            "created_at", "updated_at",
        ):
            object.__setattr__(self, field_name, _required_text(getattr(self, field_name), field_name))

        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip():
            raise ValueError("A valid Foundation Scope is required")

        object.__setattr__(self, "task_type_version", _semantic_version(self.task_type_version, "task_type_version"))
        for field_name in ("input_contract_ref", "workflow_ref", "output_contract_ref"):
            object.__setattr__(self, field_name, _versioned_ref(getattr(self, field_name), field_name))

        if not isinstance(self.inputs, Mapping):
            raise TypeError("inputs must be a mapping")
        object.__setattr__(self, "inputs", _freeze_json(self.inputs, "inputs"))

        if self.output is not None:
            if not isinstance(self.output, Mapping):
                raise TypeError("output must be a mapping when provided")
            object.__setattr__(self, "output", _freeze_json(self.output, "output"))

        for field_name in ("required_competencies", "required_capabilities", "required_permission_refs", "acceptance_criteria"):
            object.__setattr__(
                self,
                field_name,
                _unique_texts(
                    getattr(self, field_name),
                    field_name,
                    allow_empty=(field_name == "required_competencies"),
                ),
            )

        for field_name in ("allowed_tool_refs", "evidence_refs", "dependencies"):
            object.__setattr__(self, field_name, _unique_texts(getattr(self, field_name), field_name))

        object.__setattr__(
            self,
            "allowed_tool_refs",
            tuple(_versioned_ref(item, "allowed_tool_refs") for item in self.allowed_tool_refs),
        )

        for field_name in ("assignee_ref", "reviewer_ref", "approval_policy_ref", "due_at"):
            value = getattr(self, field_name)
            if value is not None:
                object.__setattr__(self, field_name, _required_text(value, field_name))

        try:
            object.__setattr__(self, "status", AssignmentStatus(self.status))
        except (TypeError, ValueError) as exc:
            raise ValueError("Unknown task lifecycle status") from exc

        if isinstance(self.attempt, bool) or not isinstance(self.attempt, int) or self.attempt < 1:
            raise ValueError("attempt must be a positive integer")
        if self.status == AssignmentStatus.PENDING_APPROVAL and not self.approval_policy_ref:
            raise ValueError("Pending approval tasks require an approval policy reference")
