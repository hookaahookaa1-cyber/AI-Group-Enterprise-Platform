# AI Group W2-A — delegated pre-freeze contract decisions

**Date:** 13 December 2026  
**Status:** PRE-FREEZE DESIGN DECISIONS RECORDED — W2 ENTRY STILL BLOCKED / NOT ACCEPTED  
**Authority:** Delegated engineering decision-surrogate under `TIA-DEC-2026-12-10-01`. This is not the controlling Owner gate, formal W2 acceptance, independent Architecture/Security review or production authorization.  
**Baseline:** current-main W2-A architecture decisions ARCH-W2A-C-001/C-002, reconciled after PR #1476. Earlier delegated wording below is superseded where it conflicts with those decisions.  
**Source reconciliation:** `W2_A_CONTRACT_FREEZE_CURRENT_MAIN_RECONCILIATION_2026-12-13.md`.

## 1. Decision summary

| Concern | Delegated technical decision | Runtime status |
|---|---|---|
| WorkItem system of record | Group `TaskRecord` remains the sole WorkItem lifecycle authority; `work_item_id` is an alias of `task_id`. | Existing |
| TaskExecutionEnvelope | Retain v1 as an immutable creation-time requirements snapshot attached once to TaskRecord. Duplicated status/assignee/output/attempt fields are snapshot-only, never live state. Remove or explicitly rename them in a future v2 after migration design. | Existing attach/get only; no updates |
| ExecutionRun | New child record for each actual human/agent execution attempt; owns attempt, authenticated executor, lease/fencing and run status. A service executor requires a separately approved class. | Proposed only |
| ExecutionResult | Immutable child of ExecutionRun, containing normalized outcome, immutable ExecutionArtifact ID/digest references and source workflow-record kind/ID/version as provenance. No copied output payload. | Proposed only |
| Output ownership | New immutable content-addressed ExecutionArtifact is the sole W2 v2 payload owner. TaskOutputRecord and TIA AgentTaskResult remain current workflow projections that reference artifact IDs/digests in v2. | Proposed only |
| TIA integration | TIA AgentTaskEnvelope/Result remains distinct. Link by exact typed references and verify task, role, full Scope, correlation and output contract. TIA's current agent contract requires Business scope. | Proposed link only |
| Event transport | EventEnvelope v2 uses Foundation typed Scope. Business ID is a derived compatibility projection, never the source of scope. v1 remains legacy Business-only. | Existing v1 only |
| Human Assignment / Review / Approval / Handoff | Remain distinct authoritative records and workflows; none is an ExecutionRun or WorkItem. | Existing |

## 2. WorkItem and TaskExecutionEnvelope

1. `TaskRecord` owns the live WorkItem lifecycle: status, assignee, due date, transition history, approval reference, version and timestamps.
2. New TaskExecutionEnvelope v1 records start `DRAFT`, unassigned, `attempt=1`, and `output=None`; `due_at` is a creation-time snapshot equal to TaskRecord.due_at. The remaining numbered rules below describe the immutable snapshot, not live state.
3. `TaskExecutionEnvelope` is attached once to the TaskRecord and captures the immutable task requirements and exact package/contract versions.
4. Its current `status`, `assignee_ref`, `output` and `attempt` fields are historical creation-time snapshot values only. They MUST NOT be read as current lifecycle, assignment, result or attempt state. The same rule applies to reviewer/evidence state carried by the snapshot.
5. No second HumanTask or WorkItem table is created. A future envelope v2 may remove or rename snapshot-only duplicate fields, but only with an additive migration/compatibility plan after W1.

## 3. ExecutionRun

The canonical future ExecutionRun is a child of one TaskRecord and one exact TaskExecutionEnvelope snapshot. It represents one actual claim/attempt by a human or agent. A service executor is not in the accepted class set and requires a separate decision.

Required design properties:
- unique `execution_id`, `work_item_id`, `attempt_number`, `task_execution_envelope_ref` and envelope version/digest;
- exact Foundation `Scope`, correlation and idempotency keys;
- `executor_kind` = human | agent and an authenticated `executor_principal_ref`; a service executor requires a separately approved executor class. Human employee and agent workload identities remain distinct;
- pinned task/service/prompt/tool/evaluation and input/output contract references;
- input contract plus immutable input digest/reference to the TaskExecutionEnvelope; do not duplicate its input payload into every run;
- run status, timestamps, deadline, lease expiry and monotonic claim/fencing generation;
- exact result reference, provider-usage reference and bounded error/warning codes where applicable.

**Run status vocabulary:** `created`, `queued`, `claimed`, `running`, `succeeded`, `failed`, `needs_review`, `blocked`, `cancelled`, `expired`. The active set is `created`, `queued`, `claimed`, `running`.

**Concurrency invariant:** at most one active ExecutionRun per WorkItem. Claim creation is atomic and compare-and-swap protected. A stale executor cannot commit after lease expiry, reassignment or a newer fencing generation. `attempt_number` is unique and monotonic per WorkItem. A successful run does not by itself complete the WorkItem.

## 4. ExecutionResult and payload ownership

ExecutionArtifact is the sole immutable W2 v2 payload owner. It is a child of one ExecutionRun and contains:
- artifact, run and WorkItem IDs plus exact Foundation Scope;
- output-contract reference/version;
- opaque immutable content reference and exact lowercase SHA-256 digest;
- only the content length/media/schema metadata required by the output contract;
- trusted creator principal and UTC creation time;
- source workflow record kind/ID/version as provenance, not as a second payload store.

The physical content store, encryption, key custody, retention, backup/restore and failure domain remain Owner/D04 decisions. No provider or physical topology is selected here.

ExecutionResult is one immutable normalized hand-back for one ExecutionRun. Its closed status vocabulary is `succeeded`, `failed`, `needs_review`, `blocked`, `partial`. It contains:
- result/run/WorkItem IDs, exact Scope, executor reference and normalized result status;
- output-contract reference and a tuple of ExecutionArtifact IDs/digests;
- source workflow record kind/ID/version as provenance;
- evidence references, warnings, assumptions, unknowns, validation outcomes, timing and usage metadata.

It MUST NOT contain `output_payload` or copied content bytes. TaskOutputRecord remains the human current-output/review projection; TIA AgentTaskResult remains the TIA current-result/status projection. Future TaskOutputRecord v2 and AgentTaskResult v2 reference immutable ExecutionArtifact IDs/digests; existing v1 payloads remain compatibility data until a separately accepted migration. A succeeded or partial result must reference one or more validated artifacts; failed/blocked runs may have none. Multiple outputs create multiple artifacts. ExecutionResult is not an approval record and does not replace TaskReviewWorkflowRecord or Foundation approval.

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
- ExecutionArtifact owns immutable output payloads; TaskOutputRecord / AgentTaskResult remain workflow projections and reference artifacts in v2.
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
6. exact TIA AgentTask/AgentTaskResult provenance link plus immutable ExecutionArtifact reference/digest validation;
7. human TaskOutputRecord plus independent reviewer/approval path;
8. transaction, audit, outbox, restart and recovery evidence using accepted W1 contracts;
9. exact-head Final Enterprise Batch and Project Activity Ledger.

**Hard boundary:** W0 remains ACTIVE / NOT CLOSED. W1/#521 remains OPEN / BLOCKING W2. W2 remains BLOCKED / NOT ACCEPTED. This document authorizes no runtime model, schema edit, migration, queue, dashboard publication, live assignment, provider activation, TIA production integration or deployment.
