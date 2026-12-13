# W1 D02 — SQLite Foundation Audit Reference Adapter Conformance Review (2026-12-10)

**Evidence baseline:** `main` at `f49f4c581ab0d61217e2097b3681d432910e0679`  
**Related:** PR #1264 merged contract core; PR #1286 group-wide append/ack proposal (PROPOSED / NOT ACCEPTED); Issue #521  
**Status:** INTERNAL TECHNICAL REVIEW — REFERENCE ADAPTER GAPS; NO CODE CHANGE OR PRODUCTION SELECTION  
**Purpose:** test the merged `FoundationAuditAppendPort` reference implementation against the current D02 contract proposal, especially transaction staging, exact lookup and failure classification.

## 1. Current source and test evidence

| Source | Blob SHA | Role |
|---|---|---|
| `src/group_foundation/audit_contract.py` | `0576d4954340b96d5e15b2e4ba009988ff2a6a6d` | V1 envelope, source identity, typed receipt and exact lookup value types |
| `src/group_foundation/audit_adapters.py` | `0edd3b406f2d3957500d134bee7847644c6185cc` | in-memory and SQLite reference adapters |
| `tests/test_foundation_audit_contract.py` | `2c49cce87fbd9066d2122d0d6693436b6b861bee` | value-object validation tests |
| `tests/test_foundation_audit_adapters.py` | `f5352c1fc346fd90b974e9c9a292edd95b914718` | adapter identity, transaction, lost-ack, concurrency and exact-read tests |

The code and tests contain substantial positive coverage. This review identifies remaining contract gaps; it does not imply that the existing suite failed.

## 2. What is already enforced

The current core correctly:
- requires a non-empty `(source_system, source_event_id)` identity;
- compares the complete canonical immutable envelope rather than only a digest;
- requires a non-empty `transaction_ref` on a `STAGED` receipt;
- rejects a transaction reference on resolved receipts;
- requires a `FOUND_MATCH` / `FOUND_CONFLICT` lookup result to include the stored envelope and checks that its identity matches the requested identity;
- returns UNKNOWN for a SQLite exact lookup while the same connection has an active transaction;
- serializes SQLite exact absence checks against concurrent writers using `BEGIN IMMEDIATE`;
- preserves staged bookkeeping after a transient UNKNOWN read-back so a later same-receipt resolution can succeed;
- rejects a forged staged receipt whose transaction reference does not match the adapter's in-memory staged map.

The current adapter tests also cover same-identity/different-content append, commit/rollback, lost standalone and outer-UoW commit acknowledgements, concurrent same-identity appends, and standalone event survival after connection reopen.

## 3. Remaining conformance gaps

### 3.1 Transaction begin failure is classified REJECTED without exact absence proof

In `SQLiteFoundationAuditAppendAdapter.append`, failure of `BEGIN IMMEDIATE` returns `AppendDisposition.REJECTED`.

That proves this call did not start its own transaction. It does **not** prove that the exact source identity is absent: an earlier attempt may already have committed the same event and lost its acknowledgement, or the database may be temporarily locked while that committed row exists.

Under the proposed D02 vocabulary, `REJECTED` means the exact event is proven not committed. A lock/availability error without exact lookup cannot establish that. The safe result is UNKNOWN until a complete same-identity lookup resolves it.

No focused test was found for a locked `BEGIN IMMEDIATE` with an already durable exact event.

### 3.2 Caller-owned transaction append error can lose its transaction reference

When the connection is already in a caller-owned transaction, the adapter calls `_insert_or_compare`. If that raises `sqlite3.Error`, it returns an UNKNOWN receipt created without `transaction_ref` and without registering the identity in `_staged_by_transaction`.

Consequences:
- the caller has an UNKNOWN result but no transaction reference in that receipt;
- the outer transaction owner cannot resolve it through the normal `resolve_staged` path;
- if the outer transaction later commits or rolls back, the adapter has no staged identity entry for that receipt.

The transaction owner may still call `read_exact` after the transaction ends using the original envelope, but this recovery path is not represented by the receipt/port contract. The adapter should preserve a resolvable transaction reference or explicitly define a separate exact-read recovery path for this case.

### 3.3 Staged receipt resolution depends on process-local state

The SQLite adapter stores staged identities and receipt counts only in `_staged_by_transaction`, an in-memory dictionary. `resolve_staged` requires that dictionary entry before it will perform exact read-back.

After a process/adapter restart:
- the database row may be committed and durable;
- the original receipt may have been persisted by the outer owner;
- the new adapter instance has no `_staged_by_transaction` entry;
- `resolve_staged` returns UNKNOWN without attempting the authoritative exact lookup.

This is fail-safe, but it does not provide staged-receipt recovery across process restart. The current `test_event_survives_connection_reopen` proves only that a **standalone committed event** survives connection reopen; it does not test staged receipt resolution after adapter restart.

D02 must decide whether the staged owner receipt itself is durably stored, or whether `resolve_staged` may safely reconcile a valid receipt by exact identity/content read-back without the process-local map, using an authenticated transaction outcome from the outer owner.

### 3.4 FOUND_CONFLICT is collapsed into REJECTED during staged resolution

When `resolve_staged` receives `ExactEventDisposition.FOUND_CONFLICT`, it resolves the append receipt to `AppendDisposition.REJECTED`.

The exact lookup has detected an integrity conflict: the identity exists with different immutable content. Returning only REJECTED loses that distinction in the receipt. A caller that does not perform another `read_exact` cannot distinguish:
- a definitive rollback/absence;
- a duplicate conflict under the same source identity.

The same issue exists in standalone append: same identity/different content returns REJECTED, while a separate `read_exact` is needed to observe FOUND_CONFLICT.

The D02 proposal requires same-identity/different-content to fail closed and quarantine. The adapter/port contract must preserve a conflict signal through the resolution boundary—either with a distinct conflict disposition/result or an explicit required conflict lookup that callers cannot ignore. Do not treat a conflict as an ordinary rejected write.

### 3.5 A transaction reference is a caller-supplied string, not proof of ownership by itself

The SQLite adapter validates that a transaction is active and stores staged entries under the caller-supplied string. The reference is not intrinsically bound to a transaction-owner object or database transaction ID by the value type.

The current UoW tests show the intended composition: the UoW supplies its own transaction reference and the adapter is registered on the same connection. That composition proof must remain explicit. An arbitrary string supplied by an unrelated caller is not, by itself, proof that the caller owns the active transaction.

### 3.6 Exact absence is adapter-specific, not proven by the enum alone

`ExactEventLookupResult` represents `NOT_FOUND_COMPLETE` without carrying a snapshot, completeness token or adapter proof object. The local SQLite adapter supplies a defensible bounded meaning for this result by serializing the exact primary-key lookup against writers. The in-memory adapter can assert complete absence within its own map.

A future remote/replicated/partitioned adapter cannot inherit that claim from the enum. It must document and test how it proves authoritative exact absence, including replica lag, snapshot consistency, partition coverage and unavailable-source behavior. No production adapter is selected by this review.

## 4. Existing tests versus missing tests

| Area | Existing coverage | Remaining gap |
|---|---|---|
| Same identity + same content | Idempotent append | None identified in this bounded review |
| Same identity + changed content | Rejected append; exact lookup reports FOUND_CONFLICT | Conflict is not preserved by staged receipt resolution |
| Caller-owned transaction | STAGED, commit and rollback resolution | Append error inside transaction returns UNKNOWN without transaction reference/staged registration |
| Lost commit acknowledgement | Standalone and outer-UoW commit-then-error resolve by exact read-back | Staged receipt resolution after process/adapter restart |
| Transaction reference | Missing/orphan reference and forged resolution reference rejected | Reference ownership relies on correct UoW composition; not an intrinsic proof |
| Exact read absence | UNKNOWN while another writer is uncommitted; complete absence after rollback | Locked BEGIN failure when the exact event may already be durable |
| Concurrency | Two same-identity appenders produce one row | No additional gap identified in this bounded review |
| Connection reopen | Standalone committed event survives | No staged receipt restart recovery test |

## 5. Required D02 correction/acceptance questions

Before the SQLite reference adapter is described as conformant:
1. Return UNKNOWN—not REJECTED—when transaction begin or an earlier exact lookup fails without proof of complete absence.
2. Preserve the caller-owned transaction reference and a resolvable outcome for append errors occurring inside an active transaction.
3. Define restart-safe staged receipt resolution, or explicitly limit staged receipt resolution to same-process operation and keep that limitation out of any production conformance claim.
4. Preserve FOUND_CONFLICT through staged resolution and require quarantine/conflict handling.
5. Bind transaction references to the actual UoW owner/connection contract; do not treat an arbitrary string as ownership proof.
6. Define which adapter evidence is sufficient for NOT_FOUND_COMPLETE; a remote adapter must not inherit SQLite's local locking guarantee.
7. Add focused fault tests for lock/begin failure with an existing event, append read failure inside a caller transaction, adapter restart after staged commit, and staged FOUND_CONFLICT resolution.
8. Keep the in-memory adapter explicitly as a conformance double; its COMMITTED result is an in-memory test outcome, not durable storage proof.

## 6. Non-authorization and status

- Foundation audit contract core: MERGED; this review does not change it.
- SQLite reference adapter: useful local implementation with significant conformance coverage; the gaps above remain open.
- In-memory adapter: test/conformance double only.
- Production adapter/provider: NOT SELECTED / NOT AUTHORIZED.
- D02 group-wide append/ack proposal: NOT ACCEPTED pending D04/D05/D01 and Architecture/Security cross-domain closure.
- No legacy producer migration or runtime wiring is authorized.
- W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2.

Documentation/source review only. No code, tests, schema, API, permissions, provider, credentials, keys, retention, export, deployment or production behavior is changed or authorized.


## 7. Current-main revalidation and bounded correction — 2026-12-13

The 2026-12-10 review is historical and must not be read as a statement that every listed gap remains open. Reinspection of current main at `fa654816b67ef726267c2c2024c5e1aee01f0989` and the current tests confirms:
- **3.1 closed:** `BEGIN IMMEDIATE` failure already returns UNKNOWN, with tests for both an existing durable event and no event.
- **3.4 closed:** `AppendDisposition.CONFLICT` exists; standalone and staged resolution preserve conflict, with a regression test.
- **3.6 bounded for SQLite:** exact absence is serialized against writers and active-transaction reads return UNKNOWN. This is not a portable guarantee for remote adapters.
- **3.2 remains open:** caller-owned transaction append errors returned UNKNOWN without the transaction reference and were not registered for later resolution.
- **3.3 remains open:** staged resolution depended on the process-local `_staged_by_transaction` map, so a caller-retained receipt could not be reconciled after adapter restart.
- **3.5 remains a composition condition:** the UoW factory registers repositories against the exact same connection and issues the transaction reference. The reference string is an opaque correlation token, not a cryptographic ownership credential; callers must obtain it from the actual UoW and the adapter must be used through the registered composition.

The bounded reference correction in PR #1436 changes only 3.2 and 3.3:
- a caller-transaction append error returns UNKNOWN while retaining the exact transaction reference and staged immutable event identity;
- the outer owner can resolve that transaction-bound UNKNOWN receipt after commit/rollback;
- a new adapter instance may reconcile a serialized receipt after adapter restart using the exact immutable envelope, the outer owner's transaction outcome and authoritative exact-event lookup;
- same-process staged-map ownership checks remain active where local evidence exists;
- no receipt can be promoted to COMMITTED from a fingerprint, local cache or unresolved transaction.

This correction is still reference-adapter-only. It does not make the current adapter a drop-in implementation for FND-074's existing `audit_events` table, does not establish production adapter semantics, and does not close independent durability or witness requirements.


### PR #1436 exact-head closeout — 2026-12-13

PR #1436 merged as `eceb5d2c0607eb37be77ff0e57358b9b98454cf7`; exact tested head `3ac1d02815e187126fb0c723245a9d2943201c2b`.

- The caller-owned transaction append-error path now returns an UNKNOWN receipt retaining the transaction reference and immutable envelope. The outer owner can reconcile after a definite rollback, commit, or ambiguous outcome.
- The SQLite reference adapter can resolve a serialized staged receipt after connection reopen and adapter-instance recreation, using the outer owner's transaction outcome and authoritative exact-event lookup. Same-process owner-map evidence still detects mismatched local transaction references.
- Unresolved UNKNOWN receipts retain their transaction reference so a later exact lookup can be retried without creating a new event identity.
- Malformed serialized envelopes remain UNKNOWN; they cannot be promoted to COMMITTED.

Exact-head checks:
- Group Foundation Audit Contract Tests [49054665129](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49054665129): **66 tests passed**.
- Final Enterprise Batch [49054665110](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49054665110): **1,053 passed, 0 failures, 0 errors, 0 skipped**.
- D05 AST Census [49054665095](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49054665095) and Activity Ledger [49054665024](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49054665024) succeeded.

**Revised disposition:** gaps 3.1 and 3.4 were already closed on the pre-PR current main; PR #1436 closes the bounded SQLite reference cases 3.2 and 3.3. Gap 3.5 remains a composition-level constraint: transaction_ref is an opaque UoW-issued correlation token, not a cryptographic ownership credential. Gap 3.6 remains SQLite-specific and cannot be generalized to remote adapters. The new test proves receipt serialization plus adapter/connection recreation; it is **not** an OS process-kill/restart experiment.

This PR changes only the provider-neutral reference adapter/value contract. It does not integrate FND-074, does not write to the legacy Foundation `audit_events` table, and does not establish production durability, witness independence or production adapter conformance.
