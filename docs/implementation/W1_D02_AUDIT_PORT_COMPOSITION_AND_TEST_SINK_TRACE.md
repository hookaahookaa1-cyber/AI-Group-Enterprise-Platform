# W1 D02 — Audit Port Composition & Test-Sink Trace

**Date:** 2026-12-05  
**Status:** BOUNDED SOURCE/TEST RECONCILIATION — DRAFT, NOT D02 ACCEPTANCE  
**Department:** D02 Technology & AI Systems  
**Source baseline:** `11d8bc0b77a8f9030936d2748d163055d570d27d`  
**Inspected source/test blob identities:** per-file source/test SHAs are recorded in Sections 11–12; the initial five-port trace and subsequent 11-port census use their separately stated bounded baselines.  
**Related:** Issue #521; `W1_AUDIT_PORT_AND_NONFOUNDATION_PRODUCER_INVENTORY_SUPPLEMENT.md`; `W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md`; `W1_D05_EC07_WORKFLOW_TASK_OUTPUT_DECISION.md`; `W1_D02_PER_PORT_TECHNICAL_CONTRACT_MATRIX_DRAFT.md`; `W1_WORKLOAD_CREDENTIAL_ISSUANCE_RECONCILIATION_DEEP_REVIEW.md`

> This note records a bounded source/test trace for selected injected audit ports. It does not claim a complete composition-root census, approve a new event class, define a universal audit sink, authorize runtime changes, or establish production persistence.

## 1. Review method and limits

The review fetched five source modules and five focused test modules at the exact main baseline above. The tests were inspected for audit-port implementations and assertions. The search remains bounded: absence from these files is not proof that no dynamic, alternate or unsearched composition exists. No production deployment configuration was available as evidence in this review.

A Protocol or constructor-injected object is not proof of a concrete authoritative sink. A test fake that appends to a Python list is not a durable audit stream.

## 2. Source-to-test trace

| Port | Source | Focused test evidence | What the tests establish | Composition / durability disposition |
|---|---|---|---|---|
| `WorkloadExchangeAuditSink` | `src/group_foundation/cloud_run_workload_identity.py` | `tests/test_cloud_run_workload_identity.py`, `FakeAudit.events` | Successful issuance and selected denial/replay cases emit metadata-only fake events | No concrete configured sink identified in this bounded review. Existing deep review documents the post-issuer audit-failure window and possible misclassification of an issued credential as denied. Production coverage remains UNKNOWN / NOT_PROVABLE. |
| `TaskCreationAuditSink` | `src/group_operating_systems/tasks/application.py` | `tests/test_task_creation_application_service.py`, `FakeAuditSink.events` | Tests inject an in-memory audit fake; task, execution contract and audit call participate in the declared shared transaction context | Focused test implementation is not a durable adapter. Concrete configured sink/stream not identified. |
| `TaskTransitionAuditSink` | `src/group_operating_systems/tasks/lifecycle_application.py` | `tests/test_task_lifecycle_application_service.py`, `AuditSink.events` | Tests exercise transition behavior using a fake audit object and a local SQLite reference transaction | Concrete configured sink/stream not identified. Local transaction behavior does not establish independent persistence or production durability. |
| `HandoffAuditSink` | `src/group_operating_systems/tasks/handoffs.py` | `tests/test_task_handoff_workflow.py`, `AuditSink.events` | Tests exercise handoff creation/transition with an in-memory audit fake; handoff and task repositories share the reference SQLite connection | Concrete configured sink/stream not identified. No independent audit boundary or production durability proof. |
| `TaskOutputAuditSink` | `src/group_operating_systems/tasks/outputs.py` | `tests/test_task_output_application_service.py`, `Audit.events` | Tests verify output lifecycle and event calls through a fake in-memory audit object | No concrete configured durable sink identified. Existing EC-07 disposition holds production coverage as NOT_PROVABLE pending D02 adapter/stream/acknowledgement evidence. |

## 3. Workload credential exchange — material failure window

The reviewed source flow verifies the bootstrap token, consumes its replay identifier, resolves an active Owner-provisioned binding, invokes the issuer, then appends an `issued` audit event. The broad exception handler covers both issuer invocation and the subsequent `issued` append. If issuance succeeds but the append fails, the handler attempts a generic `denied` append and re-raises. That does not prove non-issuance; it is an ambiguous outcome.

The focused test's `FakeAudit` stores events in a list. Its tests cover successful issuance, one-time exchange and selected denials, but do not characterize issuer-commit/lost-response, post-issue audit failure, stable issuance identity, same-identity reconciliation or durable recovery.

**Required disposition:** preserve UNKNOWN for an issuer effect whose outcome cannot be proven. Do not add an issuance ledger, idempotency key, bearer escrow, signer integration or new credential recovery behavior until the existing Architecture/Security review and governing workload credential contract are reconciled and approved.

## 4. Group task and output ports — transaction versus authoritative sink

The task creation, lifecycle and handoff services require injected audit Protocols. Their focused tests inject in-memory fakes; task creation, lifecycle and handoff tests also exercise local shared-connection transaction behavior for the participating SQLite reference repositories. The integrated D01 task-cycle fixture is synthetic and does not establish a production sink.

For Task Output, the focused test's audit object appends event dictionaries to a Python list. This verifies that the service calls the port in the tested path; it does not identify the concrete configured sink, stream identity, append acknowledgement, durability, restart recovery or independent administrative boundary.

Do not infer that all Group task operations append Foundation `AuditEvent`, Group Tool `PreparedGroupToolAuditEvent`, or SecretAccess `SecretAccessAuditEvent`. Those are distinct source models and no bridge is established by these Protocols.

## 5. Policy-class boundary

- Workload credential exchange remains a candidate EC-01 producer within the existing D05 identity/workload policy boundary; the D05 source-port hold does not expand the class.
- Task creation/transition, handoff, task output and related workflow records remain within the exact bounded EC-07 disposition where explicitly listed.
- Workforce/talent profile and matching ports remain UNCLASSIFIED / D05 DECISION REQUIRED under `D05-W1-SOURCE-PORT-001`.
- No new event class, permission, actor equivalence, retention value, sensitivity tier or common stream is approved here.

## 6. Required follow-up by department

1. **D02:** inspect all reachable composition roots and deployment/test wiring for each port. Identify a concrete adapter and its source stream, or explicitly record NO CONCRETE SINK IDENTIFIED. Trace event identity, actor/scope, ordering, transaction ownership, typed acknowledgement, exception and lost-ack behavior.
2. **D01:** define operational handling when task/output/workload side effects may commit but the injected audit port fails or its acknowledgement is ambiguous. Preserve UNKNOWN and prohibit blind retry.
3. **D04:** assess record ownership, purpose, minimization and provenance for workload and task/output records. Do not assign numeric retention, legal-hold or deletion values.
4. **D05:** preserve the existing class boundaries and review any proposed inclusion of currently unclassified workforce/talent records separately.
5. **Architecture/Security:** independently challenge concrete runtime composition, actor identity binding, failure domains and whether each sink is authoritative and durable.
6. **AD-040:** independent assurance remains NOT ASSIGNED / NOT STARTED. This internal D02 trace is not independent assurance.

## 7. Non-authorization and status

No runtime, schema, API, permission, provider, credential, key-custody, retention, deletion, replay, restore, deployment or production change is made or authorized by this note. SQLite and in-memory fakes remain reference/test evidence only.

W1/#521 remains OPEN / BLOCKING W2. Phase 6 remains IN PROGRESS; W7 remains NOT ACCEPTED; TIA production integration remains deferred behind W7; Day-One launch remains NOT AUTHORIZED.

**Disposition:** BOUNDED SOURCE/TEST TRACE COMPLETE FOR THE FIVE PORTS ABOVE; FULL COMPOSITION CENSUS AND DURABLE SINK COVERAGE NOT PROVEN.


## 8. Follow-up composition-root search — 2026-12-05

A second bounded GitHub code-search pass searched the five Protocol names, their apparent constructor forms, and snake-case dependency names across the repository's indexed default branch. It returned the five Protocol declarations in their source modules, but no constructor-call or snake-case wiring matches for those five ports. This is a negative search result only: GitHub code search is not a complete AST, runtime dependency-injection, deployment-manifest or dynamic-composition census. It does not prove that no alternate composition exists.

The existing W1_AUDIT_PORT_AND_NONFOUNDATION_PRODUCER_INVENTORY_SUPPLEMENT.md also identifies other Protocol-only ports (operations read, evaluation, HR talent profile, agent capability profile, talent matching and agent capability matching) and distinguishes the concrete TIA ToolBroker and Group Tool witnessed adapters. That supplement is explicitly bounded and not a complete repository census. The current task-output decision and cross-class D02 draft continue to identify the concrete TaskOutputAuditSink as unestablished.

**Current disposition:** for the five ports in this note, no concrete runtime composition or authoritative sink is identified by the reviewed search. The next D02 action is targeted inspection of application entrypoints, API/CLI compositions, dependency providers, deployment modules and tests for all ten Group Operating Systems Protocol-only families plus the separate Foundation workload-exchange port, recording each inspected path and exact source SHA. Do not convert a search miss into proof of absence or authorize implementation from this note.


## 9. Application/API and service-composition inspection — 2026-12-05

**Inspected source baseline:** main `c9ac723e146299d6991cf9b240847e66efbc2d49` (current-main search result); file SHAs are recorded below. This inspection is targeted and does not claim an exhaustive deployment or runtime census.

### API application boundary

- `src/ai_group_api/app.py` (`54e5a90440295c21f1e215e3ee0ed1a171d5f8be`) exposes `create_app(...)` with explicit optional service injection. The inspected factory mounts health probes and optional routes for authentication, workload exchange, model management/evaluation/recommendations, venture intake/classification/evaluation, company blueprints/provisioning, catalog approvals, task bindings and draft-task creation.
- Its argument list contains no injected `TaskCreationAuditSink`, `TaskTransitionAuditSink`, `TaskOutputAuditSink`, `HandoffAuditSink`, `OperationsReadAuditSink`, `EvaluationRunAuditSink`, `TalentProfileAuditSink`, `AgentCapabilityProfileAuditSink`, `TalentMatchAuditSink` or `AgentCapabilityMatchAuditSink`. This proves only that these ports are not directly composed as parameters of this API factory; it does not rule out composition in other entrypoints.
- `src/ai_group_api/dependencies.py` (`00ad51fa7252179791b1a46cc80bef96b0a2792b`) retrieves a Foundation application from ASGI app state for trusted session context and CSRF validation. It does not construct the departmental service/audit-port implementations.
- `src/ai_group_api/owner_model_intelligence.py` (`6f3eaee88a50510ccb8b3a682c8653c1d0b46ff8`) provides a specialized factory that delegates to `create_app` with model-intelligence services; the inspected marker search found no composition of the ten Group Operating Systems audit ports there.
- Repository code search for `uvicorn ai_group_api` and `ai_group_api.app:app` returned no indexed matches. This is not proof that no deployment entrypoint exists; deployment manifests and package scripts require a separate file-by-file review.

### Departmental service construction observed in source/tests

- `TaskCreationApplicationService` (`src/group_operating_systems/tasks/application.py`, file SHA `2d652033d4912df49e74ef11fde19a5a1aaccc5f`) requires an injected `TaskCreationAuditSink`; the matching constructor search found test construction in `tests/test_task_creation_application_service.py` and an orchestration use in `tests/test_venture_approved_draft_task_creation.py`, not a production composition root.
- `TaskLifecycleApplicationService` (`src/group_operating_systems/tasks/lifecycle_application.py`, SHA `9dc9acd6febd6756287374d23ed0a5564cf0b6d2`) requires `TaskTransitionAuditSink`; constructor search surfaced focused test construction, not a production root.
- `TaskOutputApplicationService` (`src/group_operating_systems/tasks/outputs.py`, SHA `d2ce3a7be6ea0c9bbd4fd0f6a40927333c324dc7`) requires `TaskOutputAuditSink`; no `TaskOutputService(` construction match was found, and the inventory supplement records the concrete durable sink as unestablished.
- `TaskHandoffApplicationService` (`src/group_operating_systems/tasks/handoffs.py`, SHA `b1860c57960071768e44302a75c53e3751382bb0`) requires `HandoffAuditSink`; constructor search surfaced the focused workflow test, not a production root.
- `OperationsQueryService` (`src/group_operating_systems/operations/query_service.py`, SHA `649ada575315dbc04788b035af626cb7d03544d3`) requires `OperationsReadAuditSink`; no `OperationsQueryService(` construction match was found in the indexed search.
- `DepartmentEvaluationRunner` (`src/group_operating_systems/evaluation/runner.py`, SHA `25151f43578f9f6078c297d8c17547d5caec88f0`) requires `EvaluationRunAuditSink`; indexed constructor search found its focused test fixture, not a production composition root.
- `HumanTalentProfileService` (`src/group_operating_systems/hr/service.py`, SHA `826d8015e238a22014f975dfd3c834bb3babfc3b`) requires `TalentProfileAuditSink`; indexed constructor search found `tests/test_human_talent_registry.py`, not a production composition root.
- Existing bounded inventory supplement identifies analogous Protocol-only profile/matching ports for agent capability and talent/agent matching; no production construction root was identified in this pass.

### Distinct positive controls

- The TIA runtime factory `src/tia/agents/runtime.py` (SHA `c72a6d1964cc388df44939d4d53a5ed2df501dbe`) explicitly requires and injects a `ToolAuditSink`; `tests/test_tia_runtime_composition.py` constructs `FoundationRegistryToolAuditSink(foundation.repository)`. This is a distinct, witnessed concrete TIA adapter, not evidence that the ten Group Operating Systems Protocols are composed.
- Group Tool composition in `src/group_operating_systems/tools/foundation_context.py` (SHA `20578eee0258ccf710c76e9a2d5d8a89b7d786af`) constructs `SQLiteGroupToolAuditSink` and wraps it with `FoundationWitnessedGroupToolAuditSink` plus a witness coordinator/authorizer. This is the separate Group Tool stream, not a generic adapter for the departmental Protocols.

**Disposition:** this pass establishes that the API factory is not the composition root for the ten Group Operating Systems audit ports and that the reviewed service constructors are dependency-injected with no production root surfaced by indexed constructor search. It does not prove global absence. Next inspect deployment/package entrypoints, all `src/**/composition*` and `bootstrap*` modules, and full test/deployment wiring; preserve exact path/SHA evidence. Do not infer an implementation authorization from this source census.


## 10. Runtime, package and deployment-entrypoint boundary — 2026-12-05

- `src/ai_group_platform/runtime.py` (SHA `8b327e0d629356e9e0ef052bd71d6a2479c0d03a`) is a local Core Platform reference composition root. The inspected class marker is `PlatformRuntime`; it wires core event/outbox/inbox/scheduler/health/usage/model/incident components. It is not shown to construct the ten Group Operating Systems audit ports in this trace.
- `src/tia/agents/runtime.py` (SHA `c72a6d1964cc388df44939d4d53a5ed2df501dbe`) is an explicit TIA runtime factory, requires a `ToolAuditSink`, and returns a caller-owned reference runtime. It does not construct the departmental Task/Operations/HR/Evaluation audit ports.
- `pyproject.toml` (SHA `f1d86de42fdb3d9c5a797f82afd1cb523d2dd86d`) defines one console script, `ai-group-model-research`, mapped to `ai_group_platform.model_research_runner:main`; the inspected script declaration does not identify an API server or departmental service composition command.
- Direct repository content lookups for root `Dockerfile`, `cloudbuild.yaml` and `.github/workflows/final-enterprise-batch-acceptance.yml` returned 404. Treat this only as those exact paths not being present at the inspected main ref; deployment manifests may live elsewhere or use another naming convention.
- Indexed searches for `uvicorn`, `gunicorn`, `uvicorn ai_group_api`, `ai_group_api.app:app`, `bootstrap.py` and `compose.yaml` did not identify an API process entrypoint. This is a bounded search outcome, not proof of no deployable entrypoint.

**Census conclusion for this increment:** two positive, distinct runtime compositions are evidenced (Core Platform reference runtime and TIA agent runtime), and a separately constructed Group Tool witnessed audit sink exists. None of these observations establishes a concrete sink for the ten Group Operating Systems Protocol ports. The API factory is not their direct composition point. The next action is an explicit inventory of all source composition factories and deployment configuration paths, including package scripts and CI workflow references, then exact test wiring per port. Do not activate deployment or introduce runtime changes as part of this census.


## 11. Corrected full audit-port count and per-port transaction/test disposition — 2026-12-05

**Count correction:** the previous sections used “nine” for the set of departmental Protocol ports. That was an incorrect count and conflated the nine central departments with the number of audit-port interfaces. The reviewed source set contains **10 Group Operating Systems audit-port Protocols**, plus **one separate Foundation workload-exchange audit Protocol**: 11 interfaces in total. This correction does not alter the approved nine-department organizational model.

### Bounded 11-port inventory

| # | Port / source module (source SHA) | Focused test evidence (test SHA) | Observed application boundary / transaction note |
|---:|---|---|---|
| 1 | `WorkloadExchangeAuditSink` — `src/group_foundation/cloud_run_workload_identity.py` (`0a5120bf9f726c5257b26eb48a3d0546d1c41aab`) | `tests/test_cloud_run_workload_identity.py` (`4d37de7db461680f9d57c2dd9f9ad522c024ee04`), fake issuer and fake audit | Not a Foundation AuditEvent adapter in this source. Issuer `issue()` happens before `issued` audit append; broad exception handling then attempts `denied` append. If issuance succeeded but the `issued` append failed, the method cannot establish non-issuance. Preserve UNKNOWN; no shared transaction, durable intent or typed receipt is shown. |
| 2 | `TaskCreationAuditSink` — `src/group_operating_systems/tasks/application.py` (`2d652033d4912df49e74ef11fde19a5a1aaccc5f`) | `tests/test_task_creation_application_service.py` (`11e5701bc1de11b3e9d6299a70d76d5ba7296d2f`) | Service requires task and contract repositories on one connection and a caller-supplied transaction context; audit append occurs inside the same unit of work after task and contract writes. Focused test uses a fake sink; no concrete durable production sink is identified. |
| 3 | `TaskTransitionAuditSink` — `src/group_operating_systems/tasks/lifecycle_application.py` (`9dc9acd6febd6756287374d23ed0a5564cf0b6d2`) | `tests/test_task_lifecycle_application_service.py` (`67d7818c6f827467886d4be3ea076c4dc469154e`) | Task and contract repositories must share a connection; an assignee verifier exposing a connection must share it too. Task save and audit append occur inside the supplied transaction. Test sink is in-memory. |
| 4 | `HandoffAuditSink` — `src/group_operating_systems/tasks/handoffs.py` (`b1860c57960071768e44302a75c53e3751382bb0`) | `tests/test_task_handoff_workflow.py` (`221b87188c5b9388df7b2c18bd81c30a4e170121`) | Task, contract and handoff repositories must share one connection; handoff write and audit append are within the supplied transaction. Test sink is in-memory. |
| 5 | `TaskOutputAuditSink` — `src/group_operating_systems/tasks/outputs.py` (`d2ce3a7be6ea0c9bbd4fd0f6a40927333c324dc7`) | `tests/test_task_output_application_service.py` (`5574fe326c8200b701824e509d6e40939c01f135`) | Task, contract and output repositories must share one connection; output writes and audit calls occur inside the supplied transaction. The focused sink is an in-memory test double; concrete configured durable sink/stream remains unestablished. |
| 6 | `OperationsReadAuditSink` — `src/group_operating_systems/operations/query_service.py` (`649ada575315dbc04788b035af626cb7d03544d3`) | `tests/test_operations_query_service.py` (`d3e9bd2c9f91d9591be3e8ed055a40ea7f594253`) | Task, contract and handoff repositories share a connection; service requires a transaction context and records read metadata through injected sink. Focused test uses an in-memory `Audit`; no concrete durable sink found in bounded search. |
| 7 | `EvaluationRunAuditSink` — `src/group_operating_systems/evaluation/runner.py` (`25151f43578f9f6078c297d8c17547d5caec88f0`) | `tests/test_department_evaluation_runner.py` (`d4eb00cd9bcc42eb03f4c0eeca2e40dfba821081`) | Runner records `evaluation.started` before case execution and writes run record before `evaluation.completed`; no shared transaction context or typed append receipt is exposed by this service. Focused test uses an in-memory audit double. A failure between repository write and completion append can leave record/audit divergence. |
| 8 | `TalentProfileAuditSink` — `src/group_operating_systems/hr/service.py` (`826d8015e238a22014f975dfd3c834bb3babfc3b`) | `tests/test_human_talent_registry.py` (`7c972529df1d7bbc6e8214a193c76c4f440ea908`) | HR service requires a transaction context and calls audit inside it for profile create/update/read/version-read. Test uses `ProfileAudit`; no concrete durable sink found. |
| 9 | `AgentCapabilityProfileAuditSink` — `src/group_operating_systems/workforce/agent_service.py` (`9855622383a8646723cc5b56a3fe67db87760f4c`) | `tests/test_agent_capability_registry.py` (`48fc25bc60bd526b6a0245dac1103bc8ddb69046`) | Agent profile service requires a transaction context and calls audit inside it for create/update/read. Test uses `ProfileAudit`; no concrete durable sink found. |
| 10 | `TalentMatchAuditSink` — `src/group_operating_systems/hr/matching.py` (`d25d1ab68b7f24687e6a97e4f40eefa3eff056f4`) | `tests/test_human_talent_registry.py` (`7c972529df1d7bbc6e8214a193c76c4f440ea908`) | Matching verifier injects the sink and emits eligible/ineligible/capacity-failure decisions. It exposes its profile repository connection; TaskLifecycleApplicationService checks that connection against the task connection when used there. The matching class itself has no transaction-context parameter, so atomicity depends on the caller. Tests use `MatchAudit`. |
| 11 | `AgentCapabilityMatchAuditSink` — `src/group_operating_systems/workforce/agent_matching.py` (`e6b437e1056f9a3888fe41c74c9a9d0814cf7f9d`) | `tests/test_agent_capability_registry.py` (`48fc25bc60bd526b6a0245dac1103bc8ddb69046`) | Agent matching verifier injects the sink and emits eligible/ineligible/concurrency-failure decisions. It exposes its profile repository connection; TaskLifecycleApplicationService checks that connection against the task connection when used there. The matching class itself has no transaction-context parameter, so atomicity depends on the caller. Tests use `MatchAudit`. |

### Cross-cutting result

- A repository code-search pass for each of the 10 Group OS audit method names and the Foundation workload port returned the Protocol declaration and focused test double/orchestration fixture matches; it did not surface a concrete non-test implementation for these interfaces. This is bounded indexed search, not proof that no dynamic or unindexed adapter exists.
- The 11 ports do not share one event schema or one transaction model. In particular, workload credential exchange and evaluation-run lifecycle have materially different side-effect/acknowledgement windows from the task/HR transactional services.
- The task creation/transition/handoff/output, operations read, HR profile and agent profile services make transaction participation an explicit constructor contract. That still does not establish that the injected audit sink writes to a durable authoritative stream.
- The two matching sinks are invoked from eligibility verifiers; transaction coupling is caller-dependent and must be preserved/verified at the lifecycle composition boundary.
- The TIA ToolBroker Foundation adapter, Group Tool witnessed adapter, and Foundation's own AuditEvent repository are distinct implementations and must not be silently substituted for these 11 ports without a D02 event-class and D05 classification decision.

**Next bounded action:** reconcile each of the 11 event families against the D02 cross-class audit contract and D05 classification matrix; obtain Architecture/Security and D01/D04 reviews for the distinct transaction/UNKNOWN cases; then complete exact test probes for audit-append failure, transaction rollback, and lost acknowledgement where not already covered. AD-040 remains NOT ASSIGNED / NOT STARTED. No runtime implementation is authorized by this inventory.


## 12. D05 class-boundary reconciliation and existing append-failure probes — 2026-12-05

### D05 classification boundary

The current D05 matrix and supplemental inventory establish the following conservative mapping; these are policy-class boundaries, not proof of sink composition:

- `WorkloadExchangeAuditSink`: candidate EC-01 workload-identity producer; its inclusion and source-event mapping still require D02 reconciliation. Do not equate it automatically with Foundation AuditEvent.
- Task creation, task transition, handoff, Operations reads and evaluation-run audit ports: candidate EC-07 workflow/operational sources in the supplemental inventory, but **not automatically included** in the bounded action list of D05-W1-EC07-001.
- `TaskOutputAuditSink`: its bounded output actions are explicitly within D05-W1-EC07-001, APPROVE-WITH-CONDITIONS. The concrete configured sink, durable stream, append acknowledgement and production durability remain UNKNOWN / NOT_PROVABLE and are an explicit blocker.
- `TalentProfileAuditSink`, `AgentCapabilityProfileAuditSink`, `TalentMatchAuditSink` and `AgentCapabilityMatchAuditSink`: remain UNCLASSIFIED / D05 DECISION REQUIRED. Do not fold them into EC-06 or EC-07 or copy their employee, purpose, competency, qualification, capacity or task data into a common envelope before D04 minimization advice and D05 classification.
- Existing TIA ToolBroker and Group Tool streams remain separate EC-08 and EC-10 evidence respectively; they are not generic replacements for these interfaces.

### Existing test coverage for sink failure

| Port family | Existing focused test observation | Remaining gap |
|---|---|---|
| Task creation | `test_audit_failure_rolls_back_task_and_contract` injects fake sink exception and asserts task/contract rollback | No production sink, durable acknowledgement or lost-ack test |
| Task transition | `test_audit_failure_rolls_back_lifecycle_transition` injects fake sink exception | No production sink or durable/lost-ack evidence |
| Handoff | `test_audit_failure_rolls_back_handoff_creation` and `test_acceptance_audit_failure_rolls_back_transition_and_retry_is_single` use fake sink | No production sink or durable/lost-ack evidence |
| Task output | Focused service tests use in-memory sink; no matching audit-failure rollback test found in the inspected test module | Add test-only fault probes only after the accepted D02 contract fixes intended rollback/UNKNOWN semantics |
| Operations read | Focused tests assert read audit and authorization behavior; no audit-append failure test found in the inspected module | Define whether read failure blocks response and how denial/read audit failure is evidenced |
| Evaluation run | Tests cover execution/evidence outcomes; no audit append-failure test found in focused module | Started append failure, completion append failure after repository create, replay append failure and ambiguous ack are uncharacterized |
| HR talent profile | Tests use `ProfileAudit`; no injected append-failure rollback test found in inspected module | Profile transaction rollback and append acknowledgement behavior not characterized |
| Agent capability profile | Tests use `ProfileAudit`; no injected append-failure rollback test found in inspected module | Profile transaction rollback and append acknowledgement behavior not characterized |
| Talent matching | Tests use `MatchAudit`; matching emits before rejection or after reservation; no sink-failure fault test found | Failure can alter assignment decision path; caller transaction boundary and reservation rollback need fault tests |
| Agent capability matching | Tests use `MatchAudit`; matching emits before rejection or after slot reservation; no sink-failure fault test found | Failure can alter assignment decision path; caller transaction boundary and slot rollback need fault tests |
| Workload exchange | Tests use fake audit; no issued-append failure test found | Issuer-success / issued-audit-failure window and denied-audit append failure need explicit UNKNOWN/failure tests |

The test-gap statements above are bounded to the named focused test modules, not a claim that no equivalent test exists elsewhere.

**Review implication:** do not implement one generic adapter or assume all 11 ports share one transaction/denial rule. D02 must define event identity, actor/scope fields, source-of-truth stream, transaction owner, typed acknowledgement, append-failure semantics and read/side-effect policy per family. D01 must own operational handling of UNKNOWN; D04 must review provenance/retention/minimization; D05 must preserve class boundaries; Architecture/Security must challenge trust/failure domains; AD-040 remains separate independent assurance.


## 13. Per-port technical contract matrix — 2026-12-05

Created `W1_D02_PER_PORT_TECHNICAL_CONTRACT_MATRIX_DRAFT.md` as a companion working paper. It records for each of the 11 interfaces the observed metadata/action family, conservative D05 mapping, transaction/side-effect boundary, configured-sink evidence, current test evidence and minimum fault probes. It does not accept a schema or authorize runtime changes.

Key contract distinctions preserved:
- Workload credential issuance can precede the audit append; an append failure after issuer success remains UNKNOWN.
- Task creation, task transition and handoff have focused fake-sink rollback tests, but no configured durable sink/typed acknowledgement has been established.
- TaskOutput actions are bounded EC-07 policy scope, but its concrete durable sink remains UNKNOWN / NOT_PROVABLE.
- Operations read is audited after result assembly; EvaluationRun has start/persist/complete boundaries without one shared unit of work.
- HR/agent profile and matching ports remain unclassified; matching transaction coupling is caller-dependent.
- Actor identity types and source streams remain distinct. No generic Foundation sink or common transaction is inferred.

The matrix is a proposed per-port reconciliation record only. D02 contract acceptance still requires complete call-site/composition census, D05 decisions where open, D01/D04/Architecture-Security review, and AD-040 independent assurance.


## 14. Follow-up constructor and Operations adapter search — 2026-12-05

A targeted constructor search found:
- `OperationsToolServices` and `build_operations_tool_adapters` only in the Operations adapter module and `tests/test_operations_tool_adapters.py`. The builder wraps injected services; it does not construct those services or their audit sinks.
- `OperationsQueryApplicationService` construction surfaced only in its focused test module.
- `HumanTalentProfileService`, `AgentCapabilityProfileService`, both matching verifiers and `DepartmentEvaluationRunner` constructor calls surfaced only in their focused test modules.
- `tests/test_d01_integrated_task_cycle.py` composes task creation, lifecycle, output and handoff with a shared in-memory SQLite connection and one generic in-memory Audit fake. This is test-only integrated composition.
- Human and AI matching integration tests compose each matcher with TaskLifecycle using shared SQLite repository connection, but their matching and task-transition audit sinks are separate test doubles; they do not prove one atomic audit stream.

The Operations tool adapter is a dispatch adapter, not a production composition root. These findings narrow the composition search but do not prove global absence of dynamic or unindexed runtime wiring.


## 13. Additional application and executable-entrypoint cross-check

The follow-up API/package inspection is recorded in the execution-boundary follow-up §25. At the inspected current-main baseline:

- The FastAPI `create_app` signature does not accept the 11 injected departmental/Foundation audit-port service/sink dependencies.
- The Owner model-intelligence factory composes only its four model-intelligence services over a shared local PlatformRuntime/Foundation connection; it is not a departmental audit-port composition root.
- The only declared package console script is the bounded model-research runner. The capacity script is an in-memory benchmark, not a production bootstrap.
- Targeted indexed searches for common ASGI server/deployment manifest names returned no match in the inspected search scope.

This reinforces, but does not broaden, the bounded conclusion: no non-test production composition root or configured durable sink was identified for the 11 ports in the inspected scope. It is not a global absence claim, and it does not establish that an external deployment does not exist. Preserve the source baseline and exact per-file SHA references already recorded above.
