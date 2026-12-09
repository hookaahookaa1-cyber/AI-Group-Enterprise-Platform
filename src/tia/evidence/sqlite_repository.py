"""Local SQLite reference storage for TIA evidence and claim assessments."""

from __future__ import annotations

import json
import sqlite3

from group_foundation.models import Scope

from .models import (
    ClaimAssessment,
    EvidenceClassification,
    EvidenceItem,
    EvidencePolarity,
)


class TIAEvidenceRepositoryError(RuntimeError):
    pass


class EvidenceAlreadyExists(TIAEvidenceRepositoryError):
    pass


class EvidenceNotFound(TIAEvidenceRepositoryError):
    pass


class SQLiteTIAEvidenceRepository:
    """Stores source metadata and assessments; does not fetch or validate websites."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_source_evidence (
                evidence_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                subject_type TEXT NOT NULL,
                subject_id TEXT NOT NULL,
                claim_key TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_claim_assessments (
                assessment_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                subject_type TEXT NOT NULL,
                subject_id TEXT NOT NULL,
                claim_key TEXT NOT NULL,
                assessed_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )

    @staticmethod
    def _scope(data: dict) -> Scope:
        return Scope(
            data["group_id"],
            company_id=data.get("company_id"),
            business_id=data.get("business_id"),
        )

    @staticmethod
    def _evidence_dump(item: EvidenceItem) -> str:
        return json.dumps({
            "evidence_id": item.evidence_id,
            "scope": {
                "group_id": item.scope.group_id,
                "company_id": item.scope.company_id,
                "business_id": item.scope.business_id,
            },
            "subject_type": item.subject_type,
            "subject_id": item.subject_id,
            "claim_key": item.claim_key,
            "source_url": item.source_url,
            "source_name": item.source_name,
            "collected_at": item.collected_at,
            "observation": item.observation,
            "polarity": item.polarity.value,
            "source_published_at": item.source_published_at,
            "source_context": item.source_context,
        }, separators=(",", ":"), sort_keys=True)

    @classmethod
    def _evidence_load(cls, raw: str) -> EvidenceItem:
        data = json.loads(raw)
        scope = data["scope"]
        return EvidenceItem(
            evidence_id=data["evidence_id"],
            scope=cls._scope(scope),
            subject_type=data["subject_type"],
            subject_id=data["subject_id"],
            claim_key=data["claim_key"],
            source_url=data["source_url"],
            source_name=data["source_name"],
            collected_at=data["collected_at"],
            observation=data["observation"],
            polarity=EvidencePolarity(data["polarity"]),
            source_published_at=data.get("source_published_at"),
            source_context=data.get("source_context", ""),
        )

    @staticmethod
    def _assessment_dump(item: ClaimAssessment) -> str:
        return json.dumps({
            "assessment_id": item.assessment_id,
            "scope": {
                "group_id": item.scope.group_id,
                "company_id": item.scope.company_id,
                "business_id": item.scope.business_id,
            },
            "subject_type": item.subject_type,
            "subject_id": item.subject_id,
            "claim_key": item.claim_key,
            "classification": item.classification.value,
            "evidence_ids": list(item.evidence_ids),
            "rationale": item.rationale,
            "assessed_by": item.assessed_by,
            "assessed_at": item.assessed_at,
        }, separators=(",", ":"), sort_keys=True)

    @classmethod
    def _assessment_load(cls, raw: str) -> ClaimAssessment:
        data = json.loads(raw)
        return ClaimAssessment(
            assessment_id=data["assessment_id"],
            scope=cls._scope(data["scope"]),
            subject_type=data["subject_type"],
            subject_id=data["subject_id"],
            claim_key=data["claim_key"],
            classification=EvidenceClassification(data["classification"]),
            evidence_ids=tuple(data["evidence_ids"]),
            rationale=data["rationale"],
            assessed_by=data["assessed_by"],
            assessed_at=data["assessed_at"],
        )

    def add_evidence(self, item: EvidenceItem) -> EvidenceItem:
        if not isinstance(item, EvidenceItem):
            raise TypeError("item must be an EvidenceItem")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_source_evidence
                    (evidence_id, group_id, business_id, subject_type, subject_id, claim_key, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.evidence_id, item.scope.group_id, item.scope.business_id,
                    item.subject_type, item.subject_id, item.claim_key,
                    self._evidence_dump(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise EvidenceAlreadyExists(item.evidence_id) from exc
        return item

    def add_assessment(self, item: ClaimAssessment) -> ClaimAssessment:
        if not isinstance(item, ClaimAssessment):
            raise TypeError("item must be a ClaimAssessment")
        rows = self._connection.execute(
            """
            SELECT evidence_id FROM tia_source_evidence
             WHERE group_id = ? AND business_id = ?
               AND subject_type = ? AND subject_id = ? AND claim_key = ?
            """,
            (
                item.scope.group_id, item.scope.business_id,
                item.subject_type, item.subject_id, item.claim_key,
            ),
        ).fetchall()
        available = {row[0] for row in rows}
        if not set(item.evidence_ids).issubset(available):
            raise EvidenceNotFound("Assessment must reference evidence for the same business and claim")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_claim_assessments
                    (assessment_id, group_id, business_id, subject_type,
                     subject_id, claim_key, assessed_at, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.assessment_id, item.scope.group_id, item.scope.business_id,
                    item.subject_type, item.subject_id, item.claim_key,
                    item.assessed_at, self._assessment_dump(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise EvidenceAlreadyExists(item.assessment_id) from exc
        return item

    def get_evidence(self, evidence_id: str, *, business_id: str) -> EvidenceItem:
        row = self._connection.execute(
            """
            SELECT record_json FROM tia_source_evidence
             WHERE evidence_id = ? AND business_id = ?
            """,
            (evidence_id, business_id),
        ).fetchone()
        if row is None:
            raise EvidenceNotFound(evidence_id)
        return self._evidence_load(row[0])

    def list_for_subject(
        self, subject_id: str, *, business_id: str,
        subject_type: str = "counterparty", limit: int = 200,
    ) -> tuple[EvidenceItem, ...]:
        if not all(isinstance(value, str) and value.strip() for value in (subject_id, business_id, subject_type)):
            raise ValueError("Subject, Business and subject type are required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_source_evidence
             WHERE business_id = ? AND subject_type = ? AND subject_id = ?
             ORDER BY json_extract(record_json, '$.collected_at') DESC, evidence_id
             LIMIT ?
            """,
            (business_id, subject_type, subject_id, limit),
        ).fetchall()
        return tuple(self._evidence_load(row[0]) for row in rows)

    def list_assessments(
        self, *, business_id: str, subject_type: str, subject_id: str,
        claim_key: str, limit: int = 100,
    ) -> tuple[ClaimAssessment, ...]:
        if not all(isinstance(value, str) and value.strip() for value in (business_id, subject_type, subject_id, claim_key)):
            raise ValueError("Business, subject and claim identifiers are required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_claim_assessments
             WHERE business_id = ? AND subject_type = ? AND subject_id = ? AND claim_key = ?
             ORDER BY assessed_at DESC, assessment_id
             LIMIT ?
            """,
            (business_id, subject_type, subject_id, claim_key, limit),
        ).fetchall()
        return tuple(self._assessment_load(row[0]) for row in rows)
