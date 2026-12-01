"""Append-only versioned persistence for Foundation workforce SoD policies."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
import json
import sqlite3

from .workforce_separation_of_duties import (
    FoundationSeparationOfDutiesError,
    FoundationSeparationOfDutiesPolicyVerifier,
    SeparationOfDutiesPolicy,
)
from .repository import AuditEvent


class SoDPolicyVersionStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    RETIRED = "retired"


class SoDPolicyRegistryError(RuntimeError):
    pass


class SoDPolicyNotFound(SoDPolicyRegistryError):
    pass


class SoDPolicyNotApproved(SoDPolicyRegistryError):
    pass


class SoDPolicyConflict(SoDPolicyRegistryError):
    pass


@dataclass(frozen=True, slots=True)
class SoDPolicyVersion:
    policy: SeparationOfDutiesPolicy
    status: SoDPolicyVersionStatus
    created_at: str
    approved_at: str | None = None
    retired_at: str | None = None


class SQLiteSeparationOfDutiesPolicyRepository:
    """Immutable policy payloads with governed DRAFT -> APPROVED lifecycle.

    Latest-version reads are authoritative: a newer DRAFT or RETIRED version
    blocks fallback to an older APPROVED version.
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed SQLite connection is required")
        self.connection = connection
        connection.row_factory = sqlite3.Row
        connection.execute(
            """CREATE TABLE IF NOT EXISTS foundation_sod_policy_versions (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                policy_id TEXT NOT NULL,
                version TEXT NOT NULL,
                group_id TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('draft','approved','retired')),
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                approved_at TEXT,
                retired_at TEXT,
                UNIQUE(policy_id, version)
            )"""
        )
        connection.execute(
            """CREATE INDEX IF NOT EXISTS idx_foundation_sod_policy_latest
               ON foundation_sod_policy_versions(policy_id, sequence DESC)"""
        )

    @staticmethod
    def _serialize(policy: SeparationOfDutiesPolicy) -> str:
        return json.dumps({
            "policy_id": policy.policy_id,
            "version": policy.version,
            "group_id": policy.group_id,
            "incompatible_role_pairs": [
                list(pair) for pair in policy.incompatible_role_pairs
            ],
            "approval_request_id": policy.approval_request_id,
            "approval_evidence_ref": policy.approval_evidence_ref,
        }, sort_keys=True, separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> SeparationOfDutiesPolicy:
        data = json.loads(raw)
        return SeparationOfDutiesPolicy(
            policy_id=data["policy_id"],
            version=data["version"],
            group_id=data["group_id"],
            incompatible_role_pairs=tuple(
                tuple(pair) for pair in data["incompatible_role_pairs"]
            ),
            approval_request_id=data["approval_request_id"],
            approval_evidence_ref=data["approval_evidence_ref"],
        )

    @classmethod
    def _record(cls, row) -> SoDPolicyVersion:
        return SoDPolicyVersion(
            policy=cls._deserialize(row["payload_json"]),
            status=SoDPolicyVersionStatus(row["status"]),
            created_at=row["created_at"],
            approved_at=row["approved_at"],
            retired_at=row["retired_at"],
        )

    def create_draft(
        self, policy: SeparationOfDutiesPolicy, *,
        foundation_repository, actor_id: str,
    ) -> SoDPolicyVersion:
        if not isinstance(policy, SeparationOfDutiesPolicy):
            raise TypeError("policy must be a SeparationOfDutiesPolicy")
        if getattr(foundation_repository, "connection", None) is not self.connection:
            raise ValueError("SoD policy and Foundation repositories must share one SQLite connection")
        if actor_id not in foundation_repository.employees:
            raise ValueError("SoD policy draft author must be a registered Foundation employee")
        if policy.group_id not in foundation_repository.groups:
            raise ValueError("SoD policy draft must reference an existing Foundation Group")
        created_at = datetime.now(timezone.utc).isoformat()
        try:
            with foundation_repository.transaction():
                self.connection.execute(
                    """INSERT INTO foundation_sod_policy_versions
                       (policy_id, version, group_id, status, payload_json, created_at)
                       VALUES (?, ?, ?, 'draft', ?, ?)""",
                    (
                        policy.policy_id, policy.version, policy.group_id,
                        self._serialize(policy), created_at,
                    ),
                )
                foundation_repository.append_audit(AuditEvent(
                    event_id=f"audit:foundation-sod-policy:draft:{policy.policy_id}:{policy.version}",
                    actor_id=actor_id, action="foundation.sod_policy.create_draft",
                    resource_type="foundation_sod_policy", resource_id=f"{policy.policy_id}@{policy.version}",
                    scope_key=f"group:{policy.group_id}", outcome="draft",
                ))
        except sqlite3.IntegrityError as exc:
            raise SoDPolicyConflict(
                f"SoD policy version already exists: {policy.policy_id}@{policy.version}"
            ) from exc
        return SoDPolicyVersion(policy, SoDPolicyVersionStatus.DRAFT, created_at)

    def get(self, policy_id: str, version: str) -> SoDPolicyVersion:
        row = self.connection.execute(
            """SELECT * FROM foundation_sod_policy_versions
               WHERE policy_id = ? AND version = ?""",
            (policy_id, version),
        ).fetchone()
        if row is None:
            raise SoDPolicyNotFound(f"{policy_id}@{version}")
        return self._record(row)

    def get_latest(self, policy_id: str, *, group_id: str) -> SoDPolicyVersion:
        row = self.connection.execute(
            """SELECT * FROM foundation_sod_policy_versions
               WHERE policy_id = ? AND group_id = ?
               ORDER BY sequence DESC LIMIT 1""",
            (policy_id, group_id),
        ).fetchone()
        if row is None:
            raise SoDPolicyNotFound(f"{policy_id} for {group_id}")
        return self._record(row)

    def get_latest_approved(self, policy_id: str, *, group_id: str) -> SeparationOfDutiesPolicy:
        latest = self.get_latest(policy_id, group_id=group_id)
        if latest.status != SoDPolicyVersionStatus.APPROVED:
            raise SoDPolicyNotApproved(
                f"Latest SoD policy {policy_id}@{latest.policy.version} is {latest.status.value}"
            )
        return latest.policy

    def approve(
        self, policy_id: str, version: str, *,
        foundation_repository, owner_id: str,
        evidence_integrity_verifier,
    ) -> SoDPolicyVersion:
        if getattr(foundation_repository, "connection", None) is not self.connection:
            raise ValueError("SoD policy and Foundation approval repositories must share one SQLite connection")
        current = self.get(policy_id, version)
        if current.status != SoDPolicyVersionStatus.DRAFT:
            raise SoDPolicyConflict("Only a DRAFT SoD policy version can be approved")
        verifier = FoundationSeparationOfDutiesPolicyVerifier(
            foundation_repository, owner_id=owner_id,
            evidence_integrity_verifier=evidence_integrity_verifier,
        )
        if not verifier.verify(current.policy):
            raise FoundationSeparationOfDutiesError(
                "SoD policy does not have the exact current Foundation Owner approval"
            )
        approved_at = datetime.now(timezone.utc).isoformat()
        with foundation_repository.transaction():
            cursor = self.connection.execute(
                """UPDATE foundation_sod_policy_versions
                   SET status = 'approved', approved_at = ?
                   WHERE policy_id = ? AND version = ? AND status = 'draft'""",
                (approved_at, policy_id, version),
            )
            if cursor.rowcount != 1:
                raise SoDPolicyConflict("SoD policy version changed during approval")
            foundation_repository.append_audit(AuditEvent(
                event_id=f"audit:foundation-sod-policy:approve:{policy_id}:{version}",
                actor_id=owner_id, action="foundation.sod_policy.approve",
                resource_type="foundation_sod_policy", resource_id=f"{policy_id}@{version}",
                scope_key=f"group:{current.policy.group_id}", outcome="approved",
                reason=f"Foundation approval request {current.policy.approval_request_id}",
                occurred_at=approved_at,
            ))
        return self.get(policy_id, version)
