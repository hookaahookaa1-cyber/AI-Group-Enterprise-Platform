# W1 D02 — Audit Port Composition & Test-Sink Trace

**Date:** 2026-12-05  
**Status:** BOUNDED SOURCE/TEST RECONCILIATION — DRAFT, NOT D02 ACCEPTANCE  
**Department:** D02 Technology & AI Systems  
**Source baseline:** `11d8bc0b77a8f9030936d2748d163055d570d27d`  
**Inspected source/test blob identities:** recorded in the review execution evidence; all ten files were fetched from this exact main commit.  
**Related:** Issue #521; `W1_AUDIT_PORT_AND_NONFOUNDATION_PRODUCER_INVENTORY_SUPPLEMENT.md`; `W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md`; `W1_D05_EC07_WORKFLOW_TASK_OUTPUT_DECISION.md`; `W1_WORKLOAD_CREDENTIAL_ISSUANCE_RECONCILIATION_DEEP_REVIEW.md`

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

**Current disposition:** for the five ports in this note, no concrete runtime composition or authoritative sink is identified by the reviewed search. The next D02 action is targeted inspection of application entrypoints, API/CLI compositions, dependency providers, deployment modules and tests for all nine listed Protocol-only families, recording each inspected path and exact source SHA. Do not convert a search miss into proof of absence or authorize implementation from this note.


## 9. Application/API and service-composition inspection — 2026-12-05

**Inspected source baseline:** main `c9ac723e146299d6991cf9b240847e66efbc2d49` (current-main search result); file SHAs are recorded below. This inspection is targeted and does not claim an exhaustive deployment or runtime census.

### API application boundary

- `src/ai_group_api/app.py` (`54e5a90440295c21f1e215e3ee0ed1a171d5f8be`) exposes `create_app(...)` with explicit optional service injection. The inspected factory mounts health probes and optional routes for authentication, workload exchange, model management/evaluation/recommendations, venture intake/classification/evaluation, company blueprints/provisioning, catalog approvals, task bindings and draft-task creation.
- Its argument list contains no injected `TaskCreationAuditSink`, `TaskTransitionAuditSink`, `TaskOutputAuditSink`, `HandoffAuditSink`, `OperationsReadAuditSink`, `EvaluationRunAuditSink`, `TalentProfileAuditSink`, `AgentCapabilityProfileAuditSink`, `TalentMatchAuditSink` or `AgentCapabilityMatchAuditSink`. This proves only that these ports are not directly composed as parameters of this API factory; it does not rule out composition in other entrypoints.
- `src/ai_group_api/dependencies.py` (`00ad51fa7252179791b1a46cc80bef96b0a2792b`) retrieves a Foundation application from ASGI app state for trusted session context and CSRF validation. It does not construct the departmental service/audit-port implementations.
- `src/ai_group_api/owner_model_intelligence.py` (`6f3eaee88a50510ccb8b3a682c8653c1d0b46ff8`) provides a specialized factory that delegates to `create_app` with model-intelligence services; the inspected marker search found no composition of the nine departmental audit ports there.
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

- The TIA runtime factory `src/tia/agents/runtime.py` (SHA `c72a6d1964cc388df44939d4d53a5ed2df501dbe`) explicitly requires and injects a `ToolAuditSink`; `tests/test_tia_runtime_composition.py` constructs `FoundationRegistryToolAuditSink(foundation.repository)`. This is a distinct, witnessed concrete TIA adapter, not evidence that the nine departmental Protocols are composed.
- Group Tool composition in `src/group_operating_systems/tools/foundation_context.py` (SHA `20578eee0258ccf710c76e9a2d5d8a89b7d786af`) constructs `SQLiteGroupToolAuditSink` and wraps it with `FoundationWitnessedGroupToolAuditSink` plus a witness coordinator/authorizer. This is the separate Group Tool stream, not a generic adapter for the departmental Protocols.

**Disposition:** this pass establishes that the API factory is not the composition root for the nine departmental audit ports and that the reviewed service constructors are dependency-injected with no production root surfaced by indexed constructor search. It does not prove global absence. Next inspect deployment/package entrypoints, all `src/**/composition*` and `bootstrap*` modules, and full test/deployment wiring; preserve exact path/SHA evidence. Do not infer an implementation authorization from this source census.


## 10. Runtime, package and deployment-entrypoint boundary — 2026-12-05

- `src/ai_group_platform/runtime.py` (SHA `8b327e0d629356e9e0ef052bd71d6a2479c0d03a`) is a local Core Platform reference composition root. The inspected class marker is `PlatformRuntime`; it wires core event/outbox/inbox/scheduler/health/usage/model/incident components. It is not shown to construct the nine departmental audit ports in this trace.
- `src/tia/agents/runtime.py` (SHA `c72a6d1964cc388df44939d4d53a5ed2df501dbe`) is an explicit TIA runtime factory, requires a `ToolAuditSink`, and returns a caller-owned reference runtime. It does not construct the departmental Task/Operations/HR/Evaluation audit ports.
- `pyproject.toml` (SHA `f1d86de42fdb3d9c5a797f82afd1cb523d2dd86d`) defines one console script, `ai-group-model-research`, mapped to `ai_group_platform.model_research_runner:main`; the inspected script declaration does not identify an API server or departmental service composition command.
- Direct repository content lookups for root `Dockerfile`, `cloudbuild.yaml` and `.github/workflows/final-enterprise-batch-acceptance.yml` returned 404. Treat this only as those exact paths not being present at the inspected main ref; deployment manifests may live elsewhere or use another naming convention.
- Indexed searches for `uvicorn`, `gunicorn`, `uvicorn ai_group_api`, `ai_group_api.app:app`, `bootstrap.py` and `compose.yaml` did not identify an API process entrypoint. This is a bounded search outcome, not proof of no deployable entrypoint.

**Census conclusion for this increment:** two positive, distinct runtime compositions are evidenced (Core Platform reference runtime and TIA agent runtime), and a separately constructed Group Tool witnessed audit sink exists. None of these observations establishes a concrete sink for the nine departmental Protocol ports. The API factory is not their direct composition point. The next action is an explicit inventory of all source composition factories and deployment configuration paths, including package scripts and CI workflow references, then exact test wiring per port. Do not activate deployment or introduce runtime changes as part of this census.
