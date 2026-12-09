# W1 A9 / D01 — UNKNOWN business and audit outcome ordering review

**Date:** 2026-12-09  
**Evidence baseline:** `main` at `312610a670fd3d4768f492e5d21273b1c81b4aed`  
**Scope:** Source/test characterization and operational contract proposal only. No runtime authorization.

## 1. Purpose and governing rule

This review isolates the operational meaning of an adapter-entered ToolBroker failure and the ordering between the invocation ledger, optional provider reconciliation hook and Foundation audit sink.

**Governing rule:** business outcome and audit-delivery outcome are independent facts. Failure to record an audit event must not turn a completed or possibly completed business operation into a claim of non-execution; failure to create a reconciliation case must not erase the UNKNOWN business state; and an UNKNOWN state must not authorize blind replay.

The review preserves the Owner-selected narrow Option A direction: retain the existing provider-specific hook and replace raw exception-object handoff with a closed source-specific descriptor only after D02/D04/D01 and Architecture/Security accept the complete boundary. No new service, queue, port or composition layer is proposed here.

## 2. Current source ordering

### 2.1 Before adapter entry

1. ToolBroker validates the task, lease, tool contract, capability, approval, payload and idempotency key.
2. It claims the invocation ledger row as `started`.
3. It appends the `started` audit event.
4. Only after the audit call returns does it enter the adapter.

The Foundation TIA audit sink creates a fresh random `tia-audit:<uuid>` event ID per call, calls `append_audit`, receives no typed acknowledgement and performs no exact-event read-back. The repository method returns `None`.

The start-audit failure regression covers both append-then-error and failure-before-append. In both cases the invocation claim remains `started`, the adapter is not called, and same-key replay is blocked. This is a safe non-replayable response, but the sink contract cannot distinguish REJECTED from UNKNOWN and cannot prove whether the start event committed.

### 2.2 After adapter entry

For exceptions other than the trusted pre-provider signals, the current sequence is:

1. Call `invocation_ledger.mark_unknown(...)`.
2. Structurally discover `record_reconciliation_case` on the adapter.
3. If present, call the hook with the original exception object as `error`.
4. Append the terminal `outcome_unknown` audit event.
5. Re-raise the original invocation exception if hook and audit both return successfully.

The invocation claim is not released. Existing ledger claim behavior blocks a second same-identity attempt unless a completed read-only result is available for the explicitly permitted cached replay path.

**Transition asymmetry:** SQLite `mark_unknown` updates only a row whose status is `started`, but it does not inspect `cursor.rowcount`. By contrast, `complete` and `mark_not_executed` require exactly one affected row. ToolBroker currently proceeds to hook/audit even if `mark_unknown` was a no-op. D02 must define the exact transition proof and failure outcome; D01 must not treat a void return as proof that the durable UNKNOWN transition occurred.

### 2.3 Hook and audit failure behavior

| Failure point | Current caller-visible result | Business / ledger fact | Audit fact |
|---|---|---|---|
| `mark_unknown` raises | The transition exception escapes the current branch; no hook or terminal UNKNOWN append is attempted. | The row may remain `started` or the transition may be ambiguous; no successful transition proof is returned. | Terminal UNKNOWN audit is not attempted. |
| `mark_unknown` silently affects zero rows | Processing continues. | Durable UNKNOWN state is not proven by the method result. | Hook and audit may proceed despite the transition gap. |
| Hook raises | Normalized `ToolBrokerError` chained from hook exception. | Invocation remains non-replayable; case creation may have failed or be ambiguous. | Terminal UNKNOWN audit append is not attempted. |
| Hook succeeds; audit raises before commit | Normalized `ToolBrokerError` chained from audit exception. | Invocation remains UNKNOWN; case may exist. | Audit append is unconfirmed; source sink cannot classify definite rejection versus lost acknowledgement. |
| Hook succeeds; audit appends then raises | Same normalized audit error. | Invocation remains UNKNOWN; no blind replay. | Event may already exist, but no stable event ID/read-back resolves it. |
| Hook and audit both succeed | Original invocation exception is re-raised. | Invocation is UNKNOWN; a provider-specific case may have been created. | Sink returned, but its `None` result is not a durable typed receipt. |
| Hook and audit both fail | Hook failure wins because audit is never attempted. | Invocation remains non-replayable; case outcome is failed/ambiguous. | No terminal UNKNOWN append attempt is made. |

The descriptor proposed for Option A constrains only the hook argument. It does not change the ordering above, prove the ledger transition, provide audit acknowledgement, or sanitize the original exception re-raised to the caller.

### 2.4 Successful adapter result followed by audit failure

On a valid adapter result, ToolBroker calls `invocation_ledger.complete` before appending `completed` audit. If the terminal audit append fails, it raises a reconciliation-required `ToolBrokerError`, but it does not undo the completed ledger result or repeat the adapter effect.

The existing `test_final_audit_failure_after_tool_execution_requires_reconciliation` simulates a fake sink that appends `completed` and then raises. It establishes that the adapter was run once and the caller is told reconciliation is required. It does not establish Foundation exact-event identity/read-back, production durability or complete restart recovery.

### 2.5 Known pre-provider signals

- `ToolAdapterNotStarted` is a trusted gateway signal that the provider operation was not entered. ToolBroker attempts `mark_not_executed`, then terminal audit. If either bookkeeping step fails, it preserves the original denial and emits only fixed diagnostic fields; the claim remains non-replayable where state finalization failed.
- `ProviderInvocationNotStarted` similarly transitions to `not_executed_before_provider` and appends the terminal audit. Audit failure is surfaced separately.
- These paths must not be collapsed into the generic post-entry UNKNOWN branch. The source-specific proof of non-entry is materially different from an exception after adapter entry.

## 3. D01 operational state model

Do not use one terminal status to summarize all layers. Track these as independent dimensions in the operational contract:

| Dimension | Required states / interpretation |
|---|---|
| Business effect | `NOT_ENTERED`, `COMPLETED`, `OUTCOME_UNKNOWN`; only source-proven pre-entry denial may assert NOT_ENTERED. |
| Invocation ledger | `STARTED`, `COMPLETED`, `NOT_EXECUTED`, `OUTCOME_UNKNOWN`, or `TRANSITION_UNCONFIRMED`. A successful method return is insufficient unless the adapter contract proves exactly one expected state transition. |
| Reconciliation case | `NOT_REQUIRED`, `CREATED`, `CREATION_FAILED`, `CREATION_UNKNOWN`; case failure never changes the business UNKNOWN state. |
| Audit delivery | `NOT_ATTEMPTED`, `COMMITTED_CONFIRMED`, `REJECTED_CONFIRMED`, `UNKNOWN`. An exception from a `None`-returning append API is not proof of rejection. |
| Operator resolution | `OPEN`, `EVIDENCE_PENDING`, `RESOLVED`, `QUARANTINED`; resolution is authorized only through the existing exact-scope, evidence and approval path. |

This is a proposed operational vocabulary for D01/D02 review, not an accepted schema or new persisted state model.

## 4. D01 recommendations for the bounded A9 path

1. **Preserve UNKNOWN first.** Once adapter entry has occurred and the effect cannot be disproven, retain the invocation claim and classify the business outcome UNKNOWN. Do not release the reservation or retry automatically.
2. **Prove the ledger transition.** D02 must require exactly one `started → outcome_unknown` transition, or an exact read-back proving the same row is already UNKNOWN for the same invocation identity. Missing, conflicting or ambiguous state must remain non-replayable and be surfaced as transition-unconfirmed.
3. **Separate reconciliation from audit.** A hook failure must not be reported as a business failure or a definite provider non-execution. Record the case-creation result independently.
4. **Resolve the current hook-before-audit gap.** Recommended review direction: capture the hook result/failure, then still attempt the terminal UNKNOWN audit append, without allowing one failure to overwrite the other. D02/D01 must specify deterministic caller-visible precedence and how both failures are represented. If the Owner-selected narrow increment retains the current sequential order instead, document that as an accepted limitation and require an explicit test proving audit is intentionally not attempted after hook failure.
5. **Treat append exceptions as UNKNOWN unless proven otherwise.** A sink exception may occur before append, after append, or after commit with a lost acknowledgement. Do not infer absence. Stable event identity plus exact immutable read-back (or a separately accepted typed acknowledgement contract) is required to resolve the same event.
6. **Keep audit and business facts independent.** A completed business result with failed terminal audit remains business COMPLETED / audit UNKNOWN. An unknown business result with failed case creation and failed audit remains business UNKNOWN / case CREATION_FAILED-or-UNKNOWN / audit UNKNOWN.
7. **Keep caller errors bounded.** D02 must decide whether the original invocation exception may reach callers after the hook and audit attempts. The descriptor does not sanitize it. Hook/audit exceptions must not be chained or logged in a way that reintroduces provider messages, traceback locals or arbitrary metadata into unapproved sinks.
8. **Operator review is not replay authority.** Manual inspection and same-identity evidence lookup may resolve status; neither grants permission to re-invoke the provider. Only the existing governed reconciliation/approval path may settle or release a reservation.

## 5. Required fault and recovery tests

1. `mark_unknown` affects exactly one row; zero-row, conflicting-state and database-error cases are separately tested.
2. Commit-then-error / lost acknowledgement during `mark_unknown`; restart/read-back confirms the exact invocation identity or leaves it UNKNOWN / NOT_PROVABLE.
3. Hook success, hook rejection, hook append-then-error and hook cancellation; case status remains independent from business status.
4. Hook failure plus audit success; audit failure plus hook success; both fail; verify the chosen ordering and deterministic caller-visible precedence.
5. Audit append before-commit rejection versus append-then-error after commit; same event ID and immutable event content are reused for exact confirmation; conflicting same-ID content is quarantined.
6. Crash after remote/provider effect but before ledger completion; no automatic replay and no false NOT_EXECUTED classification.
7. Ledger completion followed by terminal audit failure; business result remains completed and no second provider call occurs.
8. Repeated same-key calls after UNKNOWN, hook failure, audit failure and process restart; all block provider re-entry.
9. Assert no raw exception message/args/context/cause/traceback or provider payload appears in descriptor, audit, logs, tracing, metrics or recovery/export artifacts.
10. Assert distinct caller-visible behavior for trusted pre-provider denial, provider invocation failure, hook failure, audit failure and both-fail cases.

## 6. Evidence limitations and production boundary

- The current `FoundationRegistryToolAuditSink` generates a fresh random event ID for each call and receives no typed acknowledgement. Its in-memory/SQLite repository dependencies are reference adapters, not production audit anchors.
- The bounded source review did not identify a complete production composition root selecting the ToolBroker, invocation ledger, Foundation repository, audit durability, retention and recovery dependencies. `build_tia_agent_runtime` receives those dependencies from its caller; it does not select a production sink/database or start a worker.
- Existing fake-sink tests characterize selected append-then-error and failure-before-append cases. They do not prove Foundation append durability, exact-event read-back, production worker restart recovery, destination-side provider status or independent witness durability.
- The source-level `mark_unknown` rowcount asymmetry is a concrete gap, not proof that a production invocation row has been lost.
- No production provider, credential, external transmission, paid usage, runtime composition or deployment is approved by this review.

## 7. Decisions required before runtime implementation

- **D02:** exact ledger transition/read-back semantics; hook descriptor type and ownership; hook/audit sequencing; both-fail precedence; stable audit event identity/acknowledgement contract; caller-visible exception contract.
- **D01:** operational queue/state ownership, quarantine criteria, escalation/SLA, authorized inspection and resolution runbook, and explicit no-replay policy.
- **D04:** audit reason field classification/minimization/retention/export policy, including the distinct provider-usage outbox identifiers traced in the D04 lifecycle census.
- **Architecture/Security:** hostile adapter reachability, actual composition root, identity/scope, log/trace/crash/CI/export sinks, failure-domain independence and production evidence.
- **Owner-reserved gates:** no production settings, provider activation, credentials, permissions, external transmissions or deployment without explicit separate approval.

## 8. Status

Documentation/source characterization only. No application source/tests/schema/API/permissions/provider configuration/credentials/keys/telemetry/retention/export/deployment/production settings changed. No application tests were run by this increment.

This review proposes an operational contract for technical review; it does not accept D01 or D02 and does not authorize runtime changes. D01, D02, D04 and Architecture/Security remain open. A9 remains OPEN / NOT PROVEN; W1/#521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED; W2–W7 remain NOT ACCEPTED; AD-040 remains NOT ASSIGNED / NOT STARTED.
