# Production Independent Audit-Witness Adapter Contract

**Status:** Engineering contract for Phase 6 productionization  
**Related:** Issue #455; merged GroupToolBroker append-witness implementation  
**Scope:** Requirements for a production implementation of `AuditAppendWitnessStore`  
**Decision boundary:** Provider-neutral. This document does not select, procure, configure, or authorize any provider.

## 1. Purpose and current implementation boundary

The GroupToolBroker audit path now requires a Foundation-authorized witnessed append. The platform-owned `AuditAppendWitnessStore` protocol defines the adapter boundary, and `InMemoryAuditAppendWitnessStore` supplies deterministic protocol tests.

The in-memory implementation is a test double only. It is neither durable nor an independent trust anchor. The local `SQLiteGroupToolAuditSink` and its outbox remain reference implementations. A factory accepting a witness-store dependency does not prove that a production witness has been implemented, deployed, independently administered, or activated.

This contract defines what a production adapter must prove before it can be considered for operational acceptance.

## 2. Trust and failure-domain separation

A production witness MUST be independent of the local audit database in both storage and recovery authority.

At minimum, the design and evidence must demonstrate:

- A separate persistence and administrative trust boundary; sharing the same SQLite database, volume snapshot, backup set, host-level rollback domain, or single operator credential is not independent.
- A witness head and immutable append-intent history that cannot be silently rewritten by an actor able to modify the local audit database.
- Durable acknowledgement semantics: a successful prepare or finalize response means the corresponding state has crossed the witness's documented durability boundary.
- Authentication and authorization for every operation, with least privilege, scoped identities, credential rotation/revocation, and auditable administrative access.
- Encryption in transit and at rest, documented key ownership/lifecycle, and no storage of event payloads, secrets, raw provider content, or credentials.
- Explicit retention, export, restore, incident response, and evidence-preservation procedures.

The chosen failure-domain model, administrators, recovery authorities, and residual common-mode risks must be documented. Merely using a second database file on the same host is not sufficient evidence of production independence.

## 3. Platform-owned protocol semantics

The adapter MUST conform to the platform-owned, versioned `AuditAppendWitnessStore` contract. Provider-specific SDKs and data models remain behind the adapter.

The required operations are:

| Operation | Required semantics |
|---|---|
| `read_head(stream_id)` | Return the durable committed sequence and hash for the exact stream. Missing or unverifiable state is an error, not an assumed empty stream. |
| `read_intent(intent_id)` | Return the exact immutable intent and lifecycle state, or an explicit not-found result. Conflicting identity data is a hard conflict. |
| `prepare_intent(...)` | Atomically compare the expected prior head, enforce one unresolved intent per stream, and durably create or return the exact idempotent PREPARED intent. |
| `finalize_intent(...)` | Atomically commit only the matching prepared intent and advance the stream head exactly once; return an exact COMMITTED receipt. |
| `list_prepared(stream_id)` | Return all durable unresolved prepared intents for recovery, without silently omitting older records. |

The adapter MUST preserve the exact intent identity, stream, sequence, event ID, previous hash, event hash, canonical envelope, state, and witness protocol version. It MUST reject reuse of an intent ID with different immutable content.

Compare-and-set behavior must be atomic under concurrent writers. Duplicate identical calls must be idempotent. Conflicting calls must fail closed. Timeouts and lost responses must be treated as unknown outcomes and resolved by reading the same intent; they must never trigger a new intent identity or an assumption that the operation did not happen.

**Current reference-port evidence boundary:** the current `AuditAppendWitnessStore` protocol exposes point reads (`read_head`, `read_intent`) and unresolved-intent listing (`list_prepared`); it does not expose an authenticated enumeration/manifest of the complete committed history or a receipt-verification/trust-root operation. The current `AuditAppendWitnessReceipt` is a typed data record, and structural field checks are not cryptographic receipt authentication. Therefore these five operations alone cannot prove that committed history has not been deleted or reordered, nor can the current reference receipt establish authenticity, independent retention, or anti-rollback durability. A candidate production adapter must provide independently verifiable history completeness/monotonicity and authenticated receipt evidence through a separately versioned, provider-neutral conformance contract and the recovery-source boundary in Section 5. The proposed [Audit Witness History-Proof and Receipt-Verification Contract](AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md) records candidate semantics for architecture/security review; it is not an approved runtime API. This clarification records a gap; it does not add a runtime API, select a cryptographic scheme/provider, or authorize production activation.

## 4. Append and recovery lifecycle

The platform append coordinator owns the protocol sequence:

1. Revalidate the current Foundation session and the exact configured, already-existing Business-scoped audit permission.
2. Stage the payload-free local outbox event.
3. Revalidate authorization immediately before witness preparation.
4. Ask the witness to durably prepare the exact canonical event envelope against the expected prior stream head.
5. Verify every returned intent field against the event before local append.
6. Commit the event to the local audit chain and outbox.
7. Finalize the same witness intent.
8. Verify the exact COMMITTED receipt before marking the local outbox event completed.

The recovery worker MUST use the same event identity and immutable envelope. It must distinguish at least:

- Witness PREPARED, local event absent.
- Witness PREPARED, exact local event present.
- Local event committed, witness finalization pending or outcome unknown.
- Witness COMMITTED, local outbox acknowledgement pending.
- Conflicting local and witness history.
- Missing, rolled-back, or unverifiable witness history.

Recovery must never invent or reconstruct a missing payload from a digest. It must never silently truncate, rewrite, or skip a chain gap. An irreconcilable conflict is an incident requiring a governed operator decision and preserved evidence.

## 5. Independent recovery evidence

The witness protects ordering and detects divergence; it does not automatically contain enough information to reconstruct the full local audit event.

Production design MUST identify an independent recovery source for the complete payload-free event metadata required to rebuild or verify the local chain and outbox. The recovery source must have a distinct failure/rollback domain from the local audit database and a documented retention and restore process.

The recovery evidence format must be versioned and bind, at minimum:

- stream ID, event ID, sequence, previous hash, event hash, and hash/canonicalization version;
- the complete permitted payload-free event envelope;
- witness intent ID, witness protocol version, and final receipt identity;
- creation time and integrity evidence for the exported recovery package.

Do not export raw task payloads, provider content, credentials, secret aliases, or confidential source documents. Define how an independent verifier validates the recovered history before any restored service is allowed to append.

## 5A. Recovery-source contract

The independent recovery-source requirements in Section 5 are specified in the companion [Independent Audit Recovery-Source Contract](INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md). That contract defines the platform-owned recovery-source port semantics, immutable recovery-record envelope, write/acknowledgement boundary, restore verification procedure, retention/export lifecycle, monitoring, and production conformance evidence. The witness and recovery source remain distinct logical responsibilities; neither a witness digest nor a receipt substitutes for retained event metadata. This cross-reference does not imply that either production component has been selected, implemented, or activated.

## 6. Availability and operational behavior

The adapter and its runtime integration MUST define and test:

- bounded connection, request, and retry timeouts;
- retry classification and backoff without changing intent identity;
- health, readiness, and degraded-state signals that distinguish local audit availability from witness availability;
- alerting for oldest pending outbox age, unresolved PREPARED intents, finalize lag, stream-head mismatch, recovery failures, and retention/export failures;
- queue ownership, on-call escalation, incident severity, and evidence-preservation runbooks;
- backup/restore drills and independent verification after restore;
- capacity, retention, rate limits, quotas, and failure behavior under load.

A witness outage or unverifiable state MUST fail closed for operations that require witnessed audit. The system must not fall back to the in-memory test double, silently write an unwitnessed event, or report a successful witnessed append.

## 7. Conformance and acceptance evidence

A candidate adapter is not production-accepted until the following evidence is reviewed:

1. Protocol conformance tests against the platform-owned contract.
2. Process restart and independent service restart tests across PREPARED, local-commit, and COMMITTED boundaries.
3. Lost-response, timeout, duplicate-request, concurrent-writer, stale-head, and conflicting-intent tests.
4. Local database rollback/loss while witness history survives, and witness restore/rollback exercises with independently retained recovery evidence.
5. Tampering, deletion, replay, stale backup, credential revocation, unauthorized scope, and administrator-boundary tests.
6. Full-chain verification and controlled restore from the independent recovery source.
7. Monitoring, alert-delivery, retry-safe relay, and operator-runbook exercises.
8. Security review of identity, authorization, key management, transport, retention, and administrative access.
9. Evidence that production runtime composition actually uses the approved adapter and cannot select the in-memory test double.
10. Explicit Owner approval of the selected provider/failure-domain design and production activation, after all applicable governance reviews.

Test doubles may establish protocol behavior, but they cannot satisfy independent durability, production security, provider trust, or operational acceptance.

## 8. Explicit non-authorization

This contract does not:

- select or recommend a hosting, database, object-storage, queue, audit-witness, or key-management provider;
- authorize credentials, subscriptions, paid usage, procurement, or financial commitments;
- grant or widen any Foundation permission;
- authorize confidential-data transfer, production deployment, cutover, or launch;
- claim zero downtime, automatic recovery from every failure, or Production Acceptance.

Any production implementation must remain behind the existing Owner approval and Phase 6 operational acceptance gates.

## 9. Phase 6 completion record

When this contract is implemented, record the adapter and contract versions, provider and failure-domain decision reference, deployment environment, conformance and adversarial test run IDs, restore-drill evidence, security review, operational owners, residual risks, and explicit approver/date. Until then, the independent witness and recovery-source requirements remain open.
