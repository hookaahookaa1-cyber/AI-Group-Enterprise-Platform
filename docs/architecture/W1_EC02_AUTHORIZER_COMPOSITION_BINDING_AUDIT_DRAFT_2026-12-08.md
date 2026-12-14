# W1 EC-02 Authorizer Composition-Binding Audit — Draft v0.1

**Status:** BOUNDED SOURCE/TEST REFERENCE AUDIT — NO PRODUCTION BINDING ESTABLISHED FOR MOST INJECTED PORTS  
**Review date:** 2026-12-08  
**Main baseline inspected:** `8e09ac024dac8903de5510201366abc8631bd7c0`

## 1. Purpose

The EC-02 caller schedules identify `require_scope` and `AccessController.require` call expressions, but a call through an injected Protocol is not automatically a Foundation AuditEvent producer. This note records whether the repository contains an in-source composition/builder path that binds those Protocols to Foundation `AccessController` / `ScopedAccessMixin`.

The review distinguishes:
- a direct call to a Foundation-owned access controller;
- a source builder that constructs a Foundation authorizer, but has no in-repository production caller;
- an injected authorizer/access-controller Protocol with no proven production binding in the repository;
- test-only construction, which proves a test fixture path, not production composition.

## 2. Targeted source-reference findings

| Type / builder | Source definition | In-repository non-test construction/caller found? | Test references found | Disposition |
|---|---|---:|---|---|
| `FoundationGroupToolAuthorizer` | `src/group_operating_systems/tools/foundation_context.py` | No production caller found | `tests/test_foundation_group_tool_audit_adapter.py` | Foundation-backed implementation exists; production runtime binding not established |
| `build_foundation_group_tool_broker` | `src/group_operating_systems/tools/foundation_context.py` | No non-test caller found | `tests/test_foundation_group_tool_audit_adapter.py` | Builder wires broker-level authorizer, but builder invocation is test-only in the bounded search |
| `build_operations_tool_adapters` | `src/group_operating_systems/operations/tool_adapters.py` | No non-test caller found | `tests/test_operations_tool_adapters.py` | Adapter factory exists; it receives preconstructed service objects and does not prove their authorizer bindings |
| `OperationsToolServices` | `src/group_operating_systems/operations/tool_adapters.py` | No non-test construction found | `tests/test_operations_tool_adapters.py` | Service bundle construction is test-only in the bounded search |
| `AuthorizedPlatformCommandService` | `src/ai_group_platform/authorized_service.py` | No non-test construction found | `tests/test_sla_schedule_control_authorization.py`, `tests/test_foundation_sla_schedule_control_integration.py`, `tests/test_platform_authorized_service.py` | Six `access_controller` calls are source-level candidates; concrete Foundation binding is not established |
| Other service `authorizer` Protocols | Multiple `group_operating_systems` services listed in the EC-02 caller schedule | No shared production composition root found by targeted search | Multiple unit/integration tests | Keep as injected/unbound candidates until the exact composition root is located |

## 3. Effect on the EC-02 caller schedules

### 3.1 `require_scope`

The bounded schedule contains 43 actual calls across 37 source files:
- 4 direct Foundation access-controller delegations;
- 1 GroupToolBroker call whose source builder constructs `FoundationGroupToolAuthorizer`, but the builder itself has no non-test caller found in the bounded repository search;
- 38 injected authorizer Protocol calls with no proven in-repository production Foundation binding.

Accordingly, **39 of the 43 calls do not have a proven in-repository production binding**. The one builder-defined path is not counted as an active production binding because only a test invocation was found.

### 3.2 `AccessController.require`

The bounded schedule contains 10 actual calls across two source files:
- 4 direct calls from `FoundationApplication`, which owns its `AccessController`;
- 6 calls from `AuthorizedPlatformCommandService`, whose `access_controller` is injected and whose source instantiations were found only in tests.

The six service calls therefore remain candidate source paths, not proven production event producers.

## 4. What is and is not established

Established:
- The Foundation producer implementations and the service/Protocol call expressions exist in source.
- A Foundation-backed Group Tool authorizer implementation and broker builder exist.
- Unit/integration tests exercise selected construction paths.
- The four FoundationApplication calls are direct calls to its owned AccessController.

Not established:
- A production composition root that constructs the service graph and binds the 38 injected `require_scope` authorizers to Foundation.
- A non-test caller of `build_foundation_group_tool_broker` or `build_operations_tool_adapters`.
- A non-test construction of `OperationsToolServices` or `AuthorizedPlatformCommandService`.
- The runtime permission ID values supplied to most service maps/Protocol constructors.
- Whether any external runtime outside this repository wires these ports; no such external binding is inferred.

## 5. D05 / D02 consequences

1. Keep the 43-call and 10-call inventories as **source-level candidate schedules**.
2. Do not count injected Protocol calls as active Foundation audit producers until the exact composition root and binding are proven.
3. Preserve the 77 direct-constructor inventory as a code-level inventory, not a runtime-active event count.
4. D05 must distinguish source callsite existence, production composition reachability, and exact action/permission values.
5. D02 must bind each approved row to exact actor, resource, scope, transaction, append and acknowledgement semantics.
6. No event may become witness-eligible by a candidate EC label or a test-only builder invocation.

## 6. Next dependency-safe action

Locate or establish (through the separately governed architecture phase) the authoritative production composition root for the Group Tool and service graph. Until it is found, enumerate permission-map keys and test fixtures as source evidence only, preserve the unbound status, and do not introduce a new composition root as an incidental D05 fix.

**Non-authorization:** This note approves no runtime API, composition root, adapter wiring, permission, bridge, reconciler, provider, trust root, key custody, schema, migration, deployment or production activation. GAP-06/GAP-07 and W1 remain OPEN; Issue #521 remains OPEN / BLOCKING W2.

## 7. Permission-catalogue boundary

On a proven Foundation-bound path, `require_scope` / `AccessController.require` uses the exact permission ID passed by the caller as the `AuditEvent.action`, and validates that ID against an active `PermissionDefinition` in the Foundation `permission_catalog`. Service-local keys such as `ledger_read`, `pause` or `review` are not the event action; they resolve through injected maps to the actual permission ID.

The permission catalogue is governed separately under EC-04. The source repository does not establish the current runtime catalogue contents, and no runtime database was inspected. For injected authorizer Protocols without proven Foundation binding, the Foundation catalogue validation cannot be assumed.

## 8. In-repository API and application-entrypoint composition check — 2026-12-08

A follow-up source-reference pass checked the API factory, its Owner-only composition helper, package entry points and the bounded deployment-launcher search:

| Surface | Current source evidence | Disposition |
|---|---|---|
| `src/ai_group_api/app.py` | Defines injectable `create_app(...)`; module-level `app = create_app()` calls it without a Foundation application or optional business/identity services | The default ASGI object is the health/OpenAPI surface only; it is not evidence of a live Foundation-backed business API |
| `src/ai_group_api/owner_model_intelligence.py` | Defines `create_owner_model_intelligence_app(runtime, foundation_application, ...)` and explicitly composes Owner model-intelligence services over the same SQLite connection | A composition helper exists, but targeted source search found only its definition and a test caller; no non-test application caller was found |
| `pyproject.toml` | The only declared `project.scripts` entry is `ai-group-model-research = ai_group_platform.model_research_runner:main` | The declared console command is a one-shot model-source research runner, not an API or Group Tool composition root |
| `src/ai_group_platform/model_research_runner.py` | Opens a caller-supplied SQLite connection, constructs `PlatformRuntime`, and performs one bounded cycle only when `--execute` and `AI_GROUP_MODEL_RESEARCH_ENABLED=true` are both present | This is a narrow, explicitly gated research command; it does not compose Foundation/API/Group Tool/Operations services |
| Launcher search | Targeted default-branch searches for `uvicorn`, `gunicorn`, `Dockerfile`, `create_owner_model_intelligence_app` and API app construction found no non-test launcher/caller beyond the source factories described above | No in-repository production API launch path was established by this bounded search; external deployment wiring is UNKNOWN and is not inferred |

The source files inspected were:
- `src/ai_group_api/app.py` (blob `54e5a90440295c21f1e215e3ee0ed1a171d5f8be`)
- `src/ai_group_api/owner_model_intelligence.py` (blob `6f3eaee88a50510ccb8b3a682c8653c1d0b46ff8`)
- `src/group_operating_systems/tools/foundation_context.py` (blob `20578eee0258ccf710c76e9a2d5d8a89b7d786af`)
- `src/group_operating_systems/operations/tool_adapters.py` (current-main source inspected)
- `src/group_foundation/application.py` (blob `a7ad3ff99c1b89224b6db3aa3fe7e403c2275a4a`)
- `src/ai_group_platform/model_research_runner.py` (blob `5ddbc86edebcab26082a32809688e084e4fa8f8f`)
- `pyproject.toml` (declares only the model-research console script)

**Disposition:** The repository contains application factories and reference/test compositions, but this pass does not establish an authoritative production application lifecycle that constructs Foundation, Group Tool Broker, Operations services and the API as one governed graph. Do not count the injected calls as active production Foundation audit producers. Do not create a new API launcher, composition root, service graph or runtime wiring as an incidental D05/A10 fix. The correct next step is an explicit architecture/operations decision identifying the intended private runtime boundary and owner of its lifecycle, followed by source-specific wiring review only if that runtime boundary is approved.

**Evidence limits:** this is a bounded source-reference/search result, not proof that no external deployment or out-of-repository launcher exists. The default API object being health-only is source-confirmed; the existence or absence of external runtime wiring is UNKNOWN.

**Non-authorization:** no API launcher, composition root, adapter wiring, runtime service graph, permission, provider, schema, migration, deployment, credential or production activation is approved by this finding. W1/#521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED.


## 9. AccessController.require caller/actor/append reconciliation — 2026-12-08

**Main baseline:** `619847e787d6685a51d94a0a0c006e7e4427a736` (PR #1120 merge).

A direct source re-read of `src/group_foundation/application.py`, `src/ai_group_platform/authorized_service.py`, and `src/group_foundation/access_control.py` sharpens the bounded ten-call schedule. It does not expand the 10-call count or establish runtime catalogue contents.

### 9.1 Four FoundationApplication-owned call expressions

| Source entrypoint | Actor passed to `require` | Permission argument | Business target | Identity boundary |
|---|---|---|---|---|
| `check_business_access_as(context, permission, business_id)` | `_trusted_employee_id(context)` | caller-supplied `permission` | caller-supplied Business ID | TrustedRequestContext is validated by the FoundationApplication helper |
| `list_businesses_as(context, ...)` | trusted employee ID | caller-supplied permission; default `business:read` | each candidate Business ID | Trusted context is checked before enumeration; each candidate is separately authorized |
| `check_business_access(actor_id, permission, business_id)` | raw caller-supplied `actor_id` | caller-supplied `permission` | caller-supplied Business ID | This lower-level method does not accept or validate TrustedRequestContext; do not treat its actor argument as independently trusted |
| `transition_incident_as(context, ...)` | `_trusted_employee_id(context)` | fixed `incident:manage` | caller-supplied Business ID | Trusted context is validated; source additionally requires the incident registry to share the exact durable Foundation connection |

The first, second and fourth paths derive an employee ID through the Foundation trusted-context boundary. The third is a raw-actor compatibility/application entrypoint and remains a separate actor-provenance risk; ownership by FoundationApplication does not make its supplied actor trusted.

### 9.2 Six AuthorizedPlatformCommandService call expressions

The source defines four exact permission constants:
- `platform.event.publish`
- `platform.schedule.manage`
- `platform.schedule.audit.read`
- `platform.dead_letter.read`

They are used by six call expressions across event publish, schedule create/enable, schedule status/history reads and dead-letter listing. Each call derives `actor_id` from `context.principal.employee_id` after `request_guard.bind(request)`; Business scope comes from the envelope or explicit `business_id`.

The constructor accepts an injected `access_controller`. Targeted default-branch search found only test constructions of `AuthorizedPlatformCommandService`; no non-test source construction was found. Therefore these constants are exact source values, but these six calls remain unbound candidates, not proven active Foundation producers. Tests include both a Foundation AccessController integration fixture and independent fake access controllers; neither proves a production composition root.

### 9.3 Shared producer append and outcome semantics

The current `AccessController.require(actor_id, permission, business_id)` implementation:
- emits `action=permission` for denied and allowed outcomes;
- uses `resource_type=business`, `resource_id=business_id`, and `scope_key=business:{business_id}`;
- creates distinct denied events for missing Business, missing/inactive catalogue entry, unregistered employee, missing active assignment, missing role-permission mapping, inactive workforce identity, missing active grant and missing Owner-reserved approval;
- emits `outcome=allowed` only after all checks pass.

Denial branches call best-effort `_append_denial_audit`; caller-visible `RecordNotFoundError` / `AccessDeniedError` is preserved if append or diagnostic handling fails (bounded A10 correction). This does not establish durable denial evidence or an independent alert/exception channel.

The allowed branch calls `repository.append_audit(...)` directly. In this authorization-only method there is no enclosing `repository.transaction()` around the decision append, and `append_audit` returns no typed COMMITTED/REJECTED/UNKNOWN acknowledgement. Concrete repository-adapter commit behavior and failure ambiguity remain to be mapped. No mutation is performed by `require` itself, but downstream business operations occur after the authorization event and are not atomically joined by this method.

### 9.4 Updated row disposition

- Four FoundationApplication-owned call expressions: Foundation producer reachability is source-established, but actor trust is mixed because `check_business_access` accepts a raw actor string. Dynamic permission values for generic methods remain unenumerated; `incident:manage` is a fixed source literal.
- Six AuthorizedPlatformCommandService call expressions: exact permission constants and trusted-context actor derivation are source-established; Foundation authorizer binding remains unproven because only test constructions were found.
- Runtime permission-catalogue membership/ACTIVE status remains UNKNOWN; no runtime database was inspected.
- Allowed-event append acknowledgement, repository-specific durability, and end-to-end operation ordering remain OPEN.
- The ten-call census remains bounded and is not proof of exhaustive caller coverage.

**Closure requirement:** D02 must resolve the raw-actor FoundationApplication entrypoint, exact dynamic permission values/catalogue state, concrete repository append/commit/acknowledgement contract, and whether the downstream operation requires a joined durable decision record. No runtime change is authorized by this source characterization.


## 10. EC-02 AccessController permission fan-in — caller/value boundary refinement — 2026-12-08

**Main baseline:** `1012edf9c0deaf2b82928ee80459685e9772952f` (after PR #1122).

### 10.1 Four direct FoundationApplication paths: exact source callers

The four expressions in `src/group_foundation/application.py` have this bounded caller fan-in:

| AccessController call path | In-repository source caller | Permission value evidence |
|---|---|---|
| `check_business_access_as(context, permission, business_id)` | `TIAApplication._authorize_business` calls it only when the requested Business is absent from the Foundation repository; the permission is forwarded unchanged from the TIA operation. | Dynamic TIA permission argument; exact value depends on which TIA operation invokes `_authorize_business`. This is a not-found/denial path, not the normal TIA authorization path. |
| `list_businesses_as(context, ...)` | Called by FoundationApplication's company-listing path; also directly by request-boundary and trusted operational tests. | Default is `business:read`; explicit override is accepted and forwarded. No other non-test in-repo production caller was found in the bounded search. |
| `check_business_access(actor_id, permission, business_id)` | Bounded code search found no non-test source caller; test callers use `business:read`. | Raw actor and dynamic permission are compatibility inputs; test literal is not a production permission inventory. |
| `transition_incident_as(context, ...)` | Bounded code search found test callers only. | Fixed literal `incident:manage`. |

This corrects the earlier broad wording that the generic permission values were simply unenumerated: source confirms one default literal (`business:read`) and one fixed literal (`incident:manage`), while the remaining inputs are dynamic. It does **not** establish production usage of the test-only paths.

### 10.2 TIA caller nuance

`TIAApplication._authorize_business` first checks whether the Business exists. If absent, it invokes `check_business_access_as` with the operation's permission unchanged so Foundation records the target-not-found authorization denial. If the Business exists, it instead calls `_authorize`, which delegates to `FoundationApplication.check_scope_access_as` / `AccessController.require_scope`.

Therefore the TIA permission strings used by normal operations are predominantly EC-02 `require_scope` call values, not additional `AccessController.require` values. They must not be added to the ten-call AccessController census. The normal TIA operation methods also append their own business audit events after authorization; those are separate producer expressions and separate action classes from this authorization evaluation.

### 10.3 Permission catalogue fixture evidence — strictly test-only

`tests/permission_fixtures.py::PERMISSIONS` seeds these nine catalogue identifiers for tests:

- `business:read`
- `finance.commit`
- `legal.execute`
- `contract.bind`
- `subscription.activate`
- `strategy.restructure`
- `production.launch`
- `company.registry.create`
- `company.factory.post_preflight_decide`

The fixture activates each entry and creates exact Business Owner authority rules for entries marked Owner-reserved. This is test setup only. It does not establish a deployed/runtime catalogue, actual production grants, role mappings, or that all nine identifiers are consumed by `AccessController.require`. In particular, several are governance/Owner-reserved test scenarios and must not be misrepresented as current production permission use.

The four `AuthorizedPlatformCommandService` constants recorded in §9 are a separate source-level set. No production composition for that service was found in the bounded search, and test fixture membership does not prove those four platform IDs are registered or Active.

### 10.4 Exact closure boundary

- **Source-known fixed/default IDs:** `business:read`, `incident:manage`, and the four `platform.*` constants in the injected service.
- **Source-known test-fixture IDs:** the nine identifiers above; test-only evidence.
- **Dynamic values:** caller-supplied permission in `check_business_access_as`, `list_businesses_as` overrides, and raw compatibility `check_business_access`.
- **Production caller status:** TIA not-found fallback is source-reachable; list-company path source-reachable; raw compatibility, incident transition and injected AuthorizedPlatformCommandService production composition not established by bounded search.
- **Runtime catalogue/grants:** UNKNOWN. No deployed database or production runtime catalogue was inspected.

**Disposition:** source fan-in refined; exact production permission inventory and runtime activation remain OPEN. No phase acceptance or runtime authorization follows from this addendum.


## 10. Current-main actor-provenance hardening — 2026-12-14

D02-W1-EC02-007 removes the legacy public `FoundationApplication.check_business_access(actor_id, permission, business_id)` facade. It accepted an arbitrary actor string and did not validate a `TrustedRequestContext`. The bounded repository search found only test callers; no non-test source caller was identified. Tests now call the application-owned low-level `AccessController.require` directly when characterizing the authorization component, and a regression test asserts that the raw-actor application facade is absent.

The three remaining direct FoundationApplication `AccessController.require` call expressions are:
- `check_business_access_as` — actor from `_trusted_employee_id(context)`;
- `get_business_as` — actor from `_trusted_employee_id(context)`;
- `transition_incident_as` — actor from `_trusted_employee_id(context)`.

The six `AuthorizedPlatformCommandService` expressions remain injected candidates with no proven non-test Foundation binding. The 38 injected `require_scope` bindings remain unproven. This hardening does not establish external runtime composition or ingress completeness, and it does not close D02 global R8 or any of the 11 D05 EC-02 rows. The low-level AccessController remains an internal component and must not be exposed directly as an untrusted application/API boundary.

Canonical decision: `docs/implementation/W1_D02_EC02_RAW_ACTOR_FACADE_RETIREMENT_DECISION_2026-12-14.md`.


## 4. Current-main supersession — AuthorizedPlatformCommandService — 14 December 2026

PR #1514 merged at 75066d9af251ff1f390fd04d73e9379b2d6e0181. The six former `self.access.require` expressions were replaced by six `self.foundation.check_business_access_as` calls. The service constructor now requires an actual `FoundationApplication` instance; each call passes the exact TrustedRequestContext and Business ID to the Foundation facade. The bounded constructor search still finds only test constructions, so this proves the service's class-level Foundation binding but not production composition or external ingress.

The prior ten-call `AccessController.require` census is historical. Current source has three direct `AccessController.require` expressions in FoundationApplication (including check_business_access_as); the six platform-command service operations are callers of that trusted facade, not direct AccessController callers. The separate 38 injected `require_scope` bindings remain unproven. No D05 row status or W1 gate is changed by this source hardening.
