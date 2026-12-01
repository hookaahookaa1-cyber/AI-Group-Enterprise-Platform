"""Non-activating Company Factory workforce/operating-model preparation."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import math
import json
import sqlite3

from group_foundation.models import AssignmentStatus, Scope
from group_foundation.repository import AuditEvent
from group_operating_systems.workforce.competency import ProficiencyLevel
from .company_factory_owner_decision import (
    COMPANY_FACTORY_NEXT_STAGE, COMPANY_FACTORY_OWNER_DECISION_ACTION,
    CompanyFactoryOwnerDecisionError, CompanyFactorySourceChainReader,
    SQLiteCompanyFactoryOwnerDecisionRepository,
)
from .company_operating_plan import CompanyOperatingPlan
from .company_role_packages import CompanyRolePackageSet
from .company_workflow_specs import CompanyWorkflowSpecSet
from .company_environment_plan import CompanyEnvironmentPlan


class CompanyFactoryWorkforcePreparationError(RuntimeError):
    """The workforce preparation stage is not authorized or its source chain is invalid."""


class CompanyFactoryWorkforcePreparationConflict(RuntimeError):
    """A duplicate immutable workforce preparation artifact was rejected."""


class CompanyFactoryWorkforcePreparationNotFound(RuntimeError):
    """The requested workforce preparation artifact does not exist."""


@dataclass(frozen=True, slots=True)
class CompanyWorkforceRolePreparation:
    role_title: str
    function: str
    purpose: str
    required_competencies: tuple[str, ...]
    required_competency_levels: tuple[tuple[str, ProficiencyLevel], ...]
    proposed_permission_refs: tuple[str, ...]
    proposed_tool_refs: tuple[str, ...]
    accountable_workflow_steps: tuple[str, ...]
    accountable_data_domains: tuple[str, ...]
    accountable_systems: tuple[str, ...]
    accountable_integrations: tuple[str, ...]
    accountable_interfaces: tuple[str, ...]
    estimated_effort_hours: float | None = None
    required_concurrent_task_slots: int | None = None
    required_qualification_refs: tuple[str, ...] = ()
    required_experience_months: tuple[tuple[str, int], ...] = ()
    required_agent_capability_ids: tuple[str, ...] = ()
    required_agent_tool_refs: tuple[str, ...] = ()
    staffing_status: str = "not_assessed"
    candidate_employee_ids: tuple[str, ...] = ()
    candidate_principal_refs: tuple[str, ...] = ()
    assignment_created: bool = False
    identity_created: bool = False
    permissions_granted: bool = False
    tools_enabled: bool = False

    def __post_init__(self) -> None:
        for field in ("role_title", "function", "purpose"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
        for field in (
            "required_competencies", "proposed_permission_refs", "proposed_tool_refs",
            "required_agent_capability_ids", "required_agent_tool_refs",
            "accountable_workflow_steps", "accountable_data_domains", "accountable_systems",
            "accountable_integrations", "accountable_interfaces", "candidate_employee_ids",
            "candidate_principal_refs",
        ):
            values = getattr(self, field)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{field} must be a tuple of non-empty strings")
            if len(values) != len(set(values)):
                raise ValueError(f"{field} must not contain duplicates")
        if not self.required_competencies or not self.proposed_permission_refs:
            raise ValueError("Role preparation must preserve competency and proposed permission requirements")
        if not isinstance(self.required_competency_levels, tuple):
            raise TypeError("required_competency_levels must be a tuple")
        normalized_levels = tuple((key, ProficiencyLevel(level)) for key, level in self.required_competency_levels)
        if {key for key, _ in normalized_levels} != set(self.required_competencies) or len(normalized_levels) != len(self.required_competencies):
            raise ValueError("Every required competency must retain exactly one minimum proficiency")
        if any(level == ProficiencyLevel.NOT_ASSESSED for _, level in normalized_levels):
            raise ValueError("NOT_ASSESSED cannot qualify as a role competency threshold")
        object.__setattr__(self, "required_competency_levels", normalized_levels)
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
        for ref in self.required_agent_tool_refs:
            if "@" not in ref:
                raise ValueError("Required agent tools must identify exact tool_id@version values")
        if not self.accountable_workflow_steps:
            raise ValueError("Every prepared role must own at least one declared workflow step")
        if self.estimated_effort_hours is not None and (
            isinstance(self.estimated_effort_hours, bool)
            or not isinstance(self.estimated_effort_hours, (int, float))
            or not math.isfinite(self.estimated_effort_hours)
            or self.estimated_effort_hours <= 0
        ):
            raise ValueError("estimated_effort_hours must be finite and positive when supplied")
        if self.required_concurrent_task_slots is not None and (
            isinstance(self.required_concurrent_task_slots, bool)
            or not isinstance(self.required_concurrent_task_slots, int)
            or self.required_concurrent_task_slots < 1
        ):
            raise ValueError("required_concurrent_task_slots must be positive when supplied")
        if self.staffing_status != "not_assessed" or self.candidate_employee_ids or self.candidate_principal_refs:
            raise ValueError("Staffing remains NOT_ASSESSED until a separate D09 evidence-backed matching stage")
        if any((self.assignment_created, self.identity_created, self.permissions_granted, self.tools_enabled)):
            raise ValueError("Workforce preparation cannot assign, create identities, grant permissions or enable tools")


@dataclass(frozen=True, slots=True)
class CompanyWorkforceProvisioningPreparation:
    preparation_id: str
    owner_decision_id: str
    approval_request_id: str
    preflight_id: str
    blueprint_id: str
    blueprint_version: int
    operating_plan_id: str
    provisioning_id: str
    role_package_set_id: str
    workflow_spec_set_id: str
    environment_plan_id: str
    readiness_assessment_set_id: str
    readiness_assessment_version: int
    group_id: str
    company_id: str
    business_id: str
    roles: tuple[CompanyWorkforceRolePreparation, ...]
    created_by: str
    created_at: str
    status: str = "draft"
    assignments_created: bool = False
    identities_created: bool = False
    permissions_granted: bool = False
    tools_enabled: bool = False
    workforce_activated: bool = False

    def __post_init__(self) -> None:
        for field in (
            "preparation_id", "owner_decision_id", "approval_request_id", "preflight_id",
            "blueprint_id", "operating_plan_id", "provisioning_id", "role_package_set_id",
            "workflow_spec_set_id", "environment_plan_id", "readiness_assessment_set_id",
            "group_id", "company_id", "business_id", "created_by", "created_at",
        ):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
        for field in ("blueprint_version", "readiness_assessment_version"):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{field} must be a positive integer")
        if not isinstance(self.roles, tuple) or not self.roles or any(
            not isinstance(role, CompanyWorkforceRolePreparation) for role in self.roles
        ):
            raise ValueError("At least one CompanyWorkforceRolePreparation is required")
        if len({role.role_title.casefold() for role in self.roles}) != len(self.roles):
            raise ValueError("Prepared role titles must be unique")
        if self.status != "draft":
            raise ValueError("Workforce preparation remains DRAFT until separate governed assignment")
        if any((self.assignments_created, self.identities_created, self.permissions_granted,
                self.tools_enabled, self.workforce_activated)):
            raise ValueError("Workforce preparation cannot perform activation side effects")


def build_company_workforce_provisioning_preparation(
    *, preparation_id: str, owner_decision, preflight,
    operating_plan: CompanyOperatingPlan,
    role_packages: CompanyRolePackageSet,
    workflow_specs: CompanyWorkflowSpecSet,
    environment_plan: CompanyEnvironmentPlan,
    readiness, created_by: str, created_at: str,
) -> CompanyWorkforceProvisioningPreparation:
    """Build an exact-scope DRAFT workforce preparation artifact from approved inputs."""
    if owner_decision.authorized_next_stage != COMPANY_FACTORY_NEXT_STAGE:
        raise CompanyFactoryWorkforcePreparationError("Owner decision does not authorize workforce preparation")
    if getattr(preflight.state, "value", preflight.state) != "ready_for_owner_decision":
        raise CompanyFactoryWorkforcePreparationError("The exact preflight is not READY_FOR_OWNER_DECISION")
    if (
        operating_plan.plan_id != preflight.operating_plan_id
        or role_packages.package_set_id != preflight.role_package_set_id
        or workflow_specs.spec_set_id != preflight.workflow_spec_set_id
        or environment_plan.environment_plan_id != preflight.environment_plan_id
        or readiness.assessment_set_id != preflight.readiness_assessment_set_id
    ):
        raise CompanyFactoryWorkforcePreparationError("Preparation source IDs differ from the exact persisted preflight")
    expected_scope = (owner_decision.group_id, owner_decision.company_id, owner_decision.business_id)
    for source in (operating_plan, role_packages, workflow_specs, environment_plan):
        actual = (source.group_id, source.company_id, source.business_id)
        if actual != expected_scope:
            raise CompanyFactoryWorkforcePreparationError("A workforce preparation source has a mismatched Group/Company/Business scope")
    if (
        owner_decision.preflight_id != preflight.preflight_id
        or owner_decision.blueprint_id != preflight.blueprint_id
        or owner_decision.blueprint_version != preflight.blueprint_version
        or owner_decision.operating_plan_id != operating_plan.plan_id
        or owner_decision.role_package_set_id != role_packages.package_set_id
        or owner_decision.workflow_spec_set_id != workflow_specs.spec_set_id
        or owner_decision.environment_plan_id != environment_plan.environment_plan_id
        or owner_decision.readiness_assessment_set_id != readiness.assessment_set_id
        or owner_decision.readiness_assessment_version != readiness.assessment_version
    ):
        raise CompanyFactoryWorkforcePreparationError("Owner decision does not bind every exact source version")
    if (
        role_packages.operating_plan_id != operating_plan.plan_id
        or workflow_specs.operating_plan_id != operating_plan.plan_id
        or workflow_specs.role_package_set_id != role_packages.package_set_id
        or environment_plan.operating_plan_id != operating_plan.plan_id
        or environment_plan.role_package_set_id != role_packages.package_set_id
    ):
        raise CompanyFactoryWorkforcePreparationError("Operating Plan, role packages, workflows and environment plan do not share exact artifact bindings")

    roles = []
    for package in role_packages.packages:
        title = package.role_title.casefold()
        accountable_steps = tuple(
            f"{workflow.workflow_name}:{step.step_id}"
            for workflow in workflow_specs.workflows
            for step in workflow.steps
            if step.accountable_role_title.casefold() == title
        )
        data_domains = tuple(
            item.domain_name for item in environment_plan.data_domains
            if item.accountable_role_title.casefold() == title
        )
        systems = tuple(
            item.system_name for item in environment_plan.systems
            if item.accountable_role_title.casefold() == title
        )
        integrations = tuple(
            item.integration_ref for item in environment_plan.integrations
            if item.accountable_role_title.casefold() == title
        )
        interfaces = tuple(
            item.interface_name for item in environment_plan.interfaces
            if item.accountable_role_title.casefold() == title
        )
        roles.append(CompanyWorkforceRolePreparation(
            role_title=package.role_title, function=package.function, purpose=package.purpose,
            required_competencies=package.required_competencies,
            required_competency_levels=package.required_competency_levels,
            proposed_permission_refs=package.proposed_permission_refs,
            proposed_tool_refs=package.proposed_tool_refs,
            accountable_workflow_steps=accountable_steps,
            accountable_data_domains=data_domains, accountable_systems=systems,
            accountable_integrations=integrations, accountable_interfaces=interfaces,
            estimated_effort_hours=package.estimated_effort_hours,
            required_concurrent_task_slots=package.required_concurrent_task_slots,
            required_qualification_refs=package.required_qualification_refs,
            required_experience_months=package.required_experience_months,
            required_agent_capability_ids=package.required_agent_capability_ids,
            required_agent_tool_refs=package.required_agent_tool_refs,
        ))
    return CompanyWorkforceProvisioningPreparation(
        preparation_id=preparation_id, owner_decision_id=owner_decision.decision_id,
        approval_request_id=owner_decision.approval_request_id,
        preflight_id=preflight.preflight_id, blueprint_id=preflight.blueprint_id,
        blueprint_version=preflight.blueprint_version, operating_plan_id=operating_plan.plan_id,
        provisioning_id=preflight.provisioning_id, role_package_set_id=role_packages.package_set_id,
        workflow_spec_set_id=workflow_specs.spec_set_id,
        environment_plan_id=environment_plan.environment_plan_id,
        readiness_assessment_set_id=readiness.assessment_set_id,
        readiness_assessment_version=readiness.assessment_version,
        group_id=owner_decision.group_id, company_id=owner_decision.company_id,
        business_id=owner_decision.business_id, roles=tuple(roles),
        created_by=created_by, created_at=created_at,
    )


class FoundationD09WorkforcePlanningAuthorizer:
    """Require the active Group-scoped D09 HR assignment; this grants no Company access."""

    HR_DEPARTMENT_ID = "DEP-005"
    WORKFORCE_PREPARATION_PERMISSION = "company.factory.workforce.prepare"

    def __init__(self, foundation_repository) -> None:
        self.repository = foundation_repository

    def require_authorized_planner(
        self, employee_id: str, *, group_id: str, owner_employee_ids: frozenset[str] = frozenset(),
    ) -> None:
        employee = self.repository.employees.get(employee_id)
        if employee is None:
            raise CompanyFactoryWorkforcePreparationError("D09 planner must be a registered Foundation employee")
        if employee_id in owner_employee_ids:
            raise CompanyFactoryWorkforcePreparationError("Owner-linked workforce identities cannot prepare staffing plans")
        permission = self.repository.permission_catalog.get(self.WORKFORCE_PREPARATION_PERMISSION)
        if (
            permission is None
            or getattr(permission.status, "value", permission.status) != "active"
            or permission.owner_reserved
            or permission.approved_by != "OWNER"
        ):
            raise CompanyFactoryWorkforcePreparationError("The active non-reserved D09 workforce-preparation permission must be Owner-approved")
        for assignment in self.repository.assignments.values():
            role = self.repository.roles.get(assignment.role_id)
            if (
                assignment.employee_id == employee_id
                and assignment.status in (AssignmentStatus.ASSIGNED, AssignmentStatus.ACCEPTED, AssignmentStatus.IN_PROGRESS)
                and assignment.scope == Scope(group_id)
                and role is not None and role.department_id == self.HR_DEPARTMENT_ID
            ):
                authorized_mapping = any(
                    mapping.active
                    and mapping.role_id == assignment.role_id
                    and mapping.permission == self.WORKFORCE_PREPARATION_PERMISSION
                    and mapping.scope == Scope(group_id)
                    and mapping.approved_by == "OWNER"
                    for mapping in self.repository.role_permissions.values()
                )
                if authorized_mapping:
                    return
        raise CompanyFactoryWorkforcePreparationError(
            "An active Group-scoped D09 HR assignment and Owner-approved role permission mapping are required"
        )


class SQLiteCompanyWorkforcePreparationRepository:
    """Append-only reference persistence on the shared Foundation connection."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed SQLite connection is required")
        self.connection = connection
        connection.execute(
            """CREATE TABLE IF NOT EXISTS group_company_workforce_preparations (
                preparation_id TEXT PRIMARY KEY,
                owner_decision_id TEXT NOT NULL UNIQUE,
                approval_request_id TEXT NOT NULL UNIQUE,
                preflight_id TEXT NOT NULL UNIQUE,
                record_json TEXT NOT NULL
            )"""
        )

    @staticmethod
    def _serialize(record: CompanyWorkforceProvisioningPreparation) -> str:
        return json.dumps(asdict(record), sort_keys=True, separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> CompanyWorkforceProvisioningPreparation:
        data = json.loads(raw)
        tuple_fields = (
            "required_competencies", "proposed_permission_refs", "proposed_tool_refs",
            "accountable_workflow_steps", "accountable_data_domains", "accountable_systems",
            "accountable_integrations", "accountable_interfaces", "candidate_employee_ids",
            "candidate_principal_refs",
        )
        roles = []
        for item in data["roles"]:
            for field in tuple_fields:
                item[field] = tuple(item[field])
            item["required_qualification_refs"] = tuple(item.get("required_qualification_refs", ()))
            item["required_agent_capability_ids"] = tuple(item.get("required_agent_capability_ids", ()))
            item["required_agent_tool_refs"] = tuple(item.get("required_agent_tool_refs", ()))
            item["required_competency_levels"] = tuple((key, ProficiencyLevel(level)) for key, level in item["required_competency_levels"])
            item["required_experience_months"] = tuple((key, months) for key, months in item.get("required_experience_months", ()))
            roles.append(CompanyWorkforceRolePreparation(**item))
        data["roles"] = tuple(roles)
        return CompanyWorkforceProvisioningPreparation(**data)

    def create(self, record: CompanyWorkforceProvisioningPreparation) -> CompanyWorkforceProvisioningPreparation:
        try:
            self.connection.execute(
                "INSERT INTO group_company_workforce_preparations VALUES (?,?,?,?,?)",
                (record.preparation_id, record.owner_decision_id, record.approval_request_id,
                 record.preflight_id, self._serialize(record)),
            )
        except sqlite3.IntegrityError as exc:
            raise CompanyFactoryWorkforcePreparationConflict(record.owner_decision_id) from exc
        return record

    def get(self, preparation_id: str) -> CompanyWorkforceProvisioningPreparation:
        row = self.connection.execute(
            "SELECT record_json FROM group_company_workforce_preparations WHERE preparation_id=?",
            (preparation_id,),
        ).fetchone()
        if row is None:
            raise CompanyFactoryWorkforcePreparationNotFound(preparation_id)
        return self._deserialize(row[0])


class CompanyFactoryWorkforcePreparationService:
    """Create a D09-owned preparation artifact only after the exact Owner decision is approved."""

    def __init__(
        self, *, foundation_application,
        decision_repository: SQLiteCompanyFactoryOwnerDecisionRepository,
        preparation_repository: SQLiteCompanyWorkforcePreparationRepository,
        source_chain: CompanyFactorySourceChainReader,
        authorizer: FoundationD09WorkforcePlanningAuthorizer,
    ) -> None:
        connection = getattr(foundation_application.repository, "connection", None)
        if connection is None or preparation_repository.connection is not connection:
            raise ValueError("Workforce preparation and Foundation approval must share one transaction connection")
        if decision_repository.connection is not connection or source_chain.connection is not connection:
            raise ValueError("All decision and Company Factory source repositories must share the Foundation connection")
        if authorizer.repository is not foundation_application.repository:
            raise ValueError("D09 workforce authorizer must use the same Foundation repository")
        self.foundation = foundation_application
        self.decisions = decision_repository
        self.preparations = preparation_repository
        self.source_chain = source_chain
        self.authorizer = authorizer

    def prepare(self, *, preparation_id: str, owner_decision_id: str, actor_id: str):
        with self.foundation.repository.transaction():
            decision = self.decisions.get(owner_decision_id)
            self.authorizer.require_authorized_planner(
                actor_id, group_id=decision.group_id,
                owner_employee_ids=frozenset(self.foundation.access._owner_employee_ids()),
            )
            request = self.foundation.repository.approval_requests.get(decision.approval_request_id)
            if (
                request is None
                or request.action != COMPANY_FACTORY_OWNER_DECISION_ACTION
                or getattr(request.status, "value", request.status) != "approved"
                or request.scope_key != f"business:{decision.business_id}"
            ):
                raise CompanyFactoryWorkforcePreparationError("The exact Foundation Owner decision must be finally APPROVED")
            if f"approval:{request.request_id}" not in self.foundation.repository.approvals:
                raise CompanyFactoryWorkforcePreparationError("The exact final Owner approval record is missing")
            linked = self.decisions.get_for_request(request.request_id)
            if linked != decision:
                raise CompanyFactoryWorkforcePreparationError("Foundation request does not bind this exact immutable Owner decision")
            if request.requester_id != decision.requester_id or request.preparer_id != decision.preparer_id:
                raise CompanyFactoryWorkforcePreparationError("Foundation approval participants differ from the immutable decision")
            business = self.foundation.repository.businesses.get(decision.business_id)
            if business is None or business.group_id != decision.group_id or business.company_id != decision.company_id:
                raise CompanyFactoryWorkforcePreparationError("Foundation registry hierarchy differs from the immutable decision")
            rule = self.foundation.access._active_authority_rule(
                COMPANY_FACTORY_OWNER_DECISION_ACTION, request.scope_key,
            )
            if not rule.independent_review_required:
                raise CompanyFactoryWorkforcePreparationError("Active independent-review Owner authority is required")
            try:
                preflight, readiness = self.source_chain.verify(decision.preflight_id)
            except CompanyFactoryOwnerDecisionError as exc:
                raise CompanyFactoryWorkforcePreparationError("The exact preflight/source chain is stale or invalid") from exc
            plan = self.source_chain.operating_plans.get(preflight.operating_plan_id)
            packages = self.source_chain.role_packages.get(preflight.role_package_set_id)
            workflows = self.source_chain.workflow_specs.get(preflight.workflow_spec_set_id)
            environment = self.source_chain.environment_plans.get(preflight.environment_plan_id)
            record = build_company_workforce_provisioning_preparation(
                preparation_id=preparation_id, owner_decision=decision, preflight=preflight,
                operating_plan=plan, role_packages=packages, workflow_specs=workflows,
                environment_plan=environment, readiness=readiness,
                created_by=actor_id, created_at=datetime.now(timezone.utc).isoformat(),
            )
            self.preparations.create(record)
            self.foundation.repository.append_audit(AuditEvent(
                event_id=f"audit:company-factory-workforce-preparation:create:{preparation_id}",
                actor_id=actor_id, action="company_factory.workforce_preparation.create",
                resource_type="company_workforce_preparation", resource_id=preparation_id,
                scope_key=f"business:{decision.business_id}", outcome="draft",
            ))
            return record
