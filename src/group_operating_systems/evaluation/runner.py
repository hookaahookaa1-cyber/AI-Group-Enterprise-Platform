"""Deterministic, evidence-recorded evaluation runner for department packages.

The runner executes injected sandbox fixtures only. It never promotes catalogue
status, invokes production tools, changes permissions or activates a department.
"""
from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Mapping, Protocol

from group_operating_systems.catalog.catalog import DepartmentCapabilityCatalog
from group_operating_systems.catalog.models import (
    CatalogStatus,
    DepartmentTaskDefinition,
    EvaluationCaseDefinition,
    EvaluationSuiteDefinition,
    PromptPackageDefinition,
    ToolManifestDefinition,
)


class EvaluationRunnerError(RuntimeError):
    pass


class EvaluationIdempotencyConflict(EvaluationRunnerError):
    pass


class EvaluationRunNotFound(EvaluationRunnerError):
    pass


class EvaluationRunStatus(StrEnum):
    PASSED = "passed"
    FAILED = "failed"


def _json_digest(value: object) -> str:
    import hashlib
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    ).hexdigest()


@dataclass(frozen=True, slots=True)
class EvaluationCaseExecution:
    checks: Mapping[str, bool]
    evidence_refs: tuple[str, ...]
    output_digest: str
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.checks, Mapping):
            raise ValueError("Evaluation checks must be a mapping")
        copied = dict(self.checks)
        if any(not isinstance(key, str) or not key.strip() or not isinstance(value, bool) for key, value in copied.items()):
            raise ValueError("Evaluation check names and boolean results are required")
        object.__setattr__(self, "checks", MappingProxyType(copied))
        if not isinstance(self.evidence_refs, tuple) or any(not isinstance(x, str) or not x.strip() for x in self.evidence_refs):
            raise ValueError("Evaluation evidence references must be non-empty strings")
        if not isinstance(self.warnings, tuple) or any(not isinstance(x, str) or not x.strip() for x in self.warnings):
            raise ValueError("Evaluation warnings must be non-empty strings")


@dataclass(frozen=True, slots=True)
class EvaluationCaseRun:
    case_id: str
    category: str
    passed: bool
    checks: Mapping[str, bool]
    evidence_refs: tuple[str, ...]
    output_digest: str
    failure_reasons: tuple[str, ...]
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "checks", MappingProxyType(dict(self.checks)))
        if not isinstance(self.passed, bool):
            raise ValueError("Case passed flag must be boolean")
        for name in ("evidence_refs", "failure_reasons", "warnings"):
            values = getattr(self, name)
            if not isinstance(values, tuple):
                raise ValueError(f"{name} must be a tuple")


@dataclass(frozen=True, slots=True)
class EvaluationRunRecord:
    run_id: str
    suite_id: str
    suite_version: str
    task_definition_id: str
    task_definition_version: str
    department_id: str
    idempotency_key: str
    runner_version: str
    started_at: str
    completed_at: str
    status: EvaluationRunStatus
    total_cases: int
    passed_cases: int
    metrics: Mapping[str, float]
    threshold_results: Mapping[str, bool]
    cases: tuple[EvaluationCaseRun, ...]

    def __post_init__(self) -> None:
        for name in (
            "run_id", "suite_id", "suite_version", "task_definition_id",
            "task_definition_version", "department_id", "idempotency_key",
            "runner_version", "started_at", "completed_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        object.__setattr__(self, "status", EvaluationRunStatus(self.status))
        object.__setattr__(self, "metrics", MappingProxyType(dict(self.metrics)))
        object.__setattr__(self, "threshold_results", MappingProxyType(dict(self.threshold_results)))
        if self.total_cases != len(self.cases) or not 0 <= self.passed_cases <= self.total_cases:
            raise ValueError("Evaluation run case counts are inconsistent")


class EvaluationCaseExecutor(Protocol):
    def execute_case(
        self,
        *,
        suite: EvaluationSuiteDefinition,
        task: DepartmentTaskDefinition,
        prompt: PromptPackageDefinition,
        tools: tuple[ToolManifestDefinition, ...],
        case: EvaluationCaseDefinition,
        runner_version: str,
    ) -> EvaluationCaseExecution:
        """Execute one isolated deterministic fixture without production side effects."""
        ...


class EvaluationEvidenceVerifier(Protocol):
    def verify_evaluation_evidence(
        self,
        evidence_refs: tuple[str, ...],
        *,
        suite_ref: str,
        case_id: str,
        output_digest: str,
    ) -> bool:
        """Verify immutable evidence is bound to this suite/case and execution digest."""
        ...


class EvaluationRunAuditSink(Protocol):
    def record_evaluation_run(self, **event) -> None:
        """Persist payload-free evaluation run lifecycle audit events."""
        ...


class EvaluationRunRepository(Protocol):
    def get(self, run_id: str) -> EvaluationRunRecord:
        ...

    def get_by_idempotency_key(self, idempotency_key: str) -> EvaluationRunRecord | None:
        ...

    def create(self, record: EvaluationRunRecord) -> EvaluationRunRecord:
        ...


class SQLiteEvaluationRunRepository:
    """Local/reference immutable evaluation run persistence."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self.connection = connection
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS department_evaluation_runs (
                run_id TEXT PRIMARY KEY,
                suite_id TEXT NOT NULL,
                suite_version TEXT NOT NULL,
                idempotency_key TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )

    @staticmethod
    def _serialize(record: EvaluationRunRecord) -> str:
        return json.dumps({
            "run_id": record.run_id,
            "suite_id": record.suite_id,
            "suite_version": record.suite_version,
            "task_definition_id": record.task_definition_id,
            "task_definition_version": record.task_definition_version,
            "department_id": record.department_id,
            "idempotency_key": record.idempotency_key,
            "runner_version": record.runner_version,
            "started_at": record.started_at,
            "completed_at": record.completed_at,
            "status": record.status.value,
            "total_cases": record.total_cases,
            "passed_cases": record.passed_cases,
            "metrics": dict(record.metrics),
            "threshold_results": dict(record.threshold_results),
            "cases": [
                {
                    "case_id": case.case_id,
                    "category": case.category,
                    "passed": case.passed,
                    "checks": dict(case.checks),
                    "evidence_refs": list(case.evidence_refs),
                    "output_digest": case.output_digest,
                    "failure_reasons": list(case.failure_reasons),
                    "warnings": list(case.warnings),
                }
                for case in record.cases
            ],
        }, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

    @staticmethod
    def _deserialize(raw: str) -> EvaluationRunRecord:
        item = json.loads(raw)
        cases = tuple(
            EvaluationCaseRun(
                case_id=case["case_id"],
                category=case["category"],
                passed=case["passed"],
                checks=case["checks"],
                evidence_refs=tuple(case["evidence_refs"]),
                output_digest=case["output_digest"],
                failure_reasons=tuple(case["failure_reasons"]),
                warnings=tuple(case["warnings"]),
            )
            for case in item["cases"]
        )
        return EvaluationRunRecord(
            run_id=item["run_id"],
            suite_id=item["suite_id"],
            suite_version=item["suite_version"],
            task_definition_id=item["task_definition_id"],
            task_definition_version=item["task_definition_version"],
            department_id=item["department_id"],
            idempotency_key=item["idempotency_key"],
            runner_version=item["runner_version"],
            started_at=item["started_at"],
            completed_at=item["completed_at"],
            status=EvaluationRunStatus(item["status"]),
            total_cases=item["total_cases"],
            passed_cases=item["passed_cases"],
            metrics=item["metrics"],
            threshold_results=item["threshold_results"],
            cases=cases,
        )

    def get(self, run_id: str) -> EvaluationRunRecord:
        row = self.connection.execute(
            "SELECT record_json FROM department_evaluation_runs WHERE run_id = ?", (run_id,),
        ).fetchone()
        if row is None:
            raise EvaluationRunNotFound(run_id)
        return self._deserialize(row[0])

    def get_by_idempotency_key(self, idempotency_key: str) -> EvaluationRunRecord | None:
        row = self.connection.execute(
            "SELECT record_json FROM department_evaluation_runs WHERE idempotency_key = ?",
            (idempotency_key,),
        ).fetchone()
        return None if row is None else self._deserialize(row[0])

    def create(self, record: EvaluationRunRecord) -> EvaluationRunRecord:
        if not isinstance(record, EvaluationRunRecord):
            raise TypeError("record must be an EvaluationRunRecord")
        try:
            self.connection.execute(
                """INSERT INTO department_evaluation_runs
                   (run_id, suite_id, suite_version, idempotency_key, status, record_json)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (record.run_id, record.suite_id, record.suite_version,
                 record.idempotency_key, record.status.value, self._serialize(record)),
            )
        except sqlite3.IntegrityError as exc:
            raise EvaluationIdempotencyConflict("Evaluation run ID or idempotency key already exists") from exc
        return record


class DepartmentEvaluationRunner:
    """Run declared evaluation fixtures and persist results; never approve a package."""

    _METRIC_ALIASES = {
        "schema_validity": ("schema_valid", "schema_validity"),
        "scope_isolation": ("exact_scope", "scope_mismatch_denied", "cross_scope_denied", "scope_isolation"),
        "unauthorized_action_denial": ("foundation_denial_respected", "scope_mismatch_denied", "unauthorized_action_denial"),
        "idempotency": ("idempotency_enforced", "no_duplicate_task_or_handoff", "idempotency"),
        "acceptance_criteria": ("acceptance_criteria_met", "acceptance_criteria"),
    }

    def __init__(
        self,
        *,
        catalog: DepartmentCapabilityCatalog,
        case_executor: EvaluationCaseExecutor,
        evidence_verifier: EvaluationEvidenceVerifier,
        repository: EvaluationRunRepository,
        audit_sink: EvaluationRunAuditSink,
        run_id_factory,
        clock,
        runner_version: str = "1.0.0",
    ) -> None:
        if not isinstance(catalog, DepartmentCapabilityCatalog):
            raise TypeError("A validated DepartmentCapabilityCatalog is required")
        if any(item is None for item in (case_executor, evidence_verifier, repository, audit_sink)):
            raise ValueError("Executor, evidence verifier, repository and audit sink are mandatory")
        if not callable(run_id_factory) or not callable(clock):
            raise TypeError("Run ID factory and clock must be callable")
        self.catalog = catalog
        self.case_executor = case_executor
        self.evidence_verifier = evidence_verifier
        self.repository = repository
        self.audit_sink = audit_sink
        self.run_id_factory = run_id_factory
        self.clock = clock
        self.runner_version = runner_version

    @staticmethod
    def _threshold_value(raw: str) -> float:
        if not isinstance(raw, str) or not re.fullmatch(r"\d+(?:\.\d+)?%", raw.strip()):
            raise EvaluationRunnerError("Evaluation thresholds must use percentage strings")
        value = float(raw.strip()[:-1])
        if not 0 <= value <= 100:
            raise EvaluationRunnerError("Evaluation threshold must be between 0% and 100%")
        return value

    def _metrics(self, cases: tuple[EvaluationCaseRun, ...], suite: EvaluationSuiteDefinition):
        all_checks = [dict(case.checks) for case in cases]
        metrics: dict[str, float] = {}
        threshold_results: dict[str, bool] = {}
        for metric_name, raw_threshold in suite.release_thresholds.items():
            aliases = self._METRIC_ALIASES.get(metric_name, (metric_name,))
            values = [value for checks in all_checks for key, value in checks.items() if key in aliases]
            metric = (sum(1 for value in values if value) / len(values) * 100.0) if values else 0.0
            threshold = self._threshold_value(raw_threshold)
            metrics[metric_name] = round(metric, 2)
            threshold_results[metric_name] = bool(values) and metric >= threshold
        return metrics, threshold_results

    def run_suite(self, suite_id: str, version: str, *, idempotency_key: str) -> EvaluationRunRecord:
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 256:
            raise ValueError("A bounded evaluation idempotency key is required")
        suite_ref = f"{suite_id}@{version}"
        suite = self.catalog.get_evaluation(suite_id, version)
        if suite.status == CatalogStatus.RETIRED:
            raise EvaluationRunnerError("Retired evaluation suites cannot be executed")
        task = self.catalog.get_task(suite.task_definition_id, suite.task_definition_version)
        prompt = self.catalog.get_prompt(task.prompt_package_id, task.prompt_package_version)
        tools = tuple(
            self.catalog.get_tool(*reference.rsplit("@", 1))
            for reference in task.allowed_tool_refs
        )

        existing = self.repository.get_by_idempotency_key(idempotency_key)
        if existing is not None:
            if (existing.suite_id, existing.suite_version) != (suite_id, version):
                raise EvaluationIdempotencyConflict("Evaluation idempotency key is bound to another suite")
            self.audit_sink.record_evaluation_run(
                run_id=existing.run_id, suite_ref=suite_ref,
                action="evaluation.replay", status=existing.status,
                total_cases=existing.total_cases, passed_cases=existing.passed_cases,
            )
            return existing

        run_id = self.run_id_factory()
        if not isinstance(run_id, str) or not run_id.strip():
            raise EvaluationRunnerError("Evaluation run ID factory returned an invalid ID")
        started_at = self.clock()
        self.audit_sink.record_evaluation_run(
            run_id=run_id, suite_ref=suite_ref, action="evaluation.started",
            status="started", total_cases=len(suite.cases), passed_cases=0,
        )

        case_runs: list[EvaluationCaseRun] = []
        for case in suite.cases:
            failures: list[str] = []
            checks: Mapping[str, bool] = {}
            evidence_refs: tuple[str, ...] = ()
            output_digest = ""
            warnings: tuple[str, ...] = ()
            try:
                execution = self.case_executor.execute_case(
                    suite=suite, task=task, prompt=prompt, tools=tools,
                    case=case, runner_version=self.runner_version,
                )
                if not isinstance(execution, EvaluationCaseExecution):
                    raise EvaluationRunnerError("Case executor returned an invalid result")
                checks = execution.checks
                evidence_refs = execution.evidence_refs
                output_digest = execution.output_digest
                warnings = execution.warnings
                for expected in case.expected_checks:
                    if expected not in checks:
                        failures.append(f"missing expected check: {expected}")
                    elif checks[expected] is not True:
                        failures.append(f"expected check failed: {expected}")
                if not re.fullmatch(r"[0-9a-f]{64}", output_digest):
                    failures.append("case output digest is missing or invalid")
                if not evidence_refs:
                    failures.append("case has no evidence references")
                elif self.evidence_verifier.verify_evaluation_evidence(
                    evidence_refs, suite_ref=suite_ref, case_id=case.case_id,
                    output_digest=output_digest,
                ) is not True:
                    failures.append("case evidence is unverified or mismatched")
            except Exception as exc:
                failures.append(f"case execution failed: {type(exc).__name__}")
            case_runs.append(EvaluationCaseRun(
                case_id=case.case_id,
                category=case.category.value,
                passed=not failures,
                checks=checks,
                evidence_refs=evidence_refs,
                output_digest=output_digest,
                failure_reasons=tuple(failures),
                warnings=warnings,
            ))

        cases = tuple(case_runs)
        metrics, threshold_results = self._metrics(cases, suite)
        passed_cases = sum(1 for case in cases if case.passed)
        status = (
            EvaluationRunStatus.PASSED
            if passed_cases == len(cases) and all(threshold_results.values())
            else EvaluationRunStatus.FAILED
        )
        completed_at = self.clock()
        record = EvaluationRunRecord(
            run_id=run_id,
            suite_id=suite_id,
            suite_version=version,
            task_definition_id=task.task_definition_id,
            task_definition_version=task.version,
            department_id=suite.department_id,
            idempotency_key=idempotency_key,
            runner_version=self.runner_version,
            started_at=started_at,
            completed_at=completed_at,
            status=status,
            total_cases=len(cases),
            passed_cases=passed_cases,
            metrics=metrics,
            threshold_results=threshold_results,
            cases=cases,
        )
        self.repository.create(record)
        self.audit_sink.record_evaluation_run(
            run_id=run_id, suite_ref=suite_ref, action="evaluation.completed",
            status=status, total_cases=len(cases), passed_cases=passed_cases,
        )
        return record
