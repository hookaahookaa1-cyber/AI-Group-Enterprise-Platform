# W1 D02 — EC-02 Exact Access / Permission / Authority Producer & Outcome Mapping

**Date:** 2026-12-07  
**Status:** BOUNDED SOURCE MAPPING / REVIEW FINDINGS — NOT RUNTIME ACCEPTANCE  
**Source baseline:** PR #1067 head `badf6d7194d497443034fc726c370ad838ae7ac6` (based on current-main baseline `cf765cd3479bf30eaafc577067758344761cb1f1`)  
**Policy authority:** D05-W1-EC02-001  
**Related:** GAP-06/GAP-07; D02/D04 metadata and scope decisions; EC-01 and EC-04 boundaries

## 1. Purpose and boundary

This note maps the inspected EC-02 source families to their exact observed Foundation AuditEvent actions, outcomes, actor/scope forms, transaction boundaries and unresolved evidence. It does not create a new D05 policy class or expand EC-02.

D05-W1-EC02-001 includes:
- `access.grant`, `access.revoke`, `permission.grant`, `permission.revoke`;
- `role_permission.grant`, `role_permission.revoke`;
- `authority_rule.create`, `authority_rule.transition`;
- authorization evaluations from `AccessController.require` and `require_scope`, where the event action is the evaluated permission identifier and the outcome is allowed, denied or target-not-found;
- `access.revoke.identity_lifecycle`, separate from the EC-01 `identity.lifecycle.transition` event.

Approval requests and records remain EC-03. Permission catalogue create/transition remains EC-04. Reads/listing of grants, mappings and authority rules are not approved by EC-02. This mapping does not classify generic application exceptions, all failed operations, or every possible permission identifier as a new EC-02 event.

## 2. Exact producer/action matrix

| Producer / entry point | Exact Foundation action | Observed outcome(s) | Actor and scope as emitted | Persistence / source notes |
|---|---|---|---|---|
| `AccessController.grant_business_access` via `FoundationApplication.grant_business_access_as_owner` | `access.grant` | `approved` | Enrolled Owner principal ID; `business:{business_id}`; resource `permission_grant:{grant_id}` | Grant mutation and append occur in one repository transaction. Owner wrapper validates trusted context. |
| `AccessController.revoke_business_access` via `revoke_business_access_as_owner` | `access.revoke` | `completed` | Enrolled Owner principal ID; `business:{grant.business_id}`; resource is grant ID | Revoke and append occur in one repository transaction. |
| `ScopedAccessMixin.grant_scoped_permission` via `grant_scoped_permission_as_owner` | `permission.grant` | `allowed` | Owner principal ID; most-specific key: Business, else Company, else Group; resource ID is that scope resource (grant ID appears only in reason) | Repository grant mutation and audit append are sequential but not enclosed in one transaction in this method. |
| `ScopedAccessMixin.revoke_scoped_permission` via `revoke_scoped_permission_as_owner` | `permission.revoke` | `allowed` | Owner principal ID; most-specific key from stored grant scope; resource ID is scope resource (grant ID appears only in reason) | Revoke and append are sequential but not enclosed in one transaction in this method. |
| `PermissionGovernanceMixin.grant_role_permission` via `grant_role_permission_as_owner` | `role_permission.grant` | `approved` | Owner principal ID; most-specific Business/Company/Group key; resource is mapping ID | Mapping mutation and append occur in one repository transaction. |
| `PermissionGovernanceMixin.revoke_role_permission` via `revoke_role_permission_as_owner` | `role_permission.revoke` | `revoked` | Owner principal ID; **always** `group:{mapping.scope.group_id}`; resource is mapping ID | Mapping revoke and append occur in one repository transaction. Emitted scope is broader than the stored mapping when mapping was Company- or Business-scoped; see blocker §4. |
| `PermissionGovernanceMixin.create_authority_rule` | `authority_rule.create` | `draft` | Owner principal ID; supplied exact Group/Company/Business key; resource is rule ID | Rule creation and append occur in one repository transaction. |
| `PermissionGovernanceMixin.transition_authority_rule` | `authority_rule.transition` | `active`, `retired` | Owner principal ID; copied from current rule's scope key; resource is rule ID | State transition and append occur in one repository transaction. Only Owner; retirement requires reason. |
| `IdentityLifecycleService.transition` grant-revocation side effect | `access.revoke.identity_lifecycle` | `completed` per grant revoked | Owner principal ID; `business:{grant.business_id}`; resource is permission-grant ID | Each active grant is revoked and audited inside the same transaction as identity transition. Correlate, but do not merge, with EC-01 `identity.lifecycle.transition`. |
| `AccessController.require` | dynamic `action={permission}` | `allowed`, `denied`; target Business missing uses `denied` plus raises RecordNotFoundError | Caller-supplied actor_id; `business:{business_id}`; resource is Business ID | Authorization evaluation append occurs inline before returning/raising. No common wrapper transaction is visible in this method. |
| `ScopedAccessMixin.require_scope` | dynamic `action={permission}` | `allowed`, `denied`; nonexistent/inconsistent scope uses `denied` plus raises RecordNotFoundError | Caller-supplied actor_id; most-specific Group/Company/Business key; resource is the corresponding scope resource ID | Authorization evaluation append occurs inline before returning/raising. No common wrapper transaction is visible in this method. |

## 3. Exact authorization evaluation branches observed

### 3.1 Legacy Business path — `AccessController.require`

The inspected branch sequence emits a denied event for:
1. Business target not found;
2. permission missing or inactive in the catalogue;
3. actor not a registered employee;
4. no active assignment covers the Business;
5. no active role-permission mapping covers the permission and Business;
6. a linked workforce identity exists but is not Active;
7. no active subject permission grant exists;
8. Owner-reserved permission has no separate explicit Owner approval.

If all checks pass, it emits `outcome="allowed"`.

Observed action is the exact `permission` argument, not a fixed `authorization.allowed` action. The current event does not include a stable authorization-decision ID or an explicit branch/reason code for the allowed case. Several denial event IDs contain a random UUID; some derive a suffix from current audit-list length. This is not yet a stable cross-adapter event identity contract.

### 3.2 Group/Company/Business path — `ScopedAccessMixin.require_scope`

The inspected branch sequence emits a denied event for:
1. scope not found or inconsistent with registered Group/Company/Business hierarchy;
2. permission missing or inactive;
3. actor not a registered employee;
4. no active assignment covers the requested scope;
5. no active role-permission mapping covers the permission and scope;
6. no active subject permission grant covers the scope;
7. linked workforce identity exists but is not Active;
8. Owner-reserved permission lacks an explicit Owner approval for the exact emitted scope key.

If all checks pass, it emits `outcome="allowed"`.

The `Scope` value is structured at the call boundary; emitted `scope_key` is the most-specific organizational key. The key must remain opaque outside this source-specific contract; do not parse it generically or infer scope from a resource ID.

### 3.3 Important outcome semantics

- The evaluated permission identifier is stored as the event action. D02 still needs a finite, versioned inventory of permission identifiers and their owning service/call sites; this source review does not prove that inventory is complete.
- `AccessController.require` maps missing Business to `outcome="denied"` despite raising `RecordNotFoundError`. `require_scope` does likewise for missing/inconsistent scope.
- Type errors (for example, a non-`Scope` argument to `require_scope`) are rejected before an audit event is appended.
- Invalid or unauthorized attempts to create/revoke grants/rules often raise before the approved mutation action is emitted. Do not fabricate an `access.grant` or `authority_rule.transition` event for such an attempt unless a separate source producer is approved and observed.
- `permission_catalog.create/transition` are EC-04, not EC-02.
- Approval request/decision evidence checked by an authorization evaluation remains a separate EC-03 source.

## 4. Material technical findings / blockers

### B1 — Denial-audit append can replace the authorization denial

`tests/test_scoped_access_control.py::test_denial_audit_append_failure_replaces_scoped_access_denial` explicitly replaces `repository.append_audit` with a failing sink and observes that `require_scope` raises the audit RuntimeError instead of the intended AccessDeniedError.

This conflicts with the explicit D05-W1-EC02-001 condition that a failed denial-audit append must not replace the denial result or turn it into allow; a separate operational exception channel is required. The inspected behavior is a **known gap**, not a satisfied control. The legacy `require` path has the same direct append-before-raise structure and needs equivalent fault coverage.

No fix is authorized in this documentation task.

### B2 — Scoped grant/revoke mutation and audit are not one transaction

`grant_scoped_permission` calls `add_scoped_grant` then `append_audit`; `revoke_scoped_permission` calls `revoke_scoped_grant` then `append_audit`, without an enclosing repository transaction in these methods. An append failure may therefore leave the permission state changed without the corresponding Foundation event. D05 explicitly requires append-rejection/lost-ack ambiguity to be tested and represented UNKNOWN, with no blind retry.

By contrast, the inspected legacy Business grant/revoke, role-permission grant/revoke and authority-rule create/transition paths wrap mutation and append in repository transactions. This is a code-path distinction, not proof of production durability: adapter semantics still require verification.

### B3 — Role-permission revocation loses the original narrow scope in the audit event

`role_permission.grant` emits the most-specific scope from the mapping. `role_permission.revoke` always emits `group:{group_id}`, even when the stored mapping is Company- or Business-scoped. The audit record therefore does not preserve exact scope symmetry across grant/revoke.

This is a source mapping/integrity blocker. Do not reconstruct the narrower scope from current registry state or infer it from unrelated events. A future correction requires an approved source/runtime change and tests.

### B4 — Actor trust differs by entry point

Trusted-context Owner wrappers validate the context and derive the Owner principal. `check_scope_access_as` derives the employee through `_trusted_employee_id`. However, compatibility/development methods such as `check_business_access(actor_id=...)`, direct `AccessController.require`, and direct mixin methods accept actor IDs as strings. Some scoped Group Operating Systems call sites first verify `TrustedRequestContext` and pass `trusted.principal.employee_id`; others use injected authorizer protocols whose concrete composition must be checked individually.

Do not treat the raw actor string as authenticated identity. D02 must identify the production route/composition for every action-bearing call site and prove trusted principal-to-employee binding. A role ID or caller-provided actor string is not a human principal by inference.

### B5 — Event identity and allowed/denied detail are insufficiently normalized

Authorization decision IDs are generated ad hoc; several denial IDs use random UUIDs, and some use current audit event count. Allowed events contain no explicit branch code. No common event schema or stable decision identity is approved here. Mapping fingerprint must follow D05/D04 metadata decisions: do not export raw `reason` or a digest of `reason`; do not silently add actor/resource/correlation fields to the witness envelope.

### B6 — Scope representations are source-specific

- Legacy Business authorization: `business:{id}`.
- Scoped authorization/grants: one most-specific Group/Company/Business key derived from structured `Scope`.
- Role-permission revocation: Group-only key, even for a narrower mapping.
- Identity lifecycle grant revocation: Business key.
- Authority-rule key: exact Group/Company/Business key validated by its own producer.
- Permission catalogue (EC-04): `governance:permission_catalog`, outside EC-02.

These are not a universal parser grammar. GAP-06 requires source/version-specific mapping and exact provenance. A failed or historically unresolvable scope mapping remains UNKNOWN / NOT_PROVABLE.

## 5. Authorization and collaboration boundary

EC-02 audit coverage records permission changes and authorization decisions. It is not a separate access-control layer and must not create a second authorization gate.

- Do not add per-record approvals to routine authorized internal reads/research/comparison/analysis.
- Do not make group-wide commercial knowledge sharing depend on a witness service.
- Existing authorized Group-wide access continues to be governed by the established permission/scope model; this audit mapping does not narrow it.
- A witness requirement, if separately approved for a consequential permission/authority mutation, belongs at that mutation's commit/acknowledgement boundary and must not be applied to every read.

## 6. Evidence inspected and limits

Inspected at the stated PR source ref:
- `src/group_foundation/access_control.py`
- `src/group_foundation/scoped_access.py`
- `src/group_foundation/permission_governance.py`
- `src/group_foundation/application.py` (trusted Owner wrappers and compatibility methods)
- `src/group_foundation/workforce_identity.py`
- `tests/test_scoped_access_control.py`
- `tests/test_foundation.py`
- `tests/test_role_permission_registry.py`
- `docs/implementation/W1_D05_EC02_ACCESS_PERMISSION_DECISION.md`

This is a bounded source review. It is not a complete enumeration of all permission identifiers or all callers of injected `require_scope` Protocols. No tests were run in this work; test files were read as evidence only. No production adapter, independent witness, full audit-history completeness or durable external acknowledgement is established by these sources.

## 7. Required next D02 evidence

1. Build a finite inventory of active permission identifiers and map each to its exact service/call-site family; distinguish EC-02 dynamic decision actions from EC-04 permission-catalogue lifecycle actions.
2. Enumerate all production compositions of `AccessController.require` and `require_scope`, separating trusted-context routes from development/compatibility methods.
3. Define and fault-test the denial behavior required by D05: the authorization denial must remain the caller-visible result if the audit append fails, while a separate operational channel reports the audit failure without turning denial into allow.
4. Reconcile scoped grant/revoke atomicity and the role-permission revoke scope loss before claiming complete mutation evidence.
5. Establish stable source event identity and explicit outcome semantics without exposing raw reason or reason digest in the witness envelope.
6. Verify SQLite transaction behavior only as a reference adapter; no production persistence/provider is selected or approved.
7. Keep any missing producer, scope lineage, actor binding or history coverage UNKNOWN / NOT_PROVABLE. No blind retry.

## 8. Authority and non-authorization

This note is D02 source analysis under the already approved EC-02 policy boundary. It does not approve a new event class/action, event schema/API, mapping resolver, Foundation-to-witness bridge, witness requirement, provider, database, permission, retention, credentials, key custody, export, replay/restore, deployment or production operation. It does not close GAP-06/GAP-07, W1/#521 or any production gate.
