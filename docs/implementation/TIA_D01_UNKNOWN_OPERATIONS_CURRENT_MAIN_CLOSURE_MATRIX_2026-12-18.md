# TIA D01 — UNKNOWN Operations Current-Main Closure Matrix

**Date:** 2026-12-18  
**Baseline:** restored `main` at `36c72f04ecc13e15b2d22696cc8cd2566838da3b`  
**Status:** INTERNAL SOURCE RECONCILIATION — NOT A D01 ACCEPTANCE / NO RUNTIME AUTHORIZATION  
**Related:** #521, #1358, #455; D01-W1-A9-001; D02 PR #1257; D02 consolidated review PR #1286; D02 adapter review PR #1288; D02 current-main delta PR #1714; EC-08 D02 ledger PR #1711.

> This document separates already-implemented bounded ToolBroker sequencing from the remaining operational ownership, durable evidence, and cross-domain acceptance requirements. It does not create a new queue, service, state model, operator authority, SLA, or production procedure.

## 1. Executive disposition

The exact post-entry A9 sequencing is no longer merely proposed:

- After a fresh exact `started → outcome_unknown` ledger transition result, ToolBroker independently attempts the optional provider reconciliation hook and terminal `outcome_unknown` audit append.
- A hook failure does not suppress the terminal audit attempt.
- `ALREADY_UNKNOWN` does not repeat either downstream action automatically.
- The invocation remains non-replayable; operator reconciliation is required.

This is bounded source-level implementation evidence, consistent with D01-W1-A9-001. It is **not** complete D01 operational acceptance. The current hook has no closed typed durable result contract, the ToolBroker audit sink still uses legacy `append_audit -> None` with a fresh random event ID and no exact lookup, and no approved operational owner/queue/escalation/resolution runbook is established by this source review.

## 2. Source and decision baseline

| Evidence | Verified boundary | Not established |
|---|---|---|
| D01-W1-A9-001 / PR #1253 | Independent hook and terminal audit attempts after exact fresh UNKNOWN transition; no blind replay. | Generic incident ownership, queue/SLA, typed hook receipt, Foundation append receipt/read-back, caller error contract or production recovery. |
| D01 UNKNOWN business/audit review (9 Dec) | Business effect, invocation ledger, reconciliation case, audit delivery and operator resolution are separate facts. | Accepted persisted schema or operational service. |
| D01/D02 A9 implementation gate (12 Dec, current-main revalidation 14 Dec) | Current source has independent attempts and ALREADY_UNKNOWN stop behavior. | Durable hook/case acknowledgement, stable EC-08 audit identity, exact event confirmation, production restart recovery. |
| D02 PR #1257 | Generic append/ack semantics selected for fresh Architecture/Security review: stable identity abstraction, versioned immutable equality, staged UoW receipt, COMMITTED/REJECTED/UNKNOWN, exact lookup outcomes, transaction ownership. | Cross-domain acceptance, production implementation or EC-08 producer mapping. |
| D02 PR #1288 and current-main delta PR #1714 | PR #1288 recorded four SQLite reference-adapter gaps on its earlier baseline. PR #1714 reconciles current main: all four have source/test-presence corrections (UNKNOWN on begin failure; caller-UoW error retains reference; staged receipt exact read-back after restart; conflict remains CONFLICT). | The PR #1288 findings are historical, not current-main defects. PR #1714 identifies the narrower remaining opaque-string UoW reference/receipt trust boundary and adapter-specific NOT_FOUND_COMPLETE proof obligation. Neither PR establishes production adapter or cross-domain D02 acceptance. |
| D04-W1-EC08-002 / D05-W1-FND061-001 | Bounded event minimization and actor/effect treatment for exact EC-08 row. | Generic D01 operational lifecycle, witness bridge or complete source/scope census. |

## 3. Current source facts and operational consequences

### 3.1 Invocation ledger

The current ToolBroker only proceeds to hook/audit after a fresh `UnknownTransitionResult.TRANSITIONED`. If the ledger reports `ALREADY_UNKNOWN`, it does not automatically repeat either downstream action. This is the correct no-blind-repeat boundary.

The operational consequence is that an already-UNKNOWN invocation with an earlier hook or audit failure cannot be repaired by simply calling ToolBroker again. It needs a separately authorized reconciliation workflow that reuses the exact invocation identity and gathers evidence without re-entering the provider.

### 3.2 Reconciliation hook

The current ToolBroker discovers `record_reconciliation_case` structurally and attempts it independently. The existing contract is not yet sufficient to distinguish, durably and after restart:

- exact case created or exact existing case confirmed;
- not required / not eligible / not configured;
- definite rejection;
- ambiguous create outcome;
- malformed or unsupported receipt.

An exception or a `None` return cannot prove that a case is absent or committed. A future accepted contract must use deterministic case identity, exact Business-scoped read-back and full immutable-content equality. This document does not select the receipt fields, identity preimage, or operator authority.

### 3.3 Terminal Foundation audit

`ToolAuditSink.record_attempt` returns `None`. `FoundationRegistryToolAuditSink` uses legacy `append_audit`, generates a new random `tia-audit:{uuid}` event ID per call, and has no exact-event lookup. Therefore a timeout/exception cannot be classified as definite rejection, and an ambiguous retry cannot safely mint a new event identity.

The deterministic append/ack semantics in D02 PR #1257 are the generic design basis, but the ToolBroker adapter, final EC-08 immutable projection, transaction owner, exact primary read-back and complete-history/failure-domain evidence remain unaccepted. The four SQLite reference-adapter findings from the earlier PR #1288 baseline are corrected in current main as source/test-presence findings (tracked in PR #1714); this does not make the legacy ToolBroker sink conformant.

### 3.4 Business effect and usage/settlement

The provider effect, invocation ledger, reconciliation case, Foundation audit delivery and any usage reservation/settlement are separate facts. Audit or case failure must not rewrite a possibly completed provider operation as NOT_EXECUTED. Operator inspection is not permission to repeat a provider effect, release a reservation, settle usage, or override approval. Those actions remain within existing exact-scope governed reconciliation/approval paths.

## 4. D01 operational closure questions — no defaults inferred

| ID | Required accountable disposition | Safe state until accepted |
|---|---|---|
| D01-OPS-01 | Name the operational state owner and authorized queue/case owner for each UNKNOWN dimension (business effect, invocation ledger, case creation, audit delivery, settlement). | UNKNOWN remains open; no assumed owner or silent closure. |
| D01-OPS-02 | Define severity, escalation channel, response target/SLA, aging, outage handling and incident declaration criteria. | No invented SLA or external notification. |
| D01-OPS-03 | Define least-privilege read-only inspection, evidence collection, exact-scope access and reviewer separation. | Inspection only under existing authorization; no inferred cross-company access. |
| D01-OPS-04 | Define resolution evidence for each dimension, including same-identity case and event read-back, immutable equality, source completeness and transaction outcome. | No resolution from filtered absence, exception text, local cache or a void return. |
| D01-OPS-05 | Define terminal operator actions and approval boundaries: confirm completed, confirm not-entered, preserve unknown, quarantine, request further evidence, or route to Owner. | No re-invocation, reservation release, settlement or permission change from manual review alone. |
| D01-OPS-06 | Define restart/recovery ownership and periodic reconciliation for stranded invocation/case/outbox records. | Pending/ambiguous records remain pending; no automatic replay or deletion. |
| D01-OPS-07 | Define caller-visible error precedence and safe diagnostics when ledger, hook and audit attempts fail in combination. | No raw provider/hook/audit exception, traceback, payload or secret in unapproved channels. |
| D01-OPS-08 | Accept evidence retention, export, legal hold and access policy with D04; reconcile exact actor/scope/witness policy with D05 and Architecture/Security. | No new retention, export, witness or actor semantics inferred. |

## 5. Required fault/recovery evidence before acceptance

The existing A9 plan already enumerates most producer-path faults. The closure batch must demonstrate, on exact commit heads and with durable restart boundaries:

1. Fresh exact transition, zero-row/missing/conflicting transition and commit-ack loss.
2. Hook created-but-ack-lost, definite rejection, exact-existing confirmation, malformed receipt, unsupported exception and restart.
3. Terminal audit append-before-commit rejection, append-then-error, commit-ack loss, same-ID/same-content confirmation, same-ID/different-content conflict and authoritative NOT_FOUND_COMPLETE.
4. Hook and audit attempts both occur after a fresh transition even when either or both fail; `ALREADY_UNKNOWN` repeats neither.
5. Process restart preserves invocation identity and downstream event/case identities; no second provider invocation occurs.
6. Business outcome, case outcome, audit delivery and usage/settlement state remain independently observable.
7. Operator inspection/resolution is exact-scope, least privilege, auditable and cannot itself trigger replay or settlement.
8. Diagnostics contain no raw exceptions, traceback locals, secrets, prompts or provider payload.

The test plan's presence is not proof the tests ran. SQLite reference tests are not PostgreSQL/production durability evidence.

## 6. Dependency-ordered closure

1. **D01:** decide the operational owner, queue/escalation, inspection/resolution and restart-recovery procedures in §4.
2. **D02:** close exact EC-08 branch/event mapping, hook result and append receipt contracts, identity/preimage, exact read-back and caller error semantics; consume the current-main constraints and remaining ownership/completeness proof obligations recorded in PR #1714 (rather than treating the four historical PR #1288 findings as still open).
3. **D04:** accept case/audit receipt fields, provenance, minimization, retention and operator-access records.
4. **D05:** close exact actor, effect, scope and witness dispositions for the reachable producer paths; preserve UNKNOWN where attribution is not provable.
5. **Foundation + Architecture/Security:** accept concrete transaction ownership, durable receipt/read-back, completeness, restart behavior and common-mode failure boundaries.
6. **Only after these dependencies:** implement the bounded adapter/case/operations integration and run the exact-head fault/recovery batch; submit evidence to the accountable W1 and TIA gate owners.

## 7. Guardrails and status

- W1 / #521 remains OPEN / BLOCKING W2.
- TIA DB2-L / #1358 remains OPEN.
- TIA production integration / #455 remains gated.
- PR #1711 is a separate EC-08 D02 documentation reconciliation; it is not D01 operational acceptance.
- PR #1714 reconciles the current-main SQLite reference adapter against PR #1288; it does not migrate the legacy ToolBroker sink or authorize producer wiring.
- No runtime, API, schema, migration, permission, credential, provider, transaction, retention, deployment, production, external communication or financial action is changed or authorized here.
- No tests were executed for this documentation-only matrix.

**Disposition: CURRENT-MAIN SOURCE RECONCILIATION ONLY — BOUNDED D01 SEQUENCING IMPLEMENTED; OPERATIONAL OWNERSHIP/RECOVERY AND CROSS-DOMAIN DURABILITY REMAIN OPEN.**


## Current-main addendum — 19 December 2026

PR #1726 added a PostgreSQL test-only characterization for workload-authentication commit acknowledgement loss (exact-head PostgreSQL conformance: 548 passed in 17.68s; Final Enterprise Batch/D01-D09 passed):

- The session+success-audit transaction commits successfully.
- An injected lost acknowledgement causes `authenticate_virtual_agent()` to raise before the trusted context/session ID is returned.
- The earlier workload replay marker remains committed; a blind retry is rejected and does not create a second session or duplicate the success audit.

This confirms a concrete UNKNOWN outcome for the Foundation workload-auth path. It does **not** implement a typed UNKNOWN result, durable quarantine/status record, same-identity exact read-back recovery, process-loss recovery, or a caller-facing way to recover the committed session ID. Do not infer successful authentication from the presence of a session row alone; do not issue a replacement credential identity or blindly retry.

PR #1723's bounded denial matrix covers unmapped subject, inactive binding, role/assignment mismatch, human workforce binding presented as virtual agent, and success-audit append failure rollback. It does not establish the complete invalid issuer/audience/expiry/identity/assignment matrix or denial-audit append-failure recovery.

**Disposition:** D01 operational closure remains OPEN. Existing ToolBroker A9 sequencing evidence remains bounded to its exact action path; the new Foundation workload-auth test is characterization only and does not close the operational ownership, alerting, escalation, same-identity recovery, process-loss or restore requirements.


## Current-main addendum — Foundation workload-auth UNKNOWN scenarios (19 December 2026)

The PostgreSQL test-only work in PRs #1726, #1730, #1732, #1734, #1735 and #1738 now characterizes the following workload-auth outcomes:

- **Success transaction commit-ack loss:** session + success audit committed; caller receives an exception before trusted context/session ID; replay marker remains; blind retry is denied.
- **Denial append rejected before commit:** no denial audit or session; raw sink exception escapes; replay marker remains if already consumed by the validation stage.
- **Denial audit committed but acknowledgement lost:** denial audit exists; replay marker remains; no session; caller receives OperationalError instead of AccessDeniedError; no caller-visible event ID/typed receipt.
- Failure injection covers all three observed denial actions and underlying validation causes including verifier exception, malformed claims, issuer/audience mismatch, expiry, future timestamps, excessive lifetime, missing credential ID/credential, duplicate replay, unmapped subject, principal denial and assignment denial.

These tests do not create a production UNKNOWN state, quarantine/incident record, trusted incident API, alert, same-identity status/read-back, process-loss recovery or operational runbook acceptance. The random per-call event ID and generic target do not give the caller a stable recovery handle.

**D01 disposition:** use the D01 draft scenario in §14 of `D01_W1_AUDIT_ACKNOWLEDGEMENT_QUARANTINE_INCIDENT_STATE_MODEL_DRAFT.md` as a bounded operational-handling proposal only. Named owner/on-call route, alert transport, severity/SLA, escalation, retry limits and restore/restart drills remain NOT ESTABLISHED. D01/#521 and DB2-L/#1358 remain OPEN; production/#455 remains gated. No runtime/schema/API/permission/credential/provider/retention/deployment change is authorized.
