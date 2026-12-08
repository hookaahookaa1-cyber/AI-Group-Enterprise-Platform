# W1 A9 Hook Contract and D05 Indirect Foundation Source Census

**Review date:** 2026-12-08  
**Baseline:** `main` at `4cbf420feff7b3dc039caed2f7fe120bad980fa3`  
**Status:** Bounded source review; A9 and W1 remain open

## 1. Purpose and limits

This note extends (does not replace) the current-main A9 reconciliation in PR #1105 and the existing Foundation producer inventory / 77-row direct-constructor schedule. It distinguishes concrete implementation facts from interface and sink coverage that remain unproven.

The review used repository code search and direct source inspection of:
- `src/tia/agents/tool_broker.py`
- `src/tia/provider_tool_adapters.py`
- `src/tia/agents/audit_sink.py`
- `src/group_foundation/repository.py`
- `src/group_foundation/sqlite_repository.py`
- `docs/implementation/W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md`
- `docs/implementation/MASTER_EXECUTION_PLAN.md`

This is not an AST/dataflow scan, full runtime dependency-injection inventory, production telemetry inspection, or proof of absence from every sink.

## 2. Reconciliation hook inventory

A current-main repository search for the exact identifier `record_reconciliation_case` returned two source matches:

| Location | Role | Finding |
|---|---|---|
| `src/tia/agents/tool_broker.py` | Dynamic hook discovery and invocation | Uses `getattr(adapter, "record_reconciliation_case", None)`; if callable, invokes it after marking the ledger outcome unknown and passes the original `invocation_error` object as `error`. |
| `src/tia/provider_tool_adapters.py` | Concrete hook implementation | The reviewed `_ProviderUsageAdapter.record_reconciliation_case` is the only concrete implementation found by this search. |

### 2.1 Bounded positive evidence

The current provider adapter validates typed provider operation/accounting failure forms and reservation/provider/tool identity before recording its reconciliation case. The reviewed persistence path uses typed fields and does not need the raw exception message. This supports the limited conclusion that the current concrete adapter does not intentionally persist the arbitrary exception message through the inspected case-construction path.

### 2.2 Unresolved contract boundary

The ToolBroker hook is a dynamic structural extension point, not a statically constrained sanitized-error interface. The caller passes the raw exception object. The hook contract does not currently require:
- a closed typed failure DTO or enum classification;
- a field-level allowlist for error metadata;
- prohibition on inspecting/stringifying `str(error)`, `repr(error)`, `error.args`, `__context__`, `__cause__` or traceback data;
- a conformance test proving every registered implementation drops raw exception text and object references;
- a declaration of which downstream logs, traces, reconciliation records or diagnostics may receive the error.

Only one concrete implementation was found in repository search. That is not proof that runtime-registered adapters or future implementations are constrained to it.

### 2.3 Exception propagation paths

After provider entry, ToolBroker marks the invocation outcome unknown and then:
1. invokes the optional reconciliation hook with the original exception;
2. records an outcome-unknown audit event;
3. re-raises the original invocation exception if those operations succeed.

Failures in reconciliation-case creation or outcome-unknown audit append are wrapped in `ToolBrokerError` using exception chaining. Other ledger, stale-lease and provider-not-started branches also contain chained exceptions. The gateway's bounded caller-facing context-removal fix does not sanitize every post-entry provider exception path.

**Finding:** no confirmed secret disclosure is established by this source review. The current provider adapter's typed persistence behavior is a positive bounded fact. The generic hook and exception-object boundary, and all other sinks, remain NOT PROVEN. A9 remains OPEN.

## 3. D05 indirect source surfaces beyond the 77 direct constructors

The existing `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md` records 77 direct Foundation `AuditEvent(...)` constructor occurrences across 21 source files. It explicitly says this is a bounded source-search result, not an exhaustive AST/static-analysis census.

Additional source surfaces observed in current-main review:

| Surface | Example | Classification |
|---|---|---|
| Shared producer helpers | `governance._audit`, TIA application `_audit`, registry `_record_registry_creation` | Indirect producers/call-site fan-in; enumerate callers and dynamic values separately |
| TIA tool audit sink | `src/tia/agents/audit_sink.py` | Concrete adapter constructing Foundation AuditEvent from ToolBroker attempt metadata |
| Source-outbox relays | `src/tia/agents/reconciliation_outbox.py`, `src/tia/agents/model_usage_audit.py` | Relay producers that append Foundation events from distinct source outboxes |
| Repository Protocol and adapters | `RegistryRepository.append_audit`, in-memory and SQLite implementations | Persistence boundary/adapters, not business event classes |
| Injected audit ports | `TaskOutputAuditSink` and other Protocols | Interface-only until concrete implementation and composition are located |
| Separate event models | `SecretAccessAuditEvent`, `PreparedGroupToolAuditEvent` and witness receipts | Distinct evidence sources; not Foundation AuditEvent rows by type |

The source-outbox relays have their own event identity and append/confirmation semantics. They must not be double-counted as direct constructor occurrences or conflated with Group Tool witness events. Likewise, a Protocol declaration is not evidence that a concrete durable sink exists.

The Foundation repository's `append_audit` contract is a write boundary. Its `list_audit_events` interface does not establish complete-history enumeration, stable cursor/snapshot semantics or high-water proof; see the existing A10/A7 reconciliations.

## 3.2 Application/runtime composition constructor search

A separate exact constructor-call search was run for selected audit-bearing services to determine whether the Protocol-only finding could be closed by a production composition already present in the source tree.

| Service constructor | Search results | Composition evidence |
|---|---|---|
| `TaskOutputApplicationService(` | `tests/test_task_output_application_service.py`, `tests/test_d01_integrated_task_cycle.py` | Both matches are tests; the integrated test injects its test audit object. No production constructor call found by exact search. |
| `OperationsQueryApplicationService(` | `tests/test_operations_query_service.py` | Test-only composition with test Audit fake. |
| `TIAReconciliationService(` | `tests/test_tia_reconciliation.py`, `tests/test_tia_sqlite_reconciliation.py` | Test-only compositions inject local fake Audit/AuditSink. |
| `HRLifecycleApplicationService(` | `tests/test_hr_lifecycle_workflows.py` | Test-only composition injects `_Audit`. |
| `KnowledgeApplicationService(` | `tests/test_knowledge_learning_management.py` | Test-only composition injects `_Audit`. |
| `FinanceBudgetApplicationService(`, `ResearchApplicationService(`, `LegalApplicationService(` | No exact constructor-call result | No composition established by this exact search; absence is not proof of no indirect factory or alternate constructor. |

**Interpretation:** for the first five exact constructor names, the bounded code-search results were confined to tests, not production API/runtime composition. Combined with the exact audit-method search, this strengthens the classification of those reviewed ports as `NO PRODUCTION COMPOSITION IDENTIFIED / UNKNOWN`. It does not prove global absence: factories may use aliases, reflection, dependency containers, different constructors or unindexed paths. A complete composition census must trace the application entry points and dependency graph, not rely on exact constructor-name search alone.

Do not change these statuses to `NOT CONFIGURED` globally without a broader entry-point/dependency-injection trace. No production durability or authoritative audit coverage is claimed.

## 4. What is and is not proven

**Proven within the bounded review**
- One dynamic ToolBroker reconciliation hook call site and one concrete implementation were found by exact-identifier search.
- ToolBroker passes the raw invocation exception object to the hook after the invocation is marked outcome-unknown.
- The reviewed concrete provider adapter uses typed failure and reservation fields for its current reconciliation persistence path.
- The 77-row schedule is explicitly a direct-constructor census, not an exhaustive producer inventory.
- The TIA tool audit sink and TIA source-outbox relays are additional indirect source surfaces with distinct source semantics.

**Not proven**
- That every possible runtime adapter/hook implementation is the reviewed concrete implementation.
- That no other adapter, wrapper, decorator or plugin can inspect or emit raw exception data.
- Universal redaction across logs, tracing, metrics, incident/notification systems, crash reporting, CI/test artifacts, recovery and export.
- Complete enumeration of all helper callers, dynamic action values, injected sink implementations or production composition.
- Complete Foundation, Secret, TIA Tool and Group Tool cross-source event coverage.
- Production durability, independent custody, retention or failure-domain separation.

## 5. Required next work

1. Preserve the 77 direct-constructor rows as a bounded register; create a separate caller/implementation/relay map for helpers, injected ports and outboxes.
2. If a sanitized reconciliation hook is approved through D02, replace the raw exception-object parameter with a minimized typed failure classification/DTO and a strict field allowlist. Test message, args, context, cause and traceback non-propagation. This note does not authorize that code change.
3. Expand A9 sink coverage across logging, tracing, metrics, incident/notification, crash reporting, CI/test artifacts, recovery and export.
4. Keep Foundation AuditEvent, SecretAccessAuditEvent, TIA source-outbox records, TIA Tool audit records, Group Tool witnessed events and provider-native receipts distinct unless an explicitly approved mapping says otherwise.
5. Keep A9, D05, GAP-06, GAP-07 and W1 open until their own acceptance evidence exists.

## 6. Governance and validation

Documentation/source review only. No runtime, test, schema, API, permission, provider, credential, key, retention, export, deployment or production behavior changed. No application tests were run.

PR #1105 remains a separate Draft; this note does not treat it as merged. W0 remains ACTIVE / NOT CLOSED. W1/#521 remains OPEN / BLOCKING W2. W2–W7 remain unaccepted. TIA production integration remains gated until accepted W7 and the applicable Owner approvals.
