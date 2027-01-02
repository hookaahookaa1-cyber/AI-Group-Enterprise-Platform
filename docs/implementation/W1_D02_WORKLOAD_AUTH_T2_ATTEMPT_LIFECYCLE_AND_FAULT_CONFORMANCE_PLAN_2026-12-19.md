# W1 D02 — Workload Authentication T2 Attempt Lifecycle and Fault-Conformance Plan

**Date:** 2026-12-19  
**Status:** DESIGN WORKSHEET — PROPOSED SEQUENCE; NOT A CONTRACT OR IMPLEMENTATION AUTHORIZATION  
**Related:** PR #1750; PR #1756 §§13–16; W1/#521; DB2-L/#1358; DEC-GROUP-003  
**Baseline:** source behavior reconciled against `main` at `4ff6037e098066cb88e7411752ecf507cbccf4a2`; replay-boundary facts rechecked against current source during preparation.

> This worksheet advances only the T2 design analysis. It does not select R1/R2, approve a linkage field, define operational policy, or authorize source/schema/API/test/runtime changes.

## 1. Controlling constraints

1. The caller-known opaque attempt handle must exist before replay side effects. The request envelope bound to it is immutable.
2. Replay consumption remains an independently committed adapter-owned operation. Both SQLite reference and PostgreSQL adapters require an idle connection and own the cleanup + unique-insert commit/rollback.
3. If replay commit acknowledgement is lost, the replay decision and attempt reference must already have been persisted atomically in that same replay transaction. A later attempt-table write cannot close the crash window.
4. Session + success audit currently participate in a repository Unit-of-Work; the exact outer commit owner must be verified in each real composition. Do not infer production atomicity from test composition.
5. Denial audit currently uses legacy append in the workload producer; typed append/read-back is not wired there.
6. An unresolved attempt must not become “not found” merely because a replay marker expired or was cleaned up.
7. No raw credential, bearer token, JTI, claims, digest, HMAC, deterministic credential-derived key or new correlation field is approved by this worksheet.
8. D01 UNKNOWN hold/release operations, D04 records lifecycle, D05 action/actor/resource/scope mapping, and Architecture/Security review remain prerequisites.

## 2. Logical attempt record — minimum conceptual state

The following is a state-machine vocabulary for review, not a proposed physical schema. It intentionally avoids prescribing column names or persisted metadata.

| Logical state | Meaning | Permitted next states | Recovery interpretation |
|---|---|---|---|
| REGISTERED | Caller-known handle and immutable request envelope durably registered before credential side effects | VERIFYING, CONFLICT | Registration acknowledgement loss is resolved by exact handle lookup and full immutable-envelope equality |
| VERIFYING | One fenced invocation owns the verification/replay progression | REPLAY_CONSUMED, VERIFICATION_REJECTED, UNKNOWN, CONFLICT | Concurrent invocation cannot independently advance the same attempt |
| VERIFICATION_REJECTED | Credential verification or trusted binding failed before replay consumption | REJECTED, UNKNOWN | Stable semantic failure identity and approved denial record required; exact classification follows D05 |
| REPLAY_CONSUMED | Replay adapter committed this replay decision bound to this attempt | PRINCIPAL_REJECTED, ASSIGNMENT_REJECTED, SUCCEEDED, UNKNOWN | Never re-submit credential; resume only from durable state and exact replay binding |
| PRINCIPAL_REJECTED | Verified credential resolves to an inactive, missing or non-virtual principal under the accepted policy | REJECTED, UNKNOWN | Denial event + terminal attempt outcome require one explicit outcome transaction |
| ASSIGNMENT_REJECTED | Principal exists but exact active role/scope authorization is absent | REJECTED, UNKNOWN | Denial event + terminal attempt outcome require one explicit outcome transaction |
| SUCCEEDED | Session and success event, plus minimum recoverable session reference, committed under the approved outcome boundary | SUCCEEDED | Same-attempt recovery must revalidate current authorization and issue a fresh context |
| REJECTED | A known terminal denial outcome is durably committed | REJECTED | Return the same bounded denial classification; do not retry credential |
| UNKNOWN | A durable boundary may have committed but authoritative evidence is incomplete/unavailable | UNKNOWN, REJECTED, SUCCEEDED, CONFLICT only after authoritative reconciliation | Hold exact attempt; no blind retry and no automatic release |
| CONFLICT | Handle reused with changed immutable request, replay identity conflict, or contradictory durable content | CONFLICT | Fail closed; do not disclose another attempt's existence or protected replay identity |

State transitions must be monotonic with respect to durable evidence. A later read may refine UNKNOWN only when the authoritative source proves the exact committed outcome. A timeout, expired row, filtered history result, replica lag or unavailable source cannot refine UNKNOWN to absence.

## 3. Proposed T2 sequence and commit boundaries

### B0 — attempt registration

- Caller generates or otherwise possesses the opaque attempt handle before calling Foundation; exact handle-generation authority and format remain D02/Architecture-Security decisions.
- Register the handle against a canonical, minimized immutable request envelope before credential verification/replay side effects.
- Registration write and handle lookup need their own explicit transaction owner and typed acknowledgement contract.
- On registration commit-ack loss, the caller queries by the same handle. Exact envelope match resumes; different content is CONFLICT; unavailable/incomplete lookup is UNKNOWN.
- Do not create a replacement handle after uncertain registration.

### B1 — verification and replay consume

- Verify the credential through the existing provider-neutral boundary.
- If verification fails before replay, record the appropriate source-specific failure without inventing a credential identifier or exposing claims.
- For a verified replay identity, invoke the replay adapter exactly once for the attempt.
- The replay uniqueness decision and attempt binding must commit atomically within the replay adapter's existing independent transaction.
- Replay result must distinguish, internally and without disclosure:
  - consumed by this attempt;
  - already consumed by another attempt;
  - authoritatively not consumed;
  - unknown/incomplete.
- If the replay commit acknowledgement is lost, query the authoritative replay binding using the attempt handle. Never retry the credential to discover whether the first consume committed.
- If the attempt-to-replay binding cannot be made atomic without changing the accepted adapter contract, stop at UNKNOWN and return to D02/Owner; do not implement a later-write workaround.

### B2 — post-replay principal and assignment decision

- Resolve the principal and exact role/scope assignment only after replay has durably committed, preserving current ordering.
- Principal denial and assignment denial remain separate semantic actions and D05 mappings.
- Exact scope comparison must use authoritative structured identifiers and parent-child consistency. Null descendants are not implicit wildcards.
- A crash after replay commit but before decision persistence leaves the attempt incomplete/UNKNOWN; a restart resumes by handle without re-consuming the credential.

### B3 — denial outcome

- The semantic denial event identity must be stable before its append attempt and distinct from attempt, invocation and replay identities.
- Denial event content must use the approved per-action immutable envelope; actor/resource/scope are not inferred from the attempt handle.
- The attempt terminal denial classification and audit append should share one explicitly owned outcome transaction where the actual source topology permits.
- The caller must preserve the primary denial classification even when evidence persistence fails, but the exact public response/hold behavior is a D01/D02 decision and is not selected here.
- Commit-ack loss is resolved by same-attempt and same-event exact read-back. Conflicting content or incomplete evidence remains CONFLICT/UNKNOWN.

### B4 — success outcome

- The success event identity is stable before append and distinct from the attempt and session identifiers.
- Session creation, success event and minimum session reference on the attempt must commit within one explicitly owned outcome boundary where the source topology permits.
- A caller that loses the commit acknowledgement must recover by attempt handle, not by a session ID it never received.
- Recovery rechecks current principal status, external identity binding, role, exact scope, expiry, revocation and authorization. It issues a fresh trusted context and fresh CSRF material; it never returns the prior CSRF secret.
- If the source cannot prove the session/event/attempt outcome exactly, status remains UNKNOWN and follows the D01 hold contract.

## 4. Fault-window inventory

| Fault window | Durable facts that may exist | Required same-handle recovery | Forbidden shortcut |
|---|---|---|---|
| Registration commit then lost acknowledgement | Attempt row may exist | Exact handle lookup + immutable-envelope equality | Generate another attempt handle |
| Crash before registration commit | No durable registration may exist, but absence must be proven by authoritative registration source | Retry registration only under an approved idempotent registration contract | Assume absence from unavailable/stale lookup |
| Verification rejected before replay | Attempt registration and verification evidence may exist | Recover the same denial classification and event outcome | Re-verify by creating a new attempt after uncertain write |
| Replay rejected as already consumed | Replay key belongs to another attempt or prior use | Return generic denial without revealing other attempt handle | Search/list other attempts or expose replay key |
| Replay commit then lost acknowledgement | Replay marker and same-transaction attempt binding exist | Exact attempt-to-replay lookup | Re-submit credential |
| Replay commit then process crash before principal lookup | Replay marker/binding exist; no principal decision | Resume post-replay processing from handle and trusted durable state | Treat as fresh attempt |
| Principal/assignment decision then crash before outcome commit | Replay is consumed; no terminal outcome | Re-evaluate under approved idempotent/fenced progression; record one terminal event | Assume denial/success from in-memory branch |
| Denial event/outcome commit then lost acknowledgement | Terminal denial and event may be durable | Exact same-attempt + same-event lookup and immutable equality | Append a new event ID |
| Denial append rejected before commit | Replay may be consumed; no durable denial event | Keep attempt unresolved/held until D01-authorized resolution | Convert audit failure to allow or silently discard |
| Success session/event commit then lost acknowledgement | Session and success event may be durable | Same-attempt lookup; revalidate; issue fresh context | Require unknown session ID or create second session |
| Success transaction rejected before commit | Replay may be consumed; session/event should be absent if atomic outcome UoW is proven | Exact outcome lookup; only retry outcome work under approved fencing/idempotency | Re-consume credential |
| Lookup unavailable, stale, filtered or incomplete | Any prior state may exist | UNKNOWN, retry lookup only under bounded approved policy | Interpret no result as NOT_FOUND_COMPLETE |
| Replay TTL cleanup after unresolved attempt | Replay marker may be gone while attempt remains unresolved | Retained approved attempt/replay witness or UNKNOWN | Treat expired replay absence as proof of non-consumption |
| Restore from backup / partial restore | Replay and attempt evidence may be at different recovery points | Reconcile restore epoch/consistency under approved restore contract | Infer absence across inconsistent restored stores |

## 5. Required identity separation

The design must not overload one identifier for different semantics.

| Identity | Purpose | Lifecycle constraint |
|---|---|---|
| Attempt handle | Caller-known recovery key for one logical authentication attempt | Known before side effects; immutable; namespace-authorized |
| Invocation/fencing token | Distinguishes one executing worker/call from another | Prevents stale concurrent invocation from committing later transitions |
| Replay identity | Internal verified credential replay uniqueness key | Protected; never returned by public status API |
| Semantic event ID | Immutable identity of one denial/success event | Stable before append; unique per semantic action |
| Session ID | Identifies the created authenticated session | Returned only after commit or recovered by attempt handle |
| Transaction/receipt identity | Describes one storage transaction or acknowledgement | Not interchangeable with attempt or event identity |

No identifier derivation, entropy length, namespace field, persistence field or retention value is selected here.

## 6. Proposed acceptance test matrix

Tests below are design requirements, not tests executed by this worksheet.

| ID | Adapter/surface | Scenario | Required assertion |
|---|---|---|---|
| T2-01 | SQLite reference + PostgreSQL | Registration commit-ack loss | Same handle resolves exact immutable envelope; no duplicate attempt |
| T2-02 | Both | Same handle, changed role/scope/request | CONFLICT; no side effect |
| T2-03 | Both | Concurrent same-handle invocation | One fenced progression; at most one replay consume and one semantic outcome |
| T2-04 | Both | Different handles, same replay key | Exactly one consume succeeds; loser receives generic conflict/denial without other handle disclosure |
| T2-05 | Both | Replay commit-ack loss | Same-transaction attempt binding resolves consumed-by-this-attempt |
| T2-06 | Both | Crash immediately after replay commit | Restart resumes without credential resubmission |
| T2-07 | Both | Crash after replay before principal resolution | Attempt remains incomplete, not false denial/success |
| T2-08 | Both | Principal denial outcome commit-ack loss | One stable principal-denial event; same-attempt recovery |
| T2-09 | Both | Assignment denial outcome commit-ack loss | One stable assignment-denial event; exact scope preserved |
| T2-10 | Both | Success session/event commit-ack loss | One session and one success event; recover by attempt handle |
| T2-11 | Both | Stale invocation attempts terminal commit after lease/fence change | Stale writer rejected; no duplicate or contradictory outcome |
| T2-12 | Both | Replay TTL elapses while attempt UNKNOWN | No false NOT_FOUND_COMPLETE; unresolved witness retained or UNKNOWN |
| T2-13 | Both | Replay cleanup runs while attempt is unresolved | Cleanup cannot erase required recovery evidence |
| T2-14 | Both | Lookup unavailable/stale/filtered | UNKNOWN, never authoritative absence |
| T2-15 | Both | Same event ID with changed immutable content | CONFLICT; no overwrite |
| T2-16 | Both | Exact event lookup returns incomplete evidence | UNKNOWN; do not substitute filtered history |
| T2-17 | Both | Cross-tenant/namespace attempt-handle probe | No disclosure and no cross-namespace recovery |
| T2-18 | Both | Restore with replay/attempt stores at different points | Explicit UNKNOWN/reconciliation; no fabricated terminal result |
| T2-19 | Both | Credential data leakage scan | No raw token, claims, JTI, digest/HMAC or unapproved linkage in rows/logs/traces/errors |
| T2-20 | Producer integration | Denial evidence append rejected | Denial never becomes allow; hold/error precedence follows accepted D01 contract |
| T2-21 | Producer integration | Success recovery after current role/scope revoked | No stale authorization; no old CSRF material returned |
| T2-22 | Producer integration | Retry after terminal denial/success | Same terminal result; no new event/session |
| T2-23 | Both | Primary vs replica or incomplete enumeration | Only authoritative consistency boundary can prove absence |
| T2-24 | Both | Attempt/replay retention and legal hold interaction | No expiry cleanup while unresolved/held; approved deletion behavior only |

Every adapter test must assert connection transaction status and ownership after success, rejection, injected commit-ack loss and exception. Process-loss tests must terminate/restart across the actual durable boundary; raising an exception after a context manager exits is not a substitute for process-loss coverage.

## 7. Retention and authoritative absence

Replay anti-reuse expiry and attempt recovery retention are separate policy clocks.

- Replay expiry may permit deletion of a replay-prevention marker under the existing replay policy.
- It must not erase the only proof needed to resolve an unresolved attempt.
- A compact post-expiry binding or separate retained attempt witness is a D04 decision; neither is selected.
- Retention must cover unresolved/UNKNOWN holds, backup and restore, legal hold, deletion, access history and incident evidence.
- NOT_FOUND_COMPLETE is valid only when the authoritative source can prove completeness for the exact handle/replay pair and relevant retention epoch.
- Absence after TTL, cleanup, restore gap, replica lag, filtered listing or unavailable source is UNKNOWN, not absence.
- A hold cannot expire or be released solely because TTL elapsed or a row disappeared. D01 must define the authorized release evidence and authority.

## 8. Unresolved decisions and owners

| Decision | Required owner/review | Current status |
|---|---|---|
| Caller-known handle contract, canonical envelope, fencing and state transition semantics | D02 + Architecture/Security | OPEN |
| R1 replay-row reference vs R2 same-transaction companion binding | D02 + D04 + Owner where reserved | UNSELECTED |
| Replay result and exact completeness semantics | D02 + Architecture/Security | OPEN |
| Per-action actor/resource/scope and null-descendant grant semantics | D05 + D02 | OPEN |
| Minimum stored fields, sensitivity, retention, legal hold, deletion, restore and access/export | D04 + D05/Legal; Owner reserved matters | OPEN |
| UNKNOWN hold/incident/notification owner, channel, delivery, release and unavailable-channel behavior | D01 + Architecture/Security | OPEN |
| Typed append/read-back producer integration and transaction owner | D02 + Architecture/Security | OPEN |
| Denial precedence and same-attempt session recovery | D01/D02 + Architecture/Security | OPEN |
| Formal W1/phase acceptance | Owner/governed gate | OPEN |

## 9. Disposition and authorization boundary

**Finding:** T2 is a candidate protocol family that preserves the accepted independent replay commit boundary, but it is not yet implementable safely. Its critical unresolved element is an approved same-transaction replay-to-attempt binding, followed by exact recovery at every later durable boundary.

**Next review sequence:** D02 selects the logical attempt/replay contract; D04 approves the minimum linkage and lifecycle; D05 finalizes source action/actor/resource/scope; D01 defines operational UNKNOWN hold/release; Architecture/Security challenges the integrated contract and tests; only then may a bounded implementation proposal be prepared for Owner/governed authorization.

**Non-authorization:** this is documentation-only. No source, tests, schema, migration, API, permissions, credentials, provider, replay/session/audit behavior, incident/quarantine, notification, retention, runtime, deployment or production behavior changed or was authorized. No tests were run for this worksheet. WA-01/WA-02/WA-04/WA-06/WA-07/WA-08/WA-09/WA-10/WA-11/WA-12 remain open or blocked as recorded in PR #1756; WA-13 remains prepared, not accepted. W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.


**Owner decision:** R2 is selected for B1: create/retain the companion replay-to-attempt binding atomically with replay consumption. The attempt handle must be caller-known before the first side effect and stable across retry/restart. This does not finalize the logical attempt record's field set or retention policy; D04/D02/D05/D01 and Architecture/Security dependencies remain open.



## Owner decision — R2 selected (20 December 2026)

**Owner decision: APPROVED.** Select R2, a separate companion replay-to-attempt binding relation, rather than adding an attempt reference to the existing replay row (R1). The companion relation and replay-consumption marker must be committed atomically in the same replay-consumption transaction. This preserves the existing replay-table contract and avoids expanding its immutable v1 column shape.

This selection closes the R1-versus-R2 design choice only. It does not approve concrete column names/types, indexes, retention periods, deletion/legal-hold rules, backup/restore policy, reader permissions, export, production migration or deployment. D04 must approve minimum fields, classification and lifecycle; D02 must complete typed consume/read-back/completeness semantics; D05 must finalize actor/resource/scope mapping; D01 must define UNKNOWN hold and release operations; Architecture/Security must review isolation, enumeration, transaction ownership and recovery threats.

Replay anti-reuse expiry and attempt/recovery evidence retention remain separate clocks. Expiry or cleanup of the replay marker must not erase the only evidence needed to reconcile an unresolved attempt. Missing or incomplete evidence is UNKNOWN, never proof of non-consumption. No blind credential replay is allowed after UNKNOWN.

Implementation is not authorized by this decision record alone. Prepare the bounded schema/adapter/test proposal only after the named dependencies are resolved and reviewed. No production activation is implied.
