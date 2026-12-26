# D05 Decision Request — TIA Intake Payload-Mapping Write Authority

**Date:** 2026-12-26  
**Status:** DISPOSITIONED — exact permission and EC-08 action approved with conditions by delegated decision-surrogate record 2026-12-26  
**Owner direction:** Prepare a dedicated mapping-write permission design, separate from `tia.intake.task.enqueue`; contract review precedes activation or grant.  
**Related:** Issue #2170; merged PR #2171; `TIA_INTAKE_PAYLOAD_MAPPING_WRITE_AUTHORITY_CONTRACT_2026-12-26.md`.

## 1. Decision requested

D05 is asked to review and disposition the exact proposed TIA Intake mapping-write authority and its audit/event classification. This request does not represent a D05 decision and does not authorize catalogue registration, activation, role mapping, individual grant, schema changes, production writes or runtime activation.

**Proposed permission identifier:** `tia.intake.payload_mapping.write`  
**Proposed resource:** `tia_intake_payload_mapping_set`  
**Proposed scope:** exact Business scope only.  
**Proposed operation:** create one new immutable version of a mapping set for an exact parent TIA Intake signal/request version, after trusted evidence readback and policy-derived field classification.

The operation does not authorize enqueue, model processing, evidence transfer, provider invocation, task execution, external communication or RFQ dispatch.

## 2. Existing governance boundaries to preserve

The existing D05 decisions distinguish:

- **EC-04:** `permission_catalog.create` and `permission_catalog.transition` — permission-definition catalogue lifecycle.
- **EC-02:** `access.grant/revoke`, `permission.grant/revoke`, `role_permission.grant/revoke` and authorization outcomes — role/subject access and authorization decisions.
- **EC-03:** approval requests, ApprovalRecord and reserved-authority decisions — separate from catalogue lifecycle and access mapping.
- **EC-08:** TIA commercial-process activity — the exact classification of the business mapping-write producer event requires explicit confirmation; it must not be inferred solely from the permission identifier.

These are event-class boundaries, not approval of this individual permission, its description, a role mapping or any grant.

## 3. Proposed D05 disposition questions

D05 is requested to record explicit decisions for:

1. Whether the proposed permission is a valid, sufficiently narrow business action and whether its identifier/resource semantics are acceptable.
2. Whether the Foundation authorization evaluation for this permission is EC-02, with exact actor, action, resource, Business scope and allow/deny/not-found outcome.
3. Whether permission-definition creation and lifecycle use the existing EC-04 `permission_catalog.create/transition` producer family, and what evidence is required to bind this exact definition to Owner approval.
4. Whether the mapping-set creation business event belongs to EC-08, and if so, the exact producer action/resource/event envelope and minimized metadata. If not, D05 should identify the correct existing event class or request the applicable higher-level disposition.
5. Whether any part is Owner-reserved. Do not infer `owner_reserved` from the permission name or department; D05 must explicitly determine the classification and rationale.
6. Which actor/role may eventually receive a Business-scoped role mapping or individual grant, and what assignment, approval and segregation-of-duties checks apply. This is a later EC-02 decision, not part of catalogue activation.
7. Required revocation behavior, stale-session/permission revalidation, audit append failure behavior, transaction ownership and retention/read-history dependencies.

## 4. Technical contract proposed for review

The merged PR #2171 contract proposes:

- a fresh Foundation `TrustedRequestContext` and exact Business scope;
- canonical Intake application-service ownership, not repository-level writes;
- authoritative re-read of parent signal/request/hypothesis and D03 evidence;
- field classification derived from existing approved policy and trusted source-rights/evidence facts, never from a caller-controlled lower label;
- complete payload-leaf coverage and exact payload digest;
- immutable mapping-set revisions, predecessor linkage, optimistic concurrency and idempotency;
- one caller-owned transaction for mapping rows and the required audit event, or stop for an approved alternative if Foundation audit cannot join the transaction;
- verified write provenance and exact parent/payload binding before the authenticated task host consumes the mapping.

Existing source-based classification decisions remain `DEC-TIA-MVP-OPERATING-001` and `DEC-TIA-WP2-WP3-CLASSIFICATION-001`. This request proposes no new taxonomy.

## 5. Permission lifecycle sequence — no implicit steps

The expected governed sequence, subject to the applicable decisions, is:

1. D05 dispositions the action semantics and producer/event classification.
2. The exact permission definition is prepared as DRAFT through the existing Foundation catalogue lifecycle, with the required Owner authority.
3. Owner-only activation is separately and explicitly performed if approved.
4. A role-permission mapping is separately approved under EC-02 and only for a role with a covering active assignment.
5. Any individual scoped grant follows its own approved mapping, assignment and Owner-approval requirements.
6. Application implementation is separately validated against the accepted action and transaction/audit contracts.

No stage implies the next. A catalogue entry is not a grant. Activation is not a role mapping. A role mapping is not an individual grant. A mapping-write grant does not authorize enqueue, model processing or transfer.

## 6. Evidence and open blockers

- Issue #2170 source review found `PostgreSQLIntakePayloadMappingRepository.save_for_request` accepts caller-supplied classification and has no Foundation trusted context/permission check.
- No canonical production application-service writer was identified in the bounded search.
- Existing `tia.intake.task.enqueue` does not authorize mapping creation and must not be reused.
- The proposed action has not been registered, activated or granted; no live production catalogue readback was performed.
- D03 production `SourcePolicyVerifier` and `ModelProcessingSourceAuthorizer` remain separate prerequisites.
- W0/W1, DB2-L and TIA Production gates remain independently applicable; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.

## 7. Requested output from D05

A versioned decision record with:

- approved / approved-with-conditions / rejected / deferred disposition for each question above;
- exact permission identifier, description, resource and Business-scope semantics;
- explicit EC-02 / EC-04 / EC-08 producer and event-class mapping (or rationale for another class);
- explicit `owner_reserved` classification and rationale;
- Owner approval binding and lifecycle requirements;
- grant/role/assignment/SoD prerequisites;
- required audit envelope, transaction and failure semantics;
- open conditions and evidence needed before implementation.

**Current disposition:** PREPARED FOR REVIEW ONLY. No D05 decision, Permission Catalogue registration, activation, role mapping, grant, code implementation, schema/migration, production write or provider/external operation is claimed.


## 8. Supplemental producer-action proposal — permission is not the audit event

The current D05 source decisions were rechecked against the exact TIA action lists:

- D05-W1-EC08-001 approves only its enumerated TIA commercial-process actions.
- D05-W1-FND062-001 adds five exact `TIAApplication._audit` action values and expressly states that every other unlisted helper action remains UNKNOWN / NOT_PROVABLE.
- Neither decision enumerates an Intake payload-mapping business producer event. Therefore the proposed permission identifier in §1 is not itself an approved EC-08 audit action, and no mapping-write producer may be treated as FOUNDATION_ONLY or EC-08 by inference.

**Recommended exact business-event action for D05 review:** `tia.intake.payload_mapping.create`  
**Recommended resource type:** `tia_intake_payload_mapping_set`  
**Proposed permission remains:** `tia.intake.payload_mapping.write`  
**Proposed scope:** exact Business scope; exact parent Intake signal/request identity and immutable mapping-set version.

Rationale: the permission expresses the narrowly granted capability to create a new mapping-set revision; the audit action records the completed business event. Keeping these identifiers distinct avoids treating a permission decision (EC-02) as proof that a mapping-set creation actually occurred (candidate EC-08 producer event). The audit action must be emitted only by the canonical authenticated application service after the write's terminal outcome is known; denied authorization remains a Foundation EC-02 outcome, not a successful TIA business event.

**D05 decision requested:** confirm, amend or reject the proposed audit action/resource and determine whether it belongs to EC-08 or another exact event class. Until that decision is recorded, the proposed producer action remains UNKNOWN / NOT_PROVABLE and must not be emitted as an approved production audit event. This recommendation does not alter the permission contract or authorize any code, schema, catalogue, grant or runtime change.


## 9. Final delegated disposition — 2026-12-26

The exact permission capability tia.intake.payload_mapping.write and exact successful business event tia.intake.payload_mapping.create (resource tia_intake_payload_mapping_set) are approved with conditions under the delegated D05 decision-surrogate authority recorded in docs/implementation/TIA_INTAKE_MAPPING_DELEGATED_AUTHORITY_DECISIONS_2026-12-26.md. The event is added to EC-08 as an exact action only. EC-04 catalogue lifecycle, EC-02 authorization/role mapping/grant, and any Owner-only activation remain separate. No catalogue registration, activation, grant, production write, provider transfer, task execution, external communication or production activation is performed or authorized by this amendment.
