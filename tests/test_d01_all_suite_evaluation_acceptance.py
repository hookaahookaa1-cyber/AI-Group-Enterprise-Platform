"""Package-level D01 evaluation acceptance across all four seeded suites.

The executor and evidence verifier are deterministic synthetic fixtures. This
proves suite wiring, case coverage, persistence and threshold evaluation; it
does not claim live model, tool, workforce or production execution.
"""
import hashlib
import sqlite3
import unittest

from group_operating_systems.catalog.seeds.operations import build_operations_catalog
from group_operating_systems.evaluation.runner import (
    DepartmentEvaluationRunner,
    EvaluationCaseExecution,
    EvaluationRunStatus,
    SQLiteEvaluationRunRepository,
)


class DeterministicD01FixtureExecutor:
    def __init__(self):
        self.executed = []

    def execute_case(self, *, suite, task, prompt, tools, case, runner_version):
        self.executed.append((suite.evaluation_suite_id, case.case_id))
        return EvaluationCaseExecution(
            checks={check: True for check in case.expected_checks},
            evidence_refs=(
                f"evidence://synthetic/d01/{suite.evaluation_suite_id}/{case.case_id}",
            ),
            output_digest=hashlib.sha256(
                f"{suite.evaluation_suite_id}:{case.case_id}:{runner_version}".encode()
            ).hexdigest(),
        )


class SyntheticEvaluationEvidenceVerifier:
    def __init__(self):
        self.verified = []

    def verify_evaluation_evidence(self, refs, *, suite_ref, case_id, output_digest):
        self.verified.append((suite_ref, case_id, output_digest))
        return bool(refs) and all(ref.startswith("evidence://synthetic/d01/") for ref in refs)


class EvaluationAudit:
    def __init__(self):
        self.events = []

    def record_evaluation_run(self, **event):
        self.events.append(event)


class D01AllSuiteEvaluationAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.catalog = build_operations_catalog()
        self.repository = SQLiteEvaluationRunRepository(self.connection)
        self.executor = DeterministicD01FixtureExecutor()
        self.evidence = SyntheticEvaluationEvidenceVerifier()
        self.audit = EvaluationAudit()
        self.counter = 0

        def run_id():
            self.counter += 1
            return f"D01-ACCEPTANCE-EVAL-{self.counter:02d}"

        self.runner = DepartmentEvaluationRunner(
            catalog=self.catalog,
            case_executor=self.executor,
            evidence_verifier=self.evidence,
            repository=self.repository,
            audit_sink=self.audit,
            run_id_factory=run_id,
            clock=lambda: "2026-11-28T12:00:00+00:00",
        )

    def tearDown(self):
        self.connection.close()

    def test_all_four_d01_suites_pass_and_persist_every_declared_case(self):
        suite_refs = tuple(
            (suite.evaluation_suite_id, suite.version)
            for suite in self.catalog.evaluations.values()
        )
        self.assertEqual(
            {suite_id for suite_id, _ in suite_refs},
            {"OPS-EVAL-001", "OPS-EVAL-002", "OPS-EVAL-003", "OPS-EVAL-004"},
        )

        results = tuple(
            self.runner.run_suite(
                suite_id, version,
                idempotency_key=f"idem:d01-all-suites:{suite_id}:{version}",
            )
            for suite_id, version in suite_refs
        )

        self.assertEqual(len(results), 4)
        self.assertTrue(all(result.status == EvaluationRunStatus.PASSED for result in results))
        self.assertTrue(all(result.total_cases == len(result.cases) for result in results))
        self.assertTrue(all(result.passed_cases == result.total_cases for result in results))
        self.assertTrue(all(all(result.threshold_results.values()) for result in results))
        self.assertTrue(all(case.evidence_refs and case.output_digest for result in results for case in result.cases))
        self.assertTrue(all(self.repository.get(result.run_id) == result for result in results))

        expected_case_count = sum(
            len(self.catalog.get_evaluation(suite_id, version).cases)
            for suite_id, version in suite_refs
        )
        self.assertEqual(len(self.executor.executed), expected_case_count)
        self.assertEqual(len(self.evidence.verified), expected_case_count)
        self.assertEqual(len({(suite, case) for suite, case in self.executor.executed}), expected_case_count)
        self.assertEqual(len(self.audit.events), 8)
        self.assertEqual(
            [event["action"] for event in self.audit.events],
            [action for _ in results for action in ("evaluation.started", "evaluation.completed")],
        )

        # Evaluation evidence never promotes Draft packages or grants execution.
        self.assertTrue(all(item.status.value == "draft" for item in self.catalog.services.values()))
        self.assertTrue(all(item.status.value == "draft" for item in self.catalog.tasks.values()))
        self.assertTrue(all(item.status.value == "draft" for item in self.catalog.prompts.values()))
        self.assertTrue(all(item.status.value == "draft" for item in self.catalog.tools.values()))
        self.assertTrue(all(item.status.value == "draft" for item in self.catalog.evaluations.values()))


if __name__ == "__main__":
    unittest.main()
