"""SQLite reference repository for privacy-minimized human talent profiles."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime

from group_foundation.models import Scope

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
    ProficiencyLevel,
    QualificationEvidence,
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

    @staticmethod
    def _serialize(profile: HumanTalentProfile) -> str:
        data = {
            "employee_id": profile.employee_id,
            "scope": {"group_id": profile.scope.group_id},
            "employment_status": profile.employment_status.value,
            "role_ids": list(profile.role_ids),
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
            role_ids=tuple(data["role_ids"]),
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
        return profile
