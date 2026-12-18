# TIA INT-A — W1/D02 Operation-to-Contract Gap Map

**Document ID:** TIA-INT-A-W1-D02-MAP-001  
**Date:** 2026-12-18  
**Reviewed baseline:** \`main\` at \`3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6\`  
**Status:** BOUNDED SOURCE RECONCILIATION / D02 HANDOFF — DOCUMENTATION ONLY; NOT A CONTRACT OR ACCEPTANCE  
**Related:** W1 / #521; DB2-L / #1358; PR #1707; WP5 packets #1699–#1706; D05-W1-EC05-001/002; D05-W1-EC08-001; D05-W1-FND062-001/002/003; DEC-AUTH-003; DEC-GROUP-003.

## 1. Purpose and decision boundary

This packet converts the TIA-specific findings in WP5 and the current W1/D02 source records into an operation-oriented gap map. It is intended to let D02, Foundation, Architecture/Security and the relevant policy/data stewards review the same operation boundaries without inferring a permission, scope, transaction guarantee or acceptance result from an audit action name.

This packet:
- distinguishes observed source behavior from D05 policy-class disposition and from runtime authorization;
- identifies the exact TIA operations and source paths that need a D02 contract;
- records the eight bounded read/list paths whose audit append follows data retrieval;
- isolates the narrow request-create protected-operation behavior from other writes;
- carries the EC-05 resource-to-scope resolver problem into TIA evidence usage without inventing a resolution;
- maps each operation family to required positive, negative, failure and UNKNOWN evidence.

This packet does **not** select any D02 option, establish an authorization policy, grant permissions, close W1/DB2-L, approve field classifications, authorize runtime/schema/API changes, or establish production wiring.

## 2. Source baseline and evidence manifest

The reviewed repository baseline is the exact current \`main\` commit stated above. The following source records were fetched for this packet:

| Source | Exact reference / blob |
|---|---|
| \`docs/implementation/W1_D02_EC08_DECISION_OPTIONS_PACKET_2026-12-09.md\` | \`0a9643a522da891ea57023350d73f99fcd0eaacd\` |
| \`docs/implementation/W1_EC05_EXACT_SCOPE_AUTHORIZATION_CURRENT_MAIN_CONTRACT_GAP_2026-12-17.md\` | \`c4a278163e71f05999bddb5075935c7ad2de2109\` |
| \`docs/implementation/W1_D02_D05_CURRENT_MAIN_AUDIT_RECONCILIATION_2026-12-17.md\` | \`0a0d24545de1cab852d502940da9799ba533c134\` |
| \`docs/implementation/W1_CROSS_DEPARTMENT_CLOSURE_GATE_REGISTER_2026-12-08.md\` | \`ccdd43a8f727097ea605b43477986d07d7f322d5\` |
| \`docs/governance/DECISION_REGISTER.md\` | \`db43d94f71f45092d46774dfb77d7d021ee5bd3a\` |
| WP5 storage/API/audit inventory (PR #1700 branch) | \`527fb71979750af2df688b3cf51800be936f93ef\` |
| WP5 integrated reconciliation (PR #1707 branch) | \`4410834632f03b4915854b6482412fad137b4541\` |

The WP5 packet blobs are documentation evidence, not source-code acceptance hashes. This packet relies on their stated bounded inspections and does not widen them into a complete AST census or production deployment attestation.

## 3. Governing distinctions

### 3.1 D05 event classification is not authorization

D05-W1-EC08-001 and the FND-062 supplements classify bounded TIA audit action families. D05-W1-EC05-001 classifies bounded Foundation evidence/records audit events. These dispositions do not themselves:
- create a permission catalogue entry;
- bind an employee, workload principal or role to a grant;
- prove exact Group/Company/Business scope derivation;
- authorize access to evidence bytes or metadata;
- prove that an audit append was durably committed or read back.

The EC-05 current-main gap record explicitly says that an AuditEvent action name is not automatically a permission-catalogue identifier. Proposed evidence permission identifiers remain unapproved. The existing \`research.read\` permission is approved only for the bounded \`research.source.coverage.read\` action on \`research_source_coverage_collection\`; it is not a general evidence permission.

### 3.2 Event streams remain separate

Keep the following distinct:
- TIA commercial/tool activity: EC-08;
- Foundation evidence registration, metadata/integrity access and audit-history access: EC-05;
- provider/model usage and reconciliation: EC-09;
- Foundation approval/Owner decision records, including the \`tia.rfq.dispatch\` approval basis: EC-03;
- Group Tool execution/witness: EC-10;
- SecretAccessAuditEvent: EC-12.

Correlation does not merge these streams. A Foundation ApprovalRequest for \`tia.rfq.dispatch\` is not evidence that an RFQ was externally sent or delivered.

### 3.3 D02 EC-08 options remain unselected

The D02 EC-08 packet lists seven unresolved decisions: stable event identity; immutable event equality; append acknowledgement; exact-event read-back/history completeness; transaction ownership; UNKNOWN retry/reconciliation; and separation of business denial from audit failure. It explicitly states that no option is selected or accepted. Therefore this packet maps TIA source paths to those open questions; it does not choose among them.

## 4. TIA operation map

The table below is a bounded operation-family map. “Observed” means the WP5 current-main inspection recorded the behavior. “Not established” means the cited evidence does not prove the property; it is not a claim that no implementation can exist elsewhere.

| Operation family | Observed action / source boundary | Actor and scope evidence observed | Audit / transaction observation | D02 status |
|---|---|---|---|---|
| TradeRequest create | \`tia.request.create\`; TIA application facade | Authenticated Foundation employee and Business scope are part of the bounded request-create path; request ID is actor/scope/key-bound and fingerprinted | Special protected-operation branch checks Foundation \`audit_append_staged_is_atomic\`; do not generalize to other writes. Full commit/lost-ack/read-back semantics remain subject to accepted W1 contract. | Narrow source behavior identified; end-to-end durable COMMITTED/REJECTED/UNKNOWN proof not accepted |
| TradeRequest requirements update | \`tia.request.requirements.update\` is classified by D05-W1-FND062-003 as a future exact action | Decision specifies authenticated Foundation employee and authoritative Business scope for the classified future action | D05 classification does not prove a producer, API route, permission grant, durable append or runtime activation | Policy classification only; implementation/producer evidence not inferred |
| TradeRequest transition | \`tia.request.transition\` (FND-062-001) | Business-scoped request transition; exact actor/scope validation and source callsite evidence remain part of D02 review | Version-checked lifecycle transition; transaction and append/read-back acceptance remain open | Exact action classification exists; operation contract not accepted |
| Counterparty create/read | \`tia.counterparty.create\`, \`tia.counterparty.read\` | Bounded WP5 source inventory records authenticated employee and Business scope patterns; no global identity or legal authority follows from profile existence | Read path is one of the eight read/list paths below; write path needs its own transaction/acknowledgement mapping | Exact per-route permission/grant and write failure semantics remain to be proven |
| Evidence add / website evidence | \`tia.evidence.add\`, \`tia.evidence.add.website_inspection\` | TIA EvidenceItem association is scoped in the commercial workflow; it is distinct from Foundation EvidenceRegistry registration | Do not conflate TIA EvidenceItem persistence with Foundation \`evidence.register\`. The latter has a separate resource-to-scope and content-store split-commit problem | Two evidence stores/streams must remain distinct; exact D02 mapping needed for each producer |
| Discovery run / candidate listing | \`tia.discovery.run\`; \`tia.discovery.candidates.list\` | Candidate records retain TradeRequest identity and exact scope in the bounded source review | Candidate list is read-after-access audit; discovery/tool side effects and UNKNOWN handling need per-tool contract | Exact tool identity, idempotency and append semantics not established by the action classification |
| Website inspection / verification | \`tia.website.inspect\`, \`tia.verification.record\`, \`tia.verification.list\` | Business-scoped counterparty/verification paths; reviewer-authored outcomes remain distinct from fetched facts | Verification list is read-after-access audit; website fetch/provider path must retain separate source and external-side-effect ambiguity | Per-operation actor, provider boundary, append acknowledgement and retry policy remain open |
| RFQ create/read/submit-for-approval | \`tia.rfq.create\`, \`tia.rfq.read\`, \`tia.rfq.submit_for_approval\` | Owner-reserved approval basis remains in Foundation ApprovalRequest | Submit-for-approval creates/submits or reuses an ApprovalRequest and moves RFQ to READY_FOR_APPROVAL; idempotent early return may emit no new TIA action audit | Approval handoff only; not approval, external dispatch or delivery |
| RFQ dispatch | Foundation approval action \`tia.rfq.dispatch\` | Owner-reserved authority basis | No outbound delivery adapter, send route, attempt record, receipt or supplier response was found in bounded WP5 review | EC-03 approval action; no external dispatch implementation or permission inferred |
| Offer receive/read | \`tia.offer.receive\`, \`tia.offer.read\` | Offer is linked to counterparty/request scope in bounded source review | Offer read/list is one of the eight read/list paths; intake write and evidence support are separate from commercial acceptance | No accepted order, contract, stock/capacity or field-level evidence support inferred |
| Commercial analysis / operational assessment | \`tia.analysis.run\`; exact operational-analysis actions \`tia.operational_analysis.run\` and \`tia.operational_analysis.reuse\` | Request/Business scope is retained in the bounded application flow | Persist/reuse actions have exact D05 classification; source provenance of CostComponent/FX inputs remains incomplete | Append/transaction/UNKNOWN behavior must be proven per run vs reuse |
| Risk review | \`tia.risk.review\` | Human reviewer identity and evidence references are represented in the bounded model | Reviewer-authored severity/disposition is not automated compliance; write audit outcome and denial/failure path require exact mapping | No automated legal/compliance decision or accepted reviewer authorization inferred |
| Report generate | \`tia.report.generate\` | Report is request/Business-scoped in bounded source inventory | Stored snapshot; no automatic refresh. Generation audit and report persistence atomicity need exact evidence | Report creation does not prove freshness, completeness or independent corroboration |
| Tool invocation | \`tia.tool.invoke\` and separate ToolAuditSink | ToolBroker actor currently has an employee-vs-role identity reconciliation issue in the W1/D02 record | Tool invocation lifecycle/idempotency/UNKNOWN is distinct from commercial action and provider usage accounting | No tool replay or external side effect should be inferred safe without exact typed outcome contract |

**Important limitation:** The exact action names above are policy/source vocabulary from the cited bounded records. This table is not a full route inventory and does not assign permission IDs where the source did not establish them. The current WP5 packet notes that API routes are distributed across \`tia_commercial.py\`, \`tia_outreach.py\`, \`tia_analysis.py\` and \`tia_reporting.py\`; route registration depends on injected TIA application composition. Production route exposure remains UNKNOWN.

## 5. Eight read/list paths: observed audit ordering

The current-main TIA inventory records these eight read/list operations. In each case, the data read/filter occurs before the Foundation audit append.

| Action | Read performed before append | Event resource | Observed actor/scope/event metadata |
|---|---|---|---|
| \`tia.request.list\` | Business-scoped request list | \`trade_request_collection\` | Authenticated employee; \`business:{business_id}\`; outcome \`completed\`; generated \`tia-audit:{uuid4().hex}\` |
| \`tia.request.read\` | Business-scoped request read | \`trade_request\` | Same bounded metadata pattern |
| \`tia.discovery.candidates.list\` | Request read, candidate list and exact-scope filter | \`discovery_candidate_collection\` | Same bounded metadata pattern |
| \`tia.counterparty.read\` | Counterparty get | \`counterparty\` | Same bounded metadata pattern |
| \`tia.evidence.list\` | Counterparty read, evidence list and exact-scope filter | \`evidence_collection\` | Same bounded metadata pattern |
| \`tia.verification.list\` | Counterparty read and verification list | \`verification_check_collection\` | Same bounded metadata pattern |
| \`tia.rfq.read\` | RFQ get | \`rfq_draft\` | Same bounded metadata pattern |
| \`tia.offer.read\` | Offer list for request | \`trade_request\` | Same bounded metadata pattern |

The cited inspection found no explicit correlation argument in these eight helper calls. It does not establish durable event identity, exact correlation provenance, append acknowledgement/read-back, failure behavior for every route, or whether a response is withheld when append fails.

**Required D02 questions for each row:**
1. Is data returned to the caller only after a typed audit outcome, and what happens if append rejects, times out or returns UNKNOWN?
2. Does a failed/ambiguous append preserve the original authorization denial or not-found outcome?
3. What stable logical read ID/event ID is retained across a process restart or ambiguous append?
4. What exact read-back operation proves the event was committed, and what proves history completeness?
5. What correlation value is trusted and propagated from the request boundary, rather than generated only inside the audit helper?
6. Are pagination, filtering and partial result sets reflected without leaking source payloads into audit metadata?

Do not silently reorder reads, add new permission names, or change response semantics before D02/Architecture-Security review.

## 6. Foundation EC-05 evidence resource-to-scope overlay

The Foundation evidence registry accepts nine target resource types. The current-main source review records the following scope evidence:

| Resource type | Source model evidence | Current conclusion |
|---|---|---|
| \`group\` | \`group_id\` | Group scope is representable; authorization policy remains open |
| \`company\` | \`group_id\`, \`company_id\` | Group+Company scope is representable from repository state |
| \`business\` | \`group_id\`, \`company_id\`, \`business_id\` | Group+Company+Business scope is representable from repository state |
| \`legal_entity\` | \`company_id\` | Parent Company resolution requires an explicit trusted resolver and consistency checks |
| \`department\` | \`department_id\`, name | No organizational ancestry in the inspected model |
| \`employee\` | \`employee_id\`, name, workforce type | No organizational Scope in the inspected model |
| \`approval_request\` | Approval domain record | Parent scope must be resolved from trusted source-of-record state |
| \`decision\` | Governance decision record | Parent scope must be resolved from trusted source-of-record state |
| \`policy\` | Governance policy record | Parent scope must be resolved from trusted source-of-record state |

The current Foundation facade:
- derives the employee from \`TrustedRequestContext\` for registration;
- passes caller-provided resource type/ID to the evidence service;
- does not call the exact-scope authorization primitive for registration;
- permits uploader or enrolled Owner for metadata read and integrity verification;
- writes content to the content store before the EvidenceRecord/\`evidence.register\` metadata/audit transaction;
- attempts compensating content deletion if metadata/audit persistence fails; failed compensation can leave an orphan requiring read-only discovery and operator review.

The source review does not approve an Owner exception, uploader-based access, a new permission ID or exclusion of any resource type. D02 must define a trusted canonical resolver for each supported target and fail-closed behavior for unsupported/ambiguous targets before any content-store side effect. Caller-supplied scope fields are not ancestry evidence.

TIA \`EvidenceItem\` records and Foundation \`EvidenceRecord\`/content-store records are different persistence and policy boundaries. Do not combine their IDs, permissions, audit streams or transaction guarantees.

## 7. Operation-level contract matrix required from D02

The following is the minimum per-operation record needed before implementation acceptance. Values marked “TBD by authority” are not recommendations or defaults.

| Contract dimension | Required source-backed value |
|---|---|
| Stable operation identity | Logical operation ID, attempt ID and event ID relationship; identity retained after UNKNOWN |
| Actor provenance | Trusted principal type/ID; employee binding where applicable; workload identity/role binding; SYSTEM/Owner semantics |
| Exact scope | Authoritative Group/Company/Business resolver, scope source record and ancestry consistency checks |
| Authorization | Exact permission catalogue ID, active grant/assignment/role mapping requirements, protected-operation boundary and denial behavior |
| Event classification | Exact D05 event class/action and source stream; keep classification separate from permission |
| Mutation boundary | Source repository writes, object-store effects, Foundation audit append, transaction owner and shared-connection proof |
| Acknowledgement | Typed COMMITTED / REJECTED / UNKNOWN semantics and the exact evidence supporting each |
| Read-back | Exact-event lookup, authoritative absence semantics, snapshot/watermark and completeness proof where history is claimed |
| Correlation | Trusted request/correlation lineage and stable source identifiers; correlation is not an idempotency key unless explicitly decided |
| Retry/reconciliation | Same-identity bounded retry only after authoritative resolution; no blind retry/new ID after UNKNOWN |
| Denial preservation | Business denial/not-found remains primary; audit failure is a separate internal/operational outcome |
| Data minimization | Only approved actor/resource/action/outcome/correlation metadata; no evidence bytes, raw commercial documents, secrets or raw exception payloads |
| Tests | Positive, cross-scope negative, stale/revoked assignment, append rejection, lost acknowledgement, outer rollback, restart, duplicate, conflict, partial history and no-blind-retry |

## 8. Consolidated D02 / Architecture-Security questions

| ID | Question | Required decision/evidence | Current state |
|---|---|---|---|
| INT-A01 | Which TIA facade/API actions are externally reachable in each supported composition? | Exact method/route → facade → repository → audit sink callsite map; deployment invocation separated | Bounded route map only; production invocation UNKNOWN |
| INT-A02 | Which exact permission applies to each action? | Permission catalogue identifier, grant/role/assignment and exact scope, separately from D05 action vocabulary | Not established for all actions |
| INT-A03 | What is the trusted actor for ToolBroker and workload-driven paths? | Stable principal/employee mapping and role/workload identity contract | Employee vs ToolBroker role ID unresolved |
| INT-A04 | Which reads must append before response? | Read-by-read typed append/ack/read-back/failure semantics and response suppression behavior | Eight read/list paths append after data read |
| INT-A05 | Which writes share one physical UoW with Foundation audit? | Per-operation connection identity, staged append capability, transaction owner and fault tests | Request create has a narrow staged-atomic branch; other paths not generalized |
| INT-A06 | What is the exact evidence scope resolver? | Canonical resolver for all nine Foundation evidence resource types or approved rejection rules | Unresolved; ancestry absent/indirect for some types |
| INT-A07 | How are content/metadata split commits and orphans resolved? | Stable evidence/operation identity, typed store receipt, UNKNOWN state, compensation and operator workflow | Current compensation behavior observed; full protocol not accepted |
| INT-A08 | What constitutes complete audit history? | Exact-event read, authoritative absence, snapshot/watermark, pagination and gap/duplicate checks | Not established by filtered list/history reads |
| INT-A09 | How is denial preserved if denial audit append fails? | Primary denial preserved and separate governed UNKNOWN/denial-gap path | D02/Architecture-Security open |
| INT-A10 | How are RFQ approval and external delivery separated? | Owner approval record, approved content version, recipient authority, distinct delivery producer/receipt | Approval handoff only; external delivery not evidenced |
| INT-A11 | What is the cross-store boundary for DB2-L participants? | Full Agent/Runtime store inventory, same-UoW proof or accepted outbox/reconciliation protocol | DB2-L #1358 OPEN |

## 9. Required acceptance evidence (not executed by this packet)

Before an implementation proposal can be accepted, the relevant authorities must settle the contract and the test suite must be tied to one exact final commit. At minimum:

- authorized same-Business positive path and wrong-Business negative path for each action;
- wrong/missing/stale/revoked employee assignment and workload principal cases;
- caller-supplied scope mismatch and resource ancestry mismatch;
- evidence targets for all supported resource types, including no-side-effect rejection for unresolved ancestry;
- append rejected, timeout/lost acknowledgement, commit success/lost receipt, outer rollback and process restart;
- duplicate same identity/same content and same identity/different content conflict;
- read response behavior when audit append is rejected or UNKNOWN;
- exact-event lookup, authoritative absence, paginated history, missing page, duplicate, gap and partial history;
- content-store write succeeds but metadata/audit fails; compensation succeeds/fails; orphan remains visible without automatic deletion;
- ToolBroker employee/role identity mismatch and no-blind-replay for uncertain tool invocation;
- RFQ submitted-for-approval is never interpreted as approved/dispatched/delivered.

No tests were run as part of this documentation packet.

## 10. Sequencing and ownership

1. D02/ Foundation: decide the exact action, actor, scope, permission, transaction and append/read-back contract. The existing EC-08 options packet remains unselected.
2. Architecture/Security: challenge exact-scope resolver, denial preservation, read-after-access ordering, cross-store failure domains and UNKNOWN recovery.
3. D01: define operator-visible UNKNOWN/orphan/quarantine handling only after D02 identifies the source states and authorized actions.
4. D04/D05: review source-record minimization, provenance, classification and handling; do not infer retention or transfer values.
5. DB2-L/#1358: complete the Agent/Runtime SQLite consumer and cross-store transaction inventory before any runtime persistence cutover.
6. Only after accepted gates: prepare a separately scoped implementation proposal and exact integrated test batch.

DEC-GROUP-003 changes the internal assurance model and means an external independent reviewer is not an internal delivery prerequisite for private project progress. It does not waive technical controls, Architecture/Security challenge, Owner-reserved approvals or the need to describe assurance accurately.

## 11. Gate status and non-claims

- W1 / #521: OPEN / BLOCKING W2.
- DB2-L / #1358: OPEN.
- W2–W7: NOT ACCEPTED.
- Production / #455: GATED.
- D03 provenance/jurisdiction: Owner-reserved.
- TIA field classifications: UNASSESSED.
- D02 EC-08 decision options: NO OPTION SELECTED / NOT ACCEPTED.
- No permission, role grant, Owner exception, resource exclusion, new event envelope, witness bridge, provider, credential, key, retention, export, deployment or production behavior is approved.
- No external RFQ dispatch, buyer/supplier outreach, offer acceptance or contract commitment is implemented or authorized by this packet.

**Validation:** documentation only. No application source, tests, schema, API, permission, provider, runtime or deployment files changed. No tests or CI acceptance are claimed.

---
End of packet.
