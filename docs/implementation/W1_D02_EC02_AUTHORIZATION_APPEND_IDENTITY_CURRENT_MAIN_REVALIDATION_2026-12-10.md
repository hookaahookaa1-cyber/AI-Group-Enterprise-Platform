# W1 D02 — EC-02 Authorization Event Identity, Append Failure and Scope Revalidation (2026-12-10)

**Evidence baseline:** `main` at `2ca1ad9383939e3860c19245ab6013315d2e3243`  
**Related:** D05-W1-EC02-001; `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`; `W1_D02_FOUNDATION_SCOPE_WRAPPER_CALLER_FANIN_CURRENT_MAIN_2026-12-10.md`; Issue #521  
**Status:** CURRENT-MAIN SOURCE/TEST REVALIDATION — NO RUNTIME CHANGE; D02 CONTRACT OPEN  
**Purpose:** reconcile the exact shared EC-02 `AccessController.require` and `ScopedAccessMixin.require_scope` event behavior, including the current best-effort denial-append handling, event identity, scope serialization and test coverage.

## 1. Current-main source and test evidence

| Source | Blob SHA | Revalidated behavior |
|---|---|---|
| `src/group_foundation/access_control.py` | `33c03729b86a7256a9b84586ca99ec4678a035a3` | Business-scoped permission checks and allowed/denied AuditEvent construction |
| `src/group_foundation/scoped_access.py` | `1e7d4f7e26d07f1a93a80c2fcdec26aa67b4d748` | Shared Group/Company/Business scope authorization, denial helper and allowed append |
| `src/group_foundation/application.py` | `a7ad3ff99c1b89224b6db3aa3fe7e403c2275a4a` | Trusted-context wrappers deriving employee ID before delegation |
| `src/group_foundation/repository.py` | `af4ec7413a4a4f634fe77f022322256adea49528` | Legacy `append_audit -> None`; correlation default is ambient/fallback |
| `tests/test_scoped_access_control.py` | `10ea8c12351a836bd1da52e823009e523d868afc` | Scoped and selected legacy denial append-failure characterization |
| `tests/test_foundation.py` | `8ef7bca190c7d3dea5e8fad59538d6fc70d52901` | Normal Business authorization outcomes |

## 2. Exact event shape

### 2.1 Legacy Business-scoped `AccessController.require`

For the observed Business checks:
- `action` is the exact caller-supplied permission ID.
- `resource_type=business`.
- `resource_id=business_id`.
- `scope_key=business:{business_id}`.
- `actor_id` is the supplied actor string. When called through `FoundationApplication.check_business_access_as`, Foundation derives the trusted employee ID. The lower-level compatibility method `check_business_access(actor_id, permission, business_id)` accepts a raw actor string and does not independently prove identity.
- `outcome=denied` for missing Business, missing/inactive permission, unknown employee, missing active assignment, missing role-permission mapping, inactive identity, missing grant or missing Owner approval; `outcome=allowed` on success.
- `reason` is a fixed source-generated explanation for denial branches.

### 2.2 Typed-scope `ScopedAccessMixin.require_scope`

For the observed Group/Company/Business checks:
- `action` is the exact caller-supplied permission ID.
- `resource_type` is the most-specific supplied scope kind: business, company or group.
- `resource_id` is the corresponding most-specific ID.
- `scope_key` is `business:{id}`, `company:{id}` or `group:{id}` from `scope_key_for(scope)`.
- `actor_id` is the employee ID supplied by the Foundation wrapper when reached through `check_scope_access_as`.
- `outcome=denied` for nonexistent/inconsistent scope, missing/inactive permission, unknown employee, missing assignment, role permission, subject grant, inactive identity or Owner approval; `outcome=allowed` on success.

**Scope limitation:** although the authorization call receives a typed Scope containing Group/Company/Business components, the current AuditEvent stores only the most-specific resource ID and a single-level `scope_key`. The event does not preserve the complete typed tuple or the parent-child relationship used during validation. A future envelope must not reconstruct a historical full Scope merely by parsing this string or looking up a mutable current Business record.

## 3. Event identity and correlation

- `ScopedAccessMixin` uses fresh `scope-authz-denied:{uuid4().hex}` and `scope-authz-allowed:{uuid4().hex}` event IDs.
- `AccessController.require` uses a mixture of random UUID IDs and IDs incorporating actor/permission/business plus `len(repository.audit_events)` for the no-active-grant, Owner-approval-denied and allowed branches.
- Neither producer persists a stable source transition identity before the first append. A new call/retry can produce a new identity; length-derived IDs are not stable across process restart, concurrency or independent repository views.
- Neither call explicitly supplies `correlation_id` to the AuditEvent. It inherits `current_correlation_id()` when an ambient correlation context is bound; otherwise the model's default generates a new fallback. Correlation is not the source event identity.
- The legacy Foundation repository append returns `None`; no typed commit receipt or exact event-ID read-back is available to these producers.

## 4. Current denial-append behavior — correction to older characterization

Both `AccessController.require` and `ScopedAccessMixin.require_scope` use the inherited `_append_denial_audit` helper for denial/target-not-found events.

The helper:
1. attempts `repository.append_audit(event)`;
2. catches an append exception;
3. logs only a fixed failure code and exception type (no raw payload);
4. suppresses a logging-handler exception as well;
5. returns so the original `AccessDeniedError` or `RecordNotFoundError` remains the caller-visible result.

**Therefore, the current source does not replace the primary denial with the append exception on these denial branches.** This corrects older draft characterizations that described append failure as replacing scoped denial.

However, the helper is explicitly best-effort. A swallowed append exception means the caller cannot distinguish “denial event committed” from “denial event not persisted.” The log is a diagnostic only; source code does not prove alert delivery, durable exception storage or an operator queue. The authorization remains denied, but audit evidence delivery may be UNKNOWN / NOT_PROVEN.

### Allowed-path behavior is different

For a successful authorization, both methods call `repository.append_audit(event)` directly, outside `_append_denial_audit`. If that append raises, the authorization method raises and the downstream caller does not receive a successful authorization result. No typed receipt explains whether the event committed before the exception.

The distinction is:
- denial append failure: primary denial preserved; audit delivery may be lost/UNKNOWN;
- allowed append failure: append exception propagates; protected operation is not allowed to proceed through this call, but commit state may be UNKNOWN.

## 5. Current focused test evidence

`tests/test_scoped_access_control.py` contains:
- `test_denial_audit_append_failure_preserves_scoped_access_denial_and_emits_safe_diagnostic`;
- `test_missing_scope_audit_append_failure_preserves_record_not_found`;
- `test_legacy_business_denial_audit_append_failure_preserves_record_not_found`;
- `test_logging_failure_does_not_replace_primary_scoped_denial`.

These tests establish the characterized best-effort denial behavior for the exercised paths. They do not establish durable delivery or an acknowledgement outcome.

The bounded focused test review did not locate:
- a legacy Business `AccessController.require` append-failure test where the Business exists and the result is `AccessDeniedError` (the existing legacy test exercises `RecordNotFoundError`);
- an allowed-path append-failure test for either `require` or `require_scope`;
- append-then-error / lost-commit-acknowledgement / exact same-event read-back tests;
- process restart, concurrent duplicate or stable event-identity tests.

Normal allow/deny tests in `tests/test_foundation.py` do not prove these fault cases.

## 6. Wrapper/caller ordering implications

The wrapper fan-in in `W1_D02_FOUNDATION_SCOPE_WRAPPER_CALLER_FANIN_CURRENT_MAIN_2026-12-10.md` must be read together with these producer semantics.

- TIAApplication authorizes before most commercial data reads, but `_authorize_business` first checks whether the Business exists so it can choose the Business-not-found `AccessController.require` path versus the existing-Business `require_scope` path.
- TIA agent capability authorization authenticates a workload identity before checking each requested capability; the temporary session is revoked in `finally` as a separate EC-01 event path.
- Catalog Approval `get`, `events`, `review`, `withdraw` and approval methods read the case before scoped authorization. If authorization is denied or its denial event append is ambiguous, the case was already read internally even though the method does not return the normal result.
- Venture Task Binding and Catalog Approval perform their business-state transactions after the EC-02 authorization check. The authorization event is not atomically joined to the later business transition event.
- In every path, the EC-02 authorization decision event is distinct from the downstream EC-03/EC-07/EC-08/EC-09 business event.

## 7. D02 requirements and current gates

1. Define a stable source transition identity for each authorization evaluation; do not use a fresh random ID or `len(audit_events)` as retry identity.
2. Define typed append outcomes and exact same-event read-back. A denial append that was swallowed by the legacy helper must not be reported as delivered; the source outcome is UNKNOWN until proved.
3. Preserve the original denial while separately surfacing an audit-delivery exception/UNKNOWN to an approved operational channel. Do not rethrow raw storage errors in place of the denial.
4. Define allowed-path append ambiguity. Do not treat a normal permission decision as durably evidenced when append acknowledgement is unknown.
5. Preserve the exact actor kind and provenance: trusted employee ID versus raw compatibility actor, virtual-agent employee versus worker ID, and principal ID used by downstream service events.
6. Preserve the complete typed Group/Company/Business scope in the future source envelope. Do not infer it from the current one-level `scope_key`.
7. Bind correlation explicitly or require a trusted ambient context; never use correlation as event identity.
8. Keep D05 exact permission/action eligibility separate from technical producer behavior. The current permission catalogue snapshot and all reachable injected-authorizer bindings remain unproven.
9. Add missing allowed-path and legacy AccessDenied fault tests only after the D02 contract is accepted; do not change runtime behavior under this documentation increment.

## 8. Status and non-authorization

- EC-02 D05 class boundary: unchanged; this note does not assign witness eligibility per permission ID.
- Denial preservation on append failure: source helper and selected tests present; durable denial-event delivery is NOT PROVEN.
- Allowed-path append failure: propagates; commit/ack state UNKNOWN if the append may have committed before raising.
- Stable event identity: NOT IMPLEMENTED for these producers.
- Typed append receipt / exact event read-back: NOT WIRED to these legacy producers.
- Complete typed Scope preservation: NOT PRESENT in the legacy AuditEvent tuple.
- D02 contract, D01 UNKNOWN/incident handling and D04 metadata/scope decisions: OPEN.
- W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2.

Documentation/source revalidation only. No runtime, test, schema, API, permission, provider, credential, key, retention, export, deployment, production behavior or external action is changed or authorized.
