# W1 D02 EC-07 — Exact Task Binding, Output & Company Factory Source Mapping

**Date:** 2026-12-07  
**Status:** CURRENT-SOURCE MAPPING / TECHNICAL BLOCKERS — NOT ACCEPTED CONTRACT  
**Source baseline:** PR #1067 head `7da0671765c68409ae7715687afaaac9754c737f`  
**Policy authority:** D05-W1-EC07-001 — APPROVE-WITH-CONDITIONS, bounded policy-class boundary only  
**Related:** D05-W1-EC03-002; EC-02 permission/authority; EC-03 approval; EC-06 registry; EC-10 Group Tool execution/witness; D01 operations; D04 records/provenance; Architecture/Security; AD-040.

> This mapping records exact inspected source behavior. It does not approve task dispatch, task execution, workforce assignment, identity creation, permission grants, systems deployment, external triggers, spending, legal formation, launch, new APIs/schemas, an audit sink, a provider, or production operation.

## 1. Exact D05 boundary

D05-W1-EC07-001 approves only these bounded actions:

| Producer family | Exact actions |
|---|---|
| Venture task-package binding | `venture.task_binding.proposed`, `venture.task_binding.reviewed`, `venture.task_binding.read`, `venture.task_binding.list` |
| Task output | `output.submit`, `output.submit.replay`, `output.review_queue.read`, `output.review.accepted`, `output.review.rejected` |
| Company Factory operations | `company_factory.provision`, `company_factory.workforce_fit.assess`, `company_factory.workforce_preparation.create` |

Do not widen to blanket `venture.*`, `output.*`, or `company_factory.*`.

Cross-class separation:
- Catalog approval case/event workflow and `company_factory.owner_decision.create`: EC-03.
- `registry.create.*` and `registry.owner_write.*`: EC-06.
- Permission grants/mappings/authority and authorization outcomes: EC-02.
- Group Tool execution and witness: separate source and EC-10.
- Task binding proposal/review is not task execution. Company Factory provisioning is not legal formation, workforce assignment, permission grant, deployment or launch.

## 2. Venture task-package binding

**Source:** `src/group_operating_systems/strategy/venture_task_binding_application.py`.

### 2.1 Proposal — `venture.task_binding.proposed`

- Trusted input type: `TrustedRequestContext`; the service invokes Foundation `check_scope_access_as` with explicit create permission and exact Foundation `Scope`.
- It resolves the source plan and work package, resolves the active preparer through the explicit authority resolver, builds draft preview/readiness, resolves department catalog + package snapshot resolver, and validates mappings/dependency references.
- Proposal persistence and Foundation AuditEvent append run in the same Foundation repository transaction and one SQLite connection shared by Foundation, plan and binding repositories.
- Event: actor is `context.principal.employee_id`; resource `venture_task_binding` / generated binding ID; scope is composite `group:{id}|company:{id or -}|business:{id or -}`; outcome `proposed`; event ID uses random UUID.
- The immutable proposal stores package ref/fingerprint, source work package, scope, rationale, deliverable/evidence mappings, dependency binding refs, proposed-by principal ID, timestamp and proposal fingerprint. It does not create or activate a task.

### 2.2 Independent review — `venture.task_binding.reviewed`

- Requires explicit Foundation review permission and authority-resolver match to an independent reviewer distinct from the preparer.
- Re-evaluates source plan, current catalog/package snapshot and dependency proposals/reviews before constructing a review bound to the proposal fingerprint.
- One review per binding is enforced by primary/unique key. Proposal and review persistence plus Foundation AuditEvent append share the Foundation transaction.
- Event actor is employee ID; resource is the binding; scope is the same composite Scope string; outcome is review outcome (approved/rejected); event reason currently carries review rationale.
- Preserve reviewer principal ID in the review record separately from event actor employee ID. Do not copy detailed rationale into a future witness envelope without D04-approved minimization; D04's general reason exclusion applies to witness metadata by default.

### 2.3 Read/list — `venture.task_binding.read` / `venture.task_binding.list`

- Both require explicit Foundation read permission for the resolved plan/proposal scope.
- Both append Foundation AuditEvent in a repository transaction before returning the requested data.
- Read event resource is `venture_task_binding` / binding ID; list event resource is `venture_evaluation_plan` / plan ID. Actor employee ID; composite scope; outcome `read`; random UUID event IDs.
- Read/list events are access evidence, not binding approval, task execution, or completeness proof for a broader history.
- The list implementation currently reads all matching plan proposals ordered by source package and binding ID; no bounded cursor/snapshot is provided by this action. Do not interpret it as a complete cross-source event-history enumeration.

### 2.4 Atomicity and gaps

Inspected tests in `tests/test_venture_task_binding_application.py` characterize explicit Foundation create/read/review permissions, preparer and independent reviewer resolution, dependencies, one-review-only, same-connection construction, and rollback of proposal/review rows when the Foundation audit append raises. The test Foundation repository is a purpose-built SQLite fake; tests were inspected, not run.

Remaining gaps:
1. No lost-commit-acknowledgement/process-crash/reopen matrix for proposal and review writes.
2. Production composition root and actual authority resolver identity freshness/session semantics need end-to-end verification.
3. Dynamic catalog/provider source freshness and package snapshot resolution must be proven at actual runtime composition.
4. Read/list append failure and concurrent changes need explicit result-preservation and transaction tests.
5. Correlation ID is not supplied in the inspected binding AuditEvent constructors; do not infer a correlation value from UUID or plan ID.

## 3. Task output lifecycle

**Source:** `src/group_operating_systems/tasks/outputs.py`.

### 3.1 Storage and identity model

- `TaskOutputApplicationService` requires trusted context verification, scoped Foundation authorization, package binder, task/contract/output repositories, contract validator, evidence source, injected `TaskOutputAuditSink`, transaction context and explicit submit/review permission refs.
- Constructor enforces task, contract and output repositories share the exact SQLite connection. `SQLiteTaskOutputRepository` is a caller-transaction-bound reference store with one current output per task, unique idempotency key, version/status/scope columns and immutable payload digest/evidence references.
- Output record binds task ID, exact Group/Company/Business Scope, output contract, canonical JSON payload + SHA-256, evidence refs, idempotency key, submitter principal + employee IDs, timestamps and version. Review binds reviewer principal + employee IDs, timestamp, outcome and reason.
- The payload is persisted in the task-output repository; the audit interface is designed to receive payload-free event metadata only.

### 3.2 Submit — `output.submit`

- Verify trusted request context, resolve task scope, require explicit submit permission for that scope.
- Inside the caller transaction, re-read task and expected version/status; only the assigned workforce employee can submit while task is IN_PROGRESS.
- Bind task execution envelope/package; validate output contract; verify evidence refs are integrity-verified and bound to exact task/scope.
- First submission creates version 1; a new version is allowed only after previous output is REJECTED and task returns to IN_PROGRESS.
- Event passed to sink: principal ID, employee ID, task ID, Scope, correlation ID, output version, action, content digest and evidence count. No raw output payload or evidence bytes.

### 3.3 Idempotent replay — `output.submit.replay`

- Existing output with the same idempotency key is returned only when both content digest and evidence refs exactly match.
- Reuse of same key with changed digest or evidence refs raises conflict.
- Replay emits a distinct `output.submit.replay` sink event for the existing version; it does not create another output record.
- The sink call occurs inside the same `transaction_context` scope as the output repository work. But because the sink is an arbitrary injected Protocol, shared connection/atomic commit/durability are not enforced by the constructor.

### 3.4 Review queue — `output.review_queue.read`

- Requires trusted context and review permission for exact scope; reads bounded candidate outputs (limit 1–200), filters to tasks PENDING_REVIEW and the assigned reviewer ref, then sends an audit event with task ID `review-queue`, version 0, empty digest and count of evidence refs returned.
- It is access evidence, not a review decision. No result payload is sent to audit sink.

### 3.5 Accept/reject — `output.review.accepted` / `output.review.rejected`

- Requires trusted context and review permission, exact task/output versions, task PENDING_REVIEW, submitted output, exact scope, reviewer separation from submitter, and configured reviewer-ref match.
- Acceptance re-verifies evidence refs; rejection requires a non-empty reason.
- Output record advances one version, records reviewer principal and employee IDs and review time/status. Sink event carries digest and evidence count, not raw payload/reason.
- Event action is constructed dynamically from the bounded enum `accepted` / `rejected`; no other target is accepted.

### 3.6 Critical TaskOutputAuditSink blocker

The only source declaration found is:
`TaskOutputAuditSink(Protocol).record_task_output_event(**event)` in `outputs.py`.
Search and source inspection found no concrete production adapter/implementation or runtime composition selecting a durable stream. `tests/test_task_output_application_service.py` uses an in-memory list sink and a failing fake sink.

The existing tests explicitly prove:
- submit audit sink failure rolls back output row on the SQLite test connection;
- replay audit sink failure preserves the existing output;
- review audit sink failure rolls back the review decision.

They do **not** prove that any audit event was durably committed, that a real sink shares the same SQLite transaction, that an external acknowledgement is durable, or that lost acknowledgements/restart/recovery are handled. The service constructor checks repository connection identity, but it does not inspect or constrain the audit sink. Therefore task-output audit coverage remains UNKNOWN / NOT_PROVABLE for production. This is a hard D02 blocker, not a reason to fabricate a sink or treat the fake as durable.

Other gaps:
1. No audit event ID/idempotency contract is passed to the sink; correlation alone is not a durable source-record identity.
2. Review queue event counts returned evidence refs, not outputs; retain the exact semantics.
3. Review reason remains in the task-output source record, but is intentionally not sent to audit sink. Keep raw reason out of witness envelope by default per D04.
4. No lost-ack, process crash, restart/reopen or concurrent submit/review matrix was established.
5. Do not infer a task status transition from an output accepted/rejected record; the inspected output service mutates output only. Any task state transition is a separate producer/operation and requires its own class mapping.

## 4. Company Factory operational producers

### 4.1 Provision — `company_factory.provision`

**Source:** `src/group_operating_systems/strategy/company_provisioning.py`.

- Requires live enrolled Owner context through Foundation `_require_owner_context`.
- Rechecks latest DRAFT blueprint/version, proposed names and no prior conflicting provisioning.
- Requires active exact-scope Owner approval bound to exact blueprint version, evidence ref, Owner ApprovalRecord, active Owner-reserved permission and active OWNER_ONLY independent-review authority rule.
- Company/blueprint/provisioning/Foundation repositories must share the exact SQLite connection. Within one Foundation transaction it rechecks approval, creates Company+Business (or Business under existing Company) via Owner Foundation wrappers, writes immutable provisioning record and appends Foundation AuditEvent.
- For proposed Company + Business, the two EC-06 registry records and their paired SYSTEM/Owner events remain separate from the provisioning record/event. For existing Company, only new Business is created.
- Event: actor enrolled Owner employee ID; action `company_factory.provision`; resource `company_provisioning` / provisioning ID; scope key Group or Company approval scope; outcome `registered_planned`; reason currently contains blueprint/version and approval-request reference; correlation ID supplied by caller.
- `CompanyProvisioningRecord` enforces false for legal entity created, permissions granted, workforce provisioned, systems provisioned and launch authorized. This event is planned registry provisioning only, not operational launch.

### 4.2 Workforce fit assessment — `company_factory.workforce_fit.assess`

**Source:** `src/group_operating_systems/workforce/company_factory_fit_service.py`.

- All assessment, preparation, human/agent profile, taxonomy, freshness, workload and repository dependencies are required to share the Foundation SQLite connection; candidate verifier and D09 authorizer must use the exact Foundation repository. When using the production Foundation verifier, it must use the exact configured read-only evidence-integrity verifier.
- One Foundation transaction covers source rereads, D09 planner authorization, candidate verification, assessment computation, immutable assessment persistence and Foundation AuditEvent.
- The action evaluates one explicitly selected human or AI-agent candidate against one prepared Company role; requires latest approved competency taxonomy, exact Group/Company/Business scope, source evidence and freshness/workload checks.
- It does not assign, reserve, activate or merge human/agent evidence. Assessment status is the event outcome.
- Event: actor is caller-supplied `actor_id`; action `company_factory.workforce_fit.assess`; resource `company_workforce_fit_assessment` / assessment ID; scope key `business:{business_id}`; reason contains semicolon-joined reason codes; timestamp is caller-supplied created_at.
- Actor is checked by the D09 authorizer against active Group-scoped HR assignment and Owner-approved non-reserved permission, but API takes raw actor ID rather than TrustedRequestContext. Production caller and employee/principal binding are not proven by this source mapping.

### 4.3 Workforce preparation — `company_factory.workforce_preparation.create`

**Source:** `src/group_operating_systems/strategy/company_factory_workforce_preparation.py`.

- Service requires preparation, decision and source-chain repositories to share the exact Foundation SQLite connection; D09 authorizer must use the same Foundation repository.
- In one Foundation transaction it checks the exact immutable Owner-decision artifact and final Foundation approval request/ApprovalRecord, exact business scope, request participant binding, active independent-review authority, exact source preflight/operating plan/role packages/workflows/environment/readiness chain, and D09 authorized planner.
- Creates a DRAFT workforce operating-model preparation artifact, then appends Foundation AuditEvent.
- Event: actor caller-supplied `actor_id`; action `company_factory.workforce_preparation.create`; resource `company_workforce_preparation` / preparation ID; scope key `business:{business_id}`; outcome `draft`; deterministic event ID from preparation ID; no correlation ID set in inspected constructor.
- Preparation is non-activating. It does not create employee records, identities, assignments, permissions, tool access or workforce activation. The D09 authorizer requires a registered non-Owner HR employee, active Group-scoped HR assignment and Owner-approved active non-reserved permission. Actor is raw employee ID rather than TrustedRequestContext; actual production entrypoint binding remains to be proven.

### 4.4 Company Factory test evidence and gaps

Inspected tests include:
- `tests/test_strategy_company_factory_lifecycle.py`: blueprint-to-preflight source chain and no launch/activation/permission/workforce side effects; it does not itself execute provision.
- `tests/test_strategy_company_factory_workforce_preparation.py`: final Owner approval required, exact source chain, D09 planner/permission, duplicate preparation, draft-only artifact, no employee/assignment/identity/grant/role-permission side effects.
- `tests/test_strategy_company_factory_owner_decision.py` and related approval tests cover separate EC-03 artifact/request/ApprovalRecord path.
- Workforce fit tests cover candidate verification, freshness and assessment logic; they do not prove production durability or external sink.
- Company provisioning source requires exact Owner approval and shared transaction, but complete per-write append-failure/lost-ack/reopen coverage across provisioning + two/four EC-06 registry events was not established in this review.

Tests were inspected, not executed.

## 5. Cross-class event linkage without merging

| Chain stage | Class | What it records |
|---|---|---|
| Catalog case/event decision | EC-03 | Approval lifecycle; not execution |
| Company Factory Owner-decision artifact | EC-03 | Immutable decision preparation linked to Foundation request/ApprovalRecord |
| Company/Business registry creation + Owner writes | EC-06 | Actual structural records created in Foundation |
| Company Factory provisioning | EC-07 | Registered-planned provisioning record |
| Workforce preparation | EC-07 | DRAFT role/staffing operating-model artifact |
| Workforce fit | EC-07 | Candidate fit assessment result |
| Task package binding proposal/review | EC-07 | Mapping proposal and independent review; no task creation |
| Task output submit/replay/review | EC-07 | Evidence-backed output lifecycle; not task execution/witness |

Correlation across classes is appropriate; merging source records is not. A successful approval is not proof of provisioning; provisioning is not legal formation or launch; preparation is not assignment; fit is not hiring/assignment; binding approval is not dispatch; output acceptance is not a Group Tool execution witness.

## 6. D01 / D04 / Architecture-Security closure requirements

1. **D01:** define operator-visible UNKNOWN, quarantine, same-identity reconciliation and no-blind-retry for task-output sink ambiguity, Company Factory multi-write boundaries and lost acknowledgements.
2. **D04:** keep payloads, evidence bytes, employee/commercial detail and raw review rationale out of witness metadata; preserve original source records; settle retention/legal record advice separately. Company Factory fit reason codes remain source metadata, not a blanket witness export.
3. **Architecture/Security:** identify concrete durable TaskOutputAuditSink and runtime composition; prove shared transaction or explicit outbox/receipt protocol, acknowledgement semantics, actor/scope binding and restart recovery; review raw actor-ID Company Factory entrypoints and correlation coverage.
4. **EC-10:** no Group Tool event, witness or receipt is inferred from EC-07 sink call.
5. **AD-040:** independent assurance remains separate and outstanding; this internal review is not certification.

## 7. Collaboration / throughput guardrail

EC-07 classification does not create a general internal access silo. Authorized group-wide commercial research, discovery, reading, comparison, analysis, verification, task coordination and knowledge reuse remain low-friction under existing group-wide sharing decisions. Existing scoped permissions for task output submit/review and task-binding create/read/review are operation-specific authorization, not a new per-record approval or witness lookup for routine collaboration.

## 8. Non-authorization and status

No concrete TaskOutputAuditSink, audit stream, durable provider, task dispatch, tool execution, workforce assignment, identity creation, permission grant, deployment, external trigger, spending, legal formation, launch, schema/API/event-envelope change, witness bridge, key/credential custody, retention/legal hold/deletion, replay/restore, deployment or production operation is approved. SQLite adapters and test sinks are not production provider decisions. No application tests were run.

EC-07 D02 mapping remains technically blocked by concrete TaskOutputAuditSink/runtime composition and outstanding actor/failure/recovery evidence. D01/D04/Architecture-Security reconciliation and AD-040 remain open. W1/#521 OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.
