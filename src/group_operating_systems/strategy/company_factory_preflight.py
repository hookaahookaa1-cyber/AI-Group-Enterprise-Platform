"""Non-activating consistency preflight across Company Factory planning artifacts.

A READY result only means the supplied records are internally consistent and
all four readiness gates are evidenced as READY. It is not an authorization,
permission grant, deployment instruction, or launch decision.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
import json
import sqlite3
from typing import Protocol

from .company_environment_plan import CompanyEnvironmentPlan
from .company_operating_plan import CompanyOperatingPlan
from .company_provisioning import CompanyProvisioningRecord
from .company_readiness import CompanyReadinessAssessmentSet, ReadinessDimension

from .company_role_packages import CompanyRolePackageSet
from .company_workflow_specs import CompanyWorkflowSpecSet


class ReadinessAssessmentSnapshotReader(Protocol):
    """Provider-neutral read port for the latest persisted readiness snapshot."""

    def get_latest_for_operating_plan(
        self, operating_plan_id: str,
    ) -> CompanyReadinessAssessmentSet | None: ...


class CompanyFactoryPreflightState(StrEnum):
    BLOCKED = "blocked"
    READY_FOR_OWNER_DECISION = "ready_for_owner_decision"


@dataclass(frozen=True, slots=True)
class CompanyFactoryPreflightResult:
    preflight_id: str
    operating_plan_id: str
    blueprint_id: str
    blueprint_version: int
    provisioning_id: str
    role_package_set_id: str
    workflow_spec_set_id: str
    environment_plan_id: str
    readiness_assessment_set_id: str
    state: CompanyFactoryPreflightState
    checks_passed: tuple[str, ...]
    blockers: tuple[str, ...]
    owner_launch_authorization_present: bool = False
    activation_performed: bool = False
    permissions_granted: bool = False
    workforce_activated: bool = False
    systems_deployed: bool = False
    integrations_connected: bool = False
    interfaces_published: bool = False
    legal_entity_created: bool = False
    launch_authorized: bool = False

    def __post_init__(self) -> None:
        for field in (
            "preflight_id", "operating_plan_id", "blueprint_id", "provisioning_id",
            "role_package_set_id", "workflow_spec_set_id", "environment_plan_id",
            "readiness_assessment_set_id",
        ):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
        object.__setattr__(self, "state", CompanyFactoryPreflightState(self.state))
        for field in ("checks_passed", "blockers"):
            values = getattr(self, field)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{field} must be a tuple of non-empty strings")
            if len(values) != len(set(values)):
                raise ValueError(f"{field} must not contain duplicates")
        if self.state == CompanyFactoryPreflightState.BLOCKED and not self.blockers:
            raise ValueError("A blocked preflight must identify at least one blocker")
        if self.state == CompanyFactoryPreflightState.READY_FOR_OWNER_DECISION and self.blockers:
            raise ValueError("A ready preflight cannot contain blockers")
        if any(getattr(self, field) is not False for field in (
            "owner_launch_authorization_present", "activation_performed",
            "permissions_granted", "workforce_activated", "systems_deployed",
            "integrations_connected", "interfaces_published", "legal_entity_created",
            "launch_authorized",
        )):
            raise ValueError("Preflight is non-authorizing and cannot perform activation side effects")


class CompanyFactoryPreflightError(ValueError):
    pass


def build_company_factory_preflight(
    operating_plan: CompanyOperatingPlan,
    provisioning: CompanyProvisioningRecord,
    role_packages: CompanyRolePackageSet,
    workflow_specs: CompanyWorkflowSpecSet,
    environment_plan: CompanyEnvironmentPlan,
    readiness: CompanyReadinessAssessmentSet,
    readiness_repository: ReadinessAssessmentSnapshotReader,
    *,
    preflight_id: str,
) -> CompanyFactoryPreflightResult:
    """Evaluate cross-artifact consistency without invoking any authority or side effect."""
    typed = (
        (operating_plan, CompanyOperatingPlan, "operating_plan"),
        (provisioning, CompanyProvisioningRecord, "provisioning"),
        (role_packages, CompanyRolePackageSet, "role_packages"),
        (workflow_specs, CompanyWorkflowSpecSet, "workflow_specs"),
        (environment_plan, CompanyEnvironmentPlan, "environment_plan"),
        (readiness, CompanyReadinessAssessmentSet, "readiness"),
    )
    for value, expected, label in typed:
        if not isinstance(value, expected):
            raise TypeError(f"{label} must be a {expected.__name__}")
    if not callable(getattr(readiness_repository, "get_latest_for_operating_plan", None)):
        raise TypeError("readiness_repository must provide get_latest_for_operating_plan")
    if not isinstance(preflight_id, str) or not preflight_id.strip():
        raise ValueError("preflight_id is required")

    blockers: list[str] = []
    checks: list[str] = []
    scope = (operating_plan.group_id, operating_plan.company_id, operating_plan.business_id)
    plan_identity = (
        operating_plan.plan_id, operating_plan.blueprint_id,
        operating_plan.blueprint_version, operating_plan.provisioning_id,
    )

    def require(condition: bool, check: str, reason: str) -> None:
        if condition:
            checks.append(check)
        else:
            blockers.append(reason)

    require(
        provisioning.provisioning_id == operating_plan.provisioning_id
        and provisioning.blueprint_id == operating_plan.blueprint_id
        and provisioning.blueprint_version == operating_plan.blueprint_version
        and (provisioning.group_id, provisioning.company_id, provisioning.business_id) == scope,
        "registry_operating_plan_binding",
        "Registry provisioning does not match the exact Operating Plan, Blueprint version and Group/Company/Business scope",
    )
    require(
        provisioning.scope_mode == operating_plan.scope_mode
        and provisioning.business_created
        and (provisioning.company_created if operating_plan.scope_mode.value == "proposed_platform_company"
             else not provisioning.company_created),
        "registry_scope_mode",
        "Registry scope mode and Company/Business creation flags do not match the Operating Plan",
    )
    require(
        role_packages.operating_plan_id == plan_identity[0]
        and role_packages.blueprint_id == plan_identity[1]
        and role_packages.blueprint_version == plan_identity[2]
        and (role_packages.group_id, role_packages.company_id, role_packages.business_id) == scope
        and (role_packages.scope.group_id, role_packages.scope.company_id, role_packages.scope.business_id) == scope,
        "role_package_scope_binding",
        "Role package set is not bound to the exact Operating Plan and scope",
    )
    require(
        workflow_specs.operating_plan_id == plan_identity[0]
        and workflow_specs.role_package_set_id == role_packages.package_set_id
        and (workflow_specs.group_id, workflow_specs.company_id, workflow_specs.business_id) == scope
        and (workflow_specs.scope.group_id, workflow_specs.scope.company_id, workflow_specs.scope.business_id) == scope,
        "workflow_scope_binding",
        "Workflow specifications are not bound to the exact Operating Plan, role package set and scope",
    )
    require(
        environment_plan.operating_plan_id == plan_identity[0]
        and environment_plan.role_package_set_id == role_packages.package_set_id
        and (environment_plan.group_id, environment_plan.company_id, environment_plan.business_id) == scope
        and (environment_plan.scope.group_id, environment_plan.scope.company_id, environment_plan.scope.business_id) == scope
        and environment_plan.environment == "non_production"
        and environment_plan.status == "draft",
        "environment_scope_binding",
        "Environment plan is not the matching non-production DRAFT plan for this exact scope",
    )
    require(
        readiness.operating_plan_id == plan_identity[0]
        and readiness.blueprint_id == plan_identity[1]
        and readiness.blueprint_version == plan_identity[2],
        "readiness_snapshot_binding",
        "Readiness snapshot does not refer to the exact Operating Plan and Blueprint version",
    )

    latest_readiness = readiness_repository.get_latest_for_operating_plan(operating_plan.plan_id)
    require(
        latest_readiness is not None and latest_readiness == readiness,
        "readiness_latest_snapshot",
        "Preflight must use the exact latest persisted readiness snapshot for this Operating Plan",
    )

    expected_roles = {name.casefold() for name in operating_plan.workforce_role_packages}
    actual_roles = {item.role_title.casefold() for item in role_packages.packages}
    require(actual_roles == expected_roles, "role_coverage", "Role package coverage differs from the Operating Plan")
    expected_workflows = {name.casefold() for name in operating_plan.workflows}
    actual_workflows = {item.workflow_name.casefold() for item in workflow_specs.workflows}
    require(actual_workflows == expected_workflows, "workflow_coverage", "Workflow specification coverage differs from the Operating Plan")
    role_names = actual_roles
    workflow_roles = {
        step.accountable_role_title.casefold()
        for workflow in workflow_specs.workflows for step in workflow.steps
    }
    require(workflow_roles.issubset(role_names), "workflow_accountability", "A workflow step refers to a role outside the scoped role package set")
    require(
        {item.system_name for item in environment_plan.systems} == set(operating_plan.systems)
        and {item.interface_name for item in environment_plan.interfaces} == set(operating_plan.interfaces)
        and {item.domain_name for item in environment_plan.data_domains} == set(operating_plan.data_domains)
        and {item.integration_ref for item in environment_plan.integrations} == set(operating_plan.integration_requirements),
        "environment_coverage",
        "Environment system, interface, data-domain or integration coverage differs from the Operating Plan",
    )
    require(
        all(
            item.accountable_role_title.casefold() in role_names
            for components in (
                environment_plan.data_domains,
                environment_plan.systems,
                environment_plan.integrations,
                environment_plan.interfaces,
            )
            for item in components
        ),
        "environment_role_accountability",
        "A data domain, system, integration or interface refers to a role outside the scoped role package set",
    )
    ready_dimensions = {
        item.dimension for item in readiness.assessments
        if item.state.value == "ready"
    }
    require(
        ready_dimensions == set(ReadinessDimension),
        "four_dimensional_readiness",
        "All four independent readiness dimensions must be READY with their evidence and independent review",
    )

    no_side_effects = (
        provisioning.legal_entity_created is False
        and provisioning.permissions_granted is False
        and provisioning.workforce_provisioned is False
        and provisioning.systems_provisioned is False
        and provisioning.launch_authorized is False
        and operating_plan.assignments_created is False
        and operating_plan.permissions_granted is False
        and operating_plan.systems_deployed is False
        and operating_plan.interfaces_published is False
        and operating_plan.legal_entity_created is False
        and operating_plan.launch_authorized is False
        and role_packages.assignments_created is False
        and role_packages.identities_created is False
        and role_packages.permissions_granted is False
        and role_packages.tools_enabled is False
        and workflow_specs.activated is False
        and workflow_specs.external_triggers_enabled is False
        and workflow_specs.scheduled_execution_enabled is False
        and environment_plan.systems_deployed is False
        and environment_plan.integrations_connected is False
        and environment_plan.interfaces_published is False
        and environment_plan.production_enabled is False
    )
    require(no_side_effects, "non_activation_invariants", "One or more source records indicate an activation or provisioning side effect")

    return CompanyFactoryPreflightResult(
        preflight_id=preflight_id,
        operating_plan_id=operating_plan.plan_id,
        blueprint_id=operating_plan.blueprint_id,
        blueprint_version=operating_plan.blueprint_version,
        provisioning_id=provisioning.provisioning_id,
        role_package_set_id=role_packages.package_set_id,
        workflow_spec_set_id=workflow_specs.spec_set_id,
        environment_plan_id=environment_plan.environment_plan_id,
        readiness_assessment_set_id=readiness.assessment_set_id,
        state=(CompanyFactoryPreflightState.BLOCKED if blockers
               else CompanyFactoryPreflightState.READY_FOR_OWNER_DECISION),
        checks_passed=tuple(checks),
        blockers=tuple(blockers),
    )


class CompanyFactoryPreflightConflict(RuntimeError):
    pass


class CompanyFactoryPreflightNotFound(RuntimeError):
    pass


class SQLiteCompanyFactoryPreflightRepository:
    """Append-only storage for non-authorizing Company Factory preflight evidence."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed SQLite connection is required")
        self.connection = connection
        connection.execute(
            """CREATE TABLE IF NOT EXISTS group_company_factory_preflights (
                preflight_id TEXT PRIMARY KEY,
                operating_plan_id TEXT NOT NULL,
                blueprint_id TEXT NOT NULL,
                blueprint_version INTEGER NOT NULL,
                state TEXT NOT NULL,
                record_json TEXT NOT NULL
            )"""
        )

    @staticmethod
    def _serialize(record: CompanyFactoryPreflightResult) -> str:
        data = asdict(record)
        data["state"] = record.state.value
        for field in ("checks_passed", "blockers"):
            data[field] = list(data[field])
        return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> CompanyFactoryPreflightResult:
        data = json.loads(raw)
        data["state"] = CompanyFactoryPreflightState(data["state"])
        data["checks_passed"] = tuple(data["checks_passed"])
        data["blockers"] = tuple(data["blockers"])
        return CompanyFactoryPreflightResult(**data)

    def create(self, record: CompanyFactoryPreflightResult) -> CompanyFactoryPreflightResult:
        if not isinstance(record, CompanyFactoryPreflightResult):
            raise TypeError("record must be a CompanyFactoryPreflightResult")
        try:
            self.connection.execute(
                "INSERT INTO group_company_factory_preflights VALUES (?,?,?,?,?,?)",
                (record.preflight_id, record.operating_plan_id, record.blueprint_id,
                 record.blueprint_version, record.state.value, self._serialize(record)),
            )
        except sqlite3.IntegrityError as exc:
            raise CompanyFactoryPreflightConflict(record.preflight_id) from exc
        return record

    def get(self, preflight_id: str) -> CompanyFactoryPreflightResult:
        row = self.connection.execute(
            "SELECT record_json FROM group_company_factory_preflights WHERE preflight_id=?",
            (preflight_id,),
        ).fetchone()
        if row is None:
            raise CompanyFactoryPreflightNotFound(preflight_id)
        return self._deserialize(row[0])
