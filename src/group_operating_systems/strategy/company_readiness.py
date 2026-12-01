"""Evidence-backed, versioned readiness assessments for Company Factory plans."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from enum import StrEnum

from .company_operating_plan import CompanyOperatingPlan, ReadinessState


class ReadinessDimension(StrEnum):
    DIGITAL = "digital"
    OPERATIONAL = "operational"
    COMMERCIAL = "commercial"
    LEGAL_REGULATORY = "legal_regulatory"


@dataclass(frozen=True, slots=True)
class ReadinessGateAssessment:
    dimension: ReadinessDimension
    state: ReadinessState
    acceptance_criteria_refs: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    blockers: tuple[str, ...]
    assessed_by: str
    assessed_at: str
    independent_reviewer: str = ""
    reviewed_at: str = ""
    approval_ref: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "dimension", ReadinessDimension(self.dimension))
        object.__setattr__(self, "state", ReadinessState(self.state))
        for field in ("acceptance_criteria_refs", "evidence_refs", "blockers"):
            values = getattr(self, field)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{field} must be a tuple of non-empty strings")
            if len(values) != len(set(values)):
                raise ValueError(f"{field} must not contain duplicates")
        for field in ("assessed_by", "assessed_at", "independent_reviewer", "reviewed_at", "approval_ref"):
            value = getattr(self, field)
            if not isinstance(value, str):
                raise TypeError(f"{field} must be a string")
        if self.state == ReadinessState.NOT_ASSESSED:
            if any((self.acceptance_criteria_refs, self.evidence_refs, self.blockers,
                    self.assessed_by, self.assessed_at, self.independent_reviewer,
                    self.reviewed_at, self.approval_ref)):
                raise ValueError("NOT_ASSESSED gates cannot carry assessment or approval evidence")
        else:
            if not self.acceptance_criteria_refs or not self.assessed_by.strip() or not self.assessed_at.strip():
                raise ValueError("Assessed gates require criteria, assessor and assessment timestamp")
        if self.state == ReadinessState.IN_PROGRESS and self.blockers:
            raise ValueError("IN_PROGRESS gates use open work, not blocking findings")
        if self.state == ReadinessState.BLOCKED and not self.blockers:
            raise ValueError("BLOCKED gates must state at least one blocker")
        if self.state == ReadinessState.READY:
            if not self.evidence_refs:
                raise ValueError("READY gates require evidence references")
            if not self.independent_reviewer.strip() or not self.reviewed_at.strip() or not self.approval_ref.strip():
                raise ValueError("READY gates require independent review and an approval evidence reference")
            if self.independent_reviewer == self.assessed_by:
                raise ValueError("The assessor cannot independently review their own readiness decision")


@dataclass(frozen=True, slots=True)
class CompanyReadinessAssessmentSet:
    assessment_set_id: str
    operating_plan_id: str
    blueprint_id: str
    blueprint_version: int
    assessment_version: int
    assessments: tuple[ReadinessGateAssessment, ...]
    created_by: str
    created_at: str
    supersedes_assessment_set_id: str = ""

    def __post_init__(self) -> None:
        for field in ("assessment_set_id", "operating_plan_id", "blueprint_id", "created_by", "created_at"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} is required")
        for field in ("blueprint_version", "assessment_version"):
            value = getattr(self, field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{field} must be a positive integer")
        if self.assessment_version == 1 and self.supersedes_assessment_set_id:
            raise ValueError("Version 1 cannot supersede another assessment set")
        if self.assessment_version > 1 and not self.supersedes_assessment_set_id.strip():
            raise ValueError("Subsequent assessment versions must identify the prior assessment set")
        if not isinstance(self.assessments, tuple) or any(
            not isinstance(item, ReadinessGateAssessment) for item in self.assessments
        ):
            raise TypeError("assessments must be a tuple of ReadinessGateAssessment")
        dimensions = [item.dimension for item in self.assessments]
        if set(dimensions) != set(ReadinessDimension) or len(dimensions) != len(ReadinessDimension):
            raise ValueError("Exactly one assessment for each of the four readiness dimensions is required")


class CompanyReadinessAssessmentError(ValueError):
    pass


def build_company_readiness_assessment_set(
    operating_plan: CompanyOperatingPlan,
    assessments: tuple[ReadinessGateAssessment, ...],
    *,
    assessment_set_id: str,
    assessment_version: int,
    created_by: str,
    created_at: str,
    supersedes_assessment_set_id: str = "",
) -> CompanyReadinessAssessmentSet:
    if not isinstance(operating_plan, CompanyOperatingPlan):
        raise TypeError("operating_plan must be a CompanyOperatingPlan")
    if operating_plan.status != "draft" or operating_plan.launch_authorized:
        raise CompanyReadinessAssessmentError("Readiness assessment cannot activate or launch an operating plan")
    return CompanyReadinessAssessmentSet(
        assessment_set_id=assessment_set_id,
        operating_plan_id=operating_plan.plan_id,
        blueprint_id=operating_plan.blueprint_id,
        blueprint_version=operating_plan.blueprint_version,
        assessment_version=assessment_version,
        assessments=assessments,
        created_by=created_by,
        created_at=created_at,
        supersedes_assessment_set_id=supersedes_assessment_set_id,
    )


class CompanyReadinessAssessmentConflict(RuntimeError):
    pass


class CompanyReadinessAssessmentNotFound(RuntimeError):
    pass


class SQLiteCompanyReadinessAssessmentRepository:
    """Append-only readiness snapshots; one immutable record per plan/version."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed SQLite connection is required")
        self.connection = connection
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS group_company_readiness_assessments (
                assessment_set_id TEXT PRIMARY KEY,
                operating_plan_id TEXT NOT NULL,
                assessment_version INTEGER NOT NULL,
                blueprint_id TEXT NOT NULL,
                blueprint_version INTEGER NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE(operating_plan_id, assessment_version)
            )"""
        )

    @staticmethod
    def _serialize(record: CompanyReadinessAssessmentSet) -> str:
        data = asdict(record)
        data["assessments"] = [{
            **asdict(item),
            "dimension": item.dimension.value,
            "state": item.state.value,
        } for item in record.assessments]
        return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> CompanyReadinessAssessmentSet:
        data = json.loads(raw)
        data["assessments"] = tuple(ReadinessGateAssessment(**{
            **item,
            "dimension": ReadinessDimension(item["dimension"]),
            "state": ReadinessState(item["state"]),
            "acceptance_criteria_refs": tuple(item["acceptance_criteria_refs"]),
            "evidence_refs": tuple(item["evidence_refs"]),
            "blockers": tuple(item["blockers"]),
        }) for item in data["assessments"])
        return CompanyReadinessAssessmentSet(**data)

    def create(self, record: CompanyReadinessAssessmentSet) -> CompanyReadinessAssessmentSet:
        if not isinstance(record, CompanyReadinessAssessmentSet):
            raise TypeError("record must be a CompanyReadinessAssessmentSet")
        latest = self.get_latest_for_operating_plan(record.operating_plan_id)
        if latest is None:
            if record.assessment_version != 1 or record.supersedes_assessment_set_id:
                raise CompanyReadinessAssessmentConflict(
                    "The first readiness snapshot for an Operating Plan must be version 1"
                )
        elif (
            record.assessment_version != latest.assessment_version + 1
            or record.supersedes_assessment_set_id != latest.assessment_set_id
            or record.blueprint_id != latest.blueprint_id
            or record.blueprint_version != latest.blueprint_version
        ):
            raise CompanyReadinessAssessmentConflict(
                "A new readiness snapshot must be the next version and supersede the exact latest snapshot for the same Blueprint"
            )
        try:
            self.connection.execute(
                "INSERT INTO group_company_readiness_assessments VALUES (?,?,?,?,?,?)",
                (record.assessment_set_id, record.operating_plan_id, record.assessment_version,
                 record.blueprint_id, record.blueprint_version, self._serialize(record)),
            )
        except sqlite3.IntegrityError as exc:
            raise CompanyReadinessAssessmentConflict(record.operating_plan_id) from exc
        return record

    def get(self, assessment_set_id: str) -> CompanyReadinessAssessmentSet:
        row = self.connection.execute(
            "SELECT record_json FROM group_company_readiness_assessments WHERE assessment_set_id=?",
            (assessment_set_id,),
        ).fetchone()
        if row is None:
            raise CompanyReadinessAssessmentNotFound(assessment_set_id)
        return self._deserialize(row[0])

    def get_latest_for_operating_plan(self, operating_plan_id: str) -> CompanyReadinessAssessmentSet | None:
        """Return the highest persisted assessment version for an Operating Plan."""
        row = self.connection.execute(
            """SELECT record_json FROM group_company_readiness_assessments
               WHERE operating_plan_id=? ORDER BY assessment_version DESC LIMIT 1""",
            (operating_plan_id,),
        ).fetchone()
        return None if row is None else self._deserialize(row[0])

    def get_version(self, operating_plan_id: str, version: int) -> CompanyReadinessAssessmentSet:
        row = self.connection.execute(
            """SELECT record_json FROM group_company_readiness_assessments
               WHERE operating_plan_id=? AND assessment_version=?""",
            (operating_plan_id, version),
        ).fetchone()
        if row is None:
            raise CompanyReadinessAssessmentNotFound(f"{operating_plan_id}@{version}")
        return self._deserialize(row[0])
