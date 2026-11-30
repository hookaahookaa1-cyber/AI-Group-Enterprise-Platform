"""Company-specific operating plan prepared after planned registry provisioning.

This artifact composes the approved Blueprint with the exact planned registry
record. It describes intended functions, role packages, workflows, systems and
interfaces; it does not assign agents, grant permissions, deploy systems or launch.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from enum import StrEnum

from .company_blueprint import CompanyBlueprintRecord, CompanyBlueprintScopeMode
from .company_provisioning import (
    CompanyProvisioningRecord, CompanyProvisioningStatus,
)


class CompanyOperatingPlanError(ValueError):
    pass


class ReadinessState(StrEnum):
    NOT_ASSESSED = "not_assessed"
    IN_PROGRESS = "in_progress"
    READY = "ready"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class CompanyReadiness:
    digital: ReadinessState = ReadinessState.NOT_ASSESSED
    operational: ReadinessState = ReadinessState.NOT_ASSESSED
    commercial: ReadinessState = ReadinessState.NOT_ASSESSED
    legal_regulatory: ReadinessState = ReadinessState.NOT_ASSESSED

    def __post_init__(self) -> None:
        for field in ("digital", "operational", "commercial", "legal_regulatory"):
            object.__setattr__(self, field, ReadinessState(getattr(self, field)))


@dataclass(frozen=True, slots=True)
class CompanyOperatingPlan:
    plan_id: str
    blueprint_id: str
    blueprint_version: int
    provisioning_id: str
    group_id: str
    company_id: str
    business_id: str
    business_name: str
    scope_mode: CompanyBlueprintScopeMode
    functions: tuple[str, ...]
    workforce_role_packages: tuple[str, ...]
    workflows: tuple[str, ...]
    systems: tuple[str, ...]
    interfaces: tuple[str, ...]
    data_domains: tuple[str, ...]
    integration_requirements: tuple[str, ...]
    risk_controls: tuple[str, ...]
    central_shared_service_dependencies: tuple[str, ...]
    readiness: CompanyReadiness
    evidence_refs: tuple[str, ...]
    assumptions: tuple[str, ...]
    unknowns: tuple[str, ...]
    created_by: str
    created_at: str
    status: str = "draft"
    assignments_created: bool = False
    permissions_granted: bool = False
    systems_deployed: bool = False
    interfaces_published: bool = False
    legal_entity_created: bool = False
    launch_authorized: bool = False

    def __post_init__(self) -> None:
        for field in (
            "plan_id", "blueprint_id", "provisioning_id", "group_id",
            "company_id", "business_id", "business_name", "created_by", "created_at",
        ):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
        if isinstance(self.blueprint_version, bool) or not isinstance(self.blueprint_version, int) or self.blueprint_version < 1:
            raise ValueError("blueprint_version must be a positive integer")
        object.__setattr__(self, "scope_mode", CompanyBlueprintScopeMode(self.scope_mode))
        if self.status != "draft":
            raise ValueError("Company operating plans must remain DRAFT until a separately governed activation")
        for field in (
            "functions", "workforce_role_packages", "workflows", "systems",
            "interfaces", "data_domains", "integration_requirements",
            "risk_controls", "central_shared_service_dependencies",
            "evidence_refs", "assumptions", "unknowns",
        ):
            values = getattr(self, field)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{field} must be a tuple of non-empty strings")
            if len(values) != len(set(values)):
                raise ValueError(f"{field} must not contain duplicates")
            if not values and field in {
                "functions", "workforce_role_packages", "workflows", "systems",
                "interfaces", "data_domains", "risk_controls",
            }:
                raise ValueError(f"{field} must not be empty")
        if not isinstance(self.readiness, CompanyReadiness):
            raise TypeError("readiness must be a CompanyReadiness record")
        if any(getattr(self, field) is not False for field in (
            "assignments_created", "permissions_granted", "systems_deployed",
            "interfaces_published", "legal_entity_created", "launch_authorized",
        )):
            raise ValueError("Preparing an operating plan cannot perform operational or legal side effects")


def build_company_operating_plan(
    blueprint: CompanyBlueprintRecord,
    provisioning: CompanyProvisioningRecord,
    *,
    plan_id: str,
    created_by: str,
    created_at: str,
) -> CompanyOperatingPlan:
    """Compose a company-specific DRAFT plan from exact, matching approved records."""
    if not isinstance(blueprint, CompanyBlueprintRecord):
        raise TypeError("blueprint must be a CompanyBlueprintRecord")
    if not isinstance(provisioning, CompanyProvisioningRecord):
        raise TypeError("provisioning must be a CompanyProvisioningRecord")
    if provisioning.status != CompanyProvisioningStatus.REGISTERED_PLANNED:
        raise CompanyOperatingPlanError("The registry record must remain registered_planned")
    if (
        provisioning.blueprint_id != blueprint.blueprint_id
        or provisioning.blueprint_version != blueprint.version
        or provisioning.scope_mode != blueprint.scope_mode
        or provisioning.group_id != blueprint.scope.group_id
    ):
        raise CompanyOperatingPlanError("Provisioning record does not match the exact Blueprint version and Group scope")
    if blueprint.scope_mode == CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY:
        if not provisioning.company_created:
            raise CompanyOperatingPlanError("A proposed platform Company requires its matching planned Company record")
    elif provisioning.company_created:
        raise CompanyOperatingPlanError("An existing-Company venture must not create another Company record")
    if not provisioning.business_created:
        raise CompanyOperatingPlanError("A planned Business registry record is required")
    if any((
        provisioning.legal_entity_created, provisioning.permissions_granted,
        provisioning.workforce_provisioned, provisioning.systems_provisioned,
        provisioning.launch_authorized,
    )):
        raise CompanyOperatingPlanError("Registry provisioning record contains forbidden side effects")
    return CompanyOperatingPlan(
        plan_id=plan_id,
        blueprint_id=blueprint.blueprint_id,
        blueprint_version=blueprint.version,
        provisioning_id=provisioning.provisioning_id,
        group_id=provisioning.group_id,
        company_id=provisioning.company_id,
        business_id=provisioning.business_id,
        business_name=blueprint.proposed_business_name,
        scope_mode=blueprint.scope_mode,
        functions=blueprint.functions,
        workforce_role_packages=blueprint.workforce_roles,
        workflows=blueprint.workflows,
        systems=blueprint.systems,
        interfaces=blueprint.interfaces,
        data_domains=blueprint.data_domains,
        integration_requirements=blueprint.integrations,
        risk_controls=blueprint.risk_controls,
        central_shared_service_dependencies=blueprint.dependencies,
        readiness=CompanyReadiness(),
        evidence_refs=blueprint.evidence_refs,
        assumptions=blueprint.assumptions,
        unknowns=blueprint.unknowns,
        created_by=created_by,
        created_at=created_at,
    )


class CompanyOperatingPlanConflict(RuntimeError):
    pass


class CompanyOperatingPlanNotFound(RuntimeError):
    pass


class SQLiteCompanyOperatingPlanRepository:
    """Append-only SQLite store; caller owns transaction and connection lifecycle."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed SQLite connection is required")
        self.connection = connection
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS group_company_operating_plans (
                plan_id TEXT PRIMARY KEY,
                blueprint_id TEXT NOT NULL,
                blueprint_version INTEGER NOT NULL,
                provisioning_id TEXT NOT NULL UNIQUE,
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE(blueprint_id, blueprint_version)
            )"""
        )

    @staticmethod
    def _serialize(plan: CompanyOperatingPlan) -> str:
        data = asdict(plan)
        data["scope_mode"] = plan.scope_mode.value
        data["readiness"] = {
            key: value.value for key, value in (
                ("digital", plan.readiness.digital),
                ("operational", plan.readiness.operational),
                ("commercial", plan.readiness.commercial),
                ("legal_regulatory", plan.readiness.legal_regulatory),
            )
        }
        return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> CompanyOperatingPlan:
        data = json.loads(raw)
        data["scope_mode"] = CompanyBlueprintScopeMode(data["scope_mode"])
        data["readiness"] = CompanyReadiness(**data["readiness"])
        for field in (
            "functions", "workforce_role_packages", "workflows", "systems",
            "interfaces", "data_domains", "integration_requirements",
            "risk_controls", "central_shared_service_dependencies",
            "evidence_refs", "assumptions", "unknowns",
        ):
            data[field] = tuple(data[field])
        return CompanyOperatingPlan(**data)

    def create(self, plan: CompanyOperatingPlan) -> CompanyOperatingPlan:
        if not isinstance(plan, CompanyOperatingPlan):
            raise TypeError("plan must be a CompanyOperatingPlan")
        try:
            self.connection.execute(
                """INSERT INTO group_company_operating_plans VALUES (?,?,?,?,?,?,?,?)""",
                (
                    plan.plan_id, plan.blueprint_id, plan.blueprint_version,
                    plan.provisioning_id, plan.group_id, plan.company_id,
                    plan.business_id, self._serialize(plan),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise CompanyOperatingPlanConflict(plan.blueprint_id) from exc
        return plan

    def get(self, plan_id: str) -> CompanyOperatingPlan:
        row = self.connection.execute(
            "SELECT record_json FROM group_company_operating_plans WHERE plan_id=?",
            (plan_id,),
        ).fetchone()
        if row is None:
            raise CompanyOperatingPlanNotFound(plan_id)
        return self._deserialize(row[0])

    def get_for_blueprint(self, blueprint_id: str, version: int) -> CompanyOperatingPlan:
        row = self.connection.execute(
            """SELECT record_json FROM group_company_operating_plans
               WHERE blueprint_id=? AND blueprint_version=?""",
            (blueprint_id, version),
        ).fetchone()
        if row is None:
            raise CompanyOperatingPlanNotFound(f"{blueprint_id}@{version}")
        return self._deserialize(row[0])
