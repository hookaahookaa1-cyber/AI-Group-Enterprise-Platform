# W1 D02 Foundation Append/Acknowledgement — Owner-Led Architecture/Security Review

**Review date:** 2026-12-09  
**Review authority:** Owner-delegated internal Architecture & Security review under DEC-AUTH-001 and DEC-GROUP-003  
**Reviewed artifact:** PR #1257, `W1_D02_FOUNDATION_APPEND_ACK_INTERNAL_DECISION_2026-12-09.md`  
**Current-main baseline:** `4169aee3bc0ad3faa3991bc048a6171b9fe2d15d`  
**Disposition:** **ACCEPT-WITH-CONDITIONS — contract semantics and continued implementation planning only**  
**Runtime authorization:** NOT GRANTED by this review

## 1. Authority and acceptance boundary

DEC-GROUP-003 is Owner-approved and effective 2026-12-06. For this private project it removes an external independent assessor and AD-040 appointment as an internal delivery prerequisite. The applicable model is Owner-led internal verification: the assistant performs documented source review, adversarial analysis, test design/execution and integration checks; the Owner retains final acceptance and reserved authority.

This review is an internal Architecture/Security challenge. It is **not independent assurance, external certification, production security approval or Owner acceptance**. The historical AD-040 handoff remains traceability material, not a blocker to internal progress. Technical controls, evidence requirements and formal phase gates remain mandatory.

## 2. Current-main source evidence rechecked

The current-main source facts remain consistent with the bounded source revalidation in PR #1249:

- `RegistryRepository.append_audit(event)` returns `None`; the contract does not provide a typed commit acknowledgement.
- `list_audit_events` supports correlation/resource filters, not exact event-ID read-back, pinned snapshot, high-water, cursor or terminal completeness proof.
- `AuditEvent.event_id` is caller-supplied. The SQLite adapter inserts the supplied ID but does not own an enclosing caller transaction or return a commit receipt.
- `FoundationRegistryToolAuditSink` generates a fresh `tia-audit:{uuid4()}` event ID on each call; the optional attempt reference is metadata, not stable event identity.
- The ToolBroker invocation ledger and Foundation audit append are separate evidence paths. A started/terminal ledger state does not prove the corresponding Foundation event committed.
- D01's current bounded review identifies that `mark_unknown` updates only a `started` row, does not verify affected-row count and returns no transition proof. A hook failure currently prevents the subsequent terminal UNKNOWN audit attempt.

The source review does not establish a production adapter, external durability, a shared transaction across independent stores or complete audit history.

## 3. Review of the five D02 decisions

| Decision | Internal Architecture/Security finding | Conditions before implementation |
|---|---|---|
| D02-1 Stable event identity | **ACCEPT** the invariant that one semantic transition has one identity available before append and stable across retry/restart/lost acknowledgement. The hybrid source-specific mechanism is appropriate. | Select deterministic derivation or durably persisted opaque ID per producer. Prove distinct IDs for distinct transitions. Do not use task, invocation, attempt or correlation ID as event ID without a producer-specific proof. No algorithm/preimage is approved here. |
| D02-2 Immutable equality | **ACCEPT** versioned canonical representation and full immutable-content equality; fingerprint-only duplicate acceptance is rejected. | Freeze the immutable field set only after the relevant D04 and D05 source decisions. D04-W1-EC08-002 is limited to EC-08 `tia.tool.invoke`; it does not define every Foundation event. Reason representation/preimage, canonicalization, versioning and bounds remain open. |
| D02-3 Append acknowledgement | **ACCEPT** staged receipt plus final transaction-owner resolution and `COMMITTED / REJECTED / UNKNOWN`. | A nested append must never claim COMMITTED. REJECTED requires authoritative proof of non-commit. Any ambiguous commit/connection loss/process interruption stays UNKNOWN. Transaction owner and receipt must be bound to exact event identity and immutable version. |
| D02-4 Exact-event read-back | **ACCEPT** `FOUND_MATCH / FOUND_CONFLICT / NOT_FOUND_COMPLETE / UNKNOWN`. | NOT_FOUND_COMPLETE requires an authoritative exact-source read with a declared consistency/completeness boundary. Current filtered history API cannot provide it. No cache/partial page/empty filtered result may prove absence. Exact-event lookup is not full-history completeness or independent durability. |
| D02-5 Transaction ownership | **ACCEPT** explicit unit-of-work ownership; repository-owned standalone wrapper only when it owns the transaction. | Each adapter must declare connection/transaction participation, nested savepoint behavior and outer commit ownership. No cross-store atomicity may be inferred from a shared Python context or SQLite-only test. |

## 4. Cross-domain conditions remain binding

1. **D04:** PR #1252's ACCEPT-WITH-CONDITIONS is only for the EC-08 `tia.tool.invoke` source-record minimization objective. It does not approve universal event fields, reason representation, identity inputs, retention, export or a generic fingerprint preimage.
2. **D05:** FND-061 actor/effect disposition is bounded to EC-08. Role-only actor attribution remains UNKNOWN / NOT_PROVABLE. The wider exact producer/action/actor/scope inventory is not complete.
3. **D01:** PR #1253 accepts only the bounded post-entry UNKNOWN operational ordering. Before invoking a reconciliation hook, D02 must prove the exact invocation-ledger transition. Current `mark_unknown` does not yet prove exactly one row changed. Hook outcome and terminal audit delivery must remain separate facts.
4. **Architecture/Security:** this review is fresh for the exact five-part D02 decision. Older cross-class `REVIEWED-WITH-BLOCKERS` records remain valid for their broader scopes and are not silently promoted.
5. **Owner:** no schema/API/runtime change, permission, provider, credential/key custody, retention/export, production integration or external action is approved by this review. Those require a separately scoped implementation proposal and any applicable Owner approval.

## 5. Required implementation sequence

The next implementation proposal must be split into independently testable increments:

**A. Invocation-ledger transition proof (TIA-local prerequisite)**
- Specify exact key and expected prior state for `mark_unknown`.
- Prove exactly one row transitioned from `started` to `outcome_unknown`.
- Define zero-row, conflicting terminal-row and ambiguous commit outcomes without authorizing replay.
- Add concurrency, duplicate-call, transaction-failure and restart tests.
- Do not call the reconciliation hook when transition proof is absent; preserve non-replayable/quarantined posture.

**B. Foundation append/ack contract (separate source boundary)**
- Implement only after the source-specific identity, immutable field set, transaction ownership and D04/D05 mapping are approved.
- Add typed staged/final receipts and exact-event read-back; preserve UNKNOWN on ambiguous commit.
- Test same-ID/same-content, same-ID/different-content, append-then-error, lost commit acknowledgement, outer rollback, process restart, exact read-back outcomes and concurrent duplicate append.
- Keep Foundation, Group Tool witness, SecretAccess, source outbox and operational incident records distinct.

**C. Integration**
- Connect the ToolBroker's source event to the exact invocation transition without conflating event ID, invocation key, attempt ID or correlation ID.
- Verify start-audit UNKNOWN blocks adapter entry and terminal-audit UNKNOWN blocks replay after adapter entry.
- Prove hook failure cannot suppress a separate terminal UNKNOWN audit attempt once ledger transition proof is established.
- No automatic provider replay, paid use or external dispatch.

## 6. Findings and disposition

**Accepted for continued contract drafting and implementation planning:** the five D02 semantic decisions, subject to the conditions above.

**Still open / not proven:** stable identity mechanism and producer mapping; final immutable field set; exact event-ID read-back implementation; typed append/commit receipt; transaction-owner composition; exactly-one-row invocation-ledger transition proof; D04/D05/D01 cross-domain completion; full producer/action census; source history completeness; durable recovery and failure-domain evidence.

**Not authorized:** generic Foundation runtime/API/schema implementation, production adapter, provider/database selection, credentials/keys, permission changes, retention/export policy, deployment or production activation.

**Phase status unchanged:** W0 ACTIVE / NOT CLOSED; W1 / Issue #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED. TIA production integration remains downstream of accepted W7.

## 7. Exact next decision needed from the Owner

After this internal review, the next bounded Owner decision is whether to authorize implementation increment **A only** (TIA invocation-ledger transition proof and focused regression tests), with no Foundation append API/schema change and no external/provider/production action. A separate decision will be presented before increment B or any broader integration.
