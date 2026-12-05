# W1 D02 — Versioned Audit Event Envelope & Source-Correlation Contract (Draft)

**Document type:** D02 technical contract proposal — review draft only  
**Date:** 2026-12-05  
**Status:** DRAFT / NOT APPROVED — no runtime implementation authorization  
**Technical custodian:** D02 Technology & AI Systems  
**Policy steward:** D05 Legal & Governance  
**Operational workflow owner:** D01 Operations & Organizational Management  
**Records lifecycle consultation:** D04 Learning, Development & Knowledge Management  
**Independent assurance:** AD-040 (not assigned / not started)  
**Responsibility basis:** DEC-W1-001; D05 class dispositions D05-W1-EC01-001 through D05-W1-EC12-001  
**Source baseline:** current main at e64045844f5bc57d6679e8122a1c536d083eba37

> This draft is a D02 technical proposal prepared after the recorded D05 class dispositions. It does not approve an event schema, migration, API, permission, Foundation-to-witness bridge, production store, key custody, retention rule, replay authority, deployment, W1 acceptance or production activation.

## 1. Purpose and design decision

The platform currently has three materially different audit/evidence models:

1. Foundation AuditEvent in src/group_foundation/repository.py;
2. Group Tool PreparedGroupToolAuditEvent and its witness/outbox path in src/group_operating_systems/tools/audit.py and audit_witness.py;
3. SecretAccess SecretAccessAuditEvent in src/group_foundation/secrets.py.

**D02 proposal:** preserve these as distinct source records and source-of-record authorities. Introduce a versioned, provider-neutral correlation-envelope/link contract around them, rather than silently rewriting or merging the source schemas. A logical operation may produce multiple source records; each record retains its own immutable source identity and lifecycle. Correlation links records but does not make one source's acknowledgement, completeness or witness proof transferable to another.

The policy-class identifier comes from the D05 disposition register. Producer action values remain source-specific implementation identifiers and must not be treated as policy classes.

## 2. Current source model — observed fields and limits

### 2.1 Foundation AuditEvent

Current fields observed in src/group_foundation/repository.py:

| Field | Current meaning / limit |
|---|---|
| event_id | Source record identity |
| actor_id | Actor reference; may identify a trusted actor or system boundary depending on producer |
| action | Producer-defined action identifier; not a policy-class ID |
| resource_type, resource_id | Resource attribution |
| scope_key | Scope string; current event shape does not itself prove canonical Group/Company/Business ancestry |
| outcome, reason | Producer outcome and reason; vocabulary varies by producer |
| occurred_at | Source occurrence time |
| correlation_id | Correlation reference; not guaranteed to be a complete causation chain |

The repository protocol exposes append and filtered list_audit_events operations. The inspected interface does not establish a snapshot token, high-water mark, bounded cursor pagination, declared total count or terminal completeness proof. A filtered read returning no row is therefore not evidence of absence or a complete history.

### 2.2 Group Tool PreparedGroupToolAuditEvent

Current fields observed in src/group_operating_systems/tools/audit.py include:

- event_id, sequence, stream_id, schema_version;
- principal_id, employee_id, task_id, correlation_id;
- group_id, optional company_id and business_id;
- tool_ref, idempotency_key, payload_digest, outcome, optional approval_ref;
- occurred_at, previous_hash, event_hash.

The event is immutable and payload-minimized. Its local hash-chain and witness intent/receipt lifecycle are separate evidence steps. A witness PREPARED/COMMITTED record is not a Foundation AuditEvent and does not prove that a Foundation event was bridged or witnessed. The current witness coordinator and reference history-proof models must remain source-distinct.

### 2.3 SecretAccess SecretAccessAuditEvent

Current fields observed in src/group_foundation/secrets.py:

- actor_id, secret_id, scope_key, action, outcome, optional version_id, occurred_at.

The current model has no explicit event_id, operation_id, correlation_id, stream_id, sequence or schema-version field. Its SecretAuditPort is a record interface; the included in-memory sink is not production durability evidence. The D05 EC-12 policy requires source attribution for TIA-local and Foundation pre-Service denials without fabricating a SecretAccessAuditEvent for requests that never reached SecretAccessService.

### 2.4 Source separation is mandatory

| Evidence family | Source authority | Not interchangeable with |
|---|---|---|
| Foundation AuditEvent | Foundation producer/application boundary | Group Tool witness or SecretAccess audit |
| Group Tool PreparedGroupToolAuditEvent | Group Tool broker/execution boundary | Foundation audit or recovery record |
| Group Tool witness intent/receipt | Witness coordinator and its configured witness store | Source event or local chain row |
| Group Tool recovery record/manifest/receipt/checkpoint | Recovery-source protocol | Foundation or SecretAccess history |
| SecretAccess SecretAccessAuditEvent | SecretAccessService boundary | TIA-local/Foundation pre-Service denial record |

No source record may be fabricated to fill a missing upstream/downstream record. In particular, pre-Service denial must not be represented as a SecretAccessAuditEvent, and a Foundation append must not be represented as Group Tool witnessed.

## 3. Proposed logical identity and correlation model

The following is a proposed contract, not an approved runtime schema.

### 3.1 Identity vocabulary

- **source_event_id** — immutable identity of one record in its authoritative source. Preserve the native event_id where the source already has one. For SecretAccess, D02 proposes adding a source-generated stable identity before the audit append boundary in a separately reviewed versioned change; until then, do not claim stable SecretAccess event-level idempotency.
- **operation_id** — stable identity of one logical operation across retries and source boundaries. It is not a replacement for source event IDs. A retry of the same operation must reuse it; conflicting payload/scope reuse must be rejected or quarantined.
- **correlation_id** — groups related events in a workflow. It is not proof of causation, authorization or identity.
- **causation_id** — identifies the immediate prior source event where a trusted relationship exists. It must not be invented from timestamps or similar payloads.
- **policy_class_id** — references a D05-approved policy class; it is not inferred from action.
- **source_system_id / source_schema_version** — identifies the authoritative producer and its source contract version. Existing sources that lack a version remain explicitly unversioned until separately changed; the wrapper must not invent a source schema version.
- **evidence_reference** — typed reference to a distinct Foundation record, witness intent/receipt, recovery manifest/checkpoint or other source record. A reference is not a copy or proof of successful completion.

### 3.2 Proposed correlation envelope

| Field | Requirement | Current status |
|---|---|---|
| envelope_version | Version of the correlation/link contract | Proposed; not present consistently |
| source_system_id | Stable source namespace | Proposed |
| source_event_id | Source-native immutable record identity | Foundation and Group Tool have event_id; SecretAccess lacks it |
| operation_id | Stable logical operation identity across retries | Not consistently present; proposal only |
| policy_class_id | Exact D05 disposition reference | Not present in current source models |
| producer_action | Original action string, preserved verbatim | Present in Foundation and SecretAccess; Group Tool uses outcome plus tool_ref |
| actor_reference | Source-asserted actor/principal, preserving SYSTEM/unknown distinctions | Source-specific fields exist; semantics require source mapping |
| scope_reference | Canonical Group/Company/Business scope and source-native scope value | Group Tool has structured IDs; Foundation/SecretAccess use scope_key |
| resource_reference | Source-native resource type/ID where applicable | Foundation has resource fields; other sources differ |
| occurred_at | Original source occurrence time, never replaced by relay time | Present in all three current models |
| correlation_id | Trusted workflow correlation where available | Present in Foundation and Group Tool; absent in SecretAccess |
| causation_reference | Trusted immediate predecessor, when known | Not consistently present |
| source_outcome | Original source outcome, not normalized destructively | Present but vocabularies differ |
| append_state | Separate append acknowledgement state | Not present consistently |
| witness_reference | Typed witness intent/receipt reference, only when actually established | Not present in Foundation/SecretAccess |
| integrity_reference | Digest/profile reference without copying sensitive payload | Present in Group Tool; other sources differ |
| created_at | Time the correlation envelope/link was recorded | Proposed; distinct from source occurrence time |

The envelope is a sidecar/correlation contract. It must not require rewriting existing source records in place. Any future schema or migration must be versioned and separately reviewed.

### 3.3 Many-to-many mapping

A single operation_id may legitimately correlate multiple source records. One source record may also be referenced by multiple evidence views. Therefore:

- never deduplicate solely by correlation_id;
- never collapse separate source events because they share an operation or correlation value;
- never count a source event and its relay copy as two logical business operations without an explicit event relationship;
- preserve the exact source event ID, source system, source scope, action/outcome and original time;
- conflicting reuse of an identity with different immutable content or scope is CONFLICT / QUARANTINE.

## 4. Scope and actor binding

1. Scope must be derived from the authenticated source context and canonical Group → Company → Business ancestry, not trusted from a caller-supplied envelope.
2. Preserve source-native scope fields verbatim alongside any canonical resolved scope. A scope_key string must not be parsed into an authorized scope without a trusted resolver.
3. Group Tool structured scope fields remain authoritative for that event; do not infer missing Company/Business IDs.
4. SYSTEM, unknown actor, workload principal and enrolled employee remain distinct attribution states. Do not fabricate a human actor when the producer cannot establish one.
5. A correlation link does not grant read, write, witness, replay or restore permission.
6. Cross-source reads require each source's own authorization and scope policy; no permission is inherited from another source's record.

## 5. Acknowledgement and failure semantics

A single combined success flag is insufficient. D02 proposes separate, source-specific state machines:

| Boundary | COMMITTED | REJECTED | UNKNOWN |
|---|---|---|---|
| Source record append | Exact source confirms the immutable source record and stable identity | Source proves it did not commit the record | Commit may have occurred but no trusted acknowledgement/read-back resolves it |
| Foundation append/relay | Exact Foundation event identity/content is confirmed | Authoritative destination proves no append occurred | Destination may have appended; acknowledgement/read-back incomplete or contradictory |
| Group Tool witness | Exact witness receipt binds event/stream/sequence/hash and COMMITTED state | Witness proves intent rejected/not committed under its contract | Intent/receipt may exist but cannot be verified or status resolved |
| Recovery write | Authenticated receipt binds exact recovery record and durable assertion | Source proves no write occurred | Outcome unresolved; same-identity read-back only, no new identity |
| Correlation-link persistence | Link identity/content confirmed in its authoritative store | Authoritative store proves no commit | Link may have committed but acknowledgement is unresolved |

These are independent states. A COMMITTED Foundation append does not imply a COMMITTED witness or recovery write. A COMMITTED witness does not prove source history completeness. A signed source receipt is evidence of the source assertion, not proof of physical durability or independent administration.

**Failure rules:**
- Preserve a known authorization denial even if denial evidence append fails; separately record the evidence failure. Never turn denial into allow or replace it with a generic error.
- If a mutating operation may have taken effect and terminal acknowledgement is missing, preserve UNKNOWN and prohibit blind retry/new identity.
- Resolve ambiguity using the same stable identity and exact immutable content; conflicting or multiple read-back matches remain UNKNOWN or CONFLICT as the relevant contract dictates.
- Never claim no effect from timeout, exception or missing record.
- No automatic retry/replay/restore authority is created by this draft.

## 6. Completeness and read-only reconciliation

Any future source enumeration used for reconciliation must provide:

- exact source/store identity, source class, schema version and authorized scope;
- declared filter and range, snapshot token and high-water mark;
- deterministic bounded cursor pagination pinned to the same snapshot;
- declared record count, first/last identity or sequence, and explicit terminal completeness proof;
- immutable source IDs and canonical digests, without raw payloads;
- source observation time and limitations (retention, access, query, unavailable pages).

The reconciler must be read-only. It may report only:

- **CONSISTENT** — complete applicable source views and all required identity/content/proof links reconcile;
- **CONFIRMED_GAP** — complete snapshot-pinned enumeration and trusted high-water evidence prove a record is absent;
- **CONFLICT / QUARANTINE** — immutable identity/content/scope/proof conflict;
- **UNKNOWN / NOT_PROVABLE** — partial pages, missing snapshot/high-water, missing cursor/terminal proof, retention/query limitation, permission denial, unavailable source, inconsistent watermarks or ambiguous identity.

The current Foundation list_audit_events interface does not establish the required completeness boundary. The current Group Tool list_prepared operation is not a substitute for complete committed-history proof; the separate history-proof model and trust/checkpoint requirements remain. No absence-based gap may be asserted from incomplete reads.

## 7. Data minimization and records lifecycle

- Keep only minimum actor/principal references, source IDs, exact scope, resource reference, policy class, action/outcome, timestamps, stable correlation/causation and integrity/proof references.
- Exclude secret bytes, credentials, tokens, private keys, retrieved secret material, raw provider responses, prompts, full commercial payloads and unredacted exception text.
- Preserve source-native event records; avoid copying payloads into the correlation store.
- D04 review is required for records lifecycle, access, legal hold, deletion and export. D05 supplies legal/compliance constraints.
- No sensitivity tier, retention period, deletion schedule, legal-hold duration, data residency or storage provider is selected here.

## 8. D05 policy-class reference map

The technical contract consumes the D05 dispositions; it does not alter them:

| Class | D05 decision | Technical source family |
|---|---|---|
| EC-01 Identity, Authentication & Session | D05-W1-EC01-001 | Foundation identity/authentication/session producers |
| EC-02 Access, Permission & Authority Changes | D05-W1-EC02-001 | Foundation access/permission/authority producers |
| EC-03 Approval, Decision & Reserved Authority | D05-W1-EC03-001 and D05-W1-EC03-002 | Foundation approval/decision; catalog case events; Owner-decision preparation |
| EC-04 Policy, Governance & Control Configuration | D05-W1-EC04-001 | Foundation policy/permission-catalog/SoD configuration |
| EC-05 Evidence, Records & Audit-History Access | D05-W1-EC05-001 | Foundation evidence and history-access producers |
| EC-06 Registry Record Creation & Owner-Authorized Structural Writes | D05-W1-EC06-001 | Foundation registry creation and bounded Owner writes |
| EC-07 Workflow, Task & Operational Output | D05-W1-EC07-001 | Bounded Group Operating Systems workflow/output producers |
| EC-08 TIA Commercial Process & Tool Activity | D05-W1-EC08-001 | TIA application and ToolBroker source actions |
| EC-09 Provider, Model & Usage Accounting | D05-W1-EC09-001 | TIA provider/model usage and reconciliation sources |
| EC-10 Group Tool Execution & Witness Proof | D05-W1-EC10-001 | Group Tool event, witness and chain evidence (distinct layers) |
| EC-11 Recovery, Reconciliation & Evidence-Completeness Proof | D05-W1-EC11-001 | Group Tool recovery proof family; Foundation/Secret coverage remains UNKNOWN / NOT_PROVABLE |
| EC-12 Secret Access & Credential Material Lifecycle Audit | D05-W1-EC12-001 | SecretAccess source plus authoritative upstream TIA/Foundation denial sources |

The D05 decisions approve bounded policy-class boundaries and conditions only. They do not approve this technical contract or any implementation.

## 9. Required conformance matrix (proposal)

| ID | Scenario | Required result |
|---|---|---|
| D02-ENV-01 | Same source event ID and identical immutable content replayed | Resolve to the same source record; no duplicate logical append |
| D02-ENV-02 | Same source event ID reused with different content/scope | CONFLICT / QUARANTINE |
| D02-ENV-03 | Same operation ID spans multiple source records | Preserve each source record; explicit typed links; no destructive merge |
| D02-ENV-04 | Correlation ID missing or untrusted | Preserve source record; do not fabricate correlation/causation |
| D02-ENV-05 | Foundation event linked to Group Tool witness without a reviewed bridge | Reject inference; no witness claim |
| D02-ENV-06 | SecretAccess event missing stable source ID under current model | Classify stable event-level idempotency as NOT_PROVEN; no invented ID during read |
| D02-ENV-07 | Foundation/Group Tool/SecretAccess source scope mismatch | Reject link or quarantine; no scope widening |
| D02-ENV-08 | Incomplete source pagination or absent high-water/terminal proof | UNKNOWN / NOT_PROVABLE |
| D02-ENV-09 | Denial append fails | Caller-facing denial preserved; evidence failure tracked separately |
| D02-ENV-10 | Mutation may have committed but acknowledgement is lost | UNKNOWN; same-identity status resolution only; no blind retry |
| D02-ENV-11 | Secret/token/raw provider payload appears in event, link, logs or errors | Fail minimization conformance |
| D02-ENV-12 | Source receipt is valid but source durability/administrative independence is unproven | Do not claim independent durability |
| D02-ENV-13 | Source event, witness intent/receipt and recovery record all exist | Preserve three distinct identities and independent acknowledgement states |
| D02-ENV-14 | Dynamic producer action is absent from bounded inventory | Coverage remains UNKNOWN until call-site enumeration is complete |

These are proposed tests, not executed or accepted conformance results.

## 10. Required reviews and sequence

1. **D05:** confirm the D05 class-decision references and any open class-boundary conditions; this draft does not reopen settled class decisions.
2. **D02:** validate each source mapping against a complete, bounded producer/call-site census and publish source coverage limits.
3. **D01:** define operational state ownership for source append, relay, witness, recovery, quarantine and incident handling; define how UNKNOWN is surfaced without implying replay permission.
4. **D04:** review records provenance, historical access, legal hold, retention, deletion and export constraints without inventing values.
5. **Architecture/Security:** adversarially review identity binding, trust boundaries, canonical content, source enumeration, failure-domain assumptions and the separation of Foundation, Group Tool and SecretAccess records.
6. **AD-040:** independently assess the policy-to-technical mapping, completeness evidence, failure handling and segregation of duties. AD-040 remains NOT ASSIGNED / NOT STARTED.
7. Only after reviewed contract disposition and required independent assurance may a separately authorized implementation proposal be prepared. No runtime implementation is authorized by this draft.

## 11. Explicit non-authorization

This document does not:
- approve a shared event schema, new API, database migration or source-model modification;
- authorize a Foundation-to-witness bridge or any cross-source write/reconciliation service;
- grant audit-history, replay, restore, permission or credential access;
- select a provider, database, witness, recovery source, KMS/HSM or key custodian;
- set retention, deletion, legal-hold, data-residency or export policy;
- authorize paid use, external data transfer, deployment, production activation or launch;
- satisfy AD-040, W1/#521, Phase 6/#455 or Group W7 acceptance.

**D02 disposition:** source models are mapped at the bounded level described above. The correlation-envelope contract remains DRAFT pending D01/D04/Architecture-Security review, complete producer enumeration and independent assurance. W1/#521 remains OPEN; W2 remains blocked.


## 12. EC-12 source-coverage correction from current-main review — 2026-12-05

This section narrows the earlier source-authority language in §§2.3, 2.4 and 8. It records a material evidence limitation identified by the bounded ToolBroker-to-Secret gateway review and the EC-12 exception-channel reconciliation.

### 12.1 TIA-local pre-Service rejection

The current TIA gateway in src/tia/agents/secret_gateway.py performs task capability, role capability, exact-Business alias and Foundation authorization checks, then raises TIASecretAccessDenied for local rejection branches. The inspected gateway does **not** itself append a TIA application-audit event for each of those local rejection branches.

Therefore:
- The D05 policy requirement that TIA-local denials be attributable to an authoritative upstream source remains valid.
- The current source evidence does **not** establish that a durable TIA-local audit source currently records every such rejection.
- Do not describe a TIA gateway/application audit record as already implemented or available for every branch.
- Until each branch is mapped to an existing authoritative source and tested, TIA-local denial coverage is **UNKNOWN / NOT_PROVABLE**.
- Do not fabricate a SecretAccessAuditEvent for a request that did not reach SecretAccessService, and do not create a parallel exception/audit queue as a workaround.

### 12.2 Foundation denial append failure

The current Foundation scoped-access denial path calls its audit append before returning/raising the denial result. If that append fails, the append exception may replace the intended access-denial classification. This is a separate Foundation-source issue; it is not fixed by the SecretAccessService contract or by the D01 operational state proposal.

D02 must add a Foundation-specific fault test and propose denial-preserving behavior that retains the original authorization denial while separately representing evidence/exception-channel failure. No runtime change or new permission is authorized by this draft.

### 12.3 SecretAccess event identity and append failure

The current SecretAccessAuditEvent model has no source event ID, operation ID, correlation ID, stream ID, sequence or schema version. The included in-memory audit sink does not prove durable acknowledgement. D02's proposed source-generated stable identity is a future requirement only; no identity may be backfilled into historical records by inference.

The current SecretAccessService path also records a denial before raising AccessDeniedError; if the audit sink raises, the append exception can replace the denial. Mutation methods can call the secret store before the terminal audit record. The existing D02 EC-12 technical contract and Architecture/Security review require denial preservation, durable intent/terminal acknowledgement and explicit UNKNOWN after possible effect. Those requirements remain open and are not implemented by this cross-class proposal.

### 12.4 Trusted incident and notification creation

The existing incident and internal notification primitives do not currently expose a trusted exact-Business creation path for a generic SecretAccess/TIA/Foundation audit exception. The SLA event handler is contract-specific and must not be reused by fabricating an SLA event. Local incident/inbox rows do not prove external delivery or an independent failure domain.

D01's state model correctly treats incident and notification/delivery as separate dimensions. D02 must define a trusted source/identity/scope contract only after the existing application boundaries, action-specific permission requirements and D01/D04/Architecture-Security reviews are reconciled. This draft does not authorize a new API, permission, notification type, provider or parallel queue.

### 12.5 Required EC-12 closure work

1. Map every TIA gateway local rejection branch to an existing authoritative event source, or record it as an explicit uncovered source gap pending a separately reviewed design.
2. Test Foundation scoped-access denial when its audit append fails; preserve the denial result and record the evidence failure separately.
3. Test SecretAccessService denial append failure and mutation-before-terminal-append failure; preserve denial and classify ambiguous post-effect outcome UNKNOWN.
4. Define stable SecretAccess event/operation identity before append, typed COMMITTED/REJECTED/UNKNOWN acknowledgements and same-identity read-back.
5. Define the trusted incident/notification creation boundary and separate local creation from external delivery.
6. Reconcile all EC12-EXC-01 through EC12-EXC-09 cases in the current D02/D01/D04/Architecture-Security working plan.

Until these items are reconciled and the versioned D02 contract is accepted through the required reviews, EC-12 remains a draft-only technical boundary. No runtime implementation, schema/API, permission, provider, credential, retention, deployment or production action is authorized.
