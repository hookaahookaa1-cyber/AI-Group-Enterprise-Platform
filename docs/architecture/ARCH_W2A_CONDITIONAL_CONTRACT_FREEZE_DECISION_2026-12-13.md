# ARCH-W2A-C-001 — conditional WorkItem / Execution contract freeze

**Date:** 2026-12-13  
**Status:** APPROVE-WITH-CONDITIONS — pre-freeze contract direction only; W2 implementation remains blocked  
**Authority:** Temporary Architecture/Platform decision-surrogate under DEC-GROUP-008, DEC-GROUP-003, Master Execution Plan and Issue #510  
**Source basis:** `W2_A_CONTRACT_FREEZE_CURRENT_MAIN_RECONCILIATION_2026-12-13.md` and current Group/TIA/platform models  
**Related:** W1/#521; PR #1464

## 1. Decision

Accept the following canonical relationship model for W2-A design and schema preparation. It becomes implementation authority only after W1 exit evidence is accepted and the authorized Owner gate updates the controlling Phase Tracker. No W2 runtime, schema migration, queue, dashboard, live assignment, provider activation or deployment is authorized now.

## 2. Canonical records and ownership

| Concept | Canonical record | Decision |
|---|---|---|
| WorkItem / enterprise work request | Group `TaskRecord` | Single system of record. `work_item_id` is an alias of `task_id`; do not create a second WorkItem/HumanTask table. |
| Creation-time requirements | Attached `TaskExecutionEnvelope` | Immutable versioned snapshot attached once to TaskRecord; not a second lifecycle or attempt state machine. |
| Actual execution attempt | New `ExecutionRun` child | One record per claim/attempt; supports human or AI executor under Foundation identity and exact Scope. |
| Normalized result hand-back | New immutable `ExecutionResult` child | One result per run; stores source kind/reference/version and digest, not duplicate output bytes. |
| Human output workflow state | `TaskOutputRecord` | Current submission/review projection; its repository overwrites one row per task and does not preserve immutable payload history. |
| AI output workflow state | TIA `AgentTaskResult` | Current task result projection; the TIA store has one result_json slot per task. Attempt events are append-only; result payload history is not. |
| Immutable output content | New `ExecutionArtifact` | Sole W2 v2 payload owner; immutable content-addressed artifact per run, exact Scope and digest. |
| Assignment | Foundation Assignment + TaskRecord assignee | Employment/role/scope eligibility remains distinct from a WorkItem and execution claim. |
| Review / Approval | `TaskReviewWorkflowRecord` + Foundation approval records | Independent workflows; execution success is not approval or task completion. |
| Cross-department transfer | `HandoffRecord` | Separate lifecycle linked by typed WorkItem and optional run references. |
| Event delivery | Versioned EventEnvelope + outbox/inbox | Transport only; never a domain system of record. |

## 3. TaskExecutionEnvelope v1 compatibility semantics

The existing v1 dataclass and attach/get repository are retained for compatibility. Its fields have the following frozen meaning:

- `status` is creation-time metadata and MUST be `DRAFT`; TaskRecord owns live lifecycle status.
- `assignee_ref` MUST be absent at creation; TaskRecord owns live assignee state.
- `attempt` MUST remain 1; each later attempt is a new ExecutionRun.
- `output` MUST be absent/None for newly created v1 envelopes. `output_contract_ref` is the expected output contract; output content belongs only in TaskOutputRecord or TIA AgentTaskResult.
- `due_at` is the creation-time snapshot and must equal TaskRecord.due_at at creation; later live changes belong to TaskRecord.
- `reviewer_ref` and `approval_policy_ref` are initial policy/target references only; review and approval decisions remain in their authoritative records.
- `evidence_refs` and `dependencies` are immutable declared inputs/references, not mutable execution output or handoff state.
- `updated_at` is part of the immutable snapshot version; no update method or in-place mutation is introduced.

For a future v2 contract, remove or rename fields that duplicate live state. Do not rewrite historical v1 snapshots or silently reinterpret their stored content.

## 4. ExecutionRun contract direction

A future ExecutionRun is a child of one TaskRecord and represents one actual execution attempt. It must contain:

- immutable IDs: `run_id`, `task_id`, `attempt_number`, optional `retry_of_run_id`;
- `executor_kind` = `human` or `agent` (a service executor requires a separately approved class);
- authenticated `executor_principal_ref`; human employee reference or workload identity reference is supplied according to executor kind; never accept a raw actor ID as proof;
- exact Foundation `Scope` (GROUP, COMPANY or BUSINESS); no fake Business ID;
- exact task-definition/package/prompt/tool/evaluation version references where applicable;
- pinned TaskExecutionEnvelope/TIA task version and input digest/reference (no copied input_payload), output contract reference, correlation ID and idempotency key;
- effect class and the governing approval/permission policy references;
- attempt limit, claim/lease reference, created/claimed/started/finished/deadline timestamps, status, bounded error/warning codes and version.

**Closed run status vocabulary:** `created`, `queued`, `claimed`, `running`, `succeeded`, `failed`, `needs_review`, `blocked`, `cancelled`, `expired`. The active set is `created`, `queued`, `claimed`, `running`; all other statuses are terminal for that attempt.

**Claim invariant:** a WorkItem has at most one active ExecutionRun in the active set above. The claim must be an atomic compare-and-set against the current TaskRecord version and scope. The first valid DEC-GROUP-008 human claim creates exactly one accountable run. Retries create a new run only after the previous run is terminal and policy permits it; attempt numbers are unique per WorkItem and idempotency keys are exact.

A run's success/failure does not itself complete, cancel, approve or reassign TaskRecord.

## 5. ExecutionResult and output-source ownership

A future ExecutionResult is immutable and linked to exactly one ExecutionRun. It contains result ID, run ID, WorkItem ID, exact Scope, executor reference, status, output-contract reference, source kind, source ID/version, content digest, evidence references, warnings/assumptions/unknowns, validation outcomes and timestamps.

- `source_kind=group_task_output` references the exact TaskOutputRecord ID/version/digest.
- `source_kind=tia_agent_result` references the exact AgentTaskResult ID/digest and validates task, role, Scope, correlation and output-contract equality.
- No `output_payload` or copied content bytes are stored in ExecutionResult.
- A failed/blocked run may have no output source; a succeeded or partial result must have a validated canonical source reference.
- If one run produces multiple artifacts, they are first grouped in the canonical source output record; ExecutionResult does not become a second payload store.

TaskOutputRecord and AgentTaskResult remain independently governed and versioned. TaskRecord completion still requires the existing lifecycle/review/approval rules.

## 6. EventEnvelope scope evolution

- Existing EventEnvelope v1 remains Business-only and backward compatible. It must reject attempts to represent Group-only or Company-only events.
- W2-A must define a separate versioned v2 envelope with a typed Foundation Scope union: GROUP, COMPANY or BUSINESS. Its canonical scope key is derived from the typed tuple; no placeholder Business ID or opaque scope-string parsing.
- The v2 outbox uniqueness/idempotency boundary is the derived typed scope key plus idempotency key, not Business ID alone. Migration and rollback must be additive and preserve v1 reads.
- EventEnvelope remains transport metadata. Payloads carry typed WorkItem/ExecutionRun references and schema version, not duplicate domain state.

## 7. TIA boundary

TIA AgentTaskEnvelope/AgentTaskResult currently require exact Business scope. Until TIA approves a broader scope contract:
- only BUSINESS-scoped WorkItems may be delegated to TIA AgentTask;
- GROUP/COMPANY WorkItems must not be coerced into a fabricated Business and remain in the Group execution path;
- the Group ExecutionResult links TIA output by exact AgentTaskResult ID/digest only after equality validation;
- TIA task IDs are not aliases for Group task IDs.

## 8. Required W2-A implementation evidence after W1

The acceptance list in the source reconciliation remains mandatory: schema/dataclass compatibility, additive migration/rollback, one active run race test, retry/expiry/decline/reassignment/revocation tests, exact TIA hand-back, human output/reviewer tests, Group/Company/Business scope tests, transaction/audit/outbox/restart tests, exact-head Final Enterprise Batch, Project Activity Ledger and Owner acceptance.

## 9. Hard gate

W0 remains ACTIVE / NOT CLOSED. W1/#521 remains OPEN / BLOCKING W2. W2 remains BLOCKED / NOT ACCEPTED. This decision resolves contract direction only. It does not authorize runtime models, schema files, migrations, queues, shared dashboard publication, live assignment, provider activation, TIA production integration or deployment.


## 10. Immutable artifact ownership correction — ARCH-W2A-C-002 (2026-12-13)

The current TaskOutputRecord and TIA AgentTaskResult stores are versioned current-state projections, not immutable historical payload archives. The source repositories each maintain one current payload slot per task. ARCH-W2A-C-002 therefore adds ExecutionArtifact as the sole immutable content owner per run. ExecutionResult references artifact IDs/digests plus source workflow record ID/version and never carries payload; ExecutionRun pins input reference/digest and never carries input_payload. No content-store provider, schema or runtime is selected before W1 exit and Owner gate.
