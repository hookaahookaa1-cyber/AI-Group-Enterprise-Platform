
## 6. Constructor and focused-test references — test-only compositions found

A second indexed search for the concrete service/runner/verifier class names returned the source modules and these focused test modules:

- `tests/test_operations_query_service.py`
- `tests/test_department_evaluation_runner.py`
- `tests/test_human_talent_registry.py`
- `tests/test_agent_capability_registry.py`

The inspected Operations test creates `sqlite3.connect(":memory:")`, injects an in-memory `Audit` object whose method only appends to a Python list, and supplies `transaction_context=lambda: self.connection`. This verifies the service behavior against a shared local test connection; it does not show a production audit sink or prove that a separately configured sink participates in that transaction.

The inspected Evaluation test similarly uses an in-memory SQLite repository and an in-memory list-backed `Audit` fake. It verifies the normal completed lifecycle and idempotent replay path, but the inspected test setup does not establish append-failure, lost-acknowledgement, durable sink, or production composition behavior.

The HR and Agent registry test modules define list-backed `MatchAudit` fakes and instantiate the respective verifier in tests. Earlier focused composition inspection also identified task-lifecycle integration tests that use a shared SQLite connection for repositories but separate fake matching and task audit sinks. That is not evidence of one atomic authoritative audit stream. The bounded class-name search returned no production factory/composition call site for these verifiers.

**Interpretation:** the current evidence is stronger than “no test exists”: focused tests do exercise these services with deterministic in-memory audit doubles. It remains weaker than production composition, durable audit persistence, or fault/acknowledgement acceptance. No tests were executed as part of this documentation update; these are source inspections only.



## 7. Corrected transaction finding — task lifecycle owns the reservation boundary

Source: `src/group_operating_systems/tasks/lifecycle_application.py`.

- The lifecycle constructor requires a transaction-context factory and rejects a workforce assignee verifier whose exposed connection differs from the task repository connection.
- Assignment resolution (including human capacity or agent slot reservation), task state persistence, and task-transition audit append occur inside `with self.transaction_context():`.
- `CompositeWorkforceAssigneeVerifier` independently requires the human and agent profile repositories to expose the same connection.
- `tests/test_human_talent_registry.py::test_human_talent_resolver_is_transactionally_integrated_with_task_assignment` composes the real human verifier and task lifecycle on one in-memory SQLite connection, then verifies reservation after assignment and release after completion.
- `tests/test_agent_capability_registry.py::test_agent_capability_resolver_integrates_with_task_lifecycle_transaction` does the analogous operation for the real agent verifier and verifies slot reservation/release.
- These are meaningful transaction-integration tests, not production deployment evidence. Their matching audit objects are list-backed fakes and their task-transition audit objects are no-op fakes; neither is enlisted in the SQLite transaction.
- The tests do not inject matching-audit or task-transition-audit failure. They therefore do not establish rollback behavior under audit append failure or reconcile a sink that appends and then raises.

**Corrected disposition:** for the tested caller compositions, local capacity/slot reservation and task state are enclosed by the same SQLite transaction. The open D02 question is whether the audit sink shares that transaction or has an accepted durable typed-acknowledgement protocol, and what happens under append rejection or ambiguous acknowledgement. Do not characterize the local reservation as proven to leak past a task transaction rollback.


## 8. Focused failure-probe census for the four services

A bounded search of the named focused test modules found list-backed audit doubles for:
- `OperationsReadAuditSink.record_operations_read` in `tests/test_operations_query_service.py`;
- `EvaluationRunAuditSink.record_evaluation_run` in `tests/test_department_evaluation_runner.py`;
- `TalentMatchAuditSink.record_talent_match` in `tests/test_human_talent_registry.py`;
- `AgentCapabilityMatchAuditSink.record_agent_capability_match` in `tests/test_agent_capability_registry.py`.

The inspected fake implementations append events to an in-memory Python list. The bounded search did not surface append-raises or append-then-raises probes in those focused modules. This is not a repository-wide proof that no other failure probe exists.

For HR and Agent matching, the focused integration tests establish the normal shared-connection reservation/release lifecycle, but do not inject audit failures. For Operations and Evaluation, the inspected focused tests exercise normal read/completion and replay behavior using list-backed audit fakes; no sink failure/lost-ack probe was identified in those modules.

**Test-gap disposition:** document the missing failure evidence; do not add fault probes until D02 accepts the per-port rollback and COMMITTED / REJECTED / UNKNOWN semantics. The current evidence does not justify a claim of production audit durability or failure completeness.
