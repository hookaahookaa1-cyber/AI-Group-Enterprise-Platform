# W1 FND-061 — FoundationRegistryToolAuditSink Source and Composition Characterization

**Status:** BOUNDED SOURCE/TEST CHARACTERIZATION — PRODUCTION SINK BINDING NOT ESTABLISHED  
**Review date:** 2026-12-08  
**Main baseline:** `975f0235bf0b87497bfe837ab03fabf4eeb0b959` (after PR #1121)

## 1. Scope

This note characterizes the TIA ToolBroker-to-Foundation audit sink row only. It does not approve runtime composition, change the audit contract, or establish production deployment wiring.

## 2. Sink implementation

Source: `src/tia/agents/audit_sink.py::FoundationRegistryToolAuditSink`.

- Constructor accepts an injected `RegistryRepository` and checks only that it is non-null and exposes callable `append_audit`.
- `record_attempt` requires non-empty actor, task, correlation, tool, idempotency, payload digest and outcome strings; accepts optional approval reference and attempt ID; requires an actual Foundation `Scope`.
- Scope key is derived from the typed scope, preferring Business, then Company, then Group.
- Event fields are: random `tia-audit:{uuid4()}` event ID; supplied actor ID; fixed action `tia.tool.invoke`; resource type `tia_tool_invocation`; resource ID task ID; derived scope key; supplied outcome; correlation ID.
- The reason field concatenates task ID, tool ID, idempotency key, payload digest, approval reference and optional attempt ID. These are metadata/digest references, not raw payload bytes; however D04 must still decide whether each field is allowlisted and whether the reason representation/length is acceptable.
- The method awaits no durable acknowledgement because it is synchronous internally and returns `None` after calling `append_audit`. It does not open a transaction or commit.

The module explicitly states that durability and retention depend on the injected repository implementation and that included in-memory/SQLite repositories are reference adapters, not production audit anchors.

## 3. ToolBroker actor and scope provenance

Source: `src/tia/agents/tool_broker.py::ToolBroker.invoke`.

- The audit payload uses `actor_id=context.worker_id or context.role.role_id`. Thus a policy-bound execution may record a worker ID; otherwise the recorded actor is the role ID.
- The adapter invocation receives `actor_id=context.role.role_id` in both ordinary and secret-aware paths. The audit actor and adapter actor are therefore not necessarily identical.
- Task ID, correlation ID and exact typed task Scope are passed from `AgentExecutionContext.task`; the sink derives the organizational scope key.
- The broker separately calls `capability_authorizer.authorize_tool(context, spec.capability)` before acquiring the invocation claim and before recording the start event. This authorizer call is not itself the FND-061 sink event.
- The broker's task worker/role provenance must be joined to the Foundation workload identity and assignment evidence; a role ID or worker ID string alone is not a trusted-principal proof.

## 4. Ordering and ambiguous outcomes

The bounded source ordering is:

1. Validate lease, task capability, tool effect, idempotency key and payload; verify required Owner approval and adapter presence.
2. Re-check Foundation capability.
3. Claim the tool invocation in the TIA invocation ledger (including fenced claim where applicable).
4. Append `started` to the injected audit sink. If this call raises, the broker retains the invocation claim and does not enter the adapter because the sink contract has no typed REJECTED-vs-UNKNOWN acknowledgement.
5. Invoke the adapter.
6. On successful adapter result, complete the invocation ledger, then append `completed`.
7. If adapter execution raises after entry, mark the ledger `outcome_unknown`, optionally call the adapter's reconciliation hook, then append `outcome_unknown`.

Consequences:
- The start audit attempt is before adapter entry, but after the ledger claim.
- A lost/ambiguous start acknowledgement is deliberately non-replayable; the broker cannot distinguish committed append from rejected append.
- A completed or outcome-unknown event is written after the adapter may have performed an effect. If terminal audit fails, the broker raises an error and requires reconciliation; the sink contract still does not classify commit ambiguity.
- Ledger transition, destination side effect and Foundation audit append are not shown as one shared transaction in this source path.

## 5. Composition evidence

- `src/tia/agents/runtime.py::build_tia_agent_runtime` constructs the TIA worker and ToolBroker and injects the supplied `audit_sink` argument. It does **not** instantiate `FoundationRegistryToolAuditSink` or bind its repository.
- The builder requires a non-null audit sink but does not prove it is a FoundationRegistryToolAuditSink or that its repository is the same Foundation repository.
- Targeted source search found the concrete `FoundationRegistryToolAuditSink(foundation.repository)` construction in `tests/test_tia_runtime_composition.py` and sink-focused tests. No non-test source construction was found in the bounded search.
- The runtime builder itself had only test invocations in the bounded source search. This is an explicit reference composition helper, not proof of a running production worker lifecycle.
- Test composition proves the selected test graph only. It does not establish external runtime wiring.

## 6. Open closure evidence

1. Prove the trusted mapping from worker ID / role ID to the active Foundation employee/principal and preserve the distinction between broker actor and application-helper employee actor.
2. Identify the authoritative runtime owner and exact production composition graph, including the concrete sink instance and repository adapter. Do not infer it from test composition.
3. Establish repository transaction, commit and read-back behavior for append success, rejection, append-then-error and lost acknowledgement.
4. Establish a stable event identity or bounded retry/reconciliation rule. The sink currently generates a fresh random event ID on each call; idempotency key is only embedded in reason metadata and is not used as event ID or uniqueness key here.
5. Decide D04 minimization for reason fields (task/tool/idempotency/digest/approval/attempt references), length bounds, retention and export exposure.
6. Test start and terminal append failures before/after adapter entry, ensuring no blind replay and preserving an independent operational exception/alert channel.
7. Verify exact Scope ancestry and its trusted provenance at the task-creation/worker boundary; sink type validation alone is not proof of who selected the scope.

**Disposition:** PARTIAL SOURCE SEMANTICS; ACTOR TRUST, PRODUCTION COMPOSITION, DURABLE APPEND ACKNOWLEDGEMENT, EVENT IDENTITY, D04 MINIMIZATION AND OPERATIONAL ALERT GATES OPEN.

**Non-authorization:** no runtime API, sink implementation, schema, migration, permission, provider, credential, key, retention/export, worker lifecycle, deployment or production activation is authorized. W1/#521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED.


## 7. Worker/role-to-Foundation actor provenance refinement — 2026-12-08

**Main baseline:** `d3f10ebd18d3570ffc849b27ccbeac49d8cbbd49` (after PR #1123).

A further source pass through `FoundationAgentCapabilityAuthorizer`, `AgentExecutionService`, `TIAAgentTaskWorker` and `ToolBroker` separates two materially different execution modes.

### 7.1 Policy-bound worker execution

For a task with an immutable `execution_policy`:

1. Task-store claim supplies `lease.worker_id` and `lease.attempt_id` to `AgentExecutionService.execute`.
2. The service calls `authorize_for_worker(task, role, worker_id)` before constructing the execution context.
3. `FoundationAgentCapabilityAuthorizer.authorize_for_worker` checks the worker against the policy's primary/alternate worker allowlist and the role against the policy role allowlist.
4. It obtains a worker-specific credential through `get_credential_for_worker(worker_id, role_id)`, authenticates it with `FoundationApplication.authenticate_virtual_agent(..., role_id, scope)`, and requires `context.principal.employee_id == worker_id`.
5. `authenticate_virtual_agent` independently checks an Active virtual-agent identity and an active assignment matching the exact role and Group/Company/Business scope.
6. The authorizer checks each capability against Foundation via `check_scope_access_as`, then revokes the temporary session.
7. The execution context carries the claimed worker ID and attempt ID; the broker rechecks the current Foundation capability immediately before invocation.

For this policy-bound path, `ToolBroker` records `context.worker_id` as the sink actor. Source therefore establishes an explicit worker-ID-to-Foundation-authenticated-employee equality check at authorization time, with task policy and exact-scope assignment checks. It does not, by itself, prove a production credential issuer/provider, external worker process, or durable sink composition.

### 7.2 Role-only / ungoverned execution

For a task without an immutable execution policy:

- `authorize` obtains a role-scoped workload credential and authenticates a virtual agent for the task's role and scope, but it does not pin the authenticated employee to a separately claimed worker ID.
- The execution context has no worker-bound identity; `ToolBroker` therefore records `context.role.role_id` as its audit actor.
- The adapter also receives `context.role.role_id` as its actor.
- This is a role-level actor label, not an employee/principal ID. The Foundation authorizer still performs workload authentication and scoped capability authorization, but the sink event does not preserve the authenticated employee ID as actor in this mode.

The source contract rejects a worker ID on an ungoverned task and rejects a policy-bound task without worker-specific identity/fencing. Thus the two modes are deliberately distinguished; do not describe every ToolBroker event as worker-ID attributed.

### 7.3 Remaining actor and scope gates

- Prove the configured credential provider's worker-specific binding and issuer/audience/replay controls in the intended runtime; source Protocol alone does not establish the provider implementation or production secrets.
- Decide whether role-only execution is permitted for audit-relevant operations, and if permitted whether role ID is an acceptable actor field or must be supplemented by the authenticated employee/principal identity.
- Preserve both worker ID and role ID as distinct fields in the approved minimized audit contract rather than silently substituting one for the other.
- Verify task scope provenance at task creation and the immutable execution-policy approval boundary. Foundation's assignment check verifies the requested scope against an active assignment, but this note does not establish who authorized the task's scope selection.
- Keep the runtime composition limitation in §5: the supported builder composes the Foundation authorizer, but no live production worker lifecycle or concrete Foundation sink binding has been proven.

**Updated disposition:** policy-bound source path provides worker-to-employee equality and exact assignment authorization; role-only path records a role label rather than employee actor. Production credential provider, task-scope approval provenance, role-only policy acceptability, sink durability and production composition remain OPEN.


## 8. Foundation append transaction and read-back semantics — current-main follow-up (2026-12-08)

**Evidence baseline:** `main` after PR #1125 merge, `ad0a4210dcb48630d7650f34851885fac73863dd`.

This section narrows the repository-side behavior behind §2 and §6. It is source characterization, not a production storage or failure-injection result.

### 8.1 Repository protocol

`RegistryRepository.append_audit(event)` is declared as returning `None`. The protocol does not expose a typed COMMITTED / REJECTED / UNKNOWN result, event-ID lookup, commit token, durable receipt, or append idempotency key separate from event ID.

`list_audit_events` accepts only optional `correlation_id`, `resource_type` and `resource_id` filters. It does not expose a bounded limit/cursor, pinned snapshot, high-water mark, or completeness assertion. A caller may filter by resource type and task resource ID, then compare event IDs in returned results; this is not a dedicated exact-event lookup or complete-history proof contract.

### 8.2 SQLite adapter behavior

At the inspected source:

1. When constructed from a database path, `SQLiteRegistryRepository` opens SQLite with `isolation_level=None` (autocommit mode). When supplied an existing connection, it retains that connection's transaction configuration; it rejects initialization if that connection is already inside a transaction.
2. `append_audit` executes one INSERT into `audit_events`. On `sqlite3.IntegrityError`, it maps unique/primary-key conflicts to `DuplicateRecordError` using exception chaining. After the INSERT succeeds, it updates the in-memory read model through `super().append_audit(event)`.
3. `append_audit` itself does not open a transaction, issue COMMIT, or return a typed acknowledgement.
4. `SQLiteRegistryRepository.transaction()` opens `BEGIN IMMEDIATE` only when it owns the transaction. Nested calls join the existing transaction. On an exception while it owns an active transaction, it attempts ROLLBACK, refreshes the in-memory read model and re-raises. On normal exit it issues COMMIT.
5. Consequently, a path-constructed SQLite repository called outside an explicit repository transaction performs its individual INSERT in SQLite autocommit mode. When called inside a repository transaction, the INSERT joins that transaction and the outer owner controls COMMIT/ROLLBACK. For a caller-supplied connection, the actual transaction behavior also depends on that connection's configured mode.

This is local SQLite behavior, not evidence of an independently administered production audit anchor, remote durability, backup/restore, or a typed acknowledgement across process/network failure.

### 8.3 Sink-specific test evidence and limits

`tests/test_tia_foundation_audit_sink.py` contains four focused tests:
- in-memory repository event mapping and payload-free reason assertion;
- optional attempt ID recording;
- normal SQLite persistence verified by closing the first repository and reopening the same temporary database;
- rejection of a non-Foundation Scope.

The SQLite reopen test establishes the normal path-constructed adapter's persisted event can be read after close/reopen in that test. The file does not inject INSERT rejection or duplicate event ID, append that persists and then raises to the caller, COMMIT failure or lost commit acknowledgement, process termination between append and read-back, read-back mismatch, or external store outage.

The tests therefore do not establish rejection/ambiguous-commit classification or retry safety for `FoundationRegistryToolAuditSink`. The sink generates a fresh random event ID per call, so the same logical invocation retried at the sink boundary is not idempotently confirmed by the sink itself.

### 8.4 Updated disposition

- **Established in source:** append API returns `None`; SQLite adapter inserts and updates its read model; path-based SQLite uses autocommit for a standalone insert; explicit repository transactions group nested writes; normal close/reopen persistence is covered by one sink test.
- **Not established:** typed commit acknowledgement; append-then-error/lost-ack behavior; production repository configuration; independent durability/retention/recovery; stable sink event identity across retries; complete Foundation audit history.

**Closure implication:** FND-061 still requires a D02-approved event identity and acknowledgement contract, explicit fault-injection tests, exact retry/reconciliation behavior, and evidence of the actual production repository and failure domain. Do not retrofit idempotency or alter append semantics as an incidental documentation fix.

No application source or tests changed or ran in this follow-up. No runtime, schema, permission, provider, credential, key, retention/export, deployment or production setting changed. W1/#521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.


## 9. D04 minimization boundary: source reason versus witness metadata — current-main follow-up (2026-12-08)

**Evidence baseline:** `main` after PR #1126 merge, `a16c51f24c71423de0a791b126f68f8c094a7219`.

### 9.1 Existing bounded D05/D04 decision

`W1_D05_D04_FOUNDATION_WITNESS_METADATA_AND_SCOPE_DECISIONS_2026-12-07.md` (reaffirmed under DEC-AUTH-002 on 2026-12-08) approves only a narrow *witness-mapping* rule for continued contract drafting:
- raw Foundation `reason` and its digest are excluded from witness envelopes, mapping fingerprints, manifests, cursors, receipts, recovery records and cross-source proofs by default;
- only the exact metadata allowlist in that decision may enter a future metadata-linkage fingerprint, subject to exact producer/action schedule and scope authorization;
- that fingerprint is expressly not a full source-record integrity digest and does not prove that excluded `reason` remained unchanged;
- the Foundation source remains authoritative for its original full event.

This is not blanket approval of each source producer's `reason` content, retention, read/export, or production use. The decision explicitly says it approves no Foundation producer/action pair for witness mapping and grants no runtime or production implementation authority.

### 9.2 TIA sink's source-record reason is a separate question

The current `FoundationRegistryToolAuditSink.record_attempt` builds the Foundation source event's `reason` from:
- `task_id`;
- `tool_id`;
- `idempotency_key`;
- `payload_digest`;
- optional `approval_ref`;
- optional `attempt_id`.

The adapter validates these values as non-empty strings when present, but the inspected implementation imposes no per-field maximum length, closed syntax/character set, digest-format validation, or bounded aggregate reason length. It records no raw tool payload in this method. The focused test asserts absence of one raw sentinel and presence of the digest/attempt metadata; it does not test oversize values, control characters, unexpected identifiers, personal/commercial data in references, or a general field allowlist.

Therefore:
- the witness decision prevents these source reason values from being copied into the witness mapping by default;
- it does **not** by itself validate or minimize the Foundation source `reason` string;
- the source record's reason minimization, exact allowed fields, format/length limits, retention and authorized read/export purposes remain a separate D04 source-record decision;
- no new reason digest, encrypted copy, alternate store, or reconstruction path is authorized or implied.

### 9.3 Required D04/D02 closure evidence

1. Decide whether each of task ID, tool ID, idempotency key, payload digest, approval reference and attempt ID is necessary in the Foundation source record for the exact `tia.tool.invoke` action and its approved outcomes.
2. Define a closed, versioned field allowlist and bounded syntax/length constraints, including treatment of empty optional approval reference and absent attempt ID.
3. Prove identifier provenance and ensure values cannot smuggle arbitrary free text, secret material or unnecessary personal/commercial data.
4. Define retention and exact-scope read/export purpose for the source event under D04/Owner controls.
5. Add adversarial tests for overlong values, control characters, malformed digests, unexpected reference forms, and payload/secret sentinel material in every field; verify rejection occurs before append.
6. Preserve the separate witness rule: raw `reason` and its digest remain excluded from witness metadata by default, and no full-record integrity claim is made.

**Disposition:** witness-side `reason` exclusion is an APPROVED BOUNDED DESIGN GUARDRAIL; TIA Foundation source-reason field allowlist/format/length/retention decision remains OPEN / NOT ACCEPTED. No source implementation change is authorized by this characterization.

No runtime, test, schema, permission, provider, credential, key, retention/export, deployment or production setting changed. W1/#521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.


## 10. Invocation-ledger identity versus Foundation audit-event identity — current-main follow-up (2026-12-08)

**Evidence baseline:** current `main` after PR #1127 merge, `3328a2d94609e0398730176d905485c7a3638a54`. Inspected `src/tia/agents/tool_broker.py`, `src/tia/agents/invocation_ledger.py`, `src/tia/agents/audit_sink.py` and focused ToolBroker tests.

### 10.1 Two distinct identities

The TIA invocation ledger has a stable logical uniqueness tuple:

`(task_id, tool_ref, idempotency_key)`

where `tool_ref` binds tool ID plus input/output contract identifiers. The row additionally binds exact Group/Company/Business scope and canonical payload digest. The SQLite reference schema enforces the tuple as its primary key. Reuse with a different scope or payload raises `ToolIdempotencyConflict`; a pre-existing non-replayable row raises `ToolReconciliationRequired`.

The Foundation sink does **not** reuse that tuple as its event identity. Each `record_attempt` call creates a fresh `tia-audit:{uuid4()}` event ID. The event's resource ID is task ID; correlation ID is copied; idempotency key and optional attempt ID are embedded in `reason`, not represented as a typed uniqueness key. Consequently, the current source contract does not establish deterministic event identity for a repeated logical transition, uniqueness across repeated sink calls, or exact-event read-back by invocation identity.

The ledger key prevents a second adapter entry for many retry paths; it does not make the separate Foundation audit append idempotent.

### 10.2 Current retry/replay behavior

- A new ledger claim is inserted with status `started` before the ToolBroker appends the start audit event.
- Existing scope/payload mismatch is a conflict.
- Existing `completed` rows may return cached results only when the effect is READ_ONLY; ToolBroker then appends a new `idempotent_replay` audit event with a newly generated Foundation event ID.
- Existing `started`, `outcome_unknown`, `not_executed_before_provider` and completed non-read-only rows do not authorize a new adapter call through the ordinary claim path; they require reconciliation.
- A successful adapter result is committed to the invocation ledger before the `completed` audit append.
- After adapter entry and an exception, ToolBroker marks the ledger `outcome_unknown`, may call the adapter's reconciliation hook, then appends `outcome_unknown`. The hook can fail before that terminal audit append is attempted.
- The Foundation sink returns no typed acknowledgement. ToolBroker therefore cannot distinguish append rejection from append committed with lost acknowledgement at the sink interface.

### 10.3 Crash and acknowledgement windows visible in source ordering

| Boundary | Source ordering | What remains unproven |
|---|---|---|
| Claim → start audit | Ledger row becomes `started`; then `started` audit is appended; adapter has not yet been entered | A crash or append error can leave a retained claim without a provably absent/present start event; no typed append result or exact-event read-back resolves it |
| Start audit → adapter entry | Adapter is entered only after `record_attempt(started)` returns | A lost append acknowledgement is treated as unresolved and the claim is retained; source cannot classify committed versus rejected |
| Adapter effect → ledger completion | Adapter call precedes `ledger.complete` | A process crash after remote effect but before completion can leave the ledger `started`; the destination's status/idempotency contract is required to resolve whether an effect occurred |
| Ledger completion → completed audit | `complete` precedes `completed` audit | A final audit failure leaves a completed result without a confirmed terminal Foundation event; read-only replay may append a later `idempotent_replay` event, but does not repair/prove the missing original event |
| Unknown transition → reconciliation hook → unknown audit | `mark_unknown` precedes optional hook; unknown audit follows successful hook return | Hook failure can leave ledger UNKNOWN while no terminal unknown audit was attempted; no separate durable operator-delivery/acknowledgement proof is established |

The SQLite ledger's `mark_unknown` updates only rows still in `started` and does not check affected-row count. In contrast, `complete` and `mark_not_executed` require exactly one affected row. This is a source-level state-transition asymmetry requiring D02 review; it is not evidence that a production row was lost.

### 10.4 What the focused tests establish — and do not establish

The focused ToolBroker test module includes cases for:
- read-only completed-result replay without a second adapter call;
- write completion never being blindly replayed;
- lost start-audit acknowledgement retaining the invocation claim and blocking same-identity replay;
- definite start-audit rejection also retaining the claim because the sink has no typed acknowledgement;
- adapter timeout recorded as an unknown side-effect outcome;
- final audit failure after tool execution requiring reconciliation.

These are useful reference-adapter and fake-audit tests. They do not establish Foundation sink event-ID idempotency, duplicate append reconciliation, append-then-raise classification, exact event read-back, crash recovery at every boundary, destination-side definitive status, production ledger durability, or the deployed Foundation repository/failure domain.

### 10.5 D02 closure requirements — no implementation authorized here

1. Decide whether the canonical invocation identity is the ledger tuple above or a separately versioned operation/transition identity, and define how worker attempts relate to one logical invocation.
2. Define distinct stable event identities for lifecycle transitions (for example start, completion, unknown and replay) without conflating a logical invocation with an individual attempt; define duplicate-same-event and same-identity-different-content behavior.
3. Define typed append outcomes `COMMITTED`, `REJECTED`, and `UNKNOWN`, plus exact-event read-back/reconciliation semantics and bounded completeness guarantees.
4. Define crash/restart recovery for each ordering boundary in §10.3, including the case where reconciliation-hook creation fails before the terminal audit append.
5. Specify destination-side idempotency/status lookup and fencing for effectful adapters; a local ledger key alone cannot prove remote non-execution or exactly-once effect.
6. Decide and test whether `mark_unknown` must require exactly one matching `started` row and how conflicting/missing state is quarantined.
7. Prove the actual production ledger and Foundation repository composition, shared/independent transaction boundaries, durable commit semantics and failure domains; reference SQLite/fake audit evidence is not deployment evidence.

**Disposition:** local invocation deduplication and no-blind-replay behavior are present in the inspected reference implementation; Foundation event identity, typed append acknowledgement, exact-event read-back, crash-complete reconciliation and production durability remain OPEN / NOT PROVEN. This section is source characterization and contract drafting only.

No application source, tests, schema, API, permissions, provider, credentials, keys, retention/export, deployment or production settings changed. W1/#521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.


## 11. Current-main identity evidence composition matrix — 2026-12-08

**Evidence baseline:** `main` at `90a87e6f2f52623847017f5654dec0d66c3774a6`. This section reconciles the three relevant test surfaces without treating their separate coverage as one end-to-end proof.

### 11.1 Foundation authorizer tests

`tests/test_tia_foundation_authorizer.py` includes `test_policy_bound_task_requires_worker_specific_foundation_identity`. It:
- builds a real in-memory `FoundationApplication` fixture with a workload identity binding and verifier;
- configures a worker-specific credential-provider wrapper;
- rejects the role-only `authorize` path for a policy-bound task;
- accepts the exact worker through `authorize_for_worker`;
- re-checks the capability through `authorize_tool`;
- rejects a non-approved alternate worker when the credential identity does not resolve to that worker;
- verifies temporary sessions are inactive after authorization;
- rejects worker authorization when the provider lacks worker-specific credential support.

This establishes the authorizer's local identity and session behavior against the in-memory Foundation fixture. It does not invoke `ToolBroker`, `FoundationRegistryToolAuditSink`, or a real external credential issuer.

### 11.2 ToolBroker actor-selection tests

`tests/test_tia_tool_broker.py` includes:
- `test_policy_bound_tool_audit_uses_worker_and_attempt_identity`;
- `test_policy_bound_tool_accepts_approved_alternate_worker`;
- `test_unbound_tool_audit_preserves_role_id_as_role_reference`.

The policy-bound tests assert that the broker passes the selected `worker_id` as the audit actor and preserves `attempt_id`. The role-only test asserts that the role ID remains the audit actor when no worker identity is present.

However, these ToolBroker tests construct `AgentExecutionContext` directly and use `FakeCapabilityAuthorizer` and `FakeAudit`. They prove broker field selection and fencing behavior, not that the actor was authenticated by Foundation in the same invocation or persisted by the concrete Foundation sink.

### 11.3 Runtime composition test

`tests/test_tia_runtime_composition.py::test_worker_and_tool_broker_share_required_foundation_authorizer` proves that the runtime builder injects the same `FoundationAgentCapabilityAuthorizer` instance into the worker and ToolBroker, and injects the selected invocation ledger.

The fixture's credential provider deliberately raises if credentials are requested during composition. The test does not execute a task or tool call. It passes `FoundationRegistryToolAuditSink(foundation.repository)` as a caller-created dependency, then checks authorizer/ledger wiring; it does not prove a completed worker→Foundation authentication→ToolBroker→Foundation audit event.

### 11.4 Foundation sink tests

`tests/test_tia_foundation_audit_sink.py` proves field mapping, typed Scope acceptance, optional attempt metadata, one normal SQLite close/reopen persistence path, and a bounded raw-payload sentinel exclusion. The helper supplies a role-like actor string directly. It does not authenticate or resolve that actor, correlate it to a worker/principal/employee, or inject append/commit ambiguity.

### 11.5 Evidence matrix and gap statement

| Claim | Existing evidence | What it does not prove |
|---|---|---|
| Claimed worker matches authenticated Foundation employee | Foundation authorizer test fixture | Same-call propagation through ToolBroker and sink; production issuer/provider |
| Policy-bound broker audit actor is worker ID | ToolBroker test with direct context + fake authorizer/audit | Foundation authenticated that worker in the tested invocation |
| Role-only actor remains role ID | ToolBroker test with fake authorizer/audit | Whether role-only mode is acceptable for each audit-relevant action under D05 |
| Worker and broker share Foundation authorizer | Runtime composition identity assertion | Execution, credential retrieval, task lease, or audit append |
| Foundation sink persists mapped event | Sink unit/reference SQLite tests | Trusted actor provenance, append-then-error, lost COMMIT acknowledgement, exact-event read-back |
| Exact scope is checked by Foundation authorizer | Authorizer fixture tests | Provenance/approval of the task's initial scope selection or universal cross-stream scope mapping |

**Historical finding (superseded by the 2026-12-09 regression below):** the four test surfaces were initially separate. The later bounded policy-bound actor-to-event regression in §8 now joins the real SQLite task claim/lease and invocation ledger, Foundation worker authorization, ToolBroker and concrete Foundation sink in one in-process execution. The regression proves the policy-bound worker/employee and attempt continuity into the persisted Foundation AuditEvents for that reference fixture. It does not prove external issuer/provider configuration, independent audit durability, typed append acknowledgement, append lost-ack recovery, production composition/deployment, task-scope provenance at initial task creation, or role-only policy acceptability.

### 11.6 Next bounded acceptance evidence

Before any implementation change, D02/D05 and Architecture/Security must settle:
1. whether the canonical source event must record worker ID, authenticated employee ID, principal ID, role ID, or a versioned tuple of distinct fields;
2. the role-only audit policy by action/effect class;
3. whether a trusted immutable execution context may carry a verified identity reference, and how its provenance is protected from direct construction;
4. the approved exact-scope provenance boundary and how task policy binds it;
5. the Foundation append event identity, typed acknowledgement and exact-event read-back contract.

After those decisions, the acceptance test should use one in-memory Foundation identity fixture and one policy-bound task lease, execute through the concrete `AgentExecutionService`/worker and ToolBroker with `FoundationRegistryToolAuditSink`, then assert the exact persisted event tuple (actor fields as approved, action, resource, scope, task/correlation, attempt and outcome). Negative cases must cover wrong worker, wrong role, wrong scope/assignment, revoked grant, role-only mode where prohibited, audit append rejection and ambiguous append outcome. This is a test design requirement only; it does not authorize implementing a new identity bridge or changing the current audit schema.

**Disposition:** identity-source components are individually evidenced; integrated actor-to-event continuity remains PARTIAL / OPEN. No source, test, schema, API, permission, credential, provider, key, runtime composition, deployment or production setting changed in this section.


## 8. Bounded policy-bound actor-to-event regression — 2026-12-09

A focused regression was extended in `tests/test_tia_foundation_authorizer.py`. It enqueues an immutable READ_ONLY policy-bound task in `SQLiteAgentTaskStore`, claims it through `TIAAgentTaskWorker.run_once(worker_id=...)`, and executes through the concrete `FoundationAgentCapabilityAuthorizer`, `ToolBroker`, and `FoundationRegistryToolAuditSink(app.repository)`. The task store and invocation ledger share the exact same SQLite connection, so the broker's fenced invocation claim consults the task store's real worker/attempt lease validator.

The single in-process execution asserts:

- Foundation authentication resolves the virtual-agent principal to `EMP-ORCHESTRATOR`, and the authorizer requires that employee ID to equal the claimed `worker_id`.
- The real task-store claim selects the worker and creates the attempt ID; the exact task role, Group/Company/Business Scope, task ID, correlation ID, worker ID and attempt ID reach the execution context and broker.
- The adapter receives the role ID as its adapter actor, while the Foundation `tia.tool.invoke` start and completed events record the authenticated worker/employee ID. The distinction is intentional and preserved.
- Both persisted events retain the exact Business scope, correlation and attempt reference; the temporary Foundation sessions are revoked.

**Evidence boundary:** this is an in-process reference integration test with an in-memory Foundation repository and a real SQLite reference task store / invocation ledger sharing one connection. It does not establish external issuer/provider configuration, independently durable audit storage, typed append acknowledgement, append lost-ack recovery, production composition, or deployment. It does not prove that the selected scope was independently authorized at task creation, and it does not test or approve the role-only actor path. FND-061 remains PARTIAL / OPEN.


## 12. Current-main matrix correction — 2026-12-09

The earlier §11.5 sentence stating that no integrated worker-to-event test existed is superseded by §8. The current regression `test_policy_bound_worker_claim_persists_authenticated_worker_as_foundation_tool_actor` in `tests/test_tia_foundation_authorizer.py` now exercises one policy-bound path through the real SQLite task claim/lease and invocation ledger, `FoundationAgentCapabilityAuthorizer`, `ToolBroker`, and concrete `FoundationRegistryToolAuditSink` writing to the in-memory Foundation reference repository.

The test asserts:
- selected worker equals the authenticated Foundation employee;
- a real lease-generated attempt ID reaches the execution context and persisted `started` / `completed` events;
- persisted events carry `action=tia.tool.invoke`, exact Business scope, task resource/correlation, worker actor and attempt metadata;
- the adapter still receives the distinct role ID; and
- temporary Foundation sessions are revoked.

The correction is limited to the policy-bound reference execution. It does not close role-only actor policy, scope provenance at task creation, external credential issuer/provider configuration, independently durable audit storage, typed append acknowledgement, append rejection/lost-ack recovery, exact-event read-back, production composition/deployment or AD-040 assurance. FND-061 remains PARTIAL / OPEN.

Documentation/source reconciliation only. No application tests run in this documentation change; no source/test/schema/API/permission/provider/credential/key/telemetry/retention/deployment/production changes.


## 12. Current-main ToolEffect and adapter inventory reconciliation — 2026-12-09

The current TIA adapter inventory is not limited to READ_ONLY tools:

- `src/tia/provider_tool_adapters.py` builds provider discovery and website-inspection ToolSpecs with `ToolEffect.READ_ONLY`.
- `src/tia/discovery/tool_adapter.py::discovery_candidate_tool_spec` declares `tia.discovery.candidate.create` as `ToolEffect.INTERNAL_WRITE`.
- `SQLiteDiscoveryCandidateToolAdapter` is a concrete development/reference adapter. Its plain `invoke` rejects non-policy-bound execution. `invoke_fenced` requires worker, attempt, fencing generation and exact Business Scope; the constructor requires the task store, invocation ledger, TradeRequest repository and candidate repository to share the exact SQLite connection. Under `BEGIN IMMEDIATE` it validates current attempt, task state, worker, attempt, fencing generation, role, scope, correlation/request, immutable effect class and started invocation claim/payload digest before writing the candidate.
- No concrete TIA `EXTERNAL_SIDE_EFFECT` adapter was found. `ToolBroker` requires exact human approval for any such ToolSpec; this does not approve external dispatch.
- `ToolRegistry`, adapters, Foundation sink and workload credential provider are injected into `build_tia_agent_runtime`; the builder does not select a production registry, start a worker or configure the issuer/provider. No production runtime composition was found in the bounded source search.

D05-W1-FND061-001 now classifies policy-bound READ_ONLY as FOUNDATION_ONLY, policy-bound INTERNAL_WRITE / EXTERNAL_SIDE_EFFECT as WITNESS_REQUIRED, and role-only `role_id` actor form as UNKNOWN / NOT_PROVABLE for EC-08 attributable-actor closure. This does not disable role-only runtime execution. D02 must persist typed actor kind/effect class and preserve worker/role/principal/employee as distinct identities before any witness implementation. FND-061 remains PARTIAL / OPEN for scope provenance, provider/issuer configuration, audit durability/acknowledgement, exact-event read-back and production composition.


**Additional role-only effect-gate note (2026-12-09):** AgentExecutionService permits role-only tasks with no immutable execution_policy. ToolBroker's task effect-class ceiling and destination-fenced adapter admission gate are conditional on policy_bound. The generic broker alone therefore does not prove role-only effectful calls are blocked. The current SQLiteDiscoveryCandidateToolAdapter independently rejects its plain ungoverned invoke and requires policy-bound worker/attempt/fencing in invoke_fenced. No other concrete TIA internal-write adapter or production ToolRegistry was found. Any future injected effectful adapter must independently fail closed for ungoverned tasks or be protected by an approved broker-level policy gate before production composition; no runtime change is authorized by this source review.
