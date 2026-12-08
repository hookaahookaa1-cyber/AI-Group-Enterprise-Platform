# W1 A9 — Provider Adapter Registration and Hook Reachability Census

**Review date:** 2026-12-08  
**Initial census baseline:** `main` at `545c4d590670493f1e9d770ff0bf237b4334dfbb`  
**Follow-up tree baseline:** `main` at `1fa0d3958342419a40d8971c00918e0556763182`  
**Status:** BOUNDED SOURCE / TEST CENSUS — NOT A COMPLETE DEPLOYMENT OR RUNTIME REGISTRATION INVENTORY

## 1. Executive finding

The concrete provider adapter factory currently creates two adapter classes: `_DiscoveryToolAdapter` and `_WebsiteInspectionToolAdapter`. Both inherit `_ProviderUsageAdapter`, which implements `record_reconciliation_case`. Thus the exact concrete hook implementation is one inherited implementation shared by the two factory-produced adapter types.

This does **not** constrain the full ToolBroker adapter boundary. `ToolBroker` accepts an injected mapping of arbitrary `ToolAdapter` values and discovers the optional hook structurally with `getattr(adapter, "record_reconciliation_case", None)`. `ProviderRegistration.adapter` is typed `Any`; the registry itself does not enforce a runtime adapter base class or a hook protocol. The factory checks provider identity, contract version, and kind-specific operation methods, but does not require the adapter to inherit from a particular class.

Therefore the one concrete inherited implementation is not evidence that every runtime-reachable hook implementation is that implementation.

## 2. Exact source boundaries

### 2.1 Provider registry

- `src/tia/provider_registry.py` defines `ProviderRegistration` with `adapter: Any`.
- `TIAProviderRegistry.register` checks only duplicate key identity and stores the registration.
- `resolve` checks registered kind/provider/version, required capabilities, data classification, enabled, ready/healthy and conformance flags. It does not inspect the adapter class or reconciliation-hook contract.
- `tests/test_tia_provider_registry.py` deliberately registers `adapter=object()` to test registry metadata and readiness. This confirms registry storage itself is not a runtime adapter type-conformance gate.

### 2.2 Factory-produced provider adapters

`src/tia/provider_tool_adapters.py::build_provider_tool_bindings` iterates every `registry.list_registrations()` entry and creates:

| Registration kind | Concrete factory class | Inherited reconciliation hook |
|---|---|---|
| `ProviderKind.DISCOVERY` | `_DiscoveryToolAdapter` | `_ProviderUsageAdapter.record_reconciliation_case` |
| `ProviderKind.WEBSITE_INSPECTION` | `_WebsiteInspectionToolAdapter` | `_ProviderUsageAdapter.record_reconciliation_case` |

The factory validates adapter `provider_id` and `contract_version`, plus `discover` or parser-only `inspect_document` capability. It requires a Business-scoped usage binding. It does not validate hook method signature, descriptor type, hook purity, exception minimization, or hook failure semantics.

The two factory classes share the same inherited raw-`error` hook. The hook currently filters exact `ProviderOperationFailed` and `ProviderAccountingFailed` instances, validates the derived reservation identity and (for overrun) typed receipt fields, then writes a case when the reservation remains eligible. The current concrete persistence path does not require exception text; this does not sanitize the exception object before it reaches the method.

### 2.3 ToolBroker injection and hook dispatch

- `src/tia/agents/runtime.py::build_tia_agent_runtime` accepts `tool_adapters: Mapping[str, ToolAdapter]` from its caller and passes that mapping directly into `ToolBroker`. This factory does not itself call `build_provider_tool_bindings`.
- `src/tia/agents/tool_broker.py` accepts the adapter mapping and, after marking an entered invocation `outcome_unknown`, obtains the hook with `getattr(adapter, "record_reconciliation_case", None)`. Any callable attribute is invoked with the original exception as `error=invocation_error`.
- The ToolBroker dispatch is structural, not restricted to the two provider factory classes. A custom/injected adapter can expose a different hook implementation or no hook.
- `src/tia/discovery/ingestion.py::DiscoveryIngestionService.run_with_provider` and `src/tia/website_intelligence/inspection.py::WebsiteInspectionService.inspect_with_provider` receive the registry and broker by injection, resolve a registration, and invoke its generated tool ID. They do not compose the registry, usage binding, adapter map or broker themselves.

## 3. Bounded construction/call-site search

Exact-identifier repository search on the default branch found:

- One production definition of `build_provider_tool_bindings`; the exact call-site result found in the indexed search is the test helper in `tests/test_tia_governed_provider_integration.py::broker_for`.
- One production definition of `build_tia_agent_runtime`; the exact call-site result found is `tests/test_tia_runtime_composition.py`.
- The runtime-composition tests inject empty or test adapter mappings, including a direct discovery adapter case.
- `ProviderRegistration(` exact code-search results identify `tests/test_tia_provider_registry.py` and `tests/test_tia_governed_provider_integration.py`; no production registration constructor was returned by this bounded search.
- Exact `record_reconciliation_case` search returns the ToolBroker structural dispatch and the inherited concrete implementation in `src/tia/provider_tool_adapters.py`; no test-specific custom hook implementation was returned by this search.

**Important limitation:** GitHub code search is not a complete repository tree scan and can omit paths, aliases, factories, reflection, dependency injection, dynamically loaded plugins, generated code and deployment configuration. These results do not establish that no production provider registration/composition exists elsewhere or outside the repository.

## 4. Reachability classification

| Surface | Evidence | Disposition |
|---|---|---|
| Provider registry object | Arbitrary `adapter: Any`; no class/protocol gate | Registry does not constrain hook implementation |
| Factory-built discovery adapter | Inherits shared provider usage adapter | Current inherited hook receives raw exception |
| Factory-built website parser adapter | Inherits shared provider usage adapter | Current inherited hook receives raw exception |
| Direct ToolBroker adapter injection | Arbitrary mapping accepted; hook discovered by `getattr` | Additional hook implementations are structurally reachable |
| Current production composition of provider factory + broker | No complete composition root established by this bounded search | UNKNOWN / NOT PROVEN |
| External/dynamic registration and deployment composition | Not examined | UNKNOWN / NOT PROVEN |

## 5. Consequences for D02 proposal

The source-specific minimized descriptor proposed in `W1_A9_D02_RECONCILIATION_FAILURE_DESCRIPTOR_PROPOSAL_2026-12-08.md` is necessary but not sufficient on its own. D02 must decide and test:

1. Whether the hook is part of a closed provider adapter protocol, a separate injected port, or removed from generic ToolBroker dispatch.
2. Whether custom adapters may implement reconciliation hooks and, if so, how they are registered, versioned, type-checked and conformance-tested.
3. Whether provider usage reconciliation is owned only by the two factory-built classes or can be invoked by arbitrary ToolBroker adapters.
4. How a missing hook, unsupported failure type, hook exception and audit append failure preserve UNKNOWN/non-replayable semantics without raw exception chaining.
5. How runtime composition proves that only approved hook implementations are reachable in a deployed application.

The descriptor must not be treated as a generic ToolBroker exception envelope. Do not introduce a universal exception bus or parallel exception queue.

## 6. Required closure evidence

- Obtain the complete repository tree and scan every Python source, app composition module, plugin loader, entry point, dependency container and test fixture for registry/factory/runtime construction.
- Identify deployment manifests and environment-specific composition; repository-only code search is insufficient.
- Enumerate every adapter mapping passed to ToolBroker and every registry registration source.
- Add hostile custom adapter tests proving that no raw exception object crosses the accepted hook boundary.
- Add positive/negative conformance tests for every approved hook implementation, including wrong descriptor types and unsupported exception classes.
- Exercise hook failure, outcome-unknown audit failure, both failures together, and exception context/cause/traceback behavior.
- Retain no-blind-replay and operator-review invariants.
- Obtain D02/D04/D05/D01 and Architecture/Security review before runtime contract changes.

## 7. Status

Documentation-only source/test census. No application tests run. No runtime, schema, API, provider, credential, permission, key, telemetry, retention, export, deployment or production behavior changed.

D02 remains DRAFT / NOT ACCEPTED. A9 remains OPEN / NOT PROVEN. EC-09/EC-12 remain PARTIAL / OPEN. W1/#521 remains OPEN / BLOCKING W2. W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.


## 8. Follow-up repository-tree and consumer evidence (2026-12-08)

A complete Git tree response for commit `1fa0d3958342419a40d8971c00918e0556763182` returned 982 entries, including 627 Python files, with `truncated=false`. This verifies tree enumeration, not a full semantic read of all 627 files.

### 8.1 TIA-specific exact searches

The following indexed exact-identifier searches were run against the default branch:

| Search | Results | Returned paths |
|---|---:|---|
| `ToolBroker(` | 8 | `src/tia/agents/runtime.py`, six TIA/general test files, and `src/group_operating_systems/tools/foundation_context.py` |
| `build_provider_tool_bindings(` | 2 | `src/tia/provider_tool_adapters.py`, `tests/test_tia_governed_provider_integration.py` |
| `TIAProviderRegistry(` | 2 | `tests/test_tia_provider_registry.py`, `tests/test_tia_governed_provider_integration.py` |
| `ProviderRegistration(` | 2 | Same two test files |
| `tool_adapters:` | 1 | `src/tia/agents/runtime.py` |
| `tool_adapters=` | 1 | `tests/test_tia_runtime_composition.py` |
| `record_reconciliation_case` | 2 | `src/tia/agents/tool_broker.py`, `src/tia/provider_tool_adapters.py` |
| `provider_registry.register(` | 0 | No indexed match |
| `registry.register(ProviderRegistration` | 1 | `tests/test_tia_governed_provider_integration.py` |

The exact `ToolBroker(` result in `src/group_operating_systems/tools/foundation_context.py` imports and constructs `GroupToolBroker` from `group_operating_systems.tools.broker`; it is a distinct broker class and not evidence of another TIA `record_reconciliation_case` dispatch. The TIA ToolBroker source still contains the single dynamic hook lookup at its post-`outcome_unknown` reconciliation boundary.

### 8.2 Tree-path and deployment-file scan

The complete tree path list was filtered for likely entrypoint, bootstrap, composition, dependency-container, deployment and provider-configuration names, plus conventional deployment filenames. It surfaced GitHub Actions workflows, `pyproject.toml`, API/platform runtime modules and the TIA runtime/factory files. No conventional Dockerfile, docker-compose file, Procfile, Terraform file, Cloud Build file or app.yaml appeared in that selected path-pattern scan.

This is only a filename/path scan. It does not establish that no deployment configuration, launch command, hosted runtime composition, dynamic import, reflection, external plugin, or environment-specific injection exists.

### 8.3 Updated reachability disposition

- **Confirmed in repository source:** two factory-built TIA adapter classes share one inherited hook implementation; TIA ToolBroker accepts a caller-supplied adapter mapping and performs structural hook lookup; provider registry metadata does not enforce a hook protocol.
- **Not established:** a production composition root joining provider registry, usage binding, `build_provider_tool_bindings`, and `build_tia_agent_runtime`; every external/dynamic registration path; deployment-specific composition; external telemetry and exception exporters.
- **Separate broker:** GroupToolBroker consumers are not counted as TIA ToolBroker adapter/hook implementations.

The next closure step is a semantic source-by-source audit of relevant Python composition candidates and any deployment/launch evidence available to the project, followed by D02/D04/D05/D01 and Architecture/Security review. Do not alter the runtime hook contract before those gates accept the design.

**Updated status:** D02 DRAFT / NOT ACCEPTED; A9 OPEN / NOT PROVEN; EC-09/EC-12 PARTIAL / OPEN; W1/#521 OPEN / BLOCKING W2. Documentation-only; no application tests run.


## 9. Semantic composition audit — current-main source follow-up (2026-12-08)

This follow-up fetched and inspected the current-main source for the runtime factory, registry, provider binding factory, both provider-consuming application services, ToolBroker's terminal exception path, and the relevant test compositions after PR #1113 merged as `8f4a8e5ad8ced20560ca94a369050ec3e8791042`.

### 9.1 Composition boundary confirmed in source

- `build_tia_agent_runtime` accepts a caller-supplied `tool_registry` and `tool_adapters` mapping and passes them directly to `ToolBroker`. It does not call `build_provider_tool_bindings`, construct a `TIAProviderRegistry`, or register provider adapters.
- `build_provider_tool_bindings` iterates a pre-populated registry and creates the Discovery / Website Inspection adapters. Its exact call in the inspected test tree is inside `tests/test_tia_governed_provider_integration.py::broker_for`, which also constructs the test usage guard, usage bindings, reconciliation store, ToolRegistry and ToolBroker.
- `build_tia_agent_runtime` exact call sites in the inspected test tree are in `tests/test_tia_runtime_composition.py`. Those tests inject explicit test/reference dependencies and adapter mappings; they are not production application callers.
- `TIAProviderRegistry.register` remains a simple in-memory registration operation. The exact `ProviderRegistration` construction/call sites found in the bounded search are in provider registry and governed-provider tests; no non-test registration caller was established.
- `DiscoveryIngestionService.run_with_provider` and `WebsiteInspectionService.inspect_with_provider` receive both registry and ToolBroker by injection. They resolve a registration and invoke its tool ID, but do not build the registry, provider bindings, adapter map, usage executor or broker.
- The existing API/launcher composition audit in `W1_EC02_AUTHORIZER_COMPOSITION_BINDING_AUDIT_DRAFT_2026-12-08.md` separately records that the default module-level API object is health/OpenAPI only and that no in-repository production API launcher or unified Foundation/Group Tool/Operations service graph was established in its bounded search.

**Disposition:** the current repository contains reusable source factories and test/reference compositions, but the inspected paths do not establish a non-test in-repository production composition that joins provider registration, usage binding, `build_provider_tool_bindings`, `build_tia_agent_runtime`, Discovery/Website services and lifecycle ownership. External deployment wiring remains UNKNOWN; no claim of global absence is made.

### 9.2 Exception-hook handoff semantics confirmed

- ToolBroker first calls `invocation_ledger.mark_unknown(...)` after an entered adapter raises (except its separately handled known-not-started paths).
- It then performs structural `getattr(adapter, "record_reconciliation_case", None)` lookup and passes the original `invocation_error` object as `error`.
- A hook exception is wrapped in `ToolBrokerError` using exception chaining (`from reconciliation_error`). The later terminal audit append failure is separately wrapped using `from audit_exc`. The original provider exception, reconciliation exception and audit exception therefore remain distinct possible exception/context surfaces; a minimized provider-failure descriptor alone would not sanitize the other chained failures.
- The only concrete hook implementation found in the bounded source search remains `_ProviderUsageAdapter.record_reconciliation_case`. It filters exact `ProviderOperationFailed` / `ProviderAccountingFailed` types, checks the exact derived reservation ID, and for the overrun branch checks typed receipt/provider/service/attempt/currency/units/cost before creating a case. Its current persistence logic does not stringify the raw exception message, but the raw object still crosses the structural hook boundary.

### 9.3 Scope and limits

This is a semantic review of the named source and test files plus bounded identifier searches. It is not a full semantic read of all 627 Python files, a complete reflection/dynamic-import/plugin inventory, a deployment-platform audit, or a hosted telemetry/exporter review. The existing UNKNOWN / NOT PROVEN classifications for external composition, tracing/exporters, crash reporting and external exception sinks remain unchanged.

No application source or tests were changed or executed in this documentation increment. D02 remains DRAFT / NOT ACCEPTED; A9 remains OPEN / NOT PROVEN; EC-09/EC-12 remain PARTIAL / OPEN; W1/#521 remains OPEN / BLOCKING W2. No runtime contract, provider, credential, permission, key, telemetry, retention, export, deployment or production setting was changed.
