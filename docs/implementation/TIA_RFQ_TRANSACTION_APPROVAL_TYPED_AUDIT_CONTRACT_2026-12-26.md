# TIA RFQ — Transaction Binding, Approval Binding and Typed Audit Producer Contract

**Date:** 2026-12-26  
**Baseline:** `main` after PR #2164, merge `32b7a3e24594e56e04a02c0ddfe61a3e21614c96`  
**Related:** PR #2162 lineage proposal; PR #2164 current-main crosswalk; W1 #521; DB2-L #1358; TIA Production #455  
**Status:** DESIGN CONTRACT PROPOSAL — SOURCE-GROUNDED; NO IMPLEMENTATION / SCHEMA / WRITE AUTHORIZATION

## 1. Purpose and disposition

PR #2164 established that the RFQ lineage proposal is directionally compatible but has three implementation seams: (a) the generic PostgreSQL UoW transaction reference is not the reference accepted by the typed Foundation audit participant; (b) RFQ submission still emits legacy `AuditEvent` through `TIAApplication._audit`; and (c) the Foundation approval request is associated with an RFQ family, not an immutable RFQ version + lineage + digest.

This document turns those findings into one bounded design contract for the next review. It does not implement or approve a schema, migration, repository, API, permission, audit producer, approval behavior, persistent write, external communication, deployment or production activation.

## 2. Source-grounded current behavior

1. `PostgresRepositoryUnitOfWorkFactory.transaction()` currently creates `postgres-uow:<uuid>` before entering the psycopg transaction.
2. `PostgreSQLFoundationAuditStore.current_transaction_ref()` requires an active transaction, reads `pg_current_xact_id()`, and returns `pg-uow:<connection-id>:<xid>`. The typed audit participant validates this exact reference before staging an append.
3. Typed Foundation audit receipts preserve complete canonical envelope content and source-namespaced identity. A caller-owned append returns `STAGED`; only the outer transaction owner can resolve it after transaction completion. Exact lookup distinguishes match, conflict, complete absence and unknown.
4. The current TIA PostgreSQL composition requires Foundation and TIA repositories to share the exact same connection. This is necessary but does not by itself bridge the two transaction-reference formats or prove staged-receipt resolution.
5. `TIAApplication.submit_rfq_for_approval_as` currently authorizes `tia.rfq.submit`, opens a Foundation repository transaction, reads the RFQ, creates/submits or validates `APR-RFQ-{rfq_id}` for action `tia.rfq.dispatch`, transitions the RFQ to `READY_FOR_APPROVAL`, saves with expected-version CAS, and appends `tia.rfq.submit_for_approval` through legacy `_audit`.
6. D05 EC-08 explicitly includes `tia.rfq.submit_for_approval` as a TIA commercial-process action. It explicitly classifies `tia.rfq.dispatch` on the ApprovalRequest as EC-03 approval evidence, not proof of external dispatch. No outbound RFQ delivery is implemented.
7. D05 EC-03 requires approval workflow events, governed decisions and ApprovalRecord evidence to remain distinct; preserves requester/preparer/reviewer/approver separation and Owner-reserved final authority; and says approval does not prove the guarded action occurred.
8. The RFQ repository stores a versioned current projection with optimistic CAS. It does not currently expose append-only RFQ revision history or durable match/evidence lineage.

## 3. Contract A — canonical transaction binding

### 3.1 Required owner and reference semantics

The PostgreSQL UoW remains the sole outer transaction owner. It must not accept an arbitrary UUID reference as proof that the typed audit participant is enlisted in that same transaction.

For any UoW that includes the typed Foundation audit participant:

- Begin the caller-managed psycopg transaction first.
- While that transaction is active, obtain the canonical reference from the exact Foundation audit store bound to the same connection, using its existing transaction-reference operation.
- Expose that exact value as the UoW's `transaction_ref`; the value passed to typed audit append must be byte-for-byte identical to the receipt's `transaction_ref`.
- If no canonical reference provider is configured, or the provider is bound to another connection / cannot prove an active transaction, fail closed before any business write that depends on typed audit.
- Do not weaken the audit adapter to accept unrelated opaque references, and do not infer transaction identity from connection identity alone.

A provider-neutral UoW may retain its current UUID reference for transactions that do not enlist the typed Foundation audit participant. Typed-audit participation must be explicit and use the canonical binding above.

### 3.2 Nested transaction behavior

Nested repository transactions/savepoints must remain subordinate to the same outer transaction. A nested savepoint must not create a second transaction identity or resolve a staged receipt. Only the outer UoW may resolve staged receipts after its final outcome is known.

### 3.3 Receipt resolution

- Outer commit observed: resolve the staged receipt using the existing exact-primary read-back contract; accept COMMITTED only on exact identity and full immutable-content match.
- Outer rollback observed: resolve as REJECTED only when exact lookup proves complete absence and the existing contract permits that result.
- Commit acknowledgement lost, connection closed/unknown, read unavailable, or any ambiguous state: preserve UNKNOWN and reconcile by the same source identity. Never generate a replacement identity or blindly append again.
- Same source identity with different immutable content is CONFLICT and must not overwrite the original event.

### 3.4 Required conformance tests

1. The reference obtained after transaction begin equals the Foundation store's exact active connection/XID reference.
2. A different connection, idle connection, missing provider or forged UUID reference is rejected.
3. Nested savepoints retain the outer reference and cannot resolve receipts.
4. Commit, rollback, lost commit acknowledgement and connection-UNKNOWN each produce the correct UoW outcome and receipt resolution.
5. STAGED is never reported as final COMMITTED before the outer owner exits.
6. Exact read-back covers FOUND_MATCH, FOUND_CONFLICT, NOT_FOUND_COMPLETE and UNKNOWN, including restart/recovery.
7. The existing ToolBroker transaction binding remains behaviorally unchanged; do not regress its typed outbox/relay contracts.

## 4. Contract B — approval binds to immutable RFQ content

### 4.1 Required binding

The existing Foundation EC-03 ApprovalRequest workflow remains the sole approval system. Do not create a TIA-local or parallel approval engine.

Every approval request governing an RFQ version must bind to one immutable approval subject containing, at minimum:

- exact Group / Company (when present) / Business scope;
- `rfq_id` and `rfq_version`;
- immutable `lineage_id`;
- canonical `content_digest` and its canonicalization/version identifier;
- the exact action `tia.rfq.dispatch`;
- requester and preparer identities as distinct source fields, even when they are the same authorized employee;
- references to the approved evidence artifact(s), without copying commercial/evidence payload bytes into audit metadata.

The exact storage mechanism (existing EC-03 evidence linkage, a versioned immutable approval artifact, or a supported extension) remains a design choice pending source/schema compatibility review. Do not assume the current ApprovalRequest model already supports all fields.

### 4.2 Version and invalidation rules

- One ApprovalRequest must not silently authorize more than one RFQ version.
- Any content or lineage change creates a new RFQ version and new immutable lineage; the prior approval becomes stale for the new version.
- A new version must use a distinct approval identity or an explicitly version-bound approval subject. The current `APR-RFQ-{rfq_id}` family identity alone is insufficient.
- Re-submission/retry of the same exact version and exact binding must be idempotent.
- A same identity with different version, lineage or digest is a conflict, not an update.
- Rejection, withdrawal, cancellation and resubmission must use the existing Foundation EC-03 transitions; do not fabricate a final decision or ApprovalRecord.
- A `SUBMITTED` request is only a handoff into the approval workflow. Only the existing authorized final decision path can create the approval evidence it defines.

### 4.3 Reserved authority

Preserve the current Owner-only rule for `tia.rfq.dispatch` and all existing independent-review / segregation-of-duties controls. This design does not approve any RFQ, supplier, offer, contract, external communication or transaction. It grants no new permission and does not authorize the software to dispatch an RFQ.

### 4.4 Required acceptance tests

- Approval is bound to exact RFQ version + lineage + digest and exact scope.
- Any RFQ edit or lineage replacement makes the old approval ineligible for the new version.
- Wrong Business, Group/Company scope, RFQ ID, lineage ID, digest, requester or preparer is rejected.
- Replaying the same immutable approval subject is idempotent; same identity with changed content conflicts.
- Requester/preparer/reviewer/approver remain separately attributable; Owner-only final authority remains enforced.
- Approval request, final approval decision, ApprovalRecord and any future external dispatch remain separate records/states.

## 5. Contract C — RFQ typed audit producer

### 5.1 Event boundaries

- TIA commercial transition: `tia.rfq.submit_for_approval` — D05 EC-08.
- Foundation approval workflow transitions and successful `ApprovalRecord`: EC-03, using the existing Foundation producers and identities.
- `tia.rfq.dispatch` remains the approval action identifier, not a TIA dispatch event.
- No event may claim sent, delivered, supplier-contacted, accepted commercially, contracted, paid or shipped unless a separately approved and implemented producer proves that exact outcome.

Do not duplicate EC-03 Foundation approval events into a synthetic TIA dispatch event. Correlate the TIA transition and Foundation approval records using exact references.

### 5.2 Stable source identity

The RFQ producer must define a deterministic, versioned source-event identity for one exact RFQ state transition. It must be stable across retry and must not be a fresh random UUID per append attempt.

The identity preimage must bind the source namespace, action, exact Business scope, RFQ ID and resulting RFQ version / transition identity using an explicitly versioned canonical encoding. A versioned, domain-separated digest representation is a candidate; the exact grammar, bounds and test vectors require D02/D04/D05 review before implementation.

The existing random `tia-audit:<uuid>` legacy event ID is not a sufficient retry identity for a typed producer.

### 5.3 Typed envelope field constraints

The typed Foundation envelope requires source identity, producer event name, actor reference/kind, exact scope reference, resource, outcome, occurrence time, correlation and optional policy/provenance references.

For this producer:

- Preserve the source-native employee actor attribution used by the existing TIA application only when derived from the trusted request context; do not infer principal, employee or role equivalence.
- Preserve exact `business:{business_id}` scope; do not infer broader Company/Group authorization from that string.
- Resource is the exact RFQ draft identity and resource type.
- Preserve the actual transition outcome and frozen occurrence time; append disposition is not the business outcome.
- Do not copy RFQ subject/body, price, quantity, delivery terms, buyer/supplier personal data, evidence bytes, prompts, tokens, secrets or raw documents into the envelope.
- The exact `policy_class_ref`, actor-kind grammar, provenance reference set, byte limits, canonicalization and legacy projection must be explicitly accepted for this RFQ producer. Do not borrow ToolBroker's `tia.tool.invoke` identity, actor/effect or D04 Option A provenance mapping.

D05 EC-08 already bounds the action name. D04 field minimization and D05 actor/effect/policy mapping for this RFQ typed producer remain to be accepted; the existence of the ToolBroker typed-envelope decision does not extend it automatically to this producer.

### 5.4 Atomic write boundary

Once all gates and implementation authority exist, the exact outer transaction must contain:

1. trusted actor and exact-scope authorization;
2. source-record validation for request, counterparty, product/service identity and every referenced evidence/capability assertion;
3. RFQ current projection CAS;
4. immutable RFQ-version lineage insert;
5. version-bound EC-03 approval subject / request handoff, where applicable;
6. typed Foundation audit append returning STAGED.

Any failure before commit rolls back all writes. The outer owner resolves the audit receipt after commit/rollback. Repositories must not open independent connections or commit independently.

D03-owned records remain outside TIA transaction ownership unless a separately accepted cross-domain transaction contract explicitly changes that boundary.

## 6. D01 recovery and operator handling

Apply the existing D01 UNKNOWN-operation principles:

- Preserve the original source identity, exact scope, resource, action and occurrence time.
- UNKNOWN is not success, failure or rollback.
- Quarantine the logical transition from blind retry under a new identity.
- Use exact authoritative-primary lookup under fresh exact-scope authorization.
- Retry only with the same identity and only after complete absence / safe retry is proven by the accepted contract.
- Keep unresolved ambiguity open and escalate; do not close because a timeout elapsed or an unrelated retry succeeded.

This document does not create a new incident workflow or change D01's existing authority.

## 7. Consolidated implementation acceptance matrix

| Gate / seam | Required proof | Current disposition |
|---|---|---|
| Transaction identity | UoW ref equals exact active Foundation connection/XID ref | OPEN — design bridge required |
| Outer owner | One commit/rollback owner; savepoints subordinate | OPEN — integrated conformance required |
| Typed RFQ producer | Stable identity, D05 EC-08 mapping, D04 minimization, actor/scope proof | OPEN — no RFQ typed producer |
| Approval binding | Exact RFQ version + lineage + digest; stale-on-edit | OPEN — current request ID is RFQ-family scoped |
| Lineage persistence | Immutable per-version snapshot and no fabricated legacy history | DESIGN PROPOSAL only |
| Atomicity | RFQ CAS + lineage + approval binding + typed audit in one UoW | OPEN — not composed |
| Recovery | UNKNOWN, exact read-back, same-identity reconciliation | OPEN — RFQ producer not integrated |
| External RFQ delivery | Separate approved adapter, delivery evidence and authority | NOT IMPLEMENTED / NOT AUTHORIZED |

## 8. Implementation sequence after gates

1. Close/accept W1 #521 and its relevant D05/D04/D01/Architecture/Security evidence.
2. Close/accept DB2-L #1358, including migration, transaction owner, rollback, read-back and recovery conformance.
3. Close/accept TIA Production #455 and all production-specific controls.
4. Obtain explicit Owner authorization for the bounded RFQ persistence / typed producer / approval-binding implementation scope.
5. Implement the transaction bridge, immutable lineage, version-bound EC-03 binding and typed RFQ producer as one integrated package, reusing existing Foundation audit and approval systems.
6. Run one consolidated exact-head acceptance batch covering RFQ, Foundation audit, EC-03, DB2-L, D01 recovery, D04/D05 census, TIA operational acceptance and enterprise batch regression.

No step above is authorization to bypass any gate.

## 9. Explicit non-authorization and current blockers

This is a design-only proposal. No migration, schema, repository, API, permission, audit producer, approval behavior, persistent write, external message, RFQ dispatch, provider use, credential, deployment, production activation or gate closure is authorized.

W0 remains ACTIVE / NOT CLOSED. W1 / #521 remains OPEN / BLOCKING W2. DB2-L / #1358 and TIA Production / #455 remain OPEN / GATED. PostgreSQL Agent Runtime remains NON_ACTIVATABLE. No historical lineage may be fabricated for existing RFQs.
