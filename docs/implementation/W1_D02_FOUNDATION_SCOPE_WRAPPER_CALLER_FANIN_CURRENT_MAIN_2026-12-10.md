# W1 D02 — FoundationApplication Scoped-Authorization Wrapper Caller Fan-In (2026-12-10)

**Evidence baseline:** `main` at `babe57cc7c82a8d9ef128989ea8aa81c6b52b58b`  
**Related:** D05-W1-EC02-001; `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`; `W1_EC02_AUTHORIZER_COMPOSITION_BINDING_AUDIT_DRAFT_2026-12-08.md`; Issue #521  
**Status:** BOUNDED CURRENT-MAIN WRAPPER FAN-IN — NOT EXHAUSTIVE; D02 CONTRACT OPEN  
**Purpose:** identify source callers that reach Foundation `AccessController.require_scope` through `FoundationApplication.check_scope_access_as`, plus the adjacent Business-scoped `check_business_access_as` wrapper. These wrapper callers are not all represented by a direct `require_scope(` text search.

## 1. Why this supplement exists

The existing EC-02 schedule counts 43 direct source call expressions to `require_scope(` across 37 source files and 10 direct `AccessController.require(` expressions across two files. That is a useful bounded callsite inventory, but source services can call a FoundationApplication wrapper rather than call `require_scope` directly.

Current `FoundationApplication.check_scope_access_as` validates the trusted request context, derives the employee ID and delegates to its owned `AccessController.require_scope`. `check_business_access_as` similarly derives the employee ID and delegates to `AccessController.require`.

This supplement enumerates the bounded in-repository source callers of those wrappers, so their permission IDs, actor namespace and transaction position are not lost behind the Foundation facade. It does not change the 43-call / 10-call counts or prove external production reachability.

## 2. Current-main source identities

| Source | Blob SHA | Relevant behavior |
|---|---|---|
| `src/group_foundation/application.py` | `a7ad3ff99c1b89224b6db3aa3fe7e403c2275a4a` | trusted-context wrappers and owned AccessController delegation |
| `src/tia/application.py` | `43a071f2f7494d21af27d99ef92778a885ef45e9` | TIA application permission callsites |
| `src/tia/agents/foundation_authorizer.py` | `a114ab2012b583db7cd02110f2338b1d87607005` | capability and provider-overrun authorization |
| `src/tia/agents/runtime.py` | `c72a6d1964cc388df44939d4d53a5ed2df501dbe` | source builders that construct the Foundation-backed TIA authorizers |
| `src/group_operating_systems/strategy/venture_task_binding_application.py` | `daa45f3b67f0599a87b8a233b657829741c13f34` | injected Foundation-like object and permission-ref map |
| `src/group_operating_systems/catalog/approval_application.py` | `3c44bb503c2c163e1302cc582ec2cc42545e6cdc` | catalog approval scoped permission checks |
| `src/ai_group_api/app.py` | `87a9c4745f31a88dee76e5039c49e6423226cc4c` | optional TIA API injection; default app has no TIA application |
| `src/group_foundation/scoped_access.py` | `1e7d4f7e26d07f1a93a80c2fcdec26aa67b4d748` | shared allowed/denied/not-found event producer |

## 3. Bounded wrapper caller map

### 3.1 TIA commercial application

**Caller:** `TIAApplication._authorize` calls `FoundationApplication.check_scope_access_as` with a typed `Scope`. The permission IDs observed at current main are:

- `tia.request.create`
- `tia.request.read`
- `tia.request.transition`
- `tia.counterparty.create`
- `tia.counterparty.read`
- `tia.evidence.add`
- `tia.discovery.run`
- `tia.website.inspect`
- `tia.verification.record`
- `tia.rfq.create`
- `tia.rfq.read`
- `tia.rfq.submit`
- `tia.offer.receive`
- `tia.offer.read`
- `tia.analysis.run`
- `tia.risk.review`
- `tia.report.generate`

**Actor:** Foundation derives `context.principal.employee_id` after validating the `TrustedRequestContext`. The TIA application returns that employee ID for its own separate `TIAApplication._audit` event as well.

**Scope:** the exact Group/Company/Business `Scope` passed by the TIA operation. The separate TIA application audit event serializes only `business:{business_id}`; do not confuse the authorization producer's typed Scope with the TIA helper's opaque Business key.

**Adjacent Business wrapper:** `TIAApplication._authorize_business` calls `check_business_access_as` only when the requested Business is absent from the Foundation repository. It forwards the permission unchanged. The exact values on that branch are a subset of the permission IDs above, derived from the corresponding TIA caller; the normal existing-Business path delegates through `check_scope_access_as`.

The five TIA application audit actions added by D05-W1-FND062-001 (the list actions and request transition audit name) are not all permission IDs. In particular, `tia.request.list` uses permission `tia.request.read`; `tia.discovery.candidates.list` uses `tia.request.read`; `tia.evidence.list` and `tia.verification.list` use `tia.counterparty.read`. Do not treat an audit action name as the authorization permission unless the source call explicitly passes that same string.

### 3.2 TIA agent capability authorization

**Source builder:** `build_tia_agent_runtime` in `src/tia/agents/runtime.py` constructs `FoundationAgentCapabilityAuthorizer` with the supplied Foundation application, credential provider and optional `capability_permissions` map.

**Permission expression:** `capability_permissions.get(capability, capability)`. The exact permission ID is either the mapped value supplied by the runtime caller or the capability string itself. The authorizer iterates the task's requested capabilities; it does not contain a closed permission list.

**Actor/scope:** it obtains a workload credential, calls `authenticate_virtual_agent` with the task's exact scope and role, then calls `check_scope_access_as`. In worker-bound mode it requires the authenticated employee ID to equal the exact worker ID. In the legacy role-bound path the source does not establish the same worker-to-employee equality. The temporary Foundation session is revoked in `finally`, producing a separate identity/session lifecycle path.

**Composition status:** a source builder exists and directly composes the Foundation-backed authorizer, but bounded exact-name search found only `tests/test_tia_runtime_composition.py` as a non-definition caller of `build_tia_agent_runtime`. No production startup/worker lifecycle caller was identified. Treat this as a test/reference composition, not an active production producer.

### 3.3 TIA provider-usage-overrun authorization

**Source builder:** `build_sqlite_tia_usage_overrun_service` in `src/tia/agents/runtime.py` constructs `FoundationProviderUsageOverrunAuthorizer`.

**Exact permission ID:** `tia.provider_usage_overrun.resolve`.

**Actor/scope:** role-specific workload credential is authenticated by Foundation against the supplied exact Group/Company/Business Scope; the authorizer then calls `check_scope_access_as` with the fixed capability. The temporary session is revoked in `finally`.

**Event distinction:** this EC-02 authorization-evaluation event is separate from the EC-09 provider-usage-overrun case/settlement event and the EC-03 Owner approval artifact. The permission ID does not authorize spend or external provider use by itself.

**Composition status:** bounded exact-name search found only `tests/test_tia_usage_overrun.py` as a non-definition caller of `build_sqlite_tia_usage_overrun_service`. No production caller/startup was identified.

### 3.4 Venture Task Package Binding

**Caller:** `VentureTaskPackageBindingApplicationService._authorize` calls `foundation.check_scope_access_as`.

**Permission mapping:** the constructor requires exactly three map keys — `create`, `read`, `review` — and stores the caller-supplied values as permission references. The source does not hard-code the values. The focused tests use `binding.create`, `binding.read`, and `binding.review`; these are test fixture values, not proof of production permission IDs.

**Actor/scope:** the wrapper's EC-02 event actor is the Foundation-derived employee ID. The service returns `context.principal.principal_id` for its own venture-task-binding event, so the EC-02 authorization actor and downstream business-event actor must remain distinct. The supplied typed Scope is preserved.

**Transaction:** the constructor verifies Foundation, plan and binding repositories share one SQLite connection. The authorization evaluation occurs before the subsequent business transaction; it is not atomically joined to the later binding event.

**Composition status:** bounded exact-name search found test constructors only; no non-test service composition was identified. Do not count this as a production Foundation producer solely because the service has a Foundation-like dependency.

### 3.5 Catalog Approval

**Caller:** `CatalogApprovalApplicationService._authorize` calls `foundation.check_scope_access_as`.

**Exact permission IDs observed in source:**
- `catalog.approval.create`
- `catalog.approval.submit`
- `catalog.approval.review`
- `catalog.approval.withdraw`
- `catalog.approval.read`
- `catalog.approval.ceo`
- `catalog.approval.department`

**Actor/scope:** Foundation authorization evaluation uses the employee ID derived from the trusted context and the exact case Scope. The service's returned/business actor is `context.principal.principal_id`; later Catalog Approval audit records use `context.principal.employee_id`. Keep these actor fields distinct.

**Transaction:** the scoped authorization check occurs before the Catalog Approval mutation/read audit transaction. The later business audit record is written within a transaction shared by Foundation and the Catalog Approval repository. This does not join the preceding EC-02 authorization event to that business transaction.

**Event-class distinction:** the `catalog.approval.*` permission evaluation is EC-02; the Catalog Approval case creation/submission/review/decision/withdrawal record is EC-03. The same business flow can legitimately produce both distinct source events.

**Composition status:** bounded exact-name search found the CatalogApprovalApplicationService constructor in its focused test file only; `create_app` accepts an injected service but no non-test in-repository construction was identified.

## 4. Wrapper caller and exact-value summary

| Caller | Foundation wrapper | Permission value status | Actor in EC-02 event | Scope | Non-test composition evidence |
|---|---|---|---|---|---|
| TIAApplication | `check_scope_access_as`; `check_business_access_as` on Business-not-found | 17 exact permission IDs above | Trusted employee ID | Typed exact Scope / Business ID for not-found path | TIAApplication constructor search returned test sites only; API factory is optional injection, default app has no TIA routes |
| TIA Foundation agent authorizer | `check_scope_access_as` | Dynamic capability or caller-supplied map; no closed set in authorizer | Foundation-authenticated virtual-agent employee ID; worker equality only in worker-bound mode | Task Scope | Builder exists; only test caller found |
| TIA overrun authorizer | `check_scope_access_as` | Fixed `tia.provider_usage_overrun.resolve` | Foundation-authenticated virtual-agent employee ID | Exact Group/Company/Business Scope | Builder exists; only test caller found |
| Venture Task Binding | `check_scope_access_as` | Three injected values; tests use `binding.create/read/review` | Foundation-derived employee ID; service's own event uses principal ID | Typed Scope | Test constructors only |
| Catalog Approval | `check_scope_access_as` | Seven exact permission IDs above | Foundation-derived employee ID; business event uses principal ID in parts of the flow | Case Scope | Test constructor only |

## 5. D02 implications for FND-028/029 and FND-003–011

1. The TIA application, TIA agent, Venture Task Binding and Catalog Approval wrappers all ultimately reach the shared Foundation `require_scope` producer when their Foundation object is the real FoundationApplication. A wrapper call is not a separate event constructor.
2. The exact action written by the EC-02 producer is the permission ID passed to the wrapper, not the downstream EC-03/EC-07/EC-08 business-event action.
3. Known TIA application permission IDs and Catalog Approval permission IDs can be source-enumerated. They do not prove current active `PermissionDefinition` catalogue membership or a production runtime caller.
4. The TIA agent capability map is caller-supplied and open-ended unless a governed runtime map is proven. The overrun resolver permission is fixed in source.
5. Venture Task Binding permission references are constructor-injected; test fixture strings are not production catalogue evidence.
6. The existing 43-call direct `require_scope` schedule and 10-call `AccessController.require` schedule remain bounded and unchanged. This wrapper fan-in supplement does not add direct method-call expressions to those counts; it adds the caller chain above the FoundationApplication facade.
7. D05-W1-EC02-001 already includes authorization allow/deny/target-not-found outcomes. This note does not extend the EC-02 policy class or decide witness mapping per permission ID.
8. Runtime permission catalogue contents, exact active status, source-to-production composition, D02 event identity, transaction/append acknowledgement and D01 UNKNOWN handling remain OPEN.

## 6. Required next closure evidence

- Identify the authoritative non-test composition root for TIA API, TIA agent runtime, overrun service, Venture Task Binding and Catalog Approval; do not infer it from source builders or tests.
- Freeze the exact caller-supplied `capability_permissions` map and Venture Task Binding `permission_refs` only from an approved runtime composition, not test fixtures.
- Read the authoritative permission catalogue snapshot only when the runtime source is available; do not treat source strings as active catalogue proof.
- Map the EC-02 event actor, typed Scope, resource tuple, event ID, correlation default, transaction owner and append/ack behavior separately from each downstream business event.
- Preserve employee ID versus principal ID versus role ID/worker ID distinctions.
- Add failure tests for authorization append rejection, append-then-error, lost acknowledgement and same-event resolution only after the D02 contract is accepted.

## 7. Status and non-authorization

- Wrapper caller fan-in: bounded source inventory complete for the five caller families above; global completeness NOT PROVEN.
- EC-02 D05 policy boundary: unchanged; no new event class or witness eligibility decision.
- TIA/overrun/venture/catalog production composition: not established by the bounded constructor search; external runtime wiring UNKNOWN.
- Permission catalogue membership/ACTIVE status: UNKNOWN.
- D02 stable identity, typed acknowledgement, exact read-back and transaction semantics: OPEN.
- D01 UNKNOWN/quarantine/incident handling: OPEN.
- W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2.

Documentation/source revalidation only. No runtime, API, schema, permission, provider, credential, key, retention, export, deployment, production behavior or external action is changed or authorized.
