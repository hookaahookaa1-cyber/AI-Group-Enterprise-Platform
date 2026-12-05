# W1 D02 EC-05 — Exact-Scope Evidence Source & Call-Site Reconciliation

**Document type:** D02 source/call-site reconciliation and technical proposal  
**Date:** 2026-12-05  
**Status:** DRAFT / NOT ACCEPTED — no runtime implementation authorization  
**Technical custodian:** D02 Technology & AI Systems  
**Policy steward:** D05 Legal & Governance  
**Operational owner:** D01 Operations & Organizational Management  
**Records consultation:** D04 Learning, Development & Knowledge Management  
**Source baseline:** current main at 703fc508b79f5ed5ce9d54c31b826f08b4fc1fd4

> This document records current source behavior and proposes bounded requirements. It does not approve permission names, Owner/uploader exceptions, schema/API changes, storage provider, retention, deletion, replay, production operation or W1 acceptance.

## 1. Purpose

EC-05 covers evidence registration, metadata/content access, integrity verification and audit-history access. These are separate actions and must not be treated as one generic evidence permission or one audit event.

The current Foundation source has a generic exact-scope authorization capability, but the evidence application facade does not call it for register/read/verify. The current evidence store uses content-first publication followed by a separate metadata/audit Unit-of-Work and compensating deletion. The current audit-history list is filtered, not a complete snapshot-pinned history proof.

## 2. Current source and call-site observations

### 2.1 Registration facade

**Source:** src/group_foundation/application.py, register_evidence_as.

Observed sequence:
1. Derive employee ID from TrustedRequestContext using _trusted_employee_id.
2. Check that evidence storage adapter is configured.
3. Call EvidenceRegistryService.register with evidence ID, caller-supplied resource type/ID, filename, media type, content and trusted uploader employee ID.

**Gap:** no explicit require_scope / exact target authorization call appears in this facade path. A trusted employee identity is not proof that the employee has permission to register evidence against the exact target Group/Company/Business/resource.

### 2.2 EvidenceRegistryService.register

**Source:** src/group_foundation/evidence.py, register.

Observed checks and effects:
- validates evidence ID, resource type/ID, media type and uploader;
- validates filename, non-empty bytes and configured size limit;
- checks uploader is a registered employee;
- checks resource type/ID exists in the supported registry;
- rejects duplicate evidence ID;
- derives a storage scope string from resource type and resource ID;
- writes the content object through content_store.put_scoped;
- validates the returned object size and SHA-256;
- opens a repository transaction, adds EvidenceRecord and appends Foundation AuditEvent action evidence.register;
- if metadata/audit transaction fails, attempts compensating deletion of the content object; if compensation also fails, preserves the primary error and chains the compensation error.

**Gaps / limits:**
- registered employee and existing resource are not equivalent to exact permission/assignment/grant authorization;
- the content store and repository/audit transaction have separate commit boundaries;
- compensation is not a durable intent/typed acknowledgement protocol and does not prove atomicity;
- a lost content-store acknowledgement, lost metadata/audit commit acknowledgement or failed compensation requires same-identity resolution and explicit UNKNOWN/orphan handling;
- the audit event currently uses evidence_id as a deterministic event suffix, but no stable cross-store operation_id or typed append receipt is established by this method.

### 2.3 Metadata read

**Source:** src/group_foundation/application.py, get_evidence_as.

Observed behavior:
- derive trusted employee ID;
- load EvidenceRecord;
- allow if caller principal is the enrolled Owner or employee ID matches record.uploaded_by;
- append an evidence.metadata_read Foundation AuditEvent with allowed/denied outcome;
- return metadata.

**Gap:** uploader-or-Owner is the current local rule, not proof of exact current Group/Company/Business read authorization. There is no separate evidence.metadata.read permission check in this facade. The event is an access-decision record, not proof that all evidence history was enumerated or that content bytes were read.

### 2.4 Integrity verification

**Source:** src/group_foundation/application.py, verify_evidence_integrity_as.

Observed behavior:
- derive trusted employee ID;
- load EvidenceRecord;
- allow if enrolled Owner or uploader;
- append evidence.integrity_verify with outcome allowed;
- invoke EvidenceRegistryService.verify_integrity and return its result.

**Gap:** the allowed access audit is appended before the integrity operation result. If verification fails or the later result audit/record update fails, the access event is not a successful verification outcome. Read and verify are not separate exact-scope permission checks in this facade.

### 2.5 Existing exact-scope authorization capability

**Source:** src/group_foundation/scoped_access.py, require_scope.

The existing method validates:
- Scope type and existence/consistency in Group → Company → Business ancestry;
- active permission-catalog definition;
- registered employee actor;
- active role assignment covering the requested scope;
- Owner-approved role-permission mapping covering action/scope;
- active subject permission grant;
- active workforce identity where present;
- explicit Owner approval for owner-reserved permissions.

This is a candidate authorization primitive for the evidence facade, but the current evidence register/read/verify methods do not invoke it. D02 must not assume the four proposed evidence permission names already exist in the catalogue or are granted to any role.

**Denial failure:** _audit_scope_denial appends Foundation AuditEvent before require_scope raises its denial/not-found exception. If append_audit raises, it can replace the intended denial. This is a separate Foundation denial-preservation gap and must be addressed without changing the authorization decision.

### 2.6 Audit-history enumeration

**Source:** src/group_foundation/repository.py, RegistryRepository.list_audit_events.

The current protocol exposes optional correlation/resource filters and returns a tuple. It does not define a snapshot token, high-water mark, bounded cursor, declared count, deterministic page ordering or terminal completeness proof. A filtered result, empty result or timestamp-sorted tuple cannot prove that no event is missing.

## 3. Proposed exact-action permission model (NOT APPROVED)

D02 proposes distinct permission identifiers, subject to D05 policy and Owner-approved permission-catalog governance:

- evidence.register — create evidence metadata and publish content for one exact target scope;
- evidence.metadata.read — inspect metadata for one exact target scope;
- evidence.integrity.verify — execute integrity verification for one exact target scope;
- evidence.history.read — enumerate audit/evidence history under an explicit snapshot/filter scope.

No permission is created or granted by this proposal. Existing uploader/Owner behavior must be explicitly reviewed; uploader status alone must not be silently treated as an enduring read/verify permission. Any Owner exception must be explicit, policy-governed and separately tested.

For each operation:
1. derive actor only from trusted context;
2. resolve target resource to canonical Group/Company/Business ancestry from the source of record;
3. reject inconsistent or ambiguous ancestry;
4. call the accepted exact-scope authorization primitive for the exact action;
5. keep SYSTEM, unknown actor, workload principal, employee, role and Owner identities distinct;
6. audit the authorization decision separately from the operation result;
7. preserve the denial if denial-audit append fails, and record evidence failure through a separately governed exception path.

## 4. Proposed registration lifecycle (NOT APPROVED)

The current content-first operation must not be described as cross-store atomic. D02 proposes the following logical stages for future design review:

| Stage | Required evidence | Ambiguous result |
|---|---|---|
| PREPARED | Stable operation_id, evidence_id, exact scope, trusted actor, digest and bounded metadata durably recorded | UNKNOWN; no content write until intent acknowledgement is proven |
| CONTENT_PUBLISHED | Content store confirms exact storage key, scope, size and digest | UNKNOWN if object may exist but acknowledgement/read-back is unresolved |
| METADATA_COMMITTED | EvidenceRecord and corresponding Foundation event confirmed with typed acknowledgement | UNKNOWN if transaction may have committed but acknowledgement is missing |
| REJECTED | Authoritative source proves the stage did not commit | Retry only if the accepted contract permits same-identity retry |
| COMPLETE | Every required stage has exact confirmed evidence | Do not infer from content-only or metadata-only success |

Compensation remains best-effort cleanup, not proof of atomic rollback. If cleanup fails, preserve the original failure, exact object/evidence identity, scope, digest and orphan status for read-only investigation. No automatic deletion or retention rule is implied.

## 5. Proposed read, verify and history semantics (NOT APPROVED)

- Metadata read, content read, integrity verification and history enumeration are separate operations.
- Authorization event is not an operation-success event.
- Verification must have a stable operation identity and a terminal normalized result; pre-operation allowed audit cannot be interpreted as successful verification.
- If verification may have run but terminal outcome/acknowledgement is unresolved, preserve UNKNOWN.
- History access requires a snapshot-pinned, bounded, authorized enumeration. Missing snapshot, high-water, cursor, count, sequence or terminal proof yields UNKNOWN / NOT_PROVABLE.
- A filtered query or empty page cannot prove absence.
- History retrieval itself must be attributable and scoped; it does not inherit access from the business operation.

## 6. Required conformance cases (proposed, not executed)

| ID | Scenario | Required result |
|---|---|---|
| EC05-AUTH-01 | Registered employee has no exact-scope evidence.register permission | Denied before content publication |
| EC05-AUTH-02 | Permission for Business A; attempt to register against Business B | Denied; no cross-scope content or metadata |
| EC05-AUTH-03 | Caller-supplied resource ancestry conflicts with canonical registry ancestry | Denied; no scope inference |
| EC05-AUTH-04 | Uploader no longer has current exact-scope metadata-read permission | Denied unless a separately accepted policy explicitly grants an exception |
| EC05-AUTH-05 | metadata.read permission only; attempt integrity.verify | Denied before verification side effect |
| EC05-AUTH-06 | Stale assignment, inactive identity or revoked grant | Denied before content/read/verify action |
| EC05-FAIL-01 | Content put rejects before publication | REJECTED; no metadata/audit record |
| EC05-FAIL-02 | Content put may commit but acknowledgement is lost | UNKNOWN; same operation identity read-back; no duplicate under new identity |
| EC05-FAIL-03 | Metadata/audit transaction fails after content publication | Preserve primary error; compensate only under provider contract; otherwise UNKNOWN |
| EC05-FAIL-04 | Compensation fails | Preserve primary error and explicit orphan evidence; no automatic deletion |
| EC05-FAIL-05 | Denial audit append fails | Caller-facing denial remains denial; evidence failure separately observable |
| EC05-FAIL-06 | Integrity verify runs but terminal audit/update fails | UNKNOWN; no false verified result |
| EC05-HIST-01 | Page gap, duplicate, changed filter/scope or cursor reuse | UNKNOWN / NOT_PROVABLE |
| EC05-HIST-02 | Missing high-water/count/terminal proof | UNKNOWN / NOT_PROVABLE |
| EC05-HIST-03 | Cross-Business history query | Denied; no metadata leak |

These cases must be reconciled with the accepted D02 contract before converting to executable acceptance tests. Existing intentionally red PR #904 is characterization work, not a conformance pass.

## 7. Required reviews and disposition

- **D05:** decide uploader/Owner exceptions, exact policy classes and approved permission catalogue semantics; no implicit grant.
- **D01:** define denial-preserving operational exception, orphan/quarantine handling and no-blind-retry behavior.
- **D04:** review evidence provenance, historical-read records, purpose, minimization, legal hold, retention and deletion constraints. Numeric lifecycle policy remains OPEN.
- **Architecture/Security:** review exact ancestry, trusted actor binding, content-store/repository failure domains, denial append failure, integrity result ordering and complete-history proof.
- **AD-040:** independently assess the accepted contract and exact negative/fault test evidence; remains NOT ASSIGNED / NOT STARTED.

**D02 disposition:** source and call-site behavior is confirmed at the bounded locations above. Exact-scope evidence authorization, cross-store intent/acknowledgement, denial preservation and history completeness remain OPEN / BLOCKING. No runtime implementation is authorized.
