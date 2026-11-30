# Audit Anchor Operations, Monitoring & Recovery Contract

**Status:** Proposed operational contract — not a deployment or provider decision  
**Owner gate:** Issue #455  
**Depends on:** Independent Audit Anchor Adapter Contract; PR #462 history-integrity and receipt-verification tests  
**Scope:** Group Tool audit chain and future TIA/Foundation audit streams  
**Non-goals:** Selecting an anchor provider, database, KMS/HSM, retention product, alerting vendor, or production hosting design

## 1. Purpose and boundary

The adapter contract defines what an independent anchor must guarantee. This document defines how an operating service must observe, classify, recover, and report its anchoring state.

A successful local hash-chain check is not proof that the latest events are independently anchored. A successful append response is not proof of durable anchoring until the exact checkpoint is read back and its receipt is verified against independently provisioned trust material.

The current SQLite audit sink, in-memory anchor tests, fake HMAC receipts, and test-supplied high-water marks are reference/test components. They do not establish a production anchor, independent trust root, persistent checkpoint history, immutable retention, or disaster recovery.

## 2. Required operational signals

A conforming deployment must expose the following bounded metadata, partitioned by Group/Company/Business and stream/epoch where applicable:

| Signal | Meaning |
|---|---|
| `local_chain_valid` | Local hash-chain verification result |
| `local_sequence` | Current local audit sequence |
| `anchored_sequence` | Latest independently verified checkpoint sequence |
| `unanchored_event_count` | Local events after the verified anchor |
| `oldest_unanchored_at` | Timestamp of the oldest event not covered by a verified anchor |
| `anchor_age_seconds` | Age of the latest verified backend checkpoint |
| `last_successful_readback_at` | Last time exact checkpoint read-back and receipt verification succeeded |
| `anchor_backend_reachable` | Whether the configured anchor can be queried now |
| `receipt_verification_valid` | Whether receipt signature/attestation and exact checkpoint binding verify |
| `trusted_high_water_sequence` | Highest independently retained checkpoint known to the recovery verifier |
| `relay_pending_count` | Number of audit/outbox records awaiting relay |
| `oldest_relay_pending_seconds` | Age of the oldest pending relay record |
| `relay_last_success_at` | Last successful append, read-back, verification and acknowledgement cycle |
| `relay_unknown_outcome_count` | Calls whose append outcome is ambiguous and require idempotent reconciliation |
| `last_integrity_verification_at` | Last complete local-plus-independent history verification |

Operational endpoints and dashboards must not expose raw tool/provider payloads, secrets, credential material, signing keys, personal data, or unbounded event metadata.

## 3. State model

The runtime must distinguish integrity from freshness and availability. A single green/red boolean is insufficient.

- **HEALTHY:** local chain valid; latest checkpoint read back and verified; no configured freshness/count limit exceeded; no unresolved relay ambiguity.
- **UNANCHORED_TAIL:** local chain valid and matches the prior anchor, but one or more newer events are not yet anchored.
- **STALE_ANCHOR:** latest verified checkpoint exceeds a governed age limit, even if no new local event exists.
- **ANCHOR_UNAVAILABLE:** anchor cannot be queried or append/read-back cannot complete. The current state is unknown; do not report new records as anchored.
- **RECEIPT_INVALID:** signature/attestation, trusted key, checkpoint digest, stream/epoch, sequence, previous-anchor reference, or scope binding fails verification.
- **LOCAL_CHAIN_INVALID:** local hash-chain verification fails.
- **ROLLBACK_OR_TRUNCATION:** local history is behind an independently trusted high-water checkpoint, has a missing/reordered sequence, or cannot reproduce the anchored checkpoint.
- **RELAY_BACKLOG:** outbox records remain pending beyond a governed age/count limit.
- **RELAY_OUTCOME_UNKNOWN:** append may have committed but the caller did not receive a verified response; resolve by stable idempotency key and read-back, not by generating a new logical checkpoint.

States may coexist. For example, a valid local chain can also have an unavailable anchor and a relay backlog.

## 4. Threshold and action policy

This contract deliberately defines no numeric age, event-count, or retry threshold. Those values depend on business risk, operational capacity, retention requirements, and approved service objectives. They must be configured through the governed policy process, versioned, scoped, reviewed, and audited.

A policy must define:
- maximum anchor age;
- maximum unanchored event count and age;
- maximum relay backlog count and age;
- retry/backoff and escalation schedule;
- which operations require a fresh verified anchor;
- which high-risk operations are blocked when anchoring is stale, unavailable, invalid, or ambiguous;
- who may acknowledge an incident and who may authorize recovery.

The runtime must not invent permissive defaults. Missing, malformed, expired, or unreadable policy fails closed for operations whose policy requires a healthy anchor. Alerting must remain active even when business operations are blocked.

A healthy local chain with an unanchored tail is an integrity-valid but freshness-degraded state. Whether it blocks a particular operation is a governed policy decision; it must not be silently treated as fully anchored.

## 5. Relay processing contract

For each pending audit/outbox item:

1. Claim the item using a durable, bounded lease and stable idempotency key.
2. Validate exact Group/Company/Business, stream/epoch, sequence, event digest, previous checkpoint binding and payload-minimization rules.
3. Append the checkpoint to the independent anchor.
4. Read back by stable identity/idempotency key.
5. Verify receipt authenticity using separately provisioned trusted verification material.
6. Verify exact checkpoint fields and chain linkage.
7. Acknowledge the local outbox item only after all prior steps succeed.

Failure rules:
- Before append is attempted: release/retry according to policy.
- Append definitely rejected: preserve the item and record a bounded failure classification.
- Append timeout or connection loss after request submission: mark outcome unknown; query by idempotency/checkpoint identity before retry.
- Append may have committed but read-back is unavailable: do not acknowledge; retry read-back/reconciliation.
- Receipt invalid or binding mismatch: quarantine/escalate; do not acknowledge or silently replace the checkpoint.
- Acknowledgement failure after verified append: retry the same idempotent item; the anchor must return the original receipt.
- Anchor outage: never mark pending records anchored and never create a new stream epoch to bypass the outage.

Relay telemetry must include attempts, oldest pending age, last success, unknown outcomes, rejected receipts, and dead-letter/quarantine counts. Logs contain metadata and stable references only.

## 6. Recovery runbooks

### 6.1 Anchor service unavailable

1. Declare ANCHOR_UNAVAILABLE and preserve all local events/outbox items.
2. Apply the currently approved operation gate; do not assume all operations are safe or unsafe without policy.
3. Retry with bounded backoff and the same idempotency identity.
4. After connectivity returns, read current anchor history and resolve every ambiguous append before acknowledging local outbox items.
5. Run full local-chain and independent-history verification.
6. Record recovery evidence and close the incident through the approved role.

### 6.2 Local database restored from an older backup

1. Keep anchoring-sensitive operations blocked according to policy.
2. Read the independent anchor history and trusted high-water checkpoint using separate read-only recovery credentials.
3. Verify all restored local events and compare sequence/hash with the independently trusted checkpoint.
4. If the restored local chain is behind the trusted high-water mark, classify ROLLBACK_OR_TRUNCATION. Do not rewrite the anchor downward, reuse old sequence numbers, or create a new epoch.
5. Restore missing events from an independently retained, integrity-verified export/backup where available.
6. If event recovery is impossible, preserve the discrepancy as an explicit incident and follow a separately approved continuity/reinitialization decision. Never silently declare the truncated history valid.

### 6.3 Anchor history or receipt verification failure

1. Quarantine the affected stream/epoch from further anchoring.
2. Preserve the received evidence and trusted verification material versions.
3. Verify key state, signature/attestation, exact envelope digest, scope, sequence, previous reference and epoch.
4. Do not replace, delete, or overwrite the disputed checkpoint.
5. Require independent investigation and an authorized recovery decision before resuming.

### 6.4 Outbox relay restart

1. Reclaim only expired leases using durable claim semantics.
2. Reuse the original idempotency key and canonical checkpoint digest.
3. Query the anchor before repeating an ambiguous append.
4. Verify read-back and receipt before acknowledgement.
5. Confirm pending count and oldest age return within governed limits.

### 6.5 New stream epoch

A new epoch is not a routine recovery shortcut. It requires a recorded reason, preserved prior epoch history, independently verified final checkpoint (or explicit incident evidence if unavailable), approval under the applicable governance process, and a signed/anchored epoch-transition record binding the prior and new epochs. No agent or relay may create an epoch automatically after restore, sequence rollback, database replacement, or provider outage.

## 7. Access separation

Use distinct least-privilege identities for:
- application append;
- read-back and receipt verification;
- recovery/history export;
- retention administration;
- key/trust-root administration;
- incident acknowledgement and policy administration.

The application append identity must not rewrite or delete prior checkpoints, alter retention, administer verification keys, or create epochs. Recovery readers must not settle business usage or approve financial overrun cases. Key administrators must not approve their own trust-root changes. All privileged actions require fresh authorization, scoped audit, and separation of duties.

## 8. Acceptance evidence

Before production acceptance, demonstrate with the concrete approved adapters and deployment:

1. alert generation for invalid chain, stale anchor, anchor outage, invalid receipt, rollback, and relay backlog;
2. no false-green status when read-back or receipt verification is unavailable;
3. crash/restart during append, read-back, and acknowledgement;
4. append-before-ack recovery without lost or duplicated terminal audit;
5. local backup restore behind the external high-water mark is detected;
6. restore and reconciliation preserve previous anchor history and stream epochs;
7. key rotation, verify-only overlap, expiry/revocation and trust-root recovery;
8. access-control tests for append/read/recovery/retention/key-admin separation;
9. incident records, evidence export, retention and restore exercises;
10. policy-version traceability for every operation gate and threshold.

Test fakes and in-memory stores may validate application logic, but cannot satisfy infrastructure durability, independent administration, cryptographic key custody, retention, or disaster-recovery acceptance.

## 9. Governance guardrails

This document does not authorize:
- a provider, database, KMS/HSM, signing algorithm, monitoring product, or hosting choice;
- production keys, credentials, network connections, or confidential-data transfer;
- numeric SLO/alert thresholds or new business-operation blocks;
- production audit anchoring, retention configuration, or cutover;
- new permissions or wider recovery access.

Those decisions remain subject to the existing architecture and Owner approval gates. This contract is a design/acceptance aid for Issue #455, not evidence that production readiness has been achieved.
