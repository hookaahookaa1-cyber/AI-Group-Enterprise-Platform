# W1 EC-02 synchronous authorization append runtime reconciliation — 13 December 2026

## Scope and governing decisions

This reconciliation records the bounded runtime increment implemented by PR #1432, following the D02-W1-EC02-003, D01-W1-EC02-002 and ARCHSEC-W1-EC02-002 decisions.

Included producer paths:
- `AccessController.require` (legacy Business-scoped synchronous authorization evaluation).
- `ScopedAccessMixin.require_scope` (Group/Company/Business-scoped synchronous authorization evaluation).
- PostgreSQL adapter paths used by `PostgreSQLFoundationScopedAuthorizationStore` and `PostgreSQLFoundationWorkforceRepository`.

Explicitly excluded:
- FND-030/031 mutating permission grant/revoke producers and their mutation-coupled audit writes.
- Other producer families and all remaining global D02 R1/R2/R3/R5 work.
- Any conclusion that the 11 FND-003–011/FND-028–029 D05 rows are resolved.

## Implemented behavior

### Typed append receipt verification

Both synchronous authorization success paths now call Foundation `append_audit_once(event)` rather than opening or joining a generic caller transaction around `append_audit`.

The shared verifier requires:
- An `AuditAppendReceipt` instance with schema `tia.foundation.audit-append.v1`.
- Exact event ID equality.
- Exact SHA-256 equality with the canonical immutable fields of the submitted `AuditEvent`.
- A typed `AuditAppendStatus`.
- A finite result code from the Foundation append result vocabulary.
- No unresolved transaction reference.

An allowed decision returns only after a matching `COMMITTED` receipt with one of the commit result codes `COMMITTED_INSERTED`, `ALREADY_COMMITTED` or `ACK_LOSS_CONFIRMED`.

The following conditions do not authorize:
- `REJECTED`, `UNKNOWN` or `CONFLICT` status.
- Invalid receipt type/schema, event ID, fingerprint, status, result code or transaction-reference state.
- Any exception raised by the adapter.
- Caller-owned active transaction, for which the PostgreSQL adapter returns `UNKNOWN / CALLER_TRANSACTION_ACTIVE`.

All unconfirmed allowed-path outcomes raise the fixed `AuditAppendNotConfirmedError` message. The path does not retry, generate a replacement event ID, infer a commit from an exception, or treat a generic append return as proof.

### Denial and not-found preservation

Denial and not-found branches retain their existing primary exceptions/results when the audit append is rejected, unknown, malformed or unavailable. Their audit attempt uses the same typed append verifier as a best-effort operation. An unconfirmed append emits only the fixed payload-free diagnostic code `authorization_denial_audit_append_failed`; a logging-handler exception is suppressed so it cannot replace the original denial.

This diagnostic is not claimed to be a durable incident, alert delivery, independent witness, or proof that the denial event reached durable storage. Durable denied-event gap visibility remains open.

### PostgreSQL adapter composition

The scoped authorization read adapter delegates `append_audit_once` to its same-connection `PostgreSQLFoundationAuditStore`. The workforce repository delegates to its shared audit store. This preserves the Foundation audit adapter's outermost transaction ownership and exact receipt semantics instead of reintroducing a second append implementation.

### Caller-owned transaction boundary

A caller-owned active transaction is not an append transaction owned by the Foundation audit adapter. Its append receipt remains `UNKNOWN / NOT_OWNED`, and an allowed authorization path therefore fails closed.

The runtime callers and tests must not place these synchronous authorization evaluations inside a caller-owned Unit of Work. A caller that needs a successful synchronous authorization decision must execute it outside the transaction-owning workflow. The PostgreSQL conformance suite now explicitly verifies the fail-closed behavior for an active caller transaction; the cross-participant UoW test performs the synchronous authorization evaluation only after the UoW commits.

This change does not alter the transaction-coupled behavior of the excluded FND-030/031 mutation paths.

## Validation evidence

All checks below ran against exact PR head `a2a7c6ba7456fe747e406595fa015f18cd305549`, before merge:

| Check | Result |
|---|---:|
| TIA PostgreSQL Persistence Conformance | [Run 49053481997](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49053481997) — 465 passed |
| Final Enterprise Batch Acceptance | [Run 49053481969](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49053481969) — 1,053 passed, 0 failures, 0 errors, 0 skipped |
| W1 D05 AST Audit Producer Census | [Run 49053481963](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49053481963) — success |
| Project Activity Ledger | [Run 49053481990](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49053481990) — success |

The initial integration run exposed missing typed-append delegation in the two PostgreSQL adapter facades and existing tests that assumed authorization could join a caller-owned transaction. The adapter delegations were added, tests were aligned with the accepted ownership boundary, and the final exact-head runs above passed.

PR #1432 merged to `main` as `066f50c8ac6f15dc1fb263b68b034e0f712a21aa`.

## Remaining limitations and gate

- This is a bounded synchronous authorization evaluation slice, not global D02 completion.
- The 11 FND-003–011/FND-028–029 D05 rows remain UNKNOWN / NOT_PROVABLE until exact caller completeness, active permission-catalogue membership, injected Foundation composition, actor/scope provenance and concrete production binding are evidenced.
- Global D02 R1/R2/R3/R5, complete read-back/restart semantics for remaining producer families, durable denied-event gap visibility and cross-producer source-to-sink conformance remain open.
- InMemory/SQLite remain reference/test adapters, not production durability evidence.
- No production database migration was applied, no production provider or infrastructure was selected, no production deployment or TIA activation occurred, and no external outreach or paid provider use was authorized.

Gate unchanged: W0 ACTIVE / NOT CLOSED; W1 / issue #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED. This reconciliation is not Owner acceptance of W1.


## 7. Explicit staged opt-in amendment — 13 December 2026

PR #1445's bounded PostgreSQL STAGED path is now explicit opt-in only. `AccessController.require` and `ScopedAccessMixin.require_scope` default to `allow_staged=False`; the verifier calls `append_audit_once_staged` only when a proven Foundation call site explicitly opts in. Ordinary calls use `append_audit_once` and remain UNKNOWN inside caller-owned transactions. TIAApplication and its injected Protocol call sites do not opt in, so their separate TIA repository writes are not incorrectly treated as atomic with Foundation audit. The D02 bounded UoW capability is available for source-proven Foundation operations only; it is not a blanket permission for all PostgreSQL-backed callers.
