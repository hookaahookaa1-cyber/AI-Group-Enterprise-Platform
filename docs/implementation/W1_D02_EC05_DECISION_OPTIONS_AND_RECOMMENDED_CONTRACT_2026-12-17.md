# W1 D02 EC-05 — Decision Options & Recommended Technical Contract

**Date:** 2026-12-17  
**Baseline:** main at 3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6  
**Status:** D02 DECISION INPUT / RECOMMENDATION ONLY — NOT ACCEPTED  
**Technical owner:** D02 Technology & AI Systems  
**Policy steward:** D05 Legal & Governance  
**Operational owner:** D01 Operations & Organizational Management  
**Records consultation:** D04 Learning, Development & Knowledge Management  
**Related:** #521, #904, #1685–#1690; DEC-TIA-DATA-001; DEC-GROUP-004; D05-W1-EC05-001/002; D01-W1-EC05-EC11-001; D04-W1-EC05-EC11-001; ARCHSEC-W1-EC05-001/002.

## 1. Executive recommendation

Adopt a **two-predicate, source-resolved, action-specific contract** for EC-05, with a separate Group Intelligence principal path and a same-identity registration saga. Keep unsupported resource types fail-closed; do not create new permissions, identities, schemas, APIs or storage providers as part of this recommendation.

The two predicates for an ordinary Company/Business Agent are independent and both must pass:

1. **Foundation authorization predicate:** trusted actor, current assignment/role/grant, exact canonical resource Scope and the exact operation permission, evaluated by the existing Foundation scoped authorization mechanism.
2. **Task/capability predicate:** a server-derived active task execution context whose immutable task package authorizes the exact operation, resource type, target scope, capability and purpose.

A task package is not a permission grant. A Foundation grant is not proof that the current task is entitled to use the resource. Neither predicate can substitute for the other.

For Group Intelligence, use a distinct authenticated principal and purpose-bound Group-wide read path under DEC-GROUP-004. Do not broaden ordinary Company Agent grants.

This recommendation is a proposed D02 contract for review. It does not itself approve implementation, permission catalogue entries, role mappings, grants, runtime identities, schema/API changes, providers, retention/deletion, production use or W1 exit.

## 2. Decisions required and recommended options

### D02-01 — Resource-to-Scope resolution

**Options**
- A. Trust caller-supplied Group/Company/Business IDs.
- B. Resolve the target resource and complete parent ancestry from authoritative source records, then authorize the resolved Scope.
- C. Infer target scope from uploader/employee assignments or the storage namespace.

**Recommendation: B.** A and C are rejected. The caller supplies only resource type and resource ID; any supplied ancestry is ignored or treated as a mismatch signal, never as authority. Resolution occurs before content-store or metadata effects and returns source record identity/version where available.

Resource dispositions:

| Resource type | Recommended resolver behavior |
|---|---|
| group | Resolve Group record → canonical Group Scope. Ordinary Company Agent access to a Group-level target is denied unless a separately approved sharing rule exists; dedicated Group Intelligence may read within its Group purpose. |
| company | Resolve Company → authoritative parent Group → Group+Company Scope. |
| business | Resolve Business → authoritative Company and Group parents → Group+Company+Business Scope. |
| legal_entity | Resolve LegalEntity → Company parent → Group ancestry. Fail closed if missing or inconsistent. |
| approval_request | Read persisted source scope key, resolve its most-specific record, reconstruct and validate complete parent ancestry. Never trust caller scope. |
| decision | Read DecisionRecord source scope key, resolve referenced Group/Company/Business record, reconstruct complete ancestry. |
| policy | Same source-record and ancestry reconstruction as DecisionRecord. |
| department | Reject for scope-authorized evidence operations until an authoritative Group/Company/Business relationship exists in the source model and is separately approved. |
| employee | Reject as a target for scope-authorized evidence operations until an authoritative, unambiguous resource-owned scope relationship exists. Never choose one of multiple employee assignments. |

**Concurrency fence:** the resource and parent ancestry used for authorization must remain the resource being acted upon. Prefer a source snapshot/version token where available. Where no version exists, use a transaction/locking or re-read-and-compare strategy that can prove the ancestry did not change before the protected effect. If that proof is unavailable, fail closed or return UNKNOWN after a possible effect; do not silently accept a stale-scope write.

### D02-02 — Ordinary Agent authorization

**Options**
- A. Uploader-or-enrolled-Owner local rule.
- B. Foundation exact-scope permission alone.
- C. Foundation exact-scope permission AND task/capability predicate.

**Recommendation: C.** A conflicts with DEC-TIA-DATA-001. B is incomplete because task/capability governs access. The current TaskExecutionEnvelope and its catalog binder provide package metadata consistency but are not, by themselves, an authorization decision or evidence execution context.

The trusted operation context should be server-derived and bind at minimum:
- authenticated principal and verified employee/workload identity (preserving their distinct identifiers);
- active task ID and immutable task type/package version;
- exact task Scope and requester/assignee binding;
- required capability and allowed operation/action;
- target resource type/ID and canonical resolved Scope;
- purpose/reference required by the task;
- context validity/expiry and correlation/causation references.

The operation must revalidate task state, current assignment and exact-scope Foundation authorization at the operation boundary. Caller payloads cannot supply or override actor, task, capability, purpose or Scope. A task package must not mint permission or bypass Foundation. A valid Foundation permission must not authorize an unrelated task.

**Policy-aligned behavior:** Agent A may read/reuse evidence uploaded by Agent B in the same permitted Business/task scope when both predicates pass. Uploader remains provenance metadata only. A Business A Agent is denied against Business B before any disclosure or side effect.

### D02-03 — Group Intelligence

**Options**
- A. Widen ordinary Company Agent grants to Group scope.
- B. Reuse the ordinary Company Agent path with a special flag.
- C. Dedicated authenticated principal + explicit Group purpose/task context + read-only operation allowlist.

**Recommendation: C.** It is the only option consistent with DEC-GROUP-004 without broadening ordinary Company access.

The context must bind the dedicated principal, Group, approved Group-wide purpose/task/opportunity, source/resource set and read/analysis operation. The path is read-only: no source mutation, permanent deletion, export/transfer, counterparty contact, RFQ dispatch, offer, order, spending or commitment. Secrets, credentials, keys and tokens remain excluded; legal/privilege restrictions remain effective.

The policy decision does not instantiate the principal, issuer, grants, retrieval API or production composition. Those remain separate implementation and Owner/policy gates.

### D02-04 — Action and permission separation

**Options**
- A. One generic evidence permission for all operations.
- B. Distinct action authorization for registration, metadata read, content read, integrity verification and history read; export/transfer remains separately governed.
- C. Treat audit event names as permission IDs.

**Recommendation: B.** A collapses materially different risks; C is invalid because D05 event/action vocabulary is not an authorization catalogue.

Proposed operation boundaries (names below are descriptive candidates, not approved IDs):

| Operation | Meaning | Current source/API status | Authorization consequence |
|---|---|---|---|
| Register | Publish content and create evidence metadata for one target | Existing trusted facade; exact-scope auth absent | Exact registration permission + task/capability; no content put before authorization/resolution. |
| Metadata read | Return evidence metadata only | Existing facade; legacy uploader/Owner local rule | Separate metadata-read authorization. |
| Content read for analysis | Return underlying evidence bytes to an authorized internal analysis path | No general user-facing retrieval facade identified | New reachable producer and D05 action disposition required before implementation; never inferred from metadata read. |
| Integrity verify | Read bytes internally, compare size/digest, persist verification result | Existing verifier path | Separate verification authorization; distinguish access event from terminal verification result. |
| History read | Enumerate a specifically authorized, bounded history snapshot | Existing filtered history query only | Separate history authorization; incomplete result is UNKNOWN / NOT_PROVABLE. |
| Export/transfer | Release evidence outside its governed internal boundary | No producer identified | Not approved; requires separate Owner/policy/security decisions. |

The older D02 proposal names evidence.register, evidence.metadata.read, evidence.integrity.verify and evidence.history.read. They remain proposed identifiers. D05-W1-EC05-001 approves policy event families only. D05-W1-EC05-002's existing research.read is limited to research.source.coverage.read and must not be generalized to evidence access.

No new permission, event family, grant, catalogue activation or role mapping is created by this packet.

### D02-05 — Owner exception

**Options**
- A. Preserve the current enrolled-Owner bypass.
- B. Remove all Owner-specific behavior from the technical contract unless a separately governed exact permission/approval path is established.
- C. Create a broad Owner override for all evidence actions.

**Recommendation: B.** A treats legacy source code as policy; C is an unapproved blanket bypass. If an exceptional Owner path is later required, define exact actions, scopes, approval provenance and tests through the proper authority. Do not use enrolled-Owner identity as a substitute for ordinary task authorization.

### D02-06 — Denial and audit-append failure

**Recommendation:** authorization outcome and audit-delivery outcome are separate facts. If authorization denies and denial-event append fails, the caller still receives DENIED; the failure must not become ALLOW or replace the primary denial. Preserve a minimized, payload-free operational failure reference only through an already approved trusted D01/D02 mechanism. Current source review does not establish a complete trusted durable exception-creation path; do not create a parallel queue or call low-level incident persistence directly. If durable exception evidence cannot be confirmed, preserve the primary denial and separately expose the operational evidence gap as unresolved/UNKNOWN.

### D02-07 — Registration and cross-store operation outcome

**Options**
- A. Treat content-store put + metadata transaction as atomic.
- B. Assume compensating delete always restores the pre-operation state.
- C. Use a stable-identity, explicit-state saga with source-specific receipts and read-only reconciliation.

**Recommendation: C.** A and B are unsupported by the current separate commit boundaries.

Required logical stages:
1. Create a stable operation identity and immutable request fingerprint before any content effect.
2. Resolve resource ancestry and evaluate both authorization predicates.
3. Record/confirm an intent through the approved durable source before the content effect (the durable intent source and transaction boundary must be selected in D02; do not assume one exists today).
4. Perform content put using the same operation/evidence identity and obtain a typed source receipt, or UNKNOWN if the effect/ack is ambiguous.
5. Persist EvidenceRecord and Foundation registration event atomically within the authoritative Foundation transaction where supported, with a typed commit acknowledgement.
6. Confirm the exact same operation/evidence identity by read-back; never retry under a new identity.
7. If a later stage fails, compensate only if the content provider contract proves safe same-identity compensation. Otherwise retain UNKNOWN/quarantine and read-only orphan discovery/operator review. No automatic deletion.

Typed outcomes should distinguish COMMITTED, REJECTED and UNKNOWN at each independently failing boundary. A committed content receipt does not imply metadata/audit commit; an audit append attempt does not imply a committed receipt. D01's no-blind-retry/quarantine posture applies.

This is a contract recommendation only. The current repository has not proven a durable operation-intent ledger, content-store idempotency receipt, cross-store atomicity or independent failure domain.

### D02-08 — Integrity verification outcome

Keep authorization outcome, content retrieval outcome, digest/size comparison, metadata update, result audit append and final operation receipt distinct. An allowed access event is not a successful verification. If verification may have run but the terminal update/receipt is ambiguous, return UNKNOWN and preserve the same operation identity; do not report verified or retry under a new identity.

### D02-09 — Audit-history completeness

**Recommendation:** use snapshot-pinned, bounded enumeration with a stable cursor, trusted high-water, expected count/range, deterministic ordering, duplicate/gap detection and terminal completeness proof. The query itself must be authorized and audited. Missing snapshot/high-water/count/cursor/terminal proof, changed filters/scope, unavailable source, duplicate/gap or partial pages produce UNKNOWN / NOT_PROVABLE—not empty history and not CONFIRMED_GAP. This contract proves only the specific source stream and snapshot; it does not imply independent anchoring or coverage of other event families.

## 3. Minimum conformance suite after D02 acceptance

These are acceptance requirements, not tests claimed as passing:

### Authorization and resolver
- Valid same-Business cross-uploader metadata/content reuse succeeds when both predicates pass.
- Cross-Business registration/read/content-read/verify/history is denied before the first relevant side effect or disclosure.
- Caller-supplied ancestry mismatch is rejected; resolver uses source records only.
- LegalEntity parent deletion/mismatch and ApprovalRequest/Decision/Policy stale/malformed scope keys fail closed.
- Department and Employee target operations fail closed.
- Stale/revoked assignment, inactive identity, expired task, wrong task type/version, missing capability, action mismatch and target-scope mismatch deny.
- Metadata-read does not authorize content-read, verify, history or export.
- Group Intelligence succeeds only for its dedicated principal and approved Group purpose; ordinary Company principal remains denied across Company boundaries.
- Owner has no implicit bypass.

### Denial and side effects
- Denial-event append rejection/lost acknowledgement preserves DENIED.
- Assert content put/get, metadata disclosure, verification and history-query counters remain zero on pre-effect denial.
- No caller-supplied actor/task/scope/purpose can override trusted context.

### Registration and integrity failure matrix
- Content put rejects before effect; put commits but ack is lost; metadata commit rejects; Foundation audit append rejects; metadata commit ack is lost; compensation succeeds/fails; process restarts between every stage; duplicate/concurrent same-identity calls; same identity with conflicting immutable fingerprint.
- Verify missing content, digest/size mismatch, success, result persistence failure, result audit rejection and lost acknowledgement.
- Assert COMMITTED/REJECTED/UNKNOWN truthfulness and no blind retry/new identity.

### History
- Snapshot changes, cursor reuse, page gap, duplicate, reorder, count/high-water mismatch, missing terminal proof, source unavailable and cross-scope request.
- Only a fully verified snapshot returns COMPLETE; every unresolved completeness condition returns UNKNOWN / NOT_PROVABLE.

## 4. Acceptance sequence and ownership

| Sequence | Owner/function | Required output | Gate |
|---|---|---|---|
| 1 | D02 | Accept or amend the technical contract choices D02-01 through D02-09; publish source-specific state/receipt contracts | No implementation until accepted |
| 2 | D05 / Owner authority | Decide exact action/event policy and any new permission catalogue entries, grants or Owner exception | No permission ID/grant by implication |
| 3 | D01 | Confirm operational UNKNOWN/quarantine/no-blind-retry and approved exception visibility path | No parallel queue |
| 4 | D04 | Confirm minimization/provenance and separately decide lifecycle items still open (retention, legal hold, deletion, historical read, export, stewardship) | No inferred retention/export rule |
| 5 | Architecture/Security | Re-review exact ancestry, actor/task binding, cross-scope tests, split-store/lost-ACK protocol and history completeness | ARCHSEC-W1-EC05-001/002 remain HIGH until evidence passes |
| 6 | Implementation | Build one integrated EC-05 conformance package and tests against accepted contract; keep fake vs real failure-domain claims distinct | #904 remains Draft/red until its expected failure is resolved |
| 7 | W1 integration | Reconcile EC-05 with all other #521 exit criteria | W1 remains open until full exit evidence exists |

## 5. Work allowed now vs blocked

**May proceed now:** source tracing; docs/decision options; test-only characterization with fake stores and explicit limitations; resolver unit-test fixtures that do not assert an unapproved policy as accepted; fault-matrix preparation; exact-head CI review.

**Requires accepted D02 + Architecture/Security contract first:** runtime resolver; task context propagation; exact-scope evidence authorization; content/metadata operation protocol; durable intent/receipt/reconciliation; complete-history API/proof.

**Requires Owner/policy authority as applicable:** permission catalogue entries/activation, role mappings/grants, Group Intelligence runtime identity/issuer, any Owner bypass, export/transfer, retention/legal hold/deletion, storage provider/credentials/key custody, production deployment/activation.

## 6. Current disposition

- Owner policy: ordinary same-scope cross-uploader reuse APPROVED; dedicated purpose-bound Group Intelligence design APPROVED (runtime not implemented/granted).
- D05: EC-05 event-class boundary APPROVE-WITH-CONDITIONS; event family is not a permission grant.
- D01/D04: ACCEPT-WITH-CONDITIONS within their bounded remits; lifecycle and durable exception-path items remain open.
- D02 EC-05 technical contract: DRAFT / NOT ACCEPTED.
- Architecture/Security EC05-001/002: HIGH / OPEN.
- #904: intentionally Draft/red; no conformance pass claimed.
- #521: OPEN / BLOCKING W2.
- Production readiness / W1 exit: NOT CLAIMED.

**Decision requested:** D02 to review and explicitly accept, amend or reject each recommendation D02-01 through D02-09. Until then this packet is design input only and authorizes no runtime change.


## 7. Current-main implementation evidence — 2026-12-19

The adjacent PostgreSQL Foundation workload-auth work is now merged:
- PR #1719 `71a39e555bb3cc55113163a187eaf6976ca6d067`: binding-read transaction ownership fix; 538 tests passed.
- PR #1720 `3f8267bf30dc92b7c2a57e4949468cd6d22b6060`: replay schema migration runner ownership; 542 tests passed.
- PR #1723 `aa641fc7fed446a3f6c39ca001d9af4f2994a4f5`: bounded denial/rollback matrix; 547 tests passed.
- PR #1726 `c0aef8a1e1fa64aa0d31c11c5a47e554573e05cb`: commit-ack-loss characterization; 548 tests passed and Final Enterprise Batch/D01-D09 succeeded. The test proves an unresolved UNKNOWN result and rejection of blind retry; it does not implement same-identity status/read-back or process-loss recovery.

These changes are not acceptance of D02-01 through D02-09. The current `register_evidence_as` path remains without a canonical resource-to-scope resolver or `require_scope` enforcement, and no task/capability context is propagated into the evidence service. The D02 recommendations in this packet remain DRAFT / NOT ACCEPTED pending the required D02 and Architecture/Security decisions. #904 remains Draft/red. W1/#521 remains OPEN/BLOCKING W2.

No permission IDs/grants, identity widening, runtime resolver, evidence API, schema, provider, retention, deployment or production change is authorized by these updates.
