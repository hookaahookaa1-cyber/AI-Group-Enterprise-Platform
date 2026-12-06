# W1 EC-05 — Metadata Read, Integrity Verification & Audit-History Source Reconciliation

**Date:** 2026-12-06  
**Source baseline:** `main` at `354aca58f1359c6abf035a3c97945109657fbdfe`  
**Status:** Documentation-only source reconciliation; NOT an accepted D02 contract, NOT runtime authorization, NOT W1/AD-040 acceptance.  
**Related:** D05-W1-EC05-001; W1 D02 EC-05 source/call-site reconciliation draft; F-01 targeted verification plan.

## 1. Purpose and boundary

This supplement closes a source-review omission in the F-01 verification plan: the exact-scope authorization review must cover not only evidence registration, but also metadata read, integrity verification and audit-history access.

This document records the inspected source behavior and proposes bounded characterization/contract-conformance tests. It does not select permission identifiers, grant access, decide Owner/uploader exceptions, change caller-visible exception behavior, define an audit schema, or authorize runtime changes.

## 2. Exact source baseline

| Source | Blob SHA | Inspection boundary |
|---|---|---|
| `src/group_foundation/application.py` | `a7ad3ff99c1b89224b6db3aa3fe7e403c2275a4a` | Evidence registration/read/verify facade and audit-history facade methods |
| `src/group_foundation/evidence.py` | `7b8b6b88fe067c117c6fed68fc30ae36ab42a685` | Evidence metadata/content operations and integrity result |
| `src/group_foundation/scoped_access.py` | `a277b0b190f5b9f408768add90ed3356217feb87` | Existing `require_scope` primitive and denial audit path |
| `tests/test_evidence_registry.py` | `25862d80c39e79fe5a2fff6c7e12c4509f84bc6f` | Evidence store/registry tests; not proof of facade exact-scope authorization |

The branch was created from the observed main head above. These are bounded file inspections, not a claim that every dynamic caller or external integration has been enumerated.

## 3. Source-confirmed application behavior

### 3.1 Metadata read — `get_evidence_as`

Observed sequence:

1. Derive the employee identity from `TrustedRequestContext`.
2. Require the evidence storage adapter.
3. Load the `EvidenceRecord` by evidence ID.
4. If missing, append `evidence.metadata_read` with denied outcome and re-raise the not-found result.
5. Permit when the authenticated principal is the enrolled Owner OR the record's `uploaded_by` equals the trusted employee ID.
6. Otherwise append a denied event and raise `AccessDeniedError`.
7. On the permitted path, append an allowed event and return the metadata record.

**Confirmed gap:** the inspected facade path does not call `require_scope` or another exact Group/Company/Business authorization check. Uploader-or-enrolled-Owner is the current local rule; this review does not treat it as a D05-approved exact-scope permission model.

**Audit limitation:** the access event records the evidence resource and a scope string derived from `resource_type:resource_id`; that string is not itself proof that the target was resolved to canonical Group/Company/Business ancestry or that the actor held a permission for it.

### 3.2 Integrity verification — `verify_evidence_integrity_as`

Observed sequence:

1. Derive trusted employee identity and load the evidence record.
2. For a missing record, append a denied `evidence.integrity_verify` access event and re-raise.
3. Apply the same uploader-or-enrolled-Owner local check as metadata read.
4. Append `evidence.integrity_verify` with outcome `allowed`.
5. Invoke `EvidenceRegistryService.verify_integrity` and return its result.

**Confirmed gaps:**
- No exact-scope authorization call is present in this facade path.
- The allowed access event is appended before the integrity operation executes. It therefore records an access decision, not a successful integrity result.
- The integrity result is a separate event family, `evidence.integrity_check`, produced by the evidence service. The access event and verification result must remain distinct and correlated where the accepted contract requires it.

### 3.3 Audit-history access — `audit_history_as_owner`

Observed behavior:

1. Derive trusted employee identity.
2. Determine whether the authenticated principal is the enrolled Owner.
3. Append an `audit_history.read` event with allowed/denied outcome and fixed `governance:audit` scope key.
4. Reject non-Owner callers; for the Owner, return the filtered history query result.

**Confirmed limitation:** the Owner-only gate is a current application rule, not proof of a snapshot-pinned complete enumeration. The underlying repository list contract accepts optional correlation/resource filters and returns a tuple. It does not expose a snapshot token, high-water mark, expected count, bounded cursor, or terminal completeness receipt in the inspected protocol.

A successful `audit_history.read` event proves an access attempt was recorded; it does not prove that the returned history is complete, independently durable, or free of gaps/duplicates.

## 4. Relationship to the existing exact-scope primitive

`ScopedAccessMixin.require_scope(actor_id, permission, scope)` validates the requested scope against Group → Company → Business ancestry and checks active permission-catalog definition, employee, assignment, role-permission mapping, subject grant, workforce identity state and any Owner-reserved approval.

The inspected evidence registration/read/verify facade methods do not invoke that primitive. The source does not establish that proposed evidence-specific permission identifiers already exist in the catalogue or are granted to any role.

The denial path in `require_scope` calls `_audit_scope_denial` before raising the intended not-found/denial exception. Since the audit append is not caught there, an append exception can replace the intended denial. This is already separately characterized for F-02; this supplement does not prescribe a new exception-precedence contract.

## 5. Required tests — characterization before contract conformance

| ID | Scenario | Required evidence | Boundary |
|---|---|---|---|
| EVID-READ-01 | Non-uploader, non-Owner requests existing evidence metadata | Characterize current denial, audit event and absence of returned metadata | Characterization only; does not decide final permission policy |
| EVID-READ-02 | Uploader requests metadata for a record whose canonical target scope differs from the uploader's active assignment/grants | Demonstrate whether current uploader rule permits access despite absent exact-scope authorization | Must not encode current behavior as desired policy |
| EVID-READ-03 | Owner requests metadata for a target outside the Owner's ordinary assignment scope | Characterize current Owner exception separately from ordinary scoped authorization | Owner exception remains policy/Owner-governance gated |
| EVID-VERIFY-01 | Uploader invokes integrity verification for evidence without exact-scope permission | Characterize current authorization decision and whether verifier is invoked | No final access policy inferred |
| EVID-VERIFY-02 | Integrity verifier raises after the facade has recorded allowed access | Assert access event and verification-result event are distinct; record actual exception/result behavior | Does not select terminal outcome contract |
| EVID-VERIFY-03 | Integrity result audit/metadata persistence fails after content inspection | Characterize persisted state and caller-visible error; do not infer no effect | Requires fault injection at exact service boundary |
| EVID-HIST-01 | Owner requests filtered audit history | Record returned ordering/filter behavior and current event append behavior | Does not prove snapshot completeness |
| EVID-HIST-02 | History enumeration has missing/duplicate events or changes while pages are being read | Required future contract evidence: pinned snapshot/high-water/count/cursor/order/gap detection/terminal proof | Current tuple API cannot satisfy this proof by itself |
| EVID-AUDIT-01 | Access-decision audit append fails on metadata read, verify, or history read | Characterize actual exception precedence and whether data/result is returned | Do not freeze exception semantics before D02/D05 acceptance |

For every executed test, record exact test name, fixture type, injected failure point, tested commit SHA, CI workflow/run ID, and evidence limitations. The facade-specific rows EVID-READ-01..03, EVID-VERIFY-01..03, EVID-HIST-01..02 and EVID-AUDIT-01 remain unexecuted. Separate registration/storage fault characterizations were executed in PRs #967 and #968; they do not satisfy these facade-level cases.

## 6. Contract decisions required before runtime changes

D02/D05 and the relevant reviews must resolve, at minimum:

1. Whether registration, metadata read, integrity verification and history read have distinct exact-action permission requirements.
2. Canonical target-resource-to-Group/Company/Business resolution and rejection of inconsistent or ambiguous ancestry.
3. Whether uploader status confers any continuing access, and the exact scope and conditions of any Owner exception.
4. Separation of authorization-decision events from operation-result events.
5. Stable operation/event identity and append acknowledgement semantics where a read/verification operation can have an ambiguous terminal result.
6. History enumeration completeness contract: snapshot, high-water mark, expected count, bounded cursor, deterministic ordering, gap/duplicate detection and terminal completeness evidence.
7. Denial preservation and separately observable audit failure without changing a denial into an allow.

No permission name is selected or approved here. No role/grant is created. No runtime, schema, API, event mapping, provider, credential or deployment change is authorized.

## 7. Status and non-claims

- D05-W1-EC05-001 approves the EC-05 policy-class boundary with conditions; it does not grant evidence access or approve a technical contract.
- The D02 EC-05 source/call-site reconciliation and cross-class audit technical reconciliation remain drafts, not accepted contracts.
- This document is a bounded source reconciliation and test design only. It does not execute tests or prove production composition, durable audit custody, complete history, independent recovery, retention, backup/restore, or cross-store atomicity.
- AD-040 remains NOT_ASSIGNED / NOT_STARTED; W1 remains open; W2 remains blocked; W7 and Day-One/production acceptance are not established.


## 8. Additional content-store and integrity-persistence findings

A follow-up inspection of the low-level evidence service and storage adapters adds the following bounded findings.

### 8.1 Registration and content-store receipt

- `EvidenceRegistryService.register` validates uploader registration, target-resource existence, duplicate evidence ID, filename/content constraints, and then writes the content object before opening the repository transaction for metadata plus `evidence.register` audit.
- It checks the content-store receipt's byte count and SHA-256 against the submitted content before committing metadata.
- If the receipt mismatches, the code calls `delete_scoped` and then raises `InvalidRecordError`. The mismatch branch does not wrap the cleanup call: if deletion itself raises, that cleanup exception can replace the intended receipt-mismatch error. This is a source observation; no injected test for this exact double-failure branch was established in this review.
- For a later metadata/audit transaction failure, the service attempts compensation. If compensation also fails, it re-raises the original registration exception with the compensation exception as its cause. This preserves the primary registration failure but does not remove the possible orphan.

### 8.2 Orphan discovery is scoped and bounded

`list_orphaned_content_objects(resource_type, resource_id, limit=100)`:
- lists content objects for one explicitly named resource scope;
- compares those storage keys with metadata records in the repository;
- returns only unmatched objects and performs no deletion;
- documents that it should be run against a quiescent scope because an in-flight registration can temporarily expose content before metadata commits.

The current method has a default limit of 100 and no cursor/page token in its signature. Therefore it is a scoped diagnostic, not evidence of a complete global inventory or a complete enumeration when a scope contains more objects than the requested limit. The current implementation must not be described as an automated orphan-recovery or cleanup mechanism.

### 8.3 Integrity check versus integrity verification

Two distinct service methods exist:
- `check_integrity(evidence_id)` is read-only: it reads the content and compares byte length/SHA-256, without updating metadata or appending audit.
- `verify_integrity(evidence_id, actor_id)` reads content, derives a verified/failed status, then updates the EvidenceRecord and appends `evidence.integrity_check` inside the repository transaction.

The facade's earlier `evidence.integrity_verify` event is the access-decision event. The service's `evidence.integrity_check` is the result event. Neither should be substituted for the other.

The repository protocol exposes a transaction context and audit append, but this source inspection alone does not establish that every configured repository adapter has equivalent rollback/durability semantics. The in-memory repository's transaction context is explicitly a no-op boundary. Do not infer durable atomicity from the shared `with transaction()` syntax.

### 8.4 Additional characterization cases

| ID | Scenario | Required evidence | Boundary |
|---|---|---|---|
| EVID-COMP-04 | Content-store receipt size/digest mismatches and cleanup succeeds | Intended receipt mismatch error is returned; no metadata/audit row is created | Reference adapter only unless tested against configured store |
| EVID-COMP-05 | Content-store receipt mismatches and cleanup also raises | Capture actual exception precedence and whether the object remains discoverable | Characterization only; do not choose final error contract |
| EVID-ORPHAN-01 | More than 100 objects exist in one resource scope | Demonstrate current bounded result and whether callers can continue enumeration | Current method has no cursor; do not claim completeness |
| EVID-ORPHAN-02 | Orphan discovery runs during concurrent registration | Confirm transient uncommitted content can appear as an apparent orphan | Run only with controlled concurrency fixture |
| EVID-INTEGRITY-01 | Integrity result audit append fails after record update is attempted | Verify repository-adapter rollback behavior and persisted status independently after reopen | In-memory transaction is not rollback evidence |
| EVID-INTEGRITY-02 | Read-only `check_integrity` detects tampering | Assert no EvidenceRecord status change and no audit append | Existing tests cover the reference read-only behavior; production storage not implied |

## 9. Source and test evidence for this addendum

- `src/group_foundation/evidence.py`: blob SHA `7b8b6b88fe067c117c6fed68fc30ae36ab42a685`.
- `src/group_foundation/repository.py`: blob SHA `af4ec7413a4a4f634fe77f022322256adea49528`.
- `src/group_foundation/filesystem_evidence_store.py`: blob SHA `1e34f54d193bfeb4b1ae798b9a11e110864e9e82`.
- `tests/test_evidence_registry.py`: blob SHA `da35b054d82040085f348e961e9fa97f23d6948a`; existing tests include compensation/orphan discovery, integrity mismatch/missing-content, and read-only integrity checks.
- `tests/test_filesystem_evidence_store.py`: existing tests cover scoped listing, restart persistence, path/symlink protections and concurrent same-key publication. They do not establish production object-storage controls.
- `tests/test_audit_history.py`: existing tests cover filtered queries and SQLite reopen persistence; they do not establish snapshot-pinned completeness or gap detection.

This addendum does not claim the new characterization cases have been executed. It does not change the status, approvals, non-claims or authorization boundaries above.


## 10. Executed adjacent storage characterizations — 2026-12-06

The following tests were merged after the source-review branch baseline. They add evidence about bounded registration/storage behavior but do not close the facade authorization or history cases in Section 5.

- PR #967, tested head `d6c0c197a67690e6a8516cdb847d9801545f7755`, merged as `707dd528e6b84854badb54dc027d35356b004bee`; Enterprise Batch run [47676437047](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47676437047) succeeded. Tests characterize receipt-mismatch cleanup failure, bounded orphan discovery, and SQLite integrity metadata/audit rollback.
- PR #968, tested head `88e67a45450cd719a902b1baeb2f6e373a0e7846`, merged as `30bb6cb1728870c6eec85f4d61fced3c3067ab34`; Enterprise Batch run [47676598719](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47676598719) succeeded. Test characterizes registration audit-append failure, SQLite metadata/audit rollback and compensation through the in-memory content-store fixture.

These are reference/SQLite results only. They do not establish production object-store behavior, independent durability, exact-scope authorization, stable cross-store operation identity, typed acknowledgement, UNKNOWN resolution or complete history enumeration.
