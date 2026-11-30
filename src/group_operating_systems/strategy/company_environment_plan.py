"""Draft non-production system, data, integration and interface plans per Company."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from enum import StrEnum

from group_foundation.models import Scope
from .company_operating_plan import CompanyOperatingPlan
from .company_role_packages import CompanyRolePackageSet


class DataClassification(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


@dataclass(frozen=True, slots=True)
class CompanyDataDomainSpec:
    domain_name: str
    accountable_role_title: str
    classification: DataClassification
    retention_policy_ref: str
    isolation_requirement: str

    def __post_init__(self) -> None:
        for field in ("domain_name", "accountable_role_title", "retention_policy_ref", "isolation_requirement"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required; data classification and retention must not be inferred")
            object.__setattr__(self, field, value.strip())
        object.__setattr__(self, "classification", DataClassification(self.classification))


@dataclass(frozen=True, slots=True)
class CompanySystemSpec:
    system_name: str
    purpose: str
    accountable_role_title: str
    data_domains: tuple[str, ...]
    integration_refs: tuple[str, ...]
    target_environment: str = "non_production"

    def __post_init__(self) -> None:
        for field in ("system_name", "purpose", "accountable_role_title", "target_environment"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
            object.__setattr__(self, field, value.strip())
        for field in ("data_domains", "integration_refs"):
            values = getattr(self, field)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{field} must be a tuple of non-empty strings")
            if len(values) != len(set(values)):
                raise ValueError(f"{field} must not contain duplicates")
        if not self.data_domains:
            raise ValueError("Every system must declare its data domains")
        if self.target_environment != "non_production":
            raise ValueError("Company Factory environment planning is restricted to non-production")


@dataclass(frozen=True, slots=True)
class CompanyIntegrationSpec:
    integration_ref: str
    accountable_role_title: str
    purpose: str
    data_domains: tuple[str, ...]
    trust_boundary: str
    credential_mode: str

    def __post_init__(self) -> None:
        for field in ("integration_ref", "accountable_role_title", "purpose", "trust_boundary", "credential_mode"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
            object.__setattr__(self, field, value.strip())
        if not isinstance(self.data_domains, tuple) or not self.data_domains or any(
            not isinstance(v, str) or not v.strip() for v in self.data_domains
        ):
            raise ValueError("Integration data domains must be explicit")
        if len(self.data_domains) != len(set(self.data_domains)):
            raise ValueError("Integration data domains must be unique")


@dataclass(frozen=True, slots=True)
class CompanyInterfaceSpec:
    interface_name: str
    audience: str
    purpose: str
    accountable_role_title: str
    exposed_data_domains: tuple[str, ...]
    authentication_requirement: str
    disclosure_requirements: tuple[str, ...]
    publication_state: str = "not_published"

    def __post_init__(self) -> None:
        for field in ("interface_name", "audience", "purpose", "accountable_role_title", "authentication_requirement"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
            object.__setattr__(self, field, value.strip())
        for field in ("exposed_data_domains", "disclosure_requirements"):
            values = getattr(self, field)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{field} must be a tuple of non-empty strings")
            if len(values) != len(set(values)):
                raise ValueError(f"{field} must not contain duplicates")
        if self.publication_state != "not_published":
            raise ValueError("Company interfaces must remain unpublished during planning")


@dataclass(frozen=True, slots=True)
class CompanyEnvironmentPlan:
    environment_plan_id: str
    operating_plan_id: str
    role_package_set_id: str
    group_id: str
    company_id: str
    business_id: str
    scope: Scope
    data_domains: tuple[CompanyDataDomainSpec, ...]
    systems: tuple[CompanySystemSpec, ...]
    integrations: tuple[CompanyIntegrationSpec, ...]
    interfaces: tuple[CompanyInterfaceSpec, ...]
    security_controls: tuple[str, ...]
    environment: str
    created_by: str
    created_at: str
    status: str = "draft"
    systems_deployed: bool = False
    integrations_connected: bool = False
    interfaces_published: bool = False
    production_enabled: bool = False

    def __post_init__(self) -> None:
        for field in ("environment_plan_id", "operating_plan_id", "role_package_set_id",
                      "group_id", "company_id", "business_id", "created_by", "created_at"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
        if not isinstance(self.scope, Scope) or (
            self.scope.group_id, self.scope.company_id, self.scope.business_id
        ) != (self.group_id, self.company_id, self.business_id):
            raise ValueError("Environment plan must use exact Group/Company/Business scope")
        for field, expected_type in (
            ("data_domains", CompanyDataDomainSpec), ("systems", CompanySystemSpec),
            ("integrations", CompanyIntegrationSpec), ("interfaces", CompanyInterfaceSpec),
        ):
            values = getattr(self, field)
            if not isinstance(values, tuple) or any(not isinstance(v, expected_type) for v in values):
                raise ValueError(f"{field} must be a tuple of {expected_type.__name__}")
        if not self.data_domains or not self.systems or not self.interfaces:
            raise ValueError("Data domains, systems and interfaces must be explicitly specified")
        if not isinstance(self.security_controls, tuple) or not self.security_controls or any(
            not isinstance(v, str) or not v.strip() for v in self.security_controls
        ):
            raise ValueError("Security controls must be explicit")
        if self.environment != "non_production" or self.status != "draft":
            raise ValueError("Environment plan remains DRAFT and non-production only")
        if any((self.systems_deployed, self.integrations_connected, self.interfaces_published, self.production_enabled)):
            raise ValueError("Environment planning cannot deploy, connect, publish or enable production")


class CompanyEnvironmentPlanError(ValueError):
    pass


def build_company_environment_plan(
    operating_plan: CompanyOperatingPlan,
    role_packages: CompanyRolePackageSet,
    *,
    data_domains: tuple[CompanyDataDomainSpec, ...],
    systems: tuple[CompanySystemSpec, ...],
    integrations: tuple[CompanyIntegrationSpec, ...],
    interfaces: tuple[CompanyInterfaceSpec, ...],
    security_controls: tuple[str, ...],
    environment_plan_id: str,
    created_by: str,
    created_at: str,
) -> CompanyEnvironmentPlan:
    if not isinstance(operating_plan, CompanyOperatingPlan) or not isinstance(role_packages, CompanyRolePackageSet):
        raise TypeError("A CompanyOperatingPlan and matching CompanyRolePackageSet are required")
    if role_packages.operating_plan_id != operating_plan.plan_id or (
        role_packages.group_id, role_packages.company_id, role_packages.business_id
    ) != (operating_plan.group_id, operating_plan.company_id, operating_plan.business_id):
        raise CompanyEnvironmentPlanError("Role package set does not match the operating plan scope")
    role_names = {p.role_title.casefold() for p in role_packages.packages}
    if not all(isinstance(collection, tuple) for collection in (data_domains, systems, integrations, interfaces)):
        raise TypeError("All environment specification collections must be tuples")
    if {d.domain_name for d in data_domains} != set(operating_plan.data_domains):
        raise CompanyEnvironmentPlanError("Data-domain coverage must exactly match the Operating Plan")
    if {s.system_name for s in systems} != set(operating_plan.systems):
        raise CompanyEnvironmentPlanError("System coverage must exactly match the Operating Plan")
    if {i.integration_ref for i in integrations} != set(operating_plan.integration_requirements):
        raise CompanyEnvironmentPlanError("Integration coverage must exactly match the Operating Plan")
    if {i.interface_name for i in interfaces} != set(operating_plan.interfaces):
        raise CompanyEnvironmentPlanError("Interface coverage must exactly match the Operating Plan")
    domain_names = set(operating_plan.data_domains)
    integration_refs = set(operating_plan.integration_requirements)
    for record in (*data_domains, *systems, *integrations, *interfaces):
        if record.accountable_role_title.casefold() not in role_names:
            raise CompanyEnvironmentPlanError("Every environment component must have an accountable role from the scoped role package set")
    if any(not set(s.data_domains).issubset(domain_names) or not set(s.integration_refs).issubset(integration_refs) for s in systems):
        raise CompanyEnvironmentPlanError("System references undeclared data domains or integrations")
    if any(not set(i.data_domains).issubset(domain_names) for i in integrations):
        raise CompanyEnvironmentPlanError("Integration references undeclared data domains")
    if any(not set(i.exposed_data_domains).issubset(domain_names) for i in interfaces):
        raise CompanyEnvironmentPlanError("Interface exposes an undeclared data domain")
    if any(not isinstance(i, CompanyInterfaceSpec) or i.publication_state != "not_published" for i in interfaces):
        raise CompanyEnvironmentPlanError("Interfaces must remain unpublished")
    return CompanyEnvironmentPlan(
        environment_plan_id=environment_plan_id, operating_plan_id=operating_plan.plan_id,
        role_package_set_id=role_packages.package_set_id, group_id=operating_plan.group_id,
        company_id=operating_plan.company_id, business_id=operating_plan.business_id,
        scope=Scope(operating_plan.group_id, operating_plan.company_id, operating_plan.business_id),
        data_domains=data_domains, systems=systems, integrations=integrations, interfaces=interfaces,
        security_controls=security_controls, environment="non_production",
        created_by=created_by, created_at=created_at,
    )


class CompanyEnvironmentPlanConflict(RuntimeError):
    pass


class CompanyEnvironmentPlanNotFound(RuntimeError):
    pass


class SQLiteCompanyEnvironmentPlanRepository:
    """Append-only SQLite storage for non-production environment plans."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed SQLite connection is required")
        self.connection = connection
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS group_company_environment_plans (
                environment_plan_id TEXT PRIMARY KEY,
                operating_plan_id TEXT NOT NULL UNIQUE,
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                record_json TEXT NOT NULL
            )"""
        )

    @staticmethod
    def _serialize(record: CompanyEnvironmentPlan) -> str:
        data = asdict(record)
        for field in ("data_domains", "systems", "integrations", "interfaces"):
            data[field] = [dict(item) for item in data[field]]
        data["scope"] = asdict(record.scope)
        return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> CompanyEnvironmentPlan:
        data = json.loads(raw)
        data["scope"] = Scope(**data["scope"])
        data["data_domains"] = tuple(CompanyDataDomainSpec(**{
            **item, "classification": DataClassification(item["classification"])
        }) for item in data["data_domains"])
        data["systems"] = tuple(CompanySystemSpec(**{
            **item, "data_domains": tuple(item["data_domains"]),
            "integration_refs": tuple(item["integration_refs"])
        }) for item in data["systems"])
        data["integrations"] = tuple(CompanyIntegrationSpec(**{
            **item, "data_domains": tuple(item["data_domains"])
        }) for item in data["integrations"])
        data["interfaces"] = tuple(CompanyInterfaceSpec(**{
            **item, "exposed_data_domains": tuple(item["exposed_data_domains"]),
            "disclosure_requirements": tuple(item["disclosure_requirements"])
        }) for item in data["interfaces"])
        data["security_controls"] = tuple(data["security_controls"])
        return CompanyEnvironmentPlan(**data)

    def create(self, record: CompanyEnvironmentPlan) -> CompanyEnvironmentPlan:
        if not isinstance(record, CompanyEnvironmentPlan):
            raise TypeError("record must be a CompanyEnvironmentPlan")
        try:
            self.connection.execute(
                "INSERT INTO group_company_environment_plans VALUES (?,?,?,?,?,?)",
                (record.environment_plan_id, record.operating_plan_id, record.group_id,
                 record.company_id, record.business_id, self._serialize(record)),
            )
        except sqlite3.IntegrityError as exc:
            raise CompanyEnvironmentPlanConflict(record.operating_plan_id) from exc
        return record

    def get(self, environment_plan_id: str) -> CompanyEnvironmentPlan:
        row = self.connection.execute(
            "SELECT record_json FROM group_company_environment_plans WHERE environment_plan_id=?",
            (environment_plan_id,),
        ).fetchone()
        if row is None:
            raise CompanyEnvironmentPlanNotFound(environment_plan_id)
        return self._deserialize(row[0])
