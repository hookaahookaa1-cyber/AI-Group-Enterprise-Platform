# W1 A10 — Foundation Append Acknowledgement Current-Main Reconciliation

**Status:** DENIAL PRESERVATION IMPLEMENTED FOR INSPECTED AUTHORIZATION PATHS; GENERIC APPEND ACKNOWLEDGEMENT / SAME-EVENT RESOLUTION OPEN  
**Inspected main:** 90f214d31a92058a5c9a5af7ab33c7ff25b25a36  
**Issue:** #521  
**Related:** D02 GAP-06/GAP-07 source-specific contract proposal; PR #1067 draft A10 records; Master Execution Plan §17.69

## 1. Executive determination

A10 contains two distinct questions:

1. Does a Foundation authorization denial remain caller-visible when its denial-audit append or diagnostic logging fails? For the inspected scoped and legacy Business authorization paths, current main already implements this behavior and has focused fault tests.
2. Does the generic Foundation repository contract define a portable, trustworthy append acknowledgement and same-event resolution after a lost response? It does not. This remains open.

The stale A10 denial-preservation draft on PR #1067 describes the pre-fix inline append sequence. It must not be merged unchanged.

## 2. Denial-preservation source and test evidence

### 2.1 Scoped Group / Company / Business authorization

ScopedAccessMixin._append_denial_audit calls repository.append_audit(event) in a try block. On failure it emits only:
- fixed failure code authorization_denial_audit_append_failed;
- exception type name;
- a fixed message.

A failing logging handler is caught separately so it cannot replace the original authorization result.

_audit_scope_denial routes the require_scope denial branches through this helper. The method then raises the intended AccessDeniedError or RecordNotFoundError.

### 2.2 Legacy Business authorization

AccessController inherits ScopedAccessMixin; AccessController.require uses the same _append_denial_audit helper for the observed legacy Business denial/missing-target branches. The helper is not a durable incident or exception channel.

### 2.3 Current-main fault tests

tests/test_scoped_access_control.py contains:
- test_denial_audit_append_failure_preserves_scoped_access_denial_and_emits_safe_diagnostic;
- test_missing_scope_audit_append_failure_preserves_record_not_found;
- test_legacy_business_denial_audit_append_failure_preserves_record_not_found;
- test_logging_failure_does_not_replace_primary_scoped_denial.

The tests inject an audit append failure and, in the first case, inspect the fixed diagnostic fields and verify sensitive exception text and actor/scope identifiers are not emitted. A separate test injects logger failure and confirms the primary denial remains.

**Limit:** this establishes caller-result preservation and local best-effort diagnostics for these paths. It does not establish durable exception persistence, alert delivery, notification acknowledgement, independent operational handling, or every authorization/mutation caller in the repository. Allowed-path audit append failure is a separate outcome and must not be relabelled as denial.

## 3. Generic Foundation append contract — exact current-main boundary

### 3.1 Protocol and event identity

src/group_foundation/repository.py defines:
- AuditEvent.event_id as caller-supplied identity alongside actor/action/resource/scope/outcome/reason/time/correlation fields;
- RegistryRepository.append_audit(event) -> None;
- list_audit_events filters only by optional correlation ID, resource type and resource ID.

The Protocol does not define:
- typed COMMITTED / REJECTED / UNKNOWN acknowledgement;
- transaction ownership or commit boundary result;
- stable event-ID derivation/reuse on retry;
- exact event-ID lookup;
- immutable-field comparison contract;
- pinned snapshot, cursor, high-water mark, count, terminal proof or completeness result.

### 3.2 In-memory reference adapter

The in-memory adapter rejects duplicate event IDs by scanning its local event list. Its transaction context is immediate and provides no rollback/durability boundary. This is unit-test/reference behavior, not production storage proof.

### 3.3 SQLite reference adapter

SQLiteRegistryRepository.append_audit inserts the row and updates the in-memory read model; it does not itself begin or commit a transaction.

The repository transaction context begins and commits only when it owns the connection transaction. Nested calls join the caller-owned transaction. The connection uses autocommit for standalone statements. Therefore the append commit boundary depends on whether the caller has already opened a transaction. The generic Protocol returns no receipt indicating that boundary.

SQLite is explicitly a reference/development adapter, not a production provider selection.

## 4. TIA append-or-confirm — producer-specific behavior only

The current src/tia/agents/reconciliation_outbox.py and src/tia/agents/model_usage_audit.py implement narrower patterns:
1. deterministic destination Foundation event ID is derived from the source producer's stable identity;
2. the relay calls Foundation append_audit;
3. after an append exception, it performs a resource-filtered list_audit_events query;
4. it scans for the exact event ID and compares immutable fields;
5. only an exact match allows that producer's own source outbox to be acknowledged; ambiguous/unavailable read-back leaves it pending.

The focused tests tests/test_tia_reconciliation_outbox.py and tests/test_tia_model_usage_audit.py contain scenarios for commit-then-response-loss, unavailable/ambiguous read-back and conflicting same-ID evidence.

These tests are specific to those TIA producer/relay contracts. They do not establish stable event IDs for all Foundation producers, generic event-ID lookup, adapter-wide read-after-write consistency, or a portable Foundation append acknowledgement.

## 5. A10 closure requirements

Before a generic Foundation contract or implementation is accepted, the responsible technical/policy owners must resolve:
- transaction ownership and commit boundary for standalone and caller-owned transactions;
- event-ID authority, stability, immutability and retry reuse;
- exact same-event read-back and immutable fields compared;
- semantics for COMMITTED, definite REJECTED and UNKNOWN;
- behavior for unavailable, incomplete, stale, empty and conflicting read results;
- exact-scope authorization of resolution/history reads;
- producer/action policy coverage and metadata minimization;
- source history completeness, retention and recovery boundaries;
- D01 handling for append/exception UNKNOWN without claiming delivery;
- adapter conformance tests, including restart, commit-lost-ack and transaction rollback.

An empty filtered read is not proof of non-commit without a pinned, complete snapshot contract. Duplicate identity is not proof of equal immutable content. UNKNOWN remains UNKNOWN; no blind retry, new identity or false source acknowledgement.

## 6. Disposition

- Foundation scoped/legacy denial-preservation: IMPLEMENTED AND TEST-DEFINED for the inspected paths.
- Generic Foundation append acknowledgement: NOT ESTABLISHED.
- Transaction ownership contract: NOT ESTABLISHED at the generic Protocol boundary.
- Generic same-event resolution/read-back: NOT ESTABLISHED.
- GAP-07 complete history enumeration: OPEN.
- Independent operational exception channel: OPEN / NOT PROVEN.
- W1/#521: OPEN / BLOCKING W2.

No API/schema/receipt, new event ID contract, queue, bridge, provider, permission, key, retention policy, export, replay, deployment or production behavior is approved by this reconciliation. No tests were run for this documentation increment.
