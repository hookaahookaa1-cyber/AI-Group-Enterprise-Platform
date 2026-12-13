# ARCH-W2A-C-002 — immutable execution artifact and payload ownership

**Date:** 2026-12-13  
**Status:** APPROVE-WITH-CONDITIONS — logical data ownership only; implementation remains W1-gated  
**Authority:** Temporary Architecture/Platform decision-surrogate under DEC-GROUP-008, DEC-GROUP-003 and Issue #510  
**Source basis:** `TaskOutputRecord` / `SQLiteTaskOutputRepository` and TIA `AgentTaskResult` / `SQLiteAgentTaskStore` current-main source  
**Related:** ARCH-W2A-C-001; W1/#521

## 1. Source correction

The current source records are not immutable historical payload stores:

- `TaskOutputRecord` is a frozen dataclass, but `SQLiteTaskOutputRepository` stores one row per `task_id`; `save()` updates `record_json` and does not enforce payload/content-digest immutability. A prior output version is not independently addressable from that table.
- TIA `AgentTaskResult` is a frozen contract, but `SQLiteAgentTaskStore` stores one `result_json` slot per task row. Attempt events are append-only; result payload history is not.
- Therefore an ExecutionResult pointer to TaskOutputRecord or AgentTaskResult alone does not preserve immutable per-run output history.

This corrects the broad "immutable/versioned output record" characterization in earlier W2-A preflight notes. Those records are versioned workflow/current-state records, not immutable artifact archives.

## 2. Decision — one immutable content owner

Introduce a provider-neutral **ExecutionArtifact** contract as the sole canonical payload owner for W2 v2 execution outputs.

Each artifact is an immutable child of one ExecutionRun and contains:
- `artifact_id`, `run_id`, `task_id`, exact Foundation Scope;
- output contract reference/version;
- opaque immutable `content_ref` and exact lowercase SHA-256 `content_digest`;
- content length/media/schema metadata only where required by the output contract;
- created-at UTC and trusted creator principal reference;
- source workflow record kind/ID/version as a provenance link, not a second payload copy.

The content store must be content-addressed or otherwise immutable, verify the digest on every read, reject overwrite under an existing artifact ID/digest, and preserve exact scope. The physical store, encryption, key custody, retention, backup/restore and failure domain remain Owner/D04 decisions.

## 3. ExecutionResult and workflow projections

- ExecutionResult remains one immutable normalized result per ExecutionRun and stores status, run/task IDs, exact Scope, executor reference, validation/evidence/warning metadata and a tuple of ExecutionArtifact IDs/digests. It stores no `output_payload`.
- TaskOutputRecord remains the human workflow/current-output projection and review state. Future v2 stores artifact references/digests rather than inline payload; existing v1 payload fields remain compatibility data until a separately accepted migration.
- TIA AgentTaskResult remains the TIA task-result/status projection. Future v2 stores artifact references/digests rather than inline payload; existing v1 payload fields remain compatibility data until a separately accepted migration.
- A source record ID/version is retained as provenance and workflow linkage, but it is not treated as immutable content history.
- Multiple artifacts from one run are represented by multiple ExecutionArtifact child records, not by copying payloads into ExecutionResult.

## 4. Input ownership

ExecutionRun must not copy the full input payload from TaskExecutionEnvelope or TIA AgentTaskEnvelope. It pins the exact envelope/task version, input contract reference and canonical input digest/reference. The immutable TaskExecutionEnvelope remains the Group creation-time input snapshot; the TIA task store remains the TIA task execution input source. No duplicate `input_payload` is added to ExecutionRun v2.

## 5. Migration and compatibility

- Existing v1 TaskOutputRecord and AgentTaskResult payloads remain readable and are not rewritten by this decision.
- New W2 v2 writes create immutable ExecutionArtifact records first, then update the current workflow projection with artifact references under one accepted Unit of Work.
- A failed projection update may leave an unreferenced artifact; it must be discoverable by a bounded reconciliation process and must not cause a duplicate payload write.
- Historical output is never overwritten or deleted as part of a retry. New attempts create new ExecutionRun and artifact IDs.
- No content-store provider or database is selected; no schema, runtime or production implementation is authorized before W1 exit and Owner gate.

## 6. Hard gate

W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2 remains BLOCKED / NOT ACCEPTED. This decision resolves payload ownership only. It does not authorize an artifact store, migrations, content upload, provider, TIA production integration or deployment.
