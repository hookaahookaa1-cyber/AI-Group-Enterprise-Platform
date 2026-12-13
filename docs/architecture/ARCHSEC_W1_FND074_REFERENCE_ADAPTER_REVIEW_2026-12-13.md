# ARCHSEC-W1-FND074-003 — Current-main reference-adapter conformance review

**Date:** 2026-12-13  
**Authority:** Owner-delegated internal Architecture/Security decision-surrogate under DEC-AUTH-001/002 and TIA-DEC-2026-12-10-01  
**Capacity:** temporary D02 + Architecture/Security functional surrogate; implementation remains with TIA Technical & Programming Lead  
**Status:** ACCEPT-WITH-CONDITIONS — generic SQLite reference adapter only; no FND-074 producer runtime authorization  
**Baseline:** `main` at `811f491be4c75b29ae52e20a023d7c3a91b5771b`  
**Related:** PR #1411, #1412, #1436; Issue #521; D02-W1-FND074-002; D01/D04 FND-074 decisions

## 1. Scope and evidence inspected

This review revalidates the generic Foundation audit reference adapter after the merged bounded corrections. It does not certify a production adapter, independent witness, complete W1, or Company Factory producer integration.

Current-main source inspected:
- `src/group_foundation/audit_contract.py` — typed immutable envelope, receipt and lookup dispositions.
- `src/group_foundation/audit_adapters.py` — in-memory and SQLite reference adapters.
- `src/ai_group_platform/unit_of_work.py` — repository-only UoW and SQLite reference transaction owner.
- `tests/test_foundation_audit_adapters.py` — append, conflict, staged resolution, transaction and restart-reconciliation tests.

Decision/evidence records inspected:
- `W1_D02_SQLITE_FOUNDATION_AUDIT_REFERENCE_ADAPTER_CONFORMANCE_REVIEW_2026-12-10.md`, including its current-main revalidation.
- `W1_D02_R6_CONFLICT_PRESERVATION_DECISION_2026-12-12.md`.
- `W1_D02_SQLITE_BEGIN_AMBIGUITY_DELEGATED_DECISION_2026-12-12.md`.
- `W1_D02_FND074_TRANSACTION_BOUND_TYPED_APPEND_DESIGN_DECISION_2026-12-13.md` and its durable-intent amendment.
- Issue #521 latest status and PR #1436 closeout.

Exact merged evidence recorded on Issue #521:
- PR #1436 merged as `eceb5d2c0607eb37be77ff0e57358b9b98454cf7`; tested head `3ac1d02815e187126fb0c723245a9d2943201c2b`.
- Foundation Audit Contract Tests: 66 passed.
- Final Enterprise Batch: 1,053 passed, 0 failures, 0 errors, 0 skipped.
- D05 census and Project Activity Ledger workflows succeeded.

## 2. Current behavior verified

1. **Begin ambiguity:** failure to acquire `BEGIN IMMEDIATE` returns UNKNOWN; it does not assert REJECTED without exact absence proof. The prior R4/R7 decisions remain limited to local SQLite semantics.
2. **Identity conflict:** same source identity with different immutable content returns the distinct CONFLICT disposition; staged exact-read conflict remains distinguishable from definite rollback/absence.
3. **Caller-owned append error:** an SQLite append error inside a caller-owned transaction retains the supplied transaction reference and registers the immutable event identity for later resolution.
4. **Staged recovery after adapter recreation:** a serialized unresolved receipt can be reconciled by a newly constructed adapter using the exact immutable envelope, the outer owner's transaction outcome and authoritative exact lookup. A successful exact match is required before COMMITTED.
5. **Ambiguity preservation:** a still-active transaction, unavailable/ambiguous lookup, malformed receipt, or incompatible owner outcome remains UNKNOWN. A matching event plus an owner-reported rollback does not become COMMITTED; complete exact absence plus a claimed commit does not become COMMITTED.
6. **Same-process owner mismatch:** where local staged bookkeeping exists, a receipt with a different transaction reference remains UNKNOWN.

## 3. Transaction-owner boundary and limitations

The SQLite UoW factory:
- rejects starting inside a caller-owned transaction;
- verifies that registered repositories expose the exact same SQLite connection object;
- creates an opaque transaction reference and resolves COMMITTED / ROLLED_BACK / UNKNOWN only at the outer owner boundary;
- does not expose the raw connection through the yielded repository-only UoW view.

The transaction reference is an opaque correlation token, not a cryptographic ownership credential. The append adapter accepts a caller-supplied reference and cannot independently prove that an arbitrary caller obtained it from the actual UoW. Correctness therefore depends on the trusted composition registering the adapter/repository on the same connection and passing only the reference issued by that UoW. This is a composition requirement, not an authorization primitive.

The restart regression recreates the adapter and SQLite connection and reconstructs a serialized receipt in the same test process. It is adapter/connection-restart evidence, **not** an operating-system process-kill test, independent durability test, or production recovery proof.

## 4. FND-074 integration remains a separate blocker

The generic `SQLiteFoundationAuditAppendAdapter` persists its own `foundation_audit_contract_events` contract table. FND-074 requires the event to be written to the existing authoritative Foundation `audit_events` table in the same transaction as Company/Business registry rows, the provisioning record and the source-owned intent. The generic adapter is therefore **not** a drop-in FND-074 adapter.

The 13 December FND-074 amendment requires a durable `CompanyProvisioningIntent` keyed by `(blueprint_id, blueprint_version)`, with stable approval/actor/scope/correlation, deterministic record/event IDs and one immutable timestamp. The synchronous provisioning service must own the outermost transaction and reject caller-owned active transactions before side effects. Recovery must compare the intent, provisioning record, every referenced Company/Business row and the exact Foundation event. The current decision documents explicitly authorize no schema or runtime change.

## 5. Disposition

**ACCEPT-WITH-CONDITIONS for the generic SQLite reference adapter only.**

The bounded corrections in PRs #1411, #1412 and #1436 resolve the previously identified begin-ambiguity, conflict-preservation, caller-transaction append-error receipt and adapter-recreation reconciliation gaps within the stated SQLite reference boundary. The adapter may be used for continued local/reference conformance work under the exact composition assumptions above.

This disposition does **not**:
- approve a production adapter or remote/replicated exact-absence semantics;
- prove OS process-kill recovery, independent audit durability or external witness anchoring;
- authorize FND-074 schema migration, source-owned intent implementation, producer runtime integration or use of a parallel audit table;
- resolve WITNESS_REQUIRED policy for FND-074;
- close D02 R1/R2/R3/R5/R8, the remaining D05 UNKNOWN rows, D01 denied-event gap handling, AD-040 independent assurance, W0, W1/#521 or any phase gate;
- authorize W2 entry, production provider/credential activation, paid use, deployment, TIA production integration or external outreach.

## 6. Required next work

1. Keep the generic reference adapter and its conformance tests isolated from the legacy Foundation audit system of record.
2. Before any FND-074 runtime work, obtain an approved source-specific implementation contract for the same-table typed append adapter and durable CompanyProvisioningIntent; prove the exact outermost UoW composition and all-record reconciliation.
3. Add process-kill/restart and partial-record-state fault evidence if the relevant acceptance contract requires those claims; do not infer them from adapter recreation.
4. Continue the global D02 R1/R2/R3/R5/R8 and producer-to-sink closure docket, the D05 11-row UNKNOWN/NOT_PROVABLE reconciliation, D01 operational gap handling, and the applicable AD-040 assurance path.
5. Preserve the W0/W1/W2 gate sequence. W2 remains blocked until W1 exit evidence is accepted and the authorized Owner gate is recorded.

**Decision state:** Approved under delegated internal technical review for the bounded reference-adapter scope only. This is not independent institutional assurance or Owner phase acceptance.
