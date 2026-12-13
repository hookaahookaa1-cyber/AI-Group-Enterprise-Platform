# AI Group W2-A — delegated pre-freeze contract decisions

**Date:** 13 December 2026  
**Status:** PRE-FREEZE DESIGN DECISIONS RECORDED — W2 ENTRY STILL BLOCKED / NOT ACCEPTED  
**Authority:** Delegated engineering decision-surrogate under `TIA-DEC-2026-12-10-01`. This is not the controlling Owner gate, formal W2 acceptance, independent Architecture/Security review or production authorization.  
**Baseline:** main after PR #1470, `0906ac87bbc794ed67bed752f09d3af1d0eab3fc`.  
**Source reconciliation:** `W2_A_CONTRACT_FREEZE_CURRENT_MAIN_RECONCILIATION_2026-12-13.md`.

## 1. Decision summary

| Concern | Delegated technical decision | Runtime status |
|---|---|---|
| WorkItem system of record | Group `TaskRecord` remains the sole WorkItem lifecycle authority; `work_item_id` is an alias of `task_id`. | Existing |
| TaskExecutionEnvelope | Retain v1 as an immutable creation-time requirements snapshot attached once to TaskRecord. Duplicated status/assignee/output/attempt fields are snapshot-only, never live state. Remove or explicitly rename them in a future v2 after migration design. | Existing attach/get only; no updates |
| ExecutionRun | New child record for each actual human/agent/service execution attempt; owns attempt, executor, lease/fencing and run status. | Proposed only |
| ExecutionResult | Immutable child of ExecutionRun, containing normalized outcome plus exact source-record reference and digest. No copied output payload. | Proposed only |
| Output ownership | Human output remains in TaskOutputRecord; AI output remains in TIA AgentTaskResult. ExecutionResult references one source record. | Existing source records |
| TIA integration | TIA AgentTaskEnvelope/Result remains distinct. Link by exact typed references and verify task, role, full Scope, correlation and output contract. TIA's current agent contract requires Business scope. | Proposed link only |
| Event transport | EventEnvelope v2 uses Foundation typed Scope. Business ID is a derived compatibility projection, never the source of scope. v1 remains legacy Business-only. | Existing v1 only |
| Human Assignment / Review / Approval / Handoff | Remain distinct authoritative records and workflows; none is an ExecutionRun or WorkItem. | Existing |

## 2. WorkItem and TaskExecutionEnvelope

1. `TaskRecord` owns the live WorkItem lifecycle: status, assignee, due date, transition history, approval reference, version and timestamps.
2. `TaskExecutionEnvelope` is attached once to the TaskRecord and captures the immutable task requirements and exact package/contract versions.
3. Its current `status`, `assignee_ref`, `output` and `attempt` fields are historical creation-time snapshot values only. They MUST NOT be read as current lifecycle, assignment, result or attempt state. The same rule applies to reviewer/evidence state carried by the snapshot.
4. No second HumanTask or WorkItem table is created. A future envelope v2 may remove or rename snapshot-only duplicate fields, but only with an additive migration/compatibility plan after W1.

## 3. ExecutionRun

The canonical future ExecutionRun is a child of one TaskRecord and one exact TaskExecutionEnvelope snapshot. It represents one actual claim/attempt by a human, agent or service.

Required design properties:
- unique `execution_id`, `work_item_id`, `attempt_number`, `task_execution_envelope_ref` and envelope version/digest;
- exact Foundation `Scope`, correlation and idempotency keys;
- `executor_kind` = human | agent | service and `executor_principal_ref`; an optional typed executor-role reference replaces the TIA-only `agent_principal_ref` assumption;
- pinned task/service/prompt/tool/evaluation and input/output contract references;
- input contract plus immutable input digest/reference to the TaskExecutionEnvelope; do not duplicate its input payload into every run;
- run status, timestamps, deadline, lease expiry and monotonic claim/fencing generation;
- exact result reference, provider-usage reference and bounded error/warning codes where applicable.

**Concurrency invariant:** at most one active claimed/running ExecutionRun per WorkItem. Claim creation is atomic and compare-and-swap protected. A stale worker cannot commit after lease expiry, reassignment or a newer fencing generation. `attempt_number` is unique and monotonic per WorkItem. A successful run does not by itself complete the WorkItem.

## 4. ExecutionResult and payload ownership

ExecutionResult is an immutable normalized hand-back for one ExecutionRun. It contains:
- result and execution IDs plus WorkItem ID, exact Scope and correlation;
- normalized execution outcome and output-contract reference;
- a discriminated source reference to either the exact human `TaskOutputRecord` or exact TIA `AgentTaskResult`;
- the source record's version where available, canonical content digest, evidence references and validation outcome;
- warnings, assumptions, unknowns, timing and usage metadata.

It MUST NOT contain a second `output_payload`. The payload and its digest remain owned by the source record. For human work, TaskOutputRecord and its independent review workflow remain authoritative. For TIA, AgentTaskResult remains authoritative and must pass `validate_result_for_task` plus exact Group execution-link checks before hand-back. ExecutionResult is not an approval record and does not replace TaskReviewWorkflowRecord or Foundation approval.

## 5. Typed event scope

The existing EventEnvelope v1 is Business-only and remains a legacy transport contract. It cannot represent Group-only or Company-only work and must not be given a fabricated Business ID.

The future v2 contract is:
- one required Foundation `Scope` object as the sole scope authority;
- `group_id` required; `company_id` and `business_id` nullable according to Foundation Scope rules;
- optional `business_id` compatibility projection, present only when `scope.business_id` exists and exactly equal to it;
- canonical `scope_key` derived from the full hierarchy (Group, then optional Company, then optional Business), never accepted as an untrusted caller-supplied authority;
- outbox idempotency uniqueness on `(scope_key, idempotency_key)`, not Business ID alone;
- consumers authorize using the typed Scope and Foundation; they do not reconstruct it from the payload or a Business ID.

Version 1 decoding remains available for historical Business-only records. New Group/Company events require v2 and an exact verified Scope. Existing Business-only producers must be updated to pass the full Scope before emitting v2. No mixed v1/v2 scope inference or placeholder identifiers are allowed.

## 6. Relationship boundaries

- Foundation Assignment determines employment/role/scope eligibility; it is not a WorkItem or execution claim.
- TaskRecord owns WorkItem lifecycle; ExecutionRun owns one actual attempt.
- TaskOutputRecord / AgentTaskResult own output payloads.
- TaskReviewWorkflowRecord and Foundation approval own review/approval.
- HandoffRecord owns cross-department handoff.
- EventEnvelope/outbox owns delivery, not domain state.
- TIA AgentTask remains distinct; link only when its exact Business Scope equals the Group execution Scope. Group-only and Company-only work cannot be forced into today's Business-only TIA agent contract.

## 7. Formal W2-A acceptance gates (unchanged)

These decisions are a pre-freeze design direction only. Formal W2-A freeze and implementation still require:
1. accepted W1 exit evidence and the controlling Owner Phase Tracker gate;
2. exact schema/dataclass compatibility and migration/rollback plan;
3. atomic single-claim and fencing tests, including concurrent claim races;
4. expiry, retry, decline, reassignment, revocation and stale-worker rejection;
5. Group/Company/Business scope and EventEnvelope v1/v2 compatibility tests;
6. exact TIA AgentTask/AgentTaskResult link and source-digest validation;
7. human TaskOutputRecord plus independent reviewer/approval path;
8. transaction, audit, outbox, restart and recovery evidence using accepted W1 contracts;
9. exact-head Final Enterprise Batch and Project Activity Ledger.

**Hard boundary:** W0 remains ACTIVE / NOT CLOSED. W1/#521 remains OPEN / BLOCKING W2. W2 remains BLOCKED / NOT ACCEPTED. This document authorizes no runtime model, schema edit, migration, queue, dashboard publication, live assignment, provider activation, TIA production integration or deployment.
