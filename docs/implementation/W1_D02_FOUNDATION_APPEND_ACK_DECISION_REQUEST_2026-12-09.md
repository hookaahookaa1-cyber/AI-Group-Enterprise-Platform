# W1 D02 — Foundation Audit Append/Acknowledgement Decision Request

**Date:** 2026-12-09  
**Baseline:** `main` at `0903c8dc629a19a3c96404e2db99056622322e5f`  
**Related work:** #521; PR #1249; `W1_D02_TIA_FOUNDATION_AUDIT_APPEND_ACK_AND_READBACK_CONTRACT_PROPOSAL_2026-12-08.md`; `W1_FOUNDATION_AUDIT_EVENT_IDENTITY_ACK_CONTRACT_REVIEW_2026-12-09.md`  
**Status:** D02 DECISION REQUEST — DRAFT / NOT ACCEPTED  
**Scope:** Internal contract decision preparation only. No runtime, schema, API, permission, provider, credential, key, retention, deployment or production change.

## 1. Decision requested

D02 is asked to resolve five linked questions for the generic Foundation audit append boundary:

1. How is one semantic audit transition assigned a stable Foundation event identity before its first append attempt?
2. What exact immutable content is bound to that identity, and how are equal duplicates distinguished from conflicting reuse?
3. What evidence permits a caller to report `COMMITTED`, `REJECTED` or `UNKNOWN`?
4. What source operation can authoritatively confirm one exact event, including a complete not-found result?
5. Who owns the transaction boundary when an append participates in an outer unit of work?

This request is deliberately separated from D04 source-data minimization, D05 actor/effect policy, D01 operational UNKNOWN handling, Architecture/Security review and AD-040 independent assurance. None of those reviews is replaced by this D02 document.

## 2. Revalidated source facts

The current-main revalidation recorded in PR #1249 identifies these facts:

- `RegistryRepository.append_audit(event)` returns `None`; the Protocol defines no typed receipt or commit outcome.
- The SQLite reference adapter inserts the caller-supplied event ID, maps uniqueness conflicts, and updates its in-memory read model. The append method does not own the outer transaction and returns no receipt.
- A path-created SQLite repository uses autocommit for a standalone insert; within an explicit repository transaction, the outer transaction owner controls commit/rollback.
- The current Foundation read method filters by correlation/resource fields. It has no exact-event-ID lookup, snapshot-pinned cursor, high-water mark or completeness proof.
- The TIA audit sink currently creates a fresh random event ID on each call and returns no typed append result.
- ToolBroker retains its invocation claim when the start-audit append raises, preventing same-key replay and adapter entry. Terminal audit ambiguity after adapter execution remains a reconciliation boundary.
- Company Factory FND-055/FND-074 fixes are source-specific SQLite reference-adapter improvements; they do not create a generic Foundation append receipt or exact-event read contract.

These observations do not prove a production composition root, production durability or independent audit storage.

## 3. Five decisions and alternatives

### D02-1 — Stable event identity

The event identity must be available before append and remain unchanged through retry, process restart and lost acknowledgement. One invocation may emit multiple semantic transitions, so the logical invocation key alone is not a sufficient event ID.

| Alternative | Mechanism | Benefits | Risks / conditions |
|---|---|---|---|
| A — Deterministic transition identity | Derive an opaque event ID from a versioned source namespace plus a stable producer transition key and bounded transition code. | No separate pre-append allocation write; naturally repeatable after restart. | Requires a canonical encoding, stable transition-key contract, collision analysis and D04 review of every input. Mutable or incomplete keys can alias distinct transitions. |
| B — Persisted opaque allocation | Allocate a random opaque event ID once and persist it in a durable producer-side transition/intent record before append; every retry loads that same ID. | Keeps raw business identifiers out of the event ID and makes allocation explicit. | Adds an intent persistence boundary and recovery contract; the intent record itself must be durable and idempotent. Cross-store atomicity must not be assumed. |
| C — Source-specific hybrid | Require each producer adapter to provide a stable transition key; the source-specific adapter allocates or derives the event ID under a versioned contract and records the mapping where its own transaction model can recover it. | Allows different producers to use the correct source-owned identity lifecycle without pretending all have the same transaction model. | Requires explicit conformance rules and may produce different internal mechanisms; no producer may silently fall back to a fresh ID per retry. |

**D02 recommendation for review:** retain A and B as explicit choices; use C only as the contract boundary if D02 concludes that no single identity-allocation mechanism safely fits all producers. Do not approve a concrete identity algorithm until D04 has dispositioned the candidate input fields and D05 has confirmed the producer/transition identity requirements.

### D02-2 — Immutable event equality

| Alternative | Mechanism | Benefits | Risks / conditions |
|---|---|---|---|
| A — Full-field equality | Compare every persisted immutable field using the typed event model. | Direct and reviewable; avoids relying only on a digest. | Requires a versioned field inventory and careful handling of future schema evolution. |
| B — Canonical fingerprint plus full-field confirmation | Produce a versioned canonical representation and cryptographic fingerprint; use the fingerprint for efficient matching, then compare the canonical immutable content before accepting a duplicate. | Efficient lookup while retaining exact conflict detection. | Canonicalization/version and D04 field bounds must be specified; a digest alone must not replace exact comparison. |

**D02 recommendation for review:** B, with full-field/canonical-content equality as the acceptance condition. Same ID + same immutable content resolves to the original event; same ID + different content is a hard conflict and must never overwrite the original. The fingerprint is not proof of commit or independent durability.

The immutable-field inventory must be finalized with D04 before implementation. This document does not approve the current `reason` field, its contents, length, retention or export purpose.

### D02-3 — Append acknowledgement

The public semantic outcomes remain:

- `COMMITTED`: the actual transaction owner confirms commit of this exact event and binds the confirmation to its identity and immutable content.
- `REJECTED`: the source proves the exact event was not committed, such as a definitive validation rejection or confirmed rollback.
- `UNKNOWN`: commit may have occurred or the source cannot establish either outcome.

A normal return from an inner append that joined an outer transaction is not `COMMITTED`. An exception or timeout during a possible commit is not automatically `REJECTED`.

| Alternative | Mechanism | Benefits | Risks / conditions |
|---|---|---|---|
| A — Repository-owned append | A dedicated operation owns the complete transaction and returns the final outcome only after commit/rollback resolution. | Simple caller contract for standalone writes. | Cannot silently join an unrelated caller-owned transaction; may not fit existing multi-record atomic units of work. |
| B — Unit-of-work receipt | Append returns a staged receipt inside the unit of work; the transaction owner emits the final three-state outcome after commit/rollback resolution. | Correctly represents current nested transaction behavior and prevents premature COMMITTED claims. | Requires a clearly defined finalization API and propagation of UNKNOWN to every caller. |
| C — Source-specific adapter contract | Adapter declares transaction ownership and exposes a corresponding acknowledgement lifecycle; composition enforces it. | Preserves adapter-specific semantics. | More complex conformance surface; must not permit inconsistent caller assumptions. |

**D02 recommendation for review:** B as the default contract for shared transactions, with an explicit repository-owned convenience operation for standalone append where useful. C may describe adapter conformance, but must not weaken the semantic guarantees. No COMMITTED result is exposed before the owning transaction confirms commit.

### D02-4 — Exact-event read-back

The exact confirmation operation must be scoped to the same source/stream and authorization boundary as the append. Correlation/resource-filtered history is not an exact-event lookup.

| Result | Required meaning |
|---|---|
| `FOUND_MATCH` | Exact event ID exists and immutable content matches. |
| `FOUND_CONFLICT` | Exact event ID exists but immutable content differs; quarantine and stop. |
| `NOT_FOUND_COMPLETE` | The authoritative source proves absence within a defined consistency/completeness boundary. |
| `UNKNOWN` | Source unavailable, stale, partial, eventually consistent without a sufficient guarantee, or otherwise unable to prove presence/absence. |

**D02 recommendation for review:** adopt these semantic outcomes as the read-back contract. `NOT_FOUND_COMPLETE` may support a same-ID/same-content retry only under the accepted transaction/idempotency rules. An empty result from a replica, cache, partial query or incomplete history must remain `UNKNOWN`.

### D02-5 — Transaction ownership

The generic contract must explicitly state whether the append operation owns commit or joins a caller-owned unit of work.

**D02 recommendation for review:** make transaction ownership explicit in the unit-of-work boundary. The append stage must not claim final commit. The outer owner is responsible for the final outcome and must propagate `UNKNOWN` when commit acknowledgement is ambiguous. A standalone repository-owned operation may wrap this lifecycle but must not misrepresent a caller-owned transaction.

## 4. Cross-domain inputs required before contract acceptance

| Owner | Required input | Acceptance boundary |
|---|---|---|
| D04 — Data Governance | Closed/versioned field allowlist; necessity, provenance, grammar and byte bounds for task/tool/invocation/approval/attempt/reason/digest fields; retention and authorized read/export purpose. | No identity preimage or immutable-field contract is frozen before this disposition. |
| D05 — Security & Control | Exact producer/action/effect schedule; actor/principal/worker/role/employee distinctions; witness eligibility and source authorization. | Role-only labels must not be treated as authenticated principals. |
| D01 — Operations | Trusted UNKNOWN/incident creation, owner, escalation, quarantine, same-identity resolution, operator evidence and recovery procedure. | A local append exception is not itself an acknowledged incident. |
| Architecture/Security | Review source/stream boundaries, transaction ownership, idempotency, collision, consistency, replay, tenant scope and common-mode failure assumptions. | Review the revised contract after D04/D05/D01 inputs. |
| AD-040 | Independent assurance challenge after design and evidence are reconciled. | Separate gate; not satisfied by D02 or Architecture/Security self-review. |

The Owner-reserved provider, credential/key custody, paid-service, production deployment, external commitment and launch decisions remain unchanged.

## 5. Cross-department dispositions now available

The following bounded inputs are now recorded in separate decision artifacts. Their scope must not be widened by implication:

| Owner | Recorded input | What it resolves | What remains open |
|---|---|---|---|
| D04 | `D04-W1-EC08-002`, PR #1252 (draft) | Accepts with conditions the EC-08 `tia.tool.invoke` records/provenance minimization objective: task ID once as resource_id; justified invocation references only; verified approval reference; no raw payload/secrets/free text. | Final byte limits/grammars, classification, retention/legal hold/deletion, historical access/export, exact reason/fingerprint preimage and technical representation. |
| D05 | `D05-W1-FND061-001` on current main | Exact EC-08 actor/effect disposition: policy-bound READ_ONLY is FOUNDATION_ONLY; policy-bound INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT are WITNESS_REQUIRED; role-only actor remains UNKNOWN / NOT_PROVABLE. | Exhaustive producer/caller census, typed actor/effect contract, exact scope, event identity/acknowledgement and live witness mapping. |
| D01 | `D01-W1-A9-001`, PR #1253 (draft) | Accepts with conditions independent reconciliation-hook and terminal UNKNOWN-audit attempts after exact invocation-ledger UNKNOWN transition proof. | Exact ledger transition/read-back contract, hook descriptor, caller-visible error precedence, trusted incident creation, quarantine ownership and operational exercises. |
| Architecture/Security | `ARCHSEC_W1_CROSS_CLASS_ENVELOPE_AND_OPERATIONS_RECONCILIATION.md`; `W1_GAP06_GAP07_ARCHSEC_INTERNAL_REVIEW_DISPOSITION_2026-12-07.md` | Accepts bounded design direction for continued contract drafting and preserves source-stream separation, same-identity resolution and fail-closed scope rules. | Review remains REVIEWED-WITH-BLOCKERS; exact source mapping, fingerprint preimage, scope resolver, stream/epoch, complete enumeration, trusted incident channel and failure-domain evidence remain open. |

**D02 interpretation:** These are bounded departmental inputs, not a combined acceptance of the generic Foundation contract. PR #1252 and PR #1253 are still draft/open and their canonical register/continuity synchronization is pending. The existing Architecture/Security review is not an acceptance of the revised D02 contract. D02 must integrate the inputs, then obtain a fresh bounded Architecture/Security review before any implementation proposal.

## 6. Required conformance evidence after contract acceptance

The later implementation proposal must cover, at minimum:

1. Same ID/same content duplicate resolves to one event; same ID/different content is a hard conflict.
2. Append rejected before write, append-then-error, successful commit with lost acknowledgement, confirmed rollback and process restart.
3. Nested append cannot report COMMITTED before outer commit; outer rollback is reflected in the final outcome.
4. Exact-event read-back distinguishes match, conflict, complete absence and unknown.
5. Incomplete/stale read-back never authorizes a replacement ID or blind retry.
6. Start-event UNKNOWN prevents adapter entry; terminal-event UNKNOWN after execution prevents replay.
7. Scope, actor, action, resource, correlation, attempt and immutable content remain bound to the approved source mapping.
8. Failure paths preserve safe error semantics and do not leak raw exceptions, secrets or payloads.

SQLite remains a reference/test adapter only. Passing its tests will not prove independent durability, production adapter conformance, production recovery or AD-040.

## 7. Proposed D02 disposition record

D02 should record, for each of D02-1 through D02-5:

- selected alternative and rationale, or an explicit OPEN/DEFERRED status;
- invariants and rejected alternatives;
- source/producer scope to which the decision applies;
- dependencies on D04, D05, D01 and Architecture/Security;
- required tests and evidence;
- implementation boundary and explicit non-authorization.

No default-by-silence is permitted. Until the required cross-domain inputs and reviews are complete, the overall append/acknowledgement contract remains **DRAFT / NOT ACCEPTED**.

## 8. Status and non-authorization

This is a D02 decision-preparation artifact only. It does not change any source code, tests, runtime, schema, API, permissions, credentials, provider, key custody, retention, export, audit witness, deployment or production behavior.

FND-055 and FND-074 remain bounded SQLite reference-adapter remediations. FND-061 and the generic append/acknowledgement contract remain PARTIAL / OPEN. W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED. TIA production integration remains after accepted W7.
