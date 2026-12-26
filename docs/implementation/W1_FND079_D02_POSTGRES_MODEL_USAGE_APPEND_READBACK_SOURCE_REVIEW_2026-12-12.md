# W1 FND-079 — D02 PostgreSQL Model-Usage Append/Read-Back Source Review

**Date:** 2026-12-12  
**Baseline:** `main` after PR #1420, merge commit `ce1bbaf3aea964fdcb5252fd776a993fc8cda7ae`  
**Status:** DISPOSITIONED — FND-079 typed append/identity/read-back/restart ACCEPT-WITH-BOUNDS; global D02 remains OPEN  
**Related:** W1/#521; FND-079; D02 R1/R2/R3/R5; D01 UNKNOWN/conflict/quarantine; D04-W1-EC09-003; D05-W1-ROW-002; ARCHSEC-W1-EC09-003  
**Authority:** Prepared under TIA-DEC-2026-12-10-01 delegated technical mandate. This document does not claim D01, D02, Architecture/Security, D05 or Owner approval.

## 1. Executive determination

PR #1420 closes the bounded FND-079 reason representation and exact action/outcome validation. It does **not** close the append acknowledgement, exact read-back completeness, source acknowledgement recovery, or durable conflict/quarantine contract.

The PostgreSQL model-usage relay already has useful reference behaviors:
- deterministic source outbox identity reused as Foundation event ID;
- actor resolution frozen in the source outbox before Foundation append;
- reconstruction of immutable event fields from the persisted source row;
- append-or-confirm before source ACK;
- source ACK in a separate transaction after confirmation;
- retry reuses the same event identity.

The remaining gap is not simply that the relay lacks a boolean. Its positive read-back can confirm an exact event when the repository returns one unique matching immutable record, but the current generic Foundation list API does not provide an authoritative completeness assertion. Therefore an empty filtered list cannot prove absence, and a non-unique/partial result cannot establish the full destination state. A generic exception from append likewise cannot be translated into REJECTED.

**Disposition proposed for D02:** keep FND-079 source-specific append/read-back semantics NOT ACCEPTED until the conditions in Sections 4–7 are decided and tested. No runtime change is authorized by this review.

## 2. Revalidated source behavior after PR #1420

### 2.1 Source-side transaction and identity

`PostgreSQLModelUsageAuditOutboxRelay` reads the persisted model-usage outbox record, validates the exact approved event-type/lifecycle pair, freezes the Foundation actor in a committed source transaction if not already present, and reconstructs the expected Foundation `AuditEvent`.

The source `outbox_id` is the Foundation `event_id`. The expected immutable comparison covers:
- event ID;
- actor ID;
- action;
- resource type and resource ID;
- Business scope key;
- outcome;
- reason;
- occurrence time;
- correlation ID.

The source delivery ACK is written only after append-or-confirm. If ACK fails after destination confirmation, the source remains pending and a retry can reuse the same event identity. This is a useful local protocol; it is not itself proof of destination durability or completeness.

### 2.2 Destination append and confirmation

The relay currently:
1. calls `list_audit_events(resource_type, resource_id)`;
2. filters returned rows by event ID;
3. accepts one exact immutable match;
4. rejects a same-ID/different-content or duplicate match;
5. otherwise attempts `append_audit`;
6. after append exception, performs the same filtered read and accepts only an exact match;
7. performs another exact-match read after append;
8. ACKs the source outbox after confirmation.

The repository protocol exposes `append_audit` returning `None` and `list_audit_events` with filters. It does not expose:
- a typed append/commit receipt;
- a dedicated exact-event lookup;
- a completeness token or pinned snapshot;
- an expected count/high-water mark/cursor proving the read is complete;
- a generic source transaction-owner acknowledgement contract.

A positive exact match is useful evidence for that event. An empty list is not proof that the event is absent when the read has no completeness guarantee. Duplicate detection is also only as strong as the completeness and consistency of the returned read.

## 3. Required outcome semantics

D02 should decide the following closed semantic outcomes for this producer, aligned with the wider W1 vocabulary:

| Outcome | Required evidence | Relay disposition |
|---|---|---|
| `COMMITTED` | Exact event identity and every immutable field are authoritatively confirmed at the destination, or a typed durable receipt binds to that exact event and commit | Source ACK may proceed |
| `REJECTED` | Authoritative evidence proves this exact event was not committed (e.g. validation rejection before mutation, or rollback conclusively completed) | Keep source pending; surface bounded rejection |
| `UNKNOWN` | Append may have committed, read-back is incomplete/unavailable/contradictory, or transaction/acknowledgement outcome cannot be established | Keep source pending; no replacement identity or blind mutation retry |

A transport error, connection loss during commit, process death, generic exception, filtered empty result, or unpinned read must not be classified as REJECTED.

These are destination append outcomes. They do not imply that source ACK, witness, history export, or recovery are committed; each remains a separate evidence boundary.

## 4. D02 decisions required

D02 disposition is requested for the following bounded questions:

**R1 — transaction owner and commit boundary**
- Identify which component owns the Foundation transaction for this call.
- Define when successful return from append is merely staged versus durably committed.
- Define what evidence permits COMMITTED and what exact rollback evidence permits REJECTED.
- Preserve caller-owned transaction semantics; the relay must not commit or roll back a transaction it does not own.

**R2 — typed append acknowledgement**
- Define a versioned closed result carrying at minimum status, exact event ID, immutable-content version/fingerprint, and bounded source/stream identity.
- A commit receipt reference may be included only if its issuer and durability semantics are specified.
- Do not use an untyped `None` return or infer outcome from exception class alone.

**R3 — exact-event read-back and completeness**
- Provide an exact event-ID lookup or equivalent query bound to the destination identity.
- Define whether the result is complete/authoritative, including consistency point, uniqueness semantics and behavior during replication lag.
- Distinguish `FOUND_EXACT`, `FOUND_CONFLICT`, `NOT_FOUND_COMPLETE`, and `UNKNOWN_INCOMPLETE` (names are candidates, not approved enum values).
- A filtered empty list without completeness proof remains UNKNOWN.

**R5 — restart and recovery**
- Define how the source pending record, frozen actor and deterministic event identity survive process/database restart.
- Define recovery after destination commit but before response, after response but before source ACK, and during source ACK commit.
- Preserve exact immutable content; do not rebuild from mutable runtime identity or issue a new event ID.

## 5. D01 operational boundary — separate decision required

D01 owns operational disposition for UNKNOWN and integrity conflict. This technical review does not approve an incident state machine or operational quarantine workflow.

At minimum, D01 must decide:
- whether a FND-079 UNKNOWN destination append holds only the affected outbox record or also a wider exact Business/stream boundary;
- how same-ID/different-content, duplicate matches, and contradictory read-back are preserved and escalated;
- whether retries are read-only reconciliation, controlled same-identity append, or prohibited until an authorized resolution;
- how incident identity, operator ownership, evidence custody and resolution authorization are recorded;
- how repeated scheduler polling avoids silently treating a permanently pending conflict as an ordinary retry.

Until that decision exists, current conflict behavior (raise and leave source pending) must not be represented as durable quarantine or incident handling.

## 6. D04 / D05 / Architecture-Security boundaries

- D04-W1-EC09-003 accepts only the bounded JSON reason representation and existing reference-only field allowlist. It does not approve receipt fields, new identifiers, retention, or a broader disclosure purpose.
- D05-W1-ROW-002 maps FND-079 to the already-approved exact EC-09 model-usage action family. It does not prove producer completeness, runtime composition, actor trust, or witness eligibility.
- ARCHSEC-W1-EC09-003 is an internal challenge reviewed with conditions, not independent certification. Its unresolved D02/D01 failure-domain concerns remain open.
- No new action, resource type, scope, actor class, reason field, or witness eligibility is proposed here.

## 7. Implementation gate and acceptance evidence

No runtime implementation should begin for the above D02 contract until the bounded D02 decisions and the required Architecture/Security challenge are recorded. D01 operational handling must be agreed before adding durable quarantine/incident state.

After those dispositions, one integrated implementation package should include:
1. typed Foundation append acknowledgement with explicit transaction ownership;
2. authoritative exact-event read-back/completeness semantics;
3. source-stable immutable event reconstruction and same-ID recovery;
4. source ACK only after destination COMMITTED;
5. fault injection for pre-write rejection, append-then-error, commit-ack loss, partial/empty read, duplicate exact match, same-ID conflict, source ACK failure, and restart at each boundary;
6. source and destination restart tests using the configured adapters;
7. no false REJECTED classification and no automatic provider/model invocation replay;
8. tests proving the outbox remains pending whenever destination outcome is UNKNOWN.

The implementation must preserve the existing reference-only/non-production boundary unless a separate approved decision changes it.

## 8. Current status

- PR #1420: merged; exact-head CI passed.
- FND-079 D04 reason/action slice: delivered within bounds.
- FND-079 D02 append receipt/read-back/recovery: OPEN / NOT ACCEPTED.
- FND-079 D01 durable quarantine/incident: OPEN / NOT ACCEPTED.
- Global D02 R1/R2/R3/R5: OPEN / DEFERRED.
- W1/#521: OPEN / BLOCKING W2.
- W2–W7: NOT ACCEPTED.

No schema migration, production database selection, provider activation, paid use, external communication, deployment, production cutover, or phase acceptance is authorized or implied.


## 9. Delegated D02/D04 disposition — 2026-12-26

The exact FND-079 source-specific D02 typed append/identity/read-back/restart and D04 typed-envelope placement decisions are recorded in docs/implementation/D02_D04_W1_EC09_FND079_TYPED_APPEND_DECISION_2026-12-26.md and registered in DECISION_REGISTER.md. The implementation target is FoundationAuditEnvelopeV1 + FoundationAuditAppendPort.append/read_exact against the authoritative audit_events store. D01-W1-EC09-003 remains the exact-record UNKNOWN/HOLD and conflict QUARANTINE policy; no automatic release or model/provider invocation replay is introduced. This closes only the FND-079 source-specific design questions; it does not close global D02 R1/R2/R3/R5, W1/#521, independent failure-domain durability or production activation.


### 9.1 D05 witness boundary retained

The typed relay implementation is deliberately limited to the two D05 FOUNDATION_ONLY actions: reservation_created and released_before_invocation. D05-W1-EC09-001 marks invocation_counted and invocation_outcome_uncertain as WITNESS_REQUIRED. Those source rows remain PENDING, are excluded from the Foundation-only relay's pending batch, and are exposed through a read-only witness_required inventory. The Foundation-only adapter refuses direct relay attempts for those actions before actor resolution or append. No EC-10 witness coverage is claimed.
