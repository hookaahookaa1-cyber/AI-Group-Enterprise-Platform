"""Draft, company-scoped workforce role packages for Company Factory.

Role packages are specifications, not workforce assignments or access grants.
Permission references remain proposals until separately reviewed and Owner-approved.
"""
from __future__ import annotations

import json
import math
import sqlite3
from dataclasses import asdict, dataclass

from group_foundation.models import Scope
from group_operating_systems.workforce.competency import ProficiencyLevel
from .company_operating_plan import CompanyOperatingPlan


class CompanyRolePackageError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class RolePackageSpec:
    role_title: str
    function: str
    purpose: str
    proposed_permission_refs: tuple[str, ...]
    required_competencies: tuple[str, ...]
    proposed_tool_refs: tuple[str, ...] = ()
    required_competency_levels: tuple[tuple[str, ProficiencyLevel], ...] = ()
    estimated_effort_hours: float | None = None
    required_concurrent_task_slots: int | None = None
    required_qualification_refs: tuple[str, ...] = ()
    required_experience_months: tuple[tuple[str, int], ...] = ()
    required_agent_capability_ids: tuple[str, ...] = ()
    required_agent_tool_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field in ("role_title", "function", "purpose"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
            object.__setattr__(self, field, value.strip())
        for field in ("proposed_permission_refs", "required_competencies", "proposed_tool_refs", "required_qualification_refs", "required_agent_capability_ids", "required_agent_tool_refs"):
            values = getattr(self, field)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{field} must be a tuple of non-empty strings")
            if len(values) != len(set(values)):
                raise ValueError(f"{field} must not contain duplicates")
        if not self.proposed_permission_refs:
            raise ValueError("Every role package must state its proposed permission boundary")
        if not self.required_competencies:
            raise ValueError("Every role package must state required competencies")
        if not isinstance(self.required_competency_levels, tuple):
            raise TypeError("required_competency_levels must be a tuple of (competency_id, proficiency) pairs")
        normalized_levels = []
        for item in self.required_competency_levels:
            if not isinstance(item, tuple) or len(item) != 2:
                raise ValueError("Each competency threshold must be a (competency_id, proficiency) pair")
            competency_id, level = item
            if not isinstance(competency_id, str) or not competency_id.strip():
                raise ValueError("Competency threshold IDs must be non-empty strings")
            normalized_level = ProficiencyLevel(level)
            if normalized_level == ProficiencyLevel.NOT_ASSESSED:
                raise ValueError("NOT_ASSESSED cannot be a minimum competency threshold")
            normalized_levels.append((competency_id.strip(), normalized_level))
        if len({key for key, _ in normalized_levels}) != len(normalized_levels):
            raise ValueError("Competency thresholds must not contain duplicate IDs")
        if {key for key, _ in normalized_levels} != set(self.required_competencies):
            raise ValueError("Every required competency must have exactly one demonstrated minimum proficiency")
        object.__setattr__(self, "required_competency_levels", tuple(normalized_levels))
        if not isinstance(self.required_experience_months, tuple):
            raise TypeError("required_experience_months must be a tuple of (domain_id, minimum_months) pairs")
        normalized_experience = []
        for item in self.required_experience_months:
            if not isinstance(item, tuple) or len(item) != 2:
                raise ValueError("Each experience requirement must be a (domain_id, minimum_months) pair")
            domain_id, months = item
            if not isinstance(domain_id, str) or not domain_id.strip():
                raise ValueError("Experience domain IDs must be non-empty exact identifiers")
            if isinstance(months, bool) or not isinstance(months, int) or months < 1:
                raise ValueError("Minimum experience months must be a positive integer")
            normalized_experience.append((domain_id.strip(), months))
        if len({key for key, _ in normalized_experience}) != len(normalized_experience):
            raise ValueError("Experience domain requirements must not contain duplicate IDs")
        object.__setattr__(self, "required_experience_months", tuple(normalized_experience))
        if self.estimated_effort_hours is not None:
            if (
                isinstance(self.estimated_effort_hours, bool)
                or not isinstance(self.estimated_effort_hours, (int, float))
                or not math.isfinite(self.estimated_effort_hours)
                or self.estimated_effort_hours <= 0
            ):
                raise ValueError("estimated_effort_hours must be a finite positive number")
        if self.required_concurrent_task_slots is not None:
            if (
                isinstance(self.required_concurrent_task_slots, bool)
                or not isinstance(self.required_concurrent_task_slots, int)
                or self.required_concurrent_task_slots < 1
            ):
                raise ValueError("required_concurrent_task_slots must be a positive integer")
        for ref in (*self.proposed_tool_refs, *self.required_agent_tool_refs):
            if "@" not in ref:
                raise ValueError("Tool references must identify exact tool_id@version values")


@dataclass(frozen=True, slots=True)
class CompanyRolePackageSet:
    package_set_id: str
    operating_plan_id: str
    blueprint_id: str
    blueprint_version: int
    group_id: str
    company_id: str
    business_id: str
    scope: Scope
    packages: tuple[RolePackageSpec, ...]
    created_by: str
    created_at: str
    status: str = "draft"
    assignments_created: bool = False
    identities_created: bool = False
    permissions_granted: bool = False
    tools_enabled: bool = False

    def __post_init__(self) -> None:
        for field in ("package_set_id", "operating_plan_id", "blueprint_id", "group_id",
                      "company_id", "business_id", "created_by", "created_at"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
        if isinstance(self.blueprint_version, bool) or not isinstance(self.blueprint_version, int) or self.blueprint_version < 1:
            raise ValueError("blueprint_version must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if (self.scope.group_id, self.scope.company_id, self.scope.business_id) != (
            self.group_id, self.company_id, self.business_id
        ):
            raise ValueError("Role package scope must exactly match its planned Company and Business")
        if not isinstance(self.packages, tuple) or not self.packages or any(
            not isinstance(p, RolePackageSpec) for p in self.packages
        ):
            raise ValueError("At least one valid RolePackageSpec is required")
        titles = [p.role_title.casefold() for p in self.packages]
        if len(titles) != len(set(titles)):
            raise ValueError("Role package titles must be unique within the Company scope")
        if self.status != "draft":
            raise ValueError("Role package sets remain DRAFT until separately governed approval")
        if any(getattr(self, field) is not False for field in (
            "assignments_created", "identities_created", "permissions_granted", "tools_enabled"
        )):
            raise ValueError("Role package design cannot create workforce or access side effects")


def build_company_role_package_set(
    operating_plan: CompanyOperatingPlan,
    packages: tuple[RolePackageSpec, ...],
    *,
    package_set_id: str,
    created_by: str,
    created_at: str,
) -> CompanyRolePackageSet:
    if not isinstance(operating_plan, CompanyOperatingPlan):
        raise TypeError("operating_plan must be a CompanyOperatingPlan")
    if operating_plan.status != "draft" or operating_plan.launch_authorized:
        raise CompanyRolePackageError("Only a non-activated draft operating plan can be used")
    if not isinstance(packages, tuple) or any(not isinstance(p, RolePackageSpec) for p in packages):
        raise TypeError("packages must be a tuple of RolePackageSpec")
    expected = {name.casefold() for name in operating_plan.workforce_role_packages}
    supplied = {p.role_title.casefold() for p in packages}
    if supplied != expected:
        missing, extra = sorted(expected - supplied), sorted(supplied - expected)
        raise CompanyRolePackageError(f"Role coverage mismatch; missing={missing}; extra={extra}")
    allowed_functions = set(operating_plan.functions)
    if any(p.function not in allowed_functions for p in packages):
        raise CompanyRolePackageError("Each role must map to a function declared in the Company Operating Plan")
    return CompanyRolePackageSet(
        package_set_id=package_set_id,
        operating_plan_id=operating_plan.plan_id,
        blueprint_id=operating_plan.blueprint_id,
        blueprint_version=operating_plan.blueprint_version,
        group_id=operating_plan.group_id,
        company_id=operating_plan.company_id,
        business_id=operating_plan.business_id,
        scope=Scope(operating_plan.group_id, operating_plan.company_id, operating_plan.business_id),
        packages=packages,
        created_by=created_by,
        created_at=created_at,
    )


class CompanyRolePackageConflict(RuntimeError):
    pass


class CompanyRolePackageNotFound(RuntimeError):
    pass


class SQLiteCompanyRolePackageRepository:
    """Append-only SQLite storage; transaction ownership stays with the caller."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed SQLite connection is required")
        self.connection = connection
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS group_company_role_package_sets (
                package_set_id TEXT PRIMARY KEY,
                operating_plan_id TEXT NOT NULL UNIQUE,
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                record_json TEXT NOT NULL
            )"""
        )

    @staticmethod
    def _serialize(record: CompanyRolePackageSet) -> str:
        data = asdict(record)
        return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> CompanyRolePackageSet:
        data = json.loads(raw)
        data["scope"] = Scope(**data["scope"])
        data["packages"] = tuple(RolePackageSpec(**{
            **p,
            "proposed_permission_refs": tuple(p["proposed_permission_refs"]),
            "required_competencies": tuple(p["required_competencies"]),
            "proposed_tool_refs": tuple(p["proposed_tool_refs"]),
            "required_competency_levels": tuple((item[0], ProficiencyLevel(item[1])) for item in p["required_competency_levels"]),
            "required_qualification_refs": tuple(p.get("required_qualification_refs", ())),
            "required_experience_months": tuple((item[0], item[1]) for item in p.get("required_experience_months", ())),
            "required_agent_capability_ids": tuple(p.get("required_agent_capability_ids", ())),
            "required_agent_tool_refs": tuple(p.get("required_agent_tool_refs", ())),
        }) for p in data["packages"])
        return CompanyRolePackageSet(**data)

    def create(self, record: CompanyRolePackageSet) -> CompanyRolePackageSet:
        if not isinstance(record, CompanyRolePackageSet):
            raise TypeError("record must be a CompanyRolePackageSet")
        try:
            self.connection.execute(
                "INSERT INTO group_company_role_package_sets VALUES (?,?,?,?,?,?)",
                (record.package_set_id, record.operating_plan_id, record.group_id,
                 record.company_id, record.business_id, self._serialize(record)),
            )
        except sqlite3.IntegrityError as exc:
            raise CompanyRolePackageConflict(record.operating_plan_id) from exc
        return record

    def get(self, package_set_id: str) -> CompanyRolePackageSet:
        row = self.connection.execute(
            "SELECT record_json FROM group_company_role_package_sets WHERE package_set_id=?",
            (package_set_id,),
        ).fetchone()
        if row is None:
            raise CompanyRolePackageNotFound(package_set_id)
        return self._deserialize(row[0])
