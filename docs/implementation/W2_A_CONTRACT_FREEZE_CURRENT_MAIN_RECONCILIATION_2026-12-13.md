# W2-A contract freeze — current-main source reconciliation and preflight recommendation

**Date:** 2026-12-13  
**Status:** PREPARED FOR ENTRY ONLY — W2 NOT STARTED / NOT ACCEPTED  
**Baseline:** current main after PRs #1460–#1467, including the W2-A preflight and parallel TIA/W1 decision updates  
**Authority:** Master Execution Plan, AI Group Engine Completion Program, DEC-GROUP-008, DEC-GROUP-003, Issue #510 and current PHASE_TRACKER  
**Purpose:** remove contract discovery and duplicate-system rework before W1 exit; this document does not waive the W1 gate.

## 1. Executive disposition

W2-A can proceed immediately to a formal contract freeze once W1 exit evidence is accepted and the authorized Owner gate updates the controlling Phase Tracker. Until then, this is a source-backed preflight recommendation only: no W2 runtime, schema, migration, task queue, dashboard publication or live assignment is started.

The current repository already contains:
- Group `TaskRecord` and a separate pure lifecycle policy/application service;
- one immutable versioned `TaskExecutionEnvelope` attached to an existing TaskRecord;
- versioned Department Service/Task/Prompt/Tool/Evaluation catalog records and an exact package binder;
- separate TaskOutputRecord, TaskReviewWorkflowRecord and HandoffRecord models/repositories;
- TIA `AgentTaskEnvelope` / `AgentTaskResult` contracts and task stores;
- a platform `EventEnvelope` and SQLite reference outbox.

It does **not** contain runtime Python models/repositories for the proposed canonical `ExecutionRun` and `ExecutionResult`. Their JSON schemas are proposed documentation only.

## 2. Current source contract snapshot

### 2.1 Group WorkItem foundation

`src/group_operating_systems/tasks/models.py::TaskRecord` is the current Group task record. It carries:
- `task_id`, typed Foundation `Scope`, `title`, `created_by`, `description`;
- `assignee_id`, `AssignmentStatus`, `due_at`, `approval_request_id`;
- record `version`, timestamps and `TaskTransitionRecord` history.

The current `AssignmentStatus` enum is `draft`, `assigned`, `accepted`, `in_progress`, `pending_review`, `pending_approval`, `blocked`, `completed`, `cancelled`. `TaskLifecyclePolicy` enforces transitions; it explicitly does not authenticate or authorize the caller. The application service verifies TrustedRequestContext, exact scope, approval/assignee conditions, package binding and audit within the task transaction.

### 2.2 Immutable task execution contract

`src/group_operating_systems/tasks/contracts.py::TaskExecutionEnvelope` carries:
- task/type/version and exact Foundation Scope;
- requester and accountable owner references;
- objective/priority, input contract and immutable JSON inputs;
- required competencies, capabilities and permission references;
- allowed versioned tool references, workflow and output contract;
- acceptance criteria, idempotency key, correlation ID and timestamps;
- current v1 fields also include status, assignee, due date, evidence refs, dependencies, reviewer, approval policy, output and attempt.

`TaskCreationApplicationService.create_task` checks the TaskRecord/envelope task ID and Scope equality, requester/principal and creator/employee equality, due-date equality, and that both records start Draft/version 1/unassigned. It binds the approved catalog package, calls Foundation authorization and persists TaskRecord, contract and audit in one caller-owned Unit of Work.

`SQLiteTaskExecutionContractRepository` is schema version 2, attaches one contract snapshot per existing task, enforces exact Scope and unique idempotency, and exposes `attach` / `get`; it has no update method. Therefore the current envelope is a creation-time immutable snapshot. Its `status`, `assignee_ref`, `output`, `attempt`, reviewer and evidence fields must not be treated as a second live WorkItem/ExecutionRun/Result state machine.

### 2.3 Department service/task package catalog

`src/group_operating_systems/catalog/models.py` defines:
- `DepartmentServiceDefinition`: service, department, owner, scope policy, input/output contract refs and status;
- `DepartmentTaskDefinition`: task ID/version, department/service/type, scope policy, input/output/workflow refs, competencies/capabilities/permissions, allowed roles/tools, prompt/evaluation versions, acceptance criteria, owner/reviewer/approval references and status;
- versioned PromptPackage, ToolManifest and EvaluationSuite definitions.

`DepartmentCapabilityCatalog` validates the references and `TaskEnvelopeCatalogBinder` resolves exact approved task/service/prompt/evaluation versions and validates contract/tool/role/capability/scope bindings. This catalog is declarative metadata only: it does not authenticate actors, grant permissions, authorize a tool or replace Foundation.

### 2.4 Existing output, review and handoff records

- `TaskOutputRecord` is a versioned current-output workflow record with task ID, Scope, output contract, inline payload, content digest, evidence refs, idempotency key, submitter/reviewer identities, timestamps and `SUBMITTED/ACCEPTED/REJECTED` status. Source inspection shows `SQLiteTaskOutputRepository` stores one row per task and `save()` updates `record_json` without enforcing payload/content-digest immutability; it is not an immutable historical artifact archive.
- `TaskReviewWorkflowRecord` is a separate idempotent review orchestration record with task/output versions, reviewer identity, decision and resulting task/output state. It is not an ExecutionRun.
- `HandoffRecord` is a separate cross-department handoff with source/target task IDs, departments/service, sender/recipient, Scope, evidence/acceptance criteria, SLA, idempotency/correlation, status and version.
- Foundation `Assignment` is an employment/role/scope assignment. It is not a WorkItem, shared dashboard request or execution claim.

These records must remain distinct and be linked by typed IDs.

### 2.5 TIA agent execution

`src/tia/agents/contracts.py::AgentTaskEnvelope` contains task ID, role ID, exact Group/Company/Business Scope, correlation/request/idempotency keys, input/output contract, payload, creation/deadline timestamps, attempt limit, constraints, requested capabilities and execution policy. It validates role catalogue membership, contracts, capability subset, attempt bounds and aware timestamps.

`AgentTaskResult` contains task/role/scope/correlation, status, output contract/payload, evidence IDs, warnings, start/finish timestamps and usage metadata. `validate_result_for_task` checks task, role, Scope, correlation and output contract equality.

TIA AgentTask is a distinct TIA execution record. Its current contract requires exact Business scope (plus Group and Company); Group TaskRecord supports Group-only, Company and Business scopes. W2 must not force Group-only/Company tasks into a Business-only TIA envelope.

### 2.6 Platform event transport

`src/ai_group_platform/events.py::EventEnvelope` carries `event_type`, required `business_id`, payload, correlation ID, schema version, event ID and occurred-at timestamp. `SQLiteEventOutbox` is explicitly a development/reference adapter with idempotency, lease/retry and dead-letter semantics. EventEnvelope is transport, not a task, execution, result or approval record. Its Business-only field is a real W2 scope constraint; no fake Business ID may be used for Group-only or Company events.

## 3. W2-A relationship recommendation

This is the decision-surrogate recommendation for the formal W2-A freeze; it becomes implementation authority only after W1 exit acceptance and the controlling Owner gate.

1. **WorkItem:** retain `TaskRecord` as the single Group WorkItem system of record. `work_item_id` is an alias for `task_id`. The proposed `work_item.schema.json` is a composite logical contract/projection across TaskRecord and its attached TaskExecutionEnvelope, not authorization to add a second WorkItem table.
2. **TaskExecutionEnvelope:** retain the current v1 immutable creation-time contract snapshot. For a future v2, remove duplicated live lifecycle/attempt/output fields (`status`, `assignee_ref`, `output`, `attempt`, mutable evidence/reviewer state) or explicitly freeze them as creation-time metadata. TaskRecord remains authoritative for WorkItem lifecycle; no dual mutable status source.
3. **ExecutionRun:** add as a new child record per execution claim/attempt, not as a replacement TaskRecord. It binds one WorkItem, attempt number, actual executor principal (human or AI), role, exact Scope, correlation/idempotency, pinned task/package/input/output contract versions, effect class, claim/lease and run status/timestamps. The first valid DEC-GROUP-008 human claim creates exactly one accountable ExecutionRun for the shared WorkItem.
4. **ExecutionResult:** add as an immutable child of one ExecutionRun. It carries result status, typed ExecutionArtifact references/digests, evidence references, warnings and validation outcomes. TaskOutputRecord and AgentTaskResult remain workflow/current-state projections, not immutable historical content stores. The proposed `execution_result.schema.json` currently includes `output_payload`; remove it. The proposed `execution_run.schema.json` also includes `input_payload`; replace it with a pinned TaskExecutionEnvelope/TIA task reference and input digest.
5. **Assignment:** retain Foundation employment/role assignment as eligibility/authority input. TaskRecord assignment and ExecutionRun executor claim are separate records and events.
6. **Review/Approval:** retain TaskReviewWorkflowRecord and Foundation approval records as separate workflows. A succeeded ExecutionRun is not a completed WorkItem; TaskRecord completion requires validated output/evidence and any required review/approval.
7. **Handoff:** retain HandoffRecord as a separate cross-task/cross-department lifecycle. Link source/target WorkItem IDs and, where applicable, source/target ExecutionRun references.
8. **Event:** EventEnvelope remains transport-only and references WorkItem/ExecutionRun IDs in a versioned payload. Before Group-only/Company event use, define a typed scope union or keep current Business-only transport restrictions; never infer Business scope.
9. **TIA link:** add explicit optional `agent_task_id` / `agent_result_id` references from the Group execution records. Validate exact task, role, Scope, correlation and output-contract equality before result hand-back. Do not reuse TIA task IDs as WorkItem IDs by convention.

## 4. Status ownership matrix

| Concept | Authoritative record | Not interchangeable with |
|---|---|---|
| Enterprise work request/lifecycle | Group TaskRecord (logical WorkItem) | Assignment, ExecutionRun, EventEnvelope |
| Per-task execution requirements | Attached TaskExecutionEnvelope + pinned catalog versions | Live task status, run attempt, result payload |
| Service/task type | DepartmentCapabilityCatalog versioned definitions | WorkItem instance, permission grant |
| Actual human/AI execution attempt | Proposed ExecutionRun (not yet implemented) | WorkItem status, TIA AgentTask, Assignment |
| Submitted output/evidence | TaskOutputRecord or exact TIA AgentTaskResult | ExecutionRun status, approval decision |
| Normalized Group hand-back | Proposed ExecutionResult reference/digest (not yet implemented) | Source output payload, TaskReviewWorkflowRecord |
| Review/approval | TaskReviewWorkflowRecord / Foundation approval | Execution success, task completion |
| Cross-department handoff | HandoffRecord | Task assignment, execution claim |
| Event delivery | EventEnvelope + outbox/inbox | Any domain system of record |

## 5. Proposed schema status and incompatibilities

The seven files under `docs/schemas/proposed/` (WorkItem, ExecutionRun, ExecutionResult, TaskDefinition, PromptPackage, ToolManifest, EvaluationSuite) are documentation contracts only. Their JSON parsing validation is not JSON Schema meta-validation, cross-schema reference validation, current-dataclass compatibility or runtime acceptance.

Before W2-A freeze:
- reconcile WorkItem fields distributed across TaskRecord and TaskExecutionEnvelope;
- remove/clarify duplicated TaskExecutionEnvelope live status/assignee/output/attempt fields;
- add an immutable content-addressed ExecutionArtifact store per run; ExecutionResult references artifact IDs/digests and source workflow record ID/version, never payload;
- change TaskOutputRecord v2 and AgentTaskResult v2 to reference immutable artifacts rather than store inline payloads;
- change ExecutionRun input ownership to pin the immutable envelope/task version and input digest, never copy input_payload;
- define one active ExecutionRun claim invariant and retry/attempt/idempotency identity;
- define WorkItem ↔ ExecutionRun ↔ ExecutionResult ↔ TaskOutput/AgentTaskResult typed links;
- define Group/Company/Business event scope without placeholders;
- define backward-compatible schema/migration and rollback strategy.

## 6. W2-A acceptance evidence required after W1

- exact dataclass/schema snapshot and compatibility table;
- one canonical WorkItem system of record with no duplicate HumanTask table;
- versioned TaskDefinition/service/prompt/tool/evaluation package references;
- explicit ExecutionRun, ExecutionResult and immutable ExecutionArtifact contracts/repositories;
- content-addressed artifact integrity, no-overwrite, per-run history, exact scope and orphan-reconciliation tests;
- atomic single-claim race test for the shared human WorkItem audience;
- retry/expiry/decline/reassignment/stale-claim/revocation tests;
- exact TIA AgentTask link and result hand-back validation;
- human TaskOutputRecord reference/digest and independent reviewer/approval tests;
- Group/Company/Business scope and EventEnvelope transport tests;
- transaction, audit, outbox, restart and recovery tests using accepted W1 contracts;
- exact-head Final Enterprise Batch and Project Activity Ledger;
- Owner acceptance of the controlling W2 entry gate.

## 7. Hard gate

W2 remains BLOCKED / NOT ACCEPTED. W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2. This preflight does not authorize schema migration, runtime composition, new queues, shared dashboard publication, live assignment, provider activation, TIA production integration or deployment. Continue only design/reconciliation until the W1 exit evidence is accepted and the controlling Phase Tracker is updated by the authorized Owner gate.


## Conditional contract freeze decision — ARCH-W2A-C-001 (2026-12-13)

The contract direction is now selected for W2-A design: TaskRecord is the sole WorkItem system of record; TaskExecutionEnvelope v1 is an immutable creation-time snapshot (status DRAFT, assignee_ref absent, attempt=1, output=None for new v1 records); ExecutionRun is the new per-attempt child; ExecutionResult is an immutable pointer/digest hand-back to TaskOutputRecord or TIA AgentTaskResult; Assignment, Review/Approval and Handoff remain separate; EventEnvelope v1 stays Business-only and a separate typed-Scope v2 is required before Group/Company transport; TIA AgentTask remains Business-only until its own scope contract changes. The exact decision and invariants are in `docs/architecture/ARCH_W2A_CONDITIONAL_CONTRACT_FREEZE_DECISION_2026-12-13.md`.

This is a conditional pre-freeze decision only. W1/#521 remains OPEN / BLOCKING W2, so no runtime model, schema migration, queue, dashboard, live assignment, provider activation or deployment is authorized. The decision becomes implementation authority only after W1 exit evidence and the authorized Owner gate.


## 9. Output ownership source correction — ARCH-W2A-C-002 (2026-12-13)

Source inspection corrected the earlier characterization of TaskOutputRecord and AgentTaskResult as immutable historical outputs. TaskOutputRecord's SQLite repository stores one row per task and updates its JSON record on save without an immutable-payload check. TIA AgentTaskStore stores one result_json slot per task; attempt events are append-only but result payload history is not. ARCH-W2A-C-002 therefore selects a new immutable content-addressed ExecutionArtifact per run as the sole W2 v2 payload owner. ExecutionResult stores artifact refs/digests only; TaskOutputRecord and AgentTaskResult v2 become workflow projections containing artifact refs; ExecutionRun pins input ref/digest and stores no input payload. Existing v1 data remains readable; no runtime or store is authorized before W1/Owner gate.
