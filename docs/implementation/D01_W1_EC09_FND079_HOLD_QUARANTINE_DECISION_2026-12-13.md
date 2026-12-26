# D01-W1-EC09-003 — FND-079 PostgreSQL model-usage relay hold/quarantine disposition

**Date:** 2026-12-13  
**Source:** `PostgreSQLModelUsageAuditOutboxRelay` / FND-079  
**Status:** ACCEPT-WITH-BOUNDS — operational disposition only  
**Authority:** Temporary D01 functional decision-surrogate under DEC-AUTH-001/002, DEC-W1-001 and the Owner's TIA-DEC-2026-12-10-01 execution delegation.  
**Related:** D01 draft operational state model; D02 R1/R2/R3/R5; D04-W1-EC09-003; D05-W1-ROW-002; ARCHSEC-W1-EC09-003/004.

## 1. Decision

For FND-079 only, a Foundation relay outcome that is UNKNOWN or an immutable identity/content conflict must be handled as a durable operational hold for the exact source outbox record. It must not be treated as successful delivery, a definitive rejection, or permission for a blind mutation retry.

The approved operational disposition is:

1. Preserve the original outbox ID, source event ID, reservation ID, frozen Foundation actor, exact Business scope, and immutable event reconstruction inputs.
2. Preserve the source row as not delivered.
3. Exclude the held record from ordinary relay scheduling until a separately approved same-identity reconciliation process resolves it.
4. Do not create a new outbox/event identity, rewrite the Foundation event, mutate the source lifecycle event, or replay a model/provider invocation.
5. Preserve a bounded machine-readable hold code and first-observed time; do not store raw exception text, provider payload, prompts, tokens, costs, secrets, or unrestricted free text in the hold record.
6. Keep the hold limited to the exact outbox/event identity and its reservation/resource. Do not block unrelated Business records, reservations, providers or other event streams absent evidence of wider impact.

## 2. Hold vs. integrity conflict

The operational classification is:

| Observed condition | D01 posture | Required behavior |
|---|---|---|
| Destination append/read-back may have committed, but authoritative exact confirmation is unavailable or incomplete | UNKNOWN / HOLD | Preserve same identity; stop ordinary relay attempts; allow only a future read-only reconciliation path |
| Same Foundation event ID exists with different immutable content, or duplicate/contradictory identity evidence | INTEGRITY CONFLICT / QUARANTINE | Preserve conflict; stop all automatic relay/retry; require separate authorized investigation |
| Exact immutable event is authoritatively confirmed | Destination COMMITTED | Source ACK may proceed only under the accepted D02 transaction/receipt contract |
| Destination proves the exact event was not committed | REJECTED | Keep source not delivered and held under a bounded rejection code; no automatic retry. Same-identity retry eligibility requires a separately reviewed resolution |

The current resource-filtered `list_audit_events` API has no completeness assertion. An empty result is therefore UNKNOWN, not proof of absence. The current relay's conflict exception leaves the source record pending but does not persist a quarantine posture; repeated scheduler polling may revisit it. Deterministic pre-write REJECTED is also held rather than automatically retried. This decision closes that operational ambiguity at the policy level, not yet in runtime.

## 3. Runtime implementation boundary

The preferred bounded implementation is a source-outbox state extension for FND-079 only:
- retain `PENDING` for ordinary eligible delivery;
- retain `DELIVERED` for exact confirmed Foundation delivery;
- add a durable `QUARANTINED`/held state for UNKNOWN, integrity-conflict and deterministic pre-write REJECTED records;
- persist a closed hold-code enum and first-observed timestamp;
- ensure ordinary `pending()` selection excludes held records and that a relay call against a held ID fails closed;
- expose held counts/identities through a read-only operational snapshot/list surface;
- do not add a release, replay, overwrite, or direct database repair operation in this increment.

The exact state name, SQL migration, indexes, API shape and typed D02 result remain subject to D02 and Architecture/Security technical approval. This D01 decision does not itself authorize a schema migration or implementation before those technical reviews.

## 4. Resolution and release

No automatic release is authorized. A future resolution path must:
- perform read-only lookup using the original Foundation event ID and exact immutable content;
- distinguish exact match, definitive complete absence, conflict and UNKNOWN/incomplete;
- preserve the evidence and original hold code/time;
- revalidate exact Business scope and authenticated operator authority;
- require a separate reviewed resolution decision for integrity conflict;
- permit source ACK only after D02 proves destination COMMITTED;
- never release merely because an incident was opened, a notification was created, time elapsed, or a retry count was reached.

No replay of the original commercial/model invocation is authorized. A same-identity audit append retry is distinct from rerunning the model invocation and remains governed by D02.

## 5. Incident and notification boundary

This decision does not create incidents, assign coordinators, page staff, send email/SMS, create notification inbox records, or claim a human response. The current trusted incident/notification creation gaps remain open. The held source row is a technical control record, not an incident-management substitute.

If an incident workflow is later implemented, it must use a trusted exact-scope application boundary and separate local creation from delivery/acknowledgement. No low-level registry or inbox writes are authorized as a workaround.

## 6. Separation of duties and reserved decisions

This bounded D01 disposition does not appoint human operators/reviewers, create roles or grants, set severity/SLA/retry/retention/RTO/RPO values, or authorize restore. Owner-reserved trust, retention, restore, production activation and material-risk decisions remain reserved.

The temporary D01 surrogate decision is internal and does not constitute independent assurance. Under DEC-GROUP-003, external AD-040 reviewer appointment/report is not an internal delivery prerequisite; Owner-led verification and formal W1 acceptance remain required. Technical witness/recovery failure-domain conditions are not waived.

## 7. Acceptance evidence required before runtime

Before implementing this source-specific hold:
1. D02 must approve the typed destination outcome and transaction ownership boundary.
2. Architecture/Security must challenge the exact-event lookup, failure modes, hold-code minimization, restart behavior and release boundary.
3. Tests must prove UNKNOWN and conflict never produce source ACK; held records are excluded from ordinary scheduling; restart preserves hold; no automatic release occurs; unrelated Business/reservation records remain eligible.
4. The source event/outbox preimage and actor/scope binding must remain stable across restart.
5. No production durability or witness coverage may be claimed from reference tests.

## 8. Non-authorization and phase status

This decision does not accept global D02 R1/R2/R3/R5, close D05 producer coverage, establish witness durability, authorize a production database/provider, enable paid usage, dispatch or external outreach, deploy, or accept W1.

W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.


## 9. D02 implementation prerequisite satisfied for bounded non-production work — 2026-12-26

The source-specific D02/D04 typed append decision is recorded in docs/implementation/D02_D04_W1_EC09_FND079_TYPED_APPEND_DECISION_2026-12-26.md. This satisfies the D02 decision prerequisite in Section 7 for the bounded non-production FND-079 typed-relay implementation, subject to exact-head tests and the existing internal Architecture/Security challenge conditions. The D01 hold/quarantine behavior in this document remains unchanged: UNKNOWN, incomplete read-back and deterministic rejection remain held; conflicts remain quarantined; held records are excluded from ordinary scheduling; no automatic release, blind retry, invocation replay, incident claim or production durability claim is authorized.


### 9.1 Action-level scope

The D02 prerequisite is satisfied only for the two D05 FOUNDATION_ONLY actions reservation_created and released_before_invocation. invocation_counted and invocation_outcome_uncertain remain PENDING under D05 WITNESS_REQUIRED and are not eligible for the Foundation-only relay; this D01 hold/quarantine decision does not authorize their release or ACK.
