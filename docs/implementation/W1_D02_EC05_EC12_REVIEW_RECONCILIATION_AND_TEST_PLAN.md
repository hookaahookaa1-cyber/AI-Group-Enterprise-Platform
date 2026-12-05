# EC-05 / EC-12 Review Reconciliation and Exact-Head Test Plan

**Prepared:** 2026-12-04  
**Repository baseline:** `main` at `3346324fa129dd04205765d559be8ab4cbba292f`  
**Scope:** EC-05 Evidence, Records & Audit-History Access; EC-12 Secret Access & Credential Material Lifecycle Audit  
**Status:** DRAFT — review reconciliation and test design only; NOT an accepted D02 contract  
**Authority:** Owner explicitly granted merge authority in the TIA project conversation on 2026-12-04. This does not grant production activation, provider selection, new permissions, retention/legal decisions, credential custody, or authority to bypass assurance gates.

## 1. Purpose and boundary

This record reconciles the existing bounded D01, D04 and Architecture/Security review conditions against the current D02 EC-05/EC-12 draft and source evidence. It converts those conditions into an actionable exact-head test plan. It does not implement runtime behavior, approve a schema/API/provider, grant permissions, select storage topology, set retention, or establish production readiness.

The current `main` has advanced beyond the earlier PR #900 baseline through Activity Ledger commits. The inspected application/runtime code relevant to EC-05 and EC-12 has not been shown to change in that advance; all source line references and test assumptions must nevertheless be revalidated against the exact implementation commit before code changes or acceptance.

## 2. Existing bounded review dispositions

| Review | Existing disposition | Conditions relevant to EC-05 / EC-12 | What it does not establish |
|---|---|---|---|
| D01 EC-05–EC-11 | ACCEPT-WITH-CONDITIONS — operational handling only | Preserve UNKNOWN; quarantine unresolved content/metadata and failed compensation; preserve denial if audit append fails; no blind retry; partial history is NOT_PROVABLE | Technical contract acceptance, provider behavior, retention, production alerting or activation |
| D01 EC-12 | ACCEPT-WITH-CONDITIONS — F-01/F-02 operational handling only | Stable operation identity; quarantine ambiguous mutation; read-only same-identity status lookup only if provider contract proves it; denial survives denial-log failure; separate exception-channel failure | Provider idempotency/status guarantees, independent alert channel, production runbook/ownership |
| D04 EC-05–EC-11 | ACCEPT-WITH-CONDITIONS — records/provenance only | Keep content object, EvidenceRecord and Foundation AuditEvent distinct; preserve source identity; minimize metadata; no automatic orphan deletion; incomplete history is NOT_PROVABLE | Retention, classification tier, legal hold/deletion, historical-read/export permission, provider/storage topology |
| D04 EC-12 | ACCEPT-WITH-CONDITIONS — records/knowledge remit only | Preserve distinct source streams, immutable event/operation provenance, minimized metadata, separately governed historical read, preserve original outcome mappings and UNKNOWN gaps | Final sensitivity tier, retention/legal rules, historical-read permission, schema/provider approval |
| Architecture/Security EC-05–EC-11 | REVIEWED-WITH-BLOCKERS | Exact-scope evidence authorization; cross-scope negative tests; split content/metadata commit and lost-ack faults; snapshot-pinned history completeness | Technical contract acceptance, AD-040 assurance or production approval |
| Architecture/Security EC-12 | REVIEWED-WITH-BLOCKERS | TIA-local denial source coverage unresolved; Foundation denial append can replace denial; trusted actor/role/assignment binding; intent-before-effect and provider status; denial-preserving audit failure; operation-specific provider ambiguity; separate history-read authorization and failure-domain threat model | Independent security certification, AD-040, production assurance |

These records are internal bounded reviews. They are not formal AD-040 independent assurance and do not constitute accepted D02 cross-department contract.

## 3. Reconciled contract decisions required before implementation

### EC-05

1. Define and prove exact canonical Group/Company/Business ancestry resolution and authorization for each action: register, metadata read, integrity verify, and history read. A registered employee identity or uploader relationship is not sufficient by itself.
2. Keep registration, metadata read, content read, integrity verification, and history enumeration as distinct authorization actions. No new permission name or grant is approved by this test plan.
3. Keep Foundation EvidenceRecord, content-store object metadata, and Foundation AuditEvent as distinct records with traceable IDs and exact scope.
4. Define registration operation identity and provider-neutral PREPARED / CONTENT_PUBLISHED / METADATA_COMMITTED / REJECTED / UNKNOWN resolution. The current compensating delete is not a distributed atomic commit.
5. Integrity verification authorization must not be represented as a successful verification result. Authorization evidence and operation terminal evidence are separate.
6. History read must be snapshot-pinned, bounded, scope/filter/cursor bound, strictly ordered and terminally complete. Missing inventory, count/high-water, cursor or terminal proof means UNKNOWN / NOT_PROVABLE.

### EC-12

1. Preserve distinct Foundation AuditEvent, TIA gateway/application audit, and SecretAccessAuditEvent sources. A pre-Service denial must never be fabricated as a SecretAccessAuditEvent.
2. Resolve the Architecture/Security finding that TIA-local gateway rejection branches raise TIASecretAccessDenied but do not themselves prove an authoritative TIA audit append. Map each branch to an existing source or explicitly retain UNKNOWN; do not invent a new duplicate event stream.
3. Preserve trusted actor provenance across employee, principal, role, workload and assignment references. A role ID must not silently stand in for an employee/principal.
4. Require durable intent acknowledgement before sensitive mutation; define typed COMMITTED / REJECTED / UNKNOWN append acknowledgement and receipt binding event_id, stream_id, sequence and contract version.
5. Require stable operation_id and event_id across retries. If provider effect or terminal append is ambiguous, preserve UNKNOWN and prohibit blind retry; only a proven same-identity status resolution can close it.
6. Denial remains denial when denial-evidence append fails. The separate exception channel must itself be tested for unavailable/unknown behavior and must not share an unexamined failure domain.
7. Define per-operation behavior for write, activate, retrieve, list and retire. Provider exceptions after invocation do not automatically prove no effect.
8. Keep historical read separate from write; exact-scope authorization, purpose attribution and audit of history access remain open design questions.

## 4. Exact-head conformance test matrix

The following are REQUIRED test cases to implement after the contract and source interfaces are reviewed. They are test specifications, not claims that tests already exist or have passed.

| Test ID | Area | Setup / injected fault | Required assertions |
|---|---|---|---|
| EC05-AUTH-01 | Register | Authenticated/registered employee lacks exact target register permission | Denied before content-store call; no metadata/object published; denial source preserved |
| EC05-AUTH-02 | Register | Permission scoped to Business A; attempt Business B in same Company | Denied; no cross-Business object, metadata or digest disclosure |
| EC05-AUTH-03 | Register | Company A permission; target Business under Company B | Denied; canonical ancestry mismatch cannot be overridden by caller-supplied resource fields |
| EC05-AUTH-04 | Register | Stale/revoked assignment or missing actor binding | Denied or UNKNOWN fail-closed; no content publication |
| EC05-AUTH-05 | Metadata read | Uploader identity but no current exact-scope read permission | Denied unless a separately accepted legacy rule explicitly permits; no metadata leak |
| EC05-AUTH-06 | Integrity verify | Read permission but no verify permission | Denied before verification side effect; no verified/failed status mutation |
| EC05-AUTH-07 | History read | Exact scope mismatch or untrusted filter/snapshot fields | Denied; no records or count leakage |
| EC05-FAIL-01 | Register | Content put rejects before publication | REJECTED; no metadata or success audit |
| EC05-FAIL-02 | Register | Content put may commit but acknowledgement is lost | UNKNOWN; same operation identity lookup; no second put under new identity |
| EC05-FAIL-03 | Register | Metadata/audit transaction fails after content publication | Preserve evidence identity; safe compensation only where contract proves it; otherwise UNKNOWN/quarantine |
| EC05-FAIL-04 | Register | Compensation delete fails | Preserve primary error; explicit scoped orphan diagnostic; no automatic deletion |
| EC05-FAIL-05 | Register | Metadata/audit commit acknowledgement is lost | UNKNOWN; resolve exact event/evidence identity; no duplicate logical record |
| EC05-FAIL-06 | Verify | Verification executes; terminal audit append rejects or ack is lost | UNKNOWN; do not report final verified/failed without persisted terminal proof |
| EC05-DENY-01 | Foundation | Exact-scope denial; Foundation audit append raises | Caller still receives intended denial; append failure separately observable; no fail-open |
| EC05-HIST-01 | History | Page gap, duplicate sequence/event, out-of-order row or repeated cursor | UNKNOWN / NOT_PROVABLE; no absence or completeness claim |
| EC05-HIST-02 | History | Concurrent append after pinned high-water | Snapshot excludes later append; count/high-water and terminal proof reconcile |
| EC05-HIST-03 | History | Count mismatch, changed scope/filter, missing terminal proof or interrupted enumeration | UNKNOWN / NOT_PROVABLE |
| EC12-SOURCE-01 | TIA gateway | Each local task/capability/role/alias/Business denial branch | Identifies actual authoritative TIA source or remains explicitly UNKNOWN; no fabricated Secret event |
| EC12-SOURCE-02 | Foundation | Foundation denial before SecretAccessService | Foundation source only; no SecretAccessAuditEvent; denial preserved if Foundation audit sink fails |
| EC12-AUTH-01 | Dual authorization | Foundation allows, Secret policy denies; then reverse | Conjunctive gates; either denial blocks operation; source events remain distinct |
| EC12-ID-01 | Identity | Role ID, employee ID, principal and workload identity differ | Trusted mapping explicit; no payload override or silent substitution |
| EC12-INTENT-01 | Write/activate/retire | Intent append REJECTED | Provider mutation not invoked |
| EC12-INTENT-02 | Write/activate/retire | Intent append UNKNOWN | Provider mutation not invoked until same-identity status proves COMMITTED |
| EC12-ACK-01 | Write | Provider may commit; terminal append acknowledgement lost | UNKNOWN; stable operation identity; no blind retry or false rollback |
| EC12-ACK-02 | Activate | Provider may commit; terminal append rejected | UNKNOWN; same-identity status resolution only |
| EC12-ACK-03 | Retire | Provider may commit; terminal append unknown | UNKNOWN; no repeat retirement with a new operation ID |
| EC12-IDEM-01 | All mutations | Retry same operation_id and event_id | Prior result or explicit conflict; never a second logical operation/event |
| EC12-PROVIDER-01 | Provider | Exception after provider invocation | UNKNOWN unless provider contract proves no effect |
| EC12-READ-01 | Retrieve/list | Provider read occurs; terminal audit append fails | No secret in audit/error; preserve typed operation/audit ambiguity; no false success claim |
| EC12-DENY-01 | Secret service | Secret policy denies; denial audit sink raises | Caller receives AccessDenied; sink failure separate; protected operation not invoked |
| EC12-EXC-01 | Exception channel | Separate incident/exception append unavailable or ack lost | Denial remains denial; exception state UNKNOWN; no claim external alert delivered |
| EC12-MIN-01 | All | Inject secret bytes/token/private key/raw provider exception | None appears in event, logs, traces, errors, incident metadata or test snapshots |
| EC12-HIST-01 | Enumeration | Duplicate/gap/bad cursor/count mismatch/missing terminal proof | UNKNOWN / NOT_PROVABLE; strict scope and snapshot binding |
| EC12-HIST-02 | Enumeration | Concurrent append after pinned high-water | Stable snapshot; later event excluded; no false omission claim |

## 5. Test execution and evidence rules

- Run the focused tests and the configured enterprise acceptance workflow on the exact PR head SHA after each implementation change.
- Record command, environment, dependency lock/version, exact head SHA, exit status, test count and failure summary.
- A workflow success is evidence only for the jobs and tests actually executed. It does not prove independent durability, production provider behavior or AD-040 acceptance.
- Tests using in-memory/fake sinks must be labeled reference/conformance tests; they do not prove production persistence or independent failure domains.
- Add fault-injection tests at every relevant transaction, object-store, provider, audit append, acknowledgement, exception-channel and history-pagination boundary.
- No retry test may silently use a new operation/event identity.
- Negative tests must assert both denial and absence of protected side effects/data disclosure.

## 6. Review reconciliation / closure table

| Review condition | Closure evidence required | Status |
|---|---|---|
| D01 EC-05 UNKNOWN/quarantine/no blind retry | Exact fault tests plus operator/runbook behavior; no production activation inferred | OPEN |
| D01 EC-12 F-01/F-02 | Per-mutation ambiguity tests, denial preservation, exception-channel failure test and safe status-resolution contract | OPEN |
| D04 EC-05 content/evidence/history provenance | Record identity/source mapping, minimization tests, snapshot completeness tests and historical access design | OPEN |
| D04 EC-12 identity/history/minimization | Versioned provenance mapping, access-history design, metadata allowlist and enumeration proof | OPEN |
| Architecture/Security EC-05-001/002 | Exact-scope authorization and content/metadata/history failure tests | OPEN |
| Architecture/Security EC-12 A1–A8 | TIA denial-source mapping, actor binding, durable intent/provider status, denial preservation, per-operation outcomes, historical-read authorization and threat/failure-domain review | OPEN |
| Formal AD-040 | Independently appointed reviewer, explicit mandate/scope, evidence access and completed independent report | NOT ASSIGNED / NOT STARTED |
| D02 contract acceptance | Reconciled versioned contract approved by all required functions after exact source mapping/tests | OPEN |

## 7. Current repository and authorization status

- Owner merge authority is now explicitly granted in the project conversation; this supersedes the prior no-merge restriction.
- Merge authority does not waive exact-head review, test evidence, review reconciliation or reserved production gates.
- No runtime code, schema, permission, provider, credential, retention, legal-hold/deletion, deployment or production activation change is included in this document.
- The three mandatory production gates remain OPEN / NOT PROVEN: independent durable recovery-record store; separation of administrative privileges from the local DB administrator boundary; Owner-approved retention, backup and restore policy with operational evidence.
- Production readiness remains NOT PROVEN.

## 8. Required next sequence

1. Complete exact source/call-site map for every EC-05 and EC-12 action and all pre-service denial branches.
2. Reconcile D02 contract against all D01, D04 and Architecture/Security conditions; issue a versioned candidate for review rather than implementing around unresolved contract terms.
3. Obtain actual software-based review where the dedicated Copilot review endpoint or another independent reviewer is available; do not represent internal review as AD-040.
4. Implement the conformance tests on a separate test-only branch after interface/design review.
5. Only then propose minimal runtime changes with exact-head tests and independent review.
6. Merge eligible documentation/test-only PRs when their exact base/head, reviews and checks are clean. Do not merge runtime changes while contract blockers remain.


## 9. EC-12 ToolBroker → Secret Gateway integration characterization (2026-12-05)

**Evidence source:** PR #911, merged as `76c8bd9ae2ee07b9b4eae58e773b3eb11f359544`; exact tested head `65ca1360cbf344f5009134ac2e0457e256b91ff8`. The Enterprise Batch Acceptance and append-event checks completed successfully on that exact head.

The merged test module `tests/test_tia_ec12_broker_gateway_integration_probes.py` adds six characterization probes using the real `ToolBroker`, `TIAFoundationSecretGateway`, and `SecretAccessService`, with test-only in-memory stores and sinks:

| Probe | Observed current behavior | Contract implication |
|---|---|---|
| First Foundation authorization denies | Rejection occurs before invocation-ledger claim and before TIA `started`; no TIA audit event, SecretAccess event or adapter entry is observed | Do not claim durable pre-start denial evidence. Source provenance exists in the thrown authorization path, but durable correlated audit proof is NOT PROVEN |
| Second Foundation authorization denies inside gateway | TIA `started` is present; gateway emits no SecretAccess event; broker records generic `outcome_unknown`; adapter is not entered | Known pre-Service denial is currently collapsed into generic UNKNOWN after TIA start. Requires D02 source/terminal mapping; no fabricated SecretAccess event |
| SecretAccess policy denies | SecretAccess service records its own `denied` event; TIA broker records `started` then generic `outcome_unknown`; adapter is not entered | Preserve the distinct SecretAccess denial source and reconcile cross-stream terminal classification |
| Secret retrieval succeeds | Foundation authorizer called twice; SecretAccess records `allowed`; adapter enters once; TIA records `started` then `completed` | Characterizes the current happy path only; in-memory sinks do not prove durability or independent failure domains |
| Adapter fails after secret retrieval | SecretAccess `allowed` exists; broker marks ledger `outcome_unknown`; TIA terminal event is generic `outcome_unknown`; same-key replay is blocked | No blind retry; provider/adapter ambiguity remains UNKNOWN absent a proven status-resolution contract |
| TIA `started` append raises | Gateway and adapter are not entered; unstarted invocation claim is released | Does not prove typed durable append acknowledgement or ambiguous-ack resolution |

**Important test boundary:** the probes are characterization evidence for current code behavior. They do not establish D02 contract acceptance, typed append receipts, independent audit durability, complete enumeration, production provider semantics, or AD-040 assurance. In-memory test adapters are not production evidence.

**Correction to pre-Service denial wording:** a first Foundation rejection before TIA `started` currently has no observed TIA audit append in the ToolBroker path. A second Foundation rejection inside the gateway occurs after `started` but before SecretAccessService and is currently represented by generic `outcome_unknown`. Neither case may be represented by a fabricated `SecretAccessAuditEvent`. Missing source/terminal proof remains UNKNOWN / NOT PROVABLE.

**Remaining EC-12 gaps:** pre-start denial evidence and correlation; known pre-Service denial terminal classification after `started`; typed append acknowledgement and stable event/operation identity; append failure and ambiguous acknowledgement behavior; complete source mapping across all early ToolBroker branches; history snapshot/completeness proof; D02 A1–A10 reconciliation; and independent AD-040 review.

No runtime behavior, schema, permissions, provider, credential, retention, deployment or production state was changed by these tests.


## 10. EC-12 terminal TIA audit acknowledgement-loss characterization (2026-12-05)

**Evidence source:** PR #915, test-only characterization extension to `tests/test_tia_ec12_broker_gateway_integration_probes.py`.

The new probe injects a terminal TIA audit sink that appends the `completed` event and then raises, modeling an ambiguous acknowledgement after the append. The current ToolBroker call order is: adapter result received, invocation ledger marked `completed`, then terminal TIA audit append attempted. The probe records the resulting behavior:

- The adapter is entered once and SecretAccess records `allowed`.
- The fake TIA sink contains `started` and `completed`, but raises to simulate lost acknowledgement.
- ToolBroker returns an error indicating terminal audit reconciliation is required, while the invocation ledger remains `completed`.
- A subsequent same-key read-only invocation returns the cached result and appends `idempotent_replay`; it does not re-enter the adapter.
- Secret material remains absent from both audit streams.

**Contract implication:** the current in-memory behavior does not implement a typed COMMITTED / REJECTED / UNKNOWN acknowledgement or a distinct terminal-audit reconciliation state. It leaves the ledger `completed` and permits read-only cached replay after the caller observed an error. This is characterization only; it is not an accepted D02 outcome. D02 must decide how a post-effect terminal append with ambiguous acknowledgement is represented and resolved before runtime behavior changes.

The fake sink is in-memory and deliberately models append-then-raise; it does not prove any real store's durability, acknowledgement semantics, or failure domain. No runtime behavior, schema, permissions, provider, retention, credential, deployment or production state is changed.


## 11. SecretAccessService audit-append failure characterization (2026-12-05)

**Evidence source:** PR #917, test-only probes in `tests/test_secret_provider.py`.

Two failure-injection probes exercise the actual `SecretAccessService` with a test-only audit port that raises on every append:

1. **Authorization denial append fails.** With no explicit `secret.read` grant, `_authorize` attempts to append `SecretAccessAuditEvent(outcome="denied")` before raising `AccessDeniedError`. When the append raises, the caller receives the audit sink's `RuntimeError` instead of the intended access-denied result. The secret store is not read. The denial decision remains fail-closed, but its caller-facing classification is replaced by the audit failure.
2. **Allowed retrieval terminal append fails.** With an explicit read grant and an active secret, the service reads the secret material from the store, then attempts to append `outcome="allowed"`. When that append raises, the caller receives the audit sink's error and no `SecretMaterial` is returned to the caller; the store read has nevertheless occurred. The test verifies the sentinel secret does not appear in the exception or audit-attempt representation.

**Contract implication:** current SecretAccessService behavior does not preserve the intended denial classification when denial evidence append fails, and a post-read audit append failure is not represented by a typed terminal acknowledgement or explicit UNKNOWN state. The tests do not claim that a provider-side read has an externally visible mutation; they establish only that the protected store read occurred before the audit failure. D02 must specify denial-preserving behavior, the separate exception/alert channel and its own failure semantics, and typed outcome/acknowledgement handling before runtime changes.

**Evidence boundary:** the audit sink and secret store are in-memory test fixtures. This does not prove durable storage, independent failure domains, production secret-manager semantics, or alert delivery. No runtime code, schema, permission, provider, retention, credential, deployment or production setting is changed.


## 12. EC-12 operational exception-channel source map (2026-12-05)

**Evidence source:** current-main inspection of `src/ai_group_platform/incidents.py`, `src/ai_group_platform/incident_workflow.py`, `src/ai_group_platform/internal_notifications.py`, `src/group_operating_systems/tasks/sla_incident_linkage.py`, and their focused tests.

### Existing components and exact boundaries

| Component | Current source capability | Boundary relevant to SecretAccess audit failure |
|---|---|---|
| `SQLiteIncidentRegistry.open_or_get` | Low-level Business-keyed incident creation/deduplication using Business, service, fingerprint, severity and bounded reason code; supports caller-owned transaction with `commit=False` | Does not accept trusted request context or perform authorization itself. It is a storage primitive, not a generally authorized exception-creation API |
| `IncidentApplicationService` | Trusted-context, exact-Business reads/listing and action-specific lifecycle transitions | Exposes `get`, `list_active`, and `transition`; no trusted incident-open/create method is present in the inspected implementation |
| `HealthIncidentBridge.record_snapshot` | Projects non-healthy `HealthSnapshot` checks into deduplicated Business incidents | Caller supplies Business ID; snapshot checks are keyed by service and do not themselves carry exact Group/Company/Business scope. It is health projection, not a Secret audit exception adapter or alert delivery path |
| `SLABreachIncidentEventHandler` | For the exact `operations.sla.breach.confirmed` event contract, creates/deduplicates an incident and writes SLA inbox marker plus optional internal notification in one shared SQLite transaction | Domain-specific to confirmed SLA breaches with required SLA evidence/version fields. It is not a generic handler for SecretAccess append failures and must not be repurposed by fabricating an SLA event |
| `SQLiteInternalNotificationInbox.create_incident_notification` | Low-level Business/Company/Group-bound role-queue notification creation, participating in a caller transaction | Creation method itself has no trusted-context authorization. The trusted `InternalNotificationService` covers read/acknowledge/resolve; inspected creation is performed by the SLA handler |
| External notification/paging | No connected delivery provider or on-call path identified in the inspected components | Local incident/notification persistence is not evidence of external alert delivery, paging, acknowledgement or operational escalation |

### Resulting D02/D01 gap

The existing systems are reusable building blocks, but the inspected code does **not** yet expose an authorized, exact-Business incident-open plus notification-creation interface for a SecretAccess audit-append exception. Directly calling the low-level registry or notification inbox would bypass the trusted application boundary; routing the failure through the SLA handler would misstate the source and event contract. The current evidence therefore does not prove an operational exception/alert path for EC-12.

D02/D01 must reconcile a source-owned, exact-scope and authorized linkage to the existing incident and notification systems, including stable source event identity, idempotent creation, transaction ownership, role-queue assignment and independent failure/acknowledgement semantics. Architecture/Security must establish the actual failure-domain separation. Do not add a parallel exception queue, fabricate a SecretAccessAuditEvent for pre-service denials, fabricate an SLA event, or claim that a local incident/notification row means an alert was delivered.

### Evidence limits

The inspected SQLite registries/inboxes are local reference capabilities. Their shared-connection transaction tests establish local atomicity for the SLA event path only; they do not establish independent durable storage, production alert delivery, on-call ownership, or AD-040 assurance. No runtime/API/schema/permission/provider/retention/credential/deployment/production change is included.

## 10. EC-12 exception-channel and incident/inbox source reconciliation (2026-12-05)

**Status:** Source-grounded design reconciliation only. This section is part of the DRAFT working plan; it is not an accepted D02 contract, runtime implementation authorization, production incident procedure, or proof of external alert delivery.

### 10.1 Current source observations

The current-main review of `src/ai_group_platform/incidents.py`, `src/ai_group_platform/incident_workflow.py`, `src/ai_group_platform/internal_notifications.py`, `src/group_operating_systems/tasks/sla_incident_linkage.py`, and their focused tests establishes the following bounded facts:

1. `SQLiteIncidentRegistry.open_or_get` can create/deduplicate a local Business incident and can participate in a caller-owned transaction with `commit=False`. It is a low-level persistence primitive; it does not itself verify trusted request context, exact Group/Company/Business ancestry, or an action-specific permission. Its OPENED event currently uses the system actor marker `SYSTEM`.
2. `IncidentApplicationService` exposes trusted, exact-Business `get`, `list_active`, and lifecycle `transition` operations. It does not expose a trusted incident-open/create operation. The existing action-specific permissions cover read and lifecycle transitions; this review does not approve a new permission.
3. `SQLiteInternalNotificationInbox.create_incident_notification` is a low-level write that can participate in the caller's transaction. Its current implementation emits the fixed notification type `SLA_INCIDENT_OPENED` and defaults to `D01_OPERATIONS_REVIEW`; it does not validate a trusted actor, canonical scope ancestry, or authorization itself.
4. `InternalNotificationService` provides trusted exact-Business inbox reads and acknowledge/resolve operations, with role-queue membership checked against active Foundation assignments. It does not provide a trusted notification-creation API.
5. `SLABreachIncidentEventHandler` is explicitly bound to `operations.sla.breach.confirmed` schema version 1 and the SLA payload contract. It atomically links the SLA source event, incident, SLA inbox marker, and optional internal notification on one shared SQLite connection. Reusing this handler or fabricating an SLA event for a SecretAccess audit exception would misstate source provenance and is prohibited.
6. The shared internal inbox is a local reference capability. It does not call an external email, SMS, pager, webhook or chat provider; it provides no external delivery receipt, paging acknowledgement, escalation timer, or on-call ownership evidence.

### 10.2 EC-12 consequence

The current components are reusable primitives, but they do not establish a trusted, source-neutral path for a SecretAccess/TIA/Foundation audit-append exception to:
- preserve the originating source event/operation identity and exact Business scope;
- create or deduplicate an incident through an authorized application boundary;
- create a corresponding role-queue notification under a reviewed event/type contract;
- atomically coordinate incident, source-linkage and local notification state where the approved persistence boundary permits; and
- expose a separately observable COMMITTED / REJECTED / UNKNOWN result for incident/inbox recording and any later delivery attempt.

Do not call the low-level registry or inbox directly from a secret gateway as a workaround. Do not create a parallel exception queue, reuse the SLA-only handler, fabricate a SecretAccessAuditEvent for a pre-Service denial, or claim that a local inbox record proves an external alert was delivered.

### 10.3 Required design decisions before runtime work

D02, D01, D04 and Architecture/Security must resolve within their mandates:

1. **Source contract:** define the bounded exception event classes and source ownership for TIA-local rejection, Foundation authorization denial, SecretAccess append failure, and ambiguous terminal audit acknowledgement. Preserve original source IDs, operation IDs, trusted correlation/causation references, and normalized reason codes; exclude secrets, tokens, raw exception text, provider payloads and secret-bearing request data.
2. **Trusted creation boundary:** define the trusted actor/system-principal model, exact canonical Group/Company/Business binding, authorization policy, and whether the source event is accepted only from an authenticated internal producer. Do not infer a permission name or grant from this plan.
3. **Deduplication and atomicity:** define a stable incident fingerprint and notification identity bound to the source event/operation. Specify same-identity replay, conflict behavior, transaction ownership, and the result when incident creation succeeds but notification creation or commit acknowledgement fails.
4. **Failure semantics:** define COMMITTED / REJECTED / UNKNOWN for local incident creation, notification creation, and any separate delivery provider. A shared SQLite transaction in tests is not proof of production durability or independent failure domains.
5. **Recipient and responsibility:** define the approved queue-to-role mapping, active assignment check, and operational ownership/escalation. The existing `D01_OPERATIONS_REVIEW` default is not blanket authorization or proof that an accountable responder is staffed.
6. **External delivery:** decide separately whether an external delivery adapter is required, its independent failure-domain assumptions, delivery receipt semantics, retry/idempotency, escalation and monitoring. No provider, scheduler, on-call rota or paid service is selected here.
7. **Recovery and evidence:** define reconciliation for missing, duplicate, delayed and ambiguous incident/notification records; preserve UNKNOWN until a source-of-record lookup or authenticated receipt resolves it. Establish what evidence D01 can use operationally without claiming completeness beyond inspected sources.

### 10.4 Required conformance cases (not yet implemented or passed)

- EC12-EXC-01: each source class retains its authoritative provenance; pre-Service rejection creates no SecretAccessAuditEvent.
- EC12-EXC-02: untrusted producer, wrong Group/Company/Business ancestry, inactive actor/assignment, and unauthorized creation fail before incident or inbox writes.
- EC12-EXC-03: duplicate delivery with the same source event/operation identity returns the same incident and notification; conflicting reuse is rejected.
- EC12-EXC-04: incident write succeeds but notification write fails; shared-transaction rollback leaves neither partial record, or an approved non-atomic design records UNKNOWN and reconciles without duplicate creation.
- EC12-EXC-05: commit succeeds but acknowledgement is lost; retry/status lookup resolves the same identities without duplicate incident or notification.
- EC12-EXC-06: local inbox creation succeeds but external delivery is rejected/unknown; local creation and delivery states remain distinct and no false delivered status is recorded.
- EC12-EXC-07: role queue has no active exact-Business assignee; notification remains undelivered/unacknowledged and the system does not infer an operator response.
- EC12-EXC-08: secret values, tokens, raw exception text and provider payloads are absent from incident fields, notification content, audit metadata and error surfaces.
- EC12-EXC-09: alert-channel failure while preserving an authorization denial never converts the denial into allow or replaces its caller-facing denial classification.

These are proposed test specifications only. They must be reconciled with the accepted versioned D02 contract and reviewed interfaces before implementation. No new runtime API, schema, permission, provider, retention rule, credential, scheduler, deployment or production operation is authorized by this section.


## 13. EC-12 exception-channel nine-case evidence reconciliation (current-main review, 2026-12-05)

**Reviewed baseline:** `main` at `3f6ad067e322ad204f24aa29d5e2b072d04d692f`.  
**Disposition:** source-backed status reconciliation only. This section does not accept D02 v1.1, authorize runtime/API/schema/permission/provider changes, or establish AD-040 assurance.

The nine proposed EC12-EXC cases in §10.4 were compared with the current incident, trusted workflow, notification, SLA-linkage, SecretAccess and ToolBroker code/tests. Status terms below describe only the evidence listed; they are not phase acceptance.

| Case | Current evidence on inspected main | Status against proposed case | Remaining proof / accountable work |
|---|---|---|---|
| EC12-EXC-01 — authoritative source provenance | PR #911 ToolBroker→gateway→SecretAccess characterization distinguishes first Foundation denial, second Foundation denial after TIA start, SecretAccess denial, success and adapter failure. PR #914 characterizes early ToolBroker rejection branches. PR #918/#921 map incident/notification source boundaries. | **PARTIAL** — selected paths are characterized; full durable TIA-local pre-Service denial coverage is not proved. | D02 must map every local rejection to an existing authoritative source and terminal outcome. Preserve UNKNOWN where no durable evidence exists; never fabricate a SecretAccessAuditEvent for a pre-Service denial. |
| EC12-EXC-02 — trusted exact-scope creation | `IncidentApplicationService` exposes trusted exact-Business get/list/transition, not incident creation. `InternalNotificationService` exposes trusted inbox read/acknowledge/resolve, not trusted creation. `SQLiteIncidentRegistry.open_or_get` and `SQLiteInternalNotificationInbox.create_incident_notification` are low-level writes without trusted context/authorization. | **NOT PROVEN for creation**; trusted read/lifecycle boundaries exist. | D02 must specify a trusted source-neutral creation boundary; D01 confirms operational ownership; Architecture/Security verifies ancestry, active identity/assignment and exact Business authorization before any write. Do not call low-level stores directly from the Secret gateway. |
| EC12-EXC-03 — stable identity and deduplication | SLA handler deduplicates by source `event_id`; incident registry deduplicates active Business/service/fingerprint; notification inbox has unique (source_event_id, recipient_kind, recipient_ref) and deterministic notification ID. | **PARTIAL — SLA-specific local behavior only.** | No generic Secret/TIA/Foundation exception contract binds source event, operation, incident and notification identities. Define same-identity replay and conflicting reuse semantics before implementation. |
| EC12-EXC-04 — incident/notification atomicity | `SLABreachIncidentEventHandler` uses one shared SQLite transaction for SLA inbox, incident and optional notification. Existing failure-injection test proves notification-write failure rolls back those SLA-path rows and a subsequent replay succeeds. | **PROVEN only for the SLA-specific SQLite reference path; NOT PROVEN for EC-12.** | Do not repurpose the SLA event contract. D02 must define whether EC-12 uses an approved shared transaction or a non-atomic UNKNOWN/reconciliation protocol; D04 preserves source provenance. Production durability is not established. |
| EC12-EXC-05 — lost commit acknowledgement | Existing SLA same-event replay and notification transition idempotency tests cover known local replay. No inspected test proves commit-success/ack-lost resolution for a generic incident+notification creation using stable cross-record identities and typed COMMITTED/REJECTED/UNKNOWN acknowledgement. | **NOT PROVEN.** | Define stable IDs, typed append/commit receipt and same-identity read-back/status resolution. No blind retry or new identity after ambiguity. |
| EC12-EXC-06 — external delivery separation | Current internal notification inbox persists local role-queue records; no external delivery provider, paging receipt, escalation timer or staffed on-call path is established. | **NOT STARTED / NOT PROVEN.** | Keep local creation, external delivery and human acknowledgement as separate states. Any future delivery adapter requires separate approval, failure-domain review and delivery-receipt semantics; no provider or paid service is selected. |
| EC12-EXC-07 — exact-Business role queue membership | `FoundationRoleQueueMembershipAdapter` maps queues explicitly to Foundation role IDs and checks active assignments at exact Group/Company/Business scope. Tests cover inactive identity/assignment, unknown queue and cross-scope rejection. | **PARTIAL — membership/read authorization only.** | This does not prove delivery, assignment creation, staffed response or on-call. Keep notification NEW/unacknowledged unless a trusted eligible assignee actually acts. |
| EC12-EXC-08 — secret and exception metadata minimization | SecretAccess failure characterization in PR #917 proves the tested sentinel material is not returned in the tested append-failure exception/audit-attempt path. Incident and notification schemas store bounded reason/type/identity fields rather than free-form provider payloads. D04 requires metadata-only provenance. | **PARTIAL — component-level only; no end-to-end EC-12 exception path exists.** | Add field-allowlist/redaction conformance when the trusted exception contract is accepted; inspect errors, traces, incident fields, notification fields and exports. Never persist secret bytes, tokens, raw exception text or provider payloads. |
| EC12-EXC-09 — denial preservation under exception-channel failure | PR #917 characterizes SecretAccess denial-audit append failure replacing the caller-facing AccessDeniedError with the sink RuntimeError. Architecture/Security also identifies Foundation scoped-denial audit append as a possible denial-replacement path. No separate EC-12 exception channel is established. | **KNOWN GAP / CURRENTLY NON-CONFORMANT.** | D02 must preserve the original denial independently of evidence/alert append. D01 defines UNKNOWN exception handling; Architecture/Security establishes independent failure domains; test both denial-sink and exception-channel failures. No fail-open behavior. |

### 13.1 Cross-department ownership and decision boundary

- **D05 Legal & Governance:** policy steward for source/event classification and the existing EC-12 denial/UNKNOWN control objectives; no new event class or legal retention rule is created here.
- **D02 Technology & AI Systems:** technical custodian for the versioned source-neutral contract, trusted creation boundary, stable identities, transaction/acknowledgement semantics and conformance suite.
- **D01 Operations & Organizational Management:** owns operational quarantine, incident lifecycle, queue/response workflow and runbook requirements; local inbox state is not proof of external delivery or staffed response.
- **D04 Learning, Development & Knowledge Management:** preserves source provenance, record identity/history and minimization; no retention, legal hold, deletion or historical-read permission is approved.
- **Architecture/Security:** must close exact-scope authorization, threat model and actual failure-domain separation; current review remains REVIEWED-WITH-BLOCKERS.
- **AD-040:** independent assurance remains NOT_ASSIGNED / NOT_STARTED. The assistant's own D02/D01/D04/Architecture-Security preparation cannot serve as independent assurance.

### 13.2 Dependency-safe next actions

1. D02 reconciles the nine case outcomes above with the existing D02 v1.1 A1–A10 list and names the exact source/event/operation/incident/notification identities without introducing a parallel queue.
2. D01 and D04 confirm the bounded operational and records conditions after the D02 revision; do not expand their prior conditional dispositions by implication.
3. Architecture/Security reviews the revised trusted creation boundary, exact Business ancestry, shared-vs-separate transaction model and independent failure domains.
4. Prepare the AD-040 evidence package and independent reviewer scope; do not mark assurance started or accepted until an eligible reviewer with personnel/reporting separation is formally established.
5. Only after the versioned cross-department contract and required reviews are accepted may a separate implementation proposal and exact-head conformance tests be authorized. W1/#521 remains OPEN / BLOCKING W2.

