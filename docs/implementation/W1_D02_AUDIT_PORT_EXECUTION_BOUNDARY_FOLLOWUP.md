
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


## 9. Task Output — shared local transaction, injected audit port

Source: `src/group_operating_systems/tasks/outputs.py`.

- Constructor requires task, execution-contract and output repositories to expose the same SQLite connection and accepts a caller-supplied `transaction_context`.
- Submit, replay audit, pending-review read audit and review decision/audit are executed inside that transaction context.
- For new submissions, the output record is created/saved before `record_task_output_event`; for review, the updated output is saved before the audit call. A sink exception should unwind the caller's SQLite transaction when the supplied context correctly rolls it back.
- The `TaskOutputAuditSink` itself is only an injected Protocol. Constructor does not establish that it uses the same SQLite connection or participates in the transaction.
- The focused `tests/test_task_output_application_service.py` uses in-memory SQLite and a list-backed Audit fake whose method appends to a Python list. The inspected module exercises normal submit, review, replay/queue behavior, but no audit-append failure or append-then-raise case was identified.

**Disposition:** local output persistence has a caller-owned transaction boundary; authoritative audit atomicity and failure acknowledgement remain unproven.

## 10. Task Handoff — local lifecycle rollback probes exist, but use a fake sink

Source: `src/group_operating_systems/tasks/handoffs.py`.

- Constructor enforces that task, execution-contract and handoff repositories share one SQLite connection.
- Handoff creation, proposal persistence and audit call occur inside the supplied transaction context.
- Acceptance/rejection/cancellation/escalation transitions persist the new handoff state and append the audit event inside the same context.
- The focused `tests/test_task_handoff_workflow.py` contains `test_audit_failure_rolls_back_handoff_creation` and `test_acceptance_audit_failure_rolls_back_transition_and_retry_is_single`. These verify local handoff/task state rollback on a sink that raises before appending.
- The test Audit fake is a Python list-backed object, not a participant in SQLite. The inspected failure probes do not model append-then-raise, lost acknowledgement, or an external sink that commits independently before raising.

**Disposition:** stronger local rollback evidence than several other ports, but no proof of a durable authoritative sink or ambiguous acknowledgement reconciliation.

## 11. Task Creation — a focused rollback test, with the same sink-boundary caveat

Sources: `src/group_operating_systems/tasks/application.py` and `tests/test_task_creation_application_service.py`.

- The service enforces a shared connection for task and execution-contract repositories.
- Task creation, contract attachment and audit append occur inside the supplied transaction context.
- `test_audit_failure_rolls_back_task_and_contract` verifies that a sink exception removes both local task and contract rows.
- The inspected test's audit fake is injected separately from SQLite. The test does not establish that an independently durable sink participates in the local transaction, nor does it characterize append-then-raise/lost acknowledgement.

**Disposition:** local rollback is directly characterized for a pre-append sink exception; durable audit atomicity remains open.

## 12. Cloud Run Workload Exchange — post-issuance audit ambiguity

Source: `src/group_foundation/cloud_run_workload_identity.py`.

Observed order in `CloudRunWorkloadCredentialExchange.exchange`:

1. Verify the bootstrap identity token.
2. Consume its replay identifier.
3. Resolve and validate the active Owner-provisioned workload registration.
4. Call the internal credential issuer.
5. Validate the returned credential.
6. Append `issued` to the injected audit port.
7. Return the credential.

The broad exception handler catches failures from all these stages and attempts to append `denied`, then re-raises.

Consequences from the code order:
- If the issuer successfully issues a credential but the `issued` audit append raises, the exception handler attempts a `denied` append even though issuance may already have occurred.
- If the `denied` append succeeds, the caller still receives an exception despite a credential potentially having been issued. The recorded `denied` event does not prove non-issuance.
- If the `denied` append also raises, it can replace/mask the original post-issuance audit exception.
- The replay identifier was consumed before issuance. A subsequent attempt with the same bootstrap token is rejected as replay, so a caller cannot infer whether an earlier failed response issued a credential by simply retrying.
- The SQLite registration store persists registration identifiers and active state only; it is not an issuance ledger or a durable audit acknowledgement store.

The focused `tests/test_cloud_run_workload_identity.py` uses FakeIssuer, FakeReplayStore and FakeAudit objects. It covers successful exchange, replay denial, invalid registration and lifetime bounds. No audit-failure-after-issuer-success or append-then-raise probe was identified in that focused module.

**Disposition:** post-issuer/pre-return failure is an UNKNOWN issuance outcome unless a separately accepted authoritative issuance-status mechanism proves otherwise. Do not blindly retry, claim denial, or claim successful delivery. No issuance ledger, escrow, signing, recovery or retry behavior is authorized by this source review.

## 13. Cross-port test evidence summary

| Port | Local transaction boundary | Focused failure probe found | Audit sink durability |
|---|---|---|---|
| Task Creation | Shared task/contract SQLite connection; caller transaction | Pre-append exception rollback | Not established |
| Task Handoff | Shared task/contract/handoff SQLite connection; caller transaction | Pre-append exception rollback for create and accept | Not established |
| Task Output | Shared task/contract/output SQLite connection; caller transaction | No sink failure probe identified in focused module | Not established |
| Workload Exchange | No shared transaction shown across replay store, issuer and audit | No issuer-success/audit-failure probe identified | Not established |

All findings are bounded to the named source and focused test modules. No tests were run during this documentation-only review. No production composition was established for these injected audit Protocols.

**Governance disposition:** retain D02 as a draft; preserve COMMITTED / REJECTED / UNKNOWN distinctions; no runtime or schema implementation until the accepted contract, required Architecture/Security reviews and independent AD-040 assurance are complete.


## 14. Task Lifecycle / TaskTransitionAuditSink — reservation and state share local transaction

Source: `src/group_operating_systems/tasks/lifecycle_application.py`.

- Constructor requires task and execution-contract repositories to share the same SQLite connection. When the assignee verifier exposes a connection, it must be that same connection as well.
- Assignment resolution/capacity reservation, release on completion/cancellation, task state persistence and `record_task_transition` execute inside the caller-supplied transaction context.
- Focused `tests/test_task_lifecycle_application_service.py` includes `test_audit_failure_rolls_back_lifecycle_transition`. The fixture's Audit fake raises before appending; the test verifies the task remains Draft at version 1 after failed assignment.
- This is evidence of local transaction rollback for a pre-append failure, not proof that the matching audit port or task-transition sink is enlisted in the SQLite transaction. Earlier HR/Agent integration tests use separate list-backed matching and task audit fakes; no append-then-raise/lost-ack probe was identified in this focused lifecycle module.

**Disposition:** local reservation/task state rollback is characterized for the tested pre-append failure; independent audit-stream outcome remains unproven.

## 15. Operations Reads — query and audit are inside caller transaction

Source: `src/group_operating_systems/operations/query_service.py`.

- Constructor requires task, execution-contract and handoff repositories to share one SQLite connection; it accepts an injected `transaction_context` and `OperationsReadAuditSink`.
- Read operations assemble results and invoke the audit port inside the transaction context. The port contract describes a payload-free read event with actor, operation, resource, exact scope, correlation and result count.
- `tests/test_operations_query_service.py` uses an in-memory SQLite connection and list-backed Audit fake. It verifies exact-scope authorization, audit on successful reads and that a permission denial prevents the read and audit.
- The focused test module does not establish append-failure, append-then-raise, lost acknowledgement, durable sink configuration or production composition. The injected sink is not shown as a participant in the local SQLite transaction.

**Disposition:** local query/transaction boundary is visible and authorization behavior has positive/negative tests; durable audit acknowledgement remains unproven.

## 16. Department Evaluation — audit lifecycle surrounds execution and persistence, without one transaction

Source: `src/group_operating_systems/evaluation/runner.py`.

Observed order:
1. Check idempotency key; if a prior run exists, append `evaluation.replay` and return it.
2. For a new run, append `evaluation.started`.
3. Execute suite cases and calculate results.
4. Persist the completed EvaluationRunRecord through the injected repository.
5. Append `evaluation.completed` and return.

The runner receives `EvaluationRunRepository` and `EvaluationRunAuditSink` as separate injected dependencies; the repository interface has no transaction-context parameter. The SQLite repository is caller-connection-backed, but the inspected runner does not enlist its audit sink in that database transaction.

Consequences:
- If `evaluation.started` append fails, case execution has not yet begun.
- If the run record is persisted but `evaluation.completed` append fails, the caller sees an exception while a completed run row may already exist.
- A same-key retry finds that row and attempts `evaluation.replay`; it does not prove whether the original completed audit append committed, was rejected or has an ambiguous acknowledgement.
- If the replay append fails, the existing record remains, while the caller again receives an exception.

The focused `tests/test_department_evaluation_runner.py` uses a list-backed in-memory Audit fake and an SQLite repository. The inspected tests exercise normal completed execution and idempotent replay; no audit-append failure, append-then-raise or lost-ack probe was identified.

**Disposition:** run persistence and lifecycle audit are separate boundaries. A post-persistence completion-audit failure is UNKNOWN from the audit perspective; idempotent retrieval alone is not terminal audit proof.

## 17. Consolidated local transaction and ambiguity observations

| Port | Local state/query boundary | Focused failure evidence | Unresolved point |
|---|---|---|---|
| Task Lifecycle | Shared task/contract and optional workforce connection; caller transaction | Pre-append audit exception rolls back task transition | Matching/task audit durability and ambiguous ack |
| Operations Reads | Shared task/contract/handoff connection; caller transaction | Exact-scope denial and normal read audit tested | No sink failure probe or durable sink proof |
| Evaluation Runs | Separate repository and audit dependencies; no shared UoW contract | Normal completion and replay only | Completed row can exist when completion audit append fails |
| Workload Exchange | Replay store, issuer and audit are separate boundaries | No post-issuer audit-failure probe identified | Issuance outcome can be UNKNOWN |

All findings remain bounded to the named files and focused test modules. No tests were run during this documentation-only source review. No concrete production sink/stream or production composition was established for these ports.

**D02 disposition:** keep the contract draft open. The next reconciliation should explicitly classify each port's authoritative stream, transaction membership, append acknowledgement, append-then-raise behavior, replay/idempotency semantics and terminal completeness proof before any runtime changes are proposed.


## 18. Human Talent Profile — shared local transaction, injected audit Protocol

Source: `src/group_operating_systems/hr/service.py`.

- `HumanTalentProfileService` requires a trusted request context, Foundation-scoped authorization, employee-directory verification, repository, injected `TalentProfileAuditSink` and caller-supplied transaction context.
- Create/update/read/version-read operations call the audit port inside that transaction context. Profile content is not duplicated into the audit metadata; the event carries actor, target employee, Group, action, profile version and purpose.
- The focused `tests/test_human_talent_registry.py` uses SQLite and a list-backed `ProfileAudit` fake. The fake simply appends to a Python list. The inspected tests cover profile lifecycle, authorization and version history; no audit-append failure or ambiguous acknowledgement probe was identified.
- No concrete configured durable sink/stream or production composition for this Protocol was established by this bounded review.

**Disposition:** local profile persistence and audit call share the caller transaction boundary; durable authoritative audit atomicity remains unproven. D05 class assignment remains open.

## 19. Agent Capability Profile — analogous local transaction, separate policy/data class

Source: `src/group_operating_systems/workforce/agent_service.py`.

- `AgentCapabilityProfileService` requires trusted context, Foundation authorization, verified employee/principal binding, repository, injected `AgentCapabilityProfileAuditSink` and caller-supplied transaction context.
- Create/update/read operations call the audit port inside the transaction context. Metadata includes actor, target agent employee, Group, action, version and purpose; the protocol explicitly avoids copying capability evidence or secrets.
- The focused `tests/test_agent_capability_registry.py` uses SQLite and a list-backed `ProfileAudit` fake. It covers profile versioning, capability evidence constraints, concurrency and task lifecycle integration, but no audit-append failure or append-then-raise probe was identified.
- No concrete configured durable sink/stream or production composition was established.

**Disposition:** local profile persistence and audit call share the caller transaction boundary; durable authoritative audit atomicity remains unproven. Keep the agent-capability profile class distinct from human HR profile data; D05 classification remains a decision requirement.

## 20. Human Talent Matching — audit call brackets reservation, no verifier-owned UoW

Source: `src/group_operating_systems/hr/matching.py`.

Observed order for a candidate:
1. Resolve employee identity and verify active in-scope role assignment.
2. Authorize dedicated matching access and load the HR profile.
3. Evaluate competencies, qualifications, experience, conflicts and capacity.
4. For an ineligible result, append a negative `TalentMatchAuditSink` event, then raise `AssigneeIneligible`.
5. For an eligible result, reserve profile capacity in the SQLite repository, then append an eligible event and return the employee ID.
6. If reservation fails, append a negative capacity-reservation event, then raise.

The verifier exposes the profile repository connection but does not accept or create its own transaction context. In the task-lifecycle integration path, `TaskLifecycleApplicationService` enforces that this connection is the same as the task/contract connection and wraps assignee resolution/reservation plus task persistence and task-transition audit call in its caller-owned transaction. The focused HR integration test exercises normal reservation/release. The matching sink itself is a list-backed fake in that test.

Consequences:
- In the lifecycle integration path, a pre-append audit exception after reservation should unwind local reservation/task changes under the shared transaction, assuming the caller transaction context rolls back as intended.
- The matching sink is not shown to participate in that SQLite transaction. If an independent sink commits and then raises, local rollback cannot prove that the audit event is absent; if it fails before append, the intended decision evidence may be absent.
- The focused `tests/test_human_talent_registry.py` did not reveal a matching-audit append failure, append-then-raise or lost-ack probe.
- For ineligible candidates, the audit append precedes the domain rejection; if the sink itself fails, the observed exception may be the sink failure rather than the intended `AssigneeIneligible`. No alternate denial evidence path was established here.

**Disposition:** preserve distinct local reservation outcome and audit outcome; do not assume either is authoritative for the other. Matching audit classification and failure semantics require D05/D01/D04 reconciliation.

## 21. Agent Capability Matching — analogous order, separate profile repository and audit class

Source: `src/group_operating_systems/workforce/agent_matching.py`.

Observed order:
1. Resolve employee identity and verify active in-scope assignment.
2. Authorize dedicated agent-matching access, load the capability profile and verify principal/profile binding.
3. Evaluate required capabilities, exact tool versions, competencies, evidence freshness and concurrency.
4. For an ineligible result, append a negative `AgentCapabilityMatchAuditSink` event, then raise `AgentAssigneeIneligible`.
5. For an eligible result, reserve a task slot in the agent-capability repository, then append an eligible event and return.
6. If reservation fails, append a negative concurrency-reservation event, then raise.

The verifier exposes its profile repository connection and has no verifier-owned transaction context. The task-lifecycle integration path composes it through `CompositeWorkforceAssigneeVerifier`; the lifecycle service checks shared connection identity and owns the transaction around resolution/reservation and task persistence. The focused agent integration test exercises normal reservation/release, using a list-backed matching audit fake.

No append-failure, append-then-raise or lost-ack probe was identified in the focused `tests/test_agent_capability_registry.py`. No concrete durable matching sink/stream or production composition was established.

**Disposition:** agent matching remains a distinct evidence class from human matching and from agent capability profile audit. Local slot reservation can participate in the task lifecycle transaction; audit-stream acknowledgement remains independently unproven. D05 classification is still required.

## 22. Workforce audit boundary comparison

| Port | Local transaction relationship | Focused test evidence | Open question |
|---|---|---|---|
| Talent Profile | Profile repository + audit call inside caller transaction | Normal lifecycle/auth/version tests; list-backed fake | Durable sink and append-failure acknowledgement |
| Agent Capability Profile | Agent repository + audit call inside caller transaction | Normal lifecycle/evidence/concurrency tests; list-backed fake | Durable sink and append-failure acknowledgement |
| Talent Match | Reservation + audit call; outer task lifecycle supplies shared transaction | Normal reservation/release integration | Independent sink outcome, failure ordering and D05 class |
| Agent Capability Match | Slot reservation + audit call; outer task lifecycle supplies shared transaction | Normal reservation/release integration | Independent sink outcome, failure ordering and D05 class |

No new tests were added or executed. This is a bounded source/test review, not a repo-wide absence claim. It does not authorize a shared workforce audit sink, schema, transaction adapter, retry/replay behavior or production binding.

**D02/D05 disposition:** do not collapse human profile, agent capability profile, human match and agent match into one generic audit class. Reconcile their event semantics, sensitivity, ownership, transaction participation, append acknowledgement and failure behavior separately before accepting a cross-department contract.


## 23. Cross-register reconciliation — Foundation producers, TIA relays and the 11 injected ports

Cross-read current-main `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md`, `W1_AUDIT_RELAY_WITNESS_CONFORMANCE_GAP_MATRIX.md` and `MASTER_EXECUTION_PLAN.md`.

- The Foundation producer inventory is a bounded list of producers that append the Foundation `AuditEvent` model. It is descriptive, not an approved policy-class catalogue.
- The 11 injected Protocol ports reviewed in this follow-up are a separate census. A Protocol name, Foundation authorization dependency, shared test connection or similar action vocabulary does not prove Foundation `AuditEvent` delivery.
- The Foundation `AuditEvent` envelope lacks explicit event-class/schema version, source-outbox identity, stream/epoch, sequence and witness receipt fields in the inspected model; the read interface lacks bounded cursor, snapshot/high-water and completeness assertion.
- TIA reconciliation/provider-usage/model-usage relay paths have specific append/confirm and source-acknowledgement behavior, with exact read-back and lost-response tests recorded in GAP-01..05. Those guarantees are local to those relay paths and do not transfer to the 11 injected Protocol ports.
- GAP-06 remains the separate Foundation-event-to-Group-Tool-witness bridge question. GAP-07 remains cross-store completeness/reconciliation. Neither is solved by the 11-port source census.
- A port cannot be called covered by Foundation or witnessed history until its exact configured composition, concrete sink, source/stream identity, independent durability, append ack/read-back, scope authorization and history-completeness boundary are evidenced.

**Disposition:** keep GAP-06/GAP-07 OPEN. Keep the 11-port conclusion bounded: no non-test production composition root or configured durable sink was identified in the inspected source/search scope. This is not a global absence claim. No bridge, reconciler, universal sink, schema or runtime change was made or authorized.


## 24. Explicitly excluded dedicated audit interfaces — denominator control

A repository-wide targeted search for `AuditSink(Protocol)` and `AuditPort(Protocol)` also surfaced four dedicated interfaces that are intentionally outside the 11-port injected departmental/Foundation census:

- `src/tia/agents/tool_broker.py::ToolAuditSink` — TIA ToolBroker / EC-08.
- `src/tia/agents/reconciliation.py::ReconciliationAuditSink` — provider reconciliation / EC-09.
- `src/group_operating_systems/tools/broker.py::GroupToolAuditSink` — witnessed Group Tool execution / EC-10.
- `src/group_foundation/secrets.py::SecretAuditPort` — SecretAccessService / EC-12.

These interfaces are not newly discovered omissions from the 11-port count. They are separately governed source streams with existing D05 policy-class boundaries and dedicated D02 work products. Their interfaces do not, by themselves, prove configured durable sinks, production composition, append acknowledgements or complete history. The EC-08/09/10/12 source and test obligations remain separate and must not inherit guarantees from the 11-port test fakes or from one another.

**Disposition:** preserve the bounded 11-port denominator (10 Group Operating Systems + 1 Foundation Workload Exchange) and track these four interfaces only in their existing EC-08/EC-09/EC-10/EC-12 workstreams. No source stream is merged, duplicated, or declared production-covered by this note.


## 25. API, package-script and deployment-entrypoint inspection

A further bounded current-main inspection checked the API factory, Owner model-intelligence composition, package scripts and executable Python entrypoints.

### 25.1 HTTP application factory

- `src/ai_group_api/app.py` exposes `create_app(...)`, a FastAPI factory. Its explicit optional injections cover health, Google OIDC/Foundation, model configuration/catalog/evaluation/recommendation, Cloud Run workload exchange, venture intake/classification/evaluation, Company Blueprint/provisioning/Owner decision, catalog approval, venture task binding and draft task creation.
- The inspected signature does not accept the ten Group Operating Systems audit-port services/sinks or compose their concrete implementations. It registers only explicitly supplied services; the factory docstring states that no provider is activated.
- `src/ai_group_api/owner_model_intelligence.py` composes four Owner model-intelligence read/configuration services over a supplied `PlatformRuntime` and `FoundationApplication`, enforcing the same SQLite connection and explicit Owner employee identity. It is not a composition root for the 11 injected audit ports.

### 25.2 Package and executable entrypoints

- `pyproject.toml` declares one console script: `ai-group-model-research = ai_group_platform.model_research_runner:main`.
- `src/ai_group_platform/model_research_runner.py` opens a caller-selected SQLite path, executes one bounded model-research cycle, and requires `AI_GROUP_MODEL_RESEARCH_ENABLED=true` plus `--execute` for live HTTPS checks. It is not an API server or a general departmental service bootstrap.
- `scripts/measure_platform_capacity.py` is a local in-memory SQLite capacity measurement script; its output explicitly identifies the single-process in-memory reference environment.

### 25.3 Deployment search boundary

Targeted current-main code searches for `uvicorn`, `gunicorn`, `Dockerfile`, `docker-compose` and `cloudbuild.yaml` returned no matching repository files/usages in the indexed search scope. This does not prove that no external deployment configuration, dynamic import, private infrastructure manifest or unindexed path exists.

**Disposition:** the inspected HTTP/package entrypoints do not compose the 11 injected departmental/Foundation audit ports. Keep the prior finding bounded: no non-test production composition root or configured durable sink for those 11 ports was identified in the inspected source/search scope. Do not infer global absence or production deployment status. No runtime or deployment change is authorized.
