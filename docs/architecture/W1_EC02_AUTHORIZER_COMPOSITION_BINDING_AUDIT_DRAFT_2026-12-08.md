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
