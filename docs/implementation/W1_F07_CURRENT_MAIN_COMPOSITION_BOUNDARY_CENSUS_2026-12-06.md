# W1 F-07 — Current-Main Composition Boundary Census

**Review date:** 2026-12-06  
**Review baseline:** current `main` at branch creation  
**Related record:** `W1_F07_SERVICE_AUDIT_BOUNDARY_FOLLOWUP_2026-12-06.md`  
**Disposition:** BOUNDED SOURCE-PATH FINDING — production composition NOT ESTABLISHED

## 1. Finding

The current-main files inspected do not establish a production composition of `TIAReconciliationService` with a concrete `ReconciliationAuditSink`.

This is a bounded finding, not proof of global absence. The inspected runtime factory exposes a different service composition and must not be cited as wiring for `TIAReconciliationService`.

## 2. Exact inspected source paths

### 2.1 `src/tia/agents/runtime.py`

The file defines two factories relevant to the boundary:

- `build_tia_agent_runtime(...)` constructs `TIAAgentTaskWorker` and `ToolBroker`, and returns `TIAAgentRuntime`. Its audit dependency is the ToolBroker `ToolAuditSink`. It does not instantiate or return `TIAReconciliationService`.
- `build_sqlite_tia_usage_overrun_service(..., audit_sink)` constructs `SQLiteTIAReconciliationStore` and returns `TIAProviderUsageOverrunService`, injecting the supplied sink into that service. This is the provider-usage-overrun workflow, not `TIAReconciliationService` for unknown provider invocation reconciliation.

The shared `SQLiteTIAReconciliationStore` class implements the case/transaction port used by the latter workflow and coordinates terminal outbox state. Sharing the store type does not merge the service contracts or provide a `ReconciliationAuditSink` implementation.

### 2.2 `src/tia/agents/reconciliation.py`

The service constructor requires injected:
- `ReconciliationCaseRepository`;
- `ReconciliationAuthorizer`;
- `ProviderEvidenceVerifier`;
- `ReconciliationTransactionPort`;
- `ReconciliationAuditSink`.

The audit sink remains a Protocol. The constructor stores the supplied object; it does not construct a concrete adapter or verify a durable destination, trusted actor resolver, append acknowledgement, independent failure domain or relationship to the transaction store.

### 2.3 `src/tia/agents/__init__.py`

The package re-exports `TIAReconciliationService`. Exporting a class is not runtime composition or proof of a reachable application entry point.

### 2.4 `src/tia/application.py`

The inspected TIA business application facade imports and composes the commercial request, counterparty, evidence, discovery, verification, website inspection, RFQ, offer, analysis, risk and reporting services. The inspected file does not import or construct `TIAReconciliationService`.

### 2.5 Tests

The current-main test files inspected instantiate `TIAReconciliationService` directly:

- `tests/test_tia_reconciliation.py`: the test helper injects local `Cases`, `Authorizer`, `Verifier`, `Transactions` and in-memory `Audit` fake.
- `tests/test_tia_sqlite_reconciliation.py`: the service test injects the SQLite reference store, local Authorizer/EvidenceVerifier and a no-op AuditSink fake.

These establish service/reference-store behavior under test injection. They do not establish production composition.

## 3. Cross-check with existing governance/technical records

The current-main `ARCHSEC_W1_EC05_EC11_TECHNICAL_REVIEW.md` records ARCHSEC-W1-EC09-001 as a HIGH blocker: the Protocol is tested with a fake, and production actor resolver/configuration is not established.

The current-main `W1_AUDIT_PORT_AND_NONFOUNDATION_PRODUCER_INVENTORY_SUPPLEMENT.md` records the same bounded result for `ReconciliationAuditSink`.

The current-main `W1_D02_CROSS_CLASS_AUDIT_TECHNICAL_RECONCILIATION_DRAFT.md` lists EC-09 as three distinct source outboxes relayed to Foundation, while separately identifying the Protocol-only `ReconciliationAuditSink` and unresolved actor resolver. D02 remains a draft, not an accepted technical contract.

These existing records align with the source-path inspection above. They do not constitute AD-040 assurance or W1 acceptance.

## 4. Search boundary and confidence statement

This review inspected the exact current-main contents of:
- `src/tia/agents/runtime.py`;
- `src/tia/agents/reconciliation.py`;
- `src/tia/agents/__init__.py`;
- `src/tia/application.py`;
- `tests/test_tia_reconciliation.py`;
- `tests/test_tia_sqlite_reconciliation.py`;
- the three governance/technical documents named above.

The repository code-search index returned excerpts tied to an older commit rather than the current-main baseline. Those stale indexed excerpts were not treated as current-main proof. This record therefore does not claim a complete AST census, all dynamic/alternate compositions, all API entry points, or global absence.

A complete closure census still requires a current-head repository-wide call-site/entry-point scan and review of any dynamic composition or dependency-injection registration.

## 5. Required closure evidence

1. Complete current-head call-site and composition-root census for `TIAReconciliationService`, including API/CLI/worker factories and dynamic registration.
2. If a concrete production composition exists, identify the exact factory/entry point, adapter class, configured destination and actor resolver.
3. If none exists, record that as an explicit implementation gap rather than treating the exported service or usage-overrun factory as a production path.
4. Obtain accepted D02 producer/event mapping, stable event identity, typed append acknowledgement, retry/UNKNOWN, actor/scope and recovery semantics before runtime implementation.
5. Execute adapter and composition tests, including inspect read/audit failure and failure-audit append failure/exception preservation.
6. Prove durable recovery and independent failure/admin boundary separately from SQLite reference tests.
7. Preserve AD-040 assignment/assurance and Owner acceptance as separate gates.

## 6. Scope and project status

- Documentation-only census; no runtime, schema, API, permission, event mapping, provider, credential, deployment or production behavior changes.
- No tests were added or executed by this document.
- No production sink, resolver, complete call-site absence, D02 acceptance, AD-040 assurance, W1 exit, W2 start, W7 acceptance or production readiness is claimed.
- W1 remains OPEN and BLOCKING W2.
