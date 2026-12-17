# W1 EC-05 — Exact-Scope Evidence Authorization: Current-Main Contract Gap

**Review date:** 2026-12-17  
**Current-main baseline:** `aa07174d66b9e33c240b7ca62bf8c77f1a74223e`  
**Status:** BOUNDED SOURCE REVALIDATION / CONTRACT GAP — NOT D02 ACCEPTANCE  
**Related:** D05-W1-EC05-001; ARCHSEC-W1-EC05-001/002; `W1_D02_EC05_SOURCE_CALLSITE_RECONCILIATION_DRAFT.md`; historical test probe PR #904.

## 1. Determination

The exact-scope evidence authorization gap remains real. The current trusted Foundation facade derives the employee from `TrustedRequestContext`, but registration does not call the existing scoped authorization primitive. Metadata-read and integrity-verify use the legacy uploader-or-enrolled-Owner rule rather than an established exact-scope authorization contract.

A safe fix cannot be reduced to inserting `check_scope_access_as` with caller-supplied resource identifiers. The evidence service currently accepts nine resource types, while the authorization primitive accepts a canonical `Scope(group_id, company_id, business_id?)`. The repository must resolve each supported target to a trusted, consistent organizational ancestry; some currently accepted resource records do not visibly carry enough ancestry in their source model. D02 must decide the supported mapping and fail-closed behavior before runtime changes.

This document records source facts and the contract questions. It does not select a permission identifier, grant access, define an Owner exception, or authorize code changes.

## 2. Current source facts

Current blob references:

| Source | Current-main blob |
|---|---|
| `src/group_foundation/application.py` | `416b91cec66eef0e86ff40717ffb2c17a7334220` |
| `src/group_foundation/evidence.py` | `7e6378694d65ee288cbf1e8949860f31e508e572` |
| `src/group_foundation/scoped_access.py` | inspected on baseline above |
| `src/group_foundation/models.py` | inspected on baseline above |

### 2.1 Registration

`FoundationApplication.register_evidence_as`:
1. Calls `_trusted_employee_id(context)`.
2. Requires the evidence adapter to be configured.
3. Calls `EvidenceRegistryService.register` with caller-provided `resource_type` and `resource_id`, plus the trusted uploader ID.

It does not call `check_scope_access_as`, `check_scope_access_for_protected_operation_as`, or `AccessController.require_scope`.

`EvidenceRegistryService.register` validates metadata, bytes, size, registered uploader, supported/existing target, and duplicate evidence ID. It writes the scoped content object first, checks the store receipt size/digest, then commits EvidenceRecord and `evidence.register` AuditEvent in a repository transaction. On metadata/audit failure it attempts compensating object deletion; failed compensation can leave an orphan requiring read-only discovery and operator review.

### 2.2 Metadata read and integrity verification

`get_evidence_as` and `verify_evidence_integrity_as` load the EvidenceRecord, then allow either the enrolled Owner principal or the employee recorded as uploader. They do not call exact-scope authorization. Integrity verification appends an access-decision event before the separate integrity operation; the result is separately recorded as `evidence.integrity_check`.

The current uploader/Owner rule is a source fact, not an approved long-term access policy.

### 2.3 Existing exact-scope primitive

`FoundationApplication.check_scope_access_as` derives the trusted employee and calls `AccessController.require_scope` with a `Scope`. The scoped authorizer verifies that the Group/Company/Business hierarchy exists and is internally consistent, then evaluates active permission catalogue definition, employee, assignment, role mapping, subject grant and identity state.

This primitive does not resolve an arbitrary evidence resource ID into its canonical Scope. It also represents a standalone authorization evaluation with a committed authorization audit append; it does not make an external content-store write and the Foundation metadata/audit transaction one atomic operation. The protected-operation variant requires a caller-owned Foundation UoW and same-connection staged audit capability; that still does not make a separate object store transaction atomic.

## 3. Resource-to-scope mapping is an unresolved contract input

`EvidenceRegistryService._resource_exists` currently accepts these resource types:

| Resource type | Source model evidence | Current scope conclusion |
|---|---|---|
| `group` | Group has `group_id` | Direct Group scope is representable; authorization policy still needs approval. |
| `company` | Company has `group_id` and `company_id` | Canonical Group+Company scope is representable from repository state. |
| `business` | Business has `group_id`, `company_id`, `business_id` | Canonical Group+Company+Business scope is representable from repository state. |
| `legal_entity` | LegalEntity has `company_id` | Could resolve through its parent Company only after an explicit trusted resolver contract and existence/consistency checks. |
| `department` | Department model has only `department_id` and name | No Group/Company/Business ancestry is present in this model. |
| `employee` | Employee model has only `employee_id`, name and workforce type | No organizational Scope is present in this model. |
| `approval_request` | Approval domain record | Exact parent scope mapping must be inspected and specified; not inferred from evidence caller fields. |
| `decision` | Governance decision record | Exact parent scope mapping must be inspected and specified; not inferred from evidence caller fields. |
| `policy` | Governance policy record | Exact parent scope mapping must be inspected and specified; not inferred from evidence caller fields. |

The table is not a decision to exclude resource types. D02 must either establish a source-of-record resolver for every supported type or specify that unsupported/ambiguous targets are rejected before any content-store side effect. A caller-supplied `group_id`, `company_id` or `business_id` must not be trusted as ancestry evidence.

## 4. Permission and event vocabulary must remain separate

D05-W1-EC05-001 includes `evidence.register`, `evidence.metadata_read`, `evidence.integrity_verify`, `evidence.integrity_check` and `audit_history.read` as bounded audit-event families.

An AuditEvent action name is not automatically a permission-catalogue identifier. The D02 EC-05 draft proposes separate permission identifiers for register, metadata read, integrity verify and history read, but that proposal is explicitly NOT APPROVED. No new permission name, catalogue entry, role mapping, scoped grant or Owner/uploader exception is created by this review.

D05-W1-EC05-002 separately approves only the bounded read-only `research.source.coverage.read` action on `research_source_coverage_collection`, using existing `research.read`. It does not authorize evidence registration, evidence-content access, export or download.

## 5. Assessment of historical probe PR #904

PR #904 adds one intentionally red test using a trusted, registered employee and a Business target with no evidence permission/grant. It asserts denial before `put_scoped`, metadata creation or `evidence.register` append.

Useful coverage: a narrow negative probe for the current missing registration authorization check.

Limitations:
- It covers only a Business target and does not test canonical ancestry mismatch (e.g. Business B with a grant only for Business A).
- It does not establish a valid active assignment/role mapping plus permission grant on the allowed path.
- It does not cover legal_entity/department/employee/approval_request/decision/policy targets.
- It does not cover metadata-read or integrity-verify authorization, uploader/Owner legacy behavior, stale/revoked assignment, denial-append failure, or resource-scope disclosure.
- It does not exercise the content/metadata split-commit, lost acknowledgement, compensation failure, restart or UNKNOWN resolution matrix.
- Its CI record shows Project Activity Ledger passed (run 47425711586); Final Enterprise Batch Acceptance was skipped (run 47425711486). The branch is 2,181 commits behind and diverged from current main, so that CI is not current-main evidence.

Keep #904 Draft/red and do not merge it. Its test can be reimplemented or rebased only after D02/Architecture-Security settle the resolver, permission and operation-boundary contract.

## 6. Required D02 decisions before implementation

1. **Supported target families:** enumerate the evidence resource types allowed for registration and define canonical repository-backed Scope resolution for each. Reject unknown, inconsistent or ancestry-free targets before content publication.
2. **Action-specific authorization:** separately decide registration, metadata read, integrity verify and history read. Do not infer a shared permission from an event name.
3. **Actor semantics:** define employee/principal/Owner/workload actor mapping and the status/assignment requirements. Uploader status must not silently grant indefinite metadata or verification access.
4. **Authorization denial evidence:** preserve the primary denial if the authorization audit append fails; define the independently governed UNKNOWN/denial-gap handling without creating a second unapproved event stream.
5. **Registration operation protocol:** stable operation/evidence identity, intent-before-effect, content-store receipt semantics, metadata/audit commit acknowledgement, same-identity status resolution, compensation/orphan handling, and no blind retry.
6. **Integrity operation protocol:** keep access authorization separate from verification result; define UNKNOWN when content read or metadata/audit commit acknowledgement is ambiguous.
7. **History read:** keep Owner-only current behavior as a characterization fact until policy is decided; define exact-scope/purpose authorization and snapshot/high-water/count/cursor/order/gap/terminal proof before claiming complete history.
8. **Cross-functional review:** D01 UNKNOWN/quarantine/no-blind-retry; D04 provenance/minimization/records lifecycle; Architecture/Security exact trust boundary and cross-scope negative tests; AD-040 independent assurance remains separate.

## 7. Minimum future conformance matrix

Only after the above contract is accepted, add exact-head tests for:
- no permission / inactive permission / missing assignment / stale identity => denial before content-store call;
- allowed Business A grant cannot register/read/verify Business B;
- mismatched caller resource IDs and canonical parent ancestry => fail closed;
- every supported resource type resolves to one exact canonical Scope, or is rejected before side effects;
- uploader and Owner do not bypass action-specific scope policy unless an explicit accepted rule says so;
- metadata-read and integrity-verify are independently authorized;
- denial audit append failure preserves the original denial and records the accepted UNKNOWN path;
- content put reject, commit-then-lost-ack, metadata append reject/lost-ack, compensation reject, process restart and orphan read-only discovery;
- integrity content missing/mismatch and post-verification audit/metadata ambiguity;
- history snapshot mutation, missing/duplicate rows, cursor mismatch and absent terminal proof => UNKNOWN / NOT_PROVABLE.

## 8. Current disposition

- Exact-scope evidence authorization: **OPEN**.
- D02 EC-05 contract acceptance: **OPEN / NOT ACCEPTED**.
- Architecture/Security EC-05-001/002: **REVIEWED-WITH-BLOCKERS**.
- D01/D04 conditions and AD-040 independent assurance: **OPEN**.
- PR #904: **DRAFT / DO NOT MERGE**.
- W1/#521: **OPEN / BLOCKING W2**.

No runtime source, test suite, permission catalogue, schema, API, provider, credential, retention/deletion policy, deployment or production behavior is changed or authorized by this document.
