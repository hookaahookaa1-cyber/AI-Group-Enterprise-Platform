# W1 D02 — EC-03 Approval, Decision & Reserved Authority Exact Producer Mapping

**Date:** 2026-12-07  
**Status:** BOUNDED SOURCE MAPPING / REVIEW FINDINGS — NOT RUNTIME ACCEPTANCE  
**Source baseline:** PR #1067 head `acd86946f5e5c3e1d90a0f8f90100bbab945b992`  
**Policy authority:** D05-W1-EC03-001 and D05-W1-EC03-002  
**Related:** EC-02 authority-rule prerequisite; EC-04 policy/permission-catalog boundary; GAP-06/GAP-07

## 1. Policy boundary

EC-03 comprises distinct evidence families which must not be collapsed:
1. Foundation approval-request workflow and successful `ApprovalRecord`;
2. versioned `DecisionRecord` lifecycle;
3. provider usage-overrun approval artifact lifecycle.

Supplemental D05-W1-EC03-002 adds the bounded catalog approval case/event workflow and `company_factory.owner_decision.create`.

Authority-rule lifecycle remains EC-02; PolicyRecord and permission catalogue remain EC-04. Catalog case/event reads are access evidence. A review, approval, Owner-decision preparation artifact or ApprovalRecord is not proof that a guarded action, catalog activation, provisioning, spending, legal execution or external commitment occurred.

## 2. Foundation approval-request workflow

| Producer | Action | Outcome | Actor / scope / resource | Transaction |
|---|---|---|---|---|
| `create_scoped_approval_request` / `create_approval_request` | `approval_request.create` | `draft` | requester employee ID / exact validated `group:`, `company:` or `business:` key / request ID | request insert + audit in one repository transaction |
| `attach_evidence_to_approval_request` | `approval_request.evidence.attach` | `attached` | requester ID / request scope / request ID | request update + audit in one transaction; evidence must be registered, bound to request, requester-uploaded and integrity-verified; live integrity check repeated |
| `submit_approval_request` | `approval_request.submit` | `submitted` | requester ID / request scope / request ID | status update + audit in one transaction; exact active Owner authority rule and evidence checks repeated |
| `review_approval_request` | `approval_request.review` | `reviewed` when accepted; `rejected` when declined | independent registered reviewer employee / request scope / request ID | status update + audit in one transaction; reviewer cannot be requester, preparer, Owner principal or Owner-linked employee |
| `decide_approval_request` | `approval_request.final_decision` | `approved` or `rejected` | configured Owner principal / request scope / request ID | request transition + audit in one transaction; approved case also creates ApprovalRecord; rejected case does not |
| successful Owner approval | `approval.record` | `approved` | Owner principal / exact scope / ApprovalRecord ID | ApprovalRecord insert + its own Foundation audit append within same transaction as final request decision |
| `withdraw_approval_request` | `approval_request.withdraw` | `withdrawn` | requester ID / request scope / request ID | request update + audit in one transaction |
| usage-overrun request+artifact creation | `provider_usage_overrun_artifact.create` | `pending` | requester ID / exact Business scope / immutable artifact ID | request+artifact+audit in one repository transaction |
| approved usage-overrun artifact activation during Owner final decision | `provider_usage_overrun_artifact.approve` | `approved` | Owner principal / exact Business scope / artifact ID | artifact transition+audit inside the same transaction as ApprovalRecord and final request decision |
| `revoke_provider_usage_overrun_approval` | `provider_usage_overrun_artifact.revoke` | `revoked` | Owner principal / exact Business scope / artifact ID | artifact update + audit in one transaction |

**Important semantics:** `approval.record` is emitted only on successful final approval. Final rejection is represented by `approval_request.final_decision` with outcome `rejected`; do not fabricate a rejected ApprovalRecord. The usage-overrun artifact is case-bound evidence, not the approval itself.

### Evidence reference boundary

Legacy external references remain opaque and are not promoted to registered/integrity-verified evidence. Registered `evidence://` references must resolve to a Foundation evidence record bound to the exact approval request, uploaded by the requester and currently integrity-verified; the workflow rechecks live content integrity at each gate. Audit events retain references/outcomes, not evidence bytes or commercial payload.

## 3. Versioned DecisionRecord lifecycle

| Producer | Action | Outcome | Actor / scope / resource | Transaction |
|---|---|---|---|---|
| `DecisionPolicyService.create_decision` | `decision.create` | `created` | caller-supplied requester ID / validated Group/Company/Business key / decision ID | DecisionRecord insert + audit in one repository transaction |
| `DecisionPolicyService.transition_decision` | `decision.transition` | target status: `submitted`, `under_review`, `approved`, `rejected`, `deferred`, `withdrawn`, `superseded` where valid | caller-supplied actor ID / stored decision scope / decision ID | status update + audit in one repository transaction |

DecisionRecord is not ApprovalRequest or ApprovalRecord. Source supports version increment when a prior approved DecisionRecord in the same scope is superseded. Final approve/reject requires Owner ID; Owner-linked employee cannot prepare/review the Owner-finalized decision. Under-review rejects the preparer; final approval requires recorded reviewer distinct from preparer. Rejection/deferral/withdrawal require rationale.

**Trust limitation:** the inspected `DecisionPolicyService` accepts `requester_id`, `preparer_id`, `actor_id` and optional `reviewer_id` as strings and does not itself establish a `TrustedRequestContext` binding or verify every identity against the active workforce registry. Do not treat these strings as authenticated human attribution without a production composition proof. D02 must identify callers/wrappers and decide whether this path meets the D05 actor-attribution requirement.

## 4. Catalog approval case/event workflow — D05-W1-EC03-002

The catalog source persists two distinct evidence objects: versioned `CatalogApprovalCase` rows and separate `catalog_approval_case_events`; it additionally appends Foundation AuditEvent mirrors. Preserve and correlate these layers without merging or double-counting.

| Producer | Foundation action | Outcome | Actor / scope / resource | Transaction |
|---|---|---|---|---|
| `CatalogApprovalApplicationService.create` | `catalog.approval.case.created` | `created` | trusted employee ID in Foundation event; principal ID in catalog event / composite Group-Company-Business key / case ID | catalog case + catalog event + Foundation event share Foundation SQLite transaction |
| `get` | `catalog.approval.case.read` | `read` | trusted employee ID / composite scope / case ID | Foundation read-audit append in repository transaction; case returned after append |
| `events` | `catalog.approval.events.read` | `read` | trusted employee ID / composite scope / case ID | Foundation read-audit append in transaction; returns separate catalog event history |
| `submit` | `catalog.approval.submitted` | resulting case status | trusted employee ID in Foundation event; principal ID in catalog event / composite scope / case ID | versioned case update + catalog event + Foundation event in shared transaction |
| `review` | `catalog.approval.reviewed` | resulting case status | independent reviewer principal / composite scope / case ID | same transaction; reviewer resolved from active department assignees and distinct from preparer |
| `approve_as_ceo` | `catalog.approval.ceo_decision` | resulting case status | active CEO principal / composite scope / case ID | same transaction; exactly one active CEO must resolve |
| `approve_as_department_director` | `catalog.approval.director_decision` | resulting case status | active Department Director principal / composite scope / case ID | same transaction; exactly one active Director for department must resolve |
| `withdraw` | `catalog.approval.withdrawn` | resulting case status | authorized actor principal / composite scope / case ID | same transaction |

Catalog read events are access evidence, not approval decisions. The catalog package snapshot fingerprint and expected case version are revalidated at transition gates. The authority resolver uses explicit role IDs and active workforce assignments; ambiguous or missing CEO/director/reviewer resolution fails closed. The catalog event stream's actor is a principal ID, while Foundation audit mirror's actor is the linked employee ID; preserve this distinction.

**Technical limit:** shared Foundation SQLite connection and transaction code are source facts; they do not prove production durability or complete cross-store witness coverage. The exact catalog source and Foundation audit event are separate records.

## 5. Company Factory Owner-decision preparation artifact

`CompanyFactoryOwnerDecisionService.create_request`:
- creates an immutable Owner-decision preparation artifact linked to one exact Foundation approval request and preflight/readiness/source-chain identities;
- emits `company_factory.owner_decision.create`, outcome `draft`, actor requester ID, Business scope and artifact ID;
- requires requester and preparer to be separate and not Owner/Owner-linked employees;
- verifies persisted preflight and source-chain records and an active independent-review Owner authority rule;
- writes artifact, Foundation approval request and Foundation AuditEvent within a shared Foundation transaction.

This artifact is neither the final Owner decision, ApprovalRecord, nor provisioning. Subsequent submit/review/decide use the Foundation approval workflow as the sole state machine; approval authorizes only the named next-stage label and performs no provisioning/activation operation. Company Factory operational provisioning/assessment remains EC-07.

## 6. Cross-source gaps and conditions

### G1 — DecisionRecord caller identity is not proven trusted

DecisionPolicyService accepts actor/requester/preparer/reviewer IDs as text. It does not prove these values derive from authenticated principals. Enumerate all production composition roots and wrappers; otherwise attribution is UNKNOWN / NOT_PROVABLE.

### G2 — Denied/invalid attempts generally do not emit EC-03 events

The inspected workflow validates actor, status, authority rule, evidence, role resolution and version before writing. Invalid/unauthorized attempts typically raise before a transition event. D05 requires D02 to enumerate denied/invalid attempts and paths that do not append; do not invent new denial actions. Catalog authorization denials may emit EC-02 authorization evaluation events through `check_scope_access_as`; keep that distinct from EC-03 case/decision event.

### G3 — Read operations and audit append semantics

Catalog case/event reads append Foundation audit before returning. If the append fails, the read result is not returned; this is source behavior, not proof that all read denials or failed attempts are separately audited. Ordinary internal collaboration remains governed by existing access model; do not add per-record approval or witness gate beyond the already-approved scope.

### G4 — Multiple independent evidence streams

ApprovalRequest, ApprovalRecord, DecisionRecord, usage-overrun artifact, CatalogApprovalCase, catalog case-event stream, CompanyFactoryOwnerDecision and Foundation AuditEvent are distinct objects. Their identities, versions, actors and timestamps differ. Correlation must be explicit and source-backed; never merge them into one synthetic “approval event”.

### G5 — Atomicity and lost acknowledgement

The Foundation workflow wraps key request/decision/artifact transitions and Foundation audit append in repository transactions. Catalog case/event/Foundation mirror writes share the Foundation SQLite connection transaction. Company Factory Owner-decision artifact and approval request also share the Foundation transaction. These are inspected source boundaries; test append rejection, post-append lost acknowledgement and reopen behavior for each exact source and selected adapter. No production durability is proven.

### G6 — Evidence minimization

Do not copy full approval request content, DecisionRecord content/rationale, catalog package payload, usage provider/tool/cost payload or Company Factory source-chain payload into witness envelope by default. Apply existing D04 decision: raw `reason` and reason digest excluded from Foundation witness envelope/mapping fingerprint; actor/resource/correlation references require exact D05/D04 allowlist support.

## 7. Required next evidence

1. Enumerate all callers and production wrappers for DecisionPolicyService; prove requester/preparer/reviewer/actor identities are authenticated and registered.
2. Map every valid/invalid DecisionRecord transition and verify exact status transition table and append-failure/lost-ack outcomes.
3. Enumerate all approval request callers and identify which use trusted wrappers vs compatibility methods with raw employee IDs.
4. Fault-test each Foundation approval transition, ApprovalRecord insert, usage-overrun artifact transition, catalog case/event/Foundation mirror, and Company Factory Owner-decision linkage.
5. Preserve catalog case/event and Foundation mirror as distinct evidence with exact composite scope and principal-vs-employee attribution.
6. Prove evidence reference binding and live integrity recheck without copying content.
7. Verify no approval or decision event is treated as proof that the underlying commercial/legal/financial action was executed.
8. Keep EC-02 authority-rule lifecycle and EC-04 policy/catalogue lifecycle outside EC-03; keep Company Factory operational provisioning in EC-07.

## 8. Throughput and authority boundary

EC-03 is for formal approvals and reserved decisions. It is not a reason to add approvals to routine internal research, reading, supplier comparison, buyer discovery, verification, analysis or group-wide commercial knowledge sharing. Use the already-approved approval workflow only for the actual reserved/controlled action that requires it.

This note does not grant or expand Owner/CEO authority and does not approve any individual financial, legal, contract, subscription, strategy, production-launch or provider-overrun commitment.

## 9. Non-authorization

This is D02 source mapping under D05-W1-EC03-001/002. It does not approve new action classes, schema/API, resolver, Foundation-to-witness bridge, mandatory witness coverage, provider, database, permissions, credentials, key custody, retention, legal hold/deletion, export, replay/restore, deployment or production operation. Tests were read as evidence, not executed. GAP-06/GAP-07 and W1/#521 remain open.
