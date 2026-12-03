# W1 audit relay and witness conformance evidence-gap matrix

**Status:** Bounded source/test inventory reconciled against current main after GAP-11; remaining gaps are proposals for Architecture, Security and W1 acceptance review  
**Review date:** 2026-12-03  
**Documentation baseline:** `main` at `5953f27878e6d5ce934deee405582bba0361b784` (2026-12-03). **Latest implementation/code baseline:** PR #781 merge `e1ce0620b42ca17cd74874a016f01964d275bd32`; intervening main commits since the prior review base affect only the automated activity ledger.  
**Scope:** Existing TIA reconciliation/model-usage relay tests, Group Tool witness protocol tests, adversarial witness tests and anchor tests  
**Non-goals:** Runtime changes, new cryptographic profile, production adapter certification, provider selection, or W1 acceptance

## 1. Executive summary

The repository already contains meaningful reference-path coverage. This review deliberately avoids duplicating it. This is a refreshed documentation-only review inventory based on current `main`; the latest code evidence remains the PR #781 test-only baseline.

Confirmed existing evidence includes:
- TIA reconciliation append-before-ack retry, cancellation propagation, bounded batch isolation, pending health, and rejection of a same-ID/different-content Foundation event.
- TIA model-usage Foundation commit followed by simulated lost response, exact read-back before source acknowledgement, file-backed persistence across reopen, and caller-owned source transaction preservation.
- Witness PREPARED/local-append/COMMITTED happy path; lost PREPARE and FINALIZE response resolution; restart/reconciliation of prepared intents; corrupt-local-chain rejection; stale-head and concurrent-prepare rejection; replay with changed envelope rejection.
- Adversarial witness tests for local database rollback against a retained witness high-water mark, scope mutation, truncated witness head, tampered prepared envelope, and witness outage.
- Anchor tests for stale local backup detection against a newer external anchor, compare-and-set conflict, restart/resume of unanchored events, and permission gating.

The remaining gaps are not a reason to rewrite the current tests. They concern cross-component evidence, adapter durability, stronger unknown-outcome/read-back semantics, and end-to-end completeness/receipt verification.

## 2. Existing test evidence (do not duplicate without a new failure hypothesis)

| Area | Existing test evidence | Boundary |
|---|---|---|
| Reconciliation relay | `tests/test_tia_reconciliation_outbox.py`: append then acknowledgement failure; retry without duplicate; cancellation; batch isolation; append-committed/response-lost exact read-back; read-back unavailable remains pending; duplicate same-ID read-back ambiguity rejected by PR #779 | Memory outbox and in-memory Foundation repository; not an independent Foundation/Witness service |
| Provider-usage relay | Same test module: settlement/outbox atomicity, append failure leaves pending, acknowledgement cancellation then retry, lifecycle event relay | SQLite reference usage guard plus in-memory Foundation |
| Model-usage relay | `tests/test_tia_model_usage_audit.py`: durable Foundation commit with simulated lost response; exact event confirmed before ack; incomplete read remains pending; duplicate same-ID read and conflicting immutable event rejected; Foundation database close/reopen; caller transaction rejection without rollback; retry no duplicate | Two SQLite reference stores; no independent witness acceptance |
| Witness protocol | `tests/test_group_tool_audit_witness.py`: in-memory lost prepare/finalize responses; test-only SQLite PREPARED/COMMITTED restart; durable SQLite lost-prepare/lost-finalize responses resolved after reopen; independent-connection prepare/finalize concurrency; distinct stream heads | Coordinator plus in-memory witness and test-only SQLite adapter; no production witness durability/anti-rollback evidence |
| Adversarial witness | `tests/test_group_tool_audit_witness_adversarial.py`: stale local backup vs witness high-water; scope mutation; witness head truncation; tampered prepared envelope; witness outage | In-memory witness state is deliberately retained outside local SQLite backup; not a real independent failure domain |
| Anchor | `tests/test_group_tool_audit_anchor.py`: anchor CAS conflict, stale local backup detection, matching restore, restart/resume and authorization | In-memory anchor store; no independently durable production anchor |

## 3. Evidence gaps and candidate conformance work

The following are candidate additions only. They should be implemented after review confirms the behavior is not already covered elsewhere and the exact port contract is approved.

| ID | Candidate scenario | Why existing evidence is insufficient | Acceptance assertion |
|---|---|---|---|
| GAP-01 — COVERED | Reconciliation relay: append throws after a durable Foundation commit; read-back returns the exact immutable event | `test_reconciliation_append_committed_then_response_lost_is_confirmed_before_ack` | One Foundation event; source acknowledged only after exact read-back; repeat relay creates no duplicate |
| GAP-02 — COVERED | Foundation read-back itself fails or returns incomplete/ambiguous data after an append exception | `test_reconciliation_append_and_readback_unknown_outcome_stays_pending` | Source row remains pending; uncertainty is preserved; retry resolves the exact existing event |
| GAP-03 — COVERED | Model-usage relay: same event ID exists but immutable fields differ or duplicate same-ID reads are returned | `test_conflicting_existing_foundation_event_id_is_not_acknowledged` and `test_ambiguous_duplicate_foundation_read_is_not_acknowledged` | No source acknowledgement; conflict/ambiguity fails closed |
| GAP-04 — COVERED by PR #779 | Reconciliation destination read returns duplicate same-ID entries or ambiguous resource-filter results | `test_duplicate_same_id_foundation_readback_is_ambiguous_and_not_acknowledged`; PR #779 changed `_append_or_confirm` to require exactly one exact match | Ambiguity fails closed; source outbox remains pending |
| GAP-05 — COVERED by PR #781 | Durable SQLite test-witness adapter: independent-connection concurrency, PREPARED/COMMITTED restart, and unknown response after durable commit | `test_prepare_response_lost_after_durable_commit_reopens_and_confirms_same_intent`; `test_finalize_response_lost_after_durable_commit_reopens_and_confirms_same_receipt`; existing separate-connection concurrency/restart tests | Same intent/receipt resolves after reopen; one stream head advance; explicitly test-only |
| GAP-06 | Foundation TIA relay event enters the Group Tool witness protocol and can be reconciled back to source outbox state | Current TIA relay appends to Foundation audit repository; Group Tool witness tests exercise a separate audit sink/coordinator path. No end-to-end bridge test was identified in the inspected files | For a defined event class, prove source event → Foundation record → witness intent/COMMITTED receipt → source terminal state, including each crash boundary |
| GAP-07 | Reconciliation inventory for missing or lagging events across source outboxes, Foundation audit and witness history | Relay health snapshots expose pending/delivered/oldest pending; anchor health exposes local chain vs anchor. Neither is a cross-store completeness proof | Detect missing, duplicate, conflicting, or unwitnessed event IDs and report a payload-free scoped gap |
| GAP-08 | Receipt authenticity and history pagination/omission | Current witness receipt is a typed data record; current append port does not enumerate complete committed history. The proposed `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md` specifies the missing boundary | No event may be marked fully witnessed from field equality alone; verify authenticated receipt, manifest range/count/root, page continuity and high-water |
| GAP-09 | Restore with local database newer than the trusted witness/recovery checkpoint, and checkpoint-write response lost | Stale local backup against newer witness is covered; inverse skew and unknown trusted-checkpoint advancement are not demonstrated in the inspected anchor/witness tests | Detect divergent recovery points; resolve the same checkpoint candidate idempotently; never lower trusted high-water |
| GAP-10 | Alert/incident lifecycle from relay/witness lag and proof gaps | Current relay snapshots and anchor health probe are caller-operated; repository map says no automatic TIA relay health wiring or scheduler/alert delivery is established | Exact Business-scoped health evidence, incident deduplication, recovery/closure semantics and independent operator escalation |

## 4. Priority and sequencing

Recommended order, subject to Architecture/Security review:

1. **GAP-01 through GAP-05 are covered on current main** by reconciliation/model-usage reference tests, PR #779 and PR #781. Do not duplicate these scenarios without a new failure hypothesis.
2. **GAP-06 and GAP-07:** next design/review items — decide event-class coverage and the Foundation-to-witness bridge/reconciliation inventory. Do not silently assume every Foundation event is witnessed.
3. **GAP-08 and GAP-09:** implement only after the proposed history-proof, receipt and recovery contracts are reviewed and approved.
4. **GAP-10:** leave operational wiring gated until operator roles, permissions, retention, alert delivery and incident lifecycle are approved.

## 5. Non-authorization and status

This inventory does not assert that the listed gaps are exhaustive across the repository; it is bounded to the named files and source paths inspected. GAP-01 through GAP-05 are now covered by the named current-main tests/PRs #779 and #781. GAP-06 through GAP-10 remain candidate work and are not claimed as implemented or run.

No runtime, schema, provider, cryptographic algorithm, signer/verifier, key custody, production database, alerting provider, retention service, scheduler, credential, or deployment is selected or authorized. SQLite and in-memory components remain reference/development/test-only. W1/#521 and Phase 6 remain open. TIA production integration remains gated by the Group-first execution sequence.
