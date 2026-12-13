# W2 entry preflight — canonical execution and shared services

**Date:** 2026-12-13  
**Status:** PREPARED FOR ENTRY ONLY — W2 NOT STARTED / NOT ACCEPTED  
**Authority:** Master Execution Plan, AI Group Engine Completion Program, Implementation Dependency Map, DEC-GROUP-008 and current PHASE_TRACKER.  
**Purpose:** remove avoidable design/repository discovery delay after W1 is accepted; this document does not waive or satisfy any gate.

## 1. Entry gate

W2 implementation begins only after W1 exit evidence is accepted. Current status remains:

- W0 — ACTIVE / NOT CLOSED.
- W1 — OPEN; Issue #521 is the explicit blocker to W2.
- W2 — BLOCKED / NOT ACCEPTED.
- W3–W7 — NOT ACCEPTED.

The current W1 exit package still requires accepted stable identity and exact-scope authorization; permission/Owner-reserved authority and separation-of-duties controls; secret/workload identity and revocation; immutable audit identity and source-to-sink mapping; transaction ownership, append/commit acknowledgement and recovery; D01 exception/UNKNOWN handling; D04 metadata minimization; D05 policy/producer mapping; Architecture/Security and independent assurance; and the required Owner gate acceptance.

No W2 code, schema, migration, runtime composition, production queue, human dashboard publication or live assignment is started by this preflight.

## 2. W2 target contract

Follow the W2 scope in the Master Execution Plan and preserve the current domain distinctions:

1. Reconcile Group `TaskRecord` / WorkItem with Group `TaskExecutionEnvelope`, TIA `AgentTaskEnvelope/AgentTaskResult` and `EventEnvelope` through explicit typed links/adapters.
2. Define one canonical relationship among WorkItem, ExecutionRun and ExecutionResult. Business task completion, child execution success, assignment, handoff and review remain separate lifecycles.
3. Complete service catalogue and accountable service ownership; task definitions are versioned and reference approved prompts, tools and evaluation suites.
4. Complete task intake, decomposition, prerequisites/dependencies, scheduling, handoff acceptance/rejection, review, escalation, closure and exception linkage.
5. Integrate workforce eligibility, competency, availability and capacity. Human and AI execution principals remain distinct.
6. Implement DEC-GROUP-008 shared human task publication: one WorkItem appears on both eligible human dashboards; exactly one atomic claim creates the accountable ExecutionRun; the other dashboard reflects the claim; expiry/decline/requeue/reassignment and stale-claim recovery are deterministic; evidence hand-back is validated before the originating AI workflow resumes.
7. Complete permission-aware evidence/document/knowledge retrieval and lifecycle.
8. Integrate approval, audit and operational exceptions using accepted W1 contracts.
9. Bind versioned PromptPackage, ToolManifest, model/provider policy and EvaluationSuite to task definitions and ExecutionRuns.
10. Provide reporting/KPI/cost/usage read models and internal communications adapters without replacing task/decision systems of record.

## 3. Existing assets to reuse — not acceptance evidence

| Capability | Existing repository assets | Reconciliation needed in W2 |
|---|---|---|
| Group task lifecycle | `src/group_operating_systems/tasks/models.py`, `lifecycle.py`, `lifecycle_application.py`, `application.py` | Canonical WorkItem linkage, task decomposition/dependency model, versioned definition binding and execution/result relationships |
| Group execution contract | `src/group_operating_systems/tasks/contracts.py`, `sqlite_execution_contracts.py` | Explicit ExecutionRun/ExecutionResult linkage, compatibility/migration plan and event correlation |
| Department service/task catalogue | `src/group_operating_systems/catalog/models.py`, `catalog.py`, `task_binding.py` | Accountable ownership, service catalogue completeness, approved task/prompt/tool/evaluation binding and version refresh |
| TIA agent execution | `src/tia/agents/contracts.py`, `task_store.py`, `execution.py`, `foundation_authorizer.py` and worker modules | Keep AgentTaskEnvelope/Result separate; link through explicit execution references; reuse reference worker without creating a second Group queue |
| Workforce | `src/group_operating_systems/hr/`, `workforce/`, task assignment and fit services | Live exact-scope eligibility/capacity; two-human shared audience and atomic claim; expiry/reassignment and evidence return |
| Dashboards | `src/group_operating_systems/mobile/dashboard.py` and operations query services | One authorized shared WorkItem projection to both eligible human principals; no duplicate task records |
| Evidence/knowledge | Foundation evidence and `src/group_operating_systems/knowledge/` | Permission-aware retrieval, version/provenance/retention and task-linked evidence acceptance |
| Events/runtime | `src/ai_group_platform/events.py` and existing runtime/outbox/worker/health modules | Accepted W1 event/ack/idempotency/recovery contracts, canonical links and queue/worker ownership |

These are source-presence references only. They do not prove complete integration, production deployment, active identity/grants, dashboard delivery or operational acceptance.

## 4. First W2 implementation batches after gate acceptance

The following dependency order is prepared, not authorized to start:

**W2-A — Contract freeze and relationship model**
- Snapshot exact Group TaskRecord, TaskExecutionEnvelope, TIA AgentTaskEnvelope/Result and EventEnvelope fields/versions.
- Specify WorkItem → ExecutionRun → ExecutionResult links, idempotency/correlation, scope, requester, accountable owner, task-definition version and acceptance/evidence contracts.
- Use immutable content-addressed ExecutionArtifact as the sole W2 v2 payload owner; ExecutionResult stores artifact IDs/digests and source workflow-record provenance only. TaskOutputRecord v2 and AgentTaskResult v2 reference artifacts; existing v1 payloads remain compatibility data.
- Keep ExecutionRun executor_kind bounded to human/agent until a separate service-executor decision; enforce the active-run uniqueness/fencing and closed status vocabularies in ARCH-W2A-C-001.
- Define additive compatibility/migration strategy; do not collapse lifecycles or status enums.

**W2-B — Service/task catalogue binding**
- Complete accountable service ownership and versioned task definitions.
- Bind exact approved prompt/tool/evaluation references and permission requirements.
- Fail closed on stale versions, missing ownership or unapproved packages.

**W2-C — Shared lifecycle and workforce**
- Integrate intake, dependencies, schedule, handoff/review/escalation/closure.
- Implement one shared human WorkItem audience and atomic claim to one ExecutionRun.
- Prove duplicate-claim race, expiry, decline, reassignment, revoked authority and evidence hand-back.

**W2-D — Evidence, event, exception and read models**
- Integrate evidence/knowledge access and approval/review.
- Use accepted W1 event/append/ack/UNKNOWN/recovery semantics.
- Build permission-aware operational and usage/cost projections; communications remain adapters.

**W2-E — Integrated acceptance**
- Exercise cross-department and human/AI scenarios with duplicate, denial, stale authorization, outage, ambiguous effect, retry, recovery and evidence validation.
- Keep W3 departmental P0 and W5 cross-department acceptance as later gates.

## 5. Hard exclusions

- No parallel HumanTask system, duplicate task engine, duplicate audit ledger, duplicate evidence master or duplicate service catalogue.
- No collapse of TaskRecord, ExecutionRun, AgentTask, Assignment, Review/Approval, Handoff or Event lifecycles.
- No automatic agent/human assignment, external publication, signature, legal/financial approval, spending or provider activation without the applicable authority.
- No production queue/executor/provider, paid usage, credentials, deployment or cutover from this preflight.
- No TIA production integration before accepted W7.

## 6. Gate decision

**Decision:** W2 preflight prepared; W2 remains BLOCKED / NOT ACCEPTED. Do not open W2 implementation PRs, migrate task records, or activate runtime until W1/#521 exit evidence is accepted and the controlling phase tracker is updated by the authorized Owner gate.


## 7. Current-main W1 evidence delta and W2-A contract freeze preflight — 2026-12-13

W1 evidence has advanced but the entry gate is unchanged:
- PR #1460 merged the D05 EC-02 11-row matrix; all 11 rows remain UNKNOWN / NOT_PROVABLE.
- PR #1462 merged the bounded EC-02 event-envelope validator and D02/D04 source decisions. R1/R2 are accepted with bounds for the synchronous EC-02 source only; R8 is bounded only for direct Foundation-bound paths. Injected caller bindings, global requirements and D01 durable gap visibility remain open.
- PR #1463 selected D01-W1-EC02-004 as the logical incident/application design direction for denial gaps, including SYSTEM_UNRESOLVED_TARGET for FND-003. It is design-only; no durable path is activated because current incident/outbox shares the Foundation SQLite connection and trusted system-scope create APIs are absent.

The detailed W2-A source snapshot and recommendation are now in `docs/implementation/W2_A_CONTRACT_FREEZE_CURRENT_MAIN_RECONCILIATION_2026-12-13.md`. Key recommendation: retain Group `TaskRecord` as the single WorkItem system of record; treat its attached `TaskExecutionEnvelope` as an immutable creation-time contract snapshot; add `ExecutionRun` and `ExecutionResult` only as new child records after W1; keep TIA AgentTask, TaskOutputRecord, Review/Approval, Handoff, Assignment and EventEnvelope distinct and linked by typed references. The proposed ExecutionRun/ExecutionResult schemas remain documentation-only and have no runtime models.

The earlier preflight conflicts have since received conditional architecture decisions:
- ARCH-W2A-C-001 freezes TaskExecutionEnvelope v1 as an immutable creation-time snapshot (DRAFT, unassigned, attempt=1, output=None for new records), TaskRecord as the sole WorkItem lifecycle record, one ExecutionRun per attempt, separate Assignment/Review/Approval/Handoff, and a typed-Scope EventEnvelope v2 while v1 remains Business-only.
- ARCH-W2A-C-002 corrects payload ownership: TaskOutputRecord and TIA AgentTaskResult are current workflow projections, not immutable historical payload stores. ExecutionArtifact is the sole immutable content-addressed W2 v2 payload owner; ExecutionResult stores artifact IDs/digests plus source workflow-record provenance only; future TaskOutputRecord v2 and AgentTaskResult v2 reference artifacts. ExecutionRun pins the input reference/digest and stores no duplicate input_payload.
- ExecutionRun executor_kind is currently bounded to human or agent; service execution needs a separately approved class. TIA AgentTask remains Business-only and cannot receive Group/Company-only work by fabricating Business scope.
- The physical content store, encryption, key custody, retention, backup/restore and failure domain remain Owner/D04 decisions.

These decisions resolve the design conflicts for preflight only. They do not accept W2 or authorize runtime/schema/migration/queue/dashboard/live assignment/provider/deployment.

**Gate remains:** W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2 BLOCKED / NOT ACCEPTED. No W2 code/schema/migration/runtime/queue/dashboard/live assignment begins before W1 exit acceptance and the authorized Owner gate.


## Delegated pre-freeze design update — 13 December 2026

See `W2_A_DELEGATED_PRE_FREEZE_DECISIONS_2026-12-13.md` for the delegated design record, now reconciled to ARCH-W2A-C-001/C-002: human/agent ExecutionRun, immutable ExecutionArtifact payload ownership, artifact-reference/digest ExecutionResult, and typed EventEnvelope v2 Scope. This resolves the engineering direction for pre-freeze planning only. It does not change the W1 gate or authorize W2 runtime/schema/migration work.


## 8. Conditional W2-A contract and payload ownership decisions — 2026-12-13

ARCH-W2A-C-001 selects one TaskRecord/WorkItem, immutable TaskExecutionEnvelope v1 snapshot, per-attempt ExecutionRun, pointer/digest ExecutionResult, separate Assignment/Review/Handoff and typed-Scope EventEnvelope v2 while v1 remains Business-only. ARCH-W2A-C-002 corrects the source ownership model: TaskOutputRecord and TIA AgentTaskResult are mutable/current workflow projections, not immutable historical payload stores. W2 v2 requires immutable content-addressed ExecutionArtifact as the sole payload owner; ExecutionResult stores artifact refs/digests only; TaskOutputRecord v2 and AgentTaskResult v2 reference artifacts; ExecutionRun pins input ref/digest and stores no input_payload. These are conditional pre-freeze decisions only. W1/#521 remains OPEN / BLOCKING W2; no runtime/schema/migration/queue/live assignment starts.
