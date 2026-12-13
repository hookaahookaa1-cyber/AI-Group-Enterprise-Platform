# FND-003–011 — AccessController.require Source and Caller Characterization

**Date:** 2026-12-09  
**Baseline:** current `main` at `db011450ceafec41378cc6c7fd3e71a4874aa05f` (post-PR #1231); original caller census retained  
**Status:** BOUNDED SOURCE / CALLER RECONCILIATION — D05 ROWS UNKNOWN; D02 CONTRACT OPEN  
**Related:** D05-W1-EC02-001; FND-003–011 in `W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md`; `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`; `W1_EC02_AUTHORIZER_COMPOSITION_BINDING_AUDIT_DRAFT_2026-12-08.md`; `W1_D02_UNRESOLVED_FOUNDATION_PRODUCER_ROW_CLOSURE_QUEUE_2026-12-08.md`.

## 1. Scope and decision boundary

This note characterizes the nine direct event branches constructed by `AccessController.require(actor_id, permission, business_id)` and the bounded source callers found for that method. It does not change EC-02 membership, D05 row dispositions, production composition, catalogue state, or witness eligibility.

D05 rows FND-003–011 remain **UNKNOWN / NOT_PROVABLE**. The D05 EC-02 class decision includes allow/deny/target-not-found authorization evaluations from `AccessController.require`, but each row's action expression is the caller-supplied `permission` value. The class-level decision does not prove the finite caller set, exact active catalogue IDs, or production composition for injected callers.

## 2. Nine exact source branches

Source: `src/group_foundation/access_control.py::AccessController.require`.

All nine events use the exact caller-supplied `permission` as `AuditEvent.action`, `resource_type="business"`, the requested `business_id` as `resource_id`, and `scope_key=f"business:{business_id}"`. Outcomes and source checks are:

| D05 row | Branch condition | Outcome | Event-ID expression | Fixed reason |
|---|---|---|---|---|
| FND-003 | Requested Business is absent from `repository.businesses` | `denied` | `authz-denied:business-not-found:{uuid4().hex}` | Target business does not exist |
| FND-004 | Permission absent from catalogue or not ACTIVE | `denied` | `authz-denied:permission-catalogue:{uuid4().hex}` | Permission missing/inactive |
| FND-005 | Actor ID is not a registered employee | `denied` | `authz-denied:unknown-employee:{actor}:{permission}:{business}:{uuid}` | Actor is not a registered employee |
| FND-006 | No active assignment covers the Business | `denied` | `authz-denied:assignment:{actor}:{permission}:{business}:{uuid}` | No active role assignment covers this business scope |
| FND-007 | No active role-permission mapping covers action and Business | `denied` | `authz-denied:role-permission:{actor}:{permission}:{business}:{uuid}` | No active Owner-approved role-permission mapping |
| FND-008 | Existing workforce identity for actor is not ACTIVE | `denied` | `identity-denied:{actor}:{permission}:{business}:{uuid}` | Identity status is the enum value |
| FND-009 | No active subject permission grant matches actor, permission and Business | `denied` | `authz-denied:{actor}:{permission}:{business}:{len(audit_events)}` | No active permission grant |
| FND-010 | Permission definition is Owner-reserved and no approved matching Owner approval exists for action and Business scope | `denied` | `owner-approval-denied:{actor}:{permission}:{business}:{len(audit_events)}` | Explicit Owner approval is missing |
| FND-011 | All preceding checks pass | `allowed` | `authz-allowed:{actor}:{permission}:{business}:{len(audit_events)}` | No reason supplied |

The identity check is conditional: if no `PrincipalIdentity` row is found for the employee, this branch does not deny on identity status. The Owner-reserved check is conditional on the active catalogue definition's `owner_reserved` flag.

The source's check order is material: Business existence → active catalogue definition → registered employee → active assignment → role-permission mapping → optional active workforce identity → active permission grant → optional Owner approval → allowed event. Preserve target-not-found as its own denial branch rather than merging it with generic authorization denial.

## 3. Bounded caller inventory and composition

### 3.1 Direct FoundationApplication-owned calls

`FoundationApplication.__init__` constructs its own `AccessController(self.repository, ...)`. The four bounded direct `self.access.require` call expressions in `src/group_foundation/application.py` are:

| Caller | Actor passed | Permission passed | Business ID passed | Entry boundary |
|---|---|---|---|---|
| `check_business_access_as` | `_trusted_employee_id(context)` | caller-supplied `permission` | caller-supplied `business_id` | TrustedRequestContext validation |
| `get_business_as` | `_trusted_employee_id(context)` | caller-supplied `permission`, default `business:read` | caller-supplied `business_id` | TrustedRequestContext validation |
| `check_business` | caller-supplied raw `actor_id` | caller-supplied `permission` | caller-supplied `business_id` | Compatibility-style API; this method itself does not validate a TrustedRequestContext |
| `transition_incident_as` | `_trusted_employee_id(context)` | literal `incident:manage` | caller-supplied `business_id` | Trusted context plus incident/Foundation exact shared-connection identity check |

The direct call count is four source expressions in the existing bounded schedule. `list_businesses_as` does not add a fifth direct expression: it fans in through `check_business_access_as` once for each candidate Business. `list_companies_as` delegates to `list_businesses_as` and also introduces no distinct `AccessController.require` expression.

The two `*_as` Business-read entry points validate a trusted context before passing the employee ID; their permission value is dynamic (with `business:read` as the `get_business_as` default). The `check_business` compatibility-style entry point accepts a raw caller-supplied actor ID and performs no trusted-context validation in that method. The incident transition path supplies the exact literal `incident:manage`. The exact full set of reachable callers of the dynamic and raw-actor APIs is not established by this bounded source pass.

### 3.2 Six injected AuthorizedPlatformCommandService calls

`src/ai_group_platform/authorized_service.py` contains six `self.access.require` expressions. The service takes `access_controller` as a constructor dependency; it does not instantiate or select a Foundation repository/controller itself.

| Call | Method | Actor | Exact permission constant value | Business |
|---|---|---|---|---|
| 1 | `publish_event` | `context.principal.employee_id` | `platform.event.publish` | `envelope.business_id` |
| 2 | `create_schedule` | same | `platform.schedule.manage` | `schedule.business_id` |
| 3 | `set_schedule_enabled` | same | `platform.schedule.manage` | `business_id` |
| 4 | `get_schedule_status` | same | `platform.schedule.audit.read` | `business_id` |
| 5 | `list_schedule_control_history` | same | `platform.schedule.audit.read` | `business_id` |
| 6 | `list_dead_letters` | same | `platform.dead_letter.read` | `business_id` |

The service obtains the request context via its injected `request_guard` and derives actor ID from the verified principal. Its own class docstring says the permissions must already exist in Foundation's catalogue. That assertion is a code contract, not proof that the injected object is Foundation's `AccessController` or that the four permission IDs are currently active in a deployed catalogue.

The bounded composition search found test instantiations of `AuthorizedPlatformCommandService` with `AccessController`, but no non-test in-repository production construction. Therefore these six calls remain **candidate source calls**, not proven production Foundation producers. Do not infer catalogue membership from the service constants or test fixtures.

## 4. Authorization event versus protected operation

`AccessController.require` records the authorization evaluation. It is not the protected operation's own audit event and does not prove the downstream operation succeeded.

For example, `AuthorizedPlatformCommandService.publish_event` calls `require` and then invokes `runtime.publish`; schedule methods call `require` and then invoke scheduler operations. The authorization event is therefore a distinct source event before the operation. A successful authorization event must not be represented as proof of successful publication, schedule mutation, dead-letter read completion, or any other downstream effect.

Likewise, the Foundation incident path authorizes before calling the incident registry transition. The authorization evaluation and incident lifecycle event remain separate evidence.

## 5. Append, identity and fault behavior

### Denial branches

All eight denial branches call `_append_denial_audit(event)` before raising the original `RecordNotFoundError` or `AccessDeniedError`. The helper catches append exceptions and attempts a payload-free logger diagnostic; logger-handler exceptions are also swallowed. The caller-visible denial is preserved even if append or diagnostic logging fails.

This is best-effort local diagnostic behavior. It is not durable denial evidence, independent witness custody, operational alert delivery, acknowledgement, or an on-call signal. Existing `tests/test_scoped_access_control.py` covers denial preservation when append and logging fail for representative scoped/business authorization paths; it does not prove all nine branch-specific event tuples or production adapter behavior.

### Allowed branch

The allowed event calls `repository.append_audit` directly after all checks. Its append exception is not caught by `AccessController.require`; it can therefore prevent the method from returning successfully and can surface as the caller-visible error. The source does not translate that failure into a typed authorization-evidence UNKNOWN result or resolve an append-then-error/lost-commit response.

### Event identity and transaction

- Denial event IDs use random UUIDs in most branches; the final grant/Owner-approval denial and allowed event IDs incorporate the current in-memory audit-event count. No caller idempotency key or same-event read-back is supplied.
- The method itself does not open a repository transaction around the checks and append. It does not mutate the authorization records during evaluation. The downstream business operation may have its own transaction, but that is a separate source boundary.
- The repository Protocol exposes `append_audit -> None`; this call has no typed COMMITTED / REJECTED / UNKNOWN acknowledgement.
- No inspected source or focused test proves same-event retry, append-then-error resolution, lost-COMMIT-ack resolution, or restart reconciliation for this producer.

## 6. D02 / D05 closure requirements

1. Enumerate all reachable callers of the public dynamic-permission Foundation methods and identify the exact permission ID passed at each call, including external API/runtime callers where present.
2. Prove active catalogue membership from the authoritative runtime repository snapshot; do not infer it from source constants, tests or documentation.
3. Resolve the production binding of all six `AuthorizedPlatformCommandService` calls. If no production binding exists, retain them as candidate calls and do not count them as deployed Foundation producers.
4. Add branch-specific event tuple tests for FND-003–011, including target-not-found, identity-absent versus inactive, Owner-reserved approval and exact scope/resource fields.
5. Add allowed-append rejection, append-then-error and lost-commit-response fault tests; define caller-visible behavior and same-event resolution before any runtime contract change.
6. Preserve the distinction between the authorization evaluation event and the subsequent protected operation's own outcome/audit.
7. D05 must retain FND-003–011 as UNKNOWN / NOT_PROVABLE until exact caller, catalogue, actor/scope and composition evidence is joined. This note does not approve or exclude any permission ID.

## 7. Current disposition and non-authorization

**FND-003–011: PARTIAL SOURCE / CALLER CHARACTERIZATION; D05 UNKNOWN / NOT_PROVABLE; D02 OPEN.** The nine source branches and ten source call expressions (four direct FoundationApplication expressions plus six injected service expressions) are bounded and described; caller completeness, active catalogue contents and six injected production bindings are not established.

This is documentation/source review only. No application source or tests were changed or executed. No schema, API, permission, provider, credential, key, retention, export, deployment, production setting or external integration was changed or authorized. W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.


## 8. Current-main TIA dynamic caller expansion — 2026-12-09

Re-read `src/tia/application.py` at current main (`43a071f2f7494d21af27d99ef92778a885ef45e9`). Sixteen call expressions to `_authorize_business` pass eleven exact permission values, but current-main branch revalidation shows these do not reach FND-003 when the Business is absent:

- `tia.request.read` (lines 116, 124, 140)
- `tia.request.transition` (160)
- `tia.counterparty.read` (195, 204, 356)
- `tia.discovery.run` (238, 254)
- `tia.website.inspect` (319)
- `tia.verification.record` (334)
- `tia.rfq.read` (389)
- `tia.rfq.submit` (400)
- `tia.offer.read` (459)
- `tia.risk.review` (493)
- `tia.report.generate` (514)

This is a caller expansion, not sixteen `AccessController.require` call expressions. `TIAApplication._authorize_business` now raises `TIAAuthorizationError("Business scope is not available")` locally when the Business is absent; it does not call `FoundationApplication.check_business_access_as` and does not emit FND-003. When the Business exists, it calls `check_scope_access_as` / `require_scope`, which is the distinct FND-028/029 producer family. PR #1450 pins the missing-Business branch with a regression test. The listed TIA permission values must not be attributed to FND-004–011 on this evidence.

The source-level caller census also establishes:
- `list_businesses_as` fans into `check_business_access_as` for each candidate Business; `list_companies_as` delegates to it and defaults to `business:read`.
- `get_business_as` defaults to `business:read`, but no non-test in-repository caller was found in the bounded search.
- `check_business_access` accepts raw actor and dynamic permission; no non-test in-repository caller was found in the bounded search.
- `transition_incident_as` uses literal `incident:manage`; the bounded source search found test callers only.
- Four `AuthorizedPlatformCommandService` constants remain known source values, but the six injected calls have no proven non-test Foundation binding.

This reduces the in-repository TIA dynamic-value unknown but does not prove the full public/external caller set, authoritative production ingress, active permission catalogue snapshot, or production composition. FND-003–011 remain D05 UNKNOWN / NOT_PROVABLE and D02 OPEN. No permission IDs are approved, excluded or inferred from tests.

Documentation/source review only. No application tests run or source/runtime/schema/API/permission/credential/provider/telemetry/retention/deployment/production changes. No witness mapping or bridge authorized.


## 9. Permission identifier input and audit-field boundary — 2026-12-09

Current-main review of PermissionDefinition, PermissionGovernanceMixin, permission_catalog schema and AuditEvent adds a D04/D02 input-boundary finding:

- AccessController.require accepts a dynamic permission string. Its Business-not-found branch emits FND-003 before looking up the permission in the active catalogue, and sets AuditEvent.action to that supplied permission. Therefore the FND-003 action can be an arbitrary caller-supplied value at this boundary; it is not constrained by active catalogue membership first.
- The later FND-004 missing/inactive-permission branch also stores the supplied permission as action. For FND-005–011, the permission must have resolved to an ACTIVE PermissionDefinition, but the catalogue itself does not enforce a finite permission-ID grammar or maximum length.
- PermissionDefinition has no field validation. PermissionGovernanceMixin.create_permission_definition checks that permission_id and description are non-empty after strip, but does not enforce a maximum or syntax. The exact permission_catalog DDL is permission_id TEXT PRIMARY KEY with no CHECK constraint. AuditEvent is a plain frozen dataclass with str fields and no field-level length/grammar validation in the inspected model.
- FND-003/FND-004 use UUID-based event IDs, but the action field remains dynamic. FND-005–FND-008 event IDs embed actor_id, permission and business_id; FND-009–FND-011 embed actor_id, permission, business_id and audit count. These interpolated identity/permission values are not bounded by the inspected producer/model/schema contracts.
- TIA's 11 exact permission IDs are source constants on the Business-missing FND-003 branch only. They do not bound the public Foundation APIs, external callers or the active permission catalogue; the TIA existing-Business path is the separate FND-028/029 require_scope family.

**D04/D02 implementation update (13 December 2026):** D04-W1-EC02-002 selected the case-preserving ASCII segmented grammar and 128 UTF-8-byte maximum; D02-W1-EC02-001 required enforcement before audit construction and opaque FND-005–011 event IDs. PR #1427 implemented the shared validator, repository/governance boundaries and opaque IDs; exact-head Foundation Audit Contract, Enterprise Batch, D05 Census, PostgreSQL Conformance and Append Event checks passed. The existing provider action `provider_usage:AI-01:classification` is preserved. This closes the input-syntax/minimization gap only.

**Remaining D04/D02/D05 closure requirement:** enumerate all reachable public/external callers, prove active permission catalogue membership from the authoritative runtime repository, bind the six injected `AuthorizedPlatformCommandService` calls to their actual runtime composition, and define typed append/commit/read-back/retry/recovery semantics. Do not infer catalogue membership from the 17 TIA permission values or nine test fixtures. FND-003–011 remain UNKNOWN / NOT_PROVABLE. FND-003–011 remain D05 UNKNOWN / NOT_PROVABLE and D02 OPEN pending complete caller/catalogue/production evidence.


## 10. Current-main branch correction — 2026-12-13

The current TIA helper's missing-Business branch is local fail-closed behavior, not an AccessController producer: it raises TIAAuthorizationError before Foundation authorization. The 16 helper expressions therefore contribute to FND-028/029 only for existing Business records. PR #1450's exact regression test proves the missing-Business path does not call the Foundation Business access method and does not append a Foundation audit event. FND-003 remains open for its other caller paths; this does not prove their complete population or active catalogue state.


## 11. FND-003–011 exact event tuple branch matrix — 2026-12-13

PR #1454 adds a single regression test that exercises each of the nine source branches and asserts the exact event-ID family, actor, permission action, Business resource, Business scope key, outcome and fixed reason. The inactive-identity test resets that identity to ACTIVE before testing the separate missing-grant branch. This improves branch-level test coverage but does not close the complete caller/catalogue/composition or D02 append/recovery gaps. All nine D05 rows remain UNKNOWN / NOT_PROVABLE.
