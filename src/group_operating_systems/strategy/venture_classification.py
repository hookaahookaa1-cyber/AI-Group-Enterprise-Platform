"""Explainable, versioned venture classification for the Enterprise Company Factory.

Classification is a recommendation, not approval, provisioning, legal formation or
launch. It extends the existing D07 venture-intake source of truth.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass, replace
from enum import StrEnum
from typing import Callable, Mapping

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext
from .venture_intake import VentureIntakeApplicationService, VentureIntakeBrief, VentureIntakeStatus


class VentureClassificationKind(StrEnum):
    IDEA = "idea"
    BOUNDED_PROJECT = "bounded_project"
    CONTINUING_OPERATING_BUSINESS = "continuing_operating_business"
    PLATFORM_COMPANY_PROPOSAL = "platform_company_proposal"


class VentureClassificationConfidence(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass(frozen=True, slots=True)
class VentureClassificationAssessment:
    """Explicit facts supplied for classification; no hidden score or inferred legal status."""

    finite_objective: bool = False
    defined_deliverables: bool = False
    closure_or_handoff_criteria: bool = False
    recurring_value_delivery: bool = False
    ongoing_support_or_operations: bool = False
    repeatable_revenue_model: bool = False
    independent_management_required: bool = False
    independent_data_or_permission_isolation_required: bool = False
    distinct_risk_or_regulatory_scope: bool = False
    separate_budget_or_kpi_ownership_required: bool = False
    source_refs: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    unknowns: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in (
            "finite_objective", "defined_deliverables", "closure_or_handoff_criteria",
            "recurring_value_delivery", "ongoing_support_or_operations",
            "repeatable_revenue_model", "independent_management_required",
            "independent_data_or_permission_isolation_required",
            "distinct_risk_or_regulatory_scope", "separate_budget_or_kpi_ownership_required",
        ):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name} must be boolean")
        for name in ("source_refs", "assumptions", "unknowns"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                raise ValueError(f"{name} must be a tuple of non-empty strings")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} must not contain duplicates")


@dataclass(frozen=True, slots=True)
class VentureClassificationRecord:
    classification_id: str
    brief_id: str
    scope: Scope
    recommendation: VentureClassificationKind
    confidence: VentureClassificationConfidence
    confidence_rationale: str
    rationale: tuple[str, ...]
    source_refs: tuple[str, ...]
    source_refs_independently_verified: bool
    assumptions: tuple[str, ...]
    unknowns: tuple[str, ...]
    separate_company_reasons: tuple[str, ...]
    legal_entity_status: str
    created_by: str
    created_at: str
    version: int = 1

    def __post_init__(self) -> None:
        for name in (
            "classification_id", "brief_id", "confidence_rationale",
            "legal_entity_status", "created_by", "created_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id:
            raise ValueError("Foundation scope is required")
        object.__setattr__(self, "recommendation", VentureClassificationKind(self.recommendation))
        object.__setattr__(self, "confidence", VentureClassificationConfidence(self.confidence))
        if self.legal_entity_status != "not_determined":
            raise ValueError("Legal Entity status is separate and must remain not_determined here")
        if self.source_refs_independently_verified is not False:
            raise ValueError("Classification does not independently verify submitted source references")
        for name in ("rationale", "source_refs", "assumptions", "unknowns", "separate_company_reasons"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                raise ValueError(f"{name} must be a tuple of non-empty strings")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")


class VentureClassificationError(RuntimeError):
    pass


class VentureClassificationNotFound(VentureClassificationError):
    pass


class VentureClassificationConflict(VentureClassificationError):
    pass


def recommend_venture_classification(
    brief: VentureIntakeBrief, assessment: VentureClassificationAssessment,
    *, classification_id: str, created_by: str, created_at: str,
) -> VentureClassificationRecord:
    """Apply transparent rules to the assessment; never create or authorize a Company."""
    if not isinstance(brief, VentureIntakeBrief):
        raise TypeError("VentureIntakeBrief is required")
    if not isinstance(assessment, VentureClassificationAssessment):
        raise TypeError("VentureClassificationAssessment is required")

    separate_reasons: list[str] = []
    if assessment.independent_management_required:
        separate_reasons.append("Independent management and accountability are required.")
    if assessment.independent_data_or_permission_isolation_required:
        separate_reasons.append("Independent data or permission isolation is required.")
    if assessment.distinct_risk_or_regulatory_scope:
        separate_reasons.append("A distinct risk or regulatory scope is identified.")
    if assessment.separate_budget_or_kpi_ownership_required:
        separate_reasons.append("Separate budget or KPI ownership is required.")

    rationale: list[str] = []
    if (
        assessment.finite_objective
        and assessment.defined_deliverables
        and assessment.closure_or_handoff_criteria
        and not assessment.recurring_value_delivery
        and not assessment.ongoing_support_or_operations
    ):
        recommendation = VentureClassificationKind.BOUNDED_PROJECT
        rationale.extend((
            "The objective is finite.",
            "Deliverables are defined.",
            "Closure or hand-off criteria are defined.",
            "No recurring operating obligation was identified.",
            "A bounded project does not require a Company record by default.",
        ))
    elif assessment.recurring_value_delivery or assessment.ongoing_support_or_operations or assessment.repeatable_revenue_model:
        if separate_reasons:
            recommendation = VentureClassificationKind.PLATFORM_COMPANY_PROPOSAL
            rationale.append(
                "Ongoing or repeatable value delivery is indicated and separate organizational scope has explicit reasons."
            )
            rationale.extend(separate_reasons)
            rationale.append(
                "This is a proposal for a platform Company scope, not authorization to create one or proof of legal incorporation."
            )
        else:
            recommendation = VentureClassificationKind.CONTINUING_OPERATING_BUSINESS
            rationale.append(
                "Ongoing or repeatable value delivery is indicated; operate within an existing Company scope unless later evidence justifies separation."
            )
    else:
        recommendation = VentureClassificationKind.IDEA
        rationale.append(
            "The available assessment does not establish either a bounded delivery project or a continuing operating business."
        )
        rationale.append("Clarify the unresolved facts before evaluation or provisioning.")

    if len(assessment.source_refs) >= 2 and len(assessment.unknowns) <= 1:
        confidence = VentureClassificationConfidence.HIGH
        confidence_rationale = "Multiple source references were supplied and no more than one material unknown was recorded; references remain unverified by this classifier."
    elif assessment.source_refs or assessment.assumptions or assessment.unknowns:
        confidence = VentureClassificationConfidence.MEDIUM
        confidence_rationale = "Some supporting references or explicit assumptions/unknowns were recorded; material evidence remains unverified or incomplete."
    else:
        confidence = VentureClassificationConfidence.LOW
        confidence_rationale = "No supporting references, assumptions or unknowns were supplied; this recommendation is based on the declared assessment flags only."

    return VentureClassificationRecord(
        classification_id=classification_id,
        brief_id=brief.brief_id,
        scope=brief.scope,
        recommendation=recommendation,
        confidence=confidence,
        confidence_rationale=confidence_rationale,
        rationale=tuple(rationale),
        source_refs=assessment.source_refs,
        source_refs_independently_verified=False,
        assumptions=assessment.assumptions,
        unknowns=assessment.unknowns,
        separate_company_reasons=tuple(separate_reasons),
        legal_entity_status="not_determined",
        created_by=created_by,
        created_at=created_at,
        version=1,
    )


class SQLiteVentureClassificationRepository:
    """Versioned reference store sharing the caller's existing D07 database."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("SQLite connection required")
        self.connection = connection
        connection.execute(
            """CREATE TABLE IF NOT EXISTS group_venture_classifications (
                classification_id TEXT PRIMARY KEY,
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
    def _serialize(record: VentureClassificationRecord) -> str:
        data = asdict(record)
        data["scope"] = {
            "group_id": record.scope.group_id,
            "company_id": record.scope.company_id,
            "business_id": record.scope.business_id,
        }
        data["recommendation"] = record.recommendation.value
        data["confidence"] = record.confidence.value
        return json.dumps(data, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _deserialize(raw: str) -> VentureClassificationRecord:
        from group_foundation.models import Scope
        data = json.loads(raw)
        scope = data["scope"]
        data["scope"] = Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        )
        for name in ("rationale", "source_refs", "assumptions", "unknowns", "separate_company_reasons"):
            data[name] = tuple(data[name])
        return VentureClassificationRecord(**data)

    def create(self, record: VentureClassificationRecord) -> VentureClassificationRecord:
        try:
            self.connection.execute(
                "INSERT INTO group_venture_classifications VALUES (?,?,?,?,?,?,?)",
                (
                    record.classification_id, record.brief_id, record.scope.group_id,
                    record.scope.company_id, record.scope.business_id, record.version,
                    self._serialize(record),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise VentureClassificationConflict(record.brief_id) from exc
        return record

    def latest_for_brief(self, brief_id: str, *, scope: Scope) -> VentureClassificationRecord:
        row = self.connection.execute(
            """SELECT record_json FROM group_venture_classifications
               WHERE brief_id = ? AND group_id = ? AND company_id IS ? AND business_id IS ?
               ORDER BY version DESC LIMIT 1""",
            (brief_id, scope.group_id, scope.company_id, scope.business_id),
        ).fetchone()
        if row is None:
            raise VentureClassificationNotFound(brief_id)
        return self._deserialize(row[0])


class VentureClassificationApplicationService:
    """Foundation-authorized, audited classifier; no dispatch, provisioning or legal action."""

    def __init__(
        self, *, context_verifier, authorizer, repository: SQLiteVentureClassificationRepository,
        intake_service: VentureIntakeApplicationService, audit_sink,
        transaction_context: Callable[[], object], permission_refs: Mapping[str, str],
        clock: Callable[[], str],
    ) -> None:
        if not isinstance(permission_refs, Mapping) or set(permission_refs) != {"classify", "read"}:
            raise ValueError("Exact classification permission references are required")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.repository = repository
        self.intake_service = intake_service
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.permission_refs = dict(permission_refs)
        self.clock = clock

    def _trusted(self, context: TrustedRequestContext) -> TrustedRequestContext:
        if not isinstance(context, TrustedRequestContext):
            raise VentureClassificationError("Trusted context required")
        trusted = self.context_verifier.verify(context)
        if not isinstance(trusted, TrustedRequestContext):
            raise VentureClassificationError("Invalid trusted context")
        return trusted

    def _authorize(self, trusted, action: str, scope: Scope) -> None:
        self.authorizer.require_scope(
            trusted.principal.employee_id, self.permission_refs[action], scope,
        )

    def classify(
        self, context, brief_id: str, assessment: VentureClassificationAssessment,
        *, classification_id: str, correlation_id: str,
    ) -> VentureClassificationRecord:
        trusted = self._trusted(context)
        brief = self.intake_service.get(
            trusted, brief_id, correlation_id=correlation_id,
        )
        if brief.status == VentureIntakeStatus.CLOSED:
            raise VentureClassificationError("A closed venture intake cannot be classified")
        self._authorize(trusted, "classify", brief.scope)
        record = recommend_venture_classification(
            brief, assessment, classification_id=classification_id,
            created_by=trusted.principal.employee_id, created_at=self.clock(),
        )
        try:
            prior = self.repository.latest_for_brief(brief_id, scope=brief.scope)
        except VentureClassificationNotFound:
            prior = None
        if prior is not None:
            record = replace(record, version=prior.version + 1)
        with self.transaction_context():
            saved = self.repository.create(record)
            self.audit_sink.record_strategy_event(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                scope=record.scope, record_type="venture_classification",
                record_id=record.classification_id, action="venture_classification.recommended",
                status=record.recommendation.value, version=record.version,
                correlation_id=correlation_id,
            )
        return saved

    def get_latest(self, context, brief_id: str, *, correlation_id: str) -> VentureClassificationRecord:
        trusted = self._trusted(context)
        brief = self.intake_service.get(
            trusted, brief_id, correlation_id=correlation_id,
        )
        self._authorize(trusted, "read", brief.scope)
        record = self.repository.latest_for_brief(brief_id, scope=brief.scope)
        self.audit_sink.record_strategy_read(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=record.scope, record_type="venture_classification",
            record_id=record.classification_id, correlation_id=correlation_id,
        )
        return record
