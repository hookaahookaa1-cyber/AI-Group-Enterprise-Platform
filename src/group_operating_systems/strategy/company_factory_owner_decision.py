"""Exact, non-activating Owner decision linkage after Company Factory preflight.

The Foundation Approval Workflow remains the sole approval state machine.
This module adds an immutable source-binding artifact and revalidates the
complete persisted source chain at every workflow gate.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import sqlite3
from typing import Protocol

from group_foundation.errors import AccessDeniedError, InvalidRecordError, RecordNotFoundError
from group_foundation.models import Scope
from group_foundation.repository import AuditEvent
from .company_blueprint import SQLiteCompanyBlueprintRepository
from .company_provisioning import SQLiteCompanyProvisioningRepository
from .company_operating_plan import SQLiteCompanyOperatingPlanRepository
from .company_role_packages import SQLiteCompanyRolePackageRepository
from .company_workflow_specs import SQLiteCompanyWorkflowSpecRepository
from .company_environment_plan import SQLiteCompanyEnvironmentPlanRepository
from .company_readiness import SQLiteCompanyReadinessAssessmentRepository
from .company_factory_preflight import (
    CompanyFactoryPreflightResult, CompanyFactoryPreflightState,
    SQLiteCompanyFactoryPreflightRepository, build_company_factory_preflight,
)

COMPANY_FACTORY_OWNER_DECISION_ACTION = "company.factory.post_preflight_decide"
COMPANY_FACTORY_NEXT_STAGE = "company_factory.workforce_operating_model_provisioning_preparation"


class CompanyFactoryOwnerDecisionError(ValueError):
    """The exact Company Factory Owner-decision gate could not be satisfied."""


class CompanyFactoryOwnerDecisionConflict(RuntimeError):
    """A duplicate or stale Company Factory Owner-decision write was rejected."""


class CompanyFactoryOwnerDecisionNotFound(RuntimeError):
    """The requested immutable Company Factory Owner-decision artifact is absent."""


@dataclass(frozen=True, slots=True)
class CompanyFactoryOwnerDecision:
    decision_id: str
    approval_request_id: str
    preflight_id: str
    blueprint_id: str
    blueprint_version: int
    operating_plan_id: str
    provisioning_id: str
    group_id: str
    company_id: str
    business_id: str
    role_package_set_id: str
    workflow_spec_set_id: str
    environment_plan_id: str
    readiness_assessment_set_id: str
    readiness_assessment_version: int
    authorized_next_stage: str
    requester_id: str
    preparer_id: str
    created_at: str

    def __post_init__(self) -> None:
        for name in (
            "decision_id", "approval_request_id", "preflight_id", "blueprint_id",
            "operating_plan_id", "provisioning_id", "group_id", "company_id",
            "business_id", "role_package_set_id", "workflow_spec_set_id",
            "environment_plan_id", "readiness_assessment_set_id", "requester_id",
            "preparer_id", "created_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.blueprint_version, bool) or not isinstance(self.blueprint_version, int) or self.blueprint_version < 1:
            raise ValueError("blueprint_version must be positive")
        if isinstance(self.readiness_assessment_version, bool) or not isinstance(self.readiness_assessment_version, int) or self.readiness_assessment_version < 1:
            raise ValueError("readiness_assessment_version must be positive")
        if self.authorized_next_stage != COMPANY_FACTORY_NEXT_STAGE:
            raise ValueError("Owner decision must name the single permitted next Company Factory stage")


class CompanyFactorySourceChainReader:
    """Rebuild a persisted preflight from the exact latest source records."""

    def __init__(
        self, *, blueprint_repository: SQLiteCompanyBlueprintRepository,
        provisioning_repository: SQLiteCompanyProvisioningRepository,
        operating_plan_repository: SQLiteCompanyOperatingPlanRepository,
        role_package_repository: SQLiteCompanyRolePackageRepository,
        workflow_spec_repository: SQLiteCompanyWorkflowSpecRepository,
        environment_plan_repository: SQLiteCompanyEnvironmentPlanRepository,
        readiness_repository: SQLiteCompanyReadinessAssessmentRepository,
        preflight_repository: SQLiteCompanyFactoryPreflightRepository,
    ) -> None:
        repositories = (
            blueprint_repository, provisioning_repository, operating_plan_repository,
            role_package_repository, workflow_spec_repository, environment_plan_repository,
            readiness_repository, preflight_repository,
        )
        connections = {id(item.connection) for item in repositories}
        if len(connections) != 1:
            raise ValueError("All Company Factory source repositories must share one SQLite connection")
        self.connection = blueprint_repository.connection
        self.blueprints = blueprint_repository
        self.provisionings = provisioning_repository
        self.operating_plans = operating_plan_repository
        self.role_packages = role_package_repository
        self.workflow_specs = workflow_spec_repository
        self.environment_plans = environment_plan_repository
        self.readiness = readiness_repository
        self.preflights = preflight_repository

    def verify(self, preflight_id: str) -> tuple[CompanyFactoryPreflightResult, object]:
        try:
            persisted = self.preflights.get(preflight_id)
        except Exception as exc:
            raise CompanyFactoryOwnerDecisionError("Exact preflight must exist in the persisted preflight repository") from exc
        if persisted.state != CompanyFactoryPreflightState.READY_FOR_OWNER_DECISION:
            raise CompanyFactoryOwnerDecisionError("Only a persisted READY_FOR_OWNER_DECISION preflight can enter Owner decision")
        try:
            blueprint = self.blueprints.get(persisted.blueprint_id)
            latest_blueprint = self.blueprints.latest_for_brief(blueprint.brief_id, scope=blueprint.scope)
            if latest_blueprint != blueprint or blueprint.version != persisted.blueprint_version:
                raise CompanyFactoryOwnerDecisionError("Blueprint is no longer the exact latest persisted version")
            provisioning = self.provisionings.get_for_blueprint(blueprint.blueprint_id, blueprint.version)
            if provisioning is None or provisioning.provisioning_id != persisted.provisioning_id:
                raise CompanyFactoryOwnerDecisionError("Exact planned Provisioning record is missing or superseded")
            plan = self.operating_plans.get(persisted.operating_plan_id)
            packages = self.role_packages.get(persisted.role_package_set_id)
            workflows = self.workflow_specs.get(persisted.workflow_spec_set_id)
            environment = self.environment_plans.get(persisted.environment_plan_id)
            readiness = self.readiness.get_latest_for_operating_plan(plan.plan_id)
            if readiness is None or readiness.assessment_set_id != persisted.readiness_assessment_set_id:
                raise CompanyFactoryOwnerDecisionError("Readiness snapshot is missing or no longer latest")
            rebuilt = build_company_factory_preflight(
                plan, provisioning, packages, workflows, environment, readiness,
                self.readiness, preflight_id=preflight_id,
            )
        except CompanyFactoryOwnerDecisionError:
            raise
        except Exception as exc:
            raise CompanyFactoryOwnerDecisionError("The persisted Company Factory source chain could not be revalidated") from exc
        if rebuilt != persisted:
            raise CompanyFactoryOwnerDecisionError("Source artifact identities or readiness changed after preflight")
        return persisted, readiness


class SQLiteCompanyFactoryOwnerDecisionRepository:
    """Append-only Owner-decision binding store on the shared Foundation database."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed SQLite connection is required")
        self.connection = connection
        connection.execute(
            """CREATE TABLE IF NOT EXISTS group_company_factory_owner_decisions (
                decision_id TEXT PRIMARY KEY,
                approval_request_id TEXT NOT NULL UNIQUE,
                preflight_id TEXT NOT NULL UNIQUE,
                record_json TEXT NOT NULL
            )"""
        )

    @staticmethod
    def _serialize(record: CompanyFactoryOwnerDecision) -> str:
        return json.dumps(asdict(record), sort_keys=True, separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> CompanyFactoryOwnerDecision:
        return CompanyFactoryOwnerDecision(**json.loads(raw))

    def create(self, record: CompanyFactoryOwnerDecision) -> CompanyFactoryOwnerDecision:
        try:
            self.connection.execute(
                "INSERT INTO group_company_factory_owner_decisions VALUES (?,?,?,?)",
                (record.decision_id, record.approval_request_id, record.preflight_id, self._serialize(record)),
            )
        except sqlite3.IntegrityError as exc:
            raise CompanyFactoryOwnerDecisionConflict(record.preflight_id) from exc
        return record

    def get(self, decision_id: str) -> CompanyFactoryOwnerDecision:
        row = self.connection.execute(
            "SELECT record_json FROM group_company_factory_owner_decisions WHERE decision_id=?",
            (decision_id,),
        ).fetchone()
        if row is None:
            raise CompanyFactoryOwnerDecisionNotFound(decision_id)
        return self._deserialize(row[0])

    def get_for_request(self, approval_request_id: str) -> CompanyFactoryOwnerDecision:
        row = self.connection.execute(
            "SELECT record_json FROM group_company_factory_owner_decisions WHERE approval_request_id=?",
            (approval_request_id,),
        ).fetchone()
        if row is None:
            raise CompanyFactoryOwnerDecisionNotFound(approval_request_id)
        return self._deserialize(row[0])


class CompanyFactoryOwnerDecisionService:
    """Bind one exact preflight to the existing Foundation approval lifecycle."""

    def __init__(
        self, *, foundation_application, decision_repository: SQLiteCompanyFactoryOwnerDecisionRepository,
        source_chain: CompanyFactorySourceChainReader,
    ) -> None:
        foundation_connection = getattr(foundation_application.repository, "connection", None)
        if foundation_connection is None or decision_repository.connection is not foundation_connection:
            raise ValueError("Owner-decision records and Foundation approvals must share the Foundation transaction connection")
        if source_chain.connection is not foundation_connection:
            raise ValueError("All Company Factory source records must share the Foundation transaction connection")
        self.foundation = foundation_application
        self.access = foundation_application.access
        self.repository = decision_repository
        self.source_chain = source_chain

    @staticmethod
    def _scope(preflight: CompanyFactoryPreflightResult, source_chain: CompanyFactorySourceChainReader) -> Scope:
        provisioning = source_chain.provisionings.get_for_blueprint(preflight.blueprint_id, preflight.blueprint_version)
        if provisioning is None:
            raise CompanyFactoryOwnerDecisionError("Exact planned Provisioning record is missing")
        return Scope(provisioning.group_id, company_id=provisioning.company_id, business_id=provisioning.business_id)

    def create_request(
        self, *, decision_id: str, approval_request_id: str, preflight_id: str,
        requester_id: str, preparer_id: str,
    ) -> CompanyFactoryOwnerDecision:
        if requester_id == preparer_id:
            raise CompanyFactoryOwnerDecisionError("Requester and preparer must be separate registered principals")
        owner_employee_ids = self.access._owner_employee_ids()
        if requester_id == self.access.owner_id or preparer_id == self.access.owner_id:
            raise CompanyFactoryOwnerDecisionError("The reserved Owner principal cannot act as requester or preparer")
        if requester_id in owner_employee_ids or preparer_id in owner_employee_ids:
            raise CompanyFactoryOwnerDecisionError("Owner-linked workforce identities cannot act as requester or preparer")
        with self.foundation.repository.transaction():
            preflight, readiness = self.source_chain.verify(preflight_id)
            scope = self._scope(preflight, self.source_chain)
            authority_rule = self.access._active_authority_rule(
                COMPANY_FACTORY_OWNER_DECISION_ACTION, f"business:{scope.business_id}",
            )
            if not authority_rule.independent_review_required:
                raise CompanyFactoryOwnerDecisionError("Post-preflight Owner decision requires an active independent-review authority rule")
            decision = CompanyFactoryOwnerDecision(
                decision_id=decision_id, approval_request_id=approval_request_id,
                preflight_id=preflight.preflight_id, blueprint_id=preflight.blueprint_id,
                blueprint_version=preflight.blueprint_version,
                operating_plan_id=preflight.operating_plan_id,
                provisioning_id=preflight.provisioning_id,
                group_id=scope.group_id, company_id=scope.company_id,
                business_id=scope.business_id,
                role_package_set_id=preflight.role_package_set_id,
                workflow_spec_set_id=preflight.workflow_spec_set_id,
                environment_plan_id=preflight.environment_plan_id,
                readiness_assessment_set_id=readiness.assessment_set_id,
                readiness_assessment_version=readiness.assessment_version,
                authorized_next_stage=COMPANY_FACTORY_NEXT_STAGE,
                requester_id=requester_id, preparer_id=preparer_id,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            self.access.create_scoped_approval_request(
                request_id=approval_request_id,
                action=COMPANY_FACTORY_OWNER_DECISION_ACTION,
                scope=scope, requester_id=requester_id, preparer_id=preparer_id,
            )
            self.repository.create(decision)
            self.foundation.repository.append_audit(AuditEvent(
                event_id=f"audit:company-factory-owner-decision:create:{decision_id}",
                actor_id=requester_id, action="company_factory.owner_decision.create",
                resource_type="company_factory_owner_decision", resource_id=decision_id,
                scope_key=f"business:{scope.business_id}", outcome="draft",
            ))
            return decision

    def _bound_request(self, decision_id: str):
        decision = self.repository.get(decision_id)
        request = self.foundation.repository.approval_requests.get(decision.approval_request_id)
        if request is None or request.action != COMPANY_FACTORY_OWNER_DECISION_ACTION:
            raise CompanyFactoryOwnerDecisionError("Decision is not bound to its exact Foundation approval request")
        if request.scope_key != f"business:{decision.business_id}":
            raise CompanyFactoryOwnerDecisionError("Foundation approval request scope differs from the immutable decision binding")
        business = self.foundation.repository.businesses.get(decision.business_id)
        if business is None or business.group_id != decision.group_id or business.company_id != decision.company_id:
            raise CompanyFactoryOwnerDecisionError("Foundation registry hierarchy differs from the immutable decision binding")
        if request.requester_id != decision.requester_id or request.preparer_id != decision.preparer_id:
            raise CompanyFactoryOwnerDecisionError("Foundation approval participants differ from the immutable decision binding")
        linked = self.repository.get_for_request(request.request_id)
        if linked != decision:
            raise CompanyFactoryOwnerDecisionError("Approval request is not bound to this exact immutable decision artifact")
        rule = self.access._active_authority_rule(
            COMPANY_FACTORY_OWNER_DECISION_ACTION, request.scope_key,
        )
        if not rule.independent_review_required:
            raise CompanyFactoryOwnerDecisionError("An active independent-review Owner authority rule is required at every workflow gate")
        return decision, request

    def submit(self, decision_id: str, *, actor_id: str):
        with self.foundation.repository.transaction():
            decision, request = self._bound_request(decision_id)
            self.source_chain.verify(decision.preflight_id)
            return self.access.submit_approval_request(request.request_id, actor_id=actor_id)

    def review(self, decision_id: str, *, reviewer_id: str, approved: bool, reason: str = ""):
        with self.foundation.repository.transaction():
            decision, request = self._bound_request(decision_id)
            self.source_chain.verify(decision.preflight_id)
            return self.access.review_approval_request(
                request.request_id, reviewer_id=reviewer_id, approved=approved, reason=reason,
            )

    def decide(self, decision_id: str, *, approver_id: str, approved: bool, reason: str = ""):
        with self.foundation.repository.transaction():
            decision, request = self._bound_request(decision_id)
            self.source_chain.verify(decision.preflight_id)
            # The shared Foundation workflow is the sole authority state machine.
            # Approval authorizes only the immutable next-stage label; this method
            # deliberately performs no provisioning or activation operation.
            return self.access.decide_approval_request(
                request.request_id, approver_id=approver_id, approved=approved, reason=reason,
            )
