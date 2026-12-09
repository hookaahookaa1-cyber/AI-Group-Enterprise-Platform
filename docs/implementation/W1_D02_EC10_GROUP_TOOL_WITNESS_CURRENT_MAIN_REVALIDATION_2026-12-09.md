# W1 D02 EC-10 — Group Tool Witness Current-Main Revalidation

**Date:** 2026-12-09  
**Baseline:** `main` at `13aefed17a0f7dc41b4bb7dca7a0cbcd83e5b6fb`  
**Status:** Source revalidation only — D02 technical acceptance NOT GRANTED  
**Policy authority:** D05-W1-EC10-001, APPROVE-WITH-CONDITIONS for the bounded Group Tool execution/witness evidence family only.

## 1. Executive determination

Current main enforces a witnessed Group Tool append path at the broker/factory boundary, but it does not establish a production witness or anchor service.

The current source has:
- immutable, payload-minimized `PreparedGroupToolAuditEvent` records and a local SQLite append-only hash chain/outbox;
- a fail-closed `AuditAppendWitnessCoordinator` that requires a witness-store Protocol and Foundation-bound authorizer;
- a `GroupToolBroker` that uses a witnessed audit sink;
- a Foundation composition factory that accepts a witness-store dependency but does not select or provision an implementation;
- a separate `AuditWitnessHistoryReader` with signed manifest/page/checkpoint verification and bounded read-only pagination;
- a separate `AuditAnchorStore` Protocol for independently controlled chain anchoring.

The central gap remains: `AuditAppendWitnessStore` exposes point reads, stream head, prepare/finalize and unresolved `list_prepared`, but not authenticated complete committed-history enumeration or cryptographic receipt verification in its runtime contract. The history-proof reader is a separate protocol and is not integrated with the append coordinator or a concrete provider. The anchor store is also a Protocol. In-memory and test SQLite stores do not prove independent production durability or failure-domain separation.

Therefore EC-10 remains policy-approved-with-conditions only. EC-11 recovery verification cannot use the existence of a separate history module to claim EC-10 complete-history proof. No witness/anchor provider, signing key, credential, restore, replay or production activation is authorized.

## 2. D05 bounded evidence boundary

D05-W1-EC10-001 approves the following distinct evidence layers:

1. Immutable Group Tool `PreparedGroupToolAuditEvent` outcomes: `started`, `completed`, `idempotent_replay`, `failed`, `outcome_unknown`.
2. Per-event witness intent and receipt lifecycle: `PREPARED` and `COMMITTED`.
3. Local outbox states: `PENDING_WITNESS`, `WITNESSED`, `LOCAL_COMMITTED`, `COMPLETED`.
4. Related Group Tool local hash-chain verification.
5. Separate signed/monotonic `AuditChainAnchor` checkpoint records, only where a conforming independent anchor exists.
6. Witness-history manifests, ordered pages, committed entries and final receipts as a distinct history-proof evidence family.

These are not Foundation `AuditEvent`, TIA `tia.tool.invoke`, provider-usage or EC-11 recovery records. Correlation does not merge the streams or prove complete coverage.

## 3. Current-main source inventory

| Source | Current-main blob SHA | Revalidated fact |
|---|---|---|
| `src/group_operating_systems/tools/audit.py` | `f1c4979277624d51b3f486b5ff0914009285616a` | Immutable payload-free event envelope and SQLite reference append/hash-chain/outbox. |
| `src/group_operating_systems/tools/broker.py` | `9b3dca0d41b21dc260ee48d9b0831a397df3a4a0` | Broker consumes a witnessed audit sink and exposes reconciliation-required behavior for uncertain writes. |
| `src/group_operating_systems/tools/audit_witness.py` | `7a753cd0be1c9bff63be9b239bf675058e76fde9` | Witness Protocol, in-memory test store, Foundation-bound authorizer/coordinator and witnessed sink adapter. |
| `src/group_operating_systems/tools/foundation_context.py` | `20578eee0258ccf710c76e9a2d5d8a89b7d786af` | Factory wires Foundation context, local SQLite audit, witness coordinator and witnessed sink; caller supplies witness store and audit connection. |
| `src/group_operating_systems/tools/audit_witness_history.py` | `343a11794b87f92730f6dc4cef4581a22dac8c11` | Separate signed manifest/page/checkpoint history verifier and read-only loader. |
| `src/group_operating_systems/tools/audit_witness_proof.py` | `3c8e067be81c9d69d6606555a4cea75e0b8efe2f` | Domain-separated Ed25519 proof primitives. |
| `src/group_operating_systems/tools/audit_anchor.py` | `45b1bb938e08f8e0c5807040e40a8e6f217630ef` | Independent anchor Protocol and coordinator; no concrete production store identified. |
| `tests/test_group_tool_audit_witness.py` | `54a8dd933f75c8feee304f8c2d527111d072645b` | Deterministic witness coordinator fault tests. |
| `docs/architecture/PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md` | `7dc419e623a2b0c13559e1314ee32cdf86eeb508` | Production witness adapter requirements and independent failure-domain boundary. |
| `docs/architecture/INDEPENDENT_AUDIT_ANCHOR_ADAPTER_CONTRACT.md` | `bc0fffc060bc782a9122153652a67f7571bbbd42` | Provider-neutral independent anchor requirements; no provider selection. |
| `docs/implementation/W1_D05_EC10_GROUP_TOOL_EXECUTION_WITNESS_DECISION.md` | `fe0d50cce369c7c0cfcc3fa8c92a8539df5db305` | D05 bounded evidence approval and explicit technical blockers. |

## 4. Current witness append path

### 4.1 Local event

- `PreparedGroupToolAuditEvent` binds sequence, event ID, principal/employee, task/correlation, Group/Company/Business, tool reference, idempotency key, payload digest, outcome, approval reference, timestamp and previous/event hashes.
- `SQLiteGroupToolAuditSink.append_prepared` starts a local transaction, compares the expected sequence and previous hash with the current local head, then inserts the immutable event and local outbox evidence.
- This proves only the reference database transaction. It does not prove an external provider effect or an independent witness.

### 4.2 Witness coordinator

- `AuditAppendWitnessCoordinator` requires the local SQLite reference sink, `AuditAppendWitnessStore` and Foundation-bound authorizer.
- It validates the witness store's returned intent against the exact immutable event envelope and validates the returned receipt's event identity, sequence, hash and COMMITTED state.
- The protocol surface is `read_intent`, `read_head`, `prepare_intent`, `finalize_intent`, `list_prepared`.
- The in-memory implementation is explicitly a test double without durability or anti-rollback guarantees.
- Structural validation of typed receipt fields is not cryptographic verification of the receipt signature or proof of an independently authenticated witness history.

### 4.3 Foundation composition

`build_foundation_group_tool_broker` constructs the local SQLite audit sink, Foundation witness authorizer, coordinator and witnessed sink, then injects them into GroupToolBroker. It accepts `witness_store` and `audit_connection` from the caller; it does not select, provision, deploy or independently administer a production witness provider or audit database. A factory accepting a port is not proof of production configuration.

## 5. Complete-history proof remains a separate unresolved integration

Current main includes `audit_witness_history.py`:
- `AuditWitnessHistoryReader` reads a manifest, trusted checkpoint and manifest-pinned pages.
- `load_and_verify_history` bounds page count, rejects missing/mismatched manifest or checkpoint, checks page identity and cursor progression, then verifies the signed history package.
- `audit_witness_proof.py` defines domain-separated proof primitives for manifests, pages, receipts, checkpoints and key lineage.

But the history reader is not part of `AuditAppendWitnessStore` or `AuditAppendWitnessCoordinator`. It has a separate provider Protocol and no concrete production reader identified. A signed page format does not itself establish provider completeness, immutable snapshot behavior, independent administration, trusted key bootstrap or receipt provenance.

Accordingly:
- Do not claim that the append witness store exposes full committed history.
- Do not infer that a structurally matching COMMITTED receipt is authenticated unless the appropriate proof verifier and trusted key resolution are applied.
- Do not use EC-11's recovery reader as a substitute for the EC-10 witness-history provider.
- Recovery/witness comparison requires both source packages to be independently verified, complete, scope-bound and trusted.

## 6. Anchor boundary

`AuditAnchorStore` is a Protocol exposing latest-anchor read and compare-and-set. `AuditChainAnchorCoordinator` verifies the local hash chain and compares a selected sequence/hash with the separately supplied anchor port.

The contract explicitly requires production anchor storage to be outside the audit database. No concrete provider, independent administration, anti-rollback mechanism, backup/restore or production anchor composition is selected by this review. A local hash chain alone is not an independent anchor.

## 7. Failure and replay safeguards

Existing source/tests characterize witnessed append order, unknown prepare/finalize response resolution using the same intent, conflicting witness intent, local commit ambiguity and fail-closed behavior. They are deterministic reference tests.

Required production conformance still includes:
- prepare commit then lost response; resolve the same immutable intent, never mint a new ID;
- local append commit then lost response; reconcile exact local event and witness intent;
- finalize commit then lost response; confirm exact authenticated receipt and immutable event binding;
- witness outage, unavailable lookup, duplicate/conflicting intent, wrong sequence/hash, malformed receipt and stale local head;
- crash/restart at every boundary, with no blind replay or local append without the required witness state;
- provider rollback, truncated history, non-advancing/replayed cursor, conflicting manifest/page, untrusted/revoked key and unavailable checkpoint;
- anchor compare-and-set conflict, rollback, unavailable anchor and common-mode failure.

No reference test proves production durability, provider independence, trusted key lifecycle or separate failure domains.

## 8. Required D01 / D02 / D04 / Architecture-Security evidence

- **D02:** extend or formally reconcile the witness contract with authenticated committed-history enumeration and cryptographic receipt verification; define exact intent/receipt transaction and acknowledgement semantics; map production adapter and trusted principal; integrate history proof only through an accepted boundary.
- **D01:** define pending witness, unknown prepare/finalize, quarantine, monitoring, escalation and no-blind-replay runbooks; identify who may inspect and resolve ambiguous witness state.
- **D04:** classify/minimize witness intent, receipt, actor, task, scope, event digest and chain metadata; define retention, legal hold, deletion protection, export and historical access.
- **Architecture/Security:** prove separate storage and recovery authority, independent admin, authenticated complete history, trusted key custody/rotation/revocation, anti-rollback, backup/restore, exact Foundation scope and failure-domain independence.
- **EC-11:** maintain recovery/witness separation and append-blocked restore until both sources are independently verified.
- **AD-040:** independent assurance remains separate; this packet is not certification.

## 9. Status and non-authorization

EC-10 remains **BOUNDED POLICY APPROVAL / REFERENCE APPEND COORDINATOR ONLY — PRODUCTION WITNESS AND ANCHOR NOT PROVEN**. D05-W1-EC10-001 does not accept D02 or Architecture/Security technical contracts.

No witness/anchor provider, storage, account, credential, signing key, trust root, permission, retention, export, recovery bridge, restore/replay, append-unblock, deployment or production activation is approved.

No runtime, test, schema, API, permission, provider, credential, key, telemetry, retention, export, replay, restore, deployment or production behavior changed. No application tests were run. W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 NOT ACCEPTED; production gates NOT PROVEN; TIA production integration remains after accepted W7.
