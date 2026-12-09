# W1 D01/D02 — TIA reconciliation-hook and UNKNOWN-audit independent failure review

**Date:** 2026-12-09  
**Baseline:** `main` at `79d0d59258cafcb5e148739f1cd6834bb107a7fb` (PR #1217)  
**Scope:** Documentation/source review and proposed acceptance matrix only.

## 1. Purpose

This note isolates the post-provider-entry failure sequence that remains unresolved after the `mark_unknown` transition contract review. It does not accept a D01/D02 design choice and does not authorize runtime implementation.

The business outcome, reconciliation-case creation outcome, and terminal audit-delivery outcome are independent facts. A failure in one must not be represented as proof of a different outcome in another.

## 2. Current-main source observations

### 2.1 Ledger transition

At the baseline, `SQLiteTIAToolInvocationLedger.mark_unknown` updates only the row matching the exact `task_id`, `tool_ref`, and `idempotency_key` while its status is `started`. It discards the returned cursor and does not inspect `rowcount`.

By contrast, `complete` and `mark_not_executed` require exactly one affected row. A missing row, conflicting state, or already-UNKNOWN row can therefore produce a no-op return from `mark_unknown`; the caller cannot distinguish that from a successful transition based on the current method contract.

PR #1217 records the proposed transition-proof boundary: exactly one `started → outcome_unknown` transition, or an exact read-back proving the same invocation identity is already UNKNOWN if D02 explicitly accepts idempotent read-back. The read-back option remains unaccepted.

### 2.2 ToolBroker post-entry ordering

The current `ToolBroker.invoke` path is:

1. An adapter has been entered and raises an exception.
2. ToolBroker calls `invocation_ledger.mark_unknown(...)`.
3. ToolBroker structurally discovers an optional `record_reconciliation_case` hook with `getattr`.
4. If callable, the hook is invoked with the original exception object as `error`.
5. Only after the hook returns successfully (or no hook exists) does ToolBroker append the terminal `outcome_unknown` audit event.
6. If all bookkeeping returns successfully, the original invocation exception is re-raised.

The current hook-failure branch raises a normalized `ToolBrokerError` chained from the reconciliation exception immediately. Consequently, the terminal UNKNOWN audit append is not attempted after hook failure.

If the hook succeeds but the audit append fails, a separate `ToolBrokerError` is raised chained from the audit exception. If both hook and audit would fail, the current short-circuit means only the hook failure is observed by this path; the audit failure is not exercised because no audit attempt occurs.

### 2.3 Boundaries not established

- The structural hook is not constrained by a typed interface in the generic ToolBroker contract; the adapter map accepts injected adapters.
- The closed failure descriptor proposed for Option A is not implemented at this baseline. The current hook receives the raw exception object.
- A descriptor would constrain only the hook argument. It would not by itself sanitize exception chaining, logs, tracing, crash reports, CI artifacts, or other sinks.
- The current audit sink contract does not provide a typed durable acknowledgement or exact-event read-back to this ToolBroker path. An append exception must not be interpreted as proof that no event was committed.
- The current source review does not prove production composition, production database durability, or independent failure domains.

## 3. Independent outcome model

The following dimensions must remain distinct:

| Dimension | Values required by this review | Meaning |
|---|---|---|
| Business invocation | `COMPLETED`, `NOT_EXECUTED`, `UNKNOWN` | Whether the provider-side business effect is known |
| Reconciliation case | `CREATED`, `NOT_REQUIRED`, `FAILED`, `UNKNOWN` | Whether the source-specific case was created and acknowledged |
| Terminal audit | `ACKNOWLEDGED`, `FAILED`, `UNKNOWN`, `NOT_ATTEMPTED` | Whether the terminal UNKNOWN audit event was confirmed |

A hook exception does not change the business result from UNKNOWN to NOT_EXECUTED. An audit exception does not establish that the event is absent. A successful hook does not establish successful audit delivery. No combination authorizes blind provider replay.

## 4. Sequencing options for D01/D02 decision

### Option 1 — Retain current short-circuit ordering

- Keep hook-before-audit.
- If the hook fails, do not attempt terminal UNKNOWN audit.
- Preserve the current distinction between hook failure and audit failure.
- Explicitly record the limitation as accepted and test that audit is intentionally not attempted after hook failure.

**Trade-off:** smallest behavioral change, but a reconciliation failure suppresses an independent terminal audit attempt.

### Option 2 — Attempt both independently after transition proof

- First prove the exact invocation row is UNKNOWN and non-replayable.
- Attempt the source-specific reconciliation hook and capture its bounded result/failure.
- Regardless of hook result, attempt the terminal UNKNOWN audit append.
- Preserve both outcomes independently; neither overwrites the other.
- If the audit append throws, retain audit delivery as UNKNOWN unless same-event evidence proves otherwise.
- Use a deterministic caller-visible error contract when either or both bookkeeping operations fail.

**Trade-off:** better independent evidence attempts and clearer failure accounting, but requires an explicit rule for safe failure capture, caller-visible precedence, and exception-chain suppression.

**Recommended for technical review, not accepted:** Option 2. It better preserves the independence of business, reconciliation, and audit outcomes. It does not justify adding a new service, queue, sink, durable store, or operational channel; those would require separate evidence and approval.

## 5. Caller-visible precedence — decisions still required

D01/D02 must decide and test all of the following without leaking raw provider or adapter data:

1. If the business invocation raises and both reconciliation and audit succeed, whether to re-raise the original invocation exception or return/raise a normalized public error.
2. If reconciliation fails but audit succeeds, the stable public error category and safe diagnostic fields.
3. If reconciliation succeeds but audit fails or is unacknowledged, the stable public error category and safe diagnostic fields.
4. If both reconciliation and audit fail, how both failures remain observable without one replacing the other.
5. Whether raw causes/context/tracebacks may be chained to callers or must be suppressed at the boundary.
6. Which bounded failure codes and correlation identifiers may be recorded, and which sink is authorized to receive them.

A provider-failure descriptor is not a substitute for this exception-surface decision. Do not include exception messages, `args`, arbitrary metadata, traceback locals, or provider payloads in a generic failure record.

## 6. Minimum fault-injection acceptance matrix

| Case | Ledger proof | Hook | UNKNOWN audit | Required invariant |
|---|---|---|---|---|
| A | Exactly one transition | success | success | Business remains UNKNOWN; both bookkeeping outcomes confirmed; no replay |
| B | Exactly one transition | failure | success if Option 2 | Business remains UNKNOWN; case failure and audit success remain separate |
| C | Exactly one transition | success | append rejects before commit | Business remains UNKNOWN; audit is not assumed absent without proof |
| D | Exactly one transition | success | commits then acknowledgement is lost | Business remains UNKNOWN; same event is not duplicated or declared absent |
| E | Exactly one transition | failure | append rejects | Both failures remain independently represented; no automatic replay |
| F | Exactly one transition | failure | commits then acknowledgement is lost | Hook failure and audit UNKNOWN remain distinct; no duplicate event or replay |
| G | Missing/conflicting row | not invoked until transition policy resolves | not falsely reported as confirmed | Transition-unconfirmed; no release/replay; no false claim that UNKNOWN was persisted |
| H | Exact same row already UNKNOWN | idempotent read-back only if accepted | policy-defined | No second provider invocation; read-back bound to all invocation identity fields |
| I | Transition commits then method raises | do not infer failure means no commit | policy-defined | Exact read-back or unresolved state; no replay |
| J | Process restart after provider effect | recovery path | recovery path | Persisted UNKNOWN remains non-replayable and independently reconcilable |

The matrix is a test specification. No application tests were run by this documentation increment.

## 7. Required D02 / D01 / D04 / Architecture-Security gates

- **D02:** accept the exact transition/read-back semantics, descriptor shape and exact-type policy, hook ownership/reachability, independent sequencing, caller-visible precedence, and audit acknowledgement/read-back requirements.
- **D01:** define operational ownership, quarantine, escalation, authorized inspection/resolution, and no-replay handling for each independent outcome.
- **D04:** define classification, minimization, retention and export rules for failure codes, identifiers and receipts.
- **Architecture/Security:** establish actual adapter composition and hostile-adapter reachability; review all exception sinks and failure domains; verify identity and exact Business scope.

## 8. Scope and status

This increment is documentation/source review only. It changes no runtime, tests, schema, API, permissions, provider activation, credentials, keys, telemetry, retention, export, replay, restore, deployment, or production settings.

D01/D02 remain **OPEN / NOT ACCEPTED**. D04 and Architecture/Security remain separate gates. W1 / Issue #521 remains **OPEN / BLOCKING W2**. W0 remains active and not closed. W2–W7 remain not accepted. TIA production integration and launch remain unauthorized.

## 9. Source references

- `src/tia/agents/invocation_ledger.py` — SQLite `mark_unknown`, `complete`, and `mark_not_executed`.
- `src/tia/agents/tool_broker.py` — post-entry transition, structural reconciliation hook, and terminal UNKNOWN audit ordering.
- `docs/implementation/W1_D01_MARK_UNKNOWN_LEDGER_TRANSITION_CONTRACT_REVIEW_2026-12-09.md` — PR #1217 transition-proof review.
- `docs/implementation/W1_A9_D01_UNKNOWN_BUSINESS_AND_AUDIT_OUTCOME_REVIEW_2026-12-09.md` — business/audit separation and open decisions.
- `docs/implementation/W1_A9_D02_RECONCILIATION_HOOK_DECISION_OPTIONS_PACKET_2026-12-09.md` — Owner-selected Option A boundaries and D02 conditions.
