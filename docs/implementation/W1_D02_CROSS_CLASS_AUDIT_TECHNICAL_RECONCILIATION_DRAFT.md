# W1 D02 Cross-Class Audit Technical Reconciliation — Draft

**Document ID:** D02-W1-CROSS-CLASS-AUDIT-001  
**Prepared:** 2026-12-04  
**Status:** DRAFT — source-mapping and technical reconciliation plan; NOT an accepted technical contract  
**Baseline main SHA:** `b2a5dc03b3fc4cf8d1e28850fd92d39eb6bbd92b`  
**Issue:** #521  
**Policy basis:** D05-W1-EC01-001 through D05-W1-EC12-001, including supplemental D05-W1-EC03-002

> This document organizes D02 technical work after the D05 policy-class boundaries have been recorded. It does not accept a schema, API, provider, storage topology, witness bridge, recovery source, permission, retention rule, key custody, deployment or production operation. All mappings below are provisional until exact producer/call-site enumeration, tests and bounded cross-department reviews are complete.

## 1. Purpose and technical acceptance boundary

D02 is the technical custodian for source producer enumeration, versioned contracts, schema/adapter design, verifier integration and read-only reconciliation under DEC-W1-001. The current D02 EC-12 contract revision 1.1 remains a review-reconciliation draft, not an accepted cross-department technical contract. This document does not supersede that contract or close its A1–A10 findings.

The purpose is to:
1. map each D05-approved policy class to actual producers, source evidence objects and tests;
2. preserve distinct source streams and provenance;
3. identify actor/scope, transaction, append acknowledgement, idempotency and completeness requirements;
4. sequence the technical work so that unresolved dependencies remain explicit;
5. provide an evidence index for D01, D04, Architecture/Security and AD-040 review.

No runtime implementation is authorized by this draft.

## 2. Required producer mapping record

For every action value and every reachable producer/call site, D02 must record:

| Field | Required content |
|---|---|
| Policy class/action | Exact D05 event-class ID and exact action value; no broad wildcard assumption |
| Producer | Module, class, method, call site and reachable entry point |
| Source evidence | Exact stream/model/table/port and source-owned event identity |
| Actor provenance | Authenticated principal, employee, role, worker or SYSTEM identity as actually supplied; resolution and trust boundary |
| Resource/scope | Exact resource ID/type and Group/Company/Business scope binding |
| Outcome | Enumerated allowed/denied/not-found/failed/replay/unknown outcomes supported by source |
| Correlation/idempotency | Stable event ID, operation ID, attempt ID, task ID, reservation/case ID and supported correlation |
| Transaction boundary | Exact repositories/connections and whether mutation, source event and outbox commit atomically |
| Append boundary | Append request, typed acknowledgement, durable commit evidence, lost-ack resolution and source acknowledgement |
| Failure semantics | Before-effect, after-effect, partial, append rejected, acknowledgement unknown, provider unavailable and UNKNOWN handling |
| Retry/replay | Same-identity resolution, idempotency guarantees and prohibited blind retries |
| Completeness | Snapshot, high-water mark, expected count, cursor, gaps/duplicates, terminal proof and NOT_PROVABLE state |
| Minimization | Field allowlist; no raw secrets, payload bytes or unnecessary personal/commercial data |
| Tests | Exact test path/name, fault injected, assertions and limitations (in-memory/test-only vs durable adapter) |
| Review/closure | D01/D04/Architecture-Security/AD-040 conditions and exact closure evidence |

A module inventory or test name is not proof that every call site or outcome has been enumerated.

## 3. Cross-class source/evidence map — provisional

| Class | D05 boundary | Current source/evidence family | D02 technical focus and known blockers |
|---|---|---|---|
| EC-01 Identity, Authentication & Session | Workforce/workload authentication, sessions, external identity binding/state and workforce identity lifecycle | Foundation AuditEvent producers across trusted identity, session, external binding and workforce identity modules | Complete pre-service denial mapping; actor/principal/employee/worker binding; session and identity transitions; audit append rejection/lost-ack tests; ensure permission revocation stays EC-02 |
| EC-02 Access, Permission & Authority Changes | Permission grants/revokes, role-permission mappings, authority-rule lifecycle and authorization outcomes | Foundation AuditEvent from access control, scoped access and permission governance | Non-transactional scoped grant/revoke and direct authorization append paths; denial preservation; exact target/scope and Owner-only controls; no inference of unobserved temporary/emergency/bulk actions |
| EC-03 Approval, Decision & Reserved Authority | Approval requests/records, DecisionRecord, provider usage-overrun approval artifacts, catalog approval workflow and Company Factory Owner-decision preparation | Foundation approval/governance records plus separate catalog approval case/event stream and Company Factory Owner-decision artifact | Preserve ApprovalRecord vs DecisionRecord vs case events vs Owner-decision artifact; preparer/reviewer/CEO/director/Owner separation; exact package/case version/scope; shared transaction and append-failure tests; no activation inference |
| EC-04 Policy, Governance & Control Configuration | PolicyRecord, permission catalogue and Foundation SoD policy version lifecycle | Foundation governance, permission catalogue and SoD repositories | Enumerate valid/invalid transitions; preserve Owner-only activation/retirement and exact Owner approval; shared SQLite connection and evidence-integrity binding; latest-state semantics |
| EC-05 Evidence, Records & Audit-History Access | Evidence registration/integrity, metadata access, verification access and audit-history access | Foundation AuditEvent plus separate EvidenceContentStore and metadata repository | Exact-scope authorization is unresolved in inspected registration path; uploader-or-Owner access model requires challenge; content-first write vs metadata/audit commit; compensation/orphan; read-after-access append failure; history completeness is not proved |
| EC-06 Registry Record Creation & Owner-Authorized Structural Writes | Bounded registry create and Owner write for group/company/business/legal_entity/department/employee/role/reporting_relationship | Foundation AuditEvent: `registry.create.*` with SYSTEM actor plus separate `registry.owner_write.*` for Owner wrappers | Preserve SYSTEM vs enrolled Owner actor; scope and parent binding; assignment deferred; principal_identity remains EC-01; extend atomic rollback/append/lost-ack tests to all resource families |
| EC-07 Workflow, Task & Operational Output | Task-package binding proposal/review/read/list; task output submit/replay/review; Company Factory provision/workforce-fit/workforce-preparation | Foundation AuditEvent for task binding and Company Factory; injected `TaskOutputAuditSink` protocol for output | Concrete configured TaskOutputAuditSink not identified; verify task binding shared transaction; output idempotency/replay and reviewer separation; Company Factory events do not imply workforce assignment or launch |
| EC-08 TIA Commercial Process & Tool Activity | Exact TIA intake/discovery/evidence/verification/RFQ submission/offer/analysis/risk/report actions and `tia.tool.invoke` | TIA application Foundation AuditEvent plus separate FoundationRegistryToolAuditSink for ToolBroker invocation | TIA application uses employee ID while ToolBroker uses role ID; read event append can occur after read; adapter side effects may not be atomic with local transaction; `tia.rfq.dispatch` is EC-03 approval action, not external dispatch |
| EC-09 Provider, Model & Usage Accounting | Exact provider reconciliation, provider usage and model usage lifecycle actions | Three distinct source SQLite outboxes relayed to Foundation AuditEvent | ReconciliationAuditSink remains Protocol for pre/decision/inspect calls; production actor resolver not established; prove source state/outbox atomicity, deterministic append-or-confirm, ack ordering, metering and no-blind-retry |
| EC-10 Group Tool Execution & Witness Proof | PreparedGroupToolAuditEvent outcomes, witness PREPARED/COMMITTED, local outbox states, hash chain, separate anchor/history proof | Separate Group Tool SQLite event/hash/outbox, AuditAppendWitnessStore and AuditAnchorStore ports | No production witness/anchor adapters selected; current witness port lacks authenticated full committed-history enumeration and cryptographic receipt verification; history-proof module not integrated; legacy unwitnessed append path must not be used |
| EC-11 Recovery, Reconciliation & Evidence-Completeness Proof | Group Tool RecoveryRecord/manifest/pages/receipt/checkpoint, witness reconciliation and append-blocked restore assessment | Provider-neutral AuditRecoverySource Protocol and pure reference verifiers/readers | No concrete independent durable recovery source; tests use deterministic fake; Foundation and Secret recovery coverage UNKNOWN/NOT_PROVABLE; signed DURABLE receipt is source assertion; restore never unblocks append |
| EC-12 Secret Access & Credential Material Lifecycle Audit | Secret staging/write/activate/read/list/retire and exact denial/outcome boundaries | SecretAccessAuditEvent/SecretAuditPort, TIA gateway pre-service denials and Foundation authorization denials remain distinct | D02 contract r1.1 A1–A10 open; durable intent/idempotency, denial-preserving append failure, actor/scope, provider outcome, historical-read and failure-domain proof; no fabricated Secret event for pre-service rejection |

## 4. Mandatory source-stream boundaries

The technical contract must not collapse these evidence streams:

### 4.1 Foundation AuditEvent
Foundation-owned events for identity, access, approval, governance, evidence, registry and TIA application/relay producers. A Foundation append does not prove Group Tool witness or independent recovery-source acknowledgement.

### 4.2 Group Tool PreparedGroupToolAuditEvent
Separate payload-minimized local hash-chain and outbox stream. It requires its own Foundation-authorized append-witness lifecycle. It is not a Foundation AuditEvent or TIA `tia.tool.invoke`.

### 4.3 SecretAccessAuditEvent
Separate SecretAccessService event stream and SecretAuditPort. A TIA gateway or Foundation denial before SecretAccessService is not a SecretAccessAuditEvent. No automatic conversion/bridge is approved.

### 4.4 Source outboxes and Foundation relay copies
Provider reconciliation, provider usage and model usage retain separate source event IDs, state, outbox identity and relay acknowledgement. A relay copy is correlated transport evidence, not a second logical usage event and not an independent store.

### 4.5 Witness/anchor and recovery evidence
Witness intent/receipt, chain anchor, witness history manifest, recovery record, recovery manifest, recovery write receipt and recovery checkpoint are distinct proof objects. Hash/digest/receipt does not substitute for full event metadata or prove physical durability without the relevant independently verified contract.

## 5. Cross-class technical invariants to reconcile

1. **Identity:** actor identity is source-specific. D02 must preserve role, employee, principal, worker and SYSTEM IDs as distinct values and prove trusted bindings; do not normalize away provenance.
2. **Scope:** every source must bind the exact Group/Company/Business target. Missing or ambiguous scope is UNKNOWN or denied, not inferred from a display name or caller payload.
3. **Stable identity:** mutation and external-attempt flows require stable operation/event/attempt/idempotency identity before side effects where applicable.
4. **Append acknowledgement:** define COMMITTED/REJECTED/UNKNOWN (or source-specific equivalent) and bind receipt to exact event ID, stream, sequence and contract version. A lost response after possible commit is UNKNOWN until exact same-identity resolution.
5. **No blind retry:** if an external/provider/tool effect may have occurred, do not automatically repeat a mutation, dispatch or settlement under a new identity.
6. **Denial preservation:** an audit append failure must never turn a denied authorization into allow. Preserve denial and route a separate operational exception/alert without fabricating a different source event.
7. **No false completeness:** incomplete producer mapping, filtered history, missing page, duplicate, gap, stale cursor, missing terminal proof or unverified source receipt is UNKNOWN / NOT_PROVABLE.
8. **No false cross-stream equivalence:** correlation does not mean merge, double-count or imply that one stream witnesses/recoveries another.
9. **Minimization:** no secret bytes, plaintext credentials, tokens, private keys, raw provider/tool payloads, document content or unnecessary employee/commercial details in audit metadata.
10. **Reference vs production:** in-memory adapters, test fakes, SQLite reference stores and green CI do not prove independent durability, retention, administrative separation, recovery or production readiness.

## 6. D02 closure sequence

### Gate A — producer inventory
- Reconcile D05 exact action values with every reachable source call site.
- Search dynamic action templates, alternate APIs, internal service paths and pre-service denial boundaries.
- Record unsupported/proposed values as OPEN; do not fabricate producer coverage.

### Gate B — actor, scope and event identity
- Prove trusted actor and exact scope binding for each producer.
- Specify stable event/operation/attempt IDs and source correlation.
- Preserve source-specific identity and stream provenance.

### Gate C — transaction, append and failure semantics
- For every producer, document transaction connection(s), external side effects, outbox insert, append request, acknowledgement and source acknowledgement.
- Fault-inject append rejection, lost ack, commit ambiguity, compensation failure, restart and duplicate/conflicting event IDs.
- Record UNKNOWN and prohibit blind retry.

### Gate D — enumeration and proof completeness
- For every read/history/reconciliation path, prove snapshot, high-water, expected count, cursor, order, gap/duplicate detection and terminal completeness.
- For witness/recovery, prove authenticated receipts, full committed-history enumeration, trusted checkpoints and independent failure domains.
- Keep Foundation and Secret recovery UNKNOWN until separate mappings are accepted.

### Gate E — minimization, records and operations
- Field-level allowlist and redaction tests.
- D01 handling for UNKNOWN/quarantine/incident and recovery coordination.
- D04 provenance, records lifecycle, historical access and minimization review.
- Architecture/Security failure-domain, key, administrator and scope review.

### Gate F — Owner-led internal verification and acceptance
- Complete source review, adversarial analysis, fault-test design/execution, integration checks, evidence reconciliation and explicit internal disposition for every material condition.
- Owner retains final approval and all reserved decisions. Do not claim independent certification or substitute the assistant's review for an external independent assessment.
- Under DEC-GROUP-003, appointment of AD-040 or another external independent reviewer is not an internal W1 delivery or D02 acceptance prerequisite; external independent assessment is deferred until Owner separately decides to explore commercialization.
- Production gates remain separately controlled by Owner/CEO reserved authority.

## 7. Open blockers that must not be silently closed

| ID | Area | Current blocker | Minimum closure evidence |
|---|---|---|---|
| D02-X-01 | EC-01/02 | Full producer/outcome and denial mapping plus failure tests | Source-call-site inventory and fault tests across every producer/outcome |
| D02-X-02 | EC-03/04 | Cross-record approval, authority, version and transaction binding | Exact case/record/scope/version tests and append-failure/rollback evidence |
| D02-X-03 | EC-05 | Exact-scope evidence registration authorization and content/metadata split-commit ambiguity | Negative cross-scope tests, append/compensation fault tests and attributable access-history proof |
| D02-X-04 | EC-06 | SYSTEM vs Owner actor provenance and resource-family atomicity | Producer/actor map and fault tests for every included resource type |
| D02-X-05 | EC-07 | Concrete TaskOutputAuditSink not established | Configured adapter/source path, durable stream contract, ack and fault tests |
| D02-X-06 | EC-08 | Employee vs role actor mapping; post-read append and external side-effect ambiguity | Trusted actor binding, read append failure tests and adapter effect/retry matrix |
| D02-X-07 | EC-09 | ReconciliationAuditSink Protocol-only and production actor resolver unresolved | Concrete configured sink/resolver and source/outbox/relay conformance tests |
| D02-X-08 | EC-10 | No production witness/anchor adapter; no authenticated full history/receipt proof | Independent adapter, trusted receipt verification, complete history, anti-rollback and restore tests |
| D02-X-09 | EC-11 | No independent recovery-source adapter; Foundation/Secret coverage unknown | Concrete independent source, full read-back/manifest proof, separate Foundation/Secret mapping decisions |
| D02-X-10 | EC-12 | D02 v1.1 A1–A10 remain open; source/assessment evidence exists but no separate exact EC-12 producer matrix has been filed in this draft | Exact source/action/outcome/actor/scope/identity/transaction/ack map and bounded fault evidence; Owner-led internal verification |
| D02-X-11 | Cross-stream | No approved Foundation/Group Tool/Secret bridge or common completeness model | Separate versioned mapping contract, source completeness evidence and D05/Architecture/Security/AD-040 review |

## 8. Required downstream reviews and Owner-led verification

- **D01:** operational handling for UNKNOWN, quarantine, no-blind-retry, incidents, outbox/reconciliation, recovery execution separation and runbooks. No invented service thresholds.
- **D04:** provenance, records lifecycle, historical access, export, retention/legal hold/deletion advice and metadata minimization. No unapproved durations or deletion rules.
- **Architecture/Security:** actor/scope trust boundaries, independent failure domains, provider/administrator/key controls, witness/anchor/recovery integration and redaction.
- **Owner-led internal verification:** exact source review, adversarial analysis, test design/execution, integration checks, evidence reconciliation and explicit closure disposition are required. DEC-GROUP-003 means external AD-040 appointment is not an internal W1 delivery prerequisite; no independent certification is claimed.
- **Owner/CEO:** reserved provider/cost, permissions, credentials/key custody, retention, legal hold/deletion, restore/cutover and production decisions remain reserved.

## 9. Explicit non-authorization

This draft does not authorize:
- runtime schema/API/event-envelope changes or adapters;
- any provider, database, object store, witness, anchor, recovery source or key-management selection;
- production credentials, key custody, permission changes or new roles;
- retention values, legal hold, deletion or archival policy;
- external outreach, RFQ dispatch, procurement, spending, paid provider usage or contracts;
- replay, restore execution, append unblocking, deployment, cutover or production launch.

## 10. Current status

D05 policy-class boundaries EC-01–EC-12 are recorded with conditions. That is policy classification only. D02 cross-class technical reconciliation is this draft and remains unaccepted. Bounded D01/D04/Architecture-Security reviews are source-specific and must not be transferred between classes. EC-12 D01/D04 are ACCEPT-WITH-CONDITIONS and Architecture/Security is REVIEWED-WITH-BLOCKERS; its D02 v1.1 contract remains a review-reconciliation draft with A1–A10 conditions. Owner-led internal verification remains required. Under DEC-GROUP-003, AD-040 appointment is not an internal delivery gate and no independent certification is claimed. The three mandatory production gates remain unmet. W1/#521 and Phase 6 remain open.



## 11. Owner-decision supersession and cross-class integration update — 2026-12-07

The cross-class integration reconciliation is recorded in `W1_D02_CROSS_CLASS_INTEGRATION_RECONCILIATION_EC01_EC12_2026-12-07.md`. It identifies EC-08 and EC-09 as the two classes without dedicated exact D02 source maps on the current branch, and groups the remaining cross-class blockers around actor/scope provenance, source/operation identity, boundary-specific acknowledgement, denial preservation, complete enumeration and incident/notification creation.

**DEC-GROUP-003 correction:** Earlier text in this draft describing AD-040 external independent assurance or reviewer appointment as a mandatory internal delivery/acceptance gate is superseded by the explicit Owner-approved DEC-GROUP-003 in `docs/governance/DECISION_REGISTER.md`. Internal development, W0–W7 progress, technical acceptance and operational learning do not depend on an external company, third-party assessor, independent human reviewer or separate assurance agent. The assistant performs documented source review, adversarial analysis, test design/execution, integration checks and evidence preparation; Owner retains final approval and reserved authority. No independent certification is claimed. External independent assessment is deferred until the Owner separately decides to explore commercialization.

This correction does not waive internal verification, tests, evidence, security, failure-domain separation, exact-scope authorization, durable recovery, Owner-reserved decisions or production gates. AD-040 may remain a documented assurance scope/reference; its reviewer appointment is not a W1/D02 internal delivery prerequisite. Conflicting wording in §§6, 7, 8 or 10 must be read subject to this Owner decision.

Commercial throughput guardrail: DEC-GROUP-004 and DEC-TIA-DATA-001 establish Group-wide sharing/reuse of permitted commercial knowledge by authorized Agents without routine per-record approval. Audit-witness eligibility and historical proof completeness are not access-control rules and must not obstruct ordinary authorized research, reads, comparison, analysis or coordination. Historical audit-log read/export remains separately governed. No additional internal silo or repeated approval is introduced by this D02 draft.

No runtime implementation or production authorization follows from this update.

## 12. Cross-class denial-preservation source reconciliation — 2026-12-07

Added `W1_D02_CROSS_CLASS_DENIAL_PRESERVATION_SOURCE_RECONCILIATION_2026-12-07.md`.

- Reconciled exact EC-01 FoundationApplication human/workload authentication and RequestAuthenticationGuard denial paths; append exceptions can replace AuthenticationError/AccessDeniedError. Workload replay-marker consumption remains a separate earlier commit and is not undone by preserving denial.
- Reconciled EC-02 legacy AccessController and structured ScopedAccessMixin authorization branches. Denied paths append inline before raising; append failure can replace AccessDeniedError. Missing/inconsistent target paths preserve RecordNotFoundError semantics rather than being relabelled as denied. Allowed-path append failure is a separate issue.
- Reconciled EC-12 SecretAccessService `_authorize`; SecretAuditPort failure can replace AccessDeniedError. TIA gateway local checks and Foundation denial occur before SecretAccessService and must not be fabricated as SecretAccessAuditEvent. Local TIA denial source coverage remains UNKNOWN / NOT_PROVABLE.
- Separated decision result from evidence append result and external/provider effect ambiguity. A denied result remains denied; NOT_FOUND remains NOT_FOUND; an already-possible external effect with uncertain terminal evidence is UNKNOWN. This is a semantic proposal, not an accepted shared enum/API.
- Mapped D01 EC-12 requirement for a separate bounded operational exception and its own unavailable/unknown behavior. No single concrete production exception channel is established by reviewed source. Reuse existing governed incident/notification capabilities only where exact authorized composition and acknowledgement are proven; do not create a parallel queue.
- Added a per-source fault matrix for human/workload authentication, request boundary, legacy/scoped authorization, SecretAccess and D01 exception channel. Existing test inventories show relevant behavior tests, but exact append-failure fault coverage was not located in bounded searches and no tests were executed.
- Reaffirmed DEC-GROUP-003: Owner-led internal verification is required; AD-040/external reviewer appointment is not an internal W1/D02 gate. No independent certification is claimed.

No runtime/schema/API/common sink/exception queue/permission/provider/key/retention/bridge/history-export/replay/restore/deployment/production change. D02 remains DRAFT / unaccepted; W1/#521 OPEN / BLOCKING W2.
