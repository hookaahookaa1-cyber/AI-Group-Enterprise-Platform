"""SQLite reference repository for privacy-minimized human talent profiles."""
from __future__ import annotations

import json
import math
import sqlite3

from group_foundation.models import Scope
from group_operating_systems.workforce.competency import ProficiencyLevel

from .models import (
    CapacitySnapshot,
    CompetencyEvidence,
    ConflictOfInterest,
    ConflictStatus,
    EmploymentStatus,
    EvidenceSource,
    EvidenceStatus,
    ExperienceEvidence,
    HumanTalentProfile,
    QualificationEvidence,
    TrainingEvidence,
    PerformanceEvidence,
    DevelopmentGoal,
    DevelopmentGoalStatus,
)


class TalentProfileRepositoryError(RuntimeError):
    pass


class TalentProfileNotFound(TalentProfileRepositoryError):
    pass


class TalentProfileAlreadyExists(TalentProfileRepositoryError):
    pass


class TalentProfileConcurrencyConflict(TalentProfileRepositoryError):
    pass


class TalentProfileSchemaUnsupported(TalentProfileRepositoryError):
    pass


class TalentProfileCapacityConflict(TalentProfileRepositoryError):
    pass


class SQLiteHumanTalentProfileRepository:
    SCHEMA_VERSION = 1

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS group_hr_talent_profiles (
                employee_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                schema_version INTEGER NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS group_hr_talent_profile_versions (
                employee_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL,
                PRIMARY KEY (employee_id, version)
            )
            """
        )
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS group_hr_capacity_reservations (
                task_id TEXT PRIMARY KEY,
                employee_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                period_start TEXT NOT NULL,
                period_end TEXT NOT NULL,
                effort_hours REAL NOT NULL,
                status TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

    @staticmethod
    def _serialize(profile: HumanTalentProfile) -> str:
        data = {
            "employee_id": profile.employee_id,
            "scope": {"group_id": profile.scope.group_id},
            "employment_status": profile.employment_status.value,
            "competencies": [
                {
                    "competency_id": item.competency_id,
                    "proficiency": item.proficiency.value,
                    "source": item.source.value,
                    "status": item.status.value,
                    "evidence_refs": list(item.evidence_refs),
                    "assessor_ref": item.assessor_ref,
                    "verified_at": item.verified_at,
                    "review_at": item.review_at,
                    "expires_at": item.expires_at,
                    "confidence": item.confidence,
                }
                for item in profile.competencies
            ],
            "qualifications": [
                {
                    "qualification_ref": item.qualification_ref,
                    "title": item.title,
                    "issuer": item.issuer,
                    "status": item.status.value,
                    "evidence_refs": list(item.evidence_refs),
                    "verified_by": item.verified_by,
                    "verified_at": item.verified_at,
                    "expires_at": item.expires_at,
                }
                for item in profile.qualifications
            ],
            "experience": [
                {
                    "domain_id": item.domain_id,
                    "months": item.months,
                    "status": item.status.value,
                    "evidence_refs": list(item.evidence_refs),
                    "verified_by": item.verified_by,
                    "verified_at": item.verified_at,
                    "review_at": item.review_at,
                    "expires_at": item.expires_at,
                }
                for item in profile.experience
            ],
            "capacity": {
                "period_start": profile.capacity.period_start,
                "period_end": profile.capacity.period_end,
                "available_hours": profile.capacity.available_hours,
                "allocated_hours": profile.capacity.allocated_hours,
                "reserved_hours": profile.capacity.reserved_hours,
                "updated_at": profile.capacity.updated_at,
            },
            "training": [
                {
                    "training_ref": item.training_ref,
                    "title": item.title,
                    "provider": item.provider,
                    "status": item.status.value,
                    "evidence_refs": list(item.evidence_refs),
                    "verified_by": item.verified_by,
                    "completed_at": item.completed_at,
                    "expires_at": item.expires_at,
                }
                for item in profile.training
            ],
            "performance": [
                {
                    "metric_ref": item.metric_ref,
                    "period_start": item.period_start,
                    "period_end": item.period_end,
                    "value": item.value,
                    "unit": item.unit,
                    "evidence_refs": list(item.evidence_refs),
                    "reviewed_by": item.reviewed_by,
                    "reviewed_at": item.reviewed_at,
                    "status": item.status.value,
                }
                for item in profile.performance
            ],
            "development_goals": [
                {
                    "goal_ref": item.goal_ref,
                    "competency_id": item.competency_id,
                    "target_level": item.target_level.value,
                    "due_at": item.due_at,
                    "status": item.status.value,
                    "learning_refs": list(item.learning_refs),
                }
                for item in profile.development_goals
            ],
            "responsibilities": list(profile.responsibilities),
            "conflicts": [
                {
                    "conflict_ref": item.conflict_ref,
                    "status": item.status.value,
                    "department_id": item.department_id,
                    "task_id": item.task_id,
                    "reviewed_at": item.reviewed_at,
                }
                for item in profile.conflicts
            ],
            "version": profile.version,
            "updated_at": profile.updated_at,
        }
        return json.dumps(data, separators=(",", ":"), sort_keys=True, allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> HumanTalentProfile:
        data = json.loads(raw)
        capacity = data["capacity"]
        return HumanTalentProfile(
            employee_id=data["employee_id"],
            scope=Scope(data["scope"]["group_id"]),
            employment_status=EmploymentStatus(data["employment_status"]),
            competencies=tuple(
                CompetencyEvidence(
                    competency_id=item["competency_id"],
                    proficiency=ProficiencyLevel(item["proficiency"]),
                    source=EvidenceSource(item["source"]),
                    status=EvidenceStatus(item["status"]),
                    evidence_refs=tuple(item.get("evidence_refs", ())),
                    assessor_ref=item.get("assessor_ref"),
                    verified_at=item.get("verified_at"),
                    review_at=item.get("review_at"),
                    expires_at=item.get("expires_at"),
                    confidence=item.get("confidence"),
                )
                for item in data["competencies"]
            ),
            qualifications=tuple(
                QualificationEvidence(
                    qualification_ref=item["qualification_ref"],
                    title=item["title"],
                    issuer=item["issuer"],
                    status=EvidenceStatus(item["status"]),
                    evidence_refs=tuple(item.get("evidence_refs", ())),
                    verified_by=item.get("verified_by"),
                    verified_at=item.get("verified_at"),
                    expires_at=item.get("expires_at"),
                )
                for item in data["qualifications"]
            ),
            experience=tuple(
                ExperienceEvidence(
                    domain_id=item["domain_id"],
                    months=item["months"],
                    status=EvidenceStatus(item["status"]),
                    evidence_refs=tuple(item.get("evidence_refs", ())),
                    verified_by=item.get("verified_by"),
                    verified_at=item.get("verified_at"),
                    review_at=item.get("review_at"),
                    expires_at=item.get("expires_at"),
                )
                for item in data["experience"]
            ),
            capacity=CapacitySnapshot(
                period_start=capacity["period_start"],
                period_end=capacity["period_end"],
                available_hours=capacity["available_hours"],
                allocated_hours=capacity["allocated_hours"],
                reserved_hours=capacity["reserved_hours"],
                updated_at=capacity["updated_at"],
            ),
            training=tuple(
                TrainingEvidence(
                    training_ref=item["training_ref"],
                    title=item["title"],
                    provider=item["provider"],
                    status=EvidenceStatus(item["status"]),
                    evidence_refs=tuple(item.get("evidence_refs", ())),
                    verified_by=item.get("verified_by"),
                    completed_at=item.get("completed_at"),
                    expires_at=item.get("expires_at"),
                )
                for item in data.get("training", [])
            ),
            performance=tuple(
                PerformanceEvidence(
                    metric_ref=item["metric_ref"],
                    period_start=item["period_start"],
                    period_end=item["period_end"],
                    value=item["value"],
                    unit=item["unit"],
                    evidence_refs=tuple(item["evidence_refs"]),
                    reviewed_by=item["reviewed_by"],
                    reviewed_at=item["reviewed_at"],
                    status=EvidenceStatus(item["status"]),
                )
                for item in data.get("performance", [])
            ),
            development_goals=tuple(
                DevelopmentGoal(
                    goal_ref=item["goal_ref"],
                    competency_id=item["competency_id"],
                    target_level=ProficiencyLevel(item["target_level"]),
                    due_at=item["due_at"],
                    status=DevelopmentGoalStatus(item["status"]),
                    learning_refs=tuple(item.get("learning_refs", ())),
                )
                for item in data.get("development_goals", [])
            ),
            responsibilities=tuple(data.get("responsibilities", ())),
            conflicts=tuple(
                ConflictOfInterest(
                    conflict_ref=item["conflict_ref"],
                    status=ConflictStatus(item["status"]),
                    department_id=item.get("department_id"),
                    task_id=item.get("task_id"),
                    reviewed_at=item.get("reviewed_at"),
                )
                for item in data.get("conflicts", [])
            ),
            version=data["version"],
            updated_at=data["updated_at"],
        )

    @property
    def connection(self) -> sqlite3.Connection:
        return self._connection

    def get_scope(self, employee_id: str) -> Scope:
        row = self._connection.execute(
            "SELECT group_id FROM group_hr_talent_profiles WHERE employee_id = ?",
            (employee_id,),
        ).fetchone()
        if row is None:
            raise TalentProfileNotFound(employee_id)
        return Scope(row[0])

    def create(self, profile: HumanTalentProfile) -> HumanTalentProfile:
        if not isinstance(profile, HumanTalentProfile):
            raise TypeError("profile must be a HumanTalentProfile")
        if profile.version != 1:
            raise ValueError("New talent profiles must start at version 1")
        try:
            self._connection.execute(
                """
                INSERT INTO group_hr_talent_profiles
                    (employee_id, group_id, schema_version, version, record_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    profile.employee_id,
                    profile.scope.group_id,
                    self.SCHEMA_VERSION,
                    profile.version,
                    self._serialize(profile),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise TalentProfileAlreadyExists(profile.employee_id) from exc
        self._connection.execute(
            "INSERT INTO group_hr_talent_profile_versions (employee_id, version, record_json) VALUES (?, ?, ?)",
            (profile.employee_id, profile.version, self._serialize(profile)),
        )
        return profile

    def get(self, employee_id: str) -> HumanTalentProfile:
        row = self._connection.execute(
            "SELECT schema_version, record_json FROM group_hr_talent_profiles WHERE employee_id = ?",
            (employee_id,),
        ).fetchone()
        if row is None:
            raise TalentProfileNotFound(employee_id)
        schema_version, raw = row
        if schema_version != self.SCHEMA_VERSION:
            raise TalentProfileSchemaUnsupported(schema_version)
        profile = self._deserialize(raw)
        if profile.employee_id != employee_id:
            raise TalentProfileRepositoryError("Profile key does not match employee ID")
        return profile

    def save(self, profile: HumanTalentProfile, *, expected_version: int) -> HumanTalentProfile:
        if not isinstance(profile, HumanTalentProfile):
            raise TypeError("profile must be a HumanTalentProfile")
        if profile.version != expected_version + 1:
            raise ValueError("Updated profile version must be exactly expected_version + 1")
        current = self.get(profile.employee_id)
        if current.scope != profile.scope:
            raise TalentProfileRepositoryError("Talent profile Group scope is immutable")
        active_reserved = self.active_reserved_hours(profile.employee_id, current)
        if active_reserved:
            if (
                current.capacity.period_start != profile.capacity.period_start
                or current.capacity.period_end != profile.capacity.period_end
            ):
                raise TalentProfileCapacityConflict("Cannot change capacity period while active task reservations exist")
            if profile.employment_status != EmploymentStatus.ACTIVE:
                raise TalentProfileCapacityConflict("Cannot deactivate an employee with active task capacity reservations")
            if (
                profile.capacity.allocated_hours
                + profile.capacity.reserved_hours
                + active_reserved
                > profile.capacity.available_hours
            ):
                raise TalentProfileCapacityConflict("Updated capacity would invalidate active task reservations")
        cursor = self._connection.execute(
            """
            UPDATE group_hr_talent_profiles
               SET version = ?, record_json = ?
             WHERE employee_id = ? AND version = ?
            """,
            (profile.version, self._serialize(profile), profile.employee_id, expected_version),
        )
        if cursor.rowcount == 0:
            raise TalentProfileConcurrencyConflict(profile.employee_id)
        self._connection.execute(
            "INSERT INTO group_hr_talent_profile_versions (employee_id, version, record_json) VALUES (?, ?, ?)",
            (profile.employee_id, profile.version, self._serialize(profile)),
        )
        return profile

    def get_version(self, employee_id: str, version: int) -> HumanTalentProfile:
        row = self._connection.execute(
            "SELECT record_json FROM group_hr_talent_profile_versions WHERE employee_id = ? AND version = ?",
            (employee_id, version),
        ).fetchone()
        if row is None:
            raise TalentProfileNotFound(f"{employee_id}@{version}")
        return self._deserialize(row[0])

    def active_reserved_hours(self, employee_id: str, profile: HumanTalentProfile) -> float:
        return float(self._connection.execute(
            """
            SELECT COALESCE(SUM(effort_hours), 0)
              FROM group_hr_capacity_reservations
             WHERE employee_id = ? AND group_id = ?
               AND period_start = ? AND period_end = ? AND status = 'reserved'
            """,
            (
                employee_id, profile.scope.group_id,
                profile.capacity.period_start, profile.capacity.period_end,
            ),
        ).fetchone()[0])

    def reserve_capacity(
        self,
        *,
        employee_id: str,
        task_id: str,
        scope: Scope,
        effort_hours: float,
        updated_at: str,
    ) -> bool:
        profile = self.get(employee_id)
        if profile.scope.group_id != scope.group_id or profile.employment_status != EmploymentStatus.ACTIVE:
            return False
        if (
            isinstance(effort_hours, bool)
            or not isinstance(effort_hours, (int, float))
            or not math.isfinite(effort_hours)
            or effort_hours <= 0
        ):
            raise ValueError("effort_hours must be finite and positive")
        existing = self._connection.execute(
            "SELECT employee_id, group_id, period_start, period_end, effort_hours, status "
            "FROM group_hr_capacity_reservations WHERE task_id = ?",
            (task_id,),
        ).fetchone()
        if existing is not None and existing[5] == "reserved":
            if (
                existing[0] == employee_id and existing[1] == scope.group_id
                and existing[2] == profile.capacity.period_start
                and existing[3] == profile.capacity.period_end
                and existing[4] == effort_hours
            ):
                return True
            raise TalentProfileConcurrencyConflict("Task already has a different active capacity reservation")
        reserved = self._connection.execute(
            """
            SELECT COALESCE(SUM(effort_hours), 0)
              FROM group_hr_capacity_reservations
             WHERE employee_id = ? AND group_id = ?
               AND period_start = ? AND period_end = ? AND status = 'reserved'
               AND task_id != ?
            """,
            (
                employee_id, scope.group_id, profile.capacity.period_start,
                profile.capacity.period_end, task_id,
            ),
        ).fetchone()[0]
        total = profile.capacity.allocated_hours + profile.capacity.reserved_hours + reserved + effort_hours
        if total > profile.capacity.available_hours:
            return False
        self._connection.execute(
            """
            INSERT INTO group_hr_capacity_reservations
                (task_id, employee_id, group_id, period_start, period_end, effort_hours, status, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 'reserved', ?)
            ON CONFLICT(task_id) DO UPDATE SET
                employee_id = excluded.employee_id,
                group_id = excluded.group_id,
                period_start = excluded.period_start,
                period_end = excluded.period_end,
                effort_hours = excluded.effort_hours,
                status = 'reserved',
                updated_at = excluded.updated_at
            """,
            (
                task_id, employee_id, scope.group_id, profile.capacity.period_start,
                profile.capacity.period_end, float(effort_hours), updated_at,
            ),
        )
        return True

    def release_capacity(self, task_id: str, *, updated_at: str) -> None:
        self._connection.execute(
            """
            UPDATE group_hr_capacity_reservations
               SET status = 'released', updated_at = ?
             WHERE task_id = ? AND status = 'reserved'
            """,
            (updated_at, task_id),
        )
