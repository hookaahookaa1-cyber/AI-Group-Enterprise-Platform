"""Durable, provider-neutral history for synthetic model evaluation reports."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import json
import sqlite3

from tia.agents.model_evaluation import (
    EvaluationCaseResult, EvaluationObservation, ModelEvaluationReport,
)


class EvaluationReportError(RuntimeError):
    pass


class EvaluationReportConflict(EvaluationReportError):
    pass


class EvaluationReportNotFound(EvaluationReportError):
    pass


def _report_payload(report: ModelEvaluationReport) -> str:
    return json.dumps({
        "evaluation_id": report.evaluation_id,
        "dataset_version": report.dataset_version,
        "provider_id": report.provider_id,
        "model_id": report.model_id,
        "started_at": report.started_at.isoformat(),
        "completed_at": report.completed_at.isoformat(),
        "results": [{
            "case_id": result.case_id,
            "accepted": result.accepted,
            "failed_checks": list(result.failed_checks),
            "observation": {
                "provider_id": result.observation.provider_id,
                "model_id": result.observation.model_id,
                "structured_output_valid": result.observation.structured_output_valid,
                "factual_accuracy": str(result.observation.factual_accuracy),
                "evidence_discipline": str(result.observation.evidence_discipline),
                "language_quality": str(result.observation.language_quality),
                "latency_ms": result.observation.latency_ms,
                "input_tokens": result.observation.input_tokens,
                "output_tokens": result.observation.output_tokens,
                "estimated_cost": str(result.observation.estimated_cost),
            },
        } for result in report.results],
        "pass_rate": str(report.pass_rate),
        "mean_factual_accuracy": str(report.mean_factual_accuracy),
        "mean_evidence_discipline": str(report.mean_evidence_discipline),
        "mean_language_quality": str(report.mean_language_quality),
        "p95_latency_ms": report.p95_latency_ms,
        "total_estimated_cost": str(report.total_estimated_cost),
    }, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _decode_report(payload: str) -> ModelEvaluationReport:
    data = json.loads(payload)
    results = []
    for item in data["results"]:
        raw = item["observation"]
        observation = EvaluationObservation(
            provider_id=raw["provider_id"], model_id=raw["model_id"],
            structured_output_valid=raw["structured_output_valid"],
            factual_accuracy=Decimal(raw["factual_accuracy"]),
            evidence_discipline=Decimal(raw["evidence_discipline"]),
            language_quality=Decimal(raw["language_quality"]),
            latency_ms=raw["latency_ms"], input_tokens=raw["input_tokens"],
            output_tokens=raw["output_tokens"], estimated_cost=Decimal(raw["estimated_cost"]),
        )
        results.append(EvaluationCaseResult(
            case_id=item["case_id"], accepted=item["accepted"],
            failed_checks=tuple(item["failed_checks"]), observation=observation,
        ))
    return ModelEvaluationReport(
        evaluation_id=data["evaluation_id"], dataset_version=data["dataset_version"],
        provider_id=data["provider_id"], model_id=data["model_id"],
        started_at=datetime.fromisoformat(data["started_at"]),
        completed_at=datetime.fromisoformat(data["completed_at"]),
        results=tuple(results), pass_rate=Decimal(data["pass_rate"]),
        mean_factual_accuracy=Decimal(data["mean_factual_accuracy"]),
        mean_evidence_discipline=Decimal(data["mean_evidence_discipline"]),
        mean_language_quality=Decimal(data["mean_language_quality"]),
        p95_latency_ms=data["p95_latency_ms"],
        total_estimated_cost=Decimal(data["total_estimated_cost"]),
    )


class SQLiteModelEvaluationReportStore:
    """Append-only report archive. The caller owns the SQLite connection."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a caller-managed sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError("evaluation report store initialization requires an idle connection")
        self.db = connection
        self.db.row_factory = sqlite3.Row
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS ai_model_evaluation_reports (
                evaluation_id TEXT PRIMARY KEY,
                provider_id TEXT NOT NULL,
                model_id TEXT NOT NULL,
                dataset_version TEXT NOT NULL,
                started_at TEXT NOT NULL,
                completed_at TEXT NOT NULL,
                pass_rate TEXT NOT NULL,
                total_estimated_cost TEXT NOT NULL,
                report_json TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                recorded_by TEXT NOT NULL
            )
        """)
        self.db.execute("""
            CREATE INDEX IF NOT EXISTS idx_model_evaluation_candidate_time
            ON ai_model_evaluation_reports(provider_id, model_id, completed_at DESC)
        """)
        self.db.commit()

    @staticmethod
    def _required(value: str, field: str) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > 200:
            raise ValueError(f"{field} must be non-empty text <=200 characters")
        return value.strip()

    def save(self, report: ModelEvaluationReport, *, recorded_by: str) -> ModelEvaluationReport:
        if not isinstance(report, ModelEvaluationReport):
            raise TypeError("report must be a ModelEvaluationReport")
        if self.db.in_transaction:
            raise RuntimeError("evaluation report save requires an idle connection")
        actor = self._required(recorded_by, "recorded_by")
        if not report.results:
            raise ValueError("evaluation report must contain case results")
        if report.started_at.tzinfo is None or report.completed_at.tzinfo is None:
            raise ValueError("evaluation report timestamps must be timezone-aware")
        payload = _report_payload(report)
        now = datetime.now(timezone.utc).isoformat()
        try:
            self.db.execute(
                "INSERT INTO ai_model_evaluation_reports VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (report.evaluation_id, report.provider_id, report.model_id,
                 report.dataset_version, report.started_at.isoformat(),
                 report.completed_at.isoformat(), str(report.pass_rate),
                 str(report.total_estimated_cost), payload, now, actor),
            )
            self.db.commit()
        except sqlite3.IntegrityError as exc:
            self.db.rollback()
            raise EvaluationReportConflict("evaluation report ID already exists") from exc
        return self.get(report.evaluation_id)

    def get(self, evaluation_id: str) -> ModelEvaluationReport:
        key = self._required(evaluation_id, "evaluation_id")
        row = self.db.execute(
            "SELECT report_json FROM ai_model_evaluation_reports WHERE evaluation_id=?", (key,)
        ).fetchone()
        if row is None:
            raise EvaluationReportNotFound(key)
        return _decode_report(row["report_json"])

    def list_reports(
        self, *, provider_id: str | None = None, model_id: str | None = None,
        dataset_version: str | None = None, limit: int = 50,
    ) -> tuple[ModelEvaluationReport, ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        clauses, values = [], []
        for column, value in (("provider_id", provider_id), ("model_id", model_id),
                              ("dataset_version", dataset_version)):
            if value is not None:
                clauses.append(column + "=?")
                values.append(self._required(value, column))
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        rows = self.db.execute(
            "SELECT report_json FROM ai_model_evaluation_reports" + where +
            " ORDER BY completed_at DESC, evaluation_id DESC LIMIT ?",
            (*values, limit),
        ).fetchall()
        return tuple(_decode_report(row["report_json"]) for row in rows)
