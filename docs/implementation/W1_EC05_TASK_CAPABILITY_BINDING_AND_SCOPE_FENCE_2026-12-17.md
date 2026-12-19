# W1 EC-05 — Task/Capability Binding and Resource-Scope Fence Source Reconciliation

**Review date:** 17 December 2026  
**Current-main baseline:** `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`  
**Status:** SOURCE RECONCILIATION / D02 CONTRACT PROPOSAL — NOT ACCEPTED  
**Related:** DEC-TIA-DATA-001; DEC-GROUP-004; PRs #1685–#1687; `W1_EC05_OWNER_POLICY_AUTHORITY_CROSSWALK_2026-12-17.md`; `W1_EC05_RESOURCE_TO_SCOPE_RESOLVER_SOURCE_MAP_2026-12-17.md`; W1/#521.

## 1. Purpose and boundary

The preceding EC-05 notes establish the policy direction and map evidence resource types to possible canonical scopes. This addendum closes a narrower source-inspection gap: whether the current authenticated principal, Foundation authorization snapshot, task/capability workflow and resource hierarchy can be composed into the authorization required by DEC-TIA-DATA-001.

This is a source reconciliation and proposed D02 contract only. It creates no permission ID, grant, principal, task relationship, resolver, schema, API, runtime behavior or production approval. It does not replace the resource map or Owner policy crosswalk.

## 2. Source-confirmed identity and authorization facts

### 2.1 Trusted request identity

At the inspected main baseline:

- `TrustedPrincipal` contains `principal_id`, `employee_id`, `issuer` and `subject`.
- `TrustedRequestContext` contains that principal plus authentication time/method, expiry, session ID and CSRF token.
- Neither type carries a task ID, task purpose, capability set, evidence action, canonical resource scope or Group Intelligence purpose.
- `FoundationApplication.register_evidence_as` accepts the trusted request context and evidence fields, resolves the employee through `_trusted_employee_id`, and delegates to `EvidenceRegistryService.register`. Its signature has no task/envelope/capability input and the inspected body does not call `check_scope_access_as` or `require_scope`.

Therefore trusted authentication establishes who the request represents; it does not by itself establish why that principal may perform a particular evidence action on this target.

### 2.2 Existing Foundation scoped authorization

The current `ScopeAuthorizationSnapshot` is immutable and contains:

- whether the requested Group/Company/Business scope exists;
- permission definition and employee-existence facts;
- assignments, roles and department IDs;
- role-permission mappings and scoped/legacy grants;
- principal identity and exact-scope Owner approval facts.

The current `Assignment` model contains assignment ID, employee ID, role ID, `Scope` and status. `RolePermissionGrant` contains role ID, permission, `Scope`, approver and active state. The `ScopedAccessMixin.require_scope` decision evaluates active assignment coverage, role-permission mapping, grants and scope ancestry from that snapshot.

The snapshot and those records do **not** contain a task ID, task type/version, capability-set reference, purpose/opportunity reference or evidence-resource identity. The scoped authorization method receives only actor ID, permission ID and `Scope`. It can prove the current Foundation role/permission/scope conditions; it does not independently prove the task/capability predicate required by DEC-TIA-DATA-001.

### 2.3 Existing task-package boundary is separate

The inspected `TaskCreationApplicationService.create_task`:

1. revalidates `TrustedRequestContext`;
2. binds requester principal and creator employee to the authenticated principal;
3. binds TaskRecord ID/scope/due date to the TaskExecutionEnvelope;
4. validates the envelope through `TaskEnvelopeCatalogBinder`;
5. calls the injected scoped authorizer with employee, configured task-creation permission and envelope scope;
6. persists task, immutable execution envelope and task-created audit in a shared transaction.

The inspected `TaskExecutionEnvelope` carries versioned task type, scope, requester, required competencies, required capabilities, required permission references and versioned allowed-tool references. `TaskEnvelopeCatalogBinder` checks those values against one approved task/service/prompt/evaluation package and verifies that selected tools' capabilities and permission references are within the package. Its module contract explicitly describes this as metadata consistency checking, not authorization or execution. The task-creation service uses the binder and separately calls Foundation for the task-creation permission; that does not establish that the task's required capabilities have been independently granted to the assignee for a later evidence action.

This is useful precedent for trusted task-package binding, but it is a task-creation boundary. The inspected evidence registration/read/verify facade does not consume that envelope or prove that the evidence operation is occurring under the same validated task execution context. No source evidence inspected here proves an end-to-end task-to-evidence authorization binding.

## 3. Source-confirmed resource hierarchy and scope-fence limitation

- Foundation `Scope` is an immutable value with Group ID and optional Company and Business IDs.
- Group, Company and Business domain records are frozen dataclasses, but their PostgreSQL tables do not expose a source-record version field in the inspected schema.
- The PostgreSQL scoped-authorization schema defines parent foreign keys and composite ancestry constraints for Company/Business, but those constraints establish referential consistency, not an immutable parent relationship or a historical scope version.
- The inspected schema verification explicitly checks that these authorization tables have no non-internal triggers. No database-level immutable-parent fence was established by this inspection.
- The evidence service persists the target resource type/ID and uses a storage namespace `<resource_type>:<resource_id>`; this is not a canonical scope snapshot or version token.

Consequently, a frozen Python dataclass is not evidence that the persisted parent relationship cannot later change. A resolver that reads ancestry once and then performs an object-store operation may authorize against stale ancestry if the source relationship changes before the protected effect. The existing authorization snapshot is coherent for authorization facts, but it does not include the target resource's own ancestry/version in that same snapshot.

## 4. Proposed D02 contract — not approved

The following is the recommended design boundary for review, not an accepted runtime contract.

### 4.1 Typed operation context

Before any evidence effect, the application boundary should assemble and validate a purpose-bound operation context from existing trusted records. At minimum it must bind:

- the revalidated `TrustedRequestContext` and internal principal/employee identity;
- the immutable task execution envelope or an authoritative task reference resolved to it;
- the task type and version accepted by the catalog binder;
- the validated capability set and its authoritative source/version;
- the requested evidence action (not merely a generic evidence permission);
- the canonical resource type/ID and resolver-produced Group/Company/Business scope;
- for Group Intelligence only, the dedicated principal and approved Group purpose/task/opportunity reference.

Do not trust capability names, task IDs, purpose references, or ancestry copied from an untrusted request. Do not treat role labels or a task-package capability label as a Foundation permission grant.

### 4.2 Two independent authorization predicates

An ordinary Company/Business Agent operation should require both:

1. Foundation authorization for the exact evidence action and canonical resource scope (active identity, active assignment, permission catalogue, role-permission mapping and applicable grant/approval facts); and
2. the DEC-TIA-DATA-001 task/capability predicate for the validated task, capability, record classification and justified sensitivity restrictions.

The first predicate must not be treated as proof of the second. The second must not widen the first or authorize another Company. Uploader identity remains provenance and must not be used as a substitute for either predicate.

The Group Intelligence path is a distinct case under DEC-GROUP-004. It must use its dedicated stable principal, Group purpose/task binding and approved source set; it must not be implemented by broadening ordinary Company Agent grants. The runtime identity and access path remain unimplemented/not granted.

### 4.3 Resource-scope snapshot/fence

The resolver and authorization path should return a typed, immutable decision input that binds the target record and its complete parent ancestry to the exact scope used for authorization. D02/Architecture/Security must choose and prove one concurrency strategy before implementation:

- a single authoritative database snapshot/transaction that reads target ancestry and authorization facts coherently, with a safe object-store protocol; or
- an explicit source-version/fingerprint fence that is revalidated immediately before and after the external content-store effect, with a defined compensation/UNKNOWN outcome if it changes.

A best-effort second read without a defined serialization/version guarantee is not a fence. If the implementation cannot prove the target still belongs to the authorized scope at the effect boundary, it must fail closed before disclosure/write or preserve UNKNOWN where an effect may already have occurred. No blind retry or automatic orphan deletion is permitted.

This review does not select schema changes, parent immutability policy, locking strategy, version token, or transaction topology.

### 4.4 Action separation

The operation context must identify one action at a time. Registration, metadata read, internal content retrieval for analysis, integrity verification, audit-history read and export/transfer are distinct authorization decisions. A metadata permission must not imply content retrieval; content retrieval must not imply verification, history read, export or external transfer. Existing D05 event names remain audit vocabulary and are not automatically permission IDs.

## 5. Required tests after D02 acceptance

1. Same-scope cross-uploader: an otherwise authorized Agent can reuse another Agent's evidence only when the exact task/capability/action and resource-scope predicates pass.
2. Cross-scope: a Company/Business Agent is denied for another Company's/Business's evidence before metadata disclosure or content-store get/put/verify effects.
3. Task mismatch: missing, expired, reassigned, wrong-task-type/version or capability-mismatched task context is denied before evidence effects.
4. Capability spoofing: caller-supplied capability labels or task/purpose references cannot create authorization.
5. Stale ancestry: parent/scope change between resolution and effect is detected or fenced; no stale-scope operation succeeds.
6. Resource-type handling: unsupported or ambiguous Department/Employee ancestry remains fail-closed until an Owner-approved authoritative relationship exists.
7. Group Intelligence: only the dedicated principal and approved Group purpose/source set may cross Company boundaries; ordinary Company Agents remain isolated.
8. Action separation: metadata, content, integrity, history and export/transfer each have independent positive and negative cases.
9. Failure semantics: denial remains DENIED if denial audit append fails; ambiguous content/metadata/audit effects remain UNKNOWN; no blind retry.
10. No implicit Owner or uploader bypass. Any separately approved exceptional path must have its own explicit action/scope tests.

## 6. Open decisions and disposition

| Item | Current evidence | Disposition |
|---|---|---|
| Trusted principal identity | Authenticated principal maps to principal/employee; no task or capability in context | SOURCE-CONFIRMED; insufficient alone |
| Foundation exact-scope authorization | Snapshot covers role/assignment/permission/grants and Group/Company/Business scope | IMPLEMENTED FOUNDATION PRIMITIVE; evidence facade does not invoke it |
| Task/capability binding | Task creation validates envelope/package; evidence facade does not consume task context | INTEGRATION GAP / D02 OPEN |
| Group Intelligence runtime principal | Owner policy exists; runtime identity/path not established | NOT IMPLEMENTED / NOT GRANTED |
| Canonical resource resolver | Source mapping described in #1687; resolver absent from evidence service | OPEN / NOT IMPLEMENTED |
| Parent ancestry version/fence | No version token or immutable-parent guarantee established in inspected schema | OPEN / D02 + Architecture/Security |
| Action-specific permission catalogue | Event names exist; permission IDs/catalogue grants not established | OPEN / NOT APPROVED |
| Runtime/production authorization | No implementation or acceptance established by this note | NOT AUTHORIZED |

W1/#521 remains OPEN and BLOCKING W2. This document does not close any W1 exit criterion.

## 7. Inspected source paths

- `src/group_foundation/trusted_identity.py` — `TrustedPrincipal`, `TrustedRequestContext`.
- `src/group_foundation/application.py` — `register_evidence_as` and trusted employee resolution.
- `src/group_foundation/authorization_read_port.py` — `ScopeAuthorizationSnapshot`.
- `src/group_foundation/scoped_access.py` — `require_scope` evaluation.
- `src/group_foundation/models.py` — `Scope`, `Assignment`, `RolePermissionGrant`, Group/Company/Business records.
- `src/group_foundation/postgres_authorization_read_store.py` — authorization table relationships and schema verification.
- `src/group_operating_systems/tasks/application.py` — task creation, envelope binding and scoped task-creation authorization.
- `src/group_foundation/evidence.py` — evidence target storage namespace and registration effect ordering.

No runtime source, tests, permission catalogue, role mapping, grant, identity, schema, API, provider, credential, retention/deletion policy, deployment or production behavior is changed or authorized by this document.


## 8. Current-main delta — 2026-12-19

Later Foundation workload-authentication work is relevant context but does not implement the EC-05 evidence authorization contract:

- PR #1719 merged as `71a39e555bb3cc55113163a187eaf6976ca6d067`: PostgreSQL identity-binding standalone reads now own/close their read transaction while preserving caller-owned UoW participation. Exact-head PostgreSQL conformance: 538 passed.
- PR #1720 merged as `3f8267bf30dc92b7c2a57e4949468cd6d22b6060`: workload replay schema initialization moved to the shared checksummed migration runner. Exact-head PostgreSQL conformance: 542 passed.
- PR #1723 merged as `aa641fc7fed446a3f6c39ca001d9af4f2994a4f5`: bounded PostgreSQL workload-auth denial/rollback tests; 547 passed.
- PR #1726 merged as `c0aef8a1e1fa64aa0d31c11c5a47e554573e05cb`: commit-ack-loss characterization shows session+success-audit may commit while caller receives an error before session/context return; replay remains consumed and blind retry is denied. This is UNKNOWN characterization, not recovery.

These changes do not add task/capability/resource-purpose context to `register_evidence_as`, a canonical evidence resource-to-scope resolver, or an accepted dual-predicate authorization contract. D02 and Architecture/Security acceptance remain open. #904 remains intentionally Draft/red. W1/#521 remains OPEN/BLOCKING W2.
