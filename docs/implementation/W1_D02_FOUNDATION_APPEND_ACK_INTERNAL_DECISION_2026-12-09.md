# W1 D02 — Foundation append/acknowledgement internal decision

**Date:** 2026-12-09  
**Decision authority:** D02 — Architecture & Engineering (delegated internal operating decision)  
**Baseline:** `main` at `0903c8dc629a19a3c96404e2db99056622322e5f`  
**Related:** Issue #521; PRs #1249, #1250, #1252, #1253; W1 D02 append/acknowledgement request  
**Disposition:** **D02 DESIGN DECISION — ACCEPTED FOR FRESH ARCHITECTURE/SECURITY REVIEW ONLY**  
**Implementation status:** NOT AUTHORIZED; generic contract remains NOT ACCEPTED pending the cross-domain conditions below and Owner-led internal verification.

## 1. Decision scope

This decision resolves D02's internal design position on the five questions in PR #1250. It is limited to the provider-neutral Foundation audit append/read contract and its producer/transaction boundary.

It does not approve a runtime API, schema, migration, identity algorithm, production adapter, database, witness bridge, key custody, permission, retention/export policy, deployment or production behavior. It does not close FND-055, FND-061, FND-074, GAP-06/GAP-07 or W1/#521. Under Owner-approved DEC-GROUP-003, AD-040 external reviewer appointment is not an internal delivery gate; no independent assurance or certification claim is made.

## 2. Current source facts used

The current-main source contract has `RegistryRepository.append_audit(event) -> None` and `list_audit_events` filters by correlation/resource fields, with no typed acknowledgement or exact-event-ID read. The SQLite adapter inserts the supplied event ID but does not own the caller's outer transaction or return a commit receipt. The TIA Foundation sink currently creates a fresh random event ID for each call. These facts are bounded source observations, not proof of production composition or durability.

## 3. D02 decisions

### D02-1 — Stable event identity

**Decision: adopt the source-specific hybrid contract (Alternative C) as the mandatory abstraction.**

Every semantic audit transition MUST have one event identity available before its first append attempt. The identity MUST remain unchanged across retries, process restart, lost acknowledgement and exact-event reconciliation. Different semantic transitions belonging to the same logical invocation MUST have distinct identities.

The producer/source adapter may implement this invariant using either:
- a deterministic, versioned derivation from a stable producer transition key; or
- an opaque identity allocated once and durably stored in a source-owned intent/transition record before append.

The chosen mechanism MUST be documented and proven per producer. A producer MUST NOT generate a fresh random event ID on each append retry. Correlation ID, task ID, attempt ID or logical invocation key alone MUST NOT be treated as the Foundation event ID where one invocation can emit multiple transitions.

**Not decided here:** canonical encoding, hash/UUID algorithm, namespace/version format, collision parameters, preimage fields or persisted intent schema. Those require the D04 field disposition and D05 source/actor/effect mapping, then fresh Architecture/Security review.

### D02-2 — Immutable event equality

**Decision: use a versioned canonical immutable representation with full-content equality as the acceptance condition.**

For one event ID:
- same version and same canonical immutable content = idempotent confirmation of the original event;
- different immutable content = hard conflict; never overwrite, mutate or accept as a duplicate;
- an optional fingerprint may accelerate lookup, but fingerprint equality alone is not sufficient to accept a duplicate or prove commit.

The canonical immutable field set MUST include every persisted event field that affects meaning or provenance, unless a field is explicitly versioned as non-identity metadata by an approved decision. The initial inventory must cover actor, action, resource type/ID, exact scope, outcome, reason representation, occurrence time and correlation. D04 must approve the final allowlist, minimization, grammar and bounds before implementation. No raw payload, secret, unrestricted free text or unapproved reason/digest is authorized.

### D02-3 — Append acknowledgement

**Decision: adopt a staged unit-of-work receipt as the shared-transaction default (Alternative B), with a repository-owned convenience operation permitted for standalone writes.**

The semantic outcomes are:
- `COMMITTED`: the actual transaction owner has confirmed commit of this exact event identity and immutable content, and the acknowledgement is bound to that identity/content;
- `REJECTED`: authoritative source evidence proves this event was not committed and cannot later appear from that attempt (for example, validation rejected before write or rollback conclusively completed);
- `UNKNOWN`: commit may have occurred, the acknowledgement was lost, transaction ownership is unclear, or the source cannot establish either of the other outcomes.

An inner append joined to an outer unit of work MUST return only a staged receipt; it MUST NOT report `COMMITTED`. The outer transaction owner resolves the final outcome after commit/rollback. A timeout, connection loss, process interruption or exception during a possible commit MUST remain `UNKNOWN`, not be converted to `REJECTED`. No downstream effect that depends on confirmed audit commit may proceed on `UNKNOWN`.

A standalone repository-owned operation may wrap the same lifecycle and return a final outcome only after it owns and resolves the transaction. It MUST reject or explicitly declare incompatible caller-owned transaction participation; it may not silently commit another caller's work.

### D02-4 — Exact-event read-back

**Decision: adopt a dedicated exact-event confirmation contract with four outcomes.**

| Outcome | Required meaning |
|---|---|
| `FOUND_MATCH` | Exact event identity exists in the declared source/stream and all approved immutable content matches. |
| `FOUND_CONFLICT` | The identity exists but immutable content differs; stop and quarantine the mismatch for investigation. |
| `NOT_FOUND_COMPLETE` | The authoritative source proves absence within a declared consistency and completeness boundary. |
| `UNKNOWN` | Source unavailable, read is stale/partial, consistency is insufficient, scope/stream cannot be proven, or completeness is otherwise unknown. |

A correlation/resource-filtered history query is not exact-event read-back. Empty results from a cache, replica, incomplete page or unpinned history query MUST be `UNKNOWN`, not `NOT_FOUND_COMPLETE`. A same-ID retry may be considered only after `NOT_FOUND_COMPLETE` and only under the approved producer idempotency and transaction rules. `FOUND_CONFLICT` is never retry permission.

Exact-event confirmation is separate from full-history enumeration, witness/anchor verification and independent durability.

### D02-5 — Transaction ownership

**Decision: transaction ownership MUST be explicit in the unit-of-work contract.**

The append operation records a staged event within the active unit of work. The unit-of-work owner alone resolves commit/rollback and final acknowledgement. The receipt MUST identify the event/immutable version it refers to and MUST make it impossible for a caller to mistake a staged append for a committed event.

Repository-owned standalone append is a convenience wrapper over this contract. Shared transaction composition, nested savepoint semantics and external-source boundaries must be declared by each adapter; no cross-store atomicity may be inferred from a shared Python context or from SQLite-only tests.

## 4. Required cross-domain conditions

| Gate | Required input before implementation |
|---|---|
| D04 | Final versioned immutable-field allowlist; minimization/provenance; permitted identity inputs; field grammar/byte bounds; reason/digest treatment; retention and authorized read/export rules. PR #1252 is a bounded input only and remains Draft/open. |
| D05 | Exact producer/action/effect and source/stream mapping; actor/principal/worker/role/employee distinctions; exact scope provenance; witness eligibility. D05-W1-FND061-001 is bounded to EC-08 and does not complete the census. |
| D01 | Exact invocation-ledger transition/read-back proof; UNKNOWN incident ownership, escalation, same-identity reconciliation, quarantine and operator recovery. PR #1253 is a bounded input only and remains Draft/open. |
| Architecture/Security | Fresh Owner-led internal Architecture/Security review of this reconciled D02 decision, including identity collision, immutable equality/versioning, source/stream isolation, transaction ownership, commit ambiguity, exact-read consistency, replay, scope and common-mode failure assumptions. Existing REVIEWED-WITH-BLOCKERS remains valid for its earlier broader scope and is not acceptance of this exact decision. |
| Owner-led internal verification | The assistant performs documented source review, adversarial analysis, test design/execution and integration checks; the Owner retains final acceptance and reserved authority. This is not independent certification. |

PR #1250's D02 request, PR #1249's current-main source revalidation, PR #1252's D04 input and PR #1253's D01 input remain their respective artifacts. This decision does not edit or supersede their branches.

## 5. Minimum conformance evidence required after review

The implementation proposal must include deterministic tests for:
1. same identity/same immutable content duplicate confirmation;
2. same identity/different content conflict with no overwrite;
3. append rejection before write, append-then-error, commit success with lost acknowledgement and confirmed rollback;
4. process restart and same-identity reconciliation;
5. nested append remains staged until outer commit; outer rollback cannot yield `COMMITTED`;
6. exact read-back match, conflict, complete absence and unknown;
7. stale/partial history never proves absence;
8. start-event UNKNOWN blocks adapter entry; terminal-event UNKNOWN after adapter entry blocks replay;
9. source/stream, actor, scope, correlation, attempt and immutable content remain bound to the approved mapping;
10. safe error semantics without raw exception, secret or payload leakage;
11. concurrent same-ID appends resolve to one immutable event;
12. adapter conformance and recovery behavior are tested separately from SQLite reference behavior.

Passing SQLite reference tests does not prove independent audit durability, production adapter conformance, production recovery, external witness anchoring or AD-040.

## 6. D02 disposition and next action

D02 selects the contract semantics above and submits them for fresh Architecture/Security review. D02 does **not** declare the cross-domain contract accepted, because D04/D01 records remain Draft/open, D05 coverage remains bounded, and Architecture/Security has not issued a fresh disposition on this exact decision.

After the independent review and required D04/D05/D01 synchronization, D02 may prepare a bounded implementation proposal and test plan. Runtime implementation remains prohibited until those gates are satisfied.

**Phase status unchanged:** W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED. TIA production integration remains after accepted W7.
