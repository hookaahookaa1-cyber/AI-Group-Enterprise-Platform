import hashlib
import sqlite3
import unittest

from group_operating_systems.catalog.models import CatalogStatus
from group_operating_systems.catalog.seeds.research import (
    D03_RESEARCH_CATALOG,
    build_d03_research_catalog,
)
from group_operating_systems.evaluation.runner import (
    DepartmentEvaluationRunner,
    EvaluationCaseExecution,
    EvaluationRunStatus,
    SQLiteEvaluationRunRepository,
)


class SyntheticResearchCaseExecutor:
    def __init__(self):
        self.calls = []

    def execute_case(self, *, suite, task, prompt, tools, case, runner_version):
        self.calls.append((suite.evaluation_suite_id, case.case_id))
        digest = hashlib.sha256(
            f"{suite.evaluation_suite_id}:{case.case_id}:{runner_version}".encode()
        ).hexdigest()
        return EvaluationCaseExecution(
            checks={name: True for name in case.expected_checks},
            evidence_refs=(f"evidence://synthetic/{suite.evaluation_suite_id}/{case.case_id}",),
            output_digest=digest,
        )


class SyntheticEvidenceVerifier:
    def verify_evaluation_evidence(self, refs, *, suite_ref, case_id, output_digest):
        return (
            len(refs) == 1
            and refs[0] == f"evidence://synthetic/{suite_ref.split('@')[0]}/{case_id}"
            and len(output_digest) == 64
        )


class Audit:
    def __init__(self):
        self.events = []

    def record_evaluation_run(self, **event):
        self.events.append(event)


class D03ResearchPromptCatalogTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteEvaluationRunRepository(self.connection)
        self.executor = SyntheticResearchCaseExecutor()
        self.audit = Audit()
        self.counter = 0

        def run_id():
            self.counter += 1
            return f"D03-EVAL-RUN-{self.counter:03d}"

        self.runner = DepartmentEvaluationRunner(
            catalog=build_d03_research_catalog(),
            case_executor=self.executor,
            evidence_verifier=SyntheticEvidenceVerifier(),
            repository=self.repository,
            audit_sink=self.audit,
            run_id_factory=run_id,
            clock=lambda: "2026-12-20T12:00:00+00:00",
            runner_version="d03-synthetic-fixture-runner-1.0.0",
        )

    def tearDown(self):
        self.connection.close()

    def test_catalog_contains_six_task_specific_prompt_and_suite_bindings(self):
        catalog = D03_RESEARCH_CATALOG
        self.assertEqual(len(catalog.tasks), 6)
        self.assertEqual(len(catalog.prompts), 6)
        self.assertEqual(len(catalog.evaluations), 6)
        self.assertEqual(len(catalog.tools), 0)
        for task in catalog.tasks.values():
            prompt = catalog.get_prompt(task.prompt_package_id, task.prompt_package_version)
            suite = catalog.get_evaluation(task.evaluation_suite_id, task.evaluation_suite_version)
            self.assertEqual(prompt.task_definition_id, task.task_definition_id)
            self.assertEqual(suite.task_definition_id, task.task_definition_id)
            self.assertEqual(prompt.role_id, task.allowed_role_ids[0])
            self.assertEqual(prompt.tool_allowlist, ())
            self.assertEqual(prompt.permission_refs, ())
            self.assertEqual(task.status, CatalogStatus.DRAFT)
            self.assertEqual(prompt.status, CatalogStatus.DRAFT)
            self.assertEqual(suite.status, CatalogStatus.DRAFT)
            self.assertEqual(len(suite.cases), 6)

    def test_all_six_suites_pass_deterministic_synthetic_cases_without_activation(self):
        catalog = self.runner.catalog
        results = []
        for suite in catalog.evaluations.values():
            result = self.runner.run_suite(
                suite.evaluation_suite_id,
                suite.version,
                idempotency_key=f"synthetic:{suite.evaluation_suite_id}:{suite.version}",
            )
            results.append(result)
        self.assertEqual(len(results), 6)
        self.assertTrue(all(item.status == EvaluationRunStatus.PASSED for item in results))
        self.assertEqual(sum(item.total_cases for item in results), 36)
        self.assertEqual(sum(item.passed_cases for item in results), 36)
        self.assertEqual(len(self.executor.calls), 36)
        self.assertEqual(len(self.audit.events), 12)
        self.assertTrue(all(item.status == CatalogStatus.DRAFT for item in catalog.tasks.values()))

    def test_rebuilding_catalog_is_deterministic(self):
        first = build_d03_research_catalog()
        second = build_d03_research_catalog()
        self.assertEqual(
            tuple((item.task_definition_id, item.prompt_package_id, item.evaluation_suite_id)
                  for item in first.tasks.values()),
            tuple((item.task_definition_id, item.prompt_package_id, item.evaluation_suite_id)
                  for item in second.tasks.values()),
        )


if __name__ == "__main__":
    unittest.main()
