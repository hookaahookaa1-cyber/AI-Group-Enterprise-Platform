# D02 W1 — EC-08 Unified Producer Evidence and Test Matrix

**Document ID:** D02-W1-EC08-UNIFIED-MATRIX-007  
**Date:** 2026-12-09  
**Evidence baseline:** `main` at `7162b215196930068467773b52e143e69841ccb0`  
**Related:** PRs #1148–#1158; D02 append acknowledgement/read-back proposal; D04 ToolBroker and application provenance proposals; D02 producer mapping and producer-specific test-coverage deltas  
**Status:** CONSOLIDATED SOURCE/TEST RECONCILIATION — DRAFT / NOT ACCEPTED

## 1. Purpose and limits

This matrix consolidates the currently characterized TIA EC-08 producer paths, their evidence boundaries, existing test assertions, and the minimum evidence still needed for a D02 decision. It is a navigation and reconciliation artifact, not a new technical contract.

It does not claim an exhaustive repository-wide producer census, prove production composition, approve a Foundation schema/API, accept D02 or D04, amend D05, or authorize implementation. Statements below are limited to the source and tests characterized in the linked records.

## 2. EC-08 action boundary

The bounded D05 action values recorded by the producer-mapping addendum are:

| Area | Exact action values |
|---|---|
| Trade request / counterparty | `tia.request.create`, `tia.request.read`, `tia.counterparty.create`, `tia.counterparty.read` |
| Evidence / discovery / inspection / verification | `tia.evidence.add`, `tia.evidence.add.website_inspection`, `tia.discovery.run`, `tia.website.inspect`, `tia.verification.record` |
| RFQ / offer | `tia.rfq.create`, `tia.rfq.read`, `tia.rfq.submit_for_approval`, `tia.offer.receive`, `tia.offer.read` |
| Analysis / risk / reporting | `tia.analysis.run`, `tia.risk.review`, `tia.report.generate` |
| ToolBroker | `tia.tool.invoke` |

No wildcard `tia.*` is inferred. `tia.rfq.dispatch` is the Foundation approval-request action in EC-03; it is not an EC-08 external-dispatch event or evidence of delivery. EC-05 evidence records, EC-07 task/output, EC-09 provider/model usage, EC-10 Group Tool witness records, and EC-12 SecretAccessAuditEvent remain distinct evidence classes.

## 3. Producer and test evidence matrix

| Producer / path | Source and event semantics characterized | Existing test evidence | Evidence not established |
|---|---|---|---|
| TIA commercial application | `TIAApplication._audit`; caller supplies action/resource; actor is employee ID returned after Foundation scoped authorization; Business scope key; fixed `completed` outcome; fresh UUID event ID; direct Foundation append with no typed receipt | Trusted-context test checks authenticated creator and create/read action membership; end-to-end tests check action-set membership; Phase 5 checks commercial flow actions | Exact event delta/order/uniqueness; complete per-event fields; durable reopen; stable event ID; append rejection/ambiguity; denial-event behavior; correlation chain |
| TIA RFQ approval submission | `submit_rfq_for_approval_as`; application audit action `tia.rfq.submit_for_approval`; Foundation approval request action `tia.rfq.dispatch` is EC-03; approval work precedes RFQ save/audit transaction; already-ready path returns early | Tests assert RFQ `READY_FOR_APPROVAL`, approval reference/status/action, same RFQ returned on repeat; failure without authority leaves RFQ `DRAFT`; end-to-end action membership | Exact no-new-event delta on early return; partial-progress state if approval succeeds but later RFQ save/audit fails; append fault semantics; stable event identity; proof of external dispatch (not tested or authorized) |
| ToolBroker + Foundation audit sink | `ToolBroker.invoke` calls `FoundationRegistryToolAuditSink`; action `tia.tool.invoke`; resource type `tia_tool_invocation`; resource ID task ID; opaque scope key; actor can be worker ID or role ID; sink generates fresh UUID and returns no typed acknowledgement | Fake-sink broker tests cover started/completed/unknown/replay, start lost-ack claim retention, final audit failure reconciliation, actor/attempt mapping; sink tests cover mapping and normal SQLite close/reopen | Integrated broker-to-durable-Foundation-event evidence; stable event ID across retry/restart; exact-event lookup/completeness; append-then-error and commit ambiguity at real repository boundary; role-only actor acceptability; complete event history |
| Foundation repository append boundary | `append_audit` protocol returns `None`; available list API is filtered list, not dedicated exact-event read or completeness proof; SQLite append joins caller transaction when one is active | Existing sink tests establish normal persistence/reopen only | Tri-state COMMITTED/REJECTED/UNKNOWN; immutable same-ID duplicate comparison; exact read-back; transaction-owner commit attestation; stale/incomplete lookup semantics; ambiguous commit recovery |

## 4. Cross-cutting gaps and decision ownership

| Gap / decision | Current evidence | Required resolution before implementation |
|---|---|---|
| Stable identity and idempotency | Tool sink creates a new UUID per call; application helper also creates a fresh UUID; invocation ledger tuple identifies logical tool invocation but is not itself a Foundation event ID | D02 must choose a versioned event identity/allocation rule and define same-ID/same-content idempotency versus same-ID/different-content conflict |
| Append acknowledgement | Repository protocol returns `None`; no typed receipt | D02 must define typed outcome semantics: COMMITTED, REJECTED, UNKNOWN, including the evidence required to assert each |
| Exact event confirmation | No dedicated exact-event read or completeness assertion characterized | D02 must define authoritative exact-event lookup, consistency/completeness, and when absence is meaningful versus UNKNOWN |
| Transaction ownership | SQLite append may participate in an outer transaction; append return does not prove outer commit | D02 must identify transaction owner and require commit attestation/read-back at the correct boundary |
| Actor attribution | Policy-bound ToolBroker path supplies worker identity; role-only path supplies role label; application path uses authenticated employee ID | D05 / Architecture-Security must resolve permitted actor namespaces and proof requirements; role-only actor must not be treated as accepted by this matrix |
| Scope/resource provenance | ToolBroker stores one opaque hierarchy key and task ID resource; application stores Business key and call-site resource; producer semantics differ | D04 must decide minimized source fields and D02 must preserve exact producer-to-record binding without conflating paths |
| Denial and append failure | Business denial tests do not assert audit append behavior; ToolBroker fake-sink tests cover selected failure ordering | D02 and Architecture-Security must define denial-preserving behavior and separate append/operational exception evidence |
| RFQ partial progress | Approval submission occurs before RFQ persistence/audit transaction; early-return test does not assert audit delta | D02 must specify reconciliation states and exact event behavior for repeat and partial-progress paths; EC-03 approval and any external delivery remain separate |
| History completeness | Action-set assertions prove membership only | D02 must define the bounded history/read-back guarantee and the tests that demonstrate it |
| Field minimization / lifecycle | D04 proposals identify source fields and open lifecycle questions | D04 decision required for source fields, reason contents, sensitivity, retention and historical read/export permissions; no inference from this matrix |

## 5. Minimum test acceptance matrix proposed for D02

These are proposed acceptance tests, not tests currently shown to exist. Implementation is gated on D02, D04, applicable D05, Architecture-Security and Owner approvals.

| Test group | Required assertions |
|---|---|
| Producer mapping | For each bounded action, assert exact event delta, order, action, actor, resource type/ID, scope, outcome, and any approved timestamp/correlation/reason fields |
| Identity continuity | Retry and restart reuse the same transition/event identity; same identity and immutable content is idempotent; same identity with different immutable content conflicts |
| Append result tri-state | Inject definite rejection, normal commit, append-then-error, lost acknowledgement and commit ambiguity; assert COMMITTED / REJECTED / UNKNOWN only when source evidence supports it |
| Exact read-back | Verify exact immutable event after append and after repository reopen; distinguish authoritative absence from stale, incomplete or non-authoritative lookup |
| Transaction owner | Exercise standalone append and outer transaction commit/rollback; prove append acknowledgement does not overstate durability before owner commit |
| ToolBroker integrated path | Exercise real ToolBroker + Foundation sink + repository; assert persisted start and terminal transitions, stable identity, actor mapping, adapter call count, replay fencing and reconciliation on ambiguous terminal append |
| Application denial path | Assert business write denial remains denial when audit append succeeds or fails; explicitly assert event delta and separate operational failure evidence |
| RFQ repeat / partial progress | Snapshot exact event and approval deltas; prove already-ready repeat behavior; inject failure after EC-03 approval but before RFQ save/audit completion and assert recoverable state without claiming external dispatch |
| History completeness | Verify exact event set and order for a bounded operation sequence; test pagination/snapshot/high-water semantics if those are selected by D02 |

## 6. D02 decision packet still required

The following choices remain unresolved by the source characterization and must be decided by the accountable authorities rather than inferred here:

1. Event identity allocation: deterministic derivation versus durable pre-append allocation, including namespace/version and transition identity.
2. Immutable event comparison fields and duplicate/conflict behavior.
3. Typed append result and the evidence supporting each tri-state outcome.
4. Exact-event read API semantics, completeness and consistency requirements.
5. Transaction-owner identity and commit attestation.
6. Retry/restart/reconciliation rules after UNKNOWN; no blind retry with a newly generated event ID.
7. Separation of business denial, append failure and operational reconciliation evidence.

The existing Model Usage Relay is a bounded conceptual reference for stable outbox identity and append-or-confirm behavior only. It is not a generic Foundation contract and does not close these decisions.

## 7. Governance and non-authorization

This matrix is source/test reconciliation only. It does not accept D02, D04 or D05; does not close FND-061 or Architecture/Security blockers; does not prove production runtime composition; and does not authorize runtime/test-code/API/schema/migration/permission/provider/credential/key/retention/export/deployment changes, external RFQ dispatch or outreach.

**Governance remains:** W0 ACTIVE / NOT CLOSED; W1 / Issue #521 OPEN and BLOCKING W2; W2–W7 NOT ACCEPTED; AD-040 NOT ASSIGNED / NOT STARTED.

**Status: DRAFT / NOT ACCEPTED.**
