# W1 D02 — Unresolved Foundation Producer Row Closure Queue — 2026-12-08

**Document ID:** D02-W1-UNRESOLVED-ROWS-001  
**Baseline main:** `a1fb1612ade4e32afd3d52d792612c498d93ce45` (2026-12-09; post-PR #1242 FND-055 cleanup quarantine)  
**Status:** BOUNDED SOURCE / TEST RECONCILIATION — D05-W1-FND055-001 / D05-W1-FND061-001 / D05-W1-FND074-001 RECORDED; D02-W1-FND055-002 IMPLEMENTED; D02-W1-FND074-002 APPROVED / MERGED; GENERIC APPEND ACK / READ-BACK CONTRACT NEXT; OTHER D02/D04 GAPS OPEN; NO PRODUCTION AUTHORIZATION  
**Parent:** Issue #521; Master Execution Plan §17.80

## 1. Purpose and boundary

This queue tracks the **11 rows currently marked `UNKNOWN / NOT_PROVABLE`** in `W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md`, plus a separate D02 technical follow-through item for FND-033 after its D05 row-level disposition. It records the bounded D05-W1-FND055-001, D05-W1-FND061-001 and D05-W1-FND074-001 dispositions; it does not change other D05 policy, claim exhaustive producer coverage, or authorize a witness bridge.

The 11 UNKNOWN rows group into two unresolved source families:

- FND-003–011: nine direct `AccessController.require` event expressions whose action is the caller-supplied `permission` value.
- FND-028–029: two `ScopedAccessMixin.require_scope` event expressions whose action is also the caller-supplied `permission` value.

**Separate from the 11 UNKNOWN rows:** FND-033 is a D02 technical follow-through item, not a current UNKNOWN D05 policy row. D05-W1-EC01-002 classifies its exact action `request.authentication_boundary.denied` as EC-01 / `WITNESS_REQUIRED`; its D02 identity/append/acknowledgement work remains open.

FND-055 is no longer part of the UNKNOWN queue. D05-W1-FND055-001 maps its four exact callers across EC-03/EC-04 with a MIXED row-level disposition; its D02 technical gaps remain tracked in §2.4. FND-061 is also no longer an overall UNKNOWN row: D05-W1-FND061-001 gives a MIXED actor/effect disposition, while role-only actor provenance remains UNKNOWN within that mixed row; its D02 technical gaps remain tracked in §2.5. FND-074 is now WITNESS_REQUIRED under D05-W1-FND074-001; its D02 transaction/acknowledgement gaps remain tracked in §2.6.

The UNKNOWN count is 9 + 2 = 11. FND-074 remains a D02 technical follow-through item but is no longer a D05 UNKNOWN row. Permission-ID bounds are a cross-cutting D04/D02 field-contract gap affecting FND-003–011 and FND-028/029; it does not change the D05 row count. Rows FND-054, FND-060, FND-062–065 and FND-069 are MIXED, not part of this count; only exact D05-listed values receive their stated sub-disposition, and unlisted values remain UNKNOWN.

## 2. Exact row-family closure requirements

### 2.1 FND-003–011 — AccessController.require (9 rows)
### 2.1.1 Bounded in-repository dynamic-permission caller expansion — 2026-12-09

Current-main source review of `src/tia/application.py` found 16 call expressions to `TIAApplication._authorize_business` using 11 exact permission values:

| Permission passed to `_authorize_business` | Call-site lines |
|---|---:|
| `tia.request.read` | 116, 124, 140 |
| `tia.request.transition` | 160 |
| `tia.counterparty.read` | 195, 204, 356 |
| `tia.discovery.run` | 238, 254 |
| `tia.website.inspect` | 319 |
| `tia.verification.record` | 334 |
| `tia.rfq.read` | 389 |
| `tia.rfq.submit` | 400 |
| `tia.offer.read` | 459 |
| `tia.risk.review` | 493 |
| `tia.report.generate` | 514 |

These are not 16 direct calls to `AccessController.require`. In `_authorize_business`, the Foundation `check_business_access_as` / `AccessController.require` path is taken only when the requested Business is absent from `foundation.repository.businesses`; it produces the FND-003 target-not-found branch. When the Business exists, TIA delegates to `check_scope_access_as` / `require_scope`, a distinct producer family. Do not map these TIA permissions to FND-004–011 on the basis of this callsite list.

The TIA set is an in-repository source expansion, not proof of all external API/runtime callers, deployed route reachability, active permission-catalogue membership or production composition. It does not close FND-003–011. Exact caller-supplied values to the public FoundationApplication dynamic permission methods remain externally unbounded unless the authoritative ingress/composition inventory proves otherwise.

The separate `AuthorizedPlatformCommandService` six-call family remains unbound to Foundation in non-test source; its four constants are not evidence of active catalogue rows or deployed Foundation events. See the companion characterization note for the exact TIA callsite expansion and branch distinction.


**Observed source:** `src/group_foundation/access_control.py`, direct `AuditEvent` construction at the nine bounded schedule locations. The action is the `permission` argument for denied and allowed authorization outcomes; the code separately checks the target Business, active permission-catalogue definition, registered employee, active assignment, role-permission mapping, identity status, grant and Owner-reserved approval.

**D04/D02 input-boundary finding:** FND-003 checks Business existence before catalogue lookup and copies the supplied permission string into AuditEvent.action. PermissionDefinition has no field validation; create_permission_definition checks only non-empty stripped values; permission_catalog.permission_id is TEXT PRIMARY KEY without a length/grammar CHECK. AuditEvent string fields have no model-level bounds, and FND-005–011 event IDs interpolate actor_id, permission and business_id (sometimes audit count). D04 must approve a finite permission-ID grammar and maximum UTF-8 byte length; D02 must validate before event creation and use opaque bounded event IDs. No limit is selected and no truncation is permitted.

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
### 2.2.1 Bounded TIA caller and exact permission expansion — 2026-12-09

Current-main `src/tia/application.py` contains 23 helper call expressions to `_authorize` / `_authorize_business`, using 17 exact permission values:

| Permission ID | Call-site lines |
|---|---:|
| `tia.request.create` | 106 |
| `tia.request.read` | 116, 124, 140 |
| `tia.request.transition` | 160 |
| `tia.counterparty.create` | 186, 288 |
| `tia.counterparty.read` | 195, 204, 356 |
| `tia.evidence.add` | 222 |
| `tia.discovery.run` | 238, 254 |
| `tia.website.inspect` | 319 |
| `tia.verification.record` | 334 |
| `tia.rfq.create` | 369 |
| `tia.rfq.read` | 389 |
| `tia.rfq.submit` | 400 |
| `tia.offer.receive` | 446 |
| `tia.offer.read` | 459 |
| `tia.analysis.run` | 477 |
| `tia.risk.review` | 493 |
| `tia.report.generate` | 514 |

The seven direct `_authorize` callsites use typed scopes from the request/item/candidate/RFQ/offer or analysis operation. The sixteen `_authorize_business` callsites first resolve a Business; if found, they construct the exact `Scope(business.group_id, business.company_id, business.business_id)` and delegate to `_authorize`. If absent, they use the distinct `check_business_access_as` / FND-003 path instead. Therefore the 23 TIA callsites are source-level candidates for FND-028/FND-029 only on the Foundation-bound `require_scope` branch; they must not be double-counted as `AccessController.require` calls.

This expands exact TIA source permission values only. It does not prove the full set of injected `require_scope` callers, production composition, active permission-catalogue contents, or runtime reachability. The 38 injected authorizer Protocol calls in the broader 43-call schedule remain unbound unless their concrete implementation is proven. FND-028–029 remain UNKNOWN / NOT_PROVABLE.


**Observed source:** `src/group_foundation/scoped_access.py`; event action is the supplied `permission`, while resource type, resource ID and `scope_key` are derived from a typed Foundation `Scope`.

**What is established:** the implementation rejects non-`Scope` input, checks scope existence/consistency, active permission, registered employee, active assignment, role-permission mapping, permission grant, identity state and Owner-reserved approval. Denial append is best-effort and preserves the original denial; the local fixed diagnostic is not alert-delivery evidence.

**What remains unresolved:** the exact permission values and complete caller set; the production binding of injected authorizer Protocols; raw actor compatibility paths; and whether mutation plus audit append shares a transaction for each caller. The bounded caller schedule lists 43 `require_scope` calls across 37 files: four direct Foundation delegations, one builder-defined Group Tool path whose builder has only a test caller in the bounded search, and 38 injected Protocol calls. The composition audit finds no proven production Foundation binding for 39 of those 43 calls. External runtime wiring remains UNKNOWN.

**Closure evidence required:** a caller-to-composition map; exact permission map keys and values; actor provenance; exact Group/Company/Business Scope ancestry; source-specific allowed/denied/not-found tests; transaction and append-failure tests. Do not treat a Protocol call or test fixture as proof of production Foundation emission.

**Disposition:** OPEN / UNKNOWN until concrete composition and exact caller values are proven.

### 2.3 FND-033 — request.authentication_boundary.denied (1 technical follow-through row)

**D05 disposition:** D05-W1-EC01-002 (2026-12-09) explicitly classifies this exact action under EC-01 with row-level disposition **WITNESS_REQUIRED**. It is no longer an UNKNOWN D05 policy row and is excluded from the 14-row UNKNOWN count.

**Observed source:** `src/group_foundation/request_boundary.py::_audit_request_denial`. The event uses actor `SYSTEM`, resource type `authenticated_request`, resource ID equal to the request correlation ID, scope `identity`, and outcome `denied`. It is emitted only after the two characterized trusted request-context/session validation failure branches; the correlation ID is not a Group/Company/Business scope.

**D02 technical closure remains OPEN:** map both branches and all reachable callers; preserve distinction from missing-credential / credential-verifier failure and the separate session-revocation event; define stable event identity and same-event resolution; fault-test append rejection, append-then-error and lost acknowledgement, including the two-write immediate-validation branch. A known denial must not be silently replaced by evidence-channel failure; ambiguous persistence remains UNKNOWN.

**D04 / scope conditions remain OPEN:** preserve `SYSTEM`, `authenticated_request`, opaque `identity` scope and fixed non-secret reason. This decision does not approve actor, resource ID or correlation ID for witness metadata. No witness append or completeness claim may proceed until the existing opaque-scope rule can resolve the source value exactly without inference or widening.

**Disposition:** D05 policy classification CLOSED; D02 source/identity/append semantics OPEN. No runtime witness mapping, schema, resolver, provider, key, retention, export or production operation is authorized.

### 2.4 FND-055 — GovernanceService._audit (D05 disposition closed; D02 technical follow-through remains)

**Observed source:** `src/group_foundation/governance.py::_audit`; one helper constructor has four bounded callers: `decision.create`, `decision.transition`, `policy.create`, `policy.transition`.

**D05-W1-FND055-001 (2026-12-09):** D05 classifies `decision.create` and `policy.create` as FOUNDATION_ONLY draft creation; `decision.transition` as MIXED (WITNESS_REQUIRED for `submitted`, `under_review`, `approved`, `rejected`, `deferred`, `superseded`; FOUNDATION_ONLY for `withdrawn`); and `policy.transition` as WITNESS_REQUIRED for `active`, `inactive`, `retired`. This closes only the exact D05 action/outcome classification for this helper row. It does not establish trusted actor provenance, authorization at the source boundary, production witness mapping or D02 technical closure.

**Exact caller/source revalidation remains unchanged:**

- The four caller rows remain exactly `decision.create`, `decision.transition`, `policy.create`, `policy.transition`; decision actions are EC-03 and policy actions EC-04.
- Decision transition outcomes are finite: `draft`, `submitted`, `under_review`, `approved`, `rejected`, `deferred`, `superseded`, `withdrawn`. Reachable edges: DRAFT→SUBMITTED/WITHDRAWN; SUBMITTED→UNDER_REVIEW/WITHDRAWN; UNDER_REVIEW→APPROVED/REJECTED/DEFERRED/WITHDRAWN; APPROVED→SUPERSEDED; DEFERRED→SUBMITTED/WITHDRAWN; REJECTED/SUPERSEDED/WITHDRAWN terminal.
- Policy statuses are `draft`, `active`, `inactive`, `retired`; reachable edges: DRAFT→ACTIVE/RETIRED; ACTIVE→INACTIVE/RETIRED; INACTIVE→ACTIVE/RETIRED; RETIRED terminal. No new action values or event classes are introduced.
- Invalid transitions, failed Owner/SoD checks and failed preconditions do not reach the audit helper; these four paths do not emit a separate denial event.
- Existing `tests/test_decision_policy_governance.py` covers lifecycle/SoD, scope rejection, reopen and broader transaction rollback. The associated nested-savepoint regressions now exercise append-then-error rollback across all four exact helper callers (`decision.create`, `decision.transition`, `policy.create`, `policy.transition`), asserting the caller-owned outer write commits while each failed nested mutation and its audit append disappear.
- Trusted wrapper actor lineage remains mixed and caller-specific. Lower-level governance methods still accept caller-supplied actor strings and are not the trusted identity boundary.
- Creation validates `scope_key` against existing Group/Company/Business registries; transition uses persisted record scope.
- The helper still generates a fresh random event ID, does not explicitly pass correlation ID and copies transition rationale into audit `reason`. Stable retry identity, actor/principal mapping, caller completeness and D04 rationale minimization remain open.

**D02-W1-FND055-001 decision (2026-12-09):** the SQLite reference adapter now uses a uniquely named SAVEPOINT for every nested `SQLiteRegistryRepository.transaction()` scope. Successful nested work releases its savepoint but remains subject to the outer transaction's eventual commit/rollback. A nested failure rolls back to and releases only that savepoint, then reloads the in-memory read model from the connection's current transaction view. This permits an outer caller to catch a nested exception and commit unrelated earlier outer work without committing the failed nested mutation or its audit append. The same savepoint behavior applies when the outer transaction was opened directly by the connection owner.

**Implementation / tests in the associated PR:** a fault-injected append-then-error regression proves that the nested decision and inserted audit event are both rolled back while an earlier outer decision can still commit; a nested-success/outer-rollback test proves outer ownership is retained; caller-owned connection tests prove success and failure both preserve the caller's transaction ownership.

**What remains unresolved:** D02 approval/implementation of cleanup-failure handling and RELEASE SAVEPOINT coverage; outer rollback-only/quarantine semantics; read-model invalidation; caller-visible original-vs-cleanup error precedence; typed COMMITTED / REJECTED / UNKNOWN acknowledgement; lost-COMMIT-ack and restart/read-back resolution; stable event identity and retry semantics; actor/principal binding; D04 free-text rationale minimization; alternate API/reachable-caller completeness. The PR #1236 test proves the ROLLBACK TO failure hazard in the local SQLite reference path; the D02 remediation proposal recommends rollback-only/quarantine but is not approved. Savepoint rollback remains no evidence of independent witness durability or production database conformance.

**Disposition:** NORMAL NESTED SQLITE REFERENCE-ADAPTER FAILURE ISOLATION IMPLEMENTED; ROLLBACK-TO CLEANUP-FAILURE HAZARD CHARACTERIZED BY PR #1236; D02 REMEDIATION PROPOSAL DRAFTED / NOT APPROVED. FND-055 remains PARTIAL / OPEN for cleanup failure policy, acknowledgement, retry identity, actor mapping, D04 minimization and independent assurance. D05 EC-03/EC-04 boundaries unchanged.

### 2.5 FND-061 — FoundationRegistryToolAuditSink (D05 disposition MIXED; D02 technical follow-through remains)

**Observed source:** `src/tia/agents/audit_sink.py::FoundationRegistryToolAuditSink.record_attempt`. The action is fixed as `tia.tool.invoke`; resource is the task ID; scope is derived from a typed Group/Company/Business `Scope`; the event contains metadata/digest references, not raw tool payload bytes.

**D05-W1-FND061-001 (2026-12-09):** policy-bound READ_ONLY tool invocations are FOUNDATION_ONLY; policy-bound INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT invocations are WITNESS_REQUIRED; role-only invocations using role_id as the Foundation event actor remain UNKNOWN / NOT_PROVABLE for all effect classes and are not accepted for EC-08 attributable-actor closure. This is a future policy eligibility disposition, not a runtime block or live witness mapping.

**What is established (current-main refinement, PR #1146):**
- `FoundationRegistryToolAuditSink` validates non-empty metadata and typed Foundation `Scope`, but does not authenticate its `actor_id`.
- In policy-bound ToolBroker execution, the broker records `context.worker_id` as actor after `FoundationAgentCapabilityAuthorizer.authorize_for_worker` authenticates a workload principal and requires `principal.employee_id == worker_id`; the worker/role allowlists and exact task Scope assignment are checked separately.
- In role-only execution, the broker records `context.role.role_id`. This is a role label, not a Foundation `principal_id` or `employee_id`. It must not be described as the universal ToolBroker actor form.
- New bounded integrated regression in `tests/test_tia_foundation_authorizer.py` drives a real `SQLiteAgentTaskStore.enqueue()` / `claim()` / `TIAAgentTaskWorker.run_once()` path through the real `FoundationAgentCapabilityAuthorizer`, ToolBroker and concrete `FoundationRegistryToolAuditSink`. The task store and invocation ledger share the exact SQLite connection. It asserts the authenticated employee equals the claimed worker, the lease-generated attempt ID reaches the persisted `started` and `completed` events, and the adapter still receives the distinct role ID. This closes the in-process reference task-claim/actor-continuity slice.
- This sink is distinct from `TIAApplication._audit` and the Group Tool witnessed stream.

**What remains unresolved:** typed workload-actor representation/provenance for any future role-only acceptance; generic ToolBroker effect/fencing enforcement for ungoverned role-only tasks with injected effectful adapters; persisted effect-class binding; independent proof of exact selected-scope provenance before task creation; external credential provider/issuer/audience/replay configuration; independently durable configured audit repository and typed append/read-back acknowledgement; append rejection/lost-ack handling after start and terminal adapter outcomes; and production composition/deployment wiring.

**Closure evidence required:** preserve the current-main policy-bound integrated regression proving worker/attempt identity through the concrete Foundation sink; add typed actor-kind/effect-class event binding and the approved minimized metadata contract; prove exact scope provenance at task creation; identify the configured sink/repository graph; define transaction and acknowledgement semantics; fault-test append rejection/lost ack after start and after adapter entry. Any future role-only acceptance requires a separate D05 decision and integrated persisted-event test. Do not infer trusted actor provenance from a typed method signature or role/worker string alone.

**Disposition:** D05 ROW-LEVEL POLICY DISPOSITION MIXED; POLICY-BOUND SQLITE REFERENCE TASK-CLAIM / ACTOR-CONTINUITY SLICE TESTED; ROLE-ONLY ACTOR NOT ACCEPTED FOR EC-08 ATTRIBUTABLE-ACTOR CLOSURE. FND-061 REMAINS PARTIAL / OPEN for typed actor/effect contract, trusted scope provenance, provider/issuer configuration, independent audit durability/acknowledgement and production composition.

### 2.6 FND-074 — CompanyProvisioningApplicationService.provision (D05 WITNESS_REQUIRED; D02 technical follow-through remains)

**Observed source:** `src/group_operating_systems/strategy/company_provisioning.py`. The service verifies exact Owner approval bound to blueprint version/scope/evidence, then writes registry changes, provisioning record and `company_factory.provision` audit event inside `foundation.repository.transaction()`. The constructor explicitly requires the blueprint and provisioning repositories to share the exact Foundation SQLite connection. The event outcome is `registered_planned`; the record prohibits legal-entity creation, permission grants, workforce/system provisioning and launch.

**D05-W1-FND074-001 (2026-12-09):** this exact Owner-approved Company Factory provisioning event is WITNESS_REQUIRED for future implementation. It records Company/Business registry creation plus a provisioning record under one transaction. It does not represent legal formation, workforce assignment, permission grant, deployment or operational launch. This closes D05 row classification only; D02 transaction acknowledgement/read-back and production evidence remain open.

**Existing current-main evidence plus branch regression proposed in this increment:**

- `test_platform_company_and_business_are_created_atomically_as_planned` asserts the exact provisioning event tuple: stable event ID derived from the committed provisioning ID, trusted Owner employee actor, action/resource/resource ID, Group scope, outcome, reason, timestamp and correlation ID. It also proves same-approval retry returns the same result and does not append another provisioning event.
- `test_audit_append_rejection_rolls_back_company_business_and_provisioning` injects an append rejection after Company/Business/provisioning writes and asserts no registry, provisioning or provisioning-audit mutation survives.
- `test_audit_append_then_error_rolls_back_all_provisioning_writes` inserts the audit row then raises before transaction commit; it asserts the same rollback result. This characterizes a pre-COMMIT lost append acknowledgement, not a successful COMMIT with a lost response.
- `test_committed_retry_survives_fresh_file_backed_composition` backs up a committed fixture, constructs fresh Foundation/service/repository objects on a fresh file-backed connection, and proves same-approval retry returns the same provisioning and event IDs while a different valid approval is rejected without state mutation. This is a fresh composition over a committed database snapshot, not an OS process-kill/restart experiment.
- `test_successful_commit_with_lost_ack_retries_after_blueprint_supersession` executes the real COMMIT and then raises an OperationalError, closes the faulting connection, opens a fresh file-backed connection/composition, creates a newer Blueprint version for the same brief/scope, then retries the original blueprint/version and approval. It proves the same prior provisioning record and one exact original event remain with no duplicate Company/Business rows; a different approval conflicts. `test_new_blueprint_version_between_validation_and_transaction_blocks_old_version` injects supersession after the precheck but before transaction entry and proves the in-transaction latest-version recheck prevents writes. This is reference SQLite lost-commit-ack/revalidation evidence only.
- `test_atomic_rollback_removes_company_if_business_creation_fails` proves rollback for an earlier registry failure.
- The new nested-savepoint regression injects append-then-error inside a caller-owned outer transaction. It proves the failed provisioning's Company, Business, provisioning record and audit events are rolled back to the nested savepoint while unrelated outer work can still commit.

**D02-W1-FND074-001 bounded technical evidence increment (not a phase-acceptance decision):** the above evidence demonstrates owned-transaction append rejection/append-then-error rollback, exact committed event content, fresh-composition committed retry and caller-owned nested failure isolation in the SQLite reference adapter. It does not choose a production persistence provider or define generic commit acknowledgement semantics.

**What remains unresolved:** typed COMMITTED / REJECTED / UNKNOWN append/commit result; independent exact-event read-back/history completeness; actual OS process-kill/restart; independent audit witness durability; production database conformance; Successful-COMMIT/lost-ack retry and the supersession edge are covered in the SQLite reference adapter by D02-W1-FND074-002, merged by PR #1244. The stable intent key (blueprint_id, blueprint_version) is already backed by a UNIQUE constraint and checked before/inside the transaction; it is not an open gap. D02-W1-FND074-002 now resolves the supersession retry edge. Existing file-backed snapshot evidence must not be promoted to process-restart proof.

**Closure evidence required:**
1. Treat (blueprint_id, blueprint_version) as the existing stable business-intent key; it is backed by UNIQUE and checked before/inside the shared transaction. No new idempotency field/schema is proposed.
2. The reference fault-injection test now simulates successful COMMIT with lost acknowledgement and proves fresh-connection retry resolves the same provisioning record and one exact event through the stable key; CI must remain green for this regression.
3. Separately characterize actual process-kill/restart and exact-event read-back/history completeness; do not conflate these with append-then-error rollback before COMMIT or file-backed snapshot composition.
4. Define typed append/commit outcome and preserve the existing exact event tuple assertions.
5. **COVERED by D02-W1-FND074-002:** characterize retry after a newer Blueprint version supersedes the previously provisioned version; same approval returns the prior record, mismatched approval conflicts, and no duplicate event/registry rows are created.
6. Preserve `registered_planned` as a registry/planning state only; no workforce assignment, legal formation, permission grant, deployment, spending or launch inference.
7. Keep independent witness durability and production adapter conformance under the shared D02/W1 gate.

**Disposition:** D05 ROW CLASSIFICATION WITNESS_REQUIRED; D02 PARTIAL / OPEN. The local SQLite reference path now has append-failure rollback, exact event, stable blueprint/version idempotency, committed fresh-composition retry, nested caller-owned savepoint evidence, successful-COMMIT/lost-ack retry and D02-W1-FND074-002 supersession retry. Typed acknowledgement, independent exact-event read-back, actual OS process restart, independent assurance and production conformance remain open.

## 3. Cross-row execution order

1. **FND-074 D02 commit-unknown closure:** D05 row classification is WITNESS_REQUIRED under D05-W1-FND074-001. Owned/nested append rejection and append-then-error rollback, exact event fields, nested SAVEPOINT isolation and fresh file-backed committed retry are covered. Stable intent identity is already blueprint_id/version, enforced by UNIQUE and checked before/inside the transaction. The successful-COMMIT/lost-ack reference test now executes COMMIT then raises, closes the faulting connection and proves fresh-connection retry returns the same provisioning record and one exact event. D02-W1-FND074-002 now resolves the supersession retry edge: a prior committed same-approval intent is returned before latest-version/DRAFT gates, while mismatched approval conflicts and never-provisioned superseded versions remain rejected. The merged lost-COMMIT-ack test creates a newer Blueprint version before retry and proves no duplicate event/registry writes. Remaining work is typed append acknowledgement, independent exact-event read-back, actual OS process-kill/restart, independent durability and production conformance.
2. **FND-033:** D05 fixed request-boundary action classification is closed by D05-W1-EC01-002; D02 identity/append/acknowledgement technical follow-through remains open.
3. **FND-055:** D05 four-caller EC-03/EC-04 row classification is closed by D05-W1-FND055-001. D02 normal nested SAVEPOINT behavior remains implemented/tested. D02-W1-FND055-002 is implemented by PR #1242, merged as `a1fb1612ade4e32afd3d52d792612c498d93ce45`. Final PR head `56521b5938bf0f857cf71cb7bc526400c9578da2` passed Final Enterprise Batch #48382060249 (1,016 passed, 0 failures/errors/skips); Activity Ledger #48382060487 succeeded. PR #1240's stale RELEASE characterization was closed as superseded; the merged PR includes the approved RELEASE failure quarantine regression. Actor/principal mapping, stable event identity, typed append acknowledgement, exact-event read-back and independent assurance remain open.
4. **FND-003–011 and FND-028–029:** complete caller/permission/catalogue/production-composition evidence. D04 must approve a finite permission-ID grammar and maximum UTF-8 byte length; D02 must validate before event creation and avoid raw actor/permission/business interpolation in event IDs. The active runtime catalogue must not be guessed.
5. **FND-061:** D05 actor/effect row classification is MIXED under D05-W1-FND061-001. D02 must bind typed actor kind/effect class, preserve worker/role/principal/employee distinction, prove task-scope provenance, issuer/provider configuration, audit acknowledgement/read-back/durability and production composition. Role-only actor remains UNKNOWN within the mixed row.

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

**Validation:** the original row-count/source reconciliation is documentation-only. The current PR branch adds the bounded D02-W1-FND074-002 Company Factory retry-ordering change and its lost-COMMIT-ack-after-supersession regression; no schema/API/permission/provider/credential/key/retention/export/deployment/production setting changes. PR/CI pending; no local test run claimed. D02-W1-FND055-002 is merged; other D02 technical items remain OPEN / PARTIAL. A9 remains OPEN / NOT PROVEN; W1/#521 remains OPEN / BLOCKING W2.


## 4. Current-main count reconciliation — 2026-12-09

Following D05-W1-EC01-002, D05-W1-FND055-001, D05-W1-FND061-001 and D05-W1-FND074-001 and the 77-row recount recorded in `W1_D05_FND033_ROW_DISPOSITION_AND_77_ROW_COUNT_RECONCILIATION_2026-12-09.md`, the 11-row UNKNOWN queue is explicitly separated from D02 technical follow-through for FND-033, FND-055, FND-061 and FND-074. The two remaining UNKNOWN source families account for all 11 rows: nine FND-003–011 rows and two FND-028–029 rows. No row status or technical requirement is changed by this editorial correction.


**D02-W1-FND074-002 implementation checkpoint (2026-12-09):** the service now resolves a prior same-approval committed intent before latest-version/DRAFT gates, rechecks the exact Blueprint snapshot/latest/DRAFT inside the transaction for new provisioning, and rejects a different approval. The successful-COMMIT/lost-ack regression creates a newer version before retry. Merged PR #1244 as `8e35b1b523b963166c5a011e0c1d7610d1615228`; final head `e2a40706acf28d5019d39ca01c298f4c7dbde739` passed Final Enterprise Batch #48385576015 (1,017 passed, 0 failures/errors/skips); Activity Ledger #48385576098 succeeded. Generic append/commit acknowledgement and independent exact-event read-back remain gated by the A10 contract and cross-domain reviews.


**FND-074 supersession retry merge closeout (2026-12-09):** D02-W1-FND074-002 merged by PR #1244 as `8e35b1b523b963166c5a011e0c1d7610d1615228`. Final PR head `e2a40706acf28d5019d39ca01c298f4c7dbde739` passed Final Enterprise Batch #48385576015: 1,017 passed, 0 failures, 0 errors, 0 skipped. Activity Ledger #48385576098 succeeded. Retry-after-supersession and the validation/transaction race are now closed for the SQLite reference adapter. Generic typed append/commit acknowledgement, independent exact-event read-back, actual process restart, independent durability and production conformance remain open.


## 5. EC-02 permission identifier boundary implementation update — 2026-12-13

D04-W1-EC02-002, D02-W1-EC02-001 and ARCHSEC-W1-EC02-001 are recorded. PR #1427 merged as `e903f2af1c4bd67b1a1a1e3ba2bc2cbb3755f883`, exact tested head `017b44a3f692cf01c945417312149b78b0fd421c`; Foundation Audit Contract, Final Enterprise Batch, D05 Census, PostgreSQL Persistence Conformance and Append Event checks passed.

The shared validator now bounds permission syntax to case-preserving ASCII alphanumeric segments, hyphen/underscore within segments, dot/colon separators and 128 UTF-8 bytes. It is enforced before FND-003–011/FND-028–029 authorization AuditEvent construction and at permission catalogue, role mapping, individual/scoped grant and InMemory/SQLite repository write boundaries. Invalid inputs produce a fixed validation error and no authorization event. FND-005–011 event IDs no longer interpolate actor/permission/Business identifiers. Existing `provider_usage:AI-01:classification` remains valid.

**Queue impact:** this closes the unbounded permission-input/event-ID minimization sub-gap only. It does not prove a finite active production permission catalogue, external/public caller completeness, injected Foundation composition, exact actor/scope provenance or D02 typed append/commit/read-back/restart semantics. Therefore FND-003–011 and FND-028–029 remain UNKNOWN / NOT_PROVABLE and remain in the 11-row closure queue. The 11 rows are not reduced by syntax validation alone.


## 6. EC-02 synchronous append and FND-074 next dependency — 2026-12-13

### 6.1 EC-02 synchronous authorization append implementation

PR #1432 is merged as `066f50c8ac6f15dc1fb263b68b034e0f712a21aa`; its exact tested head `a2a7c6ba7456fe747e406595fa015f18cd305549` passed PostgreSQL Persistence Conformance (465 tests), Final Enterprise Batch (1,053 passed; zero failures/errors/skips), D05 AST Census and Project Activity Ledger. PR #1433 records the runtime reconciliation.

For the bounded synchronous read-only evaluation paths FND-003–011/FND-028–029, `AccessController.require` and `ScopedAccessMixin.require_scope` now require a matching typed `COMMITTED` Foundation append receipt on allowed outcomes. Denial/not-found remains primary when the append is not confirmed. PostgreSQL adapter facades delegate to the Foundation append-once store. Caller-owned active transactions remain UNKNOWN/NOT_OWNED and cannot authorize.

**Queue impact:** this closes only the bounded synchronous evaluation append-ack sub-gap. It does not close the 11 D05 UNKNOWN rows, prove caller/catalogue/composition coverage, implement complete history/read-back for every source, or close global D02. FND-030/031 mutating grant/revoke paths are excluded.

### 6.2 FND-074 transaction-bound append is a different contract path

FND-074 `company_factory.provision` writes Company/Business registry state, a `CompanyProvisioningRecord` and its Foundation audit event under one shared SQLite transaction. Its event class remains WITNESS_REQUIRED under D05-W1-FND074-001. The standalone `append_audit_once` operation used for EC-02 synchronous authorization must not be called from this caller-owned transaction: the PostgreSQL adapter correctly returns UNKNOWN/NOT_OWNED, and treating that as a successful staged append would violate transaction ownership.

The next bounded design artifact is `W1_D02_FND074_TRANSACTION_BOUND_TYPED_APPEND_DESIGN_DECISION_2026-12-13.md`. It records the exact source event tuple, stable intent identity requirement, staged/final receipt lifecycle, same-event exact read-back and D01 UNKNOWN posture. It is a source-specific design decision for continued reference-adapter planning only; it does not authorize a producer migration, witness bridge, production provider or deployment.

The existing `FoundationAuditAppendPort` SQLite reference review also identifies unresolved generic adapter gaps: begin failure must not become REJECTED without absence proof; append error inside a caller transaction must preserve a resolvable transaction reference; staged resolution must survive adapter restart; and FOUND_CONFLICT must not collapse into REJECTED. The current adapter uses a separate reference table and is not yet a drop-in transaction-bound implementation for the legacy `audit_events` table.

**Next dependency-safe execution order:**
1. D04-W1-FND074-001, D01-W1-FND074-001 and ARCHSEC-W1-FND074-001 record the bounded field, UNKNOWN and internal design dispositions.
2. PR #1436 corrected the bounded SQLite reference adapter gaps 3.2/3.3; its exact-head Foundation Contract tests (66) and Final Enterprise Batch (1,053, zero failures/errors/skips) passed. This does not prove OS process restart or production adapter conformance.
3. Conduct the post-correction Architecture/Security re-review of transaction-owner semantics and the same-system-of-record adapter boundary.
4. Integrate a typed receipt into the existing Company Factory/Foundation transaction without creating a second audit system of record; require exact event-ID lookup against the same authoritative audit table.
5. Add actual process-kill/restart and commit-ambiguity tests; keep any witness-required completion separate until a governed bridge and independent failure-domain evidence exist.

FND-033 remains the next source-specific request-boundary follow-through after FND-074; FND-055 and FND-061 remain partial/open. No generic producer migration is authorized by this queue update.


### 6.3 FND-074 stable-content amendment — 2026-12-13

A second design review found that a deterministic event ID by itself does not stabilize immutable event content across a definite rollback/retry: the current service generates a random provisioning ID and a new `created_at` timestamp per attempt. D02-W1-FND074-002 therefore requires a durable source-owned `CompanyProvisioningIntent` keyed by `(blueprint_id, blueprint_version)`, created before the main provisioning transaction. It binds the exact approval request, actor, scope, correlation reference, deterministic IDs and one immutable intent timestamp.

The public synchronous provisioning service must own the outermost transaction and fail closed before side effects when invoked inside a caller-owned transaction. The main transaction must write Company/Business rows, the provisioning record, the same-table Foundation event and the intent COMMITTED transition atomically. Recovery compares the intent, provisioning record, all referenced Company/Business rows and the exact event.

D04-W1-FND074-002 sets the correlation reference bound (1–128 UTF-8 bytes, no C0 controls/DEL/NUL/line breaks) and defines the intent timestamp. D01-W1-FND074-002 defines all-record recovery. ARCHSEC-W1-FND074-002 accepts the design direction but blocks runtime/schema implementation until exact same-table adapter and all-record/process-restart tests are specified. No schema migration or runtime producer change is authorized by these design records.
