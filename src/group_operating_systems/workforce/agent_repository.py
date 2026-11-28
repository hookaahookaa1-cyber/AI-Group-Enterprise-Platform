"""SQLite reference repository for virtual AI-agent capability profiles and slots."""
from __future__ import annotations

import json
import sqlite3

from group_foundation.models import Scope

from .agent_models import (
    AgentCapabilityProfile,
    AgentCapabilityStatus,
    AgentCapabilityEvidence,
    AgentToolEvidence,
    AgentCompetencyEvidence,
    AgentEvidenceStatus,
)
from .competency import ProficiencyLevel


class AgentCapabilityRepositoryError(RuntimeError):
    pass


class AgentCapabilityProfileNotFound(AgentCapabilityRepositoryError):
    pass


class AgentCapabilityProfileExists(AgentCapabilityRepositoryError):
    pass


class AgentCapabilityConcurrencyConflict(AgentCapabilityRepositoryError):
    pass


class AgentCapabilityReservationConflict(AgentCapabilityRepositoryError):
    pass


class SQLiteAgentCapabilityRepository:
    SCHEMA_VERSION = 1

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS group_agent_capability_profiles (
                employee_id TEXT PRIMARY KEY,
                principal_ref TEXT NOT NULL UNIQUE,
                group_id TEXT NOT NULL,
                schema_version INTEGER NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS group_agent_capability_profile_versions (
                employee_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL,
                PRIMARY KEY (employee_id, version)
            )
            """
        )
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS group_agent_task_reservations (
                task_id TEXT PRIMARY KEY,
                employee_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                status TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

    @property
    def connection(self) -> sqlite3.Connection:
        return self._connection

    @staticmethod
    def _serialize(profile: AgentCapabilityProfile) -> str:
        data = {
            "employee_id": profile.employee_id,
            "principal_ref": profile.principal_ref,
            "scope": {"group_id": profile.scope.group_id},
            "status": profile.status.value,
            "capability_evidence": [
                {
                    "capability_id": item.capability_id,
                    "evaluation_suite_ref": item.evaluation_suite_ref,
                    "evaluation_run_ref": item.evaluation_run_ref,
                    "evidence_refs": list(item.evidence_refs),
                    "status": item.status.value,
                    "evaluated_at": item.evaluated_at,
                    "expires_at": item.expires_at,
                }
                for item in profile.capability_evidence
            ],
            "tool_evidence": [
                {
                    "tool_ref": item.tool_ref,
                    "evaluation_suite_ref": item.evaluation_suite_ref,
                    "evaluation_run_ref": item.evaluation_run_ref,
                    "evidence_refs": list(item.evidence_refs),
                    "status": item.status.value,
                    "evaluated_at": item.evaluated_at,
                    "expires_at": item.expires_at,
                }
                for item in profile.tool_evidence
            ],
            "competencies": [
                {
                    "competency_id": item.competency_id,
                    "proficiency": item.proficiency.value,
                    "evaluation_suite_ref": item.evaluation_suite_ref,
                    "evaluation_run_ref": item.evaluation_run_ref,
                    "evidence_refs": list(item.evidence_refs),
                    "status": item.status.value,
                    "evaluated_at": item.evaluated_at,
                    "expires_at": item.expires_at,
                }
                for item in profile.competencies
            ],
            "supported_locales": list(profile.supported_locales),
            "max_concurrent_tasks": profile.max_concurrent_tasks,
            "last_evaluated_at": profile.last_evaluated_at,
            "updated_at": profile.updated_at,
            "model_profile_ref": profile.model_profile_ref,
            "version": profile.version,
        }
        return json.dumps(data, separators=(",", ":"), sort_keys=True, allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> AgentCapabilityProfile:
        data = json.loads(raw)
        return AgentCapabilityProfile(
            employee_id=data["employee_id"],
            principal_ref=data["principal_ref"],
            scope=Scope(data["scope"]["group_id"]),
            status=AgentCapabilityStatus(data["status"]),
            capability_evidence=tuple(
                AgentCapabilityEvidence(
                    capability_id=item["capability_id"],
                    evaluation_suite_ref=item["evaluation_suite_ref"],
                    evaluation_run_ref=item["evaluation_run_ref"],
                    evidence_refs=tuple(item["evidence_refs"]),
                    status=AgentEvidenceStatus(item["status"]),
                    evaluated_at=item["evaluated_at"],
                    expires_at=item["expires_at"],
                )
                for item in data["capability_evidence"]
            ),
            tool_evidence=tuple(
                AgentToolEvidence(
                    tool_ref=item["tool_ref"],
                    evaluation_suite_ref=item["evaluation_suite_ref"],
                    evaluation_run_ref=item["evaluation_run_ref"],
                    evidence_refs=tuple(item["evidence_refs"]),
                    status=AgentEvidenceStatus(item["status"]),
                    evaluated_at=item["evaluated_at"],
                    expires_at=item["expires_at"],
                )
                for item in data["tool_evidence"]
            ),
            competencies=tuple(
                AgentCompetencyEvidence(
                    competency_id=item["competency_id"],
                    proficiency=ProficiencyLevel(item["proficiency"]),
                    evaluation_suite_ref=item["evaluation_suite_ref"],
                    evaluation_run_ref=item["evaluation_run_ref"],
                    evidence_refs=tuple(item["evidence_refs"]),
                    status=AgentEvidenceStatus(item["status"]),
                    evaluated_at=item["evaluated_at"],
                    expires_at=item["expires_at"],
                )
                for item in data["competencies"]
            ),
            supported_locales=tuple(data["supported_locales"]),
            max_concurrent_tasks=data["max_concurrent_tasks"],
            last_evaluated_at=data["last_evaluated_at"],
            updated_at=data["updated_at"],
            model_profile_ref=data.get("model_profile_ref"),
            version=data["version"],
        )

    def get_scope(self, employee_id: str) -> Scope:
        row = self._connection.execute(
            "SELECT group_id FROM group_agent_capability_profiles WHERE employee_id = ?",
            (employee_id,),
        ).fetchone()
        if row is None:
            raise AgentCapabilityProfileNotFound(employee_id)
        return Scope(row[0])

    def create(self, profile: AgentCapabilityProfile) -> AgentCapabilityProfile:
        if not isinstance(profile, AgentCapabilityProfile):
            raise TypeError("profile must be an AgentCapabilityProfile")
        if profile.version != 1:
            raise ValueError("New agent capability profiles must start at version 1")
        try:
            self._connection.execute(
                """
                INSERT INTO group_agent_capability_profiles
                    (employee_id, principal_ref, group_id, schema_version, version, record_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    profile.employee_id, profile.principal_ref, profile.scope.group_id,
                    self.SCHEMA_VERSION, profile.version, self._serialize(profile),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise AgentCapabilityProfileExists(profile.employee_id) from exc
        self._connection.execute(
            "INSERT INTO group_agent_capability_profile_versions (employee_id, version, record_json) VALUES (?, ?, ?)",
            (profile.employee_id, profile.version, self._serialize(profile)),
        )
        return profile

    def get(self, employee_id: str) -> AgentCapabilityProfile:
        row = self._connection.execute(
            "SELECT schema_version, record_json FROM group_agent_capability_profiles WHERE employee_id = ?",
            (employee_id,),
        ).fetchone()
        if row is None:
            raise AgentCapabilityProfileNotFound(employee_id)
        if row[0] != self.SCHEMA_VERSION:
            raise AgentCapabilityRepositoryError("Unsupported agent capability profile schema version")
        profile = self._deserialize(row[1])
        if profile.employee_id != employee_id:
            raise AgentCapabilityRepositoryError("Agent capability profile key mismatch")
        return profile

    def get_version(self, employee_id: str, version: int) -> AgentCapabilityProfile:
        row = self._connection.execute(
            "SELECT record_json FROM group_agent_capability_profile_versions WHERE employee_id = ? AND version = ?",
            (employee_id, version),
        ).fetchone()
        if row is None:
            raise AgentCapabilityProfileNotFound(f"{employee_id}@{version}")
        return self._deserialize(row[0])

    def save(self, profile: AgentCapabilityProfile, *, expected_version: int) -> AgentCapabilityProfile:
        if not isinstance(profile, AgentCapabilityProfile):
            raise TypeError("profile must be an AgentCapabilityProfile")
        if profile.version != expected_version + 1:
            raise ValueError("Updated profile version must be exactly expected_version + 1")
        current = self.get(profile.employee_id)
        if profile.scope != current.scope or profile.principal_ref != current.principal_ref:
            raise AgentCapabilityRepositoryError("Agent identity and Group scope are immutable")
        active_slots = self.active_task_count(profile.employee_id, profile.scope)
        if active_slots and profile.status != AgentCapabilityStatus.ACTIVE:
            raise AgentCapabilityRepositoryError("Cannot suspend or retire an agent with active task slots")
        if active_slots > profile.max_concurrent_tasks:
            raise AgentCapabilityRepositoryError("Cannot reduce concurrency below active task reservations")
        cursor = self._connection.execute(
            """
            UPDATE group_agent_capability_profiles
               SET version = ?, record_json = ?
             WHERE employee_id = ? AND version = ?
            """,
            (profile.version, self._serialize(profile), profile.employee_id, expected_version),
        )
        if cursor.rowcount == 0:
            raise AgentCapabilityConcurrencyConflict(profile.employee_id)
        self._connection.execute(
            "INSERT INTO group_agent_capability_profile_versions (employee_id, version, record_json) VALUES (?, ?, ?)",
            (profile.employee_id, profile.version, self._serialize(profile)),
        )
        return profile

    def active_task_count(self, employee_id: str, scope: Scope) -> int:
        return int(self._connection.execute(
            """
            SELECT COUNT(*) FROM group_agent_task_reservations
             WHERE employee_id = ? AND group_id = ? AND status = 'reserved'
            """,
            (employee_id, scope.group_id),
        ).fetchone()[0])

    def reserve_task_slot(
        self,
        *,
        employee_id: str,
        task_id: str,
        scope: Scope,
        updated_at: str,
    ) -> bool:
        profile = self.get(employee_id)
        if profile.scope.group_id != scope.group_id or profile.status != AgentCapabilityStatus.ACTIVE:
            return False
        existing = self._connection.execute(
            "SELECT employee_id, group_id, status FROM group_agent_task_reservations WHERE task_id = ?",
            (task_id,),
        ).fetchone()
        if existing is not None and existing[2] == "reserved":
            if existing[0] == employee_id and existing[1] == scope.group_id:
                return True
            raise AgentCapabilityReservationConflict("Task already has a different active agent reservation")
        if self.active_task_count(employee_id, scope) >= profile.max_concurrent_tasks:
            return False
        self._connection.execute(
            """
            INSERT INTO group_agent_task_reservations (task_id, employee_id, group_id, status, updated_at)
            VALUES (?, ?, ?, 'reserved', ?)
            ON CONFLICT(task_id) DO UPDATE SET
                employee_id = excluded.employee_id,
                group_id = excluded.group_id,
                status = 'reserved',
                updated_at = excluded.updated_at
            """,
            (task_id, employee_id, scope.group_id, updated_at),
        )
        return True

    def release_task_slot(self, task_id: str, *, updated_at: str) -> None:
        self._connection.execute(
            """
            UPDATE group_agent_task_reservations
               SET status = 'released', updated_at = ?
             WHERE task_id = ? AND status = 'reserved'
            """,
            (updated_at, task_id),
        )
