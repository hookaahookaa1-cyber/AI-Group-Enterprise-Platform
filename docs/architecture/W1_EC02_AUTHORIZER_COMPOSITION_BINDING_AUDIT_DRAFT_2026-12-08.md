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