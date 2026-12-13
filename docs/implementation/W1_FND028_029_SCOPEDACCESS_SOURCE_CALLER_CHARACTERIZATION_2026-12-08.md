# FND-028–029 — ScopedAccessMixin.require_scope Source and Caller Characterization

**Date:** 2026-12-09  
**Baseline:** current `main` at `db011450ceafec41378cc6c7fd3e71a4874aa05f` (post-PR #1231); original caller census retained  
**Status:** BOUNDED SOURCE / CALLER RECONCILIATION — D05 ROWS UNKNOWN; D02 CONTRACT OPEN  
**Related:** D05-W1-EC02-001; FND-028–029 in `W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md`; `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`; `W1_EC02_AUTHORIZER_COMPOSITION_BINDING_AUDIT_DRAFT_2026-12-08.md`; `W1_D02_UNRESOLVED_FOUNDATION_PRODUCER_ROW_CLOSURE_QUEUE_2026-12-08.md`.

## 1. Scope and decision boundary

This note characterizes the two direct `AuditEvent` expressions in `ScopedAccessMixin.require_scope`: the shared denial constructor (FND-028) and the successful authorization constructor (FND-029). It adds a bounded source/composition interpretation for the 43 caller expressions already scheduled in the D05 draft. It does not change EC-02 membership, D05 row dispositions, production composition, permission-catalogue state, or witness eligibility.

Both D05 rows remain **UNKNOWN / NOT_PROVABLE**. The EC-02 class decision includes allow/deny/target-not-found evaluations from `require_scope`, but the event action is the exact evaluated `permission` argument. The class-level decision does not establish all reachable callers, all exact permission IDs, active catalogue membership, or the concrete Foundation binding of injected authorizer Protocols.

## 2. Exact shared producer behavior

Source: `src/group_foundation/scoped_access.py::ScopedAccessMixin.require_scope`.

### 2.1 Scope normalization and event identity

The method first requires an actual Foundation `Scope` instance. A non-`Scope` argument raises `TypeError` before either audit constructor; it does not emit FND-028 or FND-029.

For a typed Scope, the helper derives event fields without parsing or inventing hierarchy:

- `resource_type`: `business` when `scope.business_id` is present; otherwise `company` when `scope.company_id` is present; otherwise `group`.
- `resource_id`: the corresponding Business ID, Company ID or Group ID.
- `scope_key`: `business:{business_id}`, else `company:{company_id}`, else `group:{group_id}`.
- `action`: the exact `permission` argument.
- `actor_id`: the exact `actor_id` argument.

The `_scope_exists` check verifies the Group exists; a Company exists and belongs to that Group; and a Business exists and belongs to that Group and Company. An inconsistent/nonexistent typed scope is audited as a denial using the requested Scope-derived resource/scope fields; it is not silently rewritten to a parent scope.

### 2.2 FND-028 — shared denial constructor

The denial helper creates one event shape with `event_id=f"scope-authz-denied:{uuid4().hex}"`, exact caller actor and permission, Scope-derived resource type/resource ID and scope key, `outcome="denied"`, and a fixed reason selected by the failing branch.

The helper is invoked for these eight authorization failure conditions:

1. Requested Group/Company/Business scope does not exist or is inconsistent → `RecordNotFoundError`.
2. Permission is absent from the catalogue or not ACTIVE → `AccessDeniedError`.
3. Actor is not a registered employee → `AccessDeniedError`.
4. No active role assignment covers the requested scope → `AccessDeniedError`.
5. No active Owner-approved role-permission mapping covers the action and scope → `AccessDeniedError`.
6. No active subject permission grant covers the scope → `AccessDeniedError`.
7. A matching workforce identity exists but is not ACTIVE → `AccessDeniedError`.
8. Permission is Owner-reserved but no approved Owner decision matches both action and exact scope key → `AccessDeniedError`.

The workforce-identity check is conditional: absence of a matching `PrincipalIdentity` row does not itself cause this branch to deny. Owner approval is conditional on the active PermissionDefinition's `owner_reserved` flag. A non-`Scope` argument is a separate input-contract error and is not one of these eight audited denial conditions. Preserve target-not-found separately from authorization denial.

### 2.3 FND-029 — allowed constructor

If all checks pass, the method directly appends `event_id=f"scope-authz-allowed:{uuid4().hex}"`, exact caller actor and permission, the same Scope-derived resource type/resource ID and scope key, and `outcome="allowed"`. No reason is supplied. This records successful authorization evaluation only; it does not prove that the downstream operation or mutation succeeded.

## 3. Append, transaction and retry behavior

**Denial path:** FND-028 calls `_append_denial_audit`. The helper catches an append exception, attempts a fixed payload-free logger diagnostic containing only a failure code and exception type, and swallows logger-handler exceptions. The original `AccessDeniedError` or `RecordNotFoundError` remains the caller-visible denial even when append and diagnostic logging both fail.

This is best-effort local diagnostic behavior. It is not durable denial evidence, an independent witness, alert delivery, an operational acknowledgement, or an on-call signal. Existing `tests/test_scoped_access_control.py` exercises representative append/logging failure preservation; it does not establish every denial branch's exact event tuple or production adapter behavior.

**Allowed path:** FND-029 calls `repository.append_audit` directly after the checks. The append exception is not caught by `require_scope`; it can prevent successful return and surface to the caller. The method does not translate this to a typed authorization-evidence UNKNOWN result or resolve append-then-error/lost-commit ambiguity.

**Shared limits:**
- Both event IDs are newly generated UUIDs. There is no caller idempotency key, deterministic retry identity or same-event read-back.
- The method does not open a repository transaction around the authorization checks and event append.
- The repository Protocol exposes `append_audit -> None`; no typed COMMITTED / REJECTED / UNKNOWN acknowledgement is available here.
- No inspected source or focused test proves same-event retry, append-then-error resolution, lost-COMMIT-ack resolution or restart reconciliation for this producer.
- The authorization event is separate from the subsequent business/service audit event and downstream mutation. A successful FND-029 row must not be treated as proof of downstream success.

## 4. Bounded caller and composition findings

The current D05 draft records **43 actual `require_scope` call expressions across 37 source files** after excluding Protocol and method definitions. This is a bounded code-search/source inspection schedule, not an AST/dataflow proof or an exhaustive runtime call graph.

| Caller class | Count | What is established | What remains unproven |
|---|---:|---|---|
| Direct Foundation access-controller delegations | 4 | Three expressions are in `src/group_operating_systems/tools/foundation_context.py` and call `foundation_application.access.require_scope`; one is `FoundationApplication.check_scope_access_as` calling its owned `self.access.require_scope`. | The two audit-witness adapter methods in `foundation_context.py` are concrete Foundation calls, but their production construction/reachability is not established by the bounded composition search. |
| Builder-defined Group Tool authorizer | 1 | `build_foundation_group_tool_broker` constructs `FoundationGroupToolAuthorizer`, which delegates to `foundation_application.access.require_scope`. | The builder has no non-test caller found in the bounded search; this is not an established production binding. |
| Injected authorizer Protocol calls | 38 | Source call expressions and actor/permission/scope expressions are recorded in the five batches of the D05 caller schedule. | Concrete Foundation binding is unproven for these calls; they remain candidate callers, not proven Foundation producers. |

The 43 call expressions are not 43 event constructors. They converge on the shared `ScopedAccessMixin.require_scope` producer only where a concrete Foundation binding is proven. Do not infer Foundation audit emission from a Protocol method name or type annotation.

### 4.1 Direct Foundation adapters in `foundation_context.py`

- `FoundationGroupToolAuthorizer.require_scope` delegates to `self.foundation.access.require_scope(actor_id, permission, scope)`.
- `FoundationAuditAppendWitnessAuthorizer.authorize` first revalidates the session, matches the employee/principal in the event, then delegates using the configured `permission_ref` and a Scope built from the event's Group/Company/Business fields.
- `FoundationAuditAppendWitnessAuthorizer.authorize_envelope` is recovery-only, revalidates the session, and delegates using the configured `permission_ref` and Scope values read from the minimized envelope.

These are concrete Foundation delegations, but production reachability must be traced through actual adapter/builder composition. The factory `build_foundation_group_tool_broker` wires these adapters, but the bounded search found no non-test caller of that builder. The existence of the builder is not proof of a deployed broker.

### 4.2 FoundationApplication delegation

`FoundationApplication.check_scope_access_as` resolves the employee through `_trusted_employee_id(context)` and calls its owned `AccessController.require_scope`. This is a direct Foundation wrapper with a trusted-context boundary. The caller-supplied permission and typed Scope still require exact caller fan-in and value expansion.

### 4.3 Permission and scope values

The caller schedule contains caller-supplied permission arguments; direct references such as `self.permission_ref` / `manifest.required_permission_ref`; dictionary lookups such as `self.permission_refs[key]`, `self.PERMISSIONS[action]` and literal-key lookups; and scopes derived from persisted records, proposals, envelopes, explicit Business scope, or a constructed `Scope`.

A permission-map key is not the event action. On a proven Foundation-bound path, the event action is the evaluated permission ID value. Exact map contents must be read from the owning source definitions and the exact active permission catalogue must be established separately from the authoritative runtime repository. No runtime database was inspected in this review.

The event resource/scope values are derived from the actual typed Scope at the shared producer. Do not substitute a caller's resource ID, correlation ID, or a broader parent scope for the exact Scope passed.

## 5. D02 / D05 closure requirements

1. Complete the 43-call caller-to-composition map, proving which injected authorizers bind to Foundation and which are other implementations or remain unbound.
2. Expand each source permission map/constant to exact evaluated permission IDs and trace each key to the exact call paths; separately prove ACTIVE catalogue membership from the authoritative runtime repository.
3. Preserve the exact actor expression and identity-verification boundary for each call; a trusted employee ID passed into a Protocol does not itself prove that the Protocol resolves to Foundation.
4. Preserve exact Group/Company/Business Scope ancestry and the source-derived resource/scope fields. Reject non-`Scope` values before claiming an audited denial.
5. Add branch-specific event tuple tests for the eight FND-028 denial conditions and FND-029 success, including identity-absent versus inactive and Owner-reserved versus ordinary permission behavior.
6. Inject denial append failure plus logger-handler failure and prove original denial preservation; separately inject allowed append rejection, append-then-error and lost-commit-response.
7. Define event identity/retry/read-back and typed acknowledgement semantics before implementation. Do not blindly retry a new UUID.
8. Keep authorization evaluation separate from downstream operation success/audit.
9. D05 retains FND-028–029 as UNKNOWN / NOT_PROVABLE until exact caller, active permission catalogue, actor/scope and composition evidence are joined.

## 6. Current disposition and non-authorization

**FND-028–029: PARTIAL SHARED-PRODUCER / CALLER CHARACTERIZATION; D05 UNKNOWN / NOT_PROVABLE; D02 OPEN.** The two event constructors, eight denial conditions, Scope-derived resource/scope rules, append asymmetry and bounded 43-call schedule are characterized. Complete production caller composition, exact permission values, active catalogue contents and fault/retry contracts are not established.

Documentation/source review only. No application source or tests were changed or executed. No schema, API, permission, provider, credential, key, retention, export, deployment, production setting or external integration was changed or authorized. W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.


## 7. Current-main TIA exact permission and scope caller expansion — 2026-12-09

Re-read `src/tia/application.py` at current main (`43a071f2f7494d21af27d99ef92778a885ef45e9`). There are **23** call expressions to `_authorize` / `_authorize_business`, covering **17 exact permission IDs**:

| Permission ID | Lines |
|---|---|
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

Seven direct `_authorize` calls pass typed scopes from the relevant request/item/candidate/RFQ/offer/analysis record. Sixteen `_authorize_business` calls resolve the Business and, when found, construct the exact `Scope(business.group_id, business.company_id, business.business_id)` before delegating to `_authorize`. The latter calls Foundation `check_scope_access_as`, which calls the FoundationApplication-owned `AccessController.require_scope`. If the Business is absent, `_authorize_business` instead calls `check_business_access_as`, the separate FND-003 path.

Thus these are 23 TIA source-level authorization callsites that converge on the shared scoped producer for the relevant branch; they are not 23 AuditEvent constructors or proof of deployed production reachability. They do not establish the remaining 38 injected Protocol call bindings, complete repository-wide callers, active catalogue contents or runtime composition. FND-028–029 remain UNKNOWN / NOT_PROVABLE and D02 OPEN.

Documentation/source review only. No application tests run or runtime/source/schema/API/permission/provider/credential/key/telemetry/retention/deployment/production changes. No witness mapping or bridge authorized.


## 8. Permission identifier input and audit-field boundary — 2026-12-09

Current-main review of PermissionDefinition, PermissionGovernanceMixin, permission_catalog schema and AuditEvent adds a D04/D02 input-boundary finding:

- ScopedAccessMixin.require_scope receives permission as a dynamic string and uses it as AuditEvent.action for both FND-028 denial and FND-029 allow events. The FND-028 missing/inactive-permission path can emit the caller-supplied permission before any active catalogue entry is established.
- PermissionDefinition has no field validation; create_permission_definition only requires a non-empty stripped value. The permission_catalog DDL is permission_id TEXT PRIMARY KEY without a length or grammar CHECK. AuditEvent.action is a plain str field with no field-level length/grammar validation in the inspected model.
- TIA's 17 exact permission IDs across 23 source-level _authorize/_authorize_business helper callsites are a bounded in-repository value set, not proof of the complete external caller set, active production catalogue or production composition. The 38 injected authorizer Protocol calls remain unbound. The TIA helper calls converge on Foundation require_scope only when Business exists; missing Business takes the separate FND-003 path.

**D04/D02 implementation update (13 December 2026):** D04-W1-EC02-002 selected the case-preserving ASCII segmented grammar and 128 UTF-8-byte maximum; D02-W1-EC02-001 requires validation before FND-028/029 event construction and at catalogue/grant boundaries. PR #1427 implemented the shared validator and no-audit-on-invalid behavior; exact-head Foundation Audit Contract, Enterprise Batch, D05 Census, PostgreSQL Conformance and Append Event checks passed. FND-005–011 event-ID minimization was also implemented; FND-028/029 already used opaque UUID-based event IDs.

**Remaining D04/D02/D05 closure requirement:** complete the 43-call caller-to-composition map, prove which injected Protocol authorizers bind to Foundation, expand all permission maps/constants and prove exact ACTIVE catalogue membership from the authoritative runtime repository. The 17 TIA permission IDs are only a bounded in-repository caller subset. Define typed append/commit/read-back/retry/recovery semantics. FND-028/029 remain UNKNOWN / NOT_PROVABLE. FND-028/029 remain D05 UNKNOWN / NOT_PROVABLE and D02 OPEN pending full caller/catalogue/production evidence.


## 9. Current-main missing-Business correction — 2026-12-13

The 16 TIA `_authorize_business` call expressions contribute to FND-028/029 only when the Business exists. The current helper raises TIAAuthorizationError locally when absent, with no Foundation FND-003 call or event. PR #1450 pins this branch. The remaining 43 injected authorizer Protocol expressions, exact active catalogue membership and runtime composition remain unproven; FND-028/029 remain UNKNOWN / NOT_PROVABLE.


## 10. FND-028/029 branch event tuple matrix — 2026-12-13

PR #1456 adds exact tests for all eight shared denial conditions plus the allowed path. The test asserts event identity family, actor, exact permission action, resource type/ID, scope key, outcome and fixed reason. The test is a branch-level source contract; it does not establish all reachable injected callers, production permission catalogue or runtime composition. Denial-event durability remains OPEN because the denial helper intentionally preserves the primary denial and treats an unconfirmed append as best-effort only.
