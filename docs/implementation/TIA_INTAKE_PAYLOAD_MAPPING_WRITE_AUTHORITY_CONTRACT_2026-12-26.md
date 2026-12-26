# TIA Intake Payload-Mapping Write Authority Contract

**Date:** 2026-12-26  
**Status:** PROPOSED — OWNER AUTHORIZED CONTRACT DESIGN; NOT REGISTERED, GRANTED OR ACTIVE  
**Related work:** Issue #2170  
**Authority:** Owner approval in the TIA project conversation, 2026-12-26, to design a dedicated permission for Intake payload-mapping writes, separate from `tia.intake.task.enqueue`.  
**Scope:** Non-production authority, application-boundary, provenance, classification and audit contract.

## 1. Decision boundary

The Owner approved preparing a dedicated write-authority contract. The proposed action identifier is:

`tia.intake.payload_mapping.write`

This identifier is a **proposal only**. This document does not create a Permission Catalogue entry, activate an action, grant it to a principal or role, alter Foundation policy, authorize production writes, or permit model processing, evidence transfer, provider invocation, task execution or external communication.

The existing `tia.intake.task.enqueue` action remains separate and retains its existing narrow semantics. It must not be reused or interpreted as mapping-write authority.

## 2. Intended authorization semantics

The proposed action authorizes one narrowly bounded operation: create a new immutable version of the Intake payload-mapping set for an exact, already-authorized TIA Business scope and exact parent Intake request/signal identity.

A future authorization decision must bind all of the following:

- authenticated actor/principal from a fresh Foundation `TrustedRequestContext`;
- exact Business scope identifier;
- proposed action `tia.intake.payload_mapping.write`;
- resource type `tia_intake_payload_mapping_set`;
- exact parent signal ID and version;
- exact Trade Request ID and version, where the mapping is request-bound;
- operation outcome and authorization decision identifier.

No wildcard Business scope, caller-selected actor identity, implicit role inheritance, enqueue-permission fallback, or cross-Business write is permitted. Missing, stale, revoked, ambiguous or denied authority fails closed before persistence.

The eventual Permission Catalogue definition, role mapping and grant lifecycle remain subject to the applicable Foundation/D05 approval process. This contract does not perform those changes.

## 3. Canonical application ownership

The write must be exposed through the canonical authenticated TIA Intake application boundary, not directly through a repository, task host, API convenience route or test helper.

Before implementation, the owning application service must be identified or explicitly designated. The service must:

1. obtain and validate a fresh `TrustedRequestContext`;
2. authorize the exact proposed action and resource under the exact Business scope;
3. read back the authoritative parent signal, request, hypotheses and referenced D03 evidence through their authorized application services;
4. derive the mapping's field-level classification and provenance from trusted facts and approved policy;
5. create an immutable mapping-set version;
6. append the required audit record in the same caller-owned transaction;
7. return the persisted version and audit correlation identifiers only after commit.

Repositories remain persistence components. They must not infer actor identity, grant permissions, accept a caller's authorization assertion, or independently commit a portion of this operation.

## 4. Trusted classification and evidence derivation

Classification follows existing approved decisions, including `DEC-TIA-MVP-OPERATING-001` and the bounded `DEC-TIA-WP2-WP3-CLASSIFICATION-001` application. This proposal does not create a new classification taxonomy.

For every payload leaf, the service must derive classification from authoritative source/evidence facts and the applicable approved policy:

- genuinely public source material may remain `PUBLIC` only where source terms permit the intended collection, processing and transfer;
- paid, licensed, subscription, private-counterparty, quote, negotiation and non-public commercial material is `BUSINESS_CONFIDENTIAL`;
- internal TIA appraisal, hypotheses, capability assessments and commercial prioritization aggregates default to `BUSINESS_CONFIDENTIAL`;
- mixed, unknown, unassessed or source-rights-uncertain content fails closed as `BUSINESS_CONFIDENTIAL`;
- derived content inherits the most restrictive classification of all contributing inputs.

Caller-supplied classification labels are not authoritative. The writer must either ignore them and derive the value itself, or reject a mismatch; it must never accept a caller-supplied downgrade.

Each field mapping must preserve at least: payload path, source/evidence reference, source and evidence version/hash, source-rights/terms disposition, policy identifier/version, derived classification, derivation timestamp and provenance explanation/reference. Missing evidence or incomplete payload-leaf coverage prevents the write.

This contract does not claim that the concrete production D03 `SourcePolicyVerifier` or `ModelProcessingSourceAuthorizer` exists. Those remain separate prerequisites. Mapping-write authorization does not authorize model processing or transfer.

## 5. Immutable versioning and idempotency

A mapping set is immutable after creation. A correction or change creates a new version linked to its predecessor; it does not overwrite historical field mappings.

The identity of a mapping set must bind:

- Business scope;
- parent signal ID and version;
- Trade Request ID and version, when applicable;
- canonical payload digest and complete leaf-path set;
- ordered source/evidence references with their versions and hashes;
- source-rights facts and classification policy version;
- derived per-field classifications and provenance;
- idempotency key and request digest.

A repeated idempotency key with the same canonical request digest returns the original committed result. Reuse of that key with different content is rejected. Concurrent version creation uses optimistic concurrency against the exact parent version. Historical versions remain queryable subject to normal scope authorization and retention controls.

## 6. Transaction and audit boundary

The application service owns one transaction covering:

1. final authorization and exact-scope validation;
2. authoritative parent/evidence readback and version checks;
3. mapping-set version insert;
4. immutable field-mapping/provenance records;
5. append-only Foundation audit event.

The repository must not open an independent connection or commit independently. Any failure, including audit append failure, rolls back the mapping write. If the authoritative Foundation audit interface cannot participate in this transaction, implementation must stop and obtain an approved transactional/outbox contract; it must not silently weaken atomicity.

The audit event must contain minimized actor, action, resource, exact Business scope, parent/version identity, mapping-set version, evidence/policy digest references, authorization outcome, idempotency correlation, timestamp and success/failure outcome. It must not duplicate sensitive payload content unnecessarily.

## 7. Verified read and task-host binding

The authenticated Intake task host may consume only a mapping set whose write provenance is verifiable and whose exact parent signal/request versions, Business scope, payload digest, evidence references and classification-policy version match the task being enqueued.

The host must fail closed for legacy mappings without verifiable writer authority/provenance, mismatched payloads, changed parent versions, incomplete field coverage, revoked/invalid policy evidence or scope mismatch. Such records may be represented explicitly as legacy/unverified; they must not be silently upgraded to trusted mappings.

The host's existing `tia.intake.task.enqueue` authorization remains independently required for enqueue. A successful mapping-write authorization does not imply enqueue permission, and enqueue permission does not imply mapping-write permission.

## 8. Required acceptance tests

The consolidated acceptance suite must include:

- missing, stale, revoked and denied `TrustedRequestContext`;
- actor/Business scope mismatch and cross-Business write attempt;
- enqueue permission presented instead of mapping-write permission;
- wrong resource, action or parent signal/request version;
- caller-supplied `PUBLIC` downgrade for confidential, mixed or unknown sources;
- genuinely public source with disallowed terms;
- complete evidence coverage, missing leaf and duplicate/ambiguous path;
- changed source/evidence hash, version or rights disposition;
- stale/revoked classification policy;
- mixed-source derived field inheriting the most restrictive class;
- idempotent replay and idempotency-key collision with different digest;
- concurrent mapping-set version creation;
- audit append failure causing full transaction rollback;
- repository direct-write bypass attempt;
- task-host consumption of unverified, legacy, stale or mismatched mapping set;
- proof that mapping-write permission does not authorize model processing, evidence transfer, provider invocation or task execution.

## 9. Implementation gates and explicit exclusions

Implementation of the authenticated writer is blocked until the proposed action is formally resolved through the applicable Foundation/D05 Permission Catalogue process, including exact action semantics, resource, scope, actor, revocation behavior, audit obligations and grant lifecycle.

Even after that authority is established, this contract alone does not authorize:

- production schema changes, migrations or persistent production writes;
- production permission grants or activation;
- live provider calls, external transfer, paid services or credentials;
- model processing, task execution, external messaging or RFQ dispatch;
- deployment, cutover or production activation.

W0/W1, W2, DB2-L and TIA Production gates remain independently applicable. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE` until its separate gates are accepted.

## 10. Current disposition

**Approved:** preparation of this dedicated permission contract and its non-production design.  
**Proposed:** action identifier `tia.intake.payload_mapping.write` and semantics in this document.  
**Not approved or performed:** Permission Catalogue registration, activation, grants, schema/migration, authenticated writer implementation, production persistence or any provider/external operation.

Related issue: #2170.


## 11. Foundation permission lifecycle and D05 event-class boundary

The existing Foundation governance model separates three different records/authorities:

- Permission definition creation and lifecycle (`permission_catalog.create`, `permission_catalog.transition`) belong to D05 EC-04. EC-04 approves the event-class boundary only; it does not approve this specific permission definition or its contents.
- Role-to-permission mapping and individual subject grants/revocations belong to D05 EC-02. They require an ACTIVE catalogue definition and their own governed approval/assignment conditions.
- Approval requests and final Owner approval evidence remain separate D05 EC-03 records. They must be referenced, not conflated with the catalogue lifecycle event.

Accordingly, the next governance packet must ask D05 to disposition the exact proposed action's semantics and event/resource mapping under the already-approved EC-02/EC-04 boundaries. If accepted, the catalogue definition may be prepared as DRAFT through the existing Owner-controlled Foundation lifecycle. Owner-only activation is a separate explicit step. Role mapping and individual Business-scoped grant remain separate later steps and are not implied by activation.

The existing source helper `ensure_tia_intake_task_enqueue_permission_active` is a precedent only for the narrow enqueue permission. It must not be copied or broadened to activate the proposed mapping-write permission automatically. No production catalogue state has been inspected; source implementation is not evidence of live catalogue contents or grants.


## 12. Typed audit delivery refinement — source intent vs Foundation confirmation

The repository now contains a typed Foundation PostgreSQL append implementation and a TIA ToolBroker source-outbox/relay pattern. The latter is specific to `tia.tool.invoke` and is not a drop-in Intake adapter. The contract's transaction requirement is therefore refined as follows for future D02 review:

- The atomic source transaction must contain the immutable mapping-set revision **and** its immutable source-audit intent/outbox record, on the same caller-owned TIA connection. Either both commit or neither commits.
- Foundation typed append and exact read-back may occur through a post-commit relay, without holding the source transaction open across Foundation I/O, only if D02/W1 accepts this explicit source-outbox contract and its PENDING/DELIVERED/QUARANTINED, UNKNOWN, retry, recovery and caller-visible semantics.
- The relay must use the exact approved Intake producer envelope/action, stable semantic transition identity and existing Foundation `FoundationAuditAppendPort`; it must not create a second Foundation audit table or reuse the ToolBroker's fixed action/outcome/policy allowlists.
- A source intent being committed is not the same as Foundation delivery being confirmed. The application may not describe the event as Foundation-audited until exact append receipt and exact read-back/content equality establish that outcome. D01/D02 must approve how a caller sees a mapping revision whose source intent is durable but Foundation delivery is still pending.
- Direct staged append inside the generic `PostgresRepositoryUnitOfWorkFactory` cannot be assumed to work: its `postgres-uow:<uuid>` reference differs from the connection/XID-bound `pg-uow:<connection-id>:<xid>` required by `PostgreSQLFoundationAuditStore.current_transaction_ref()`. A direct-append route needs an accepted transaction-reference bridge; otherwise use only an accepted outbox/relay design.

This refinement does not claim the ToolBroker outbox is approved for Intake, does not authorize an Intake outbox schema or relay, and does not close W1/#521, DB2-L/#1358, D05, D03 or TIA Production gates. No code or persistence changed.
