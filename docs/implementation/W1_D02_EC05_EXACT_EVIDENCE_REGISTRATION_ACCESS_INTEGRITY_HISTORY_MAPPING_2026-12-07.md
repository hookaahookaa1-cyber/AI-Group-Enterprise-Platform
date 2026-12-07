# W1 D02 EC-05 — Exact Evidence Registration, Access, Integrity & History Mapping

**Date:** 2026-12-07  
**Status:** CURRENT-SOURCE MAPPING / BLOCKER REGISTER — NOT ACCEPTED CONTRACT  
**Source baseline:** PR #1067 head `bb34eda0922207a52eddcea12742003ad54af938`  
**Policy authority:** D05-W1-EC05-001 (APPROVE-WITH-CONDITIONS — policy-class boundary only)  
**Related:** D04-W1-EC12 metadata minimization decisions; EC-03 approval evidence; EC-10 witness; EC-11 recovery/completeness; EC-12 SecretAccessAuditEvent; ARCHSEC-W1-EC05-EC11-001.

> This mapping records the source behavior and outstanding contract choices. It does not create permissions, decide uploader/Owner exceptions, authorize download/export, define a new API/schema, or authorize runtime or production changes.

## 1. Exact D05 class boundary

The five bounded Foundation action families are:
- `evidence.register` — registration result;
- `evidence.integrity_check` — persisted byte-integrity verification result;
- `evidence.metadata_read` — metadata access attempt through trusted facade;
- `evidence.integrity_verify` — request/access attempt to run verification through trusted facade;
- `audit_history.read` — audit-history access attempt.

The class does not silently include raw content-store operations, internal `check_integrity`, object/orphan listing, generic repository history helpers, content download/export, ApprovalRequest/ApprovalRecord/DecisionRecord, Group Tool witness/receipt, recovery/completeness proof, or SecretAccessAuditEvent. No general evidence-content download/export API was found in the inspected Foundation facade.

Keep access-decision events distinct from operation-result events. Keep Foundation AuditEvent separate from all other source streams.

## 2. Evidence registration — `evidence.register`

### 2.1 Source path and exact event

`FoundationApplication.register_evidence_as(context, ...)` derives employee identity from the live trusted request context and requires an evidence content-store adapter, then calls `EvidenceRegistryService.register`. The facade does not invoke `require_scope` or another exact target-scope permission check.

The service:
1. validates required identifiers, filename, media type, non-empty bytes and size limit;
2. checks uploader is a registered employee;
3. checks supported target resource exists;
4. rejects duplicate evidence ID;
5. derives storage scope as opaque `<resource_type>:<resource_id>`;
6. writes content first using `put_scoped(scope, storage_key, content)`;
7. compares returned byte count and SHA-256 with submitted content;
8. in a repository transaction, inserts EvidenceRecord and appends Foundation AuditEvent.

| Event field | Observed value |
|---|---|
| Action | `evidence.register` |
| Outcome | `stored_unverified` |
| Actor | trusted employee ID supplied to service by facade |
| Resource | `evidence` / evidence ID |
| Scope | `resource_type:resource_id` (opaque resource reference, not canonical Group/Company/Business authorization scope) |
| Event identity | deterministic `audit:evidence:register:<evidence_id>` |
| Payload | no evidence bytes/document text; metadata stores filename, declared media type, size, SHA-256, storage key, uploader and resource linkage |

Registration is successful only after content receipt validation and metadata + Foundation audit transaction return. The event itself does not prove an independent witness receipt or production durability.

### 2.2 Commit, compensation and UNKNOWN

Content object publication and metadata/audit transaction are separate commit boundaries. The current code attempts compensating deletion when receipt validation or metadata/audit transaction fails; this is not cross-store atomicity or a durable intent protocol.

- Receipt size/digest mismatch: attempt delete then raise mismatch error. In the mismatch branch, a delete failure can replace the mismatch exception; no exact double-failure test was established in this review.
- Metadata insert/audit append failure: attempt content deletion; if compensation also fails, preserve the original registration exception and chain the compensation exception. Content may remain as a scoped orphan.
- Orphan discovery is read-only, resource-scoped and bounded (default 100); it must run against a quiescent scope because concurrent registration can temporarily expose content before metadata commit. It does not delete or repair.
- A lost content-store acknowledgement, uncertain metadata commit acknowledgement, process interruption, or failed compensation must not be inferred as clean failure or success. Preserve same evidence identity and explicit UNKNOWN until authoritative source reconciliation is possible; no blind retry or automatic deletion.

### 2.3 Exact-scope authorization blocker

The trusted facade proves caller identity, and the service proves uploader registration and target existence. Neither proves the caller has current permission against the target's canonical Group/Company/Business ancestry. An existing characterization test explicitly demonstrates registration succeeds for an authenticated active employee without a scoped evidence-registration grant.

No permission identifier is selected or approved here. The proposed evidence-specific identifiers in older D02 drafts remain proposals only. D02/D05/Owner must resolve the exact action policy and any governed exception before implementation. Do not infer permission from uploader identity, resource existence, content-store scope partition or Owner identity.

## 3. Metadata read — `evidence.metadata_read`

Observed `get_evidence_as` sequence:
1. validate live TrustedRequestContext and derive employee ID;
2. require evidence adapter and load EvidenceRecord;
3. missing record: append denied access event then re-raise not-found;
4. allow if caller principal is enrolled Owner OR trusted employee ID equals immutable `uploaded_by`;
5. otherwise append denied event and raise AccessDenied;
6. allowed path appends access event then returns EvidenceRecord metadata only.

Event records the evidence resource and its `resource_type:resource_id` scope string. The current uploader-or-Owner local rule is not a proven exact-scope authorization contract. Uploader identity alone is not an approved enduring access grant. Owner exception also requires explicit governance disposition; do not silently equate Owner identity with every resource-scope grant.

The access event contains no content bytes or document text. A successful metadata read does not prove content bytes were read.

**Append semantics:** if the access-event append fails, metadata is not returned in the inspected facade path. This is fail-closed for return, but the caller sees append failure rather than the original access result. Preserve and document the actual result; do not claim the read did not occur if later paths change or commit status is ambiguous.

## 4. Integrity verification — `evidence.integrity_verify` vs `evidence.integrity_check`

### 4.1 Access attempt

`verify_evidence_integrity_as` derives trusted employee ID, loads the record, audits missing-record denial, then applies the same uploader-or-enrolled-Owner rule as metadata read. It appends `evidence.integrity_verify` with outcome `allowed` before invoking the verification service. A denied actor receives a denied access event and no verifier call.

This event is an authorization/access attempt, not a successful integrity result.

### 4.2 Verification result

`EvidenceRegistryService.verify_integrity` reads bytes from the exact resource storage scope and compares both byte length and SHA-256 against immutable registered metadata. Missing/unsafe content yields `INTEGRITY_FAILED`; mismatch yields `INTEGRITY_FAILED`; a match yields `INTEGRITY_VERIFIED`. It updates only verification status/time/note and appends `evidence.integrity_check` in a repository transaction.

The result event actor is the trusted employee ID passed by the facade; resource is evidence/evidence ID; scope is the resource storage scope; outcome is the resulting status. The verification note is currently stored in Foundation's original AuditEvent reason and EvidenceRecord verification_note. D04 excludes raw reason and its digest from the future witness envelope/mapping fingerprint by default; Foundation remains source authority. Do not copy verification note, content, or document details into a witness envelope.

If verification fails after the access event, the earlier `evidence.integrity_verify=allowed` remains an access fact, not a success claim. If verification metadata/audit transaction fails, do not infer whether content was successfully inspected from the caller exception alone; test transaction rollback and lost acknowledgement per adapter. The read-only `check_integrity` helper returns bool and does not update metadata or append an audit event; it is not the D05 integrity-check producer.

## 5. Audit-history access — `audit_history.read`

The trusted `audit_history_as_owner` facade derives employee identity, checks whether the principal is the enrolled Owner, and appends `audit_history.read` with allowed/denied outcome before returning or denying. Event scope is fixed `governance:audit`; resource is `audit_history`, with requested resource ID or `*`. Non-Owner is denied after the access attempt is recorded. Append failure prevents history return.

The returned result is only a filtered tuple using optional correlation/resource filters. Repository protocol has no bounded limit/cursor, snapshot token, high-water mark, declared count, event-ID/scope filter or terminal completeness assertion. The in-memory adapter sorts by `occurred_at`; SQLite orders by `occurred_at, rowid`. Timestamp order and SQLite rowid are not stable cross-adapter pagination boundaries. Empty result is not proof of absence.

Therefore:
- `audit_history.read=allowed` means the request passed the current Owner gate and the access event was appended; it does not mean the returned history is complete.
- Partial, changing, unavailable, filtered or otherwise unproven enumeration remains UNKNOWN / NOT_PROVABLE.
- Completeness proof and recovery are EC-11; independent witness is EC-10; neither is established by this read event.
- No event-history export/download producer is included absent a real source path and separate classification.

## 6. Actor, scope and source distinctions

| Family | Actor source | Scope form | Distinct from |
|---|---|---|---|
| evidence.register | trusted employee context | `resource_type:resource_id` | storage object receipt; metadata commit |
| evidence.metadata_read | trusted employee context | evidence resource reference | actual content read |
| evidence.integrity_verify | trusted employee context | evidence resource reference | verification result |
| evidence.integrity_check | trusted employee passed by facade | evidence resource reference | access decision |
| audit_history.read | trusted employee context | `governance:audit` | complete-history proof |

The evidence scope string is not a canonical Group/Company/Business scope and must remain opaque until an authoritative resource-to-scope resolver contract is approved. Do not parse or infer ancestry from the string. Employee/Owner actor IDs remain separate from principal IDs.

EvidenceRecord source identity, uploader, target resource, digest and storage key are immutable in the repository update contract; only verification state/time/note may evolve. Preserve the original EvidenceRecord and Foundation AuditEvent as source records. Do not merge with approval records or witness records.

## 7. Required characterization and conformance evidence

Existing source/test evidence inspected (not executed in this task):
- registration success starts STORED_UNVERIFIED and records digest;
- scoped content store isolation by exact resource reference;
- metadata + audit append failure rolls back SQLite metadata and attempts content compensation, with reopen verification;
- failed compensation preserves primary registration error and leaves read-only discoverable orphan;
- byte mismatch/missing content produce integrity-failed state;
- immutable evidence identity/digest/uploader/storage key;
- metadata read allowed/denied and no content bytes in audit event;
- missing metadata/verify lookup denial is audited;
- integrity access event and result event both exist;
- metadata/history access append failure prevents returning the requested result;
- audit-history tuple has no snapshot ID, high-water mark, expected count, cursor or complete flag;
- request correlation reaches metadata-read event in the tested request-boundary path.

Required unclosed cases:
1. Exact-scope negative tests for register, metadata read and verify, including stale/revoked assignment, cross-Company/Business and Owner/uploader exceptions.
2. Registration content-store write failure, receipt mismatch + delete failure, lost put acknowledgement, metadata commit lost acknowledgement, process crash at every boundary, compensation failure and same-identity resolution.
3. Verification content-read failure, metadata update failure, integrity-check append failure, lost commit acknowledgement and reopen/UNKNOWN behavior.
4. Metadata/read/verify/history access-audit append failure and denial preservation without changing the decision.
5. Audit-history concurrent mutation, pagination boundary, duplicates/gaps, stable ordering, pinned snapshot/high-water/count/cursor and terminal completeness proof.
6. Canonical resource ancestry mapping and actor/principal/employee binding at actual production composition roots.
7. D01 operator handling for orphan/UNKNOWN/quarantine and no-blind-retry; D04 provenance/retention/legal-record advice; Architecture/Security authorization/trust review; AD-040 independent assurance.

Tests were inspected only. No application tests were run by this mapping.

## 8. Collaboration and business-throughput guardrail

This work does not create a reason to restrict ordinary authorized internal reads, research, commercial analysis, buyer/supplier discovery, verification, or group-wide knowledge reuse. Exact-scope authorization is a real unresolved evidence-access policy issue, not a universal per-record approval or witness lookup. Keep ordinary collaboration low-friction under existing group-wide sharing decisions. Protect actual evidence objects and unauthorized access without introducing unnecessary internal silos.

## 9. Non-authorization and status

No evidence permission identifier, role/grant, Owner/uploader exception, download/export API, schema, resolver, witness bridge, mandatory witness coverage, provider, storage topology, encryption/key custody, retention/legal hold/deletion, backup/restore, replay, deployment or production operation is approved. SQLite and filesystem adapters are reference/local components, not production storage selections. EC-05 technical contract remains DRAFT; ARCHSEC review remains REVIEWED-WITH-BLOCKERS; AD-040 is independent and not completed. GAP-06/GAP-07 remain open; W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.
