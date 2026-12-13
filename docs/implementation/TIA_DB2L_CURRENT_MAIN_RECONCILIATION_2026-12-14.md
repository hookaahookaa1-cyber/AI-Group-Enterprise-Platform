# TIA DB2-L current-main reconciliation — 14 December 2026

**Parent:** Issue #1358 (TIA DB2-L); parent persistence rollout #1329  
**Baseline:** `main` at `68c55cf0ebfa9da3bad5409a67c047a546b8958e`  
**Purpose:** Correct the 11–12 December direct-SQLite inventory against the current merged source before selecting another implementation slice.  
**Disposition:** Documentation/source reconciliation only. No production cutover, Supabase schema application, runtime activation, or W1 waiver.

## 1. Executive result

The earlier #1358 census and the 11 December Foundation/TIA participant contract contain stale statements about the risk-review and Foundation workforce PostgreSQL adapters.

Current-main source confirms:

- The risk-review PostgreSQL adapter is already implemented in `src/tia/analysis/postgres_repository.py` as `PostgreSQLRiskReviewRepository`, alongside commercial-analysis persistence. It was delivered in merged PR #1351.
- The provider-neutral `FoundationWorkforcePort` and its SQLite/reference adapter remain in `src/tia/agents/foundation_workforce_port.py`.
- Its PostgreSQL implementation already exists in `src/tia/agents/postgres_foundation_workforce_port.py`, delivered in merged PR #1393. It reads employee identity and exact Group/Company/Business assignments, fails closed for missing/ambiguous identity and duplicate active assignment, and joins caller-owned transactions without committing them.
- The remaining concrete SQLite-only discovery destination is `src/tia/discovery/tool_adapter.py` (`SQLiteDiscoveryCandidateToolAdapter`). It requires the task store, invocation ledger, TradeRequest repository and Discovery repository to share the exact SQLite connection; it validates task/attempt/fencing/invocation/scope before writing a candidate.
- `src/tia/agents/runtime.py` remains an explicitly SQLite-bound reference composition helper, not a production composition root.

The earlier inventory's direct-import count of 21 SQLite-importing TIA Python modules is not changed by this reconciliation. It remains a direct-import census, not a complete indirect connection-consumer census.

## 2. Corrected source-to-adapter matrix

| Surface | Current-main source | PostgreSQL status | Correct disposition |
|---|---|---|---|
| Commercial analysis | `src/tia/analysis/repository.py` | `PostgreSQLCommercialAnalysisRepository` in `src/tia/analysis/postgres_repository.py` | Adapter exists; caller owns transaction |
| Manual risk reviews | `src/tia/analysis/risk_repository.py` | `PostgreSQLRiskReviewRepository` in `src/tia/analysis/postgres_repository.py` | Adapter exists; reviewer-entered disposition only |
| Foundation workforce facts | `src/tia/agents/foundation_workforce_port.py` | `PostgreSQLFoundationWorkforcePort` in `src/tia/agents/postgres_foundation_workforce_port.py` | Read-only adapter exists; exact-scope semantics and caller-transaction participation are tested |
| Discovery candidate destination | `src/tia/discovery/tool_adapter.py` | No PostgreSQL destination adapter found in current source search | Remaining bounded adapter gap |
| Agent runtime composition | `src/tia/agents/runtime.py` | No PostgreSQL production composition root found | Reference-only; do not convert into a production runtime before the full Foundation transaction contract is accepted |

## 3. Evidence already merged

- **PR #1351** — PostgreSQL commercial-analysis and manual risk repositories. The PR body records shared SQLite/PostgreSQL conformance for exact round-trips, duplicate handling, Business isolation, bounded history and caller-owned rollback.
- **PR #1393** — PostgreSQL Foundation workforce port. The PR body records exact-scope assignment checks, principal identity handling, caller rollback and same-connection workforce/capability/audit enlistment tests.
- **PR #1382** — original direct-SQLite census. Its statements about the absence of a risk PostgreSQL adapter and a PostgreSQL workforce port are superseded by #1351 and #1393 respectively.

These merged adapters improve provider parity; they do not prove an accepted, end-to-end PostgreSQL Agent runtime or authorize cutover.

## 4. Remaining discovery-adapter contract

The discovery destination is not a simple repository swap. The SQLite adapter currently performs one fenced transaction that binds:

1. Current task, worker, attempt and monotonic fencing generation.
2. Exact Group/Company/Business scope and immutable task policy.
3. Tool invocation ledger claim, idempotency key, payload digest and `started` state.
4. TradeRequest existence, exact scope and `IN_DISCOVERY` lifecycle.
5. Candidate insert and natural-key duplicate suppression.

A PostgreSQL implementation must preserve the same single-connection transaction boundary across PostgreSQL task store, PostgreSQL tool invocation ledger, PostgreSQL TradeRequest repository and PostgreSQL Discovery repository. It must not claim atomicity if any participant uses another physical connection or owns an independent commit.

Before implementation, verify the concrete PostgreSQL APIs, schema/migration ownership, row-lock/fencing behavior, candidate uniqueness constraint, and the exact Unit-of-Work enlistment contract. Required failure cases include stale worker/attempt, stale fencing generation, missing or conflicting invocation claim, payload digest mismatch, wrong scope, wrong request lifecycle, duplicate candidate, rollback after candidate insert, and ambiguous commit acknowledgement. An ambiguous commit must be reconciled by immutable invocation/candidate identity; it must never trigger blind replay.

## 5. Corrected next sequence

1. Use this reconciliation as the current-main baseline for #1358.
2. Perform a source-to-test review of the existing PostgreSQL task, invocation, request and discovery repositories and their migrations.
3. Define the PostgreSQL discovery destination adapter against those existing contracts; do not add a second effect journal or duplicate candidate master.
4. Implement the adapter and focused PostgreSQL 17 tests only after exact-connection and idempotency semantics are established.
5. Run the exact-head TIA Agent Runtime, PostgreSQL conformance, Final Enterprise Batch and Project Activity Ledger checks.
6. Keep the SQLite adapter as the reference implementation.
7. Keep `src/tia/agents/runtime.py` explicitly reference-only until Foundation identity/session/permission/audit, workforce, capability, approval and transaction participants are accepted together under #521/W1.

## 6. Unchanged gates and non-claims

- W0 remains ACTIVE / NOT CLOSED.
- W1 / Issue #521 remains OPEN / BLOCKING W2.
- TIA production integration / Issue #455 remains open and gated.
- No Supabase schema, migration, data, credential, setting or deployment is changed by this record.
- No production database cutover, worker activation, live provider, paid usage, external data transfer, supplier outreach or production deployment is authorized.
- A PostgreSQL adapter existing in source is not proof that the full application composition is PostgreSQL-ready.
- This reconciliation does not close Issue #1358; the indirect consumer/connection census, transaction ownership review and discovery adapter remain outstanding.

## 7. Provider decision checkpoint

PR #1481 merged on 14 December 2026 as `68c55cf0ebfa9da3bad5409a67c047a546b8958e`. Supabase PostgreSQL is now the selected first managed persistence provider for the TIA MVP, through the existing provider-neutral psycopg/PostgreSQL contracts. This selection does not authorize schema application or production cutover. The separate W1 test project remains reserved for W1.
