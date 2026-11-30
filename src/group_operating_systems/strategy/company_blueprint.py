"""Versioned Company Blueprint records for the Enterprise Company Factory.

A blueprint is a governed design artifact. It is not a registry record, legal
entity, permission grant, resource allocation, contract, or launch authorization.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Callable, Mapping

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext
from .venture_classification import (
    VentureClassificationApplicationService, VentureClassificationKind,
)
from .venture_intake import VentureIntakeApplicationService
from .venture_owner_decision import (
    OwnerVentureDecision, SQLiteVentureOwnerDecisionRepository,
    VentureOwnerDecisionNotFound,
)


class CompanyBlueprintScopeMode(StrEnum):
    EXISTING_COMPANY = "existing_company_scope"
    PROPOSED_PLATFORM_COMPANY = "proposed_platform_company"


class CompanyBlueprintStatus(StrEnum):
    DRAFT = "draft"


@dataclass(frozen=True, slots=True)
class CompanyBlueprintInput:
    scope_mode: CompanyBlueprintScopeMode
    business_proposition: str
    target_customers: tuple[str, ...]
    products_services: tuple[str, ...]
    value_streams: tuple[str, ...]
    workflows: tuple[str, ...]
    functions: tuple[str, ...]
    workforce_roles: tuple[str, ...]
    systems: tuple[str, ...]
    interfaces: tuple[str, ...]
    data_domains: tuple[str, ...]
    integrations: tuple[str, ...]
    risk_controls: tuple[str, ...]
    dependencies: tuple[str, ...]
    budget_assumptions: tuple[str, ...]
    evidence_refs: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    unknowns: tuple[str, ...] = ()
    proposed_company_name: str = ""
    pilot_scope: str = ""
    pilot_success_criteria: tuple[str, ...] = ()
    proposed_business_name: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "scope_mode", CompanyBlueprintScopeMode(self.scope_mode))
        if not isinstance(self.business_proposition, str) or not self.business_proposition.strip():
            raise ValueError("business_proposition is required")
        for name in (
            "target_customers", "products_services", "value_streams", "workflows",
            "functions", "workforce_roles", "systems", "interfaces", "data_domains",
            "integrations", "risk_controls", "dependencies", "budget_assumptions",
            "evidence_refs", "assumptions", "unknowns", "pilot_success_criteria",
        ):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                raise ValueError(f"{name} must be a tuple of non-empty strings")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} must not contain duplicates")
        for name in ("proposed_company_name", "proposed_business_name", "pilot_scope"):
            if not isinstance(getattr(self, name), str):
                raise ValueError(f"{name} must be text")
        required_collections = (
            "target_customers", "products_services", "value_streams", "workflows",
            "functions", "workforce_roles", "systems", "interfaces", "data_domains",
            "risk_controls",
        )
        if any(not getattr(self, name) for name in required_collections):
            raise ValueError("Blueprint requires customers, offerings, value streams, workflows, functions, workforce, systems, interfaces, data domains and risk controls")
        if self.scope_mode == CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY and not self.proposed_company_name.strip():
            raise ValueError("A proposed platform Company name is required for a Company proposal")
        if not self.proposed_business_name.strip():
            raise ValueError("A proposed Business name is required for Company Factory provisioning")
        if bool(self.pilot_scope.strip()) != bool(self.pilot_success_criteria):
            raise ValueError("Pilot scope and measurable success/stop criteria must be supplied together")


@dataclass(frozen=True, slots=True)
class CompanyBlueprintRecord:
    blueprint_id: str
    brief_id: str
    report_id: str
    classification_id: str
    owner_decision_id: str
    scope: Scope
    scope_mode: CompanyBlueprintScopeMode
    business_proposition: str
    target_customers: tuple[str, ...]
    products_services: tuple[str, ...]
    value_streams: tuple[str, ...]
    workflows: tuple[str, ...]
    functions: tuple[str, ...]
    workforce_roles: tuple[str, ...]
    systems: tuple[str, ...]
    interfaces: tuple[str, ...]
    data_domains: tuple[str, ...]
    integrations: tuple[str, ...]
    risk_controls: tuple[str, ...]
    dependencies: tuple[str, ...]
    budget_assumptions: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    assumptions: tuple[str, ...]
    unknowns: tuple[str, ...]
    proposed_company_name: str
    pilot_scope: str
    pilot_success_criteria: tuple[str, ...]
    source_refs_independently_verified: bool
    status: CompanyBlueprintStatus
    version: int
    created_by: str
    created_at: str
    company_record_created: bool = False
    legal_entity_created: bool = False
    permissions_granted: bool = False
    provisioning_authorized: bool = False
    launch_authorized: bool = False
    proposed_business_name: str = ""

    def __post_init__(self) -> None:
        for name in (
            "blueprint_id", "brief_id", "report_id", "classification_id",
            "owner_decision_id", "business_proposition", "created_by", "created_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id:
            raise ValueError("Foundation scope is required")
        object.__setattr__(self, "scope_mode", CompanyBlueprintScopeMode(self.scope_mode))
        object.__setattr__(self, "status", CompanyBlueprintStatus(self.status))
        if self.source_refs_independently_verified is not False:
            raise ValueError("Blueprint source references remain unverified until independently checked")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
        for name in (
            "target_customers", "products_services", "value_streams", "workflows",
            "functions", "workforce_roles", "systems", "interfaces", "data_domains",
            "integrations", "risk_controls", "dependencies", "budget_assumptions",
            "evidence_refs", "assumptions", "unknowns", "pilot_success_criteria",
        ):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                raise ValueError(f"{name} must be a tuple of non-empty strings")
        if not all(value is False for value in (
            self.company_record_created, self.legal_entity_created,
            self.permissions_granted, self.provisioning_authorized, self.launch_authorized,
        )):
            raise ValueError("A blueprint cannot create records, grant permissions, provision or launch")


class CompanyBlueprintError(RuntimeError):
    pass


class CompanyBlueprintNotFound(CompanyBlueprintError):
    pass


class CompanyBlueprintConflict(CompanyBlueprintError):
    pass


class SQLiteCompanyBlueprintRepository:
    """Append-only, versioned Company Blueprint reference store."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("SQLite connection required")
        self.connection = connection
        connection.execute(
            """CREATE TABLE IF NOT EXISTS group_company_blueprints (
                blueprint_id TEXT PRIMARY KEY,
                brief_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE(brief_id, version)
            )"""
        )

    @staticmethod
    def _serialize(record: CompanyBlueprintRecord) -> str:
        data = asdict(record)
        data["scope"] = {
            "group_id": record.scope.group_id,
            "company_id": record.scope.company_id,
            "business_id": record.scope.business_id,
        }
        data["scope_mode"] = record.scope_mode.value
        data["status"] = record.status.value
        return json.dumps(data, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _deserialize(raw: str) -> CompanyBlueprintRecord:
        from group_foundation.models import Scope
        data = json.loads(raw)
        scope = data["scope"]
        data["scope"] = Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        )
        for name in (
            "target_customers", "products_services", "value_streams", "workflows",
            "functions", "workforce_roles", "systems", "interfaces", "data_domains",
            "integrations", "risk_controls", "dependencies", "budget_assumptions",
            "evidence_refs", "assumptions", "unknowns", "pilot_success_criteria",
        ):
            data[name] = tuple(data[name])
        data["scope_mode"] = CompanyBlueprintScopeMode(data["scope_mode"])
        data["status"] = CompanyBlueprintStatus(data["status"])
        return CompanyBlueprintRecord(**data)

    def create(self, record: CompanyBlueprintRecord) -> CompanyBlueprintRecord:
        try:
            self.connection.execute(
                "INSERT INTO group_company_blueprints VALUES (?,?,?,?,?,?,?)",
                (
                    record.blueprint_id, record.brief_id, record.scope.group_id,
                    record.scope.company_id, record.scope.business_id, record.version,
                    self._serialize(record),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise CompanyBlueprintConflict(record.brief_id) from exc
        return record

    def get(self, blueprint_id: str) -> CompanyBlueprintRecord:
        row = self.connection.execute(
            "SELECT record_json FROM group_company_blueprints WHERE blueprint_id=?",
            (blueprint_id,),
        ).fetchone()
        if row is None:
            raise CompanyBlueprintNotFound(blueprint_id)
        return self._deserialize(row[0])

    def latest_for_brief(self, brief_id: str, *, scope: Scope) -> CompanyBlueprintRecord:
        row = self.connection.execute(
            """SELECT record_json FROM group_company_blueprints
               WHERE brief_id=? AND group_id=? AND company_id IS ? AND business_id IS ?
               ORDER BY version DESC LIMIT 1""",
            (brief_id, scope.group_id, scope.company_id, scope.business_id),
        ).fetchone()
        if row is None:
            raise CompanyBlueprintNotFound(brief_id)
        return self._deserialize(row[0])


class CompanyBlueprintApplicationService:
    """Create a blueprint only after an Owner-approved proceed/pilot decision."""

    def __init__(
        self, *, context_verifier, authorizer, repository: SQLiteCompanyBlueprintRepository,
        intake_service: VentureIntakeApplicationService,
        classification_service: VentureClassificationApplicationService,
        owner_decision_repository: SQLiteVentureOwnerDecisionRepository,
        audit_sink, transaction_context: Callable[[], object],
        permission_refs: Mapping[str, str], clock: Callable[[], str],
    ) -> None:
        if not isinstance(permission_refs, Mapping) or set(permission_refs) != {"create", "read"}:
            raise ValueError("Exact Company Blueprint permission references are required")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.repository = repository
        self.intake_service = intake_service
        self.classification_service = classification_service
        self.owner_decision_repository = owner_decision_repository
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.permission_refs = dict(permission_refs)
        self.clock = clock

    def _trusted(self, context: TrustedRequestContext) -> TrustedRequestContext:
        if not isinstance(context, TrustedRequestContext):
            raise CompanyBlueprintError("Trusted context required")
        trusted = self.context_verifier.verify(context)
        if not isinstance(trusted, TrustedRequestContext):
            raise CompanyBlueprintError("Invalid trusted context")
        return trusted

    def _authorize(self, trusted, action: str, scope: Scope) -> None:
        self.authorizer.require_scope(
            trusted.principal.employee_id, self.permission_refs[action], scope,
        )

    def create(
        self, context, brief_id: str, payload: CompanyBlueprintInput, *,
        report_id: str, blueprint_id: str, correlation_id: str,
    ) -> CompanyBlueprintRecord:
        trusted = self._trusted(context)
        brief = self.intake_service.get(trusted, brief_id, correlation_id=correlation_id)
        self._authorize(trusted, "create", brief.scope)
        classification = self.classification_service.get_latest(
            trusted, brief_id, correlation_id=correlation_id,
        )
        if classification.recommendation not in {
            VentureClassificationKind.CONTINUING_OPERATING_BUSINESS,
            VentureClassificationKind.PLATFORM_COMPANY_PROPOSAL,
        }:
            raise CompanyBlueprintError("Only a continuing business or Company proposal can receive a Company Blueprint")
        try:
            decision = self.owner_decision_repository.get_for_report(report_id)
        except VentureOwnerDecisionNotFound as exc:
            raise CompanyBlueprintError("A matching Owner decision record is required before blueprint creation") from exc
        if (
            decision.report_id != report_id
            or decision.venture_brief_id != brief_id
            or decision.scope != brief.scope
            or not decision.classification_id
            or decision.classification_id != classification.classification_id
            or decision.decision not in {
                OwnerVentureDecision.APPROVE_PROCEED,
                OwnerVentureDecision.APPROVE_LIMITED_PILOT,
            }
            or decision.task_dispatch_authorized
            or decision.spend_authorized
            or decision.company_formation_authorized
            or decision.external_commitments_authorized
        ):
            raise CompanyBlueprintError("A matching Owner-approved proceed/pilot decision is required; execution authority remains separate")
        try:
            classification_time = datetime.fromisoformat(classification.created_at)
            decision_time = datetime.fromisoformat(decision.decided_at)
        except (TypeError, ValueError) as exc:
            raise CompanyBlueprintError("Classification and Owner decision timestamps must be valid ISO-8601 values") from exc
        if (
            classification_time.tzinfo is None or decision_time.tzinfo is None
            or classification_time > decision_time
        ):
            raise CompanyBlueprintError("The latest classification post-dates or cannot be ordered against the Owner decision; a fresh evaluation and decision are required")
        expected_mode = (
            CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY
            if classification.recommendation == VentureClassificationKind.PLATFORM_COMPANY_PROPOSAL
            else CompanyBlueprintScopeMode.EXISTING_COMPANY
        )
        if payload.scope_mode != expected_mode:
            raise CompanyBlueprintError("Blueprint scope mode must match the latest venture classification")
        if (
            payload.scope_mode == CompanyBlueprintScopeMode.EXISTING_COMPANY
            and not brief.scope.company_id
        ):
            raise CompanyBlueprintError("An existing-company blueprint requires an explicit Company scope")
        if decision.decision == OwnerVentureDecision.APPROVE_LIMITED_PILOT:
            if not payload.pilot_scope.strip() or not payload.pilot_success_criteria:
                raise CompanyBlueprintError("A limited-pilot decision requires bounded pilot scope and measurable success/stop criteria")
        elif payload.pilot_scope.strip() or payload.pilot_success_criteria:
            raise CompanyBlueprintError("Pilot-only scope is valid only for an Owner-approved limited pilot")
        try:
            prior = self.repository.latest_for_brief(brief_id, scope=brief.scope)
        except CompanyBlueprintNotFound:
            prior = None
        record = CompanyBlueprintRecord(
            blueprint_id=blueprint_id,
            brief_id=brief_id,
            report_id=report_id,
            classification_id=classification.classification_id,
            owner_decision_id=decision.decision_id,
            scope=brief.scope,
            scope_mode=payload.scope_mode,
            business_proposition=payload.business_proposition,
            target_customers=payload.target_customers,
            products_services=payload.products_services,
            value_streams=payload.value_streams,
            workflows=payload.workflows,
            functions=payload.functions,
            workforce_roles=payload.workforce_roles,
            systems=payload.systems,
            interfaces=payload.interfaces,
            data_domains=payload.data_domains,
            integrations=payload.integrations,
            risk_controls=payload.risk_controls,
            dependencies=payload.dependencies,
            budget_assumptions=payload.budget_assumptions,
            evidence_refs=payload.evidence_refs,
            assumptions=payload.assumptions,
            unknowns=payload.unknowns,
            proposed_company_name=payload.proposed_company_name,
            proposed_business_name=payload.proposed_business_name,
            pilot_scope=payload.pilot_scope,
            pilot_success_criteria=payload.pilot_success_criteria,
            source_refs_independently_verified=False,
            status=CompanyBlueprintStatus.DRAFT,
            version=1 if prior is None else prior.version + 1,
            created_by=trusted.principal.employee_id,
            created_at=self.clock(),
        )
        with self.transaction_context():
            saved = self.repository.create(record)
            self.audit_sink.record_strategy_event(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                scope=record.scope, record_type="company_blueprint",
                record_id=record.blueprint_id, action="company_blueprint.created",
                status=record.status.value, version=record.version,
                correlation_id=correlation_id,
            )
        return saved

    def get_latest(self, context, brief_id: str, *, correlation_id: str) -> CompanyBlueprintRecord:
        trusted = self._trusted(context)
        brief = self.intake_service.get(trusted, brief_id, correlation_id=correlation_id)
        self._authorize(trusted, "read", brief.scope)
        record = self.repository.latest_for_brief(brief_id, scope=brief.scope)
        self.audit_sink.record_strategy_read(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=record.scope, record_type="company_blueprint",
            record_id=record.blueprint_id, correlation_id=correlation_id,
        )
        return record
