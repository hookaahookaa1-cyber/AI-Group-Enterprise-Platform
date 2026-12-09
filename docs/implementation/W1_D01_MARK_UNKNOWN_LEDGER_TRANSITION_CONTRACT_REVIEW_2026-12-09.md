# W1 D01 — TIA mark_unknown Ledger Transition Contract Review

**Date:** 2026-12-09  
**Current-main baseline:** `ddad26a2e4c70fa0979884cde82a56d35e6023dc`  
**Status:** Source-confirmed defect and proposed contract — D01/D02 OPEN / NOT ACCEPTED  
**Scope:** Documentation and source review only. No runtime/test/schema/API/permission/provider/credential/key/telemetry/retention/export/replay/restore/deployment/production change.

## 1. Executive finding

The current TIA SQLite invocation ledger has an affected-row proof asymmetry:

- `complete(...)` updates only a `started` row and raises `ToolReconciliationRequired` unless exactly one row was affected.
- `mark_not_executed(...)` applies the same exact-one-row check.
- `mark_unknown(...)` updates only a `started` row but discards the cursor and returns `None` regardless of whether zero or one row was affected.

The TIA ToolBroker calls `mark_unknown` after an entered adapter raises, then proceeds to the optional structural reconciliation hook and terminal `outcome_unknown` audit append. Therefore a missing row or a row already in a conflicting state can be silently treated as a successful durable UNKNOWN transition.

This is a source-confirmed contract defect in the reference SQLite implementation. It is not evidence that a production invocation row has been lost or that a production runtime uses this adapter.

## 2. Exact source baseline

| Source | Blob SHA | Relevant behavior |
|---|---|---|
| `src/tia/agents/invocation_ledger.py` | `9dd63b6fea4a7dfffc170d4d7e19f718b13c2654` | `complete` and `mark_not_executed` check `cursor.rowcount == 1`; `mark_unknown` does not. |
| `src/tia/agents/tool_broker.py` | `0d20a6b58cc9facc01e9a8be3e4fd8a1f602d6d9` | After entered adapter exception, calls `mark_unknown`, then optional `record_reconciliation_case`, then terminal `outcome_unknown` audit. |
| `tests/test_tia_tool_broker.py` | `c1dcc697b5d3541fa9916da5e087b4cd7ff45278` | Existing test source reviewed; bounded search did not find a zero-row/conflicting-state fault test for `mark_unknown`. |
| `docs/implementation/W1_A9_D01_UNKNOWN_BUSINESS_AND_AUDIT_OUTCOME_REVIEW_2026-12-09.md` | Current main | Already identifies the rowcount asymmetry and the relevant failure matrix. |

## 3. Required state-transition contract (proposal)

The expected transition is exact invocation identity:
`(task_id, tool_ref, idempotency_key)`, from `started` to `outcome_unknown`.

Proposed behavior for the SQLite reference adapter:

1. Execute the conditional update `WHERE ... AND status='started'`.
2. If exactly one row is affected, return only after the transaction commits successfully.
3. If zero rows are affected, read back the same exact identity:
   - if exactly one row exists and its status is already `outcome_unknown`, treat as idempotently confirmed only if the implementation contract explicitly permits repeated confirmation;
   - if the row is missing, or its status is `completed`, `not_executed_before_provider`, or any other conflicting state, raise `ToolReconciliationRequired`.
4. Any database/commit/read-back exception is transition UNKNOWN, not proof of rejection or non-execution. Preserve the invocation claim and prohibit automatic replay.
5. Do not silently repair, overwrite a terminal state, delete the claim or re-enter the provider.

D02 must decide whether already-UNKNOWN read-back is an accepted idempotent confirmation or whether the method must require exactly one changed row on every call. It must also decide how to represent a commit-then-error ambiguity without claiming a durable success.

## 4. Caller and cross-record semantics

The ledger transition, reconciliation-case creation, Foundation audit append and remote provider effect are separate facts.

- A successful `mark_unknown` return must not be inferred from a void method unless the implementation enforces the transition contract above.
- A failed or ambiguous transition must not become a known-not-executed state and must not release the idempotency claim.
- The provider hook must not be called with a claim that the caller has not established as UNKNOWN, unless D02 explicitly defines a separate quarantined transition-unconfirmed state and its safety boundary.
- Hook failure and terminal audit failure must be captured as separate outcomes. A hook failure must not silently prevent the terminal UNKNOWN audit attempt unless D01 explicitly retains that ordering and accepts/tests the resulting audit gap.
- The caller-visible error precedence for transition failure, hook failure and audit failure must be deterministic and must not leak provider exception messages, arbitrary exception chains or traceback locals into unapproved sinks.
- Append-then-error remains UNKNOWN; no blind provider replay or release follows.

No claim is made that the current Foundation audit sink has stable event identity, typed COMMITTED/REJECTED/UNKNOWN acknowledgement or exact-event read-back. This ledger fix alone cannot close audit lost-ack semantics.

## 5. Minimum fault-test contract

Tests must use the exact same invocation identity and assert ledger, hook, audit and caller-visible outcomes separately.

| Case | Setup / injected fault | Required invariant |
|---|---|---|
| Normal transition | One matching `started` row | Exactly one row becomes `outcome_unknown`; hook/audit follow only the accepted transition policy. |
| Missing row | Delete or omit exact invocation row before transition | Raise/return explicit transition-unconfirmed; do not call provider again, release or claim successful UNKNOWN. |
| Conflicting completed row | Exact identity is already `completed` | Do not overwrite; surface conflict; no replay. |
| Conflicting not-executed row | Exact identity is `not_executed_before_provider` | Do not overwrite or infer UNKNOWN; surface conflict. |
| Already UNKNOWN | Exact identity already `outcome_unknown` | Match the D02-selected idempotency rule; never duplicate provider effect. |
| Commit then error | Connection commits update then raises/loses acknowledgement | Read-back may confirm only the exact same identity/state; otherwise remain unresolved/non-replayable. |
| Zero-row + hook failure | Transition cannot be proven; hook would fail if called | Verify selected policy: hook is not passed unproven success; terminal audit attempt/failure is separately captured as specified. |
| Hook + audit both fail | Both independently injected | Both outcomes retained; deterministic caller-visible precedence; invocation remains non-replayable. |
| Audit append then error | Audit destination commits then raises | No blind replay; audit status remains unconfirmed until exact-event resolution exists. |
| Restart after provider effect | Crash between provider effect and ledger/audit completion | Same-key invocation remains blocked; no claim of exactly-once remote effect. |

## 6. D01/D02 decisions required

Before runtime implementation, record explicit decisions for:
1. Whether already-`outcome_unknown` exact read-back is idempotent success or a conflict.
2. How missing/conflicting rows and commit-then-error are represented (transition-unconfirmed/quarantine vs a dedicated typed result).
3. Whether terminal UNKNOWN audit is attempted even if the reconciliation hook or ledger transition confirmation fails.
4. Deterministic caller-visible error precedence when ledger, hook and audit operations fail in combination.
5. Whether transition/hook/audit failures require durable operator notification through an existing approved channel; no parallel exception queue is assumed.
6. How the production composition proves the ledger, audit repository, transaction boundaries and restart durability.

## 7. Disposition

**Recommendation:** close the source-level asymmetry in a narrowly scoped runtime change only after D01/D02 approve the exact transition and cross-failure semantics. The smallest candidate code change is to capture and validate the update cursor in `mark_unknown`, with exact identity read-back only if D02 approves idempotent already-UNKNOWN confirmation. Do not expand into a new port, service, queue or composition layer without evidence that the narrow fix cannot satisfy the contract.

This packet does not authorize implementation. D01/D02 remain OPEN / NOT ACCEPTED; D04 and Architecture/Security review remain separate. W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 NOT ACCEPTED; production gates NOT PROVEN.
