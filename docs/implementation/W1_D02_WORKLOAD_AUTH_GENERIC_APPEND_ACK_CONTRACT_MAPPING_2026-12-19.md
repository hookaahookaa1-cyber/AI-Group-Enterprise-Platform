# W1 D02 — Workload Authentication Mapping to the Generic Append/Acknowledgement Contract

**Date:** 2026-12-19  
**Status:** SOURCE-RECONCILIATION WORKSHEET — NO NEW CONTRACT OR IMPLEMENTATION AUTHORIZATION  
**Related:** PR #1750; PR #1756 §§13–17 and T2 companion; W1/#521; DB2-L/#1358  
**Controlling design input:** `W1_D02_FOUNDATION_APPEND_ACK_INTERNAL_DECISION_2026-12-09.md` on current `main`.

> This worksheet maps the workload-authentication proposal onto the existing generic D02 semantics. It does not amend that decision, accept its cross-domain conditions, select R1/R2, or authorize producer/schema/API/runtime changes.

## 1. Executive finding

The generic Foundation append/acknowledgement decision already defines the semantic contract for event identity, immutable equality, transaction ownership, append outcomes and exact-event read-back. Workload authentication must instantiate those semantics; it must not invent a parallel receipt vocabulary or treat an attempt-status lookup as an audit-event lookup.

The remaining workload-specific gap is not the absence of generic receipt semantics. It is that `FoundationApplication.authenticate_virtual_agent()` still uses legacy `append_audit()`, creates fresh event IDs inside the call, and has no stable caller-known attempt/recovery handle. The independent replay commit also has no approved same-transaction binding to that handle.

The generic D02 decision is **accepted for fresh Architecture/Security review only**. It explicitly leaves implementation and cross-domain acceptance conditional on D04, D05, D01 and fresh Architecture/Security review. This worksheet preserves that disposition.

## 2. Canonical vocabulary — do not conflate the layers

| Layer | Canonical outcomes / identity | What it proves | What it does not prove |
|---|---|---|---|
| Logical authentication attempt | Attempt handle; REGISTERED / VERIFYING / REPLAY_CONSUMED / terminal / UNKNOWN / CONFLICT (candidate vocabulary) | Progress and recovery of one caller-known authentication operation, if an approved attempt store exists | Audit event commit, replay consumption by itself, complete audit history |
| Replay consume | CONSUMED_BY_THIS_ATTEMPT / ALREADY_CONSUMED_OTHER_ATTEMPT / NOT_CONSUMED_COMPLETE / UNKNOWN_INCOMPLETE (candidate port outcomes) | Whether the independently committed replay decision is bound to this attempt | Denial/success classification, audit append, session creation |
| Audit append receipt | COMMITTED / REJECTED / UNKNOWN; inner shared-UoW append may only be STAGED | Transaction-owner resolution for one exact event identity and immutable content | Authentication-attempt terminality, replay state, full-history completeness |
| Exact audit-event read-back | FOUND_MATCH / FOUND_CONFLICT / NOT_FOUND_COMPLETE / UNKNOWN | Exact event identity/content status in a declared source/stream and completeness boundary | Attempt-to-event association unless separately persisted; GAP-07 full-history enumeration |
| Full-history enumeration / witness | GAP-07 enumeration and independent witness/anchor proof | Completeness/coverage under its own accepted contract | A substitute for exact-event read-back or attempt-status recovery |

These are separate namespaces and state machines. A single aggregate status must not conceal disagreement among them.

## 3. Mapping generic D02 requirements to workload authentication

### 3.1 Stable semantic event identity

Generic D02 requires each semantic transition to have an event identity before its first append attempt, stable across retry, process restart and lost acknowledgement. Different semantic transitions in one invocation require distinct IDs.

Workload-auth consequence:
- The three existing denial actions and the success action remain separate semantic events.
- A fresh UUID generated only inside the current authentication call is insufficient for process-loss recovery.
- The attempt handle is not automatically the event ID. One attempt can produce a verification failure, principal denial, assignment denial or success event, and those are distinct action identities.
- Generic D02 permits a producer-specific deterministic/versioned derivation or an opaque ID durably allocated once in a source-owned intent/transition record. The workload-specific mechanism remains unselected pending D04/D05 and fresh Architecture/Security review.
- No raw credential, JTI, claims, digest, HMAC or deterministic credential-derived key is approved by this worksheet.

### 3.2 Immutable event equality

Generic D02 requires versioned canonical immutable content and full-content equality. A fingerprint is only an accelerator; fingerprint equality alone cannot accept a duplicate or prove commit.

For workload authentication, the eventual immutable envelope must bind the accepted action, actor, resource type/ID, exact scope, outcome, bounded reason representation, occurrence time and approved correlation references. D05 must finalize action/actor/resource/scope mapping; D04 must approve the field allowlist, minimization, grammar and bounds.

The attempt request envelope and the event immutable envelope are not interchangeable. Reusing an attempt handle with changed role/scope/request is an attempt conflict; reusing an event ID with changed event content is an event conflict.

### 3.3 Append receipt and transaction owner

Generic D02 semantics apply without renaming:

- **STAGED:** an append joined to a caller-owned UoW has staged the event only. It is not COMMITTED.
- **COMMITTED:** the actual transaction owner has confirmed commit of this exact event identity and immutable content.
- **REJECTED:** authoritative evidence proves this event was not committed and cannot later appear from that attempt.
- **UNKNOWN:** commit may have occurred, acknowledgement was lost, transaction ownership is unclear, or the source cannot establish the other outcomes.

The workload producer must not infer COMMITTED from a successful inner append call, context-manager exit that is not the actual owner, or a test fixture's connection composition. The actual outer owner must resolve the result.

A timeout/connection loss/process interruption during possible commit is UNKNOWN, not REJECTED. The caller must not proceed with a dependent effect on UNKNOWN. The exact caller-visible denial/hold behavior is still D01/D02 work.

### 3.4 Exact-event read-back

Use the generic D02 names and meanings:

- FOUND_MATCH — exact event ID and all approved immutable content match.
- FOUND_CONFLICT — same ID exists with different immutable content; hard conflict, no overwrite.
- NOT_FOUND_COMPLETE — authoritative source proves absence within its declared consistency/completeness boundary.
- UNKNOWN — stale, partial, unavailable, non-primary, filtered, insufficiently scoped or otherwise incomplete evidence.

The earlier workload-auth draft's labels FOUND_EXACT, FOUND_CONFLICT, NOT_FOUND_COMPLETE and UNKNOWN_INCOMPLETE are not a separate contract. For interoperability, map FOUND_EXACT to FOUND_MATCH and UNKNOWN_INCOMPLETE to UNKNOWN. Preserve the generic meanings and do not create synonyms in a future API.

An empty filtered history query, expired replay row, missing attempt record after retention cleanup, or stale replica result cannot be promoted to NOT_FOUND_COMPLETE.

## 4. Workload-specific gaps not solved by generic append D02

| Gap | Current evidence | Required workload-specific decision |
|---|---|---|
| Pre-side-effect attempt handle | Current auth method has no caller-known durable attempt handle | D02 caller/attempt contract; Architecture/Security trust and namespace boundary |
| Replay-to-attempt atomic binding | Replay consume independently commits; no approved attempt reference in that commit | D02 binding shape; D04 minimum field/lifecycle; Owner where schema reserved |
| Producer typed append wiring | Producer calls legacy append_audit() | Bounded implementation proposal only after D02/D04/D05/D01 and review |
| Attempt-to-event relationship | Generic exact-event lookup accepts a known event ID; it does not find an event from an attempt | Approved relationship and exact lookup source; no broad subject search |
| Session recovery | Success session+event may commit while caller loses session ID | Same-attempt recovery contract and fresh authorization checks |
| Denial precedence / UNKNOWN operations | Audit failure may mask primary denial; no accepted workload-auth hold path | D01 operational owner, route, unavailable-channel behavior and release authority |
| Source actor/resource/scope | Existing action mappings need D05 confirmation, including incomplete-context path | D05 exact policy mapping; no null-descendant wildcard assumption |
| Retention and complete history | Replay TTL cleanup is not attempt-recovery retention; GAP-07 is separate | D04 lifecycle and D02 completeness; preserve independent enumeration/witness proof |

## 5. Required event flow without implying one global transaction

The following is a logical dependency map, not a selected physical topology:

1. Establish and durably register the caller-known attempt handle under an approved attempt contract.
2. Verify credential and perform replay consume under the existing independent replay transaction. The replay decision and approved attempt reference must be atomic within that transaction; otherwise the attempt remains unresolved.
3. Resolve principal and exact assignment after replay commit, preserving current ordering.
4. For a denial, allocate/resolve the stable action-specific event ID before append; append under an explicitly owned outcome UoW; resolve final receipt only at its true transaction owner.
5. For success, create session, success event and minimum attempt-to-session reference under the approved outcome boundary. Lost acknowledgement is recovered by attempt handle, never by a session ID the caller never received.
6. At each uncertain boundary, use the exact lookup for that layer. Never substitute replay lookup for event lookup, event lookup for attempt lookup, or filtered history for GAP-07 enumeration.

The independently committed replay boundary remains controlling. T1 (fold replay into the later authentication UoW) is ineligible unless the Owner and relevant Foundation/Architecture authorities explicitly reopen the accepted contract.

## 6. Recovery decision table

| Evidence returned | Attempt interpretation | Event/append interpretation | Safe next step |
|---|---|---|---|
| Attempt exact; replay bound to same attempt; event FOUND_MATCH; terminal state exact | Known terminal result | Exact event confirmed | Return only minimum permitted result after current authorization checks |
| Attempt exact; replay bound; event FOUND_CONFLICT | Attempt exists but evidence conflicts | Hard immutable conflict | Fail closed; D01-authorized incident/hold path |
| Attempt exact; replay bound; event UNKNOWN | Attempt progression known, audit outcome unresolved | UNKNOWN | Preserve hold; exact read retry only under accepted bounded policy |
| Attempt exact; replay result UNKNOWN_INCOMPLETE | Replay commit/binding uncertain | No inference about event | Preserve UNKNOWN; never resubmit credential |
| Attempt lookup NOT_FOUND_COMPLETE but replay evidence may have expired | Attempt absence may be proven only by attempt-store contract | Replay absence not established | Apply only approved registration semantics; never infer replay was not consumed |
| Attempt record absent from stale/filtered/expired source | No authoritative absence | No authoritative absence | UNKNOWN |
| Event FOUND_MATCH but no attempt-event binding exists | Event exists independently | Event confirmed | Do not infer which authentication attempt it belongs to |
| Receipt STAGED while outer UoW remains open | Attempt outcome not terminally committed | Append staged only | Wait for actual owner; do not return COMMITTED |
| Receipt UNKNOWN after possible commit | Attempt outcome may be unresolved | Append UNKNOWN | Same event ID exact read-back; no new event ID |

## 7. Required test mapping

The generic D02 conformance suite and workload-specific T2 suite are cumulative, not substitutes.

| Existing generic D02 case | Workload-auth extension |
|---|---|
| Same event ID + same immutable content | Same attempt/action retry returns one semantic event |
| Same event ID + changed content | Attempt/action mapping cannot overwrite event content |
| Append rejection vs commit-ack loss vs rollback | Principal denial, assignment denial and success each preserve distinct caller/domain outcome |
| Inner append staged; outer commit/rollback resolves final status | Actual workload-auth UoW owner is exercised; STAGED never leaks as COMMITTED |
| Exact lookup match/conflict/complete absence/unknown | Attempt-to-event binding is tested separately from event exact lookup |
| Process restart and same-identity reconciliation | Restart after replay commit, denial commit and success session+event commit; same caller-known attempt handle |
| Concurrent same-ID append | Concurrent same-attempt and different-attempt/same-replay calls; one replay consume and one terminal outcome |
| Stale/partial history cannot prove absence | Replay TTL expiry and GAP-07 enumeration remain distinct; incomplete evidence stays UNKNOWN |
| Source/stream/actor/scope/correlation binding | D05 exact workload-auth mappings, including incomplete-context branch and structured scope |
| Safe error semantics | No raw credential, claims, replay key, unbounded exception or unapproved correlation in logs/status |

No tests are claimed as executed by this worksheet. The 24 T2 cases in the companion plan remain proposed acceptance requirements.

## 8. Decision requests and dependency order

1. **D02:** confirm this vocabulary mapping; specify attempt handle, stable action-event identity, replay binding, receipt transaction owner, exact lookup and completeness semantics. No implementation authorization is implied.
2. **D04:** approve the minimum immutable event/attempt/replay linkage fields, sensitivity, purpose, authorized readers, retention, legal hold, deletion, restore and export.
3. **D05:** finalize the per-action actor/resource/scope envelope and exact grant semantics.
4. **D01:** define UNKNOWN hold/incident owner, queue/channel, delivery failure behavior, release evidence and authority.
5. **Architecture/Security:** fresh adversarial review of the reconciled T2 protocol, transaction ownership, concurrency, tenant isolation, lookup completeness and recovery authorization.
6. **Owner/governed gate:** accept reserved choices and authorize any bounded implementation proposal.

## 9. Disposition

**Finding:** generic D02 supplies the append/acknowledgement vocabulary and rules. Workload authentication must conform to it, but generic D02 does not solve the source-specific attempt/replay binding, producer wiring, denial operations, D04 lifecycle, D05 mappings or session recovery.

**Current status:** this worksheet is documentation-only. It selects no event-ID derivation, R1/R2 binding, schema, API, field, retention, permission, incident process or retry behavior. No source, tests, migrations or runtime behavior changed. No tests were run.

WA-01/WA-02/WA-04/WA-07 remain OPEN; WA-12 remains REVIEWED-WITH-BLOCKERS; WA-13 remains PREPARED, NOT ACCEPTED. PR #1750 and #1756 remain Draft/unmerged. W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.


**Owner decision:** R2 is selected as the workload-auth replay binding shape. Generic append/acknowledgement remains a separate later boundary; R2 does not combine replay consumption with session/audit Unit-of-Work and does not claim a global transaction across stores. Typed exact read-back and attempt-to-event binding remain separate requirements.



## Owner decision — R2 selected (20 December 2026)

**Owner decision: APPROVED.** Select R2, a separate companion replay-to-attempt binding relation, rather than adding an attempt reference to the existing replay row (R1). The companion relation and replay-consumption marker must be committed atomically in the same replay-consumption transaction. This preserves the existing replay-table contract and avoids expanding its immutable v1 column shape.

This selection closes the R1-versus-R2 design choice only. It does not approve concrete column names/types, indexes, retention periods, deletion/legal-hold rules, backup/restore policy, reader permissions, export, production migration or deployment. D04 must approve minimum fields, classification and lifecycle; D02 must complete typed consume/read-back/completeness semantics; D05 must finalize actor/resource/scope mapping; D01 must define UNKNOWN hold and release operations; Architecture/Security must review isolation, enumeration, transaction ownership and recovery threats.

Replay anti-reuse expiry and attempt/recovery evidence retention remain separate clocks. Expiry or cleanup of the replay marker must not erase the only evidence needed to reconcile an unresolved attempt. Missing or incomplete evidence is UNKNOWN, never proof of non-consumption. No blind credential replay is allowed after UNKNOWN.

Implementation is not authorized by this decision record alone. Prepare the bounded schema/adapter/test proposal only after the named dependencies are resolved and reviewed. No production activation is implied.
