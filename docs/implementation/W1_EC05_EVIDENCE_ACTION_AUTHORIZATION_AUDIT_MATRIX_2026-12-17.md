# W1 EC-05 — Evidence Action / Authorization / Audit Matrix

**Review date:** 17 December 2026  
**Main baseline:** `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`  
**Status:** SOURCE RECONCILIATION AND D02 PROPOSAL — NOT AN APPROVED PERMISSION CATALOGUE OR RUNTIME CONTRACT  
**Related:** D05-W1-EC05-001; D05-W1-EC05-002; #1685–#1688; `W1_EC05_RESOURCE_TO_SCOPE_RESOLVER_SOURCE_MAP_2026-12-17.md`; `W1_EC05_TASK_CAPABILITY_BINDING_AND_SCOPE_FENCE_2026-12-17.md`; W1/#521.

## 1. Why this matrix exists

EC-05 has several different things that are easy to conflate:

1. a business operation on evidence or its bytes;
2. an authorization decision allowing an actor to perform that operation;
3. an audit event recording an access attempt or operation result;
4. a records/history query over audit events.

D05 approves a bounded **policy event-class boundary**, not individual access permissions, role grants, download/export rights or runtime implementation. The D02 contract must keep those four layers separate.

This matrix is a source-grounded proposal to make that separation explicit. It creates no permission identifiers, role mappings, grants, exception paths, endpoints, storage adapter, schema or production authorization.

## 2. Current source-confirmed operation inventory

### 2.1 Registration

**Facade:** `FoundationApplication.register_evidence_as(context, ...)`  
**Service:** `EvidenceRegistryService.register(...)`  
**Audit event:** `evidence.register`, outcome `stored_unverified`.

Observed source path:
- Derive the employee from `TrustedRequestContext`.
- Call the evidence service; no evidence-specific `check_scope_access_as` / `require_scope` call occurs in the inspected facade.
- The service validates required fields, employee registration, target-record existence and duplicate evidence ID.
- It constructs the storage namespace from caller-provided `resource_type:resource_id`, writes content bytes first, then commits evidence metadata and the registration AuditEvent in the repository transaction.
- On metadata/audit failure it attempts content compensation; failed compensation can leave an orphan for read-only discovery and operator review.

**Not proven:** canonical Group/Company/Business target ancestry, exact-scope actor authorization, task/capability authorization, atomicity across object store and database, or a durable acknowledgement protocol spanning both stores.

### 2.2 Metadata read

**Facade:** `FoundationApplication.get_evidence_as(context, evidence_id)`  
**Audit event:** `evidence.metadata_read`, outcomes `allowed` / `denied`.

Observed source path:
- Derive trusted employee and retrieve the EvidenceRecord.
- Missing record emits a denied access event and re-raises not-found.
- Existing record is allowed when the principal is the enrolled Owner OR the trusted employee is the uploader; otherwise denied.
- Allowed/denied access event uses a `resource_type:resource_id` scope string, then the metadata record is returned.

**Not proven:** exact canonical scope authorization or permission catalogue check. The current uploader-or-Owner condition is legacy implementation behavior, not the target policy and not an approved exception. Metadata return does not return evidence bytes.

### 2.3 Integrity verification

**Facade:** `FoundationApplication.verify_evidence_integrity_as(context, evidence_id)`  
**Access event:** `evidence.integrity_verify`, outcomes `allowed` / `denied`.  
**Separate result event:** `evidence.integrity_check`, result such as verified/failed status.

Observed source path:
- Derive trusted employee, load record, and apply the same uploader-or-enrolled-Owner local rule.
- Append the access event before calling `EvidenceRegistryService.verify_integrity`.
- The service reads content bytes internally through `get_scoped`, compares byte length and SHA-256, updates EvidenceRecord verification state and appends the separate integrity-result event in a repository transaction.

The access decision and byte-integrity result are distinct. An `allowed` access event does not mean verification succeeded. Failure after the access event or ambiguous persistence must not be reported as if no operation occurred.

**Not proven:** an independent permission for verification, exact-scope authorization, task/capability binding, or a general-purpose content retrieval response.

### 2.4 Audit-history read

**Facade:** `FoundationApplication.audit_history_as_owner(context, filters...)`  
**Audit event:** `audit_history.read`, outcomes `allowed` / `denied`.

Observed source path:
- Derive trusted employee and check enrolled Owner identity.
- Append the access event with fixed `governance:audit` scope.
- Deny non-Owner; for Owner return the filtered history query.

**Not proven:** snapshot pinning, high-water mark, expected count, bounded cursor, gap/duplicate detection, terminal completeness receipt, or independent anchor durability. A successful read-access event is not proof that the returned history is complete.

### 2.5 Internal content and diagnostic helpers

The content-store `get_scoped` method is used by the integrity verifier. It is not a general-purpose user download API in the inspected facade. `list_scoped`, `list_content_objects` and `list_orphaned_content_objects` are scoped adapter/diagnostic helpers; orphan discovery is explicitly read-only and does not delete objects. Their existence does not create user-facing evidence listing, content retrieval, download or export authority.

The inspected evidence adapter declares a `signed_download_urls` capability field, but the current source does not establish a signed-download producer or endpoint. A declared capability field is not an implemented access path.

No general evidence-content read/download/export API was identified in the inspected application facade. No external transfer action is in scope.

## 3. Four-layer matrix

| Operation | Current reachable application boundary | Existing audit event | Existing exact-scope evidence authorization | D02 target treatment (proposal only) |
|---|---|---|---|---|
| Register evidence | `register_evidence_as` | `evidence.register` | Not present in inspected facade | Separate register action; resolve canonical target and authorize before content-store put |
| Read metadata | `get_evidence_as` | `evidence.metadata_read` | Not present; uploader/Owner local rule | Separate metadata-read action; authorize before metadata disclosure |
| Verify integrity | `verify_evidence_integrity_as` | `evidence.integrity_verify` + `evidence.integrity_check` | Not present; uploader/Owner local rule | Separate verify action; authorize before content-store get; keep access and result events separate |
| Internal content get for integrity | Internal call inside `verify_integrity` | Result event is separate; no independent content-read event proven | No separate check identified | Treat as a protected effect of the verify action; do not silently expose as a general content-read capability |
| General content retrieval / preview | No general-purpose facade identified | No producer identified | None identified | Out of current source scope; requires separately designed API, permission and audit contract |
| Evidence history / audit history | `audit_history_as_owner` | `audit_history.read` | Enrolled Owner predicate only | Separate governance/history action; completeness is a separate proof requirement |
| Orphan discovery | Internal diagnostic helper | No user access event identified | No user-facing access boundary identified | Operational diagnostic only; read-only, scoped, operator-controlled; no automatic deletion |
| Download / export / external transfer | No producer/API identified | No producer identified | None identified | NOT APPROVED; do not create implied permission or event by inference |

**Interpretation:** an audit event name is not a permission ID. A method or storage port is not an authorized user action. The fact that verification reads bytes internally does not authorize general content retrieval. A future action may require more than one control predicate, but a D05 event family does not itself define those predicates.

## 4. Proposed D02 authorization envelope

Before any protected evidence effect, the application boundary should assemble one validated operation envelope that binds:

- revalidated trusted principal and employee;
- validated immutable task execution envelope and catalog package/version;
- authoritative capability-set source/version and task assignment to this actor;
- one explicit action from the matrix above;
- evidence ID and authoritative target resource type/ID;
- resolver-produced canonical Group/Company/Business Scope and its source ancestry/version fence;
- resource classification and any justified sensitivity restriction;
- for the Group Intelligence path only, dedicated stable principal plus approved Group purpose/task/source-set reference.

The envelope must be derived from trusted repositories and validated task context, not caller-supplied capability labels, task IDs, purpose text, resource ancestry or uploader identity.

For ordinary Company/Business Agents, require both (a) Foundation exact-scope authorization for the explicit action and (b) DEC-TIA-DATA-001 task/capability eligibility. Neither predicate substitutes for the other. Group Intelligence remains a separate DEC-GROUP-004 path; this does not instantiate its principal or grant access.

No permission string is proposed in this document. D02/D05/Architecture-Security must first decide whether action-specific permission identifiers are required and reconcile them against the active catalogue and grants before any implementation.

## 5. Proposed ordering and fail-closed behavior

1. Revalidate the trusted request and resolve the actor/employee.
2. Resolve the evidence record and its canonical target ancestry from authoritative source records; reject unsupported or ambiguous resource types.
3. Resolve the immutable task package, task assignment and capability evidence; reject missing, stale, mismatched or caller-spoofed context.
4. Evaluate exact Foundation action/scope authorization and the independent task/capability predicate.
5. Establish the selected ancestry/version fence and operation transaction boundary.
6. Only then perform the relevant protected effect: content put for registration, metadata disclosure for read, content get for integrity verification, or history enumeration for history access.
7. Record access decision and operation result as separate event semantics where applicable; preserve typed UNKNOWN when commit/acknowledgement cannot be established.

This ordering is a design target, not a claim that current code follows it. For cross-store registration and verification, D02/Architecture-Security must define serialization, compensation and lost-ack behavior. A best-effort second read without a version/locking guarantee is not a TOCTOU fence. No blind retry, silent scope substitution or automatic orphan deletion.

## 6. Conformance scenarios required after contract acceptance

| ID | Positive / negative case | Required assertion |
|---|---|---|
| EC05-AUTH-01 | Same-scope, different uploader; task and capability valid | Authorized Agent can access only the approved action; uploader identity is provenance, not an access requirement |
| EC05-AUTH-02 | Same actor, wrong Company/Business scope | Denied before metadata disclosure or content-store put/get |
| EC05-AUTH-03 | Missing, expired or reassigned task | Denied before evidence effect |
| EC05-AUTH-04 | Caller forges capability, task or ancestry | Trusted repository values prevail; forged fields do not widen access |
| EC05-AUTH-05 | Scope parent changes after resolution | Version/snapshot fence rejects or safely classifies UNKNOWN; stale-scope operation cannot succeed |
| EC05-AUTH-06 | Metadata read allowed, content retrieval not separately authorized | Metadata may be returned only under metadata action; no bytes are exposed |
| EC05-AUTH-07 | Integrity verification succeeds/fails | Access event remains distinct from integrity result |
| EC05-AUTH-08 | Group Intelligence cross-company read | Only dedicated principal and approved Group purpose/source set pass; ordinary Company Agent remains isolated |
| EC05-AUTH-09 | Audit history partially enumerated | Access event does not imply complete history; incomplete result remains UNKNOWN / NOT_PROVABLE |
| EC05-AUTH-10 | Content write/read or audit append has ambiguous acknowledgement | No blind retry; preserve UNKNOWN and operator review path |

Tests must include positive and negative paths, and assert that denial occurs before protected side effects. They must not encode uploader-only access or blanket Owner bypass as the desired policy.

## 7. D05/D02 boundaries and unresolved decisions

- D05-W1-EC05-001 approves the EC-05 event-class boundary and its five bounded Foundation event families with conditions. It does not approve individual evidence access or permissions.
- D05-W1-EC05-002 approves only the exact read-only D03 action `research.source.coverage.read` under existing `research.read`, with its own scope/source/fingerprint/outcome limits. It does not generalize to evidence metadata/content/history or export.
- `evidence.register`, `evidence.metadata_read`, `evidence.integrity_verify`, `evidence.integrity_check` and `audit_history.read` remain event names, not permission IDs.
- `research.read` must not be reused for general evidence access merely because it is a read permission; the supplemental decision is narrowly bound to the D03 coverage collection.
- Owner/uploader access exceptions, action permission IDs, exact role mappings, task-capability grant source, Group Intelligence runtime identity, Department/Employee target relationships, ancestry concurrency strategy, content/export API and audit-history completeness all remain unresolved or explicitly unapproved.
- D04 retention/legal hold/deletion/history/export lifecycle remains separate and open.
- W1/#521 remains OPEN and BLOCKING W2. No W1 exit criterion is closed here.

## 8. Inspected current-main sources

- `src/group_foundation/application.py` — `register_evidence_as`, `get_evidence_as`, `verify_evidence_integrity_as`, `audit_history_as_owner`.
- `src/group_foundation/evidence.py` — `EvidenceContentStore`, `EvidenceRegistryService.register`, `verify_integrity`, content-store ports and diagnostics.
- `src/group_foundation/scoped_access.py` — exact-scope Foundation authorization primitive.
- `docs/implementation/W1_D05_EC05_EVIDENCE_RECORDS_AUDIT_HISTORY_DECISION.md` — D05-W1-EC05-001 and supplemental D05-W1-EC05-002.
- `docs/implementation/W1_EC05_READ_VERIFY_HISTORY_SOURCE_RECONCILIATION_2026-12-06.md` — prior bounded source reconciliation; this document adds an explicit four-layer action matrix rather than replacing it.
- `docs/implementation/W1_EC05_RESOURCE_TO_SCOPE_RESOLVER_SOURCE_MAP_2026-12-17.md` — nine resource-type scope map.
- `docs/implementation/W1_EC05_OWNER_POLICY_AUTHORITY_CROSSWALK_2026-12-17.md` — DEC-TIA-DATA-001 and DEC-GROUP-004 policy direction.

No runtime source, tests, permission catalogue, role mapping, grant, identity, schema, API, provider, credentials, retention/deletion policy, deployment or production behavior is changed or authorized by this document.


## 9. Current-main source and policy delta — 2026-12-19

The current `FoundationApplication.register_evidence_as` source still resolves the trusted employee and calls `EvidenceRegistryService.register`; it does not invoke `require_scope` or evaluate task/capability/resource-purpose context. The source therefore still does not implement the proposed EC-05 registration authorization envelope.

The adjacent PR #1719/#1720/#1723/#1726 changes improve PostgreSQL workload identity/replay transaction handling and characterize bounded denial/UNKNOWN paths, but they do not alter the evidence registration/read/integrity/history authorization actions or grant new permission IDs. The current source remains subject to the distinctions in this matrix:
- D05 event-class approval is not an individual permission grant.
- `research.read` remains limited to the exact D03 source-coverage action; it is not a general evidence read permission.
- Uploader/Owner legacy checks are not accepted as the target task/capability authorization policy.
- No general evidence content download/export or complete-history API is approved.

D02 technical contract and Architecture/Security EC05-001/002 remain OPEN/HIGH. No runtime implementation, permission catalogue activation, role mapping, grant, identity widening or production change is authorized. #521 remains OPEN/BLOCKING W2; #904 remains Draft/red.
