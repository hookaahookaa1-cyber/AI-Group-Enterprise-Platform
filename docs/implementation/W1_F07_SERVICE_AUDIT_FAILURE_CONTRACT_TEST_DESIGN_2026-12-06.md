# W1 F-07 / EC-09 — Service-Level Audit Failure Contract and Test Design

**Date:** 2026-12-06  
**Inspected main SHA:** `6c441e38be1973b89e694e312c095f90a93f6858`  
**Source file SHA:** `608bded9ccb50b0d9b3ea78f7d2d1f3483431232`  
**Test file SHA:** `a6515ccf087b4634a5eca11ef2df45dd45b41767`  
**Status:** Design proposal only — not an accepted D02 contract and not runtime authorization.

## 1. Purpose

Define a dependency-safe test plan for the injected `ReconciliationAuditSink` calls made directly by `TIAReconciliationService`. This path is distinct from the terminal SQLite reconciliation outbox and `ReconciliationOutboxRelay`.

This record does not add Foundation action values, map service-level Protocol calls to Foundation AuditEvent, or claim a production sink exists.

## 2. Current source facts

At the inspected main SHA:

1. `TIAReconciliationService` receives `ReconciliationAuditSink` through its constructor; the module defines the Protocol but does not construct a concrete sink.
2. `inspect` validates exact Group/Company/Business scope, performs fresh Foundation authorization, reads open cases, then calls the injected sink with `action="inspect"` and `outcome="completed"`. The case list is returned only after the audit call succeeds.
3. `resolve` performs exact-scope authorization, case/evidence checks and evidence verification, then writes `decision_authorized` before calling the transaction port.
4. If the transaction port raises, the service attempts `transaction_failed_or_ambiguous` audit and then raises `ReconciliationPartialFailure` chained from the transaction error. If that audit call also raises, the sink exception currently escapes instead.
5. If the transaction port returns a partial/mismatched state, the service attempts `partial_or_mismatched_state` audit and then raises `ReconciliationPartialFailure`. If the audit call raises, the sink exception currently escapes instead.
6. If the coordinated transition returns a consistent committed state but the final audit call fails, the service raises `ReconciliationPartialFailure` and instructs callers to inspect before retrying.
7. Existing tests use in-memory audit fakes. They do not prove production composition, durable delivery, independent failure domains, or a trusted role-to-principal resolver.

The D05 EC-09 decision explicitly excludes injected service-level reconciliation audit calls from approved Foundation event actions until a concrete producer/adapter and mapping are identified. Keep those call sites UNKNOWN / NOT_PROVABLE for Foundation delivery; do not infer coverage from the terminal outbox relay.

## 3. Proposed test cases

These are design cases, not tests implemented or executed by this document.

| ID | Scenario | Required assertions |
|---|---|---|
| RECON-AUD-01 | Inspect sink fails after `list_open` succeeds | The sink error is propagated; no case list is returned; no mutation or resolution call occurs; exact scope and authorization were applied before the read. |
| RECON-AUD-02 | Inspect sink succeeds | Returned cases match the exact scoped repository result; one metadata-only `inspect/completed` record is requested; no provider payload or evidence body is passed. |
| RECON-AUD-03 | Pre-decision `decision_authorized` append fails | Transaction port is not called; no resolution is claimed; original audit failure remains visible. |
| RECON-AUD-04 | Transaction port fails and failure-audit append succeeds | Caller receives `ReconciliationPartialFailure`; transaction exception remains the cause; no blind retry is suggested; the event is metadata-only. |
| RECON-AUD-05 | Transaction port fails and failure-audit append also fails | Caller still receives `ReconciliationPartialFailure` with the transaction failure preserved as primary cause; secondary audit failure is separately observable through an approved alert/diagnostic channel; do not replace the operational failure with the sink exception. |
| RECON-AUD-06 | Transaction port returns partial/mismatched state and outcome-audit append fails | Caller receives `ReconciliationPartialFailure` describing inconsistent ledger state; secondary audit failure is separately observable; no successful resolution is returned. |
| RECON-AUD-07 | Coordinated transition succeeds but final audit append fails | Caller receives an ambiguous/partial failure; transaction is invoked exactly once; no retry is initiated; caller is directed to inspect/reconcile before another action. |
| RECON-AUD-08 | Metadata boundary | Audit calls contain only actor/reviewer role references, exact scope, case/action/outcome, correlation ID and evidence digest; no raw provider result, credential, document body or unnecessary commercial payload. |
| RECON-AUD-09 | Scope and actor binding | Every service-level audit call retains the same exact Group/Company/Business scope and correlation ID as the authorized operation; actor-role identifiers are not represented as authenticated human principals absent a verified resolver. |

## 4. Contract decisions required before implementing failure-path assertions

The following are proposed safety requirements for D02 review, not accepted contracts:

- **Primary failure preservation:** a failure to append secondary failure telemetry must not replace the primary transaction/partial-state failure presented to the caller.
- **Separate observability:** if the audit sink is unavailable, a separately governed alert/diagnostic path must record that the audit append itself failed. Do not silently swallow the secondary failure.
- **No false success:** an inspect result must not be returned when the required inspect audit operation fails, unless D02 explicitly defines and approves a different fail-open policy.
- **No blind retry:** after a transaction may have committed, audit failure must not cause automatic replay. Resolve through exact case/ledger inspection and idempotency controls.
- **Unknown remains unknown:** absent a concrete producer/adapter, durable sink and exact mapping, these Protocol calls are not evidence of Foundation AuditEvent delivery.
- **Metadata minimization:** no raw provider payload, credentials, document contents or unnecessary commercial data in audit records.

D02 must define error types, alert-channel semantics, append acknowledgement and UNKNOWN handling before tests encode these requirements as normative behavior.

## 5. Implementation sequence after contract acceptance

1. Identify the approved D02 contract version and exact event/stream boundary for service-level reconciliation calls.
2. Identify the production composition root and concrete sink/adapter; prove exact-scope and trusted actor mapping.
3. Define append acknowledgement semantics, including COMMITTED / REJECTED / UNKNOWN and immutable event identity.
4. Implement the alert/diagnostic behavior for secondary audit failure without masking the primary operation failure.
5. Add the focused tests above, splitting source behavior tests from adapter/durability/recovery integration tests.
6. Run targeted reconciliation tests, then the relevant enterprise regression suite; preserve exact run IDs and commit SHAs.
7. Re-run the bounded composition census and record any remaining unsearched boundaries.

## 6. Explicit non-claims and blockers

- No runtime code, tests, schema, API, permission, event mapping, provider, credential, deployment or production behavior changed.
- No tests were added or executed by this record.
- No production `TIAReconciliationService` composition or concrete service-level audit sink is established by the inspected source.
- The terminal reconciliation outbox/relay is a separate partial evidence path; it does not prove inspect, decision-authorized, or service-level failure calls are durably delivered.
- This is not D02 acceptance, AD-040 assurance, W1 exit, W2 authorization, enterprise acceptance or production readiness.
- W1 remains OPEN and BLOCKING W2. AD-040 remains NOT ASSIGNED / NOT STARTED. Mandatory production gates remain unproven.

## 7. References

- `src/tia/agents/reconciliation.py` at inspected main SHA above.
- `tests/test_tia_reconciliation.py` at inspected main SHA above.
- `docs/implementation/W1_D05_EC09_PROVIDER_MODEL_USAGE_ACCOUNTING_DECISION.md` at inspected main SHA above, especially §2 and §5.
- PR #952 — F-07 service audit boundary follow-up.
- PR #954 — bounded F-07 composition census.

## 8. Characterization implementation and exact-head evidence — 2026-12-07

PR [#1013](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1013) added two test-only characterizations to `tests/test_tia_reconciliation.py`:

- `test_transaction_failure_audit_failure_is_characterized_without_policy_change`: the transaction port raises, then the `transaction_failed_or_ambiguous` audit append also raises. The test records the current propagated sink exception, its transaction-error context, and the single transaction invocation.
- `test_mismatched_state_audit_failure_is_characterized_without_policy_change`: the transaction port returns inconsistent coordinated state, then the `partial_or_mismatched_state` audit append raises. The test records the current propagated sink exception and confirms the transaction port was invoked once.

**Exact evidence:**
- PR #1013 merged as `3d82afebce35d660cc249f1d539851c899cdf935`.
- TIA Reconciliation Tests workflow run [47745017744](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47745017744): **76 tests passed**.
- Final Enterprise Batch Acceptance workflow run [47745017746](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47745017746): **983 passed, 0 failures, 0 errors, 0 skipped**.

**Interpretation and limits:** these tests characterize the currently observed exception ordering only. They do not approve primary-failure-preservation policy, define a secondary alert channel, add a Foundation event mapping, implement a concrete `ReconciliationAuditSink`, or establish durable/independent audit delivery. D02 contract acceptance, W1 exit and production gates remain open. The terminal reconciliation outbox/relay remains a separate path.
