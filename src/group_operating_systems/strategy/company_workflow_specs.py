"""Draft company-specific workflow specifications with explicit role and control gates."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from enum import StrEnum

from group_foundation.models import Scope
from .company_operating_plan import CompanyOperatingPlan
from .company_role_packages import CompanyRolePackageSet


class WorkflowApprovalGate(StrEnum):
    NONE = "none"
    DIRECTOR_REVIEW = "director_review"
    INDEPENDENT_REVIEW = "independent_review"
    JOINT_CEO_DIRECTOR = "joint_ceo_director"
    OWNER_RESERVED = "owner_reserved"


@dataclass(frozen=True, slots=True)
class CompanyWorkflowStep:
    step_id: str
    title: str
    accountable_role_title: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    evidence_requirements: tuple[str, ...]
    predecessor_step_ids: tuple[str, ...] = ()
    approval_gate: WorkflowApprovalGate = WorkflowApprovalGate.NONE

    def __post_init__(self) -> None:
        for field in ("step_id", "title", "accountable_role_title"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
            object.__setattr__(self, field, value.strip())
        for field in ("inputs", "outputs", "evidence_requirements", "predecessor_step_ids"):
            values = getattr(self, field)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{field} must be a tuple of non-empty strings")
            if len(values) != len(set(values)):
                raise ValueError(f"{field} must not contain duplicates")
        if not self.outputs:
            raise ValueError("Every workflow step must declare at least one output")
        if not self.evidence_requirements:
            raise ValueError("Every workflow step must declare evidence requirements")
        object.__setattr__(self, "approval_gate", WorkflowApprovalGate(self.approval_gate))


@dataclass(frozen=True, slots=True)
class CompanyWorkflowSpec:
    workflow_name: str
    steps: tuple[CompanyWorkflowStep, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.workflow_name, str) or not self.workflow_name.strip():
            raise ValueError("workflow_name is required")
        object.__setattr__(self, "workflow_name", self.workflow_name.strip())
        if not isinstance(self.steps, tuple) or not self.steps or any(
            not isinstance(step, CompanyWorkflowStep) for step in self.steps
        ):
            raise ValueError("A workflow requires at least one CompanyWorkflowStep")
        ids = [step.step_id for step in self.steps]
        if len(ids) != len(set(ids)):
            raise ValueError("Workflow step IDs must be unique")
        seen: set[str] = set()
        for step in self.steps:
            if not set(step.predecessor_step_ids).issubset(seen):
                raise ValueError("Workflow dependencies must reference earlier steps; cycles and forward references are rejected")
            seen.add(step.step_id)


@dataclass(frozen=True, slots=True)
class CompanyWorkflowSpecSet:
    spec_set_id: str
    operating_plan_id: str
    role_package_set_id: str
    group_id: str
    company_id: str
    business_id: str
    scope: Scope
    workflows: tuple[CompanyWorkflowSpec, ...]
    created_by: str
    created_at: str
    status: str = "draft"
    activated: bool = False
    external_triggers_enabled: bool = False
    scheduled_execution_enabled: bool = False

    def __post_init__(self) -> None:
        for field in ("spec_set_id", "operating_plan_id", "role_package_set_id",
                      "group_id", "company_id", "business_id", "created_by", "created_at"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
        if not isinstance(self.scope, Scope) or (
            self.scope.group_id, self.scope.company_id, self.scope.business_id
        ) != (self.group_id, self.company_id, self.business_id):
            raise ValueError("Workflow specs must use exact planned Group/Company/Business scope")
        if not isinstance(self.workflows, tuple) or not self.workflows or any(
            not isinstance(item, CompanyWorkflowSpec) for item in self.workflows
        ):
            raise ValueError("At least one valid CompanyWorkflowSpec is required")
        names = [item.workflow_name.casefold() for item in self.workflows]
        if len(names) != len(set(names)):
            raise ValueError("Workflow names must be unique")
        if self.status != "draft" or any((
            self.activated, self.external_triggers_enabled, self.scheduled_execution_enabled,
        )):
            raise ValueError("Workflow specification cannot activate or schedule execution")


def build_company_workflow_spec_set(
    operating_plan: CompanyOperatingPlan,
    role_packages: CompanyRolePackageSet,
    workflows: tuple[CompanyWorkflowSpec, ...],
    *,
    spec_set_id: str,
    created_by: str,
    created_at: str,
) -> CompanyWorkflowSpecSet:
    if not isinstance(operating_plan, CompanyOperatingPlan):
        raise TypeError("operating_plan must be a CompanyOperatingPlan")
    if not isinstance(role_packages, CompanyRolePackageSet):
        raise TypeError("role_packages must be a CompanyRolePackageSet")
    if role_packages.operating_plan_id != operating_plan.plan_id or (
        role_packages.group_id, role_packages.company_id, role_packages.business_id
    ) != (operating_plan.group_id, operating_plan.company_id, operating_plan.business_id):
        raise ValueError("Role package set does not belong to this exact operating plan and scope")
    if operating_plan.status != "draft" or role_packages.status != "draft":
        raise ValueError("Only draft operating plans and role package sets can be specified")
    if not isinstance(workflows, tuple) or any(not isinstance(item, CompanyWorkflowSpec) for item in workflows):
        raise TypeError("workflows must be a tuple of CompanyWorkflowSpec")
    expected = {name.casefold() for name in operating_plan.workflows}
    supplied = {item.workflow_name.casefold() for item in workflows}
    if supplied != expected:
        raise CompanyWorkflowSpecError(
            f"Workflow coverage mismatch; missing={sorted(expected-supplied)}; extra={sorted(supplied-expected)}"
        )
    allowed_roles = {item.role_title.casefold() for item in role_packages.packages}
    for workflow in workflows:
        for step in workflow.steps:
            if step.accountable_role_title.casefold() not in allowed_roles:
                raise CompanyWorkflowSpecError(
                    f"Workflow step {step.step_id} references a role outside the approved draft role package set"
                )
    return CompanyWorkflowSpecSet(
        spec_set_id=spec_set_id, operating_plan_id=operating_plan.plan_id,
        role_package_set_id=role_packages.package_set_id, group_id=operating_plan.group_id,
        company_id=operating_plan.company_id, business_id=operating_plan.business_id,
        scope=Scope(operating_plan.group_id, operating_plan.company_id, operating_plan.business_id),
        workflows=workflows, created_by=created_by, created_at=created_at,
    )


class CompanyWorkflowSpecError(ValueError):
    pass


class CompanyWorkflowSpecConflict(RuntimeError):
    pass


class CompanyWorkflowSpecNotFound(RuntimeError):
    pass


class SQLiteCompanyWorkflowSpecRepository:
    """Append-only workflow-specification storage; caller owns transactions."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed SQLite connection is required")
        self.connection = connection
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS group_company_workflow_spec_sets (
                spec_set_id TEXT PRIMARY KEY,
                operating_plan_id TEXT NOT NULL UNIQUE,
                role_package_set_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                record_json TEXT NOT NULL
            )"""
        )

    @staticmethod
    def _serialize(record: CompanyWorkflowSpecSet) -> str:
        data = asdict(record)
        data["workflows"] = [{
            "workflow_name": workflow.workflow_name,
            "steps": [{
                **asdict(step), "approval_gate": step.approval_gate.value,
            } for step in workflow.steps],
        } for workflow in record.workflows]
        return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> CompanyWorkflowSpecSet:
        data = json.loads(raw)
        data["scope"] = Scope(**data["scope"])
        data["workflows"] = tuple(
            CompanyWorkflowSpec(
                workflow_name=workflow["workflow_name"],
                steps=tuple(CompanyWorkflowStep(
                    **{**step,
                       "inputs": tuple(step["inputs"]),
                       "outputs": tuple(step["outputs"]),
                       "evidence_requirements": tuple(step["evidence_requirements"]),
                       "predecessor_step_ids": tuple(step["predecessor_step_ids"]),
                       "approval_gate": WorkflowApprovalGate(step["approval_gate"])}
                ) for step in workflow["steps"]),
            ) for workflow in data["workflows"]
        )
        return CompanyWorkflowSpecSet(**data)

    def create(self, record: CompanyWorkflowSpecSet) -> CompanyWorkflowSpecSet:
        if not isinstance(record, CompanyWorkflowSpecSet):
            raise TypeError("record must be a CompanyWorkflowSpecSet")
        try:
            self.connection.execute(
                "INSERT INTO group_company_workflow_spec_sets VALUES (?,?,?,?,?,?,?)",
                (record.spec_set_id, record.operating_plan_id, record.role_package_set_id,
                 record.group_id, record.company_id, record.business_id, self._serialize(record)),
            )
        except sqlite3.IntegrityError as exc:
            raise CompanyWorkflowSpecConflict(record.operating_plan_id) from exc
        return record

    def get(self, spec_set_id: str) -> CompanyWorkflowSpecSet:
        row = self.connection.execute(
            "SELECT record_json FROM group_company_workflow_spec_sets WHERE spec_set_id=?",
            (spec_set_id,),
        ).fetchone()
        if row is None:
            raise CompanyWorkflowSpecNotFound(spec_set_id)
        return self._deserialize(row[0])
