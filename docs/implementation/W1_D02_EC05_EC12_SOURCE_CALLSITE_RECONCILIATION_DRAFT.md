# D02 EC-05 / EC-12 Source and Call-Site Reconciliation — Draft

**Review baseline:** `363390ab2d73cae88167555599d255ee6eb82118`  
**Branch status:** documentation-only draft  
**Contract status:** PROPOSED / NOT ACCEPTED  
**Runtime status:** existing behavior inspected; no runtime changes in this document  
**Authority:** Owner authorization recorded in `docs/governance/OWNER_AUTHORIZATION_EC05_EC12_REVIEW_DELEGATION.md`

## 1. Purpose and boundary

This document converts the current source observations for EC-05 and EC-12 into a bounded D02 source/call-site map and a proposed conformance plan. It does not approve a provider, persistence topology, schema, permission grant, retention rule, key custody, or production operation.

The source baseline is the current `main` commit above. Line references below refer to that baseline and must be revalidated if the source changes.

## 2. EC-05 — Evidence, Records and Audit-History Access

### 2.1 Current source observations

| Source | Current behavior observed | Gap / required challenge |
|---|---|---|
| `src/group_foundation/application.py:550-565` | `register_evidence_as` derives a trusted employee ID from the request context and delegates to `EvidenceRegistryService.register`. | No explicit `require_scope` / exact target authorization appears between trusted actor resolution and registration. A valid employee identity is not proof of permission for the exact target resource. |
| `src/group_foundation/evidence.py:182-239` | Registration validates uploader registration and target existence, writes the object through `content_store.put_scoped`, then opens a repository transaction for metadata plus Foundation audit. On transaction failure it attempts compensating object deletion. | Content object and metadata/audit have separate commit boundaries. Compensation is not a durable intent/typed acknowledgement protocol. Compensation failure can leave an orphan requiring read-only discovery and operator handling. |
| `src/group_foundation/application.py:568-624` | Metadata read fetches the record and permits uploader or enrolled Owner; allowed/denied access is audited. | This is not an explicit exact Group/Company/Business permission check. Not-found audit uses a generic `evidence:unknown` scope; no history completeness claim follows from this access event. |
| `src/group_foundation/application.py:626-650` | Integrity verification checks uploader-or-Owner, appends an `allowed` access audit, then calls `verify_integrity`. | The operation may mutate integrity status and append its own audit after the access audit. Failure between these steps can leave misleading pre-outcome access evidence. Separate authorization, intent, execution outcome and audit acknowledgement. |
| `src/group_foundation/repository.py` audit enumeration path | Existing audit-history listing is filtered and timestamp-sorted. | No pinned snapshot/high-water/count/cursor/terminal proof is established by that listing; it cannot prove complete history or absence. |
| `src/group_foundation/scoped_access.py:120-152` | `require_scope` denial branches call `_audit_scope_denial` before raising the authorization/not-found error. | If the audit append raises, it may replace the intended denial. Denial-preserving error behavior and a separately governed exception path are required. |

### 2.2 Proposed permission model — not yet accepted

Use distinct, Owner-governed permission identifiers for the following actions; do not assume they already exist or grant them implicitly:

- `evidence.register` — create evidence metadata and publish content for one exact target scope.
- `evidence.metadata.read` — inspect metadata for one exact target scope.
- `evidence.integrity.verify` — execute integrity verification for one exact target scope.
- `evidence.history.read` — enumerate audit/evidence history under an explicit snapshot and filter scope.

Every operation must:
1. derive actor identity only from the trusted authenticated context;
2. resolve the target resource to its canonical Group/Company/Business ancestry;
3. reject inconsistent or ambiguous ancestry;
4. authorize the exact target scope and exact action using the existing Foundation permission/assignment/grant model;
5. keep the Owner override explicit and policy-governed, not inferred from uploader status;
6. preserve company/business isolation in negative tests.

A narrower scope may not authorize a broader target. A parent-scope grant may cover a child only where the accepted Foundation scope-coverage rule explicitly permits it. A caller-supplied `resource_type`, `resource_id`, filename, or task payload is not itself authorization evidence.

### 2.3 Proposed evidence registration lifecycle

The current content-first write plus compensating delete must not be described as atomic across stores. Before runtime design acceptance, compare and specify a provider-neutral protocol with these logical states:

- `PREPARED`: stable operation/evidence identity, exact scope, actor, content digest and bounded metadata recorded as durable intent.
- `CONTENT_PUBLISHED`: content store has acknowledged the scoped object under the same operation identity.
- `METADATA_COMMITTED`: metadata and the corresponding Foundation event are committed with a typed acknowledgement.
- `REJECTED`: the system can prove that the relevant stage did not commit.
- `UNKNOWN`: an effect or acknowledgement may have occurred but cannot be proven.

Required behavior:
- Do not claim registration success until required content and metadata/audit acknowledgements are established.
- If content publication may have succeeded but its acknowledgement is lost, resolve by the same operation identity; do not publish a duplicate under a new identity.
- If metadata/audit commit is ambiguous, preserve UNKNOWN and reconcile against the same evidence/operation identity.
- If compensation fails, preserve the original failure and register a bounded operational exception; do not silently discard the orphan.
- Orphan discovery is diagnostic only; no automatic deletion or retention decision is implied.
- Never place evidence bytes or unnecessary document content in audit metadata.

### 2.4 Proposed read and integrity lifecycle

- Metadata read, content read, integrity verification, and history enumeration are separate actions with separate authorization.
- An authorization event must not be recorded as a successful operation result.
- For integrity verification, record a stable intent before a mutating verification if the accepted implementation requires it; record the terminal normalized result separately.
- If the operation may have executed but its terminal evidence is REJECTED/UNKNOWN, return an explicit UNKNOWN state and do not claim verification success or failure.
- A history read must use a pinned snapshot and bounded pages. Missing inventory, snapshot binding, sequence, expected count, cursor advancement, or terminal proof means UNKNOWN / NOT_PROVABLE.
- A successful filtered query does not prove that omitted records do not exist.

## 3. EC-12 — Secret Access and Credential Material Lifecycle Audit

### 3.1 Current source observations

| Source | Current behavior observed | Gap / required challenge |
|---|---|---|
| `src/group_foundation/secrets.py:243-260` | `SecretAccessService._authorize` records a denial directly to the Secret audit sink before raising `AccessDeniedError`. | If `audit.record` fails, the sink exception can replace the intended denial. |
| `src/group_foundation/secrets.py:262-277` | `put_version` and `activate_version` call the provider/store before recording terminal audit. | No durable intent, typed append acknowledgement, stable operation identity, or status-resolution contract is established here. |
| `src/group_foundation/secrets.py:279-325` | Read/list/retire paths use the same service/audit boundary; operation and audit outcome are not represented by a typed two-result contract. | A read or mutation may occur before terminal audit failure. Provider exceptions do not necessarily prove absence of effect. |
| `src/group_foundation/scoped_access.py:120-152` | Foundation pre-service denials append Foundation AuditEvent before raising. | Denial can be replaced by append failure; these events remain Foundation events, not SecretAccessAuditEvent. |
| TIA gateway / ToolBroker | Local TIA capability, role, alias and Business-scope rejections can occur before SecretAccessService. | Must retain TIA source provenance and must not fabricate SecretAccessAuditEvent for pre-service rejection. |

### 3.2 Required source boundaries

Maintain separate event families:
1. Foundation `AuditEvent` for identity, assignment, permission and scope denials before SecretAccessService.
2. TIA application/tool invocation audit for TIA-local gateway rejection before SecretAccessService.
3. `SecretAccessAuditEvent` only for requests that reach the SecretAccessService boundary.
4. Separate operational exception/incident evidence for audit-sink failure; it is not a fabricated success or a replacement Secret event.

Correlation may link source records only when trusted identifiers exist. It does not merge event families or prove complete coverage.

### 3.3 Proposed mutation protocol

For secret write/stage, activation and retirement:

1. Validate trusted actor, active identity/assignment, exact scope, action and secret reference.
2. Allocate stable `operation_id` and stable intent `event_id`.
3. Durably append the intent and require typed `COMMITTED` acknowledgement before provider mutation.
4. Invoke the provider using the same operation/idempotency identity where supported.
5. Append a normalized terminal outcome with a stable event identity.
6. Return ordinary success only when both operation result and required audit acknowledgement are established.

Append acknowledgement values:
- `COMMITTED` — exact event/stream/sequence/contract version acknowledged.
- `REJECTED` — proven not committed.
- `UNKNOWN` — commit may have occurred but acknowledgement is not established.

If a provider effect may have occurred and terminal append is REJECTED/UNKNOWN:
- preserve operation state as UNKNOWN;
- prohibit blind mutation retry;
- resolve using the same operation identity and provider status/read-back contract;
- do not claim rollback, no-effect, or success without evidence.

For authorization denial:
- denial remains denial even if denial-event append fails;
- sink failure is tracked separately through a separately governed operational exception path;
- the exception path's own durability and alerting are not assumed.

### 3.4 Metadata minimization

Audit records may contain only normalized identifiers and outcomes required for accountability. Never record:
- secret bytes or retrieved material;
- plaintext credentials, access tokens, private keys or key material;
- raw provider exception text or raw request/response payloads;
- secret-bearing headers, bodies or environment values.

The event actor must preserve trusted provenance. Do not silently substitute a role ID for an employee/principal/workload identity; bind the relevant identities explicitly and minimally.

## 4. Bounded conformance and fault matrix

| Test ID | Area | Fault / adversarial case | Required assertion |
|---|---|---|---|
| EC05-AUTH-01 | Register | Registered employee without permission for exact target | Denied before content publication; correct upstream audit source |
| EC05-AUTH-02 | Register | Permission for Business A, attempt Business B | Denied; no cross-company/business content or metadata leak |
| EC05-AUTH-03 | Register | Parent/child scope mismatch or inconsistent resource ancestry | Denied or UNKNOWN; never infer scope from caller payload |
| EC05-AUTH-04 | Read | Uploader has no current exact-scope read permission | Denied unless separately accepted legacy policy explicitly authorizes it |
| EC05-AUTH-05 | Verify | Read permission only, no verify permission | Verification denied; no verification side effect |
| EC05-FAIL-01 | Register | Content put rejects before publication | REJECTED; no metadata/audit record |
| EC05-FAIL-02 | Register | Content put may commit but acknowledgement is lost | UNKNOWN; same operation identity resolution; no blind duplicate put |
| EC05-FAIL-03 | Register | Metadata/audit transaction rejects after content publication | Compensate only where the provider contract proves safe; otherwise UNKNOWN/quarantine |
| EC05-FAIL-04 | Register | Compensation fails | Preserve primary error and explicit cleanup/UNKNOWN evidence; orphan remains diagnostic, not auto-deleted |
| EC05-FAIL-05 | Verify | Verification executes, terminal audit append fails | UNKNOWN; no false verified result |
| EC05-HIST-01 | History | Page gap, duplicate, stale/reused cursor, changed filter/scope | UNKNOWN / NOT_PROVABLE; no absence claim |
| EC05-HIST-02 | History | Count/high-water mismatch or missing terminal proof | UNKNOWN / NOT_PROVABLE |
| EC12-DENY-01 | Secret | Secret policy denies; denial audit append fails | Caller still receives denial; sink failure separately observable |
| EC12-DENY-02 | Foundation | Pre-service scope denial; Foundation audit append fails | Caller still receives denial; no SecretAccessAuditEvent fabricated |
| EC12-INTENT-01 | Mutation | Intent append REJECTED/UNKNOWN | Provider mutation is not invoked |
| EC12-ACK-01 | Mutation | Provider may have committed; terminal append ack lost | UNKNOWN; same operation identity status resolution; no blind retry |
| EC12-IDEM-01 | Mutation | Retry same operation ID and event ID | Resolve prior result or explicit conflict; never create duplicate logical event |
| EC12-PROVIDER-01 | Mutation | Provider throws after invocation | UNKNOWN unless provider contract proves no effect |
| EC12-READ-01 | Read/list | Provider read occurred, terminal audit append fails | No material in audit/error; operation evidence classified correctly; no false success |
| EC12-MIN-01 | All | Inject secret bytes/token/private key into exception/payload | No secret material in audit, alert, or diagnostic record |
| EC12-SOURCE-01 | Boundary | TIA/Foundation rejection before SecretAccessService | Correct upstream event only; no fabricated Secret event |

These are proposed tests, not evidence of execution. Exact test modules and fixtures must be selected after source inventory and contract review.

## 5. Required reviewer sequence and independence

| Reviewer function | Required challenge | Status |
|---|---|---|
| D02 | Source/call-site completeness, event identity, acknowledgements, lifecycle, mapping | Draft prepared by implementation team; not accepted |
| D01 | UNKNOWN/quarantine, no-blind-retry, operational exception, status resolution and runbook | Pending |
| D04 | Provenance, minimization, historical access, unresolved records-lifecycle questions | Pending |
| Architecture/Security | Scope isolation, failure domains, transaction boundaries, threat model, read/write separation | Pending |
| Software-based independent challenger | Exact-head source and test challenge across EC-01–EC-12, with findings and reproducible evidence | Not yet invoked / not proven |
| AD-040 formal assurance | Independent assurance under the formal AD-040 mandate | NOT ASSIGNED / NOT STARTED |

The Owner has delegated selection/coordination of a software-based reviewer. That delegation does not turn internal self-review into independence. If connected tooling cannot actually invoke a distinct reviewer, report that limitation and keep the status open. A Copilot-generated summary is not sufficient by itself: the reviewer must inspect the exact head, enumerate classes and call sites, challenge tests and report limitations.

## 6. Exit criteria before runtime implementation

1. D02 source/call-site map reconciled with current code and action vocabulary.
2. D02 contract version accepted by D01, D04 and Architecture/Security within their mandates.
3. EC-05 exact-scope permissions and legacy uploader/Owner behavior resolved explicitly.
4. EC-05 cross-store lifecycle and audit-history completeness design accepted.
5. EC-12 durable intent, provider idempotency/status, typed append receipt and denial-preserving behavior specified.
6. Fault matrix converted to tests with exact expected state transitions.
7. Software-based independent challenge completed on exact head; formal AD-040 status separately evidenced.
8. Owner approval obtained for any reserved permission/schema/provider/records/production decision.

Until then, runtime changes remain blocked. Documentation and test specifications may be prepared in this branch/PR only. No merge or production activation is authorized.
