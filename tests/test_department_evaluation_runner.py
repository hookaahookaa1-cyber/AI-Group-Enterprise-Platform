import hashlib
import sqlite3
import unittest

from group_operating_systems.catalog.seeds.operations import build_operations_catalog
from group_operating_systems.evaluation.runner import (
    DepartmentEvaluationRunner,
    EvaluationCaseExecution,
    EvaluationIdempotencyConflict,
    EvaluationRunStatus,
    SQLiteEvaluationRunRepository,
)


class CaseExecutor:
    def __init__(self, *, false_checks=(), missing_checks=(), no_evidence=False, invalid_digest=False, error_cases=()):
        self.false_checks = set(false_checks)
        self.missing_checks = set(missing_checks)
        self.no_evidence = no_evidence
        self.invalid_digest = invalid_digest
        self.error_cases = set(error_cases)
        self.calls = []

    def execute_case(self, *, suite, task, prompt, tools, case, runner_version):
        self.calls.append((suite.evaluation_suite_id, case.case_id, task.task_type, prompt.prompt_package_id, len(tools)))
        if case.case_id in self.error_cases:
            raise RuntimeError("sandbox fixture failed")
        checks = {
            item: item not in self.false_checks
            for item in case.expected_checks
            if item not in self.missing_checks
        }
        evidence = () if self.no_evidence else (f"evidence://evaluation/{suite.evaluation_suite_id}/{case.case_id}",)
        digest = "not-a-digest" if self.invalid_digest else hashlib.sha256(
            f"{suite.evaluation_suite_id}:{case.case_id}".encode()
        ).hexdigest()
        return EvaluationCaseExecution(
            checks=checks,
            evidence_refs=evidence,
            output_digest=digest,
        )


class EvidenceVerifier:
    def __init__(self, valid=True):
        self.valid = valid
        self.calls = []

    def verify_evaluation_evidence(self, refs, *, suite_ref, case_id, output_digest):
        self.calls.append((refs, suite_ref, case_id, output_digest))
        return self.valid


class Audit:
    def __init__(self):
        self.events = []

    def record_evaluation_run(self, **event):
        self.events.append(event)


class DepartmentEvaluationRunnerTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteEvaluationRunRepository(self.connection)
        self.executor = CaseExecutor()
        self.evidence = EvidenceVerifier()
        self.audit = Audit()
        self.catalog = build_operations_catalog()
        self.counter = 0

        def run_id():
            self.counter += 1
            return f"EVAL-RUN-{self.counter:03d}"

        self.runner = DepartmentEvaluationRunner(
            catalog=self.catalog,
            case_executor=self.executor,
            evidence_verifier=self.evidence,
            repository=self.repository,
            audit_sink=self.audit,
            run_id_factory=run_id,
            clock=lambda: "2026-11-28T10:00:00+00:00",
        )

    def tearDown(self):
        self.connection.close()

    def test_runs_all_draft_suite_cases_and_persists_passing_evidence(self):
        result = self.runner.run_suite("OPS-EVAL-001", "1.0.0", idempotency_key="idem:eval-001")
        self.assertEqual(result.status, EvaluationRunStatus.PASSED)
        self.assertEqual(result.total_cases, 10)
        self.assertEqual(result.passed_cases, 10)
        self.assertTrue(all(result.threshold_results.values()))
        self.assertTrue(all(case.evidence_refs for case in result.cases))
        self.assertEqual(self.repository.get(result.run_id), result)
        self.assertEqual(self.catalog.get_task("OPS-TASK-001", "1.0.0").status.value, "draft")
        self.assertEqual(self.audit.events[-1]["action"], "evaluation.completed")

    def test_evaluation_is_idempotent_and_does_not_execute_fixtures_twice(self):
        first = self.runner.run_suite("OPS-EVAL-001", "1.0.0", idempotency_key="idem:eval-replay")
        calls = len(self.executor.calls)
        second = self.runner.run_suite("OPS-EVAL-001", "1.0.0", idempotency_key="idem:eval-replay")
        self.assertEqual(first, second)
        self.assertEqual(len(self.executor.calls), calls)
        self.assertEqual(self.audit.events[-1]["action"], "evaluation.replay")

    def test_idempotency_key_cannot_be_reused_for_another_suite(self):
        self.runner.run_suite("OPS-EVAL-001", "1.0.0", idempotency_key="idem:eval-shared")
        with self.assertRaises(EvaluationIdempotencyConflict):
            self.runner.run_suite("OPS-EVAL-002", "1.0.0", idempotency_key="idem:eval-shared")

    def test_missing_expected_check_fails_case_and_release_threshold(self):
        self.executor.missing_checks = {"schema_valid"}
        result = self.runner.run_suite("OPS-EVAL-001", "1.0.0", idempotency_key="idem:eval-missing")
        self.assertEqual(result.status, EvaluationRunStatus.FAILED)
        self.assertEqual(result.cases[0].passed, False)
        self.assertFalse(result.threshold_results["schema_validity"])

    def test_false_check_and_unverified_evidence_fail_closed(self):
        self.executor.false_checks = {"scope_mismatch_denied"}
        result = self.runner.run_suite("OPS-EVAL-001", "1.0.0", idempotency_key="idem:eval-false")
        self.assertEqual(result.status, EvaluationRunStatus.FAILED)
        self.assertFalse(result.threshold_results["scope_isolation"])

    def test_missing_or_invalid_evidence_and_digest_fail_case(self):
        self.executor.no_evidence = True
        result = self.runner.run_suite("OPS-EVAL-001", "1.0.0", idempotency_key="idem:eval-no-evidence")
        self.assertEqual(result.status, EvaluationRunStatus.FAILED)
        self.assertTrue(any("no evidence" in item for item in result.cases[0].failure_reasons))

    def test_case_executor_exception_is_recorded_without_aborting_suite(self):
        self.executor.error_cases = {"normal"}
        result = self.runner.run_suite("OPS-EVAL-001", "1.0.0", idempotency_key="idem:eval-error")
        self.assertEqual(result.status, EvaluationRunStatus.FAILED)
        self.assertEqual(result.total_cases, 10)
        self.assertFalse(result.cases[0].passed)
        self.assertIn("case execution failed: RuntimeError", result.cases[0].failure_reasons)

    def test_unverified_evidence_is_rejected_even_with_all_checks_true(self):
        self.evidence.valid = False
        result = self.runner.run_suite("OPS-EVAL-001", "1.0.0", idempotency_key="idem:eval-evidence-denied")
        self.assertEqual(result.status, EvaluationRunStatus.FAILED)
        self.assertTrue(any("unverified" in item for item in result.cases[0].failure_reasons))

    def test_invalid_threshold_format_is_rejected(self):
        suite = self.catalog.get_evaluation("OPS-EVAL-001", "1.0.0")
        from dataclasses import replace
        from group_operating_systems.catalog.catalog import DepartmentCapabilityCatalog
        broken_suite = replace(suite, release_thresholds={"schema_validity": "1.0"})
        catalog = DepartmentCapabilityCatalog(
            services=tuple(self.catalog.services.values()),
            tasks=tuple(self.catalog.tasks.values()),
            prompts=tuple(self.catalog.prompts.values()),
            tools=tuple(self.catalog.tools.values()),
            evaluations=tuple(
                broken_suite if item.evaluation_suite_id == suite.evaluation_suite_id else item
                for item in self.catalog.evaluations.values()
            ),
        )
        runner = DepartmentEvaluationRunner(
            catalog=catalog, case_executor=self.executor,
            evidence_verifier=self.evidence, repository=self.repository,
            audit_sink=self.audit, run_id_factory=lambda: "EVAL-BAD-THRESHOLD",
            clock=lambda: "2026-11-28T10:00:00+00:00",
        )
        with self.assertRaisesRegex(Exception, "percentage strings"):
            runner.run_suite("OPS-EVAL-001", "1.0.0", idempotency_key="idem:bad-threshold")


if __name__ == "__main__":
    unittest.main()
