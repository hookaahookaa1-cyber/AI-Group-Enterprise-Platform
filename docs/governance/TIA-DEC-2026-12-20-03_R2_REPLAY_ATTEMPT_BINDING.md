# TIA-DEC-2026-12-20-03 — R2 Replay-to-Attempt Binding

**Status:** Owner-approved design selection; implementation dependencies remain open.
**Decision date:** 20 December 2026
**Authority:** TIA Owner

## Decision

Select **R2: a separate companion relation binding a workload-auth attempt handle to replay consumption**. The companion binding and replay-consumption marker must be committed atomically in the same replay-consumption transaction.

Do not add an attempt-reference column to the existing replay row. Preserve the existing replay-table shape and its immutable v1 contract.

## Scope and identity boundaries

- The attempt handle is distinct from task ID, task idempotency key, worker ID, supervisor ID, fencing generation, credential replay identity, semantic audit event ID, Foundation session ID and append receipt.
- The handle must be caller-known before the first side effect and remain stable across retries/restarts. Reuse the already durable TIA worker attempt/supervisor context where the existing worker contract supplies it; do not add a parallel task-attempt or claim-intent registry.
- R2 binds the attempt to replay consumption only. It does not merge replay consumption with the later session/audit Unit-of-Work and does not imply a cross-store global transaction.
- Replay anti-reuse expiry and attempt/recovery evidence retention are separate policy clocks. Cleanup of a replay marker must not destroy the only evidence needed to reconcile an unresolved attempt.
- Exact recovery must distinguish same-attempt consumption, consumption by another attempt, authoritative complete non-consumption, conflict and UNKNOWN/incomplete evidence. UNKNOWN must not authorize blind replay or authentication success.

## Explicitly not decided or authorized

This decision does not approve concrete schema fields/types/indexes, retention duration, deletion/legal hold, backup/restore, authorized readers/export, incident queue/notification/release authority, event-ID derivation, Foundation session recovery, production migration/deployment or production activation.

## Required dependencies before implementation

1. **D02:** finalize the canonical attempt envelope, uniqueness, transaction owner, typed consume outcomes, exact lookup and authoritative completeness semantics.
2. **D04:** approve minimum linkage fields, classification, purpose, access, retention, deletion, legal hold, backup/restore and recovery-witness lifecycle.
3. **D05:** finalize semantic action, actor, resource and exact Foundation Scope mapping.
4. **D01:** define UNKNOWN hold owner, queue/channel, alert/escalation, resolution evidence and release authority.
5. **Architecture/Security:** review tenant isolation, entropy, enumeration resistance, collision behavior, transaction ownership, concurrency, restore and threat model.

## Verification and status

R2 is an approved design choice, not an implemented or tested runtime feature. No source, schema, migration, API, permission, credential, retention, runtime, deployment or production behavior is changed by this decision record. Implementation proceeds only after the dependencies above are resolved and the bounded proposal is reviewed.

## Related implementation evidence

- PR #1770: durable caller-correlated claim intents.
- PR #1774: restart-stable PostgreSQL supervisor claim-intent cursor.
- PR #1756: W1/D02 workload-auth design and conformance worksheet; updated to record this decision.
- W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.
