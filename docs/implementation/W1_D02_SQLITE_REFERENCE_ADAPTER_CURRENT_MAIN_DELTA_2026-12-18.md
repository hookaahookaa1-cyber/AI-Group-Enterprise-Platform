# W1 D02 — SQLite Reference Adapter Current-Main Delta (2026-12-18)

**Evidence baseline:** `main` at `36c72f04ecc13e15b2d22696cc8cd2566838da3b`  
**Prior review:** PR #1288 (merged documentation review; baseline `f49f4c581ab0d61217e2097b3681d432910e0679`)  
**Related:** PR #1257 generic D02 semantics; PRs #1710, #1711, #1713; Issue #521  
**Status:** INTERNAL SOURCE/TEST REVIEW — FOUR PRIOR GAPS CORRECTED IN CURRENT MAIN; TWO PORTABILITY/OWNERSHIP CONSTRAINTS REMAIN  
**Purpose:** reconcile each finding in PR #1288 against the exact current-main adapter, contract and focused tests, so the old review is not carried forward as if its four corrected findings were still present.

## 1. Exact current-main evidence

| Path | Current-main blob SHA | Role |
|---|---|---|
| `src/group_foundation/audit_contract.py` | `6b1195d396815df298643b27f462ea7cba3cebf7` | append dispositions include distinct CONFLICT; transaction-bound unresolved receipt contract |
| `src/group_foundation/audit_adapters.py` | `0fd150aed2f1e8934f20bdbdddf039ce02035311` | in-memory and SQLite reference adapters |
| `tests/test_foundation_audit_adapters.py` | `4b0acb036c4748f8bb469f3d812e4e5ea2df5945` | focused adapter, failure, restart and UoW tests |

The current main branch is still the restored baseline `36c72f04ecc13e15b2d22696cc8cd2566838da3b`. This is a source inspection and test-presence review; no test command was run in this task.

## 2. PR #1288 findings reconciled

| PR #1288 finding | Current-main implementation evidence | Focused test evidence | Current assessment |
|---|---|---|---|
| Begin failure incorrectly returned REJECTED without exact absence proof | Standalone `append` catches `sqlite3.Error` from `_begin` and returns UNKNOWN | `test_begin_failure_is_unknown_even_when_exact_event_is_already_durable`; `test_begin_failure_without_exact_absence_proof_is_unknown` | **Corrected in current main** |
| Caller-owned transaction append error lost transaction reference/staged tracking | Active-UoW error path registers the identity under the supplied transaction reference and returns UNKNOWN with that reference | `test_append_error_inside_caller_transaction_preserves_resolvable_owner_reference`; `test_append_error_inside_committed_caller_transaction_remains_unknown_without_event` | **Corrected in current main** |
| Staged receipt resolution depended on process-local map and could not recover after adapter restart | `resolve_staged` accepts a serialized unresolved receipt after restart, decodes its immutable envelope and performs exact read-back; local map is used when available to detect mismatched local ownership | `test_staged_receipt_resolves_after_adapter_restart` | **Corrected for the bounded SQLite reference path**, conditional on a valid receipt and the outer owner's transaction outcome |
| FOUND_CONFLICT was collapsed into REJECTED | Contract adds `AppendDisposition.CONFLICT`; staged resolution preserves conflict | `test_same_identity_different_content_reports_conflict_without_overwrite`; `test_staged_resolution_preserves_conflict_after_rollback` | **Corrected in current main** |

The earlier PR #1288 review remains historically accurate for its stated baseline. Its first four findings must not be described as current-main defects.

## 3. Remaining ownership and portability constraints

### 3.1 Transaction reference is still an opaque caller-supplied string

The current contract and SQLite adapter require a non-empty `transaction_ref` when joining an active caller-owned transaction. The adapter's same-process `_staged_by_transaction` map can detect a mismatched reference while local ownership evidence exists.

The wider current-main composition provides meaningful local safeguards that must be distinguished from the value type alone:
- `SQLiteRepositoryUnitOfWorkFactory` creates the transaction reference (`sqlite-uow:{uuid}`) and exposes it through the yielded UoW object;
- the factory verifies every registered repository exposes the exact same SQLite connection object;
- the UoW owns commit/rollback and records `COMMITTED`, `ROLLED_BACK` or `UNKNOWN`;
- integration tests exercise staged append through that UoW for commit, rollback, shared registry/audit atomicity and lost outer-commit acknowledgement.

However, `FoundationAuditAppendReceipt.transaction_ref` itself remains a plain string, and `SQLiteFoundationAuditAppendAdapter.append` validates only that a non-empty string accompanies an active connection transaction. It does not receive the UoW object or independently verify that the supplied string came from that UoW. The local staged map detects a mismatched reference only when the map contains a matching identity; after restart the map is absent by design. Restart resolution therefore relies on the serialized receipt, the outer owner's asserted transaction outcome, and authoritative exact read-back.

Therefore:
- the outer UoW owner remains the authority that supplies the transaction outcome;
- the approved composition path must source the reference from the actual UoW object and preserve the exact shared-connection registration;
- a receipt/transaction reference must not be treated as independent proof of caller identity or transaction ownership;
- stronger cross-process authenticated ownership requires an explicit accepted contract and evidence, not an inferred property of this SQLite adapter.

This is a composition/authority constraint with existing local UoW safeguards, not a claim that the intended UoW path lacks connection identity checks.

### 3.2 NOT_FOUND_COMPLETE remains adapter-specific

The SQLite reference adapter serializes its exact lookup against writers with `BEGIN IMMEDIATE`, and returns UNKNOWN when it cannot complete that read. This is bounded local SQLite behavior.

The generic `ExactEventLookupResult` enum does not itself carry a completeness token, snapshot proof, partition coverage, or remote consistency evidence. A future remote, replicated, partitioned, or production adapter must independently define and test how it proves authoritative exact absence, including lag, snapshot consistency, full partition coverage and unavailable-source behavior. SQLite's local locking guarantee must not be inherited by another adapter.

## 4. Required focused checks before any stronger claim

The current tests now cover the four prior findings and the SQLite UoW factory's exact shared-connection registration, generated transaction reference, owner outcomes, commit/rollback, shared registry/audit atomicity and lost-commit-ack reconciliation. For a stronger adapter/port acceptance claim, retain or add explicit tests for:
1. the boundary between the approved UoW-supplied reference and an arbitrary caller-supplied reference, including forged/mismatched receipt behavior after adapter restart;
2. transaction outcome supplied by the actual outer UoW owner, including contradictory COMMITTED/REJECTED claims and a restart-safe proof that the outcome belongs to the same transaction reference;
3. authoritative NOT_FOUND_COMPLETE behavior under lock, connection failure, snapshot and concurrent-writer conditions for each future adapter;
4. conflict quarantine/handling at the producer boundary, not only the adapter's CONFLICT receipt.

These are acceptance/evidence requirements, not authorization to widen the port, select a provider, or wire producers.

## 5. Decision and non-authorization boundary

- Four of the six substantive gaps recorded in PR #1288 are corrected in current main as source/test-presence findings.
- The remaining transaction-reference ownership constraint is caller/UoW composition dependent; the current string is not an authentication primitive.
- Exact absence remains a per-adapter proof obligation; SQLite reference behavior is not production durability evidence.
- Generic D02 semantics selected in PR #1257 remain subject to fresh Architecture/Security and cross-domain review; this delta does not create group-wide acceptance.
- D01, D04 and D05 producer-specific evidence/operations dependencies remain separate. The current TIA ToolBroker legacy sink is not made conformant by these Foundation adapter fixes.
- Issue #521 remains OPEN / BLOCKING W2. W1, DB2-L, production adapter selection, producer migration and production wiring are not accepted or authorized.
- In-memory adapter remains a conformance double; SQLite remains a local/reference adapter only.

Documentation only. No application code, tests, schema, API, permissions, provider, credentials, keys, retention, export, deployment or production behavior is changed. No tests were executed and no gate closure is claimed.
