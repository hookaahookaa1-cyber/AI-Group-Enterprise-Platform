# D02 W1 — EC-08 Decision Options Packet

**Document ID:** D02-W1-EC08-DECISIONS-008  
**Date:** 2026-12-09  
**Evidence baseline:** `main` at `473a77ae874c7e5bf09781f555ddb6f03037432d`  
**Related:** Unified producer evidence/test matrix; append acknowledgement/read-back contract proposal; D04 source-record minimization and producer provenance records; applicable D05 actor/action records; Architecture/Security EC-12 review  
**Status:** DECISION OPTIONS FOR AUTHORITY REVIEW — NO OPTION SELECTED / NOT ACCEPTED

## 1. Purpose and decision boundary

This packet turns the unresolved D02 items in the unified EC-08 matrix into bounded decision questions. It describes plausible option shapes, consequences, evidence needed, and accountable review interfaces. It does not select an option, establish a Foundation contract, supersede existing records, or authorize implementation.

The options are intentionally presented without a default selection. A decision requires the relevant accountable authority and recorded approval. D04 must resolve source-record content/minimization and lifecycle questions; D05 and Architecture/Security must resolve actor and security boundaries; Owner approval remains necessary where the governance process reserves it.

## 2. Decision register

| ID | Decision question | Accountable review interface | Blocks |
|---|---|---|---|
| D02-EC08-01 | How is a transition/event identity allocated and retained? | D02; D04 for source identity fields | Stable retry/restart and idempotency contract |
| D02-EC08-02 | Which immutable fields define an identical event versus a conflict? | D02 + D04 | Duplicate handling and exact read-back |
| D02-EC08-03 | What does append acknowledgement mean, and how are COMMITTED / REJECTED / UNKNOWN evidenced? | D02 + Foundation contract owner; Architecture/Security for failure behavior | Safe producer continuation and reconciliation |
| D02-EC08-04 | What exact-event lookup and completeness guarantee is available? | D02 + Foundation persistence owner | Read-back, absence semantics and history claims |
| D02-EC08-05 | Who owns the transaction commit and what proves it? | D02 + Foundation persistence owner | Durability claim and transaction-boundary behavior |
| D02-EC08-06 | What is the retry/restart/reconciliation protocol after UNKNOWN? | D02 + Architecture/Security | Replay safety and ambiguity recovery |
| D02-EC08-07 | How are business denial, audit append failure and operational reconciliation separated? | Architecture/Security + D02; Owner where reserved | Denial preservation and safe caller behavior |

## 3. Decision options

### D02-EC08-01 — Event identity allocation

**Question:** What identity is stable for one logical audit transition across retries, process restarts and ambiguous append outcomes?

| Option | Shape | Advantages | Costs / risks |
|---|---|---|---|
| A — Deterministic derivation | Derive an event ID from a versioned namespace plus stable logical invocation, attempt and transition identity | Reproducible after restart; no separate allocation write | Requires canonical encoding, versioning, collision analysis and immutable input stability; source fields may expose or encode sensitive identifiers if poorly designed |
| B — Durable pre-append allocation | Persist an event/transition identity before attempting the Foundation append, then reuse it | Separates allocation from event content; supports explicit attempt tracking | Adds a durable allocation state and its own transaction/failure/recovery semantics |
| C — Caller-provided durable identity | Require each producer/orchestrator to supply a previously persisted transition ID under a shared contract | Producer can own lifecycle and correlation | Requires all producers to implement the same lifecycle; caller correctness becomes a trust boundary |

**Evidence required whichever option is selected:** versioned namespace; canonical identity inputs; uniqueness/collision treatment; retry/restart proof; no new event ID after UNKNOWN; relationship among logical invocation key, attempt ID, transition ID, Foundation event ID and correlation ID. Correlation ID remains tracing metadata, not an idempotency key unless explicitly decided.

### D02-EC08-02 — Immutable event equality

**Question:** Which fields must match for a repeated event ID to count as an idempotent duplicate, and which differences must be treated as conflict?

| Option | Shape | Advantages | Costs / risks |
|---|---|---|---|
| A — Full canonical record equality | Compare every immutable persisted field after canonical serialization | Strongest protection against ID reuse with altered content | Sensitive to fields that may legitimately be assigned by Foundation (e.g. persistence timestamps); requires canonicalization rules |
| B — Explicit immutable-field projection | Compare a D02/D04-approved immutable subset; Foundation-managed fields are separately specified | Makes source-controlled versus Foundation-controlled fields explicit | Projection omissions can permit material mutation; requires versioned schema evolution |
| C — Producer payload equality plus Foundation envelope | Compare stable producer payload and separately validate the Foundation-assigned envelope | Separates producer intent from persistence metadata | More complex dual-contract and read-back validation |

**Evidence required:** field-by-field classification as producer supplied, Foundation assigned, mutable, derived or excluded; canonical encoding; schema version behavior; tests for same ID/same content, same ID/different content, reordered collections and omitted/null/empty distinctions. D04 must approve field minimization and sensitive-data handling before the comparison set is finalized.

### D02-EC08-03 — Append acknowledgement

**Question:** What can the append boundary truthfully report to its caller?

| Option | Shape | Advantages | Costs / risks |
|---|---|---|---|
| A — Typed result at repository boundary | Return COMMITTED, REJECTED or UNKNOWN with bounded evidence/receipt | Makes uncertainty explicit at the lowest append boundary | A local repository return cannot claim an outer transaction committed unless the transaction owner participates |
| B — Two-stage append plus transaction-owner receipt | Repository reports append acceptance; transaction owner later confirms commit or rollback | Models nested/outer transaction semantics explicitly | More states and coordination; callers must not confuse append acceptance with durable commit |
| C — Append command plus confirm/read-back | Command returns a non-final attempt result; separate exact-event confirmation establishes outcome | Avoids overstating append return semantics | Depends on authoritative exact lookup and clear consistency/completeness guarantees |

**Minimum semantic distinctions to resolve:** COMMITTED means the defined durability boundary is proven; REJECTED means the append definitely did not commit; UNKNOWN means evidence cannot distinguish outcomes. A raised exception or `None` return must not be silently interpreted as REJECTED or COMMITTED.

### D02-EC08-04 — Exact-event read-back and history completeness

**Question:** What read operation can prove the exact event exists, is immutable and is part of a complete history?

| Option | Shape | Advantages | Costs / risks |
|---|---|---|---|
| A — Dedicated exact-event lookup | Lookup by stable event ID, returning the canonical persisted record or authoritative absence | Directly supports append-or-confirm | Must define consistency, tenant/scope authorization and what makes absence authoritative |
| B — Exact lookup plus history watermark | Exact lookup paired with a repository snapshot/high-water mark or equivalent completeness marker | Can support bounded history completeness claims | Requires watermark lifecycle, pagination consistency and retention interaction |
| C — Transaction-local confirmation plus post-commit verification | Confirm within the owning transaction, then verify after commit/reopen | Separates transaction visibility from durable visibility | Requires transaction-owner integration and a post-commit verification path |

**Evidence required:** exact ID and immutable content match; authoritative absence versus stale/replica/incomplete result; pagination/snapshot behavior; scope authorization; reopen/restart behavior; retention effects. A filtered list response alone is not proof of absence or complete history unless the contract explicitly guarantees it.

### D02-EC08-05 — Transaction ownership and commit attestation

**Question:** Which component is responsible for the commit boundary and how is that fact conveyed?

| Option | Shape | Advantages | Costs / risks |
|---|---|---|---|
| A — Foundation repository owns transaction | Append API creates and commits its own transaction | Clear local durability boundary | May not compose atomically with producer state changes; requires careful handling of existing outer transactions |
| B — Caller/Unit-of-Work owns transaction | Append joins the caller transaction; owner issues commit/rollback result | Can atomically couple producer state and audit event | Repository append return is not final durability evidence; transaction owner must be trusted and observable |
| C — Explicit transaction receipt | Transaction coordinator returns a typed commit receipt binding transaction and event IDs | Explicit proof boundary | Adds coordinator/receipt model and recovery obligations |

**Evidence required:** standalone and nested transaction tests; append success followed by outer rollback; commit success with lost receipt; owner restart; receipt-to-event binding; no claim of durable commit before the selected owner boundary is confirmed.

### D02-EC08-06 — UNKNOWN retry and reconciliation

**Question:** What may a producer do when append outcome is UNKNOWN?

| Option | Shape | Advantages | Costs / risks |
|---|---|---|---|
| A — Synchronous confirm before retry | Resolve by authoritative exact-event lookup; retry same ID only after authoritative absence | Simple producer control flow when lookup is reliable | May block on unavailable or eventually consistent read path |
| B — Durable reconciliation queue/state | Persist UNKNOWN and defer resolution to a controlled reconciler | Supports outages and restart recovery | Requires durable queue/state, ownership, monitoring and operational procedures |
| C — Caller-visible pending state | Return a safe pending/reconciliation-required result and require a later explicit resolution step | Keeps ambiguity visible; avoids hidden retry | Pushes lifecycle complexity to caller/workflow and needs clear user-facing semantics |

**Invariant across options:** never blindly retry with a newly generated event ID after UNKNOWN. Same logical transition must retain its stable identity. Any automated retry must be bounded, authorized and tied to the same immutable content. Reconciliation must distinguish confirmed commit, confirmed rejection/absence and unresolved ambiguity.

### D02-EC08-07 — Denial, append failure and operational failure separation

**Question:** How should a producer preserve a business denial when recording the denial event itself fails?

| Option | Shape | Advantages | Costs / risks |
|---|---|---|---|
| A — Denial remains primary; audit failure is separate secondary evidence | Caller receives the original denial; append failure is captured through a separate protected operational channel | Preserves authorization semantics and avoids converting denial into success | Requires a separately governed failure channel and reliable monitoring |
| B — Typed compound internal result, safe external denial | Internal boundary carries both denial and audit outcome; caller-facing contract remains a safe denial | Retains diagnostic detail without exposing internals | Requires careful exception/result mapping and strict data minimization |
| C — Fail-closed operational escalation | Denial remains enforced and operation is quarantined/escalated when denial audit cannot be confirmed | Strong operational visibility | Can reduce availability and requires defined quarantine/recovery ownership |

**Required security invariant:** failure to append an audit record must never turn a denied business operation into an allowed operation. Caller-facing errors must not leak secret material, provider details or internal topology. The internal UNKNOWN/reconciliation signal must remain distinct from the business denial classification.

## 4. Cross-decision dependencies

1. Identity allocation (01) and immutable equality (02) must be resolved together: a stable ID without a canonical content comparison does not prevent content substitution.
2. Append acknowledgement (03), exact read-back (04) and transaction ownership (05) jointly define when COMMITTED can be asserted.
3. UNKNOWN handling (06) depends on the exact lookup semantics (04) and transaction-owner evidence (05).
4. Denial handling (07) must be consistent with Architecture/Security blockers A2, A5 and A7, and must not be weakened by append implementation details.
5. D04 field minimization and lifecycle decisions constrain identity inputs, immutable comparison fields, exact read access and retention.
6. D05 actor namespace and trusted actor/scope binding constrain producer attribution and event validation; this packet does not approve role-only actor attribution.

## 5. Proposed decision record template

For each decision ID, the authority record should capture:

- Decision ID and exact question.
- Selected option and any bounded variation.
- Rejected options and rationale.
- Accountable approver(s), role and approval reference.
- Preconditions and dependent decisions.
- Contract version/effective date.
- Required source/API/schema changes, if any (not authorized by this packet).
- Required positive, negative, fault-injection, restart and transaction-boundary tests.
- Security/privacy/retention implications and D04/D05 references.
- Residual risks, operational owner and acceptance evidence.
- Explicit statement of what remains out of scope.

An unanswered decision remains OPEN; silence, CI success, a documentation merge or a proposed option is not approval.

## 6. Exit criteria before implementation proposal

A later implementation proposal may be prepared only after the applicable authorities have recorded decisions for all seven items and reconciled:

- D02 append/read-back/transaction contract;
- D04 source-record field minimization, reason policy, sensitivity, retention and historical read/export;
- D05 actor/action/scope attribution;
- Architecture/Security EC-12 review and its blockers;
- AD-040 independent assurance assignment and findings;
- Owner-reserved approvals and phase gate requirements.

The implementation proposal must then map each accepted contract clause to code owner, migration/API impact, test cases, rollback/reconciliation behavior and deployment boundary. This packet does not grant that authority.

## 7. Governance and non-authorization

This document is an options packet only. No option is selected or accepted. It does not close D02, D04, D05, FND-061 or Architecture/Security findings; does not establish production runtime composition; and does not authorize runtime/test-code/API/schema/migration/permission/provider/credential/key/retention/export/deployment changes, external RFQ dispatch or outreach.

**Governance remains:** W0 ACTIVE / NOT CLOSED; W1 / Issue #521 OPEN and BLOCKING W2; W2–W7 NOT ACCEPTED; AD-040 NOT ASSIGNED / NOT STARTED.

**Status: DECISION OPTIONS FOR AUTHORITY REVIEW — NOT ACCEPTED.**
