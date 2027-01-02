# W1 D05 Event-Class Disposition & Review Matrix

**Document type:** D05 decision worksheet — review draft, not an approved policy  
**Policy steward:** D05 Legal & Governance  
**Technical custodian:** D02 Technology & AI Systems  
**Operational workflow owner:** D01 Operations & Organizational Management  
**Records lifecycle consultation:** D04 Learning, Development & Knowledge Management  
**Independent assurance:** AD-040  
**Decision basis:** DEC-W1-001 (responsibility allocation) and DEC-AUTH-001 (Owner-delegated interim departmental decision authority)  
**Review date:** 2026-12-04  
**Related proposal:** `W1_D05_PROPOSED_AUDIT_EVENT_CLASS_CATALOGUE.md`  
**Related bounded evidence:** `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md`

> **Decision status (reconciled 2026-12-05):** D05 dispositions are recorded for all twelve classes EC-01 through EC-12 in D05-W1-EC01-001 through D05-W1-EC12-001, including supplemental EC-03 decision D05-W1-EC03-002. EC-06 and EC-11 revise the proposed class labels/boundaries; all other recorded class decisions are approved with their stated conditions. This worksheet is a decision summary, not an approval of a shared schema, permissions, retention values, provider selection, production operation or phase acceptance.

## 1. How to use this worksheet

D05 should record one disposition for every candidate class:

- **Approve** — approve the policy-class boundary and control objective, subject to any stated conditions.
- **Revise** — return a revised boundary/objective and identify the required change.
- **Reject** — reject the candidate as a policy class and explain whether its source events belong elsewhere or remain outside this catalogue.
- **Defer** — retain as unresolved pending named evidence, legal/compliance input or another decision.

A disposition must include the decision date, accountable decision-maker, rationale, source references, conditions, and any reserved Owner/CEO approval required. A blank decision field means **no decision**; it must never be interpreted as approval.

The producer/action examples below are bounded implementation observations from inspected paths. They are not a complete repository census, policy classifications or a guarantee of event coverage.

## 2. Class-by-class disposition matrix

| Proposed class | Source families / observed implementation evidence | Candidate control objective (not mandatory yet) | D05 questions to resolve | D05 disposition |
|---|---|---|---|---|
| **W1-EC-01 Identity, Authentication & Session** | Foundation producers in application, request-boundary and workforce-identity paths; `identity.*`, `identity_session.*`, `external_identity.*` | Preserve attributable authentication outcomes, identity lifecycle and session-revocation evidence, including denied and failed outcomes | Exact producer/denial enumeration, actor/scope mapping, audit-append fault evidence and credential/session-secret minimization remain D02/Architecture-Security follow-through conditions | **APPROVED WITH CONDITIONS — D05-W1-EC01-001 (2026-12-04), supplemented by D05-W1-EC01-002 (2026-12-09)**. Exact `request.authentication_boundary.denied` is EC-01 / WITNESS_REQUIRED for future implementation only. `access.revoke.identity_lifecycle` remains EC-02 and may be correlated, not merged/double-counted. D02 append/identity semantics, D04 minimization, D01, Architecture-Security and AD-040 conditions remain open. |
| **W1-EC-02 Access, Permission & Authority Changes** | `access.grant/revoke`, `permission.grant/revoke`, `role_permission.grant/revoke`, `authority_rule.create/transition`, system-only `authorization.denial_gap.record` on `authorization_denial_gap`; authorization allow/deny/not-found outcomes from `require` and `require_scope`; identity-lifecycle permission-grant revocation | Preserve attributable permission/authority changes and authorization decisions, bound to actor, target, permission, exact scope and outcome | Which read/list events belong in the audit record? How are temporary, emergency, privileged and bulk changes enumerated? How are authorization outcomes separated from approval records and business actions? | **APPROVED WITH CONDITIONS — D05-W1-EC02-001 (2026-12-04), supplemented by D05-W1-EC02-002 (2026-12-13)**. The denial-gap operation is FOUNDATION_ONLY and creates only a minimized Operations pointer record; no user permission or AuditEvent. `permission_catalog.*` deferred to EC-04; approval requests/records remain EC-03. |
| **W1-EC-03 Approval, Decision & Reserved Authority** | `approval_request.*`, approved `approval.record`, `decision.create/transition`, provider-usage-overrun artifacts; catalog approval case/event workflow; `company_factory.owner_decision.create` | Preserve separate but correlated approval request, review, final decision, catalog approval case/event and Owner-decision preparation evidence | How are catalog case events separated from Foundation audit mirrors? How are preparer/reviewer/CEO/director roles, versions, scope and Owner-decision request linkage proved? | **APPROVED WITH CONDITIONS — D05-W1-EC03-001 and supplemental D05-W1-EC03-002 (2026-12-04)**. Catalog approval does not activate packages or create work. |
| **W1-EC-04 Policy, Governance & Control Configuration** | `policy.create/transition`, `permission_catalog.create/transition`, `foundation.sod_policy.create_draft/approve` | Preserve attributable versioned policy/control configuration lifecycle, Owner approval binding, exact scope and status transitions | Which other configuration families belong here? How are versions, latest-state semantics, exceptions, activation and retirement controlled? | **APPROVED WITH CONDITIONS — D05-W1-EC04-001 (2026-12-04)**. Grants/mappings/authority rules remain EC-02; ApprovalRecord and DecisionRecord remain EC-03; catalog approval cases are separately classified under EC-03 by D05-W1-EC03-002. |
| **W1-EC-05 Evidence, Records & Audit-History Access** | `evidence.register`, `evidence.integrity_check`, `evidence.metadata_read`, `evidence.integrity_verify`, `audit_history.read`, exact D03 action `research.source.coverage.read` on `research_source_coverage_collection`; bounded Foundation evidence/application producers | Preserve attributable evidence registration/integrity activity and access attempts to metadata, verification and audit history; preserve source provenance and integrity context | What exact-scope authorization is required? How are content/metadata commit ambiguity, orphan objects, audit append failures and incomplete history represented? Which future export/download producers exist (if any)? | **APPROVED WITH CONDITIONS — D05-W1-EC05-001 (2026-12-04); exact supplemental action D05-W1-EC05-002 (2026-12-13)**. The D03 coverage read is FOUNDATION_ONLY under existing `research.read`; no new permission, assertion write, download/export or production activation approved. |
| **W1-EC-06 Registry Record Creation & Owner-Authorized Structural Writes** | `registry.create.{resource_type}` and `registry.owner_write.{resource_type}` for group, company, business, legal_entity, department, employee, role and reporting_relationship | Preserve system-level record creation separately from enrolled-Owner-attributed structural writes, with resource identity and scope | How are SYSTEM and Owner actors distinguished? How are atomicity and lost acknowledgements proved? Assignment is deferred; principal_identity and external identity remain EC-01 | **APPROVED WITH CONDITIONS — D05-W1-EC06-001 (2026-12-04)**. Assignment deferred; no ownership-transfer/update/delete scope approved. |
| **W1-EC-07 Workflow, Task & Operational Output** | `venture.task_binding.proposed/reviewed/read/list`; `output.submit/submit.replay/review_queue.read/review.accepted/rejected`; `company_factory.provision/workforce_fit.assess/workforce_preparation.create` | Trace task-package binding proposals/reviews, evidence-backed task output submission/replay/review and Company Factory operational preparation/provisioning outcomes | What is the concrete durable TaskOutputAuditSink? How are task-binding audit transactions, output idempotency/replay, reviewer separation and Company Factory no-side-effect boundaries proven? | **APPROVED WITH CONDITIONS — D05-W1-EC07-001 (2026-12-04)**. Catalog approvals and Company Factory Owner-decision creation remain EC-03; registry events remain EC-06. |
| **W1-EC-08 TIA Commercial Process & Tool Activity** | `tia.request.create/read`, `tia.counterparty.create/read`, `tia.evidence.add`, `tia.evidence.add.website_inspection`, `tia.discovery.run`, `tia.website.inspect`, `tia.verification.record`, `tia.rfq.create/read/submit_for_approval`, `tia.offer.receive/read`, `tia.analysis.run`, `tia.risk.review`, `tia.report.generate`, `tia.tool.invoke`, `tia.intake.payload_mapping.create` (resource `tia_intake_payload_mapping_set`; delegated exact-action amendment 2026-12-26), `tia.research.project.link` (resource `tia_d03_research_project_link`; delegated exact-action amendment 2026-12-29), `tia.evidence.assess` (resource `claim_assessment`; delegated exact-action amendment 2026-12-29), `tia.evidence.d03_receipt_binding.list` (resource `tia_d03_receipt_binding_collection`; delegated exact-action amendment 2026-12-29), `tia.research.search_disclosure.prepare` (resource `search_disclosure_approval`; exact-action amendment 2027-01-02), `tia.offer.evidence.map` (resource `offer_fact_evidence_link`), `tia.offer.evidence_mappings.read` (resource `supplier_offer`), `tia.offer.evidence.coverage.read` (resource `supplier_offer`), `tia.analysis.input.evidence.map` (resource `analysis_input_evidence_link`; all exact-action amendment 2027-01-02) | Preserve attributable commercial-process history from request/counterparty intake through discovery, evidence/verification, RFQ submission for approval, offer intake, analysis, risk review, reporting and TIA tool invocation | How are employee/role actors bound? How are post-read audit failures, external side effects and tool terminal append ambiguity represented? `tia.rfq.dispatch` is EC-03 approval basis, not actual dispatch | **APPROVED WITH CONDITIONS — D05-W1-EC08-001 (2026-12-04), supplemented by D05-W1-FND062-001 through -008**. No external dispatch/outreach or offer acceptance approved. |
| **W1-EC-09 Provider, Model & Usage Accounting** | `tia.provider_reconciliation.settle_confirmed_result/release_confirmed_not_executed/owner_approved_usage_overrun`; `tia.provider_usage.reservation_recorded/settled/released_before_invocation`; `tia.model_usage.reservation_created/released_before_invocation/invocation_counted/invocation_outcome_uncertain` | Preserve source-outbox delivery, provider usage metering/settlement, model invocation accounting and coordinated reconciliation outcomes | How are role/worker actors resolved? Are source mutations and outbox rows atomic? How are append-before-ack retries, conflicting event IDs, incomplete reads and ambiguous terminal states handled? | **APPROVED WITH CONDITIONS — D05-W1-EC09-001 (2026-12-04)**. No paid provider usage or spending approved. |
| **W1-EC-10 Group Tool Execution & Witness Proof** | `PreparedGroupToolAuditEvent` outcomes started/completed/idempotent_replay/failed/outcome_unknown; witness PREPARED/COMMITTED; local outbox PENDING_WITNESS/WITNESSED/LOCAL_COMMITTED/COMPLETED; separate chain-anchor and witness-history proof records | Preserve ordered, payload-minimized Group Tool execution evidence, per-event witness intent/receipt, hash-chain integrity and distinct chain-anchor/history proof | Is there a production witness/anchor adapter, authenticated receipt and complete committed-history proof? Is history-proof module integrated? Are local legacy unwitnessed paths excluded? | **APPROVED WITH CONDITIONS — D05-W1-EC10-001 (2026-12-04)**. No production witness/anchor provider or trust root approved. |
| **W1-EC-11 Recovery, Reconciliation & Evidence-Completeness Proof** | Group Tool RecoveryRecord, signed RecoveryManifest/pages, RecoveryWriteReceipt, monotonic RecoveryCheckpoint, VerifiedRecovery, recovery/witness reconciliation and append-blocked restore/write-resolution states | Preserve independently verifiable payload-free recovery records, ordered completeness, durable-write assertion, checkpoint lineage and fail-closed restore classifications | Is there a concrete independent AuditRecoverySource? Are Foundation/Secret source mappings complete? Are witness history, trusted keys and receipts independently verified? Does VERIFIED_MATCH still keep append blocked? | **APPROVED WITH CONDITIONS — D05-W1-EC11-001 (2026-12-04)**. Group Tool only; Foundation and Secret recovery coverage UNKNOWN / NOT_PROVABLE. |
| **W1-EC-12 Secret Access & Credential Material Lifecycle Audit** | Separate `SecretAccessAuditEvent` and `SecretAuditPort`; TIA gateway, Foundation authorization and SecretAccessService boundaries; see D05-W1-EC12-001 | Preserve metadata-only traceability of successful and denied secret operations, provider/audit failures and uncertain outcomes; prohibit secret bytes in audit evidence | D05 decision covers standalone class boundary, source-of-record mapping, outcome coverage, minimization, independent durable anchor and fail-closed policy | **APPROVED by D05 — D05-W1-EC12-001 (2026-12-04)**. D02 technical contract and independent reviews remain required |

## 3. Cross-class policy decisions required from D05

D05 should decide each item below or explicitly mark it **deferred** with an owner and evidence needed. This worksheet intentionally does not choose values.

| Decision area | Question for D05 | Required record |
|---|---|---|
| Policy scope | Which event families are governed audit evidence, which are operational telemetry, and which are out of scope? | Scope rule and rationale |
| Class mapping | Are the 12 proposed boundaries accepted, merged, split, renamed or rejected? | Per-class disposition and version |
| Outcome coverage | Which success, denial, failure, replay, timeout and outcome-unknown cases must be retained? | Outcome inclusion matrix |
| Attribution | Which actor, target/resource, business/entity scope, correlation and decision references are required? | Minimum attribution rule |
| Evidence authority | Which source is authoritative for each class, and when is a separate witness required, optional, not applicable or unresolved? | Source/evidence-path decision and rationale |
| Sensitivity and minimization | Which metadata may be recorded, and which payloads/secrets/commercial data must be excluded or redacted? | Data-handling constraints; no classification level preselected |
| Records lifecycle | What legal/compliance questions affect retention, access, legal hold, deletion and disposal? | D05 constraints for D04/D02 review; no period selected here |
| Exceptions and completeness | How should unavailable sources, partial history, conflicting records and unknown outcomes be treated? | Explicit UNKNOWN / NOT_PROVABLE and escalation policy |
| Monitoring and operations | What acknowledgement, quarantine, incident, escalation and review expectations are required? | D01 operational requirements |
| Assurance | What evidence and independent test method will demonstrate that the control works? | AD-040 assurance criteria and independence safeguards |
| Reserved authority | Which policy/risk decisions require Owner/CEO approval under the authority framework? | Approval reference; no delegated authority inferred |

## 4. Source and authority boundaries

### Source-derived requirements

- **TIA Master Project Spec:** Evidence First; preserve source, collection date, confidence and verification; maintain decision/change history; obtain human approval before binding financial, legal or commercial actions.
- **AI Group Organizational & Leadership Manual:** D05 maintains governance policies, authority/approval framework, preliminary legal/regulatory risk and compliance review, and decision/approval records. Reserved Owner/CEO decisions remain reserved; important approvals and decisions must be recorded for review. D05 does not replace licensed legal counsel or make final legal decisions.
- **Architecture Master Register:** AD-003 covers data ownership/provenance/lifecycle; AD-016 risk and internal control; AD-038 document/content/records lifecycle; AD-040 independent audit and assurance; AD-073 shared services.
- **Implementation Master Blueprint:** common event identity/correlation/entity/business/time/source/type/schema-version fields; idempotency, bounded retry, dead-letter, acknowledgement, ordering where needed, transactional outbox where needed, controlled replay and audit log. These are design requirements, not proof that the current Foundation event envelope implements all fields.

### Responsibility sequence

1. **D05:** disposition the candidate classes and draft control objectives; record legal/compliance questions and reserved approvals.
2. **D02:** after D05 policy disposition, validate producer/action mappings, complete call-site enumeration and propose versioned technical contracts. No schema implementation is authorized by this worksheet.
3. **D01:** define operational acknowledgement, quarantine, incident, retry/replay coordination and escalation states without granting new permissions.
4. **D04 with D05/D02:** review records lifecycle and legal/technical constraints; do not select retention periods in this worksheet.
5. **Architecture/Security:** review the combined policy/technical contracts as required by the project gates.
6. **AD-040:** independently assess control design and evidence, with reviewer personnel/reporting separated from policy authors, implementers and operators.
7. **Owner/CEO:** decide matters reserved under the authority framework.

## 5. Explicit non-decisions

This worksheet does **not**:

- approve or finalize any class ID, class name, class boundary or control objective;
- establish complete repository-wide event coverage or a complete dynamic-action registry;
- assign severity, sensitivity, mandatory witness coverage or exception status;
- set retention periods, deletion rules, legal holds or records-storage providers;
- authorize schema/API changes, Foundation-to-witness bridging, a reconciler or runtime integration;
- grant permissions or authorize replay, restore, append release, credentials, key custody or deployment;
- certify independent durability, complete Foundation history enumeration, W1 acceptance or production readiness;
- change GAP-06/GAP-07, W1/#521, Phase 6/#455, Group W7 or TIA-after-W7 sequencing.

**Requested D05 output:** maintain the authoritative per-class decision records and disposition crosswalk for every row in §2 and every cross-class decision in §3, including rationale, source references, conditions and any reserved approval. The twelve class-level dispositions are recorded in D05-W1-EC01-001 through D05-W1-EC12-001 (with supplemental D05-W1-EC03-002); this does not close their downstream D02, D01, D04, Architecture/Security or AD-040 conditions.


## 6. Recorded D05 disposition — W1-EC-12

D05 decision record [D05-W1-EC12-001](W1_D05_EC12_SECRET_AUDIT_DECISION.md) approves EC-12 as a standalone **Secret Access & Credential Material Lifecycle Audit** class. The decision defines source-of-record boundaries for TIA-local, Foundation authorization and SecretAccessService events; required allowed/denied/not-found/provider/audit-failure/unknown outcomes; metadata minimization; an independently administered durable audit anchor before production; and fail-closed treatment for new sensitive operations when required audit evidence cannot be durably acknowledged.

This is a policy disposition for EC-12 only. The other class dispositions are recorded in their respective D05 decision records; this paragraph does not restate or supersede them. It does not approve schema/runtime implementation, provider selection, permissions, retention values, credentials/key custody, replay/restore or production activation. D02, D01, D04, Architecture/Security and AD-040 must complete their assigned downstream work.


## 7. Recorded D05 disposition — W1-EC-01

D05 decision record [D05-W1-EC01-001](W1_D05_EC01_IDENTITY_AUDIT_DECISION.md) approves W1-EC-01 Identity, Authentication & Session as a standalone policy class, with conditions. The class covers workforce/workload authentication outcomes, identity-session lifecycle and inventory access, external identity binding/state, and workforce principal identity lifecycle. The linked `access.revoke.identity_lifecycle` permission-grant event remains in the pending EC-02 boundary and may be correlated, not merged or double-counted.

The disposition is policy-boundary only. D02 producer/denial enumeration, audit-append fault tests, actor/scope mapping and minimization; D01 operational handling; D04 records advice; Architecture/Security review; and AD-040 independent assurance remain required. No schema, witness, retention, permissions or production implementation is approved.


## 8. Recorded D05 disposition — W1-EC-05

D05 decision record [D05-W1-EC05-001](W1_D05_EC05_EVIDENCE_RECORDS_AUDIT_HISTORY_DECISION.md) approves EC-05 as a standalone policy-class boundary with conditions. The bounded Foundation actions are evidence registration, integrity-check result, evidence metadata access, integrity-verification access and audit-history access. Approval/decision evidence (EC-03), policy configuration (EC-04), Group Tool witness (EC-10), recovery/completeness (EC-11) and SecretAccessAuditEvent (EC-12) remain separate.

The decision records a material technical blocker for D02 and Architecture/Security: the inspected evidence registration facade establishes a trusted employee identity and target existence, but the inspected service path does not itself establish exact-scope authorization. Uploader-or-Owner checks for metadata and integrity verification are not, by themselves, proof of a complete governed scope-authorization model. Cross-scope negative tests, append-failure/UNKNOWN handling, content/metadata compensation and history-completeness proof remain required. This disposition does not grant access, approve download/export, or certify complete/independently durable history. D01, D02, D04, Architecture/Security and AD-040 reviews remain required.


## 9. Recorded D05 disposition — W1-EC-06

D05 decision record [D05-W1-EC06-001](W1_D05_EC06_REGISTRY_RECORD_CREATION_DECISION.md) revises the proposed class name to **Registry Record Creation & Owner-Authorized Structural Writes** and approves a bounded boundary with conditions. Included resource types: group, company, business, legal_entity, department, employee, role and reporting_relationship. The dynamic action templates are `registry.create.{resource_type}` and `registry.owner_write.{resource_type}`.

The source emits separate provenance: `registry.create.*` uses actor SYSTEM; Owner wrappers append a distinct `registry.owner_write.*` event with the enrolled Owner employee ID. Preserve both events and their correlation; do not merge or replace SYSTEM with the Owner. `principal_identity` maps to EC-01; `assignment` is deferred pending separate review of its effective-access implications; `external_identity.bind/state` remain EC-01. No update, ownership transfer, merge, deletion, deactivation, permission grant or legal incorporation is included. D02 fault testing across resource families, D01/D04/Architecture-Security review and AD-040 independent assurance remain required.


## 10. Recorded D05 supplemental disposition — W1-EC-03 catalog approval extension

Supplemental decision [D05-W1-EC03-002](W1_D05_EC03_CATALOG_APPROVAL_EXTENSION.md) extends EC-03 to the bounded catalog approval workflow actions: case created/read, events read, submitted, reviewed, CEO decision, Director decision and withdrawn; it also includes `company_factory.owner_decision.create` as a decision-preparation artifact. Preserve the catalog approval case/event stream separately from Foundation AuditEvent mirrors, and preserve the Company Factory Owner-decision artifact separately from its Foundation approval request/ApprovalRecord and from EC-07 provisioning. No package activation or work creation is implied.

## 11. Recorded D05 disposition — W1-EC-07

Decision [D05-W1-EC07-001](W1_D05_EC07_WORKFLOW_TASK_OUTPUT_DECISION.md) approves bounded task-binding, task-output and Company Factory operational action families. The decision explicitly excludes catalog approval and Company Factory Owner-decision creation (EC-03), registry events (EC-06), and Group Tool execution/witness (EC-10). A material unresolved technical blocker is that `TaskOutputAuditSink` is only an injected Protocol in the inspected source and the tests use a test sink; D02 must identify and validate the actual configured sink and its durable stream before technical/production acceptance. No task dispatch, tool execution, workforce assignment, permission grant or production activation is approved.


## 12. Recorded D05 disposition — W1-EC-08

Decision [D05-W1-EC08-001](W1_D05_EC08_TIA_COMMERCIAL_PROCESS_TOOL_ACTIVITY_DECISION.md) approves only the exact TIA application and ToolBroker action values listed in the decision. Preserve Foundation TIA application events and TIA ToolBroker invocation events as source-backed Foundation AuditEvent producers; do not merge them with EC-10 Group Tool PreparedGroupToolAuditEvent/witness evidence.

The Foundation approval action `tia.rfq.dispatch` belongs to EC-03 and is not evidence of actual external RFQ dispatch. EC-08 records `tia.rfq.submit_for_approval`; no actual outbound dispatch event was identified in the bounded source search. The ToolBroker actor field is populated from a role ID while TIA application events use employee ID, requiring D02 trusted identity reconciliation. Read-event append failures, external side-effect ambiguity and ToolBroker terminal append failure remain conditions; no external outreach or production activation is approved.


## 13. Recorded D05 disposition — W1-EC-09

Decision [D05-W1-EC09-001](W1_D05_EC09_PROVIDER_MODEL_USAGE_ACCOUNTING_DECISION.md) approves only the exact provider-reconciliation, provider-usage and model-usage action values listed in the decision. Preserve the three source outboxes and their Foundation relay copies as distinct correlated evidence; do not merge provider usage with model usage or with EC-08 TIA tool invocation.

The provider reconciliation and provider usage relays use deterministic event IDs and append-or-confirm before source acknowledgement. Model usage has a separate actor-resolving relay and exact immutable-event confirmation. The inspected `ReconciliationAuditSink` remains a Protocol with test fake; the production actor resolver and independent durability/failure-domain guarantees are not established. Those gaps remain D02/Architecture-Security conditions. Provider usage-overrun approval artifacts remain EC-03; settlement resolution is EC-09. No paid usage, provider selection, subscription, spending, payment or production activation is approved.


## 14. Recorded D05 disposition — W1-EC-10

Decision [D05-W1-EC10-001](W1_D05_EC10_GROUP_TOOL_EXECUTION_WITNESS_DECISION.md) approves the bounded Group Tool event outcomes and append-witness lifecycle states, plus related chain-integrity/anchor/history-proof evidence as distinct records. It does not merge Group Tool PreparedGroupToolAuditEvent or witness receipts with Foundation AuditEvent/TIA `tia.tool.invoke`, and does not include EC-11 recovery-package records.

The current implementation remains provider-neutral: `AuditAppendWitnessStore` and `AuditAnchorStore` are protocols; in-memory stores and test SQLite adapters do not establish production independence. The production witness contract identifies missing authenticated complete-history enumeration and cryptographic receipt verification in the current port. `audit_witness_history.py` is reference validation not integrated with the coordinator/provider. These are explicit blockers to independent assurance/production acceptance. No provider, trust root, key custody, retention, credentials, permission changes, deployment or production activation is approved.


## 15. Recorded D05 disposition — W1-EC-11

Decision [D05-W1-EC11-001](W1_D05_EC11_RECOVERY_RECONCILIATION_COMPLETENESS_DECISION.md) revises the class label to **Recovery, Reconciliation & Evidence-Completeness Proof** and approves a bounded Group Tool recovery-proof evidence family, not a Foundation AuditEvent action family. The current `AuditRecoverySource` reference factory accepts Group Tool `PreparedGroupToolAuditEvent` only. The W1 1A source coverage matrix explicitly leaves Foundation AuditEvent and SecretAccessAuditEvent recovery coverage UNKNOWN / NOT_PROVABLE; this disposition preserves that boundary.

The reference recovery source is a Protocol with no concrete independent durable adapter identified. Tests use a deterministic test fake. Signed receipts authenticate the source's assertion under its trusted key but do not by themselves prove physical durability or independent administration. Restore assessments always keep append blocked, including VERIFIED_MATCH, until a separate governed restore decision. No provider, trust root, retention, Foundation/Secret bridge, restore permission/execution or production activation is approved.


## 6. D05 disposition reconciliation — 2026-12-05

The per-class D05 decision records are the authoritative dispositions. This worksheet's earlier status banner is superseded by the reconciled status above. The complete set is:

- EC-01: D05-W1-EC01-001 — approve with conditions.
- EC-02: D05-W1-EC02-001 — approve with conditions.
- EC-03: D05-W1-EC03-001 and D05-W1-EC03-002 — approve with conditions and supplemental catalog/Owner-decision boundaries.
- EC-04: D05-W1-EC04-001 — approve with conditions.
- EC-05: D05-W1-EC05-001 — approve with conditions.
- EC-06: D05-W1-EC06-001 — approve revised bounded class with conditions; assignment/principal identity exclusions remain as recorded.
- EC-07: D05-W1-EC07-001 — approve bounded class with conditions.
- EC-08: D05-W1-EC08-001 — approve bounded class with conditions.
- EC-09: D05-W1-EC09-001 — approve bounded class with conditions.
- EC-10: D05-W1-EC10-001 — approve bounded Group Tool evidence class with conditions.
- EC-11: D05-W1-EC11-001 — approve revised recovery-proof boundary with conditions; Foundation and Secret recovery coverage remains UNKNOWN / NOT_PROVABLE.
- EC-12: D05-W1-EC12-001 — approve standalone Secret Access & Credential Material Lifecycle Audit class.

This reconciliation records existing D05 decisions; it does not independently approve the candidate catalogue's unbounded examples, close technical conditions, or satisfy AD-040. The sole-reviewer recommendations remain recommendations, not a substitute for the accountable D05 decisions.

## 7. Handoff to D02

Following the recorded D05 dispositions, D02 has prepared W1_D02_VERSIONED_AUDIT_EVENT_ENVELOPE_AND_SOURCE_CORRELATION_DRAFT.md as a provider-neutral technical proposal. It remains DRAFT / NOT APPROVED. D01 operational state design, D04 records-lifecycle review, Architecture/Security review and AD-040 independent assurance remain required before any implementation proposal.


## 18. D05-W1-ROW-001 — row-level disposition for the bounded 77-row producer census (2026-12-08)

Status: APPROVED WITH CONDITIONS — delegated D05 decision, cross-reviewed with D04/D02. The separate row-level schedule is `W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md`.

The schedule assigns WITNESS_REQUIRED, FOUNDATION_ONLY, EXCLUDED_WITH_REASON, UNKNOWN/NOT_PROVABLE or MIXED finite-value dispositions to each of the 77 direct AuditEvent constructor rows. It corrects static action-class mapping where source evidence supports it and explicitly leaves dynamic/unlisted values UNKNOWN.

This is policy eligibility only, not live witness coverage. The schedule is bounded/non-exhaustive; indirect callers remain open. Every witness-required row is blocked pending exact opaque-scope resolution, D04 metadata approval, stable event identity, append acknowledgement/same-event read-back, independent witness/anchor failure-domain proof, D01 exception behavior and bounded D02/D04/D05/Architecture-Security validation. No provider, key, permission, API/schema or production activation is approved.


### EC-07 row-level reconciliation (2026-12-09)

FND-074's exact `company_factory.provision` event is WITNESS_REQUIRED under D05-W1-FND074-001. This is a row-level policy disposition for the Company Factory aggregate provisioning result; it does not infer legal formation or launch and does not close D02 transaction/acknowledgement or AD-040 gates.
