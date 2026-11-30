"""Evidence-traceable venture evaluation report contracts.

The report is a recommendation artifact only. It never records the Owner's
decision or authorizes incorporation, expenditure, contracts or dispatch.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from group_foundation.models import Scope
from group_operating_systems.strategy.venture_evaluation import (
    VentureEvaluationPlan,
)


class VentureReportError(ValueError):
    """Raised when a venture report is incomplete or violates decision boundaries."""


class ClaimClassification(StrEnum):
    SOURCED_FACT = "sourced_fact"
    ESTIMATE = "estimate"
    ASSUMPTION = "assumption"
    RECOMMENDATION = "recommendation"


class VentureRecommendation(StrEnum):
    PROCEED = "proceed"
    LIMITED_PILOT = "limited_pilot"
    MORE_INFORMATION = "more_information"
    DEFER = "defer"
    REJECT = "reject"


REQUIRED_REPORT_SECTIONS = (
    "executive_summary",
    "customer_problem_value_and_demand",
    "market_competitors_and_alternatives",
    "revenue_pricing_sales_and_distribution",
    "financial_feasibility_and_unit_economics",
    "technology_product_and_mvp",
    "operating_model_resources_and_human_checkpoints",
    "legal_regulatory_and_specialist_review",
    "risk_register",
    "assumptions_gaps_and_validation",
    "confidence_by_axis_and_evidence_quality",
    "limited_pilot_and_success_or_stop_criteria",
)


@dataclass(frozen=True, slots=True)
class VentureEvaluationClaim:
    claim_id: str
    statement: str
    classification: ClaimClassification
    evidence_refs: tuple[str, ...] = ()
    assumption_refs: tuple[str, ...] = ()
    rationale: str = ""

    def __post_init__(self) -> None:
        for name in ("claim_id", "statement"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise VentureReportError(f"{name} is required")
        object.__setattr__(self, "classification", ClaimClassification(self.classification))
        for name in ("evidence_refs", "assumption_refs"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                raise VentureReportError(f"{name} must contain non-empty references")
            if len(set(values)) != len(values):
                raise VentureReportError(f"{name} must be unique")
        if self.classification == ClaimClassification.SOURCED_FACT and not self.evidence_refs:
            raise VentureReportError("Sourced facts require evidence references")
        if self.classification == ClaimClassification.ESTIMATE and not (
            self.evidence_refs or self.assumption_refs
        ):
            raise VentureReportError("Estimates require evidence or explicit assumption references")
        if self.classification == ClaimClassification.ASSUMPTION and not self.assumption_refs:
            raise VentureReportError("Assumptions require explicit assumption references")
        if self.classification == ClaimClassification.RECOMMENDATION and not self.rationale.strip():
            raise VentureReportError("Recommendations require an explicit rationale")


@dataclass(frozen=True, slots=True)
class VentureReportSection:
    section_key: str
    narrative: str
    claim_refs: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    assumptions: tuple[str, ...]
    unknowns: tuple[str, ...]
    confidence: Decimal
    confidence_rationale: str
    source_quality_notes: str
    source_freshness_notes: str

    def __post_init__(self) -> None:
        for name in (
            "section_key", "narrative", "confidence_rationale",
            "source_quality_notes", "source_freshness_notes",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise VentureReportError(f"{name} is required")
        for name in ("claim_refs", "evidence_refs", "assumptions", "unknowns"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                raise VentureReportError(f"{name} must be a tuple of non-empty text")
            if len(set(values)) != len(values):
                raise VentureReportError(f"{name} must be unique")
        if not isinstance(self.confidence, Decimal) or not self.confidence.is_finite():
            raise VentureReportError("Confidence must be a finite Decimal")
        if not Decimal("0") <= self.confidence <= Decimal("1"):
            raise VentureReportError("Confidence must be between 0 and 1")


@dataclass(frozen=True, slots=True)
class VentureEvaluationReport:
    report_id: str
    plan_id: str
    venture_brief_id: str
    scope: Scope
    recommendation: VentureRecommendation
    recommendation_rationale: str
    sections: tuple[VentureReportSection, ...]
    claims: tuple[VentureEvaluationClaim, ...]
    department_output_refs: tuple[tuple[str, tuple[str, ...]], ...]
    independent_review_ref: str
    independent_reviewer_employee_ref: str
    preparer_employee_refs: tuple[str, ...]
    critical_vetoes: tuple[str, ...] = ()
    pilot_success_criteria: tuple[str, ...] = ()
    owner_decision_required: bool = True
    requires_owner_risk_acceptance: bool = True
    formation_authorized: bool = False
    external_commitments_authorized: bool = False
    classification_id: str = ""

    def __post_init__(self) -> None:
        for name in (
            "report_id", "plan_id", "venture_brief_id",
            "recommendation_rationale", "independent_review_ref",
            "independent_reviewer_employee_ref",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise VentureReportError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise VentureReportError("Foundation scope is required")
        if not isinstance(self.classification_id, str):
            raise VentureReportError("classification_id must be text")
        object.__setattr__(self, "recommendation", VentureRecommendation(self.recommendation))
        if not isinstance(self.sections, tuple) or any(
            not isinstance(item, VentureReportSection) for item in self.sections
        ):
            raise VentureReportError("sections must contain VentureReportSection records")
        section_keys = tuple(item.section_key for item in self.sections)
        if len(set(section_keys)) != len(section_keys):
            raise VentureReportError("Report section keys must be unique")
        if set(section_keys) != set(REQUIRED_REPORT_SECTIONS):
            missing = sorted(set(REQUIRED_REPORT_SECTIONS) - set(section_keys))
            extra = sorted(set(section_keys) - set(REQUIRED_REPORT_SECTIONS))
            raise VentureReportError(f"Report sections mismatch; missing={missing}, extra={extra}")
        if not isinstance(self.claims, tuple) or any(
            not isinstance(item, VentureEvaluationClaim) for item in self.claims
        ):
            raise VentureReportError("claims must contain VentureEvaluationClaim records")
        claim_ids = tuple(item.claim_id for item in self.claims)
        if len(set(claim_ids)) != len(claim_ids):
            raise VentureReportError("Claim IDs must be unique")
        known_claims = set(claim_ids)
        for section in self.sections:
            if set(section.claim_refs) - known_claims:
                raise VentureReportError("Report section references an unknown claim")
        if not isinstance(self.department_output_refs, tuple):
            raise VentureReportError("department_output_refs must be a tuple")
        departments = tuple(item[0] for item in self.department_output_refs)
        if len(set(departments)) != len(departments):
            raise VentureReportError("Department output references must be unique by department")
        for department_id, refs in self.department_output_refs:
            if not isinstance(department_id, str) or not department_id.strip():
                raise VentureReportError("Department ID is required")
            if not isinstance(refs, tuple) or not refs or any(
                not isinstance(ref, str) or not ref.strip() for ref in refs
            ):
                raise VentureReportError("Every selected department requires output references")
        for name in ("preparer_employee_refs", "critical_vetoes", "pilot_success_criteria"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                raise VentureReportError(f"{name} must be a tuple of non-empty text")
            if len(set(values)) != len(values):
                raise VentureReportError(f"{name} must be unique")
        if not self.preparer_employee_refs:
            raise VentureReportError("At least one accountable preparer is required")
        if self.independent_reviewer_employee_ref in self.preparer_employee_refs:
            raise VentureReportError("Independent reviewer must be outside the preparation team")
        if self.recommendation == VentureRecommendation.LIMITED_PILOT and not self.pilot_success_criteria:
            raise VentureReportError("Limited-pilot recommendations require measurable success or stop criteria")
        if self.critical_vetoes and not self.requires_owner_risk_acceptance:
            raise VentureReportError("Critical vetoes require explicit Owner risk acceptance")
        if not self.owner_decision_required:
            raise VentureReportError("The Owner retains the final venture decision")
        if self.formation_authorized or self.external_commitments_authorized:
            raise VentureReportError("A recommendation report cannot authorize formation or commitments")


def build_venture_evaluation_report(
    plan: VentureEvaluationPlan,
    *,
    report_id: str,
    recommendation: VentureRecommendation,
    recommendation_rationale: str,
    sections: tuple[VentureReportSection, ...],
    claims: tuple[VentureEvaluationClaim, ...],
    department_output_refs: tuple[tuple[str, tuple[str, ...]], ...],
    independent_review_ref: str,
    independent_reviewer_employee_ref: str,
    preparer_employee_refs: tuple[str, ...],
    critical_vetoes: tuple[str, ...] = (),
    pilot_success_criteria: tuple[str, ...] = (),
) -> VentureEvaluationReport:
    """Assemble a recommendation only after every selected workstream is represented."""
    if not isinstance(plan, VentureEvaluationPlan):
        raise VentureReportError("VentureEvaluationPlan is required")
    if not isinstance(report_id, str) or not report_id.strip():
        raise VentureReportError("report_id is required")
    expected_departments = set(plan.selected_departments)
    supplied_departments = {item[0] for item in department_output_refs}
    if supplied_departments != expected_departments:
        raise VentureReportError(
            "Department outputs must cover exactly the selected departments"
        )
    return VentureEvaluationReport(
        report_id=report_id,
        plan_id=plan.plan_id,
        venture_brief_id=plan.venture_brief_id,
        scope=plan.scope,
        recommendation=recommendation,
        recommendation_rationale=recommendation_rationale,
        sections=sections,
        claims=claims,
        department_output_refs=department_output_refs,
        independent_review_ref=independent_review_ref,
        independent_reviewer_employee_ref=independent_reviewer_employee_ref,
        preparer_employee_refs=preparer_employee_refs,
        critical_vetoes=critical_vetoes,
        pilot_success_criteria=pilot_success_criteria,
        classification_id=plan.classification_id,
    )


class VentureEvaluationReportNotFound(VentureReportError):
    """Requested recommendation report does not exist."""


class VentureEvaluationReportConflict(VentureReportError):
    """A report identifier is already persisted."""


class SQLiteVentureEvaluationReportRepository:
    """Immutable SQLite reference persistence for completed recommendation reports."""

    def __init__(self, connection) -> None:
        import sqlite3
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("SQLite connection required")
        self.connection = connection
        connection.execute(
            """CREATE TABLE IF NOT EXISTS group_venture_evaluation_reports (
                report_id TEXT PRIMARY KEY,
                plan_id TEXT NOT NULL,
                venture_brief_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT,
                record_json TEXT NOT NULL
            )"""
        )

    @staticmethod
    def _serialize(report: VentureEvaluationReport) -> str:
        import json
        from dataclasses import asdict
        data = asdict(report)
        data["scope"] = {
            "group_id": report.scope.group_id,
            "company_id": report.scope.company_id,
            "business_id": report.scope.business_id,
        }
        data["recommendation"] = report.recommendation.value
        for section, original in zip(data["sections"], report.sections):
            section["confidence"] = str(original.confidence)
        for claim, original in zip(data["claims"], report.claims):
            claim["classification"] = original.classification.value
        return json.dumps(data, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _deserialize(raw: str) -> VentureEvaluationReport:
        import json
        from group_foundation.models import Scope
        data = json.loads(raw)
        scope = data["scope"]
        data["scope"] = Scope(
            scope["group_id"], company_id=scope.get("company_id"),
            business_id=scope.get("business_id"),
        )
        data["recommendation"] = VentureRecommendation(data["recommendation"])
        data["sections"] = tuple(
            VentureReportSection(
                **{
                    **item,
                    "claim_refs": tuple(item["claim_refs"]),
                    "evidence_refs": tuple(item["evidence_refs"]),
                    "assumptions": tuple(item["assumptions"]),
                    "unknowns": tuple(item["unknowns"]),
                    "confidence": Decimal(item["confidence"]),
                }
            )
            for item in data["sections"]
        )
        data["claims"] = tuple(
            VentureEvaluationClaim(
                **{
                    **item,
                    "classification": ClaimClassification(item["classification"]),
                    "evidence_refs": tuple(item["evidence_refs"]),
                    "assumption_refs": tuple(item["assumption_refs"]),
                }
            )
            for item in data["claims"]
        )
        data["department_output_refs"] = tuple(
            (item[0], tuple(item[1])) for item in data["department_output_refs"]
        )
        for name in ("preparer_employee_refs", "critical_vetoes", "pilot_success_criteria"):
            data[name] = tuple(data[name])
        return VentureEvaluationReport(**data)

    def create(self, report: VentureEvaluationReport) -> VentureEvaluationReport:
        import sqlite3
        if not isinstance(report, VentureEvaluationReport):
            raise TypeError("VentureEvaluationReport required")
        try:
            self.connection.execute(
                "INSERT INTO group_venture_evaluation_reports VALUES (?,?,?,?,?,?,?)",
                (
                    report.report_id, report.plan_id, report.venture_brief_id,
                    report.scope.group_id, report.scope.company_id,
                    report.scope.business_id, self._serialize(report),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise VentureEvaluationReportConflict(report.report_id) from exc
        return report

    def get(self, report_id: str) -> VentureEvaluationReport:
        row = self.connection.execute(
            "SELECT record_json FROM group_venture_evaluation_reports WHERE report_id = ?",
            (report_id,),
        ).fetchone()
        if row is None:
            raise VentureEvaluationReportNotFound(report_id)
        return self._deserialize(row[0])

    def list_for_scope(self, scope, *, limit: int = 100) -> tuple[VentureEvaluationReport, ...]:
        from group_foundation.models import Scope
        if not isinstance(scope, Scope):
            raise TypeError("Foundation scope required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self.connection.execute(
            """SELECT record_json FROM group_venture_evaluation_reports
               WHERE group_id = ? AND company_id IS ? AND business_id IS ?
               ORDER BY report_id LIMIT ?""",
            (scope.group_id, scope.company_id, scope.business_id, limit),
        ).fetchall()
        return tuple(self._deserialize(row[0]) for row in rows)


class VentureEvaluationReportApplicationService:
    """Foundation-authorized immutable report persistence with independent-review verification."""

    def __init__(
        self, *, context_verifier, authorizer,
        repository: SQLiteVentureEvaluationReportRepository,
        audit_sink, transaction_context, permission_refs,
        review_verifier, artifact_verifier, owner_principal_id: str,
    ) -> None:
        from collections.abc import Mapping
        from group_foundation.trusted_identity import TrustedRequestContext
        required = {"create", "read"}
        if not isinstance(permission_refs, Mapping) or set(permission_refs) != required:
            raise ValueError("Exact report permission references are required")
        if any(not isinstance(value, str) or not value.strip() for value in permission_refs.values()):
            raise ValueError("Report permission references must be non-empty")
        if not callable(transaction_context):
            raise TypeError("Transaction context is required")
        if not callable(getattr(review_verifier, "verify_independent_review", None)):
            raise ValueError("An independent-review verifier is mandatory")
        if not callable(getattr(artifact_verifier, "verify_report_artifacts", None)):
            raise ValueError("A report artifact/evidence verifier is mandatory")
        if not isinstance(owner_principal_id, str) or not owner_principal_id.strip():
            raise ValueError("The authoritative Owner principal reference is required")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.repository = repository
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.permission_refs = dict(permission_refs)
        self.review_verifier = review_verifier
        self.artifact_verifier = artifact_verifier
        self.owner_principal_id = owner_principal_id

    def _trusted(self, context):
        from group_foundation.trusted_identity import TrustedRequestContext
        if not isinstance(context, TrustedRequestContext):
            raise VentureReportError("Trusted context required")
        trusted = self.context_verifier.verify(context)
        if not isinstance(trusted, TrustedRequestContext):
            raise VentureReportError("Invalid trusted context")
        return trusted

    def _authorize(self, trusted, action: str, scope) -> None:
        self.authorizer.require_scope(
            trusted.principal.employee_id, self.permission_refs[action], scope,
        )

    def create(self, context, report: VentureEvaluationReport, *, correlation_id: str):
        trusted = self._trusted(context)
        if not isinstance(report, VentureEvaluationReport):
            raise VentureReportError("VentureEvaluationReport is required")
        self._authorize(trusted, "create", report.scope)
        if report.independent_reviewer_employee_ref in report.preparer_employee_refs:
            raise VentureReportError("Independent reviewer is part of the preparation team")
        artifacts_verified = self.artifact_verifier.verify_report_artifacts(
            report=report, plan_id=report.plan_id, scope=report.scope,
        )
        if artifacts_verified is not True:
            raise VentureReportError("Department outputs and report evidence references were not verified")
        verified = self.review_verifier.verify_independent_review(
            review_ref=report.independent_review_ref,
            reviewer_employee_ref=report.independent_reviewer_employee_ref,
            preparer_employee_refs=report.preparer_employee_refs,
            owner_principal_id=self.owner_principal_id,
            plan_id=report.plan_id,
            scope=report.scope,
        )
        if verified is not True:
            raise VentureReportError("Independent review was not verified")
        with self.transaction_context():
            saved = self.repository.create(report)
            self.audit_sink.record_strategy_event(
                principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,
                scope=report.scope, record_type="venture_evaluation_report",
                record_id=report.report_id, action="venture_evaluation_report.created",
                status=report.recommendation.value, version=1,
                correlation_id=correlation_id,
            )
        return saved

    def get(self, context, report_id: str, *, correlation_id: str):
        trusted = self._trusted(context)
        report = self.repository.get(report_id)
        self._authorize(trusted, "read", report.scope)
        self.audit_sink.record_strategy_read(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=report.scope, record_type="venture_evaluation_report",
            record_id=report.report_id, correlation_id=correlation_id,
        )
        return report

    def list_for_scope(self, context, scope, *, correlation_id: str, limit: int = 100):
        trusted = self._trusted(context)
        self._authorize(trusted, "read", scope)
        reports = self.repository.list_for_scope(scope, limit=limit)
        self.audit_sink.record_strategy_read(
            principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,
            scope=scope, record_type="venture_evaluation_report",
            record_id=None, correlation_id=correlation_id,
        )
        return reports
