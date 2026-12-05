# D04 W1 — Cross-Class Records Lifecycle & Provenance Reconciliation

**Document type:** D04 records/knowledge reconciliation — departmental review output  
**Date:** 2026-12-05  
**Status:** ACCEPT-WITH-CONDITIONS within D04 records/provenance remit; unresolved lifecycle policy remains OPEN  
**Department:** D04 Learning, Development & Knowledge Management  
**Responsibility basis:** DEC-W1-001 and DEC-AUTH-001  
**Inputs:** D04-W1-EC01-EC04-001, D04-W1-EC05-EC11-001, D04-W1-EC12-001; D05-W1-EC01-001 through EC12-001; W1_D02_VERSIONED_AUDIT_EVENT_ENVELOPE_AND_SOURCE_CORRELATION_DRAFT.md  
**Source baseline:** current main at d290c968cc98e450d0e84f3e9ba71fa4de2f403a

> This reconciliation consolidates existing D04 bounded reviews. It does not create a new sensitivity taxonomy, assign named record owners, set retention/deletion/legal-hold values, grant historical-read/export permissions, approve D02's technical contract, or authorize runtime/production changes.

## 1. D04 disposition and scope

D04's three existing W1 records reviews cover all twelve D05 event classes:

- D04-W1-EC01-EC04-001 — ACCEPT-WITH-CONDITIONS for records/provenance objectives in EC-01 through EC-04.
- D04-W1-EC05-EC11-001 — ACCEPT-WITH-CONDITIONS for records/provenance and knowledge-integrity objectives in EC-05 through EC-11.
- D04-W1-EC12-001 — ACCEPT-WITH-CONDITIONS for EC-12 records and knowledge lifecycle requirements.

This document reconciles those dispositions against the D02 source-preserving envelope draft. It confirms the common records principles and makes the remaining lifecycle dependencies explicit. It does not upgrade any bounded review to full W1 records-lifecycle acceptance or independent assurance.

## 2. Cross-class records principles

1. **Source of record:** every record remains attributable to the system/source that created it. Foundation AuditEvent, Group Tool PreparedGroupToolAuditEvent, witness intent/receipt, recovery proof, SecretAccessAuditEvent, business records, source outbox and incident/notification records are distinct objects.
2. **Stable identity:** preserve source-native immutable IDs, stream/sequence where present, operation identity where established, source contract/version, exact scope, actor provenance, outcome and original occurrence time. Do not synthesize missing historical identity.
3. **Correlation without merging:** trusted correlation/causation references may connect records. They do not merge records, transfer source authority, establish witness coverage or prove completeness.
4. **Versioned history:** preserve original records. Corrections, mappings and supersession must be additive/versioned and attributable; no silent overwrite, destructive normalization or inferred deletion.
5. **Metadata minimization:** store only the minimum metadata needed for accountability, provenance, integrity and governed retrieval. Do not duplicate full evidence, commercial, provider, tool or secret payloads into audit metadata.
6. **UNKNOWN / NOT_PROVABLE:** incomplete producer mapping, missing source identity, interrupted enumeration, missing snapshot/high-water/count/terminal proof, unavailable source or ambiguous receipt must remain UNKNOWN / NOT_PROVABLE.
7. **Governed retrieval:** historical read/export is a separate capability from the underlying business operation and requires its own trusted actor, purpose, exact scope and attributable access evidence. This review grants no permission.
8. **Records classification is not sensitivity classification:** Master, Reference, Transactional and Analytical data categories do not by themselves define confidentiality/sensitivity tiers. No sensitivity label is inferred.

## 3. Cross-class records and provenance matrix

| Class | Primary record families | Records/provenance requirement | Known lifecycle limitation |
|---|---|---|---|
| EC-01 Identity, Authentication & Session | Foundation AuditEvent; identity/session/workforce/external identity records | Keep authentication, session, external binding and identity lifecycle distinct; preserve source boundary and actor/session refs | No complete history proof; raw credentials/session secrets prohibited |
| EC-02 Access, Permission & Authority Changes | Foundation AuditEvent; grants, role-permission mappings, authority rules | Preserve target permission/role/actor/scope and separate authorization decision from business action | Some source paths are non-transactional; exact append and full-history semantics remain open |
| EC-03 Approval, Decision & Reserved Authority | ApprovalRequest, ApprovalRecord, DecisionRecord, catalog case/event stream, usage-overrun artifact, Owner-decision preparation artifact | Keep each workflow/object distinct; preserve requester/preparer/reviewer/decider, version, evidence ref and scope | Catalog event stream and Foundation mirrors are separate; no full evidence bytes in audit metadata |
| EC-04 Policy, Governance & Control Configuration | PolicyRecord, permission catalogue, versioned SoD policy | Preserve immutable policy IDs/versions, status transitions, supersession and exact approval linkage | No retention/deletion policy inferred from versioned persistence |
| EC-05 Evidence, Records & Audit-History Access | Evidence content object, EvidenceRecord, Foundation AuditEvent, history-access evidence | Separate content from metadata; preserve evidence ID/digest/provenance and integrity result vs verification access | Current filtered history API lacks snapshot/high-water/terminal completeness proof |
| EC-06 Registry Record Creation & Owner-Authorized Structural Writes | Registry records and Foundation AuditEvent | Preserve SYSTEM creation and enrolled Owner write as distinct events; resource types and scope remain bounded by D05 decision | Registry record does not prove legal incorporation, ownership transfer or beneficial ownership |
| EC-07 Workflow, Task & Operational Output | Task binding proposal/review, output submission/replay/review, Company Factory workflow records | Preserve task/output identity, version, digest and review provenance; keep payload bytes separate | Concrete TaskOutputAuditSink and durable records source not established |
| EC-08 TIA Commercial Process & Tool Activity | TIA request/counterparty/evidence/RFQ/offer/analysis/report records; TIA application and ToolBroker audit | Preserve commercial lifecycle and employee/role actor distinction; avoid full offer/RFQ/website/provider payloads in audit | TIA application, ToolBroker and Group Tool witness are separate; RFQ approval is not dispatch/delivery |
| EC-09 Provider, Model & Usage Accounting | Provider reconciliation, provider usage, model usage records and outboxes | Keep source outboxes, reservation/invocation/provider settlement and relay evidence distinct; retain only justified cost/unit/service metadata | Provider and model usage are not interchangeable; actor resolver and independent receipt/durability remain open |
| EC-10 Group Tool Execution & Witness Proof | PreparedGroupToolAuditEvent, local chain row, witness intent/receipt, anchor and history proof | Keep execution event, witness, anchor and history proof as distinct evidence objects | Test/in-memory adapters do not establish production independent records custody |
| EC-11 Recovery, Reconciliation & Evidence-Completeness Proof | RecoveryRecord, manifest/pages, write receipt, checkpoint, reconciliation/restore assessment | Preserve full permitted payload-free source envelope and witness provenance; signed proof artifacts remain distinct | Current recovery mapping is Group Tool only; Foundation and Secret coverage UNKNOWN / NOT_PROVABLE |
| EC-12 Secret Access & Credential Material Lifecycle Audit | SecretAccessAuditEvent plus authoritative TIA/Foundation pre-Service denial records and operational exception records | Preserve source of authorization decision, metadata-only content and operation outcome separate from audit append state | SecretAccess model lacks stable event/stream identity and durable history; pre-Service denials must not be fabricated as SecretAccess events |

## 4. D02 envelope reconciliation

D04 supports the source-preserving direction in the D02 draft, subject to these records conditions:

- Preserve native source fields and original values. Any future normalized field must retain the source value, mapping-rule version and source provenance.
- Do not claim every source currently has event_id, operation_id, correlation_id, stream_id, sequence, schema version, witness reference or complete enumeration.
- Foundation scope_key and SecretAccess scope_key are source-native strings; canonical Group/Company/Business scope must be resolved by a trusted, reviewed mechanism, not inferred by parsing.
- Group Tool structured scope fields remain source-native evidence; do not infer missing Company/Business IDs.
- A relay copy, witness receipt, recovery manifest or local incident record is a distinct record with its own identity and lifecycle.
- Do not copy payloads into a correlation envelope. Typed references and minimized metadata are preferred.
- The proposed SecretAccess stable event identity is a future technical requirement, not a field that may be backfilled by inference into historical records.
- Source occurrence time and envelope/link recording time must remain separate.

## 5. Lifecycle requirements and open decisions

The following remain unresolved and require the applicable D04/D05/Legal/Architecture/Owner decision path:

| Topic | Current D04 position | Required next evidence / authority |
|---|---|---|
| Sensitivity taxonomy and labels | OPEN; not inferred from Master/Reference/Transactional/Analytical | Approved enterprise classification taxonomy; D05 and Architecture/Security alignment |
| Named Data Owner / Steward / Custodian | OPEN; no names or privileges assigned by D04 | Approved enterprise data ownership process |
| Retention schedule | OPEN; no duration selected | D05 legal/compliance constraints, D04 lifecycle advice, D02 technical feasibility and Owner approval where reserved |
| Legal hold / investigation preservation | OPEN; no trigger or duration selected | D05/Legal and Owner decision where reserved |
| Deletion / erasure / disposal | OPEN; no schedule or authority selected | Legal/compliance requirements, immutable-copy/backup treatment, explicit authorization |
| Historical-read permission and purpose | OPEN; no permission granted | D05 policy, D02 exact-scope design, Architecture/Security review, Owner approval where reserved |
| Export and external disclosure | OPEN; no export permission or provider selected | Purpose, recipient, legal basis, data minimization and approval |
| Access-history auditability | Required design question; implementation not proven | D02 source mapping and D05 policy; independent test |
| Recovery-source retention and administration | OPEN; Group Tool reference proof only | Independent source/failure-domain evidence, AD-040 and Owner gates |
| Cross-source completeness | UNKNOWN / NOT_PROVABLE where snapshot/high-water/terminal proof absent | D02 enumeration contract and Architecture/Security review |

No numeric retention, legal-hold, deletion, backup, RTO/RPO, paging or service threshold may be invented by D04.

## 6. Records access and evidence preservation

- Historical audit retrieval is a distinct, least-privilege read function; it does not inherit permission from the underlying business operation or an incident assignment.
- Each retrieval must preserve the declared scope, purpose, actor, filter/snapshot, time and result at minimized metadata level once the applicable policy and technical mechanism are approved.
- Preserve original evidence and the mapping/reconciliation history. Corrections must be additive, attributable and versioned.
- A complete signed manifest or receipt may prove integrity/completeness of a declared source package under its contract; it does not alone prove physical durability, legal retention compliance or independent administration.
- An incomplete query or expired/unknown retention boundary cannot support a claim of absence.
- Do not delete, truncate, rewrite or silently supersede source audit/recovery evidence under this review.

## 7. Cross-department handoff

| Department / function | Required output | D04 boundary |
|---|---|---|
| D05 Legal & Governance | Policy class scope, legal/compliance constraints, classification and records-access policy | D04 does not decide legal interpretation or reserved policy |
| D02 Technology & AI Systems | Versioned source envelope/correlation, identity, read completeness, redaction and access evidence | D04 does not approve schema/API/runtime implementation |
| D01 Operations & Organizational Management | Incident, quarantine, evidence-custody and operational closure procedures | D04 does not authorize replay/restore or assign staffing |
| Architecture/Security | Trust boundaries, failure-domain, access-control and minimization review | D04 does not certify technical security |
| AD-040 | Independent assessment of evidence completeness, provenance and separation of duties | D04's own review is not independent assurance |
| Owner/CEO | Reserved retention, legal hold/deletion, production trust, restore and material-risk decisions | Explicit approval remains required where reserved |

## 8. Non-authorization and disposition

This reconciliation does not:
- approve D02's technical envelope or a shared event schema/API;
- assign sensitivity labels, named data owners or access permissions;
- set retention, legal hold, deletion, archival or data-residency values;
- select a storage, backup, witness, recovery or export provider;
- authorize cross-source bridges, replay, restore, deletion, deployment or production activation;
- satisfy AD-040, W1/#521, Phase 6/#455, Group W7 or TIA production acceptance.

**D04 disposition:** ACCEPT-WITH-CONDITIONS for the records/provenance and minimization objectives already covered by D04-W1-EC01-EC04-001, D04-W1-EC05-EC11-001 and D04-W1-EC12-001. All lifecycle policy decisions listed in §5 remain OPEN. W1/#521 remains OPEN and W2 remains BLOCKED pending W1 acceptance.
