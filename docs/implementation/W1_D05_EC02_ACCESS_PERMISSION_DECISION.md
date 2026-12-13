# D05-W1-EC02-001 — Access, Permission & Authority Changes

**Decision date:** 2026-12-04  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — policy-class boundary only

## 1. Decision

Approve W1-EC-02 **Access, Permission & Authority Changes** as a standalone policy event class, distinct from EC-01 Identity, Authentication & Session and EC-03 Approval, Decision & Reserved Authority.

The class covers:
- Permission-grant creation and revocation at Business scope and Group/Company/Business scoped grants: `access.grant`, `access.revoke`, `permission.grant`, `permission.revoke`.
- Role-to-permission authorization mapping grants and revocations: `role_permission.grant`, `role_permission.revoke`.
- Approval-authority rule creation and lifecycle transitions: `authority_rule.create`, `authority_rule.transition`.
- Authorization evaluations that determine whether a principal may perform a permission in a specific scope, including allowed, denied and target-not-found outcomes produced by `AccessController.require` and `require_scope`. The evaluated permission identifier is the action; the decision event is not a record of the underlying business operation.
- Permission-grant revocation caused by workforce identity lifecycle: `access.revoke.identity_lifecycle`. It remains an EC-02 permission-change event and may correlate with the EC-01 identity transition; do not merge or double-count the two source events.

## 2. Explicit boundary exclusions and deferrals

- Approval requests, review/approval decisions and approval records (`approval_request.*`, `approval.record`) remain in EC-03. An authorization evaluation that checks for an Owner approval remains an EC-02 decision event; the underlying approval evidence is separate and may be correlated.
- Permission catalogue creation and lifecycle (`permission_catalog.create`, `permission_catalog.transition`) are deferred for classification with EC-04 Policy, Governance & Control Configuration. Do not silently include them in this EC-02 approval.
- Workforce identity authentication, session lifecycle, external identity binding/state and identity lifecycle transitions remain EC-01.
- Ordinary reads/listing of grants, mappings or authority rules are not approved as audit events by this decision. Their inclusion requires a source-backed D05 decision; do not infer completeness from this bounded review.
- Temporary, emergency, privileged and bulk-change subtypes are not asserted as present or fully inventoried. Their classification remains OPEN pending exact producer/call-site evidence and Owner-reserved authority analysis.

## 3. Control objective

Preserve attributable evidence of permission/authority changes and authorization decisions, bound to the actor, affected subject or role, permission/action, exact resource and Group/Company/Business scope, decision outcome and bounded reason where available. Keep the authorization decision distinct from the approval record and from the business action it guards.

## 4. Source-grounded conditions

1. **D02 producer and outcome mapping:** enumerate all producers/call sites for the included actions and every allow/deny/not-found branch in `require` and `require_scope`; map legacy and scoped grant models without assuming their semantics are interchangeable.
2. **Append-failure semantics:** current scoped grant/revoke paths mutate the grant and append Foundation audit as separate operations rather than one repository transaction. Current authorization checks append allow/deny records directly before returning/raising. D02 must test append rejection, lost acknowledgement and post-mutation ambiguity; represent uncertain effect as UNKNOWN and prevent blind retry. A failed denial-audit append must not turn a denial into allow or replace the denial result; use a separate operational exception channel.
3. **Legacy transactional paths:** test grant/revoke and role-permission mapping paths where repository transactions are used, including adapter-specific rollback guarantees. In-memory transaction behavior is not durable-atomicity evidence.
4. **Attribution and scope:** validate actor/principal, target subject/role, permission, resource and exact Group/Company/Business scope binding. Do not trust caller-supplied identity or scope.
5. **Minimization:** no credentials, tokens, session/CSRF material, raw request payloads or unnecessary personal/commercial payloads in events, logs, traces, errors, metrics or tests.
6. **Owner-reserved authority:** preserve existing explicit Owner-only constraints. This decision does not delegate, alter or approve any Owner-reserved action, authority rule, permission, role mapping or access grant.
7. **Cross-department review:** D01 operational handling; D04 records/provenance and historical-access advice; D02 technical contract and fault tests; Architecture/Security trust-boundary review; AD-040 independent assurance by an independently appointed reviewer.

## 5. Evidence and limitations

Bounded current-main source review: `src/group_foundation/access_control.py`, `scoped_access.py`, `permission_governance.py`, `workforce_identity.py` and `repository.py`, plus `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md`. Observed behavior includes transactional legacy grant/revoke and role-permission mapping paths; non-transactional scoped grant/revoke and authorization-decision append paths; and identity-lifecycle grant revocation plus a separate identity transition event.

This is not a complete repository census, legal opinion, technical acceptance or independent assurance. The Foundation `AuditEvent` source stream remains distinct from Group Tool witnessed events and SecretAccessAuditEvent.

## 6. Not approved

No schema/API/event envelope, witness requirement or bridge, provider/topology, storage or trust anchor, permission grant, access change, historical-read permission, retention period, legal hold, deletion rule, credentials/key custody, replay/restore, deployment, production activation or phase acceptance is approved. EC-03 through EC-11 remain pending D05 disposition; EC-04 must resolve the deferred permission-catalogue family. W1/#521 and Phase 6 remain open.


## 8. Later D05 disposition status reconciliation — 2026-12-05

Any statement in this decision's original dated text that later event classes were still pending D05 disposition describes the status at the time this record was written. It is superseded by the later per-class D05 decision records and the reconciled summary in W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md. This note does not change this decision's own scope, conditions or non-authorization boundaries, and does not approve technical implementation or production operation.

## Current-main implementation and caller-census reconciliation — 2026-12-08

PR #1073 merged the bounded A10 denial-preservation correction. `ScopedAccessMixin.require_scope` and `AccessController.require` now preserve the caller-visible `AccessDeniedError` / `RecordNotFoundError` when the denial-audit append fails, including when the best-effort diagnostic handler itself fails. The diagnostic contains only a fixed failure code and exception type; it is not an independent operational exception channel, alert-delivery guarantee or on-call notification. The EC-02 operational-signal requirement therefore remains OPEN.

A separate bounded caller schedule, `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`, records 43 actual `require_scope` call expressions across 37 source files from 80 total code-search matches. Four calls directly delegate to Foundation access; one GroupToolBroker call is builder-bound to `FoundationGroupToolAuthorizer`; 38 injected authorizer Protocol calls still lack proven concrete Foundation binding. This schedule is not exhaustive and does not close the EC-02 producer/action inventory.

A second bounded pass records 10 `AccessController.require` call expressions across two source files: four direct FoundationApplication-owned calls and six `AuthorizedPlatformCommandService` calls through an injected `access_controller` whose concrete Foundation binding is not proven. The `AuthorizedPlatformCommandService` constants include `platform.event.publish`, `platform.schedule.manage`, `platform.schedule.audit.read` and `platform.dead_letter.read`; FoundationApplication also accepts dynamic permission arguments and has one literal `incident:manage` call. Exact remaining permission IDs, map-key/value sets, composition-root bindings, transaction/append semantics and alternate denial paths remain to be enumerated. The 77-row direct-constructor schedule remains a separate bounded inventory.

**Disposition:** EC-02 policy boundary remains APPROVED WITH CONDITIONS. Denial preservation is implemented for the identified Foundation paths; independent operational signal, exhaustive producer/caller coverage and D02 actor/scope/transaction/acknowledgement mapping remain OPEN. No runtime or production authorization follows from this reconciliation.
## In-repository composition-binding audit — 2026-12-08

Targeted source-reference search found no non-test production construction/caller for `OperationsToolServices`, `AuthorizedPlatformCommandService`, `build_operations_tool_adapters` or `build_foundation_group_tool_broker`. `FoundationGroupToolAuthorizer` and the broker builder exist in source, but the builder invocation found by the bounded search is test-only. The six `AuthorizedPlatformCommandService` access-controller calls are also test-instantiated only.

Accordingly, the 38 injected `require_scope` authorizer Protocol calls and six injected `AccessController.require` calls remain **unbound source candidates**, not proven in-repository production Foundation event producers. The four direct FoundationApplication calls remain direct source paths, but the external application lifecycle is not established by this audit. No external runtime binding is inferred.

See `docs/architecture/W1_EC02_AUTHORIZER_COMPOSITION_BINDING_AUDIT_DRAFT_2026-12-08.md`. Before any production producer schedule can be accepted, the authoritative composition root must be identified and each injected binding proven. Do not create a new composition root as an incidental D05 implementation.
## Permission action source clarification — 2026-12-08

On a proven Foundation-bound `require_scope` / `AccessController.require` path, the event action is the exact permission ID passed by the caller and validated against an active Foundation `PermissionDefinition` in `permission_catalog`. Service-local keys (for example `ledger_read`, `pause` or `review`) are mapping keys, not the event action. The permission catalogue lifecycle remains EC-04. The current runtime catalogue contents were not inspected; injected non-Foundation authorizers must not be assumed to apply this validation.

## 5. Supplemental system capability — D05-W1-EC02-002 (2026-12-13)

Approve the exact system-only capability `foundation.authorization.denial_gap.record` and operation `authorization.denial_gap.record` on resource `authorization_denial_gap` as an EC-02 FOUNDATION_ONLY supplemental Operations record. The record is a pointer to an unconfirmed original EC-02 AuditEvent, not a replacement AuditEvent, second audit history, witness event, business mutation or new queue. It requires a dedicated authenticated system principal and exact typed Group/Company/Business Scope, or SYSTEM_UNRESOLVED_TARGET for FND-003 with no Business ID. No human permission, generic Operations-admin permission, credential issuance, external notification, physical storage topology or runtime is approved. Same source event ID + same D02 fingerprint/scope is idempotent; different content/scope is CONFLICT. See `D05_W1_EC02_DENIAL_GAP_SYSTEM_CAPABILITY_DECISION_2026-12-13.md`.


## 5. Supplemental system capability — D05-W1-EC02-002 (2026-12-13)

Approve the exact system-only capability `foundation.authorization.denial_gap.record` and operation `authorization.denial_gap.record` on resource `authorization_denial_gap` as an EC-02 FOUNDATION_ONLY supplemental Operations record. The record is a pointer to an unconfirmed original EC-02 AuditEvent, not a replacement AuditEvent, second audit history, witness event, business mutation or new queue. It requires a dedicated authenticated system principal and exact typed Group/Company/Business Scope, or SYSTEM_UNRESOLVED_TARGET for FND-003 with no Business ID. No human permission, generic Operations-admin permission, credential issuance, external notification, physical storage topology or runtime is approved. Same source event ID + same D02 fingerprint/scope is idempotent; different content/scope is CONFLICT. See `D05_W1_EC02_DENIAL_GAP_SYSTEM_CAPABILITY_DECISION_2026-12-13.md`.
