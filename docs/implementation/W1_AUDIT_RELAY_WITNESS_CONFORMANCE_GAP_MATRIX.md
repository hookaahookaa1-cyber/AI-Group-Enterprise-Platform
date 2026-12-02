# W1 audit relay and witness conformance evidence-gap matrix

**Status:** Bounded source/test inventory for Architecture, Security and W1 acceptance review  
**Review date:** 2026-12-02  
**Baseline:** `main` at `f977f9158999d78e37db6116a06d9cefcad0d58c`  
**Scope:** Existing TIA reconciliation/model-usage relay tests, Group Tool witness protocol tests, adversarial witness tests and anchor tests  
**Non-goals:** Runtime changes, new cryptographic profile, production adapter certification, provider selection, or W1 acceptance

## 1. Executive summary

The repository already contains meaningful reference-path coverage. This review deliberately avoids duplicating it.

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
| Reconciliation relay | `tests/test_tia_reconciliation_outbox.py`: append then acknowledgement failure; retry without duplicate; cancellation; batch isolation; conflicting existing event not acknowledged | Memory outbox and in-memory Foundation repository; not an independent Foundation/Witness service |
| Provider-usage relay | Same test module: settlement/outbox atomicity, append failure leaves pending, acknowledgement cancellation then retry, lifecycle event relay | SQLite reference usage guard plus in-memory Foundation |
| Model-usage relay | `tests/test_tia_model_usage_audit.py`: durable Foundation commit with simulated lost response; exact event confirmed before ack; Foundation database close/reopen; caller transaction rejection without rollback; retry no duplicate | Two SQLite reference stores; no independent witness acceptance |
| Witness protocol | `tests/test_group_tool_audit_witness.py`: lost prepare/finalize responses; crash after prepare; crash after local commit; recovery; corrupt local chain; stale head; concurrent prepare; changed-envelope replay rejection | Coordinator plus in-memory witness; a test-only SQLite witness adapter is also present in the test module |
| Adversarial witness | `tests/test_group_tool_audit_witness_adversarial.py`: stale local backup vs witness high-water; scope mutation; witness head truncation; tampered prepared envelope; witness outage | In-memory witness state is deliberately retained outside local SQLite backup; not a real independent failure domain |
| Anchor | `tests/test_group_tool_audit_anchor.py`: anchor CAS conflict, stale local backup detection, matching restore, restart/resume and authorization | In-memory anchor store; no independently durable production anchor |

## 3. Evidence gaps and candidate conformance work

The following are candidate additions only. They should be implemented after review confirms the behavior is not already covered elsewhere and the exact port contract is approved.

| ID | Candidate scenario | Why existing evidence is insufficient | Acceptance assertion |
|---|---|---|---|
| GAP-01 | Reconciliation relay: append throws after a durable Foundation commit; read-back returns the exact immutable event | The existing reconciliation test covers acknowledgement failure after append, and a separate test covers a pre-commit append failure. Model-usage has explicit commit-then-lost-response coverage; the same failure injection is not demonstrated in the inspected reconciliation test | One Foundation event, source acknowledged only after exact read-back, repeat relay creates no duplicate |
| GAP-02 | Foundation read-back itself fails or returns incomplete/ambiguous data after an append exception | Current code depends on `list_audit_events`; a failure here must remain an unknown outcome, not be treated as proof of non-commit | Source row remains pending; original uncertainty is preserved; no new identity is minted; retry can resolve exact event |
| GAP-03 | Model-usage relay: same event ID exists but immutable fields differ | Reconciliation relay has explicit conflicting-event coverage; inspected model-usage tests show exact matching/lost-response behavior, but no direct same-ID/different-content model-usage regression was found in the inspected module | No source acknowledgement; conflict is surfaced as integrity/reconciliation-required |
| GAP-04 | Destination read returns duplicate same-ID entries or ambiguous resource-filter results | Existing exact-match tests use ordinary repository results; the behavior for an ambiguous destination read is not demonstrated in the inspected tests | Ambiguity fails closed; no acknowledgement |
| GAP-05 | Durable witness adapter: independent-connection concurrency, process restart at PREPARED and COMMITTED, and unknown response after durable commit | A SQLite witness test adapter exists in `tests/test_group_tool_audit_witness.py`; coordinator unknown-response tests shown use the in-memory store. This is still test-only and not production evidence | Same intent ID resolves after reopen; one stream head advance; conflicting envelope rejected; explicitly label test-only |
| GAP-06 | Foundation TIA relay event enters the Group Tool witness protocol and can be reconciled back to source outbox state | Current TIA relay appends to Foundation audit repository; Group Tool witness tests exercise a separate audit sink/coordinator path. No end-to-end bridge test was identified in the inspected files | For a defined event class, prove source event → Foundation record → witness intent/COMMITTED receipt → source terminal state, including each crash boundary |
| GAP-07 | Reconciliation inventory for missing or lagging events across source outboxes, Foundation audit and witness history | Relay health snapshots expose pending/delivered/oldest pending; anchor health exposes local chain vs anchor. Neither is a cross-store completeness proof | Detect missing, duplicate, conflicting, or unwitnessed event IDs and report a payload-free scoped gap |
| GAP-08 | Receipt authenticity and history pagination/omission | Current witness receipt is a typed data record; current append port does not enumerate complete committed history. The proposed `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md` specifies the missing boundary | No event may be marked fully witnessed from field equality alone; verify authenticated receipt, manifest range/count/root, page continuity and high-water |
| GAP-09 | Restore with local database newer than the trusted witness/recovery checkpoint, and checkpoint-write response lost | Stale local backup against newer witness is covered; inverse skew and unknown trusted-checkpoint advancement are not demonstrated in the inspected anchor/witness tests | Detect divergent recovery points; resolve the same checkpoint candidate idempotently; never lower trusted high-water |
| GAP-10 | Alert/incident lifecycle from relay/witness lag and proof gaps | Current relay snapshots and anchor health probe are caller-operated; repository map says no automatic TIA relay health wiring or scheduler/alert delivery is established | Exact Business-scoped health evidence, incident deduplication, recovery/closure semantics and independent operator escalation |

## 4. Priority and sequencing

Recommended order, subject to Architecture/Security review:

1. **GAP-01 through GAP-04:** strengthen the existing TIA → Foundation reference relay semantics. These are bounded and can be tested without choosing a production provider.
2. **GAP-05:** exercise the test-only durable SQLite witness adapter across independent connections and restarts. This improves reference conformance only.
3. **GAP-06 and GAP-07:** decide and specify the event-class coverage and the bridge/reconciliation inventory. This is the key missing integration contract; do not silently assume every Foundation event is witnessed.
4. **GAP-08 and GAP-09:** implement only after the proposed history-proof, receipt and recovery contracts are reviewed and approved.
5. **GAP-10:** leave operational wiring gated until operator roles, permissions, retention, alert delivery and incident lifecycle are approved.

## 5. Non-authorization and status

This inventory does not assert that the listed gaps are exhaustive across the repository; it is bounded to the named files and source paths inspected. It does not assert that any candidate test has been implemented or run.

No runtime, schema, provider, cryptographic algorithm, signer/verifier, key custody, production database, alerting provider, retention service, scheduler, credential, or deployment is selected or authorized. SQLite and in-memory components remain reference/development/test-only. W1/#521 and Phase 6 remain open. TIA production integration remains gated by the Group-first execution sequence.
