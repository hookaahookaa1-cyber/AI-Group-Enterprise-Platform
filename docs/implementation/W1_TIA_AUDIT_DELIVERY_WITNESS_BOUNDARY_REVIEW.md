# W1 review: TIA audit delivery to independent witness boundary

**Status:** Assistant source review for Architecture / Security / Operations; draft, not an approved contract  
**Review date:** 2026-12-03  
**Revalidation snapshot:** `main` at `79bd9e829151b945612dc07eb80aa3466ecc3d0a`  
**Scope:** TIA reconciliation and model-usage audit relays, Foundation audit append/read APIs, Group Tool audit anchor and append-witness reference protocol, and the proposed History-Proof/recovery-source boundaries  
**Non-goals:** Runtime changes, cryptographic design approval, provider selection, production deployment, or W1 acceptance

## 1. Executive finding

The reviewed TIA relays implement a useful local-to-Foundation delivery pattern: deterministic destination event identity, append-or-confirm behavior, and source-outbox acknowledgement only after a successful append or an exact existing-event match. This narrows duplicate-delivery risk across a process interruption between Foundation append and source acknowledgement.

That boundary is not the same as independent witnessed-history acceptance. The TIA relay code reviewed here calls the Foundation `RegistryRepository.append_audit` / `list_audit_events` interface. It does not itself call the Group Tool `AuditAppendWitnessCoordinator`, create a witness intent, obtain a cryptographically verified receipt, or prove that every Foundation audit event is represented in an independently retained complete-history manifest and recovery source.

The current witness implementation reviewed is explicitly an in-memory conformance double. The separate anchor coordinator stores a sequence/hash checkpoint through an `AuditAnchorStore` port; it is not a complete event-history replication or receipt-verification mechanism. These are distinct controls and must not be conflated.

## 2. Source-backed current behavior

### 2.1 Reconciliation outbox relay

`src/tia/agents/reconciliation_outbox.py`:
- Converts a pending reconciliation outbox row into a Foundation `AuditEvent` with deterministic ID `tia-reconciliation-outbox:<event_id>`.
- Calls Foundation `append_audit`.
- If append raises an ordinary `Exception`, reads events filtered by resource type and resource ID, then requires an exact event-ID and dataclass equality match before treating the append as already successful.
- Acknowledges the source row only after append or exact-match confirmation.
- Also exposes bounded batch delivery with per-event exception isolation and payload-free pending/delivered/oldest-pending health data.
- Provider-usage events use a parallel append-or-confirm and acknowledge-after-confirm sequence.

This supports idempotent retry for the specific event identity/content under the current Foundation repository behavior. It does not make the two stores one transaction.

### 2.2 Model-usage audit relay

`src/tia/agents/model_usage_audit.py`:
- Resolves and freezes the Foundation actor identity in the source outbox before the first external append.
- Constructs a deterministic Foundation event from an allowlisted metadata set; the code explicitly avoids serializing `details_json`, prompts, tokens, costs, or outputs into the reason field.
- Checks for an existing event and compares immutable fields before append.
- Where the Foundation repository exposes an idle SQLite connection and transaction context, lets the repository own transaction/commit; otherwise preserves the established shared-connection path.
- On ordinary append/commit exceptions, rolls back any open Foundation transaction, refreshes the repository read model when available, and rechecks for an exact prior commit.
- Acknowledges the source outbox in a separate source transaction after append/confirmation. Acknowledgement uses a compare-and-set condition on PENDING state and validates an already-DELIVERED row against its Foundation event ID.
- Batch relay isolates ordinary per-event exceptions and leaves failed records pending; cancellation-like `BaseException` is not swallowed by the per-event `except Exception`.

This is stronger than blind retry, but remains a two-boundary relay protocol. It is not independent witness acceptance.

### 2.3 Foundation audit and independent witness/anchor

- The Foundation repository API exposes append and filtered list operations. The TIA relay uses these APIs as its delivery destination.
- `AuditChainAnchorCoordinator` verifies the local Group Tool chain, reads an independent latest sequence/hash anchor, checks the local hash at the prior anchored sequence, and advances the anchor with expected-sequence compare-and-set.
- The anchor coordinator detects a local chain behind or inconsistent with the prior anchor. Its result reports the number of local events newer than the anchor.
- `AuditAppendWitnessCoordinator` uses a PREPARED → local append → COMMITTED protocol with a stable event/intent ID, canonical privacy-minimized envelope, expected-head checks, and read-after-unknown behavior in its coordinator.
- The concrete `InMemoryAuditAppendWitnessStore` is explicitly a thread-safe test double without durability or anti-rollback guarantees. The production adapter remains a separate unselected port.

## 3. Failure boundaries and what current behavior establishes

| Failure window | Current evidence / safe interpretation | Remaining proof |
|---|---|---|
| Foundation append succeeds; source acknowledgement fails or process stops | Deterministic event identity permits a later exact-match check before acknowledgement | Durable destination read-after-write and complete lookup behavior under the approved production adapter |
| Append response is lost after destination commit | Reconciliation relay catches ordinary append exceptions and checks the exact destination event; model-usage relay performs pre-check, append, then re-check after ordinary exception | Explicit typed outcome classification, bounded read consistency contract, and conformance against a real destination |
| Destination has same event ID but different content | Exact-match comparison rejects it rather than treating it as delivered | Consistent conflict evidence, quarantine/incident integration and operator review |
| Source acknowledgement commits but response is lost | Source state can be reread on the next pass; model-usage CAS recognizes an already-delivered row only when its stored Foundation event ID matches | Exact adapter-level lost-ack tests and cross-store recovery proof |
| Foundation accepts event but independent witness is unavailable | The TIA relay path reviewed does not establish that witness acceptance is part of its success condition | A governed bridge/transaction protocol that proves which Foundation events are witnessed, with fail-closed semantics where required |
| Witness prepare/finalize response is lost | Reference coordinator and in-memory test double model stable intent lookup and retry | Durable independent witness adapter, authenticated receipt, restart and rollback tests |
| Local Foundation database restored behind a prior independent anchor | Anchor coordinator can detect a local chain behind the anchor when its local chain and anchor refer to the same stream | Complete event-history recovery source, anti-rollback trust material, proof of non-omission and controlled restore |
| Foundation event exists but was never included in a witness stream | Current TIA relay success can still mean only “appended to Foundation” | Reconciliation inventory comparing source outboxes, Foundation append history, witness manifests and recovery-source records |

## 4. Important distinctions

1. **Source outbox delivery state is not a witness receipt.** A `DELIVERED` state records that the relay's Foundation append/confirmation step completed under its local contract.
2. **Foundation append is not independent durability.** It is the destination interface currently used by the TIA relay; the source review does not establish that Foundation storage is failure-domain independent from the TIA source database.
3. **A sequence/hash anchor is not a full history proof.** A checkpoint can detect some rollback/tampering relative to a trusted prior head, but by itself does not prove complete retained event metadata, pagination non-omission, receipt authenticity or independent recovery.
4. **An in-memory witness double is not a production witness.** It demonstrates coordinator protocol behavior only.
5. **Local relay health is not end-to-end acceptance.** Pending counts, delivered counts and oldest-pending age do not prove that destination history is complete, independently witnessed or recoverable.

## 5. Architecture and Security decisions required before runtime changes

1. Define the authoritative event lifecycle and vocabulary: source-committed, Foundation-appended, witness-PREPARED, local-chain-committed, witness-COMMITTED, receipt-verified, recovery-retained, and unknown. Avoid one ambiguous `DELIVERED` label for multiple trust boundaries.
2. Decide whether every Foundation audit event is required to be witnessed, which event classes are in scope, and what operations must fail closed during witness/recovery unavailability.
3. Specify stable event identity and immutable content fingerprint across source outbox, Foundation event, witness intent, receipt and recovery record. Define conflict behavior; never mint a new ID to escape an unknown outcome.
4. Define the bridge from Foundation append to witness acceptance: ordering, authorization revalidation, privacy-minimized envelope, crash recovery, and whether a source event may be acknowledged before or only after the required witness state.
5. Define read-after-unknown consistency and lookup semantics for each destination, including pagination, retention windows and the exact-match fields required before acknowledging.
6. Define how concurrent writers obtain a single stream sequence and how stale prepared intents, duplicate IDs, mismatched payloads and epoch transitions are resolved.
7. Define authenticated receipt verification, canonical bytes/versioning, trust bootstrap, key rotation/revocation and historical verification. No algorithm or key provider is selected by this review.
8. Define independent recovery-source records and proof coverage: sequence ranges, counts, ordering, previous-hash links, terminal head, scope/stream/epoch, receipt references and omission detection.
9. Define failure-domain independence, administrative separation, retention/legal hold, export, privacy minimization and deletion policy.
10. Define production composition so the in-memory test double cannot be selected, plus monitoring for witness lag, unresolved intents, receipt failures, history gaps and recovery-source divergence.

## 6. Minimum future conformance scenarios

- Foundation append committed, response lost, exact read-back succeeds; source acknowledgement occurs once.
- Foundation append rejected before commit; source event remains pending.
- Same event ID with different immutable content; no acknowledgement and integrity incident.
- Foundation append succeeds, source acknowledgement fails before commit; retry confirms the same event.
- Source acknowledgement commits, response is lost; retry recognizes the same terminal destination reference.
- Destination read-back unavailable or incomplete; outcome remains unknown and no blind replay occurs.
- Witness prepare commits but response is lost; same intent ID and exact envelope resolve the outcome.
- Witness finalize commits but response is lost; receipt/state is reread and verified for the same intent.
- Two concurrent appends race for one stream head; exactly one expected-head transition succeeds.
- Foundation event is present but omitted from witness history; completeness verifier detects the gap.
- Witness receipt is invalid, stale, revoked under policy, or bound to another scope/sequence/hash; event is not marked fully witnessed.
- Local database rollback occurs while independent witness and recovery history remain intact; restore detects lower/stale local state.
- Recovery export omits, duplicates, reorders or truncates a page; full-history verification fails closed.
- Process and witness-service restarts occur at every PREPARED/local-commit/COMMITTED boundary.
- Alert delivery, escalation, evidence preservation and independent reviewer workflow are exercised.

## 7. Recommendation and non-authorization

Keep this as a bounded review, not a runtime change. Preserve the existing append-or-confirm behavior as useful Foundation-delivery evidence, while explicitly separating it from witness and recovery acceptance. The next implementation step should wait for Architecture/Security decisions on lifecycle semantics, witness coverage, authenticated receipts and recovery completeness.

No production provider, database, signer/verifier, KMS/HSM, retention system, scheduler, alerting service, numeric SLO/RTO/RPO, credential or deployment is selected or authorized. No cryptographic profile or distributed transaction mechanism is prescribed. W1/#521 and Phase 6 remain open; SQLite and in-memory witness components remain reference/development/test-only.


## 8. Current-main source and test revalidation — 2026-12-03

Re-read the current-main relay, witness, anchor, schema and focused test paths before refreshing this review:

- `ReconciliationOutboxRelay` uses deterministic Foundation event IDs, exact event-ID/content confirmation after ordinary append errors, and source acknowledgement only after append or exact-match confirmation. Its batch path isolates ordinary event failures and leaves failed rows pending; it does not make the TIA source store and Foundation one transaction.
- `SQLiteModelUsageAuditOutboxRelay` freezes the Foundation actor identity in the outbox, emits an allowlisted payload-free reason, checks exact immutable event fields, resolves ordinary append/commit exceptions by rollback/read-back, and acknowledges the source row in a separate transaction using PENDING→DELIVERED compare-and-set.
- Focused reconciliation tests cover append-before-ack interruption, lost append response, read-back unavailable/ambiguous/duplicate cases, conflicting event IDs, cancellation, batch isolation and provider-usage settlement/outbox atomicity. Model-usage tests cover lost append/commit/ack responses, incomplete reads, conflicts, actor resolution, restart and batch isolation.
- `AuditAppendWitnessCoordinator` still implements PREPARED → local append → COMMITTED with stable intent identity and read-after-unknown behavior. Its concrete `InMemoryAuditAppendWitnessStore` remains a thread-safe test double only; witness tests exercise retries, concurrency, restart-shaped coordinator recovery, stale heads and envelope binding against that reference store.
- `AuditChainAnchorCoordinator` verifies the local chain and advances an `AuditAnchorStore` by expected-sequence compare-and-set. Current anchor tests use an in-memory anchor store and cover rollback/tamper, unknown response, missing-middle events and resume; they do not instantiate an independent production anchor provider.
- `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md` remains a separate proposed extension for complete committed-history manifests, pages, authenticated receipts and trusted checkpoints. The current five-operation append-witness port and coordinator do not implement that extension.
- The production witness contract and recovery-source contract remain separate boundaries. A successful TIA relay result means Foundation append/confirmation only; it does not mean witness receipt verification, complete-history inclusion or independent recovery retention.
- The current W1 matrix already records GAP-06–GAP-10 review outcomes. The refreshed notes below link the two W1 1B reviews without creating new gap IDs or changing their open status.

**Disposition:** preserve append-or-confirm as useful Foundation-delivery evidence, while keeping source outbox delivery, Foundation append, witness commit/receipt, complete-history proof, trusted checkpoint and recovery-source retention as distinct states. No runtime bridge, production adapter, crypto profile, provider, key custody, trust root, schema or deployment change is authorized. W1 1B, Issue #521 and Phase 6/Issue #455 remain open/gated.
