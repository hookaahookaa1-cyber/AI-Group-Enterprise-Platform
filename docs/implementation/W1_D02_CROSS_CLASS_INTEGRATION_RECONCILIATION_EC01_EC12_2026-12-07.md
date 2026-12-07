# W1 D02 Cross-Class Integration Reconciliation — EC-01 through EC-12
**Date:** 2026-12-07  
**Status:** INTERNAL INTEGRATION REVIEW / DRAFT — not an accepted D02 technical contract  
**Baseline:** PR #1067 branch, base `cf765cd3479bf30eaafc577067758344761cb1f1`, head before this document `a05a7ae5aea1c02c9bfbb203b32707c3edb35b21`  
**Authority:** DEC-W1-001, DEC-AUTH-001, DEC-GROUP-003, DEC-GROUP-004, DEC-TIA-DATA-001, D05-W1-EC01-001 through D05-W1-EC12-001 and EC-03 supplement  
**Related:** W1 D02 Cross-Class Audit Technical Reconciliation draft; Versioned Audit Event Envelope & Source-Correlation draft; D01/D04/Architecture-Security bounded reviews; EC-01–EC-12 source maps and decisions.

> This is an integration reconciliation of existing source maps and review outputs. It does not approve a schema, API, adapter, provider, permission, key, retention rule, bridge, runtime change, production operation or W1 exit. It corrects conflicting sequencing language where earlier drafts predate explicit Owner decisions.

## 1. Executive disposition

The cross-class direction is coherent at the **design-principle** level: preserve source-of-record authority, keep distinct event/proof streams distinct, correlate by typed references, preserve original source identity and time, minimize metadata, and represent uncertainty honestly.

It is **not yet a complete technical contract**. Current gaps are material:
- exact producer/action mapping is uneven across classes; EC-08 and EC-09 do not yet have the same dedicated exact D02 source-map depth as the other mapped classes;
- source event and operation identities are missing or inconsistent;
- actor and scope trust bindings remain producer-specific and incomplete;
- source append, relay acknowledgement, witness acknowledgement, recovery receipt and incident/notification persistence are separate boundaries without a single accepted contract;
- complete historical enumeration is not proven for Foundation, Group Tool witness history or SecretAccess;
- D01 trusted incident/notification creation and delivery evidence remain open;
- D04 retention, legal hold, deletion, export and historical-read governance remain open within its remit.

**Disposition:** continue bounded source mapping and contract drafting. Do not claim D02 acceptance or implementation readiness.

## 2. Source-family reconciliation

| Evidence family | Authority / identity currently observed | Integration rule |
|---|---|---|
| Foundation `AuditEvent` | Foundation producer; native `event_id`, actor/action/resource/scope/outcome/reason/time/correlation | Preserve as Foundation source record. Foundation append is not Group Tool witness or EC-11 recovery proof. |
| Group Tool `PreparedGroupToolAuditEvent` | Group Tool execution boundary; event/stream/sequence/schema, principal/employee/task/correlation, structured Group/Company/Business IDs, tool/idempotency/outcome/hash fields | Preserve its own hash-chain, outbox and witness lifecycle. It is not a Foundation or TIA ToolBroker event. |
| SecretAccess `SecretAccessAuditEvent` | SecretAccessService boundary; actor/secret/scope/action/outcome/version/time | Separate stream. Current event has no event/operation/correlation/stream/sequence/schema identity and SecretAuditPort is record-only. Never fabricate a Secret event for pre-Service denial. |
| Provider reconciliation outbox | Source-owned reconciliation state/event and outbox; relayed to Foundation | Source event and Foundation relay are linked, not merged or counted as two logical reconciliation events. |
| Provider usage outbox | Source-owned reservation/settlement/release lifecycle and outbox | Preserve provider-usage identity and acknowledgement separately from Foundation relay. |
| Model usage outbox | Source-owned reservation/invocation/outcome-uncertain lifecycle and outbox | Preserve model-usage identity and acknowledgement separately from provider usage and Foundation relay. |
| Witness / anchor / recovery proof | Group Tool witness intent/receipt, anchor, recovery manifest/write receipt/checkpoint | These are distinct proof objects, not source event records. A digest or signed source assertion is not by itself proof of physical durability or complete history. |
| Incident / notification | Local incident/inbox records and any delivery attempts/receipts | Local creation, acknowledgement, escalation and external delivery are separate dimensions. No external delivery is inferred from a local row. |

A correlation envelope is a typed link layer only. It must not flatten source-specific outcomes into a common event, rewrite original records, transfer acknowledgement between sources or assert completeness from correlation.

## 3. Proposed envelope compatibility findings

The current D02 envelope proposal is directionally sound but several proposed fields are not uniformly available:
- Foundation has `event_id`; Group Tool has event/stream/sequence; SecretAccess has no source event ID.
- Foundation and Group Tool have correlation references; SecretAccess currently does not.
- Group Tool has structured scope IDs; Foundation and SecretAccess use opaque `scope_key` strings. A generic parser or prefix inference is prohibited.
- Group Tool does not use the same producer-action field model as Foundation/Secret; its tool reference and outcome must remain source-native.
- Source schema/version is not consistently present. The envelope must state “unversioned/unknown” rather than inventing a version.
- `operation_id` is a future contract requirement, not a historical field to synthesize.
- `policy_class_id` is a D05 mapping reference, not a replacement for the original producer action.

The proposal must distinguish:
1. source record identity;
2. logical operation identity;
3. correlation and causation references;
4. source append outcome;
5. source outbox/relay acknowledgement;
6. witness outcome;
7. recovery proof outcome;
8. incident/notification creation and delivery outcome.

Do not collapse these into a single COMMITTED/FAILED flag. COMMITTED / REJECTED / UNKNOWN may be reused as a vocabulary only when its subject boundary is explicitly named.

## 4. EC-01–EC-12 mapping maturity

| Class | Dedicated D02 source mapping on this branch | Current integration status |
|---|---|---|
| EC-01 Identity, Authentication & Session | `W1_D02_EC01_IDENTITY_AUTH_SESSION_EXACT_PRODUCER_OUTCOME_MAPPING_2026-12-07.md` | Mapped; exact actor/session/lifecycle and append ambiguity remain. |
| EC-02 Access, Permission & Authority | `W1_D02_EC02_ACCESS_PERMISSION_EXACT_PRODUCER_OUTCOME_MAPPING_2026-12-07.md` | Mapped; denial preservation, mutation/append ordering and exact scope remain. |
| EC-03 Approval, Decision & Reserved Authority | `W1_D02_EC03_APPROVAL_DECISION_RESERVED_AUTHORITY_EXACT_PRODUCER_MAPPING_2026-12-07.md` | Mapped; keep ApprovalRecord, DecisionRecord, catalog case/events and Owner-decision artifact distinct. No downstream commercial action inferred from approval record. |
| EC-04 Policy, Governance & Control Configuration | `W1_D02_EC04_POLICY_PERMISSION_CATALOG_SOD_EXACT_PRODUCER_MAPPING_2026-12-07.md` | Mapped; exact transitions, Owner authority and non-transactional append paths remain. |
| EC-05 Evidence, Records & Audit-History Access | `W1_D02_EC05_EXACT_EVIDENCE_REGISTRATION_ACCESS_INTEGRITY_HISTORY_MAPPING_2026-12-07.md` | Mapped; exact-scope registration authorization, content/metadata split and history completeness remain. |
| EC-06 Registry Record Creation & Owner Writes | `W1_D02_EC06_EXACT_REGISTRY_CREATION_OWNER_WRITE_SOURCE_MAPPING_2026-12-07.md` | Mapped; SYSTEM vs Owner attribution and resource-family transaction coverage remain. |
| EC-07 Workflow, Task & Operational Output | `W1_D02_EC07_EXACT_TASK_BINDING_OUTPUT_COMPANY_FACTORY_SOURCE_MAPPING_2026-12-07.md` | Mapped; configured durable TaskOutputAuditSink absent/unproven; task binding/output identity and replay remain. |
| EC-08 TIA Commercial Process & Tool Activity | D05 EC-08 decision plus cross-class D02 proposal and current source inventory | **PARTIAL** — no dedicated EC-08 exact D02 source/action/outcome/actor/scope map recorded in this branch. Employee-vs-role actor binding, post-read append and adapter external-effect ambiguity remain. |
| EC-09 Provider, Model & Usage Accounting | D05 EC-09 decision plus cross-class D02 proposal and source-outbox inventory | **PARTIAL** — no dedicated EC-09 exact D02 source/action/outcome/actor/scope/ack map recorded in this branch. Three distinct outboxes, concrete ReconciliationAuditSink and production actor resolver remain unresolved. |
| EC-10 Group Tool Execution & Witness | `W1_D02_EC10_GROUP_TOOL_EXECUTION_WITNESS_EXACT_SOURCE_MAPPING_2026-12-07.md` | Mapped; production witness/anchor, authenticated committed-history enumeration and receipt verification remain unproven. |
| EC-11 Recovery, Reconciliation & Completeness | `W1_D02_EC11_RECOVERY_RECONCILIATION_COMPLETENESS_EXACT_SOURCE_MAPPING_2026-12-07.md` | Mapped for Group Tool only; Foundation and SecretAccess recovery remain UNKNOWN / NOT_PROVABLE. |
| EC-12 Secret Access & Credential Material Lifecycle | `W1_D02_EC12_SECRET_ACCESS_CREDENTIAL_LIFECYCLE_EXACT_SOURCE_MAPPING_2026-12-07.md` | Mapped; A1–A10, denial-preserving append, post-effect UNKNOWN, stable identity and historical read remain open. |

“Mapped” means a source-map document exists; it does not mean all producers, outcomes, tests or conditions are accepted. EC-08 and EC-09 are the next dedicated mapping tasks.

## 5. Cross-class invariant register

### 5.1 Actor identity
Keep Owner, employee, role, principal, worker and SYSTEM identifiers as distinct provenance types. Do not equate role ID with employee/person, infer actor from payload, or synthesize missing attribution. For each producer identify the trusted context that supplies the actor and prove the binding at the callsite.

### 5.2 Scope
Foundation/Secret `scope_key` is opaque. Current producers use heterogeneous forms (single-level Group/Company/Business, composite Group|Company|Business, employee/identity labels, evidence resource references and TIA Business scope). These are not interchangeable. Use a future authoritative, versioned producer-specific mapping only after evidence; do not parse, prefix-match, infer, widen or fall back to current mutable registry state. Unknown historical resolution remains UNKNOWN / NOT_PROVABLE.

### 5.3 Operation and append identity
For every mutation or external attempt define source event identity and stable operation/attempt identity before side effects where applicable. Same-identity retry must be idempotent or resolved by read-back; conflicting reuse must be quarantined. Lost acknowledgement after possible commit is UNKNOWN until exact same-identity resolution. No blind retry under a new key.

### 5.4 Denial preservation
Audit failure must never turn denial into allow or replace the denial classification. Preserve the original denial; separately capture evidence/operational exception through a governed existing boundary. Do not invent a source event in another stream. Foundation ScopedAccessControl and SecretAccessService each have characterized denial-append precedence gaps.

### 5.5 Complete history
A filtered list, EOF, timestamp ordering, local SQLite rowid, or signed assertion alone does not prove complete history. Require source-specific pinned snapshot, stable deterministic ordering, cursor/high-water, expected count or equivalent, duplicate/gap checks, terminal proof and explicit partial/unknown states. Current Foundation enumeration, Group Tool witness history and SecretAccess history do not meet a common accepted completeness contract.

### 5.6 Minimization
Never include secret bytes, credentials, tokens, private keys, raw provider/tool payloads or full evidence/document content in audit metadata. Keep source records authoritative; metadata links should disclose only the minimum approved linkage fields. Do not hash excluded sensitive fields as a workaround.

### 5.7 Business throughput and Group-wide collaboration
Existing DEC-GROUP-004 and DEC-TIA-DATA-001 are approved requirements, not proposals: authorized Agents may discover, read, reuse, compare, verify and analyze permitted Group commercial knowledge without routine per-record approval or uploader-company exclusivity. Search reusable Group knowledge before repeating research; preserve origin, evidence and version history. Restrict only the specifically justified protected portion and expose maximum permitted facts/provenance/redacted evidence.

Audit-witness eligibility, history completeness and proof collection are **not access-control rules** and must not gate ordinary authorized commercial reads, research, analysis or coordination. Historical audit-log read/export remains a distinct capability with its own justified controls. Source-record mutation, external communication, RFQ dispatch, offer issuance, spending, contracts and commitments remain separately governed. Security must enable trusted collaboration, not create unnecessary internal silos or workflow friction.

## 6. Departmental reconciliation and authoritative correction

### D05
D05 policy-class dispositions EC-01–EC-12 (including EC-03 supplement) are recorded with conditions. They define policy boundaries only; they do not accept D02 schemas, source maps, adapters or runtime implementation.

### D01
D01 bounded reviews establish operational dimensions for acknowledgement, UNKNOWN, quarantine, no-blind-retry and incident/notification separation. A trusted generic incident/notification creation path, exact actor/scope, stable identity, local persistence outcome and external delivery evidence remain open. No SLA-specific handler may be repurposed by fabricating an SLA event.

### D04
D04 accepts records/provenance objectives with conditions across all classes. Source ownership, additive corrections, minimization and UNKNOWN preservation are aligned. Named ownership, sensitivity classification, retention values, legal hold, deletion, export and historical-read permissions remain open and reserved to their proper policy owners.

### Architecture/Security
Bounded internal reviews are REVIEWED-WITH-BLOCKERS. Open issues include actor/scope binding, failure/acknowledgement boundaries, complete enumeration, incident creation, administrative/common-mode failure domains and exact conformance tests. This review does not approve runtime design or production controls.

### Owner decision correction — DEC-GROUP-003
Earlier D02/Architecture-Security drafts state that AD-040 external independent assurance/reviewer appointment is a mandatory internal delivery gate. That wording is superseded by the explicit Owner-approved DEC-GROUP-003 in the current Decision Register:
- internal development, W0–W7 progress, technical acceptance and operational learning must not depend on an external company, third-party assessor, independent human reviewer or separate assurance agent;
- the assistant performs documented source review, adversarial analysis, test design/execution, integration checks and evidence preparation; Owner retains final approval and reserved authority;
- no independent-assurance certification or third-party approval is claimed;
- external independent assessment is deferred until the Owner separately decides to explore commercialization;
- this does not waive testing, evidence, security, failure-domain separation, exact-scope authorization, durable recovery, reserved approvals or production gates.

Accordingly, AD-040 remains a scope/reference and challenge checklist, not an internal W1 delivery dependency. Internal evidence review and Owner-led acceptance remain required. Do not state that AD-040 reviewer assignment blocks D02/W1. Do not claim independent certification. This correction supersedes conflicting “Gate F”, “AD-040 mandatory gate”, “NOT_ASSIGNED blocks acceptance” or equivalent language in earlier drafts.

## 7. Integrated blocker register

| ID | Classes | Blocker | Closure evidence |
|---|---|---|---|
| INT-01 | EC-08 | Dedicated exact producer/action/outcome/actor/scope map missing | Current-main callsite inventory, D05 action reconciliation, failure/ack tests inspected and limitations recorded |
| INT-02 | EC-09 | Dedicated exact source/outbox/relay/actor/ack map missing | Per-outbox event identity, mutation/outbox atomicity, Foundation relay, source ack, duplicate/lost-ack/restart tests |
| INT-03 | EC-01–EC-12 | No common accepted actor/scope mapping model | Per-producer trusted actor and structured scope provenance; opaque legacy scope remains unresolved rather than inferred |
| INT-04 | EC-01–EC-12 | Event/operation identity and acknowledgement semantics inconsistent | Source-specific identity, stable operation/attempt identity, typed boundary-specific append/ack states and same-identity resolution |
| INT-05 | EC-01/02/04/05/12 | Denial may be replaced by audit append exception in observed paths | Denial-preserving tests plus separately governed exception evidence path |
| INT-06 | EC-05, EC-10, EC-11, EC-12 and Foundation-wide history | Historical enumeration/completeness unproven | Source-specific pinned snapshots, stable cursors, counts/high-water/terminal proof and fail-closed behavior |
| INT-07 | EC-07 | Concrete TaskOutputAuditSink not established | Exact configured implementation, identity, durability and append/replay failure evidence |
| INT-08 | EC-09 | Concrete ReconciliationAuditSink and trusted actor resolver not established | Configured path and per-outbox source/relay conformance |
| INT-09 | EC-10/11 | Production witness/anchor/recovery adapters and independence not established | Adapter-specific evidence, authenticated history/receipts, checkpoint/anti-rollback and restore assessment |
| INT-10 | EC-12 | SecretAccess A1–A10 remain open; pre-Service local denial source incomplete | Exact branch mapping, denial-preserving and post-effect UNKNOWN contract, stable identity and read-history plan |
| INT-11 | Cross-class | Incident/notification trusted creation and external delivery are not proven | Existing-boundary source/actor/scope/identity map; local persistence and delivery as separate outcomes |
| INT-12 | All | D04 lifecycle and Owner-reserved production decisions remain open | Applicable policy/Owner decisions; no inferred retention, legal hold, deletion, provider, key or production approval |

## 8. Dependency-safe execution sequence

1. Complete dedicated EC-08 exact D02 mapping.
2. Complete dedicated EC-09 exact D02 mapping across its three source outboxes and Foundation relay.
3. Reconcile EC-01–EC-12 source maps against exact D05 action values and alternate/pre-service callsites; keep unknowns explicit.
4. Build a source-by-source actor/scope/identity/transaction/append-ack/failure matrix; do not design a generic resolver.
5. Reconcile D01 incident/notification creation and operational outcomes against existing application boundaries; no new queue/API assumed.
6. Reconcile D04 lifecycle and historical-read requirements without inventing retention values or restricting ordinary Group commercial collaboration.
7. Revise D02 draft with only evidenced common invariants and explicit source-specific extensions; keep unresolved contract choices open.
8. Perform bounded Architecture/Security challenge and Owner-led internal verification. AD-040 external reviewer assignment is not a delivery prerequisite under DEC-GROUP-003.
9. Only after Owner accepts the applicable technical/scope decisions may a separately scoped runtime proposal be prepared. No W2 or production integration before accepted W1 exit.

## 9. Explicit non-authorization and current gates

No runtime/schema/API/permission/provider/key/retention/legal-hold/deletion/history-export/bridge/replay/restore/deployment/production changes are authorized by this document. No external communication, RFQ dispatch, offer, spending, contract or commercial commitment is authorized.

W0 ACTIVE / NOT CLOSED. W1/#521 OPEN / BLOCKING W2. W2–W7 not accepted. Three mandatory production gates NOT PROVEN. TIA production integration remains after accepted W7. PR #1067 remains Draft and must not be merged automatically.
