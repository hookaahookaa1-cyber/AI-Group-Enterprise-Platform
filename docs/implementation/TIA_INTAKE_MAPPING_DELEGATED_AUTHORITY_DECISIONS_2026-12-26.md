# TIA Intake Payload-Mapping — Delegated Authority and Delivery Decisions

**Decision date:** 2026-12-26  
**Status:** APPROVED WITH CONDITIONS FOR NON-PRODUCTION IMPLEMENTATION  
**Authority:** DEC-AUTH-001 / DEC-AUTH-002 delegated departmental decision-surrogate authority; DEC-AUTH-004; TIA-DEC-2026-12-20-02; Owner's explicit clarification in the TIA project conversation on 2026-12-26.  
**Scope:** Exact TIA Intake payload-mapping write operation, its EC-08 producer event, source-owned audit outbox, delivery/reconciliation semantics and minimized metadata.  
**Related:** Issue #2170; PRs #2171–#2178; TIA_INTAKE_PAYLOAD_MAPPING_WRITE_AUTHORITY_CONTRACT_2026-12-26.md; TIA_INTAKE_MAPPING_D02_D01_AUDIT_DELIVERY_DECISION_PACKET_2026-12-26.md.

## 1. Decision and authority interpretation

The Owner's 26 December clarification confirms that the assistant is expected to make and record internal decisions across the unstaffed departments and proceed with routine internal implementation, rather than wait for nonexistent departmental role-holders. This record is the assistant's single delegated decision-surrogate action across D05, D02, D01 and D04; it is not four separate human approvals and is not independent assurance.

The decisions below approve the exact non-production design and implementation scope described here. They do not create a Foundation catalogue record, activate a permission, grant a role or principal, authorize production writes, or change any production gate. The assistant must not claim a human D05/D02/D01/D04 signature or independent Architecture/Security certification.

## 2. D05 disposition — exact permission and business producer

**APPROVED WITH CONDITIONS**

### 2.1 Permission capability

Approve the exact proposed permission capability:

- **Permission ID:** tia.intake.payload_mapping.write
- **Resource type:** tia_intake_payload_mapping_set
- **Scope:** one exact Group/Company/Business scope, with the Business scope mandatory and authoritative.
- **Operation:** create one new immutable mapping-set revision for an exact parent Intake signal/request version after trusted evidence/policy validation and derived field classification.
- **Mutability:** no in-place update, delete, overwrite, or retroactive classification downgrade. A correction creates a new immutable revision with explicit predecessor and optimistic concurrency.
- **Authority exclusions:** this permission does not authorize tia.intake.task.enqueue, model processing, evidence transfer, provider invocation, task execution, external communication, RFQ dispatch, commercial acceptance or contract commitment.

The permission is a capability definition, not a grant. A caller must present a fresh Foundation TrustedRequestContext; Foundation must evaluate the exact action/resource/scope. Missing, stale, revoked, denied, ambiguous or wrong-scope authority fails closed.

### 2.2 Event-class disposition

Approve the distinct successful business event:

- **Action:** tia.intake.payload_mapping.create
- **Event class:** EC-08 — TIA Commercial Process & Tool Activity
- **Resource:** tia_intake_payload_mapping_set
- **Producer:** canonical TIAApplication in src/tia/application.py, extended for this Intake operation.
- **Outcome:** emitted only for the terminal source-write outcome. A pre-service authorization denial remains a Foundation EC-02 authorization outcome and must not be fabricated as a successful EC-08 business event.

This is an exact addition to the EC-08 action list; it does not approve a tia.* wildcard or any other Intake action. EC-05 remains the class for Group evidence-registry record/integrity/history operations; this event records the TIA commercial Intake mapping-set transition, not evidence-byte creation.

### 2.3 Catalogue and grant lifecycle

- Permission-definition create/lifecycle remains EC-04.
- Authorization evaluation, role mapping, individual grant and revocation remain EC-02.
- Any Owner-only activation remains a separate explicit lifecycle step.
- The permission definition is not a blanket Owner-reserved runtime action; it is exact-Business-scoped and may be exercised only by a future explicitly approved role/principal mapping and grant.
- No role, user or Business grant is approved by this decision. No catalogue registration, activation or grant is performed by this record.
- tia.intake.task.enqueue remains separate and must be independently authorized.

## 3. D02 disposition — immutable source intent and Foundation delivery

**ACCEPT-WITH-CONDITIONS**

### 3.1 Transaction ownership

Adopt a TIA source-owned outbox followed by post-commit Foundation typed append and exact primary read-back.

One caller-owned TIA PostgreSQL transaction must atomically persist:
1. the immutable mapping-set revision and its field/provenance rows; and
2. one immutable source-audit intent/outbox row.

Both source records commit or neither commits. Repositories do not open independent connections or commit independently.

Foundation delivery occurs after the source transaction commits. This is a cross-store protocol, not cross-store atomicity. Do not hold the TIA transaction open across Foundation I/O. Do not pass the generic postgres-uow:<uuid> reference to the Foundation adapter as though it were the Foundation pg-uow:<connection-id>:<xid> reference. No direct same-UoW append is approved by this decision.

### 3.2 Stable identity

The source transaction creates and persists one opaque source_event_id before commit. That exact ID is the immutable producer event identity and is retained across retries, process restarts, append-before-ack crashes and read-back outages.

Identity namespace/version is tia.intake.payload_mapping.create:v1. The unique semantic source transition is bound to:
- source event ID and producer namespace/version;
- mapping-set ID and immutable revision number;
- exact parent signal/request IDs and versions;
- exact Business scope;
- canonical payload digest and classification-policy ID/version.

The source event ID is never replaced after an ambiguous outcome. A distinct mapping revision receives a distinct source event ID. Idempotent source-write replay with the same request digest returns the existing revision/intent; reuse with different content is rejected.

### 3.3 Immutable audit projection

Use a versioned, canonical, payload-minimized projection. The equality projection includes:
- event schema/version, source event ID, producer namespace, exact action and resource type/ID;
- trusted actor kind and resolved principal/employee identifiers, only as supplied by Foundation context;
- exact Group/Company/Business scope;
- parent signal/request IDs and versions;
- mapping-set ID, revision number and predecessor revision ID;
- payload digest, field count, source/evidence-reference digest and counts;
- classification-policy ID/version and effective most-restrictive classification;
- authorization decision reference, idempotency correlation digest, UTC occurrence time and terminal source outcome.

Do not copy raw payload values, source bytes, prompts, unrestricted free text, secrets, or complete commercial/evidence documents into the Foundation event. Exact immutable-content equality, not fingerprint equality alone, determines a duplicate match.

### 3.4 Append, lookup and retry

Use the existing Foundation FoundationAuditAppendPort and authoritative audit_events store. Implement a distinct Intake producer adapter; do not reuse the ToolBroker adapter's fixed tia.tool.invoke action/outcome/policy allowlists and do not create a parallel Foundation audit store.

Map typed append outcomes to COMMITTED, REJECTED or UNKNOWN. Exact primary lookup must distinguish FOUND_MATCH, FOUND_CONFLICT, NOT_FOUND_COMPLETE and UNKNOWN. NOT_FOUND_COMPLETE requires an authoritative exact-source lookup with a declared completeness boundary; a filtered list, cache, partial page, replica or network success is insufficient.

Before any append retry, reconcile the same source event identity:
- FOUND_MATCH with complete immutable-content equality → mark delivered.
- FOUND_CONFLICT → quarantine; never overwrite or mint a replacement identity.
- NOT_FOUND_COMPLETE → append the same immutable envelope and then read it back.
- UNKNOWN → preserve UNKNOWN and retry reconciliation later; do not infer absence or delivery.

The Foundation event is not considered delivered until a typed append receipt and exact primary read-back prove immutable content equality.

## 4. D01 disposition — caller-visible state and operational ownership

**ACCEPT-WITH-CONDITIONS**

### 4.1 Separate source-write and audit-delivery outcomes

A successful source transaction and successful Foundation audit delivery are separate facts. The application result must expose both and must never describe a committed source intent as Foundation-audited before exact delivery confirmation.

Accepted audit-delivery states:
- **PENDING:** mapping revision and source intent committed; Foundation delivery not yet confirmed.
- **DELIVERED:** exact typed append receipt and exact primary read-back prove immutable equality.
- **UNKNOWN:** append/read-back outcome is ambiguous or incomplete; preserve the same identity and reconcile.
- **QUARANTINED:** definite content conflict, invalid envelope, policy rejection or unrecoverable producer mismatch; no automatic rewrite or retry under a new identity.

### 4.2 Consumer rule

The authenticated Intake task host may consume a mapping set as verified provenance only when its audit-delivery state is DELIVERED and the task's exact signal/request versions, Business scope, payload digest, evidence references and classification-policy version match.

PENDING, UNKNOWN, QUARANTINED, legacy or mismatched mapping sets are not consumable as verified mappings. The source record may remain inspectable through authorized diagnostic paths, but no task enqueue or model processing is implied.

### 4.3 Operations

- The operational owner is the TIA Application Operations function; this is a functional responsibility, not a fabricated employee or production Agent.
- The embedding host owns explicit bounded relay scheduling, start/stop lifecycle, backlog monitoring and alert routing. Runtime composition does not start a hidden worker.
- PENDING is eligible for a later bounded relay tick using the same identity. UNKNOWN is reconciled before any append attempt. QUARANTINED requires controlled investigation and a new corrected mapping revision if correction is justified; it is never manually promoted to DELIVERED.
- Use existing Foundation incident/notification facilities where accepted; do not create a parallel exception queue.
- No numeric SLA, retry interval or alert threshold is invented here. These remain operator-configured until an approved operational objective exists. A sustained PENDING/UNKNOWN backlog is visible and must not be silently discarded.

## 5. D04 disposition — minimization and lifecycle

**ACCEPT-WITH-CONDITIONS**

Approve the exact metadata-minimization objective in §3.3. Canonicalization uses a versioned UTF-8 JSON projection with deterministic key ordering and compact separators; SHA-256 digests are integrity/correlation references, not proof of source truth or legal permission.

Do not store raw payload values, full evidence bytes, source documents, prompts, model outputs, secrets, raw exception messages, or unrestricted free text in the audit event. Keep payload paths and field-level details in the authorized TIA mapping record, not duplicated in Foundation audit metadata. Only exact IDs, versions, counts and digests needed for traceability are included.

No new numeric bounds, identifier grammar, retention period, legal-hold rule, deletion rule or export entitlement is selected. Mapping revisions follow the governed lifecycle of their parent TIA request; Foundation audit records follow the existing Foundation records policy. No new automatic TTL or deletion is permitted. Where an authoritative retention schedule is absent, preserve records and do not invent a deletion period; resolve the schedule through the existing records-policy process before production activation.

## 6. Foundation / Architecture-Security technical disposition

**ACCEPT-WITH-CONDITIONS**

For non-production implementation, accept the source-outbox/post-commit-relay boundary against the existing typed Foundation append and exact primary lookup interfaces, subject to:
- exact actor/principal/employee and full-scope binding from fresh Foundation context;
- caller-owned TIA transaction for mapping revision plus source intent;
- typed append receipt and exact primary read-back;
- deterministic same-identity retry and UNKNOWN/conflict preservation;
- isolated PostgreSQL conformance tests for rollback, commit acknowledgement loss, duplicate/restart, append-before-ack, read-back outage and conflicting content;
- no parallel audit store, no direct UoW-reference equivalence assumption, and no production durability claim.

This is an internal delegated technical acceptance, not independent assurance. AD-040 independent assurance is not claimed. The D03 production SourcePolicyVerifier and ModelProcessingSourceAuthorizer remain absent as concrete production authorities; their absence continues to block live source retrieval/model transfer, not synthetic non-production writer conformance.

## 7. Implementation authorization and remaining gates

Authorized now:
- implement the exact non-production authenticated mapping writer through the existing TIAApplication;
- add immutable mapping-set revisions and a source-owned outbox on the same caller-owned TIA connection;
- add a distinct Intake Foundation relay with typed append and exact read-back;
- enforce verified-read consumption only for DELIVERED mappings;
- add migrations and disposable PostgreSQL conformance tests for the non-production code path;
- run consolidated D05/DB2-L/Project Activity/Enterprise Batch checks and update the issue and handover with evidence.

Still not authorized or not established:
- production permission catalogue activation, role mapping or individual grants;
- applying migrations or writing persistent production data;
- production runtime cutover, deployment, release or gate acceptance;
- live source retrieval, model-provider transfer, credentials, paid use or external communication;
- claiming independent AD-040 assurance or production durability;
- treating this mapping permission as authority for enqueue, model processing, evidence transfer, provider invocation, task execution or external communication.

W0/W1, W2, DB2-L/#1358, Group engine/#521, D03 production authority and TIA Production/#455 remain separate acceptance gates. The PostgreSQL Agent Runtime remains NON_ACTIVATABLE until those gates are actually accepted.

## 8. Decision outcome

This decision closes the internal design-disposition questions for the exact Intake mapping writer and authorizes a bounded non-production implementation package. It does not claim that the code exists, that CI has passed, that a permission is registered/granted, that Foundation delivery is operational, or that any production gate is closed.
