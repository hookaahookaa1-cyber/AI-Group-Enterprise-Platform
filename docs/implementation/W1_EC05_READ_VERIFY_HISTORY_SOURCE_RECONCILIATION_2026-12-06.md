# W1 EC-05 — Metadata Read, Integrity Verification & Audit-History Source Reconciliation

**Date:** 2026-12-06  
**Source baseline:** `main` at `e8b2a57f7f5de3a3b839bf5a899970dc034e379a`  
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
| `tests/test_evidence_registry.py` | `da35b054d82040085f348e961e9fa97f23d6948a` | Evidence store/registry tests; not proof of facade exact-scope authorization |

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

For every executed test, record exact test name, fixture type, injected failure point, tested commit SHA, CI workflow/run ID, and evidence limitations. No test in this table is claimed as executed by this document.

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
