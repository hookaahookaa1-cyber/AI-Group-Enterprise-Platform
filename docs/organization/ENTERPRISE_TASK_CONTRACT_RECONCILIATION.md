# Enterprise Task Contract Reconciliation — Group Work Items and Agent Execution

**Status:** Design reconciliation draft; no code/schema migration authorized by this document alone  
**Reviewed sources:** `src/group_operating_systems/tasks/models.py`, `src/tia/agents/contracts.py`, `src/group_foundation/models.py`, `src/ai_group_platform/contracts.py`, related task/result/event tests.

## 1. Finding

The repository currently has distinct concepts that should remain distinct:

1. **Group Work Item / Task:** the enterprise-level assignment, accountable owner, business objective, due date, review/approval lifecycle and final accepted outcome.
2. **Agent Execution Envelope:** a bounded execution request for a specific Agent role, with typed input/output contracts, exact Business scope, correlation/idempotency, deadline, attempt limit and requested capabilities.
3. **Event Envelope:** a transport/delivery contract for notifying platform consumers about state changes; it is not itself a task or agent identity.
4. **Assignment:** a workforce relationship between an employee identity, role and scope; it is not the task itself.

The existing models are not duplicates. The Group Task is the organizational work record; the TIA AgentTaskEnvelope is the execution contract. The missing part is a governed link and lifecycle between them.

## 2. Current schema comparison

| Concern | Group TaskRecord | TIA AgentTaskEnvelope | Reconciliation |
|---|---|---|---|
| Identifier | `task_id` | `task_id` | Define stable parent Work Item ID and separate execution ID/attempt ID; avoid accidental ID collision |
| Scope | Foundation Scope; Group required, Company/Business optional | Exact Group, Company and Business required | Common scope type, with policy defining minimum scope per task type |
| Requester | `created_by` | `request_id`; requester identity is not part of envelope | Add trusted requester reference to canonical Work Item; keep request ID as source/business request link |
| Assignee | `assignee_id` | `role_id` | Parent task records accountable assignee; execution envelope records assigned Agent role/principal |
| Objective | `title`, `description` | Role/input contract and input payload | Parent holds objective; child envelope holds machine-validated task-specific inputs |
| Input contract | Not explicit | `input_contract`, `input_payload` | Add versioned task-definition/input contract to parent; execution uses role-compatible schema |
| Output contract | Not explicit | `expected_output_contract` | Parent stores expected business output/acceptance contract; execution returns typed result |
| Idempotency | Not explicit in Group TaskRecord | `idempotency_key` required | Keep event/task idempotency at intake and execution boundaries; define stable keys and dedupe scope |
| Correlation | Not explicit in Group TaskRecord | `correlation_id` required | Correlation ID spans parent, child executions, events, tools and reports |
| Timing | `due_at`, created/updated strings | timezone-aware created/deadline datetimes | Standardize UTC timezone-aware timestamps and distinguish due date from execution deadline |
| Retry | Not explicit | `attempt_limit` 1–10 | Execution attempt/retry metadata belongs to child execution, not parent business task state |
| Capabilities | Not explicit | `requested_capabilities` validated against role catalogue | Parent declares required competencies/capabilities; Foundation and role policy decide authorization |
| Permission | Not in TaskRecord | Not a grant in envelope; Tool Broker checks Foundation | Permissions remain external governed records; never trust envelope or prompt as grant |
| Approval | `approval_request_id`, pending approval status | Approval occurs at tool/effect boundary via verifier | Parent approval lifecycle and action-specific tool approval are linked but not conflated |
| Lifecycle status | AssignmentStatus workflow | succeeded/failed/needs_review/blocked result status | Keep business work-item lifecycle separate from each execution result lifecycle |
| Evidence | Not explicit in TaskRecord | Result carries evidence IDs and warnings | Parent links accepted evidence/output artifacts; child result reports execution evidence |
| Versioning | Task record version/history | Contract version via named schemas, no task definition version field | Add task-definition/prompt/tool schema versions and keep record optimistic version distinct |

## 3. Existing code evidence

### Group Task
- `TaskRecord` stores task ID, scope, title, creator, description, assignee, status, due date, approval reference, record version, timestamps and transition history.
- `TaskLifecyclePolicy` enforces deterministic transitions and requires reasons for blocked/cancelled states and a verified approval outcome for completion from pending approval.
- `SQLiteTaskRepository` provides local/reference persistence, exact-scope listing, immutable scope/creator and optimistic concurrency.
- Its own module documentation says authorization must be enforced by the caller before the pure lifecycle policy is invoked.

### TIA Agent execution
- `AgentTaskEnvelope` requires exact Group/Company/Business scope, correlation and idempotency keys, role ID, typed input/output contracts, deadline and bounded attempt limit.
- The envelope validates role membership, allowed input/output contracts and requested capabilities against the TIA role catalogue.
- `AgentTaskResult` validates role/output contract, exact scope, correlation, timestamps, evidence IDs and warnings.
- `validate_result_for_task` rejects task, role, scope, correlation or output-contract mismatch.
- This contract explicitly does not execute a model, authorize a principal, grant a tool or dispatch a message.

### Event
- `EventContractRegistry` validates exact event type/schema versions, allowed fields, JSON types and payload size.
- Event delivery/idempotency is a platform concern; it must not be substituted for task-level acceptance or tool-effect authorization.

## 4. Target logical model

Keep the following entities separate:

- **TaskDefinition:** registered department/service task type, version, input/output schemas, workflow, capabilities, tool allowlist, permissions, acceptance tests and owner.
- **WorkItem:** canonical enterprise task assigned to a person/Agent; objective, requester, accountable owner, scope, priority, due date, status, dependencies, acceptance criteria and final outcome.
- **ExecutionRun:** one bounded Agent/human execution of a WorkItem; assigned principal/role, prompt/model/tool versions, input/output contract, deadline, attempt, correlation/idempotency and status.
- **ExecutionResult:** structured output, evidence, warnings, validation results, usage and completion timestamp.
- **Review/Approval:** independent review and reserved approval records with authority, scope, decision and evidence.
- **Handoff:** receiving service, artifact package, explicit accept/reject/clarification outcome and timestamps.
- **EventEnvelope:** transport notification of a state change; never the system of record for business outcome.

A WorkItem may have multiple ExecutionRuns for rework, retry or delegation. Each run must be linked to the same parent WorkItem and must not duplicate external side effects.

## 5. Target lifecycle separation

### WorkItem lifecycle
Use the existing Group lifecycle as the starting point: Draft → Assigned → Accepted → In Progress → Pending Review / Pending Approval / Blocked → Completed or Cancelled. Any additions such as Clarification Required or Rejected/Rework require explicit transition rules and migration compatibility.

### ExecutionRun lifecycle
Proposed: Created → Queued → Claimed → Running → Succeeded / Failed / Needs Review / Blocked / Cancelled / Expired. Retries create or increment a bounded execution attempt with a stable parent reference and idempotency policy.

### Review/approval lifecycle
Keep Foundation approval workflow authoritative. A review outcome is not automatically a formal approval; an approval request must bind the exact action, task, scope and relevant payload/evidence.

## 6. Required common fields and extensions

The common envelope should include:
- `work_item_id` (canonical parent).
- `execution_id` and `attempt_number` (child run).
- `task_definition_id` and `task_definition_version`.
- `department_id`, `service_id`, `task_type`.
- trusted requester, accountable owner, assignee and execution principal references.
- exact scope with policy-defined minimum level.
- objective, priority, due timestamp and execution deadline.
- input/output schema IDs and versions.
- evidence references and data classification.
- required competency/capability IDs.
- tool allowlist and permission references (not grants).
- approval policy reference.
- workflow/playbook version.
- idempotency and correlation IDs.
- event lineage and timestamps.
- acceptance criteria and reviewer.
- prompt/model/tool versions and evaluation profile.

This is a target extension list, not an instruction to add all fields to the current Group TaskRecord immediately. First produce a compatibility matrix and migration plan.

## 7. Security and authority rules

- Scope and actor identity are derived from trusted authenticated context, never from free-form task payload.
- Role capability ceilings do not create Foundation permissions.
- Foundation permission catalogue, active role mapping, scoped individual grant and Owner-reserved approval remain authoritative.
- Tool Broker reauthorizes every invocation.
- External side effects require action-specific approval and idempotency.
- A prompt may not authorize itself, grant a tool or override an approval.
- Human HR/competency data is accessed only by authorized workforce workflows; it is not copied into generic task context.
- Secrets are composition-bound aliases and JIT adapter inputs only.

## 8. Required migration and acceptance work

1. Freeze a snapshot of current Group TaskRecord, TIA AgentTaskEnvelope/Result and EventEnvelope contracts.
2. Define canonical entity relationships and identifier strategy.
3. Define scope rules for Group-only, Company and Business tasks.
4. Define task definition and service catalogue registries.
5. Define WorkItem-to-ExecutionRun link and result persistence.
6. Define lifecycle mapping without conflating business completion with execution success.
7. Define retry, deduplication and external-effect idempotency.
8. Define review/approval/handoff contracts and authority checks.
9. Add schema compatibility and migration tests.
10. Add end-to-end scenarios for task creation → assignment → Agent execution → evidence result → review/approval → accepted completion → report.
11. Test cross-scope denial, revocation, duplicate delivery, worker crash/retry and tool approval.
12. Verify latest CI for the full integrated batch before marking Tested.

## 9. Explicit non-decisions

This document does not:
- Choose a production database, broker or workflow vendor.
- Replace existing task or agent contracts.
- Decide that every task must have a Company and Business scope; scope minimum depends on the task definition.
- Change the approved organizational structure or employee count.
- Grant permissions or approve external actions.
- Authorize production deployment or resumption of TIA feature work.

## 10. Acceptance gate

The reconciliation is complete when WorkItem, ExecutionRun, TaskDefinition, Result, Review/Approval, Handoff and Event are separately modeled; current schemas have a backward-compatible migration plan; role and Foundation authorization remain authoritative; representative cross-department execution tests pass; and Owner accepts the resulting enterprise task contract.


## 11. Proposed schema artifacts

The first proposed machine-readable contracts are:
- `docs/schemas/proposed/work_item.schema.json`
- `docs/schemas/proposed/execution_run.schema.json`
- `docs/schemas/proposed/execution_result.schema.json`
- `docs/schemas/proposed/task_definition.schema.json`
- `docs/schemas/proposed/prompt_package.schema.json`
- `docs/schemas/proposed/tool_manifest.schema.json`
- `docs/schemas/proposed/evaluation_suite.schema.json`

All seven files passed JSON parsing validation. This is syntax validation only, not full JSON Schema meta-validation, cross-schema reference validation, runtime compatibility or acceptance. The schemas remain proposed until reviewed against current dataclasses, event contracts, Foundation permission records and migrations.


## 12. Shared Human Task Request — DEC-GROUP-008 extension

A task suitable for either the Owner/President or Vice President remains one canonical Group WorkItem. It is published to both eligible human dashboards as one shared request, not copied into two independent task records. Eligibility is determined from trusted human principal identity, active role/assignment, task scope, verified competency/qualification, authority restrictions, availability and any task-specific safety/privacy constraints.

The job description is represented by the versioned TaskDefinition and the WorkItem's objective, context, scope, requester, due date, priority, prerequisites, expected deliverables/evidence and acceptance criteria. It must not carry credentials or infer spending, signature, transaction-approval or publication authority.

The shared audience is a recipient/eligibility view, not two assignees. The first eligible human acceptance atomically claims one bounded **ExecutionRun** against the parent WorkItem. The winning run binds the actual human principal, role/assignment, scope, task-definition version, deadline, attempt, correlation/idempotency identity and evidence/output contract. The competing dashboard view must reflect the claim. A unique active claim is required unless explicit parallel execution is part of the TaskDefinition. Expiry, decline, requeue, reassignment and stale-claim recovery must be deterministic and audited.

Keep the lifecycles separate:
- WorkItem lifecycle represents the business task and accepted outcome.
- ExecutionRun lifecycle represents the bounded human/Agent attempt and its claim/execution state.
- ExecutionResult represents submitted deliverables, evidence, warnings and validation results.
- Assignment remains the employee/role/scope relationship; it is not a task or a claim.
- EventEnvelope/notifications deliver state changes; they are not the task system of record.
- Review/Approval remains separate and authoritative for any action requiring approval.

After a human submits the result, the responsible department validates the ExecutionResult against the WorkItem's acceptance criteria. It may request rework or clarification; only an accepted result advances the parent workflow and resumes the originating AI process. A successful human execution does not imply that a related payment, contract, legal commitment, public publication or other external side effect is approved.

**Social-page example:** Marketing prepares the company identity, page name, copy, assets and setup instructions in the TaskDefinition/WorkItem. If initial page creation requires a human, the one WorkItem is visible to both eligible humans. One claims an ExecutionRun, creates the page and submits its URL/evidence. Marketing validates company/page identity and resumes the remaining setup workflow.

This is a design extension only. Before implementation, freeze the current TaskRecord, AgentTaskEnvelope/Result and EventEnvelope contracts; define backward-compatible relationships and migration; preserve Foundation authorization; and add concurrent-claim, duplicate, expiry, reassignment, evidence-validation and workflow-resumption tests. Do not create a separate HumanTask entity, second task database or parallel status model merely to support shared visibility.


## 13. Current-main W2-A contract freeze reconciliation — 2026-12-13

Current source confirms the Group TaskRecord, attached immutable TaskExecutionEnvelope, DepartmentCapabilityCatalog and package binder, TaskOutputRecord, TaskReviewWorkflowRecord and HandoffRecord are separate existing components. TIA AgentTaskEnvelope/AgentTaskResult and platform EventEnvelope are also separate contracts. The contract relationship and exact source fields are mapped in `docs/implementation/W2_A_CONTRACT_FREEZE_CURRENT_MAIN_RECONCILIATION_2026-12-13.md`.

Preflight recommendation: retain TaskRecord as the single WorkItem system of record; treat TaskExecutionEnvelope as an immutable creation-time requirements snapshot; add ExecutionRun and ExecutionResult as new child contracts only after W1 acceptance; link TIA AgentTaskResult and TaskOutputRecord by exact typed references/digests rather than duplicate payloads; keep Assignment, Review/Approval, Handoff and Event delivery separate. The current TaskExecutionContractRepository has attach/get only and no update method, so duplicated envelope status/assignee/output/attempt fields are not a second live state machine. Proposed ExecutionRun/ExecutionResult JSON schemas are docs-only and have no runtime models. EventEnvelope currently requires Business ID; Group-only/Company event scope remains a W2 design requirement. W2 remains BLOCKED / NOT ACCEPTED; no runtime/schema change is included.


## 14. W2-A conditional contract freeze decision — 2026-12-13

ARCH-W2A-C-001 selects the canonical WorkItem/Execution contract direction without authorizing implementation: TaskRecord remains the WorkItem system of record; TaskExecutionEnvelope v1 is an immutable creation snapshot; ExecutionRun is per attempt; ExecutionResult references canonical output records by exact version/digest; Assignment, Review/Approval and Handoff remain separate; EventEnvelope v1 remains Business-only with a typed-Scope v2 required for Group/Company transport; TIA AgentTask remains Business-only. The full field semantics and invariants are in `docs/architecture/ARCH_W2A_CONDITIONAL_CONTRACT_FREEZE_DECISION_2026-12-13.md`. W1/#521 remains OPEN / BLOCKING W2; no runtime/schema/migration/queue/live assignment is authorized.


### Payload ownership source correction — ARCH-W2A-C-002 (2026-12-13)

The current TaskOutputRecord repository stores one current row per task and updates record_json on save without enforcing payload immutability. TIA AgentTaskStore stores one result_json slot per task; attempt events are append-only but result payload history is not. They are current workflow projections, not immutable historical content archives. W2 v2 therefore requires immutable content-addressed ExecutionArtifact records as the sole payload owner. ExecutionResult stores artifact refs/digests only; TaskOutputRecord v2 and AgentTaskResult v2 reference artifacts; ExecutionRun pins input ref/digest and stores no input_payload. The physical content store and its retention/backup/failure domain remain Owner/D04 decisions. No implementation is authorized before W1/Owner gate.
