# TIA EC-05 Evidence Source Map and Test Coverage Gap

**Prepared:** 2026-12-04  
**Inspected branch:** `main`  
**Inspected main SHA:** `3103f0bc5ab0798651fa83b820bcdda0143c04ec`  
**Status:** SOURCE-BASED REVIEW NOTE — not a D02 contract, authorization grant, or production approval

## 1. Scope

This note records the current Foundation evidence call paths and distinguishes existing behavior from the EC-05 control contract still requiring approval. It is limited to evidence registration, metadata read, integrity verification, and scoped authorization helpers. It does not define a new permission catalogue or grant access.

## 2. Current source call-path findings

### 2.1 Registration

Current call path:

1. `FoundationApplication.register_evidence_as(context, ...)` calls `_trusted_employee_id(context)`.
2. It verifies that an evidence adapter is configured.
3. It calls `EvidenceRegistryService.register(..., uploaded_by=employee_id)`.
4. `EvidenceRegistryService.register` validates required metadata, uploader employee registration, target resource existence, duplicate evidence ID, content size and type.
5. It computes digest and storage key, then calls `content_store.put_scoped(scope_key, storage_key, content)`.
6. It checks the returned size/digest receipt.
7. It then opens the repository Unit-of-Work, adds the EvidenceRecord and appends Foundation AuditEvent `evidence.register`.
8. On any BaseException during metadata/audit transaction it attempts scoped object deletion; if compensation fails it re-raises the primary registration error with compensation error as cause.

**Finding:** no call to `self.access.require_scope` or equivalent exact Group/Company/Business authorization appears in this registration facade/service path. Trusted identity, employee registration and target existence are not the same as permission for the exact target scope. Content is published before metadata/audit commit; compensation is a mitigation, not a distributed atomic transaction or typed durable acknowledgement.

### 2.2 Metadata read

Current call path:

1. `FoundationApplication.get_evidence_as` derives trusted employee ID.
2. It fetches the EvidenceRecord.
3. It allows the enrolled Owner or the original uploader.
4. It appends a facade Foundation audit event `evidence.metadata_read` with allowed/denied outcome.
5. It returns metadata only.

**Finding:** uploader-or-Owner is the current gate. It does not prove an active role assignment, permission-catalogue entry, role-permission mapping, explicit scoped grant, or exact canonical Group/Company/Business authorization. Audit append failure can interrupt the intended denial path because the audit write precedes the raised AccessDeniedError.

### 2.3 Integrity verification

Current call path:

1. `FoundationApplication.verify_evidence_integrity_as` derives trusted employee ID and fetches the EvidenceRecord.
2. It allows the enrolled Owner or uploader.
3. It appends facade event `evidence.integrity_verify` with outcome `allowed`.
4. It calls `EvidenceRegistryService.verify_integrity(evidence_id, actor_id=employee_id)`.
5. The service performs byte-integrity work and persists its separate result event/status.

**Finding:** the authorization event and integrity result are separate lifecycle events. The current facade writes `integrity_verify: allowed` before the operation result exists. That event is not proof of successful verification. Exact-scope authorization remains unproven.

### 2.4 Scoped authorization capability

The repository has a general `ScopedAccessMixin.require_scope(actor_id, permission, Scope)` implementation. It checks:

- requested Group/Company/Business ancestry exists and is consistent;
- permission definition exists and is Active;
- employee is registered;
- active role assignment covers the requested scope;
- role-permission mapping covers permission and scope;
- active subject permission grant covers permission and scope;
- workforce identity is Active when present;
- Owner approval exists for owner-reserved permissions.

The `FoundationApplication.check_scope_access_as` facade exposes this capability for a trusted context. However, the evidence register/read/verify methods above do not invoke it. The presence of a generic scoped authorization helper does not prove the evidence call paths use it.

## 3. Existing tests and what they establish

Existing evidence tests include:

- `test_evidence_objects_are_isolated_by_resource_scope`: storage key isolation by resource scope.
- `test_register_compensates_content_object_on_base_exception`: compensation after metadata/audit transaction interruption.
- `test_failed_compensation_preserves_primary_error_and_reports_scoped_orphan`: primary error preservation and diagnostic orphan behavior.
- `test_register_records_digest_and_starts_unverified`: digest and initial state.
- `test_integrity_verification_succeeds_for_unchanged_content`: normal integrity success.
- `test_integrity_mismatch_is_recorded_as_failed_not_verified`: mismatch state/result.

These establish selected storage, compensation and integrity reference behaviors. They do **not** establish exact-scope authorization in `FoundationApplication.register_evidence_as`, `get_evidence_as` or `verify_evidence_integrity_as`.

Existing trusted-identity integration tests establish authenticated context provenance and selected facade behavior. They do not close the missing evidence-specific scope checks.

## 4. Required EC-05 tests before runtime change acceptance

| ID | Required test | Expected control behavior |
|---|---|---|
| EC05-SCOPE-REG-01 | Authenticated registered employee with no `evidence.register` permission attempts Business registration | Deny before content-store put; no EvidenceRecord or success event |
| EC05-SCOPE-REG-02 | Grant/assignment covers Business A; registration targets Business B | Deny; no cross-Business content or metadata |
| EC05-SCOPE-REG-03 | Company A assignment; registration targets Business under Company B | Deny on canonical ancestry mismatch |
| EC05-SCOPE-REG-04 | Assignment revoked, suspended or stale before registration | Deny before content-store put |
| EC05-SCOPE-READ-01 | Uploader has no current exact-scope `evidence.metadata_read` permission | Deny; uploader status alone must not bypass approved contract |
| EC05-SCOPE-READ-02 | Owner or uploader attempts to read metadata outside approved scope | Enforce the explicitly accepted Owner/uploader policy; no implicit exception |
| EC05-SCOPE-VERIFY-01 | Actor has metadata-read but lacks `evidence.integrity_verify` | Deny before integrity operation; no verified/failed state mutation |
| EC05-SCOPE-VERIFY-02 | Permission is for Business A, evidence belongs to Business B | Deny; no integrity status disclosure/change |
| EC05-DENY-01 | Scope authorization denies and Foundation audit append fails | Preserve AccessDeniedError; append failure separately surfaced/alerted; never fail open |
| EC05-STORE-01 | Content put may have committed but acknowledgement is lost | UNKNOWN; resolve same operation identity; no blind retry |
| EC05-STORE-02 | Metadata/audit transaction fails and compensation fails | Preserve primary error; scoped orphan diagnostic; no automatic deletion |
| EC05-HIST-01 | History enumeration has missing/duplicate/out-of-order entries or no terminal proof | UNKNOWN / NOT_PROVABLE |

The exact permission names and any Owner/uploader exception must be confirmed in the reconciled D02 contract; the test IDs are design requirements, not permission grants.

## 5. Implementation sequencing

1. Architecture/Security and D02 must approve the exact resource-to-Scope resolver, actor identity mapping, action names, Owner/uploader semantics and denial-event behavior.
2. Add tests that prove denial occurs before content-store or integrity side effects.
3. Implement evidence facade authorization through the accepted scoped authorization contract, without duplicating or bypassing existing Foundation permission lifecycle.
4. Separate authorization evidence from operation result evidence.
5. Add fault injection for object-store put acknowledgement, metadata transaction, audit append and compensation.
6. Run exact-head focused tests and Enterprise Batch Acceptance on the same SHA.
7. Obtain required review and independent assurance. Internal source review is not AD-040.

## 6. Open conditions

- D02 EC-05 contract remains draft / not accepted.
- Architecture/Security exact-scope blocker remains open.
- D01 operational and D04 records conditions remain open.
- Formal AD-040 remains NOT ASSIGNED / NOT STARTED.
- Production readiness remains NOT PROVEN. The independent recovery-record store, administrative privilege separation, and Owner-approved retention/backup/restore policy with evidence remain mandatory open gates.
- No runtime, schema, permission grant, provider, retention, credential, deployment or production activation change is made by this note.
