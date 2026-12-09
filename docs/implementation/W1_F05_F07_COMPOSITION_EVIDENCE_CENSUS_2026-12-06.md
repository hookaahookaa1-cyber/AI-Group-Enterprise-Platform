# W1 F-05 / F-07 Composition and Evidence Census

**Prepared:** 2026-12-06  
**Repository baseline inspected:** `main` at `4767afb5a249912e473f3aef296c61c3eef05680`  
**Related review:** PR #950 — current-main Copilot findings verification  
**Status:** bounded source/test census; documentation only; no tests executed; no runtime or policy change.

## 1. Scope and method

This census follows the exact service constructors, call sites, test doubles and adjacent persistence/outbox paths for:

- F-05 / EC-07: `TaskOutputAuditSink`
- F-07 / EC-09: `ReconciliationAuditSink`

The repository tree and targeted code search were used to identify source files and references. This is a bounded census of the identified paths, not a claim that every dynamic import, deployment configuration or external composition mechanism has been exhaustively inspected.

## 2. F-05 / EC-07 — TaskOutputAuditSink

### 2.1 Source facts

**Implementation:** `src/group_operating_systems/tasks/outputs.py`

- `TaskOutputAuditSink` is a Protocol exposing `record_task_output_event(**event)`.
- `TaskOutputApplicationService` requires a non-null injected `audit_sink`; it does not construct or select a concrete implementation.
- The service requires the task, execution-contract and output repositories to share one SQLite connection.
- Submit, replay, review-queue read and review-decision audit calls occur inside the service's caller-supplied `transaction_context`.
- The service does not inspect or enforce that the injected audit sink uses that same SQLite connection, transaction manager, durable stream, or an independently recoverable store.
- Audit event arguments are metadata-oriented (principal/employee, task, scope, correlation, output version, action, digest and evidence count); the output payload and evidence content are not passed as audit arguments.

**Tests:** `tests/test_task_output_application_service.py`

- The test module defines an in-memory `Audit` fake that appends event dictionaries to a Python list.
- Its fixture injects that fake into `TaskOutputApplicationService`.
- The second reference found is `tests/test_d01_integrated_task_cycle.py`, which also injects a test audit object.
- The bounded search found no production construction of `TaskOutputApplicationService` and no concrete production `TaskOutputAuditSink` implementation.

### 2.2 Disposition

**CONFIRMED COMPOSITION / DURABILITY EVIDENCE GAP.** The service's call ordering and SQLite transaction boundary are visible, but the injected audit destination is opaque. A sink call made while the service's transaction context is open does not prove that the sink participates in that transaction.

Do not describe output audit as transactionally atomic or durably complete until a concrete sink, its stream, connection/transaction binding, append acknowledgement and recovery behavior are identified and tested.

### 2.3 Focused evidence and test requirements

| ID | Required inspection or test | Pass evidence |
|---|---|---|
| TASK-COMP-01 | Enumerate all non-test constructors/composition roots for `TaskOutputApplicationService` | Exact configured sink class and construction site identified, or explicit evidence that no production composition exists in the inspected deployment path |
| TASK-COMP-02 | Inspect concrete sink storage and transaction binding | Prove whether sink writes share the task/output SQLite transaction or use a separately documented durable outbox |
| TASK-COMP-03 | Inject sink append failure during submit, replay, review-queue read and review decision | Caller outcome and task/output state are deterministic; no unreported partial state |
| TASK-COMP-04 | Inject commit failure after sink invocation | Prove whether sink event rolls back with output state; if not, establish deterministic reconciliation and duplicate handling |
| TASK-COMP-05 | Simulate append committed but acknowledgement lost | Exact event identity/content can be confirmed; no blind duplicate append |
| TASK-COMP-06 | Restart/reopen the configured reference store and enumerate records | Evidence survives the claimed restart boundary; label SQLite reference evidence separately from production durability |
| TASK-COMP-07 | Replay same task/output identity and same idempotency key; then changed digest/evidence | Exact replay is idempotent; changed content conflicts; audit identities remain stable and non-colliding |

**Important boundary:** existing service-level tests are useful behavioral characterization. The in-memory fake does not establish a durable audit stream, cross-store atomicity, independent custody or production recovery.

## 3. F-07 / EC-09 — ReconciliationAuditSink

### 3.1 Two distinct audit paths

The source has two separate mechanisms that must not be conflated.

**A. Service-level reconciliation decisions — `src/tia/agents/reconciliation.py`**

- `ReconciliationAuditSink` is an injected Protocol with `record(...)`.
- `TIAReconciliationService` requires an injected sink and does not construct/select a concrete implementation.
- The service calls it for open-case inspection, the `decision_authorized` pre-transaction decision, and post-transaction outcomes including resolved, partial/mismatched or transaction-failure states.
- `TIAReconciliationService` receives its `cases`, `authorizer`, `evidence_verifier`, `transaction_port` and `audit_sink` as separate injected ports. There is no constructor-level proof that the audit sink is the same durable store as the case or transaction port.
- The inspected source requires exact Group/Company/Business scope, performs a fresh authorization call, rejects the original executor as reviewer, and requires the evidence submitter role to differ from the resolving actor role.
- The service uses the resolving `actor_role_id` as the reviewer role passed to the audit sink; the source does not itself resolve that role to a trusted employee/principal.

**Tests:** `tests/test_tia_reconciliation.py` and `tests/test_tia_sqlite_reconciliation.py`

- `tests/test_tia_reconciliation.py` defines an in-memory `Audit` fake and injects it into the service.
- `tests/test_tia_sqlite_reconciliation.py` defines/injects an `AuditSink` fake.
- Tests cover Foundation denial before inspection, executor/reviewer separation, evidence submitter separation, evidence mismatch, audit failure before transaction, partial state and final audit failure after the transaction port returns.
- Those fakes do not establish a concrete configured durable sink or production role-to-principal actor resolver.

**B. Terminal reconciliation/usage delivery — `src/tia/agents/reconciliation_outbox.py` and SQLite stores**

- The terminal reconciliation transaction/outbox path is separate from the service-level Protocol calls.
- `SQLiteTIAReconciliationStore` coordinates invocation, usage reservation and case state and writes a terminal audit outbox event as part of the coordinated transaction.
- `ReconciliationOutboxRelay` maps supported terminal source-outbox records to Foundation `AuditEvent` records, uses deterministic event IDs and append-or-confirm logic, and acknowledges the source row only after exact append/confirmation.
- Provider-usage accounting has its own source outbox and relay path. Model-usage accounting has a separate outbox and actor-resolving relay.
- These relays do not, by themselves, implement the injected `ReconciliationAuditSink` calls for inspect, `decision_authorized`, or all partial/failed service-level outcomes.

**Policy boundary:** `docs/implementation/W1_D05_EC09_PROVIDER_MODEL_USAGE_ACCOUNTING_DECISION.md` explicitly excludes the injected `ReconciliationAuditSink` calls (inspect, `approval_verified`, `decision_authorized`, `transaction_failed_or_ambiguous`, and partial/mismatched outcomes) from approved Foundation event actions unless a concrete producer/adapter is identified and its mapping is verified. Do not add these as Foundation event actions through this census.

### 3.2 Disposition

**CONFIRMED SERVICE-LEVEL COMPOSITION GAP; TERMINAL OUTBOX IS A DISTINCT PARTIAL EVIDENCE PATH.**

The terminal outbox tests provide meaningful reference evidence for deterministic delivery, append-or-confirm, and no source acknowledgement while confirmation is unavailable. They do not prove that service-level inspect/decision audit calls have a concrete durable sink. Nor do they prove that a role ID is a trusted human principal.

Preserve the current D05 exclusion. No new event class/action, actor mapping or permission is proposed here.

### 3.3 Focused evidence and test requirements

| ID | Required inspection or test | Pass evidence |
|---|---|---|
| RECON-COMP-01 | Enumerate non-test `TIAReconciliationService` composition roots | Concrete configured implementations for every injected port identified, or explicit absence recorded for the inspected runtime |
| RECON-COMP-02 | Trace service-level `ReconciliationAuditSink` calls independently of terminal outbox | Each call's durable destination, transaction boundary, append acknowledgement and failure behavior established |
| RECON-COMP-03 | Inject sink failure during inspect | Inspection result does not silently claim audited completion; failure semantics and alert path follow accepted D02/D01 contract |
| RECON-COMP-04 | Inject failure at `decision_authorized` append | Transaction port is not invoked; caller receives contract-defined failure; no fabricated terminal event |
| RECON-COMP-05 | Inject transaction commit followed by service-level final audit failure | Preserve committed state and UNKNOWN/partial status; no blind retry; terminal outbox evidence remains independently queryable |
| RECON-COMP-06 | Verify terminal outbox and service-level audit events are not double-counted or conflated | Distinct source IDs, event classes, action mappings and correlation references |
| RECON-COMP-07 | Trace actor_role_id through the configured authorizer and audit destination | Trusted role-to-employee/principal/worker binding and exact scope are demonstrated; role metadata is never treated as human identity by assumption |
| RECON-COMP-08 | Test source outbox append/ack lost-response and conflicting duplicate behavior | Existing append-or-confirm behavior is exercised against the exact configured Foundation adapter; pending state is retained when exact confirmation is impossible |

**Important boundary:** the terminal outbox implementation and tests are stronger than a bare Protocol, but only for the terminal actions actually mapped by the outbox. Do not infer that all service-level audit calls are covered by the same mechanism.

## 4. Dependency-safe next steps

1. Keep F-05 and F-07 classified as composition/durability evidence gaps, not proof that no audit code exists.
2. Obtain the concrete composition roots and adapters, or record that the current runtime has no such composition.
3. Reconcile any proposed event mapping and acknowledgement semantics with accepted D02/D01/D04 and the existing D05 decisions. This document approves no new event class, action, permission or actor resolver.
4. Implement focused characterization tests only after the concrete adapter contracts and accepted test boundaries are clear.
5. Run tests on the exact candidate commit and preserve commands, test IDs, outputs and SHA. The current census did not run tests.
6. Do not treat in-memory fakes or SQLite reference adapters as proof of independent production durability.

## 5. Non-acceptance and phase status

This census is not D02 acceptance, AD-040 assurance, W1 exit acceptance, W2 authorization, W7 acceptance, production readiness or launch approval.

W1/#521 remains OPEN / BLOCKING W2. AD-040 remains NOT ASSIGNED / NOT STARTED. W7 remains NOT ACCEPTED. Day-One launch remains NOT AUTHORIZED / NOT STARTED. Mandatory production gates remain NOT PROVEN.
