# W1 D02 — Unresolved Foundation Producer Row Closure Queue — 2026-12-08

**Document ID:** D02-W1-UNRESOLVED-ROWS-001  
**Baseline main:** `7b15101929df3b0a4d65cd2b8441aad5f1fabcf7` (after PR #1115)  
**Status:** BOUNDED SOURCE RECONCILIATION — NOT A TECHNICAL CONTRACT, NOT A D05 POLICY CHANGE, NO RUNTIME AUTHORIZATION  
**Parent:** Issue #521; Master Execution Plan §17.80

## 1. Purpose and boundary

This queue turns the 15 rows marked `UNKNOWN / NOT_PROVABLE` in `W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md` into concrete D02 source questions. It does not change their D05 disposition, claim exhaustive producer coverage, or authorize a witness bridge.

The 15 rows group into six source families:

- FND-003–011: nine direct `AccessController.require` event expressions whose action is the caller-supplied `permission` value.
- FND-028–029: two `ScopedAccessMixin.require_scope` event expressions whose action is also the caller-supplied `permission` value.
- FND-033: one request-boundary denial action not yet reconciled to the exact D05 EC-01 action boundary.
- FND-055: one shared GovernanceService helper constructor whose four callers span EC-03 and EC-04.
- FND-061: one TIA ToolBroker Foundation audit sink with source-specific role actor and structured scope.
- FND-074: one Company Factory provisioning event whose source transaction is bounded but whose append-failure/acknowledgement evidence is incomplete.

The row count is 9 + 2 + 1 + 1 + 1 + 1 = 15. Rows FND-054, FND-060, FND-062–065 and FND-069 are MIXED, not part of this 15-row count; only exact D05-listed values receive their stated sub-disposition, and unlisted values remain UNKNOWN.

## 2. Exact row-family closure requirements

### 2.1 FND-003–011 — AccessController.require (9 rows)

**Observed source:** `src/group_foundation/access_control.py`, direct `AuditEvent` construction at the nine bounded schedule locations. The action is the `permission` argument for denied and allowed authorization outcomes; the code separately checks the target Business, active permission-catalogue definition, registered employee, active assignment, role-permission mapping, identity status, grant and Owner-reserved approval.

**What is established:** the action is not a fixed action literal. It is the exact permission string supplied to `AccessController.require`; the Foundation implementation looks it up in the active `repository.permission_catalog`. The source schedule identifies the nine outcome branches. This does not prove the finite set of callers/permission IDs or production runtime catalogue contents.

**Closure evidence required:**
1. Enumerate all source callers of `AccessController.require`, including compatibility and alternate APIs, with exact argument expressions and actor provenance.
2. Separate the four direct `FoundationApplication` calls from six `AuthorizedPlatformCommandService` injected-controller calls; the latter's concrete Foundation binding remains unproven in the bounded composition audit.
3. For each proven caller, resolve the exact permission ID from its source constant/map and separately prove whether it can be present and ACTIVE in the governed catalogue. Do not infer runtime catalogue contents from tests.
4. Map every branch to its exact event outcome and resource/scope expression; preserve Business target-not-found separately from permission/assignment/identity/grant/Owner-approval denial and allowed outcomes.
5. Prove mutation/read transaction and append failure semantics, stable event identity, same-identity resolution and no-blind-retry behavior for each reachable branch.
6. Keep any caller whose production Foundation binding is not proven as a candidate source call, not a production Foundation producer.

**Disposition:** OPEN / UNKNOWN until exact caller, permission ID, catalogue state, actor/scope and composition evidence are joined.

### 2.2 FND-028–029 — ScopedAccessMixin.require_scope (2 rows)

**Observed source:** `src/group_foundation/scoped_access.py`; event action is the supplied `permission`, while resource type, resource ID and `scope_key` are derived from a typed Foundation `Scope`.

**What is established:** the implementation rejects non-`Scope` input, checks scope existence/consistency, active permission, registered employee, active assignment, role-permission mapping, permission grant, identity state and Owner-reserved approval. Denial append is best-effort and preserves the original denial; the local fixed diagnostic is not alert-delivery evidence.

**What remains unresolved:** the exact permission values and complete caller set; the production binding of injected authorizer Protocols; raw actor compatibility paths; and whether mutation plus audit append shares a transaction for each caller. The bounded caller schedule lists 43 `require_scope` calls across 37 files: four direct Foundation delegations, one builder-defined Group Tool path whose builder has only a test caller in the bounded search, and 38 injected Protocol calls. The composition audit finds no proven production Foundation binding for 39 of those 43 calls. External runtime wiring remains UNKNOWN.

**Closure evidence required:** a caller-to-composition map; exact permission map keys and values; actor provenance; exact Group/Company/Business Scope ancestry; source-specific allowed/denied/not-found tests; transaction and append-failure tests. Do not treat a Protocol call or test fixture as proof of production Foundation emission.

**Disposition:** OPEN / UNKNOWN until concrete composition and exact caller values are proven.

### 2.3 FND-033 — request.authentication_boundary.denied (1 row)

**Observed source:** `src/group_foundation/request_boundary.py::_audit_request_denial`. The event uses actor `SYSTEM`, resource type `authenticated_request`, resource ID equal to the request correlation ID, scope `identity`, and outcome `denied`. It is emitted after trusted request-context/session validation failures; the correlation ID is not a Group/Company/Business scope.

**What is established:** the action and bounded source branch are exact. Existing tests assert that a denied request produces this event, including revoked-session re-entry coverage.

**D05 boundary reconciliation:** D05-W1-EC01-001 §1 covers workforce/workload authentication outcomes and §5 condition 1 expressly requires D02 to enumerate generic request-boundary events and map each to EC-01 or its related class. However, the decision does not name `request.authentication_boundary.denied` as an individually approved action, and the D05-W1-ROW-001 row remains `EC-01 candidate / UNKNOWN / NOT_PROVABLE`. Therefore the broad EC-01 boundary is relevant, but this exact action is not yet row-level approved or technically mapped. D02 must preserve the distinction between generic request-context/session denial and credential-verification failure; the latter must not be used as a substitute classification. Event identity/correlation and append-failure behavior also remain to be established.

**Closure evidence required:** (1) D05 records an explicit row-level disposition for this exact action under EC-01 or its related class, without changing the approved class boundary; (2) D02 maps all trusted request-context/session denial branches and differentiates them from missing-credential and credential-verification failures; (3) establish event identity/correlation and denial append-failure behavior, including known-denial preservation versus ambiguous evidence state; (4) retain `SYSTEM`, `authenticated_request`, correlation-ID resource and `identity` scope provenance; do not coerce identity scope into Group/Company/Business scope.

**Disposition:** OPEN / UNKNOWN pending explicit D05 row-level disposition and D02 source/identity/append mapping. D05's broad EC-01 boundary and explicit D02 enumeration condition are established; exact action approval is not.

### 2.4 FND-055 — GovernanceService._audit (1 row)

**Observed source:** `src/group_foundation/governance.py::_audit`; one helper constructor has four bounded callers: `decision.create`, `decision.transition`, `policy.create`, `policy.transition`.

**Exact caller/source revalidation:**

- The four caller rows remain exactly `decision.create`, `decision.transition`, `policy.create`, `policy.transition`; decision actions are EC-03 and policy actions EC-04. They are not collapsed by their shared helper.
- Decision transition outcomes are finite: `draft`, `submitted`, `under_review`, `approved`, `rejected`, `deferred`, `superseded`, `withdrawn`. Reachable edges: DRAFT→SUBMITTED/WITHDRAWN; SUBMITTED→UNDER_REVIEW/WITHDRAWN; UNDER_REVIEW→APPROVED/REJECTED/DEFERRED/WITHDRAWN; APPROVED→SUPERSEDED; DEFERRED→SUBMITTED/WITHDRAWN; REJECTED/SUPERSEDED/WITHDRAWN terminal.
- Policy statuses are `draft`, `active`, `inactive`, `retired`; reachable edges: DRAFT→ACTIVE/RETIRED; ACTIVE→INACTIVE/RETIRED; INACTIVE→ACTIVE/RETIRED; RETIRED terminal.
- Trusted wrapper actor lineage is mixed and caller-specific: decision create and non-Owner transitions use trusted employee IDs; Owner final decision transitions use Owner principal ID. Policy create/transition wrappers use Owner principal ID after trusted Owner checks. Lower-level governance methods accept caller-supplied actor strings and are not the trusted identity boundary.
- Creation validates `scope_key` against existing Group/Company/Business registries; transition uses persisted record scope. This is bounded scope validation, not a separately typed audit scope.
- The four successful mutation+append pairs are inside repository transactions. The helper generates a fresh random event ID per call, does not pass an explicit correlation ID, and copies transition rationale into the audit `reason` field. Stable event identity across retry and D04 disposition of free-text rationale are not established.
- Invalid transitions, failed Owner/SoD checks and failed preconditions do not reach the helper; these four paths do not emit a separate denial event.
- Existing `tests/test_decision_policy_governance.py` covers lifecycle/SoD, scope rejection, reopen and a broader transaction rollback. It does not inject direct audit append rejection, append-then-error, lost commit acknowledgement or retry identity conflict. Schema migration tests do not fill this producer-fault gap.

**What remains unresolved:** D02 approval of exact actor/principal mapping and correlation semantics; deterministic or explicitly bounded event identity/retry behavior; append rejection/lost-ack/restart characterization; D04 reason-field minimization; and alternate API/reachable-caller completeness beyond the inspected Foundation wrappers.

**Closure evidence required:** (1) approve the four exact action rows and finite transition graphs without expanding either class; (2) bind employee/principal actor forms to trusted contexts and preserve Owner separation; (3) decide event/correlation identity and retry semantics; (4) D04 allowlist or exclude free-text rationale; (5) inject append rejection, append-then-error and commit ambiguity, then verify mutation+event rollback/read-back/restart behavior; (6) enumerate reachable API callers and confirm no alternate raw-actor path is treated as trusted.

**Disposition:** PARTIAL SOURCE/CALLER EVIDENCE; D02 ACTOR/IDENTITY/ACK/RETRY AND D04 MINIMIZATION GATES OPEN. Existing D05 EC-03/EC-04 boundaries unchanged.

**Additional current-main repository/transaction characterization (2026-12-08):**

- `DecisionPolicyService.create_decision`, `transition_decision`, `create_policy` and `transition_policy` each enter `repository.transaction()`, perform the record insert/update, then call the shared `_audit` helper. The helper constructs a fresh `audit:{uuid4().hex}` event and calls `repository.append_audit` without a typed result or explicit read-back.
- `SQLiteRegistryRepository.append_audit` executes the `audit_events` INSERT, maps SQLite integrity failures through `_raise_integrity`, then updates the in-memory model. It does not begin/commit a transaction and returns no acknowledgement. With the path-constructed repository's autocommit connection, a direct append outside an explicit transaction is individually committed; inside the service transaction, it joins the current connection transaction.
- `SQLiteRegistryRepository.transaction()` owns `BEGIN IMMEDIATE/COMMIT` only when the connection is not already in a transaction. Nested calls join the outer transaction without a savepoint or rollback-only marker. If a nested service call raises and the outer owner propagates the exception, the outer transaction rolls back. If an outer caller catches the nested exception inside its transaction block and exits normally, the outer owner can commit earlier mutation statements even though the audit append failed. No inspected FND-055 test exercises this caught-nested-failure case; it is a source-derived transaction-ownership boundary, not evidence that an existing production caller does so.
- When the service owns the transaction and an append exception escapes, the context manager attempts rollback and reloads the in-memory read model. That establishes a local SQLite rollback path for pre-commit append exceptions; it does not resolve a COMMIT that succeeds while its response is lost, nor append-then-error after an independently committed write.
- Existing `tests/test_governance_record_schema_migrations.py` verifies lifecycle persistence after repository reopen and that representative decision/policy audit events remain present. The broader lifecycle/SoD tests do not replace exact FND-055 append-rejection, append-then-error, nested outer-catch, lost-COMMIT-ack, or stable retry-identity tests.

**Additional closure evidence required:**
1. Specify whether FND-055 service methods may be called inside a caller-owned transaction; if yes, define rollback-only/propagation requirements so an audit failure cannot be caught and followed by a partial commit.
2. Add fault-injected tests for append rejection with service-owned transaction, nested append rejection propagated by the outer owner, and nested append rejection caught by the outer owner. The expected atomicity must be an explicit D02 decision before implementation.
3. Separately inject append-then-error and commit-response ambiguity; prove same-event resolution/read-back or retain UNKNOWN. A newly generated UUID on a fresh retry is not proof of same-event idempotency.
4. Preserve the distinction between local transaction rollback and independent witness durability; neither current SQLite tests nor transaction nesting establishes production anchoring.

**Disposition refinement:** PARTIAL LOCAL TRANSACTION SOURCE EVIDENCE; NESTED TRANSACTION FAILURE-PROPAGATION, TYPED ACK, LOST-COMMIT-ACK, RETRY IDENTITY AND D04 REASON-MINIMIZATION GATES OPEN. D05 EC-03/EC-04 boundaries unchanged.

### 2.5 FND-061 — FoundationRegistryToolAuditSink (1 row)

**Observed source:** `src/tia/agents/audit_sink.py::FoundationRegistryToolAuditSink.record_attempt`. The action is fixed as `tia.tool.invoke`; resource is the task ID; scope is derived from a typed Group/Company/Business `Scope`; the event contains metadata/digest references, not raw tool payload bytes.

**What is established (current-main refinement, PR #1146):**
- `FoundationRegistryToolAuditSink` validates non-empty metadata and typed Foundation `Scope`, but does not authenticate its `actor_id`.
- In policy-bound ToolBroker execution, the broker records `context.worker_id` as actor after `FoundationAgentCapabilityAuthorizer.authorize_for_worker` authenticates a workload principal and requires `principal.employee_id == worker_id`; the worker/role allowlists and exact task Scope assignment are checked separately.
- In role-only execution, the broker records `context.role.role_id`. This is a role label, not a Foundation `principal_id` or `employee_id`. It must not be described as the universal ToolBroker actor form.
- Current tests separately prove Foundation authorizer behavior, ToolBroker actor-field selection, runtime dependency wiring, and Foundation sink persistence. No one test proves same-invocation identity continuity through the persisted Foundation event.
- This sink is distinct from `TIAApplication._audit` and the Group Tool witnessed stream.

**What remains unresolved:** authenticated principal/employee/worker/role continuity in one integrated execution; role-only acceptability by action/effect class; exact selected-scope provenance; actual credential provider/issuer/audience/replay configuration; durable configured repository and typed append/read-back acknowledgement; post-adapter side-effect versus terminal audit ordering; and production composition/deployment wiring.

**Closure evidence required:** the current-main four-surface evidence matrix in `W1_FND061_FOUNDATION_TOOL_AUDIT_SINK_SOURCE_CHARACTERIZATION_2026-12-08.md` §11; a post-D02/D05 integrated worker→Foundation→ToolBroker→Foundation sink acceptance test; exact configured sink/repository graph; transaction and acknowledgement semantics; fault tests for append rejection/lost ack after attempt and after adapter entry. Do not infer trusted actor provenance from a typed method signature or role/worker string alone.

**Disposition:** PARTIAL SOURCE/TEST EVIDENCE; OPEN / NOT PROVEN for same-invocation actor continuity, role-only policy, exact scope provenance, append acknowledgement and production composition.

### 2.6 FND-074 — CompanyProvisioningApplicationService.provision (1 row)

**Observed source:** `src/group_operating_systems/strategy/company_provisioning.py`. The service verifies exact Owner approval bound to blueprint version/scope/evidence, then writes registry changes, provisioning record and `company_factory.provision` audit event inside `foundation.repository.transaction()`. The constructor explicitly requires the blueprint and provisioning repositories to share the exact Foundation SQLite connection. The event outcome is `registered_planned`; the record prohibits legal-entity creation, permission grants, workforce/system provisioning and launch.

**Additional exact source/test characterization (main reviewed after PR #1117):**

- `CompanyProvisioningApplicationService.__init__` rejects composition unless the Foundation repository, blueprint repository and provisioning repository hold the exact same `sqlite3.Connection` object.
- `provision()` checks for an existing `(blueprint_id, blueprint_version)` record before and again inside the Foundation transaction. A same-approval repeat after a committed provisioning returns that record; a different approval raises `CompanyProvisioningConflict`.
- The transaction then writes Company/Business registry records, the provisioning row, and finally `AuditEvent(event_id="audit:company-provisioning:{provisioning_id}", action="company_factory.provision", resource_type="company_provisioning", resource_id=provisioning_id, scope_key=scope_key, outcome="registered_planned")`. The correlation ID is passed into the event but is not stored on `CompanyProvisioningRecord`.
- The proposed-platform-Company path invokes `create_company_and_business_as_owner()`, which joins the same repository transaction and appends two separate Owner registry events (Company and Business). Those remain separate EC-06 evidence, not substitutes for the EC-07 provisioning event.
- `SQLiteRegistryRepository.transaction()` owns `BEGIN IMMEDIATE/COMMIT` only when no transaction is already active; on `BaseException` it rolls back an owned active transaction and clears/reloads its in-memory read model. `append_audit()` performs an INSERT and updates the in-memory model; it does not commit or return a typed acknowledgement.
- The current focused test file `tests/test_strategy_company_provisioning.py` has seven tests. It proves successful planned provisioning, same-approval retry after success, exact scope/evidence/Owner checks, API flow and rollback when Business creation fails. It does **not** inject provisioning-event append rejection, append-then-error, commit-response ambiguity, restart/read-back after an uncertain commit, or verify the exact provisioning audit event tuple.
- Identity limit: provisioning and registry IDs are generated with `uuid4()` during the transaction. The event ID is stable only relative to the generated provisioning ID. A committed retry can discover the row by blueprint/version and return the same identity; if the first attempt did not commit and no durable intent was recorded, a later attempt can generate new IDs. The current record does not persist the request correlation ID or a separate caller-supplied idempotency key. Do not claim stable identity across all ambiguous outcomes.

**What is not established:** Foundation audit append rejection behavior in this producer; append-then-error behavior; commit/lost-response classification; process restart read-back under a durable ambiguous outcome; a stable pre-mutation identity for retry when no provisioning row committed; exact event-field assertions; complete source-history proof. The existing rollback test injects Business creation failure, not audit append failure.

**Closure evidence required:**
1. Add a source-level test design for Foundation `append_audit` rejection after registry and provisioning writes; assert same-connection rollback and read-model consistency. Do not change runtime semantics before D02 approves the contract.
2. Separately characterize append-then-error and commit-response ambiguity; do not conflate a pre-COMMIT exception/rollback with a commit that succeeded but whose acknowledgement was lost.
3. D02 must decide the stable idempotency identity available before mutation (or explicitly bound the supported retry guarantee), the mapping from that identity to provisioning/event IDs, and how read-back distinguishes COMMITTED, REJECTED and UNKNOWN. No caller idempotency field or schema is approved by this source review.
4. Test a fresh service/repository instance after process restart for committed retry, duplicate request, mismatched approval and absence/uncertainty of the provisioning row. A committed retry must return the exact same provisioning and event IDs.
5. Assert exact event content: trusted Owner employee actor, exact action/resource/resource ID, blueprint-derived Group/Company scope, outcome, correlation ID, and relationship to the two separate EC-06 registry events.
6. Preserve `registered_planned` as a registry/planning state only; no workforce assignment, legal formation, permission grant, deployment, spending or launch inference.

**Disposition:** PARTIAL SOURCE/TRANSACTION EVIDENCE; APPEND/ACK/IDEMPOTENCY/RECOVERY GATES OPEN.


## 3. Cross-row execution order

1. **FND-074 targeted fault evidence:** it has the clearest bounded same-connection mutation+audit transaction and a test harness. Add only the missing append-rejection/lost-ack/restart characterization after D02 agrees the required identity semantics; do not add a runtime change as part of this source audit.
2. **FND-033 D05 reconciliation:** obtain exact policy disposition for the fixed request-boundary action, preserving its identity-domain scope.
3. **FND-055 helper row expansion:** publish four caller-level D02 rows for EC-03 and EC-04, then add transaction/ack tests.
4. **FND-003–011 and FND-028–029 permission fan-in:** complete permission-ID/caller and production composition evidence. The runtime catalogue must not be guessed.
5. **FND-061 ToolBroker sink:** resolve actor/scope and configured sink/composition before asserting Foundation producer coverage.

This ordering prioritizes source paths with the clearest inspectable transaction boundary and avoids inventing production wiring or policy values.

## 4. Source evidence index and limitations

- `W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md` — exact 77-row disposition and the 15 UNKNOWN rows.
- `W1_D05_FOUNDATION_PRODUCER_ACTION_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md` — bounded 77 direct constructor expressions.
- `W1_D05_HELPER_CALLER_FANIN_REGISTER_2026-12-08.md` — four Governance callers, ten Registry callers and 17 TIA application helper calls.
- `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md` and `W1_EC02_AUTHORIZER_COMPOSITION_BINDING_AUDIT_DRAFT_2026-12-08.md` — 43 require_scope and 10 AccessController.require candidate calls plus composition limits.
- `W1_D05_FOUNDATION_PRODUCER_ACTION_COVERAGE_RECONCILIATION_2026-12-08.md` — bounded class-to-producer coverage and unresolved technical mapping.
- `W1_D05_EC07_WORKFLOW_TASK_OUTPUT_DECISION.md` — Company Factory conditions and non-authorization boundary.
- `W1_A9_PROVIDER_ADAPTER_COMPOSITION_CENSUS_2026-12-08.md` — ToolBroker provider adapter/hook reachability and unresolved runtime composition.
- Source files: `access_control.py`, `scoped_access.py`, `request_boundary.py`, `governance.py`, `tia/agents/audit_sink.py`, `company_provisioning.py`; tests `test_request_boundary.py` and `test_strategy_company_provisioning.py`.

**Validation:** documentation/source reconciliation only. No application source or tests changed or executed. No D05 disposition, runtime behavior, schema/API, permission, provider, credential, key, retention, export, deployment or production setting changed. D02 remains DRAFT / NOT ACCEPTED; A9 remains OPEN / NOT PROVEN; W1/#521 remains OPEN / BLOCKING W2.
