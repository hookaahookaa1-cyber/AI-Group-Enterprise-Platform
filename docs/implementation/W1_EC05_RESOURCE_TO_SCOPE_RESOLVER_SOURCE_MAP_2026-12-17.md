# W1 EC-05 — Resource-to-Scope Resolver Source Map

**Review date:** 17 December 2026  
**Baseline:** current main after PR #1686, merge `b1375e3f39bc8b1d3157a0ffbc9f7c64375e6035`  
**Status:** SOURCE MAPPING / D02 DESIGN INPUT — NOT AN APPROVED RESOLVER  
**Related:** PR #1685, PR #1686, DEC-TIA-DATA-001, DEC-GROUP-004, D05-W1-EC05-001, ARCHSEC-W1-EC05-001.

## 1. Finding

`EvidenceRegistryService._resource_exists` accepts nine resource types by checking whether a corresponding repository getter returns a record. It does not return a canonical `Scope`, validate parent ancestry, or bind the evidence target to the authorization scope.

The existing scoped authorizer accepts a canonical `Scope(group_id, company_id?, business_id?)` and independently validates Group → Company → Business consistency. A future evidence resolver must therefore be a separate trusted repository-backed step before authorization and before any content-store side effect. It must not trust caller-supplied ancestry or simply treat `resource_type:resource_id` as an authorization scope.

## 2. Source-backed mapping

| Evidence resource type | Source record fields / behavior | Potential canonical scope source | Current disposition |
|---|---|---|---|
| `group` | `Group(group_id, name)` | `Scope(group_id)` after authoritative Group lookup | Direct mapping is representable; resolver still must validate existence. |
| `company` | `Company(company_id, group_id, name, operating_status)` | `Scope(company.group_id, company.company_id)` | Direct mapping is representable from the Company source record. |
| `business` | `Business(business_id, group_id, company_id, name, operating_status)` | `Scope(business.group_id, business.company_id, business.business_id)` | Direct mapping is representable; validate exact parent Company and Group through scoped authorization. |
| `legal_entity` | `LegalEntity(legal_entity_id, company_id, registered_name, jurisdiction, registration_evidence_ref)` | Resolve `company_id` to Company, then derive its Group and Company scope | Representable only through trusted parent lookup. A missing Company or inconsistent ancestry must fail closed. |
| `department` | `Department(department_id, name)` | None in the inspected Department model | No Group/Company/Business ancestry is stored. Do not infer from display name, department code or arbitrary employee/role association. |
| `employee` | `Employee(employee_id, name, workforce_type)` | No unique resource-owned scope in the inspected Employee model; assignments are separate and may be multiple | No deterministic canonical scope. Do not select one assignment or use the evidence uploader's assignment as the target scope. |
| `approval_request` | `ApprovalRequest.scope_key`; scoped creation accepts a `Scope`, validates Group/Company/Business ancestry, and stores a most-specific key (`group:`, `company:`, `business:`) | Parse only the persisted source-of-record scope key, then look up its referenced Group/Company/Business record and reconstruct the full canonical ancestry | Conditionally representable. Revalidate current source record and full parent ancestry; repository-level/directly inserted malformed records must not be trusted. |
| `decision` | `DecisionRecord.scope_key`; `DecisionPolicyService._validate_scope` restricts kind to group/company/business and checks the referenced record exists | Resolve the referenced source record and reconstruct full parent ancestry | Conditionally representable. The current validator checks existence of the most-specific record but does not itself prove full Group/Company/Business parent consistency. Resolver must do so. |
| `policy` | `PolicyRecord.scope_key`; uses the same `DecisionPolicyService._validate_scope` source path | Resolve the referenced source record and reconstruct full parent ancestry | Conditionally representable with the same full ancestry revalidation requirement. |

### 2.1 Approval-request evidence

The trusted `create_scoped_approval_request` path accepts a structured `Scope`, verifies that Group exists, Company belongs to Group, and Business belongs to the supplied Group/Company, then stores a canonical most-specific scope key. This is useful source evidence, but the Evidence resolver must still read the authoritative ApprovalRequest and revalidate its scope reference and ancestry. It must not trust a scope key supplied by the evidence caller.

### 2.2 Decision and policy evidence

`DecisionRecord` and `PolicyRecord` store a string `scope_key`. The governance service restricts its syntax to `group:<id>`, `company:<id>` or `business:<id>` and checks that the referenced record exists. For company/business records, that helper does not itself compare all parent IDs to a Group ID because those parent IDs are not encoded in the string. A resolver must retrieve the referenced Company/Business record and derive the complete canonical Scope from source-of-record fields.

### 2.3 Department and employee evidence

The inspected models do not place Department or Employee records inside one Group/Company/Business ancestry. JobRole has a Department reference, and Assignment has a separate Scope; neither makes the Department or Employee itself a single-scope resource. An employee may have multiple assignments. A caller must not be allowed to select whichever assignment creates a favorable scope. These resource types need an explicit Owner-approved target-scope relationship or must be rejected for scope-authorized evidence operations until such a source exists.

## 3. What the current evidence service proves — and does not prove

Current source behavior:
- `_resource_exists` maps the nine type strings to repository getter names and returns whether the record exists.
- `_scope_key(resource_type, resource_id)` constructs a storage key from the supplied type and ID, e.g. `business:<id>`.
- Registration stores the EvidenceRecord's `resource_type` and `resource_id`, and uses the constructed storage scope key for content storage and the `evidence.register` event.
- The service does not return or persist a canonical Group/Company/Business Scope object.
- Metadata read and integrity verify retrieve the EvidenceRecord but currently use uploader-or-Owner eligibility, not the exact-scope authorizer.

Therefore a storage scope key such as `legal_entity:<id>` or `employee:<id>` is an object-store namespace, not proof of a governed authorization scope. It must not be passed to the scoped authorizer or treated as a substitute for canonical ancestry.

## 4. Proposed resolver contract questions — NOT APPROVED

Before runtime work, D02 must define:

1. A typed result containing resource type/ID, canonical Scope, source record identity/version (where available), and resolver outcome.
2. Exact getter/read snapshot semantics so the target record and its parent ancestry are resolved consistently; no mixed-snapshot parent substitution.
3. Full parent checks for Company, Business, LegalEntity, ApprovalRequest, DecisionRecord and PolicyRecord.
4. Fail-closed behavior for missing, malformed, unsupported, inconsistent or concurrently changed targets before content-store writes or content reads.
5. Explicit disposition for Department and Employee targets: either a separately approved authoritative scope relationship or rejection for scope-authorized operations. No inferred assignment selection.
6. Distinct ordinary Company Agent authorization (DEC-TIA-DATA-001) and dedicated Group Intelligence purpose-bound cross-company read authorization (DEC-GROUP-004).
7. Whether Group-level resources may be accessed by Business-scoped actors, and how scope coverage/least privilege applies to each resource type.
8. Resource-specific action matrix: register, metadata read, internal content retrieval, integrity verification, history retrieval and export/transfer remain separate.
9. Consistency and time-of-check/time-of-use handling between authorization, object-store effect and metadata transaction.
10. A same-source snapshot or version fence for evidence registration if the resource's parent ancestry can change during the operation.

No resolver, new relationship, resource-type removal, schema/API change or permission grant is selected here.

## 5. Required conformance matrix after contract approval

- Group, Company and Business derive exact canonical scopes from source-of-record fields.
- LegalEntity derives scope only through its current authoritative Company parent and fails closed on missing/mismatched parent.
- ApprovalRequest, DecisionRecord and PolicyRecord derive scope only through their persisted source scope key plus full parent-record revalidation.
- Department and Employee targets fail closed until a trusted authoritative scope relationship is approved and implemented.
- Cross-Company and cross-Business mismatch denies before content-store put/get, metadata disclosure, integrity operation or history enumeration.
- Caller-supplied resource ancestry is ignored or rejected; it cannot widen the resolved source scope.
- A concurrent parent change between resolver read and protected operation is detected or safely fenced; no stale-scope write is accepted.
- Same-business cross-uploader access succeeds when the actor has the approved task/capability/action authorization.
- The dedicated Group Intelligence principal succeeds only for its approved Group purpose and lawful source set; ordinary Company Agents remain isolated.
- Unknown resolver/authorization/operation outcome remains UNKNOWN; no blind retry or synthetic scope.

## 6. Current disposition

- Nine evidence target types accepted by the service: **SOURCE-CONFIRMED**.
- Canonical resolver exists in the evidence service: **NO**.
- Direct Group/Company/Business mapping: **REPRESENTABLE, NOT IMPLEMENTED**.
- LegalEntity parent-derived mapping: **REPRESENTABLE WITH TRUSTED LOOKUP, NOT IMPLEMENTED**.
- ApprovalRequest/Decision/Policy scope-key mapping: **CONDITIONALLY REPRESENTABLE; FULL ANCESTRY REVALIDATION REQUIRED**.
- Department/Employee mapping: **NOT REPRESENTABLE FROM CURRENT RESOURCE MODELS**.
- D02 resolver contract: **OPEN / NOT ACCEPTED**.
- Runtime changes or permission grants: **NOT AUTHORIZED**.

No runtime source, tests, permission catalogue, grants, identity, schema, API, provider, credentials, retention/deletion policy, deployment or production behavior is changed by this document.
