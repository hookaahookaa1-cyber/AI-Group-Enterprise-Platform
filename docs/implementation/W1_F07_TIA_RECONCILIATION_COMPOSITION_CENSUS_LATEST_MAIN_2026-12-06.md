# W1 F-07 — TIAReconciliationService Composition Census (Latest Main)

**Review date:** 2026-12-06  
**Exact baseline:** `ee4bf5f83133fbc95f9366d6696d8a22a51768c9`  
**Status:** BOUNDED SOURCE AND TEST CENSUS — PRODUCTION COMPOSITION NOT ESTABLISHED  
**Supersedes:** the narrower path census recorded in PR #953; PR #953 remains an earlier draft record and is not merged.

## 1. Executive finding

At the exact baseline above, a bounded scan of the complete TIA Python source tree, the complete AI Group Platform Python source tree, selected API composition modules, and relevant TIA/reconciliation/runtime-composition tests found no production construction of `TIAReconciliationService` and no concrete implementation of its `ReconciliationAuditSink` Protocol.

The only source references to `TIAReconciliationService` are its class/Protocol definition and package export. The only test construction sites found are direct test compositions in `tests/test_tia_reconciliation.py` and `tests/test_tia_sqlite_reconciliation.py`.

This supports a stronger finding than a few-file spot check, but it is still bounded to the exact paths and patterns described below. It is not a claim that every Python file, plugin, external deployment manifest, dynamic import, generated module or out-of-repository composition was examined.

## 2. Exact scan scope

The scan used the recursive Git tree at baseline `ee4bf5f83133fbc95f9366d6696d8a22a51768c9`, then fetched blob contents and searched them directly (not GitHub's potentially stale code-search index).

| Scope | Files scanned | Result |
|---|---:|---|
| All `src/tia/**/*.py` | 75 | No production constructor/composition; Protocol and service definition only |
| All `src/ai_group_platform/**/*.py` | 39 | No service or sink references |
| API composition files: `src/ai_group_api/app.py`, `dependencies.py`, `model_recommendation_composition.py` | 3 | No service or sink references |
| Relevant test files matching TIA/reconciliation/runtime-composition path scope | 57 | Two direct test construction sites; no production composition |

Total scanned: 174 Python files across the stated source and test scopes.

## 3. Source findings

### 3.1 Service and Protocol

- `src/tia/agents/reconciliation.py` defines `ReconciliationAuditSink(Protocol)` and `TIAReconciliationService`.
- The service constructor accepts `audit_sink: ReconciliationAuditSink` by injection. It does not instantiate a concrete adapter, select a destination, resolve a trusted principal, or verify durability/acknowledgement/recovery properties.
- `src/tia/agents/__init__.py` re-exports the service and runtime factory names. Re-export is not composition.

### 3.2 Existing TIA runtime factories

- `build_tia_agent_runtime()` in `src/tia/agents/runtime.py` constructs `TIAAgentTaskWorker` and `ToolBroker`, and optionally a model-usage outbox relay. It uses `ToolAuditSink`, not `ReconciliationAuditSink`; it does not instantiate `TIAReconciliationService`.
- `build_sqlite_tia_usage_overrun_service()` constructs and returns `TIAProviderUsageOverrunService`, using `SQLiteTIAReconciliationStore` as a case/transaction store. This is a distinct usage-overrun service, not `TIAReconciliationService` for unresolved provider invocation reconciliation.
- The shared store type does not make the two service contracts interchangeable and does not supply the missing injected service-level audit sink.

### 3.3 Other scanned application/runtime modules

The complete `src/tia/` Python tree and `src/ai_group_platform/` Python tree were scanned. The selected API composition modules listed in §2 were also scanned. No additional service constructor or sink implementation appeared in those scopes.

## 4. Test evidence

The only `TIAReconciliationService` constructor sites found in the 57 relevant test files were:

1. `tests/test_tia_reconciliation.py` — constructs the service using local test doubles (`Cases`, `Authorizer`, `Verifier`, `Transactions`, and in-memory `Audit`).
2. `tests/test_tia_sqlite_reconciliation.py` — constructs the service using the SQLite reference store and local Authorizer/EvidenceVerifier plus a no-op `AuditSink`.

These tests establish behavior under direct test injection. They do not establish a production composition root, concrete durable audit adapter, trusted production actor resolver, or operational recovery path.

The runtime-composition test `tests/test_tia_runtime_composition.py` verifies the worker/ToolBroker composition and model-usage relay. It does not construct `TIAReconciliationService`.

## 5. Disposition

**Confirmed implementation/composition evidence gap for the service-level F-07 audit path.**

The evidence does not support treating:
- the TIA Agent runtime factory as a composition of `TIAReconciliationService`;
- the Usage Overrun service factory as the same reconciliation service;
- a Protocol or test fake as a concrete production audit adapter;
- the terminal SQLite reconciliation outbox/relay as proof that the injected service-level `inspect` and `decision_authorized` audit calls are durably captured.

The existing terminal outbox/relay remains a distinct partial evidence path. It does not close the service-level injected sink composition gap.

## 6. Required closure sequence

1. Confirm the intended application entry point and whether the service is expected to be reachable in the current implementation scope.
2. If required, define the exact composition boundary and concrete audit adapter only after the D02 event/producer contract is accepted.
3. Bind authenticated actor/principal and exact Group/Company/Business scope; do not treat an arbitrary role ID as a trusted principal.
4. Specify typed append acknowledgement, stable event identity, idempotent retry, UNKNOWN handling, failure-preserving denial/error semantics, and completeness/recovery requirements.
5. Test the real composition and adapter, including inspect-read audit failure, pre-transaction decision audit failure, transaction failure plus failure-audit failure, partial/mismatched outcomes, restart/recovery and lost acknowledgement.
6. Prove durable/independent recovery and administrative/failure-domain separation separately from SQLite reference tests.
7. Keep AD-040 assurance and Owner acceptance as separate gates.

## 7. Limitations and status

- This scan does not include every Python file outside the stated scopes, external deployment packaging, dynamic plugin registrations or out-of-repository callers.
- No runtime or test changes were made; no tests were executed by this documentation increment.
- D02 remains a draft, not an accepted technical contract.
- AD-040 remains NOT ASSIGNED / NOT STARTED and NOT ACCEPTED.
- W1 remains OPEN and BLOCKING W2.
- No W1 exit, W2 start, W7 acceptance, production readiness or production activation is claimed.
