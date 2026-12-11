"""Business-scoped persistence for versioned operational assessments."""
from __future__ import annotations

import json
import sqlite3

from group_foundation.models import Scope
from tia.requests.models import OperationalModule

from .operational import (
    OperationalAnalysisResult, OperationalAnalysisStatus, OperationalInput,
)
from .operational_records import OperationalAssessmentRecord


class OperationalAssessmentAlreadyExists(RuntimeError):
    pass


class OperationalAssessmentNotFound(RuntimeError):
    pass


class SQLiteOperationalAssessmentRepository:
    """Caller-managed SQLite reference adapter; authorization stays at the app boundary."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_operational_assessments (
                assessment_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                assessed_at TEXT NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE (business_id, request_id, version)
            )
            """
        )

    @staticmethod
    def _dump(item: OperationalAssessmentRecord) -> str:
        return json.dumps({
            "assessment_id": item.assessment_id,
            "request_id": item.request_id,
            "scope": {
                "group_id": item.scope.group_id,
                "company_id": item.scope.company_id,
                "business_id": item.scope.business_id,
            },
            "version": item.version,
            "assessed_at": item.assessed_at,
            "inputs": [
                {
                    "key": value.key,
                    "value": value.value,
                    "source_reference": value.source_reference,
                    "observed_at": value.observed_at,
                }
                for value in item.inputs
            ],
            "results": [
                {
                    "module": value.module.value,
                    "status": value.status.value,
                    "required_inputs": list(value.required_inputs),
                    "supplied_inputs": list(value.supplied_inputs),
                    "missing_inputs": list(value.missing_inputs),
                    "qualified_review_required": value.qualified_review_required,
                    "limitations": list(value.limitations),
                }
                for value in item.results
            ],
            "module_fingerprints": [list(value) for value in item.module_fingerprints],
            "input_fingerprint": item.input_fingerprint,
        }, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _load(raw: str) -> OperationalAssessmentRecord:
        data = json.loads(raw)
        scope = data["scope"]
        return OperationalAssessmentRecord(
            assessment_id=data["assessment_id"],
            request_id=data["request_id"],
            scope=Scope(
                scope["group_id"], company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            version=data["version"],
            assessed_at=data["assessed_at"],
            inputs=tuple(OperationalInput(**value) for value in data["inputs"]),
            results=tuple(
                OperationalAnalysisResult(
                    module=OperationalModule(value["module"]),
                    status=OperationalAnalysisStatus(value["status"]),
                    required_inputs=tuple(value["required_inputs"]),
                    supplied_inputs=tuple(value["supplied_inputs"]),
                    missing_inputs=tuple(value["missing_inputs"]),
                    qualified_review_required=value["qualified_review_required"],
                    limitations=tuple(value["limitations"]),
                )
                for value in data["results"]
            ),
            module_fingerprints=tuple(tuple(value) for value in data["module_fingerprints"]),
            input_fingerprint=data["input_fingerprint"],
        )

    def add(self, item: OperationalAssessmentRecord) -> OperationalAssessmentRecord:
        if not isinstance(item, OperationalAssessmentRecord):
            raise TypeError("item must be an OperationalAssessmentRecord")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_operational_assessments
                    (assessment_id, group_id, business_id, request_id, version, assessed_at, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.assessment_id, item.scope.group_id, item.scope.business_id,
                    item.request_id, item.version, item.assessed_at, self._dump(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise OperationalAssessmentAlreadyExists(item.assessment_id) from exc
        return item

    def latest_for_request(
        self, request_id: str, *, business_id: str,
    ) -> OperationalAssessmentRecord | None:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        row = self._connection.execute(
            """
            SELECT record_json FROM tia_operational_assessments
             WHERE request_id = ? AND business_id = ?
             ORDER BY version DESC LIMIT 1
            """,
            (request_id, business_id),
        ).fetchone()
        return self._load(row[0]) if row else None

    def list_for_request(
        self, request_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[OperationalAssessmentRecord, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_operational_assessments
             WHERE request_id = ? AND business_id = ?
             ORDER BY version DESC LIMIT ?
            """,
            (request_id, business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)
