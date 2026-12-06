# W1 F-07 — Service-Level Reconciliation Audit Boundary Follow-up

**Review date:** 2026-12-06  
**Review baseline:** current `main` at branch creation  
**Scope:** EC-09 / F-07 service-level audit composition and deterministic failure semantics  
**Disposition:** CONFIRMED COMPOSITION / DURABILITY EVIDENCE GAP; bounded follow-up test design only

## 1. Executive finding

The current source contains two distinct audit paths that must not be conflated:

1. `TIAReconciliationService` calls an injected `ReconciliationAuditSink` for inspection, the pre-mutation `decision_authorized` record, transaction-failure/ambiguous outcomes, partial/mismatched outcomes and final resolved outcomes.
2. `SQLiteTIAReconciliationStore` writes a terminal reconciliation audit-outbox row in the same SQLite transaction as the coordinated case, invocation and provider-usage transition. `ReconciliationOutboxRelay` later maps that outbox row to a Foundation `AuditEvent`, confirms exact event identity/content where append response is ambiguous, and acknowledges the source row only after confirmation.

The terminal outbox proves neither that the injected service-level sink is durable nor that its inspect/decision/failure calls are mapped to approved Foundation event classes. D05 decision `W1_D05_EC09_PROVIDER_MODEL_USAGE_ACCOUNTING_DECISION.md` §2 explicitly excludes these injected `ReconciliationAuditSink` calls from approved Foundation actions unless a concrete producer/adapter is identified and its mapping verified.

**No concrete production composition of `ReconciliationAuditSink` was identified in this bounded review.** Tests inject in-memory fake sinks. This is a composition and durability evidence gap, not proof that a production adapter is globally absent.

## 2. Source observations

### 2.1 Service-level sink call sites

In `src/tia/agents/reconciliation.py`:

- `inspect`: validates exact Group/Company/Business scope, authorizes, reads open cases, then calls the sink with `action="inspect"` and `outcome="completed"`.
- `resolve`: validates scope/actor/correlation, authorizes, loads the case, checks executor/reviewer and evidence-submitter separation, verifies evidence, then records `decision_authorized` before invoking the transaction port.
- If the transaction port raises, the service attempts to record `transaction_failed_or_ambiguous` and then raises `ReconciliationPartialFailure`.
- If returned state is partial/mismatched, the service attempts to record `partial_or_mismatched_state` and then raises `ReconciliationPartialFailure`.
- After a consistent coordinated transition, it records the final resolved outcome. Failure of this final record is converted to `ReconciliationPartialFailure` with an explicit instruction to inspect before retrying.

The injected sink contract accepts role identifiers and metadata, but its protocol does not itself establish a durable Foundation mapping, trusted actor resolution, append receipt, independent recovery store or transaction relationship with the coordinated transition.

### 2.2 Terminal outbox path

In `src/tia/agents/sqlite_reconciliation.py` and `src/tia/agents/reconciliation_outbox.py`:

- The coordinated SQLite store binds the invocation ledger, provider-usage guard and reconciliation case to one connection.
- The terminal outbox row is committed with the coordinated state transition.
- The relay uses deterministic event IDs and append-or-confirm semantics, then acknowledges the source outbox after append/confirmation.
- Relay tests cover append-before-ack interruption, lost append response, exact-event conflict, cancellation, batch isolation and provider-usage source/outbox atomicity.

This is a separate path with separate event semantics. It does not implement the injected service-level `ReconciliationAuditSink.record(...)` calls.

## 3. Existing test coverage reviewed

### `tests/test_tia_reconciliation.py`

Existing tests cover:
- Foundation denial before case inspection;
- original executor and evidence submitter separation;
- evidence validation and exact scope;
- successful resolution and emitted final outcome;
- audit failure at the pre-transaction `decision_authorized` point preventing the transaction call;
- partial/mismatched coordinated state;
- final audit failure after the transaction port returns, reported as ambiguous and without an invitation to blindly retry.

The sink used by these tests is an in-memory fake. These tests characterize service behavior, not production sink composition or durable delivery.

### `tests/test_tia_sqlite_reconciliation.py`

Existing tests cover:
- same-connection coordinated state changes;
- transactional outbox insertion with the state transition;
- rollback on injected SQLite failures/cancellation;
- idempotent repeat and conflicting evidence;
- outbox acknowledgement transaction boundaries and rollback.

These tests characterize the SQLite reference store and do not supply a production implementation for the service-level sink.

### `tests/test_tia_reconciliation_outbox.py`

Existing tests cover terminal relay behavior, including append-before-ack retry, cancellation, event conflict, batch isolation, provider usage settlement/outbox atomicity and retry after Foundation append failure. They do not exercise the service-level injected sink call sites.

## 4. Bounded uncovered behaviors / proposed deterministic tests

The following are test-design candidates only. They are not represented as implemented, executed or accepted.

| ID | Proposed characterization | Why it matters |
|---|---|---|
| F07-SVC-01 | `inspect`: case listing succeeds, audit sink append fails; assert the caller receives no case list and capture the exact propagated failure | Establishes read-result behavior when post-read audit recording fails |
| F07-SVC-02 | Already covered: `decision_authorized` sink failure prevents transaction-port invocation | Preserve the existing pre-mutation fail-closed guarantee |
| F07-SVC-03 | Transaction port raises and the subsequent `transaction_failed_or_ambiguous` sink call also fails; characterize the currently observed exception and cause chain | Current source allows the sink exception to replace the intended `ReconciliationPartialFailure`; decide the required failure contract before changing code |
| F07-SVC-04 | Transaction port returns mismatched state and the subsequent `partial_or_mismatched_state` sink call fails; characterize the currently observed exception and cause chain | Same masking boundary for partial state |
| F07-SVC-05 | Assert exact metadata for each service-level event call (actor/reviewer role, exact scope, case/action/outcome, correlation and digest) | Prevents accidental event mapping drift without claiming the role ID is a trusted human principal |
| F07-COMP-01 | Composition-level test once a concrete adapter is named: prove the actual application composition injects it for inspect/resolve | A fake injected sink cannot prove production wiring |
| F07-COMP-02 | Adapter contract tests: durable append/ack result, exact retry identity, failure/restart recovery and trusted actor/scope binding | Required before claiming durable service-level delivery |

Do not add an implementation that merely reuses the terminal reconciliation outbox for inspect/decision events without an accepted event mapping and transaction/acknowledgement contract. Do not invent new EC-09 Foundation action values: D05 §1 lists a bounded allowlist, while §2 explicitly leaves these protocol calls outside it pending concrete producer/adapter evidence.

## 5. Required evidence before closing F-07

1. Identify and review the actual composition root(s) that instantiate `TIAReconciliationService`; record the inspected boundary.
2. Identify a concrete service-level audit adapter, or explicitly retain the current gap if none is present in the approved composition.
3. Obtain the required D02 contract decision for producer mapping, source event identity, append acknowledgement, retry/unknown semantics, actor binding, exact scope and durable recovery.
4. Keep the service-level events distinct from terminal reconciliation outbox events and from EC-10 Group Tool witness events.
5. Execute the focused deterministic tests against the accepted adapter and the actual application composition.
6. Establish operational recovery and independent durability evidence separately; reference SQLite and in-memory tests do not prove production failure-domain separation.
7. Keep AD-040 independent assurance and Owner acceptance as separate gates.

## 6. Scope and status

- Documentation/test-design only; no runtime, schema, API, permission, event mapping, provider, credential, deployment or production behavior changes.
- No concrete production service-level audit sink or durable delivery claim is made.
- No D02 cross-department contract acceptance, AD-040 assurance, W1 exit, W2 start, W7 acceptance or production readiness is claimed.
- W1 remains OPEN and BLOCKING W2.
