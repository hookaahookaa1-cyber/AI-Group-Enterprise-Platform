# D01 W1 — Audit Acknowledgement, Quarantine & Incident State Model (Draft)

**Document type:** D01 operational workflow proposal — review draft only  
**Date:** 2026-12-05  
**Status:** DRAFT / NOT OPERATIONALLY ACCEPTED  
**Operational owner:** D01 Operations & Organizational Management  
**Technical custodian:** D02 Technology & AI Systems  
**Policy steward:** D05 Legal & Governance  
**Records consultation:** D04 Learning, Development & Knowledge Management  
**Independent assurance:** AD-040 (NOT ASSIGNED / NOT STARTED)  
**Responsibility basis:** DEC-W1-001 and DEC-AUTH-001  
**Technical input:** W1_D02_VERSIONED_AUDIT_EVENT_ENVELOPE_AND_SOURCE_CORRELATION_DRAFT.md  
**Source baseline:** current main at fbd9390e8aaad48c6d86d85ed5f33220805fe458

> This document proposes operational states and handoffs only. It does not approve D02's technical contract, a runtime state machine, schema/API, permission, incident-creation API, notification provider, replay/restore authority, staffing appointment, severity threshold, retention value, production runbook or production activation.

## 1. Purpose and D01 decision boundary

D01 owns the operational workflow for acknowledgement, exception coordination, quarantine, incident handling, operator handoff and runbook design across W1 GAP-06/GAP-07 and related audit/recovery paths.

The operating model must preserve separate evidence sources and their acknowledgements. A single green status must not hide a missing Foundation append, unconfirmed witness receipt, incomplete history enumeration, unresolved recovery write or failed incident/notification handoff.

D01's operational proposal is therefore:

1. Track each source boundary independently.
2. Treat UNKNOWN as an actionable hold state, not as success, failure or permission to retry.
3. Quarantine only the affected operation/resource/stream boundary supported by evidence; do not silently widen the quarantine to unrelated Businesses or services.
4. Preserve authorization denials even if denial evidence or exception-channel recording fails.
5. Reuse existing Group incident/outbox/internal-notification capabilities only through a trusted, exact-scope application boundary. Do not write directly to low-level persistence or create a parallel exception queue.
6. Keep execution, coordination, evidence custody, independent review and Owner decision authority separate.

This proposal is consistent with D01-W1-EC01-EC04-001, D01-W1-EC05-EC11-001, D01-W1-EC12-001 and the W1 Foundation Audit/Identity/Recovery Operations Runbook. It does not supersede those bounded reviews.

## 2. Independent operational dimensions

For every relevant logical operation, maintain the following dimensions separately. A later stage must not overwrite or imply the state of an earlier or parallel stage.

| Dimension | Examples of evidence | Operational rule |
|---|---|---|
| Business/source operation | Source operation identity, exact action, effect status | Preserve the source's actual known result; if effect may have occurred but is not proven, classify UNKNOWN |
| Source audit append | Source event identity and authoritative append acknowledgement | Do not claim the event was recorded without exact source confirmation |
| Foundation relay/append | Source outbox identity and exact Foundation event read-back/receipt | A relay attempt or local outbox transition is not destination confirmation |
| Group Tool witness | Event/stream/sequence/hash, PREPARED intent, COMMITTED receipt | Witness state is distinct from source and Foundation states; no unwitnessed fallback where witness is required |
| Recovery/history proof | Manifest, snapshot/high-water, ordered pages, signed receipt/checkpoint and verification result | Incomplete enumeration is UNKNOWN / NOT_PROVABLE; valid source assertion alone is not independent durability |
| Incident coordination | Incident identity, scope, owner/role queue, timeline | Incident existence does not prove technical resolution or external alert delivery |
| Notification/delivery | Local inbox identity, delivery attempt and authenticated external receipt where available | Local inbox row is not an external delivery receipt; keep local creation and delivery separate |

A single operation may have multiple source records. Preserve each source identity and link them only through trusted operation/correlation/causation references defined by the approved D02 contract. Do not merge records or count relay copies as separate logical business operations.

## 3. Acknowledgement vocabulary and interpretation

The D02 draft proposes COMMITTED, REJECTED and UNKNOWN for each independent append boundary. D01 adopts these only as proposed operational interpretation, pending D02 and Architecture/Security review:

| State | Meaning | D01 action |
|---|---|---|
| COMMITTED | The authoritative source confirms the exact immutable record/identity at that boundary | Record the receipt/read-back reference and proceed only to the next separately required boundary |
| REJECTED | The authoritative source proves the record was not committed at that boundary | Preserve the rejection and determine whether a same-identity retry is permitted by the approved source contract |
| UNKNOWN | The write may have occurred, but the acknowledgement/read-back is absent, incomplete or contradictory | Hold/quarantine the affected operation; investigate by read-only same-identity status lookup where supported; no blind retry |

These states are per boundary, not a global operation status. For example:
- Source COMMITTED + Foundation UNKNOWN does not mean Foundation COMMITTED.
- Foundation COMMITTED + witness UNKNOWN does not mean witnessed.
- Witness COMMITTED + recovery history incomplete does not mean the history is complete.
- Incident OPEN + local notification CREATED does not mean an external responder was notified.

A cryptographically valid receipt authenticates the statement made by its issuer. It does not, by itself, prove independent physical durability, separate administration, retention completeness or restore readiness.

## 4. Operational disposition states

The following D01 labels describe the operator's current handling posture. They do not replace the source-specific acknowledgement states.

| D01 posture | Entry condition | Required handling | Exit condition |
|---|---|---|---|
| HEALTHY | Every evidence boundary required for the specific class/operation is confirmed and no unresolved conflict/gap exists | Continue within existing authorization and service scope | A new failure, gap or ambiguity changes posture |
| DEGRADED | A required dependency is unavailable or a non-terminal control is impaired, but the affected operation's effect is known and safely contained | Preserve pending records; record the dependency and scope; follow approved continuity policy only | Dependency recovers and exact pending evidence is reconciled, or an authorized decision accepts the documented degraded mode |
| UNKNOWN OUTCOME | A source mutation, append, relay, witness or recovery write may have taken effect but terminal evidence is unresolved | Hold/quarantine same identity; read-only status investigation; no new identity or blind mutation retry | Same-identity evidence resolves the outcome, or it remains quarantined/escalated |
| INTEGRITY CONFLICT | Same immutable identity has conflicting content/scope/hash/sequence, or trusted sources contradict each other | Quarantine affected record/stream; preserve all evidence; independent investigation | Conflict resolved by authorized, independently reviewed evidence; never auto-repair |
| UNAVAILABLE | Required source, verifier, trust material or operational channel cannot be reached or trusted | Fail closed for operations that require it; preserve source pending state; record unavailability | Source returns and same-identity verification/reconciliation completes |

D01 must not invent a numeric threshold, severity, retry count, paging target, response-time objective, RTO/RPO or retention duration. If no approved policy defines one, record the gap for D05/Owner decision.

## 5. First-response workflow

When an audit, outbox, witness, recovery, identity or exception-channel alarm is observed:

1. **Preserve** the original source identity, operation identity, correlation/causation references, exact scope, action, source outcome and timestamps. Do not generate a new identity to hide ambiguity.
2. **Authenticate and scope** the coordinator and any investigator. Revalidate exact Group/Company/Business authorization for each read or action. Incident assignment is not a permission grant.
3. **Classify** each affected evidence dimension independently using the vocabulary in §§3–4. Do not mark the entire workflow healthy because one component succeeded.
4. **Contain** the smallest supported boundary: operation, resource, Business, stream or dependency. Do not broaden impact without evidence.
5. **Open or link an incident** only through an approved trusted application interface with exact scope, authenticated producer/actor, stable incident identity and idempotent same-identity behavior. The current low-level registry and inbox primitives must not be called directly as a workaround; the generic SecretAccess exception-creation gap remains open in the source reconciliation.
6. **Notify internally** only through an authorized role queue/application boundary. Record local notification creation separately from delivery. Do not claim external paging, email, SMS or human acknowledgement without a trusted receipt.
7. **Investigate read-only** using the same source event/operation/intent/receipt/manifest identity. Preserve UNKNOWN where source completeness or status proof is missing.
8. **Escalate** unresolved conflicts, unavailable trust material, possible cross-scope effects, privileged identity/credential incidents, recovery/restore decisions and any Owner-reserved matter through the existing authority framework.
9. **Record** actions, evidence references, executor, coordinator, reviewer, timestamps and residual uncertainty without copying secrets, tokens, raw provider responses or unredacted exception text.

## 6. Retry, replay, quarantine and restore rules

### 6.1 Retry

A retry may be considered only where the authoritative source proves the prior operation did not commit, the source contract explicitly supports same-identity retry, the exact scope is freshly authorized and the retry preserves the original idempotency identity and immutable content. If any condition is missing, retain UNKNOWN/QUARANTINED.

### 6.2 Replay

Replay is not an operator convenience. It requires:
- a source-specific replay contract;
- the same original source/operation identity and exact content;
- fresh authorization for the exact scope and action;
- an approved operational request/review path;
- evidence that replay cannot duplicate an external effect;
- a new audit trail for the replay decision and result.

This draft grants no replay permission and no new replay capability.

### 6.3 Quarantine

Quarantine is a control posture, not a deletion or repair action. Preserve:
- original source records and immutable IDs;
- conflicting observations and receipts;
- exact scope and affected stream/resource;
- reason code and time first observed;
- coordinator/executor/reviewer references;
- current UNKNOWN/CONFLICT evidence state.

Do not delete, rewrite, synthesize, skip sequence numbers, reset epochs, lower checkpoints or silently release a quarantine.

### 6.4 Restore

Restore remains a separately governed Owner-reserved action. A VERIFIED_MATCH recovery assessment does not itself authorize restore or release append. Keep append blocked until complete recovery verification, independent review, exact-scope authorization and a separate approved restore decision/evidence record exist.

## 7. Roles and separation of duties

| Role | D01 operational responsibility | Separation rule |
|---|---|---|
| Incident coordinator | Open/link and coordinate the incident, preserve timeline, assign authorized work | Does not approve own privileged remediation |
| Executor | Perform a specifically authorized read, inspection or remediation | Does not independently verify own result |
| Evidence custodian/submitter | Preserve bounded records, receipts, hashes and run outputs | Does not alter source evidence or certify own submission |
| Independent reviewer | Repeat verification against source-of-record evidence and exact scope | Must be separate from executor and policy author where assurance independence applies |
| Owner decision-maker | Decide reserved trust, retention, restore, production and material risk matters | Remains separate from preparation and evidence submission |

This model does not appoint people, assign formal human authority, create virtual identities or change Foundation permissions.

## 8. Incident and notification system boundaries

- Reuse the existing Platform Incident Registry, outbox and internal notification/work-assignment mechanisms where their trusted application boundaries support the exact use case.
- The current source review identifies a gap: low-level incident creation can create/deduplicate a local Business incident but does not itself enforce trusted context/exact scope; the trusted IncidentApplicationService supports reads/transitions but not trusted incident creation. The internal notification inbox has low-level creation but no trusted creation API; its trusted service covers read/acknowledge/resolve.
- The SLA breach event handler is specific to its own event type/schema and must not be reused by fabricating an SLA event for an audit/SecretAccess exception.
- Do not create a parallel exception queue or call low-level incident/inbox persistence directly from a secret gateway.
- Local incident/inbox rows do not prove external notification, paging, on-call staffing or independent durability.
- A trusted exact-scope creation boundary, stable incident/notification identities, cross-record acknowledgement, role-queue ownership and separate external-delivery semantics remain design gaps for D01/D02/Architecture/Security review.

## 9. Closure and handoff criteria

An incident or quarantine item may be closed only when:
- the original operation/source identities and exact scope are preserved;
- each required source boundary has an explicit terminal result or an accepted documented residual UNKNOWN posture;
- all required Foundation/witness/recovery references have been verified without claiming unsupported completeness;
- no unresolved identity/content/scope/sequence conflict is concealed;
- any retry/replay/restore action has its separate authorization and evidence;
- the executor's result has been independently reviewed where required;
- the incident timeline contains the decision, evidence references, residual limitations and follow-up owner;
- local notification state and any external delivery state are accurately distinguished.

A local commit, a successful test, an incident row, a notification row or elapsed time alone does not close the incident.

## 10. Required operational exercises

Before W1/W6 operational acceptance, exercise and retain evidence for:

1. Source append response lost after commit and same-identity resolution.
2. Source proves REJECTED; same-identity retry eligibility is evaluated without new identity.
3. Foundation relay append/ack failure with pending outbox preservation.
4. Witness PREPARE/FINALIZE response loss and same-intent reconciliation.
5. Incomplete enumeration, missing high-water or unavailable verifier classified UNKNOWN / NOT_PROVABLE.
6. Same identity with conflicting content/scope quarantined.
7. Secret authorization denial preserved when denial append fails.
8. Exception/incident creation succeeds but notification creation or commit acknowledgement is lost.
9. Local inbox record exists but external delivery is rejected/unknown; statuses remain distinct.
10. No active exact-Business role-queue assignee; no implied human response.
11. Recovery/witness mismatch and VERIFIED_MATCH both preserve append-blocked restore boundary.
12. Role separation: executor cannot self-certify remediation.

For every exercise, record exact commit SHA, adapter/environment, test/run ID, actor roles, evidence IDs, observed states, failure injection and independent review result. Do not substitute reference SQLite/in-memory results for production durability or external alert evidence.

## 11. Required handoffs and open dependencies

| Owner | Required next output | Boundary |
|---|---|---|
| D02 | Validate source identities and acknowledgement contracts; close the trusted incident/notification creation and stable cross-record identity design gaps | No schema/runtime change until reviewed contract approval |
| D04 | Review source provenance, incident/notification record lifecycle, access/history, export, retention/legal hold/deletion constraints | No numeric retention or deletion policy selected |
| D05 | Confirm policy-class and outcome coverage requirements; define legal/compliance constraints | Existing D05 decisions remain bounded and conditional |
| Architecture/Security | Review source separation, exact-scope trust, independent failure domains, local vs external notification and failure/ack semantics | No production provider/topology selection implied |
| AD-040 | Independently challenge control design and operational evidence | NOT ASSIGNED / NOT STARTED; D01/D02/D05 authors cannot substitute |
| Owner | Decide reserved retention, restore, trust, production activation and material risk matters | Explicit approval remains required |

## 12. Non-authorization and status

This D01 draft does not:
- approve the D02 technical envelope or any runtime state machine;
- create incident/notification APIs or a parallel queue;
- grant permissions, credentials, replay or restore authority;
- select a provider, external alert service, on-call rota or paid service;
- set severity, paging, response-time, retry, retention, RTO or RPO values;
- authorize runtime implementation, production deployment, cutover, W1 acceptance, W7 acceptance, TIA production integration or launch.

**D01 disposition:** this is a draft operational state model for D01/D02/D04/Architecture-Security review. It does not replace D01's existing ACCEPT-WITH-CONDITIONS reviews and does not expand them to full W1 operational acceptance. W1/#521 remains OPEN; W2 remains BLOCKED pending W1 acceptance.


## 13. D01 class-level operational crosswalk

This crosswalk connects the operational principles to the existing D05 class decisions and D01 bounded reviews. It is an operational interpretation only; it does not change D05 policy scope or assert complete producer coverage.

| D05 class | Operational focus | Existing D01 evidence / open boundary |
|---|---|---|
| EC-01 Identity, Authentication & Session | Preserve authentication denial, session/identity IDs and linked lifecycle transitions; unknown session/identity commit remains held | D01-W1-EC01-EC04-001 covers EC-01 through EC-04 with conditions; exact producer/denial and append-failure evidence remains required |
| EC-02 Access, Permission & Authority Changes | Preserve allow/deny decision independently from audit append; resolve grant/revoke ambiguity by exact grant/mapping identity | Same D01 bounded review; no permission widening or Owner-control bypass |
| EC-03 Approval, Decision & Reserved Authority | Request/review/final decision remain separate; no dependent action from draft/request or ambiguous decision | Same D01 bounded review; Owner-reserved decisions remain separate |
| EC-04 Policy, Governance & Control Configuration | Preserve exact policy/version/scope and approval linkage; latest-state semantics must not fall back to an older approved version | Same D01 bounded review; no automatic activation or rollback |
| EC-05 Evidence, Records & Audit-History Access | Preserve evidence identity; orphan/content/metadata ambiguity and incomplete history remain UNKNOWN | D01-W1-EC05-EC11-001; exact-scope and records lifecycle conditions remain |
| EC-06 Registry Record Creation & Owner-Authorized Structural Writes | Keep SYSTEM creation and Owner-attributed writes distinct; resolve exact resource identity before any retry | D01-W1-EC05-EC11-001; no legal incorporation/ownership-transfer inference |
| EC-07 Workflow, Task & Operational Output | Proposal is not execution; output audit sink completeness remains NOT_PROVABLE until evidenced | D01-W1-EC05-EC11-001; no task dispatch/workforce assignment inferred |
| EC-08 TIA Commercial Process & Tool Activity | Discovery/tool effects and terminal audit state remain separate; RFQ submission/approval is not external delivery | D01-W1-EC05-EC11-001; no external outreach or RFQ delivery |
| EC-09 Provider, Model & Usage Accounting | Keep source outbox pending until exact destination confirmation; same reservation/invocation identity only | D01-W1-EC05-EC11-001; no paid usage or settlement inferred |
| EC-10 Group Tool Execution & Witness Proof | PREPARED/COMMITTED witness states remain distinct; stream holds on unknown intent/finalize or chain conflict | D01-W1-EC05-EC11-001; test witness is not production independence |
| EC-11 Recovery, Reconciliation & Evidence-Completeness Proof | Same-identity receipt resolution; append remains blocked through restore assessment, including VERIFIED_MATCH | D01-W1-EC05-EC11-001; Foundation/Secret recovery coverage remains UNKNOWN / NOT_PROVABLE |
| EC-12 Secret Access & Credential Material Lifecycle Audit | Preserve denial, separate operation and audit outcomes, hold unknown mutation, never log secret material | D01-W1-EC12-001; incident/exception creation and delivery remain unproven |

### 13.1 Current D01 review posture

- D01-W1-EC01-EC04-001: ACCEPT-WITH-CONDITIONS for operational handling objectives.
- D01-W1-EC05-EC11-001: ACCEPT-WITH-CONDITIONS for operational handling objectives.
- D01-W1-EC12-001: ACCEPT-WITH-CONDITIONS for F-01/F-02 only.
- This document consolidates operational interpretation for GAP-06/GAP-07. It does not upgrade any of those dispositions to full operational acceptance or satisfy the outstanding D02, D04, Architecture/Security or AD-040 conditions.



## 14. Foundation workload-auth UNKNOWN scenario — draft operational handling (19 December 2026)

**Status:** D01 runbook draft extension only. It is not a new decision, an accepted source contract, or operational acceptance.

### 14.1 Source-specific evidence states

The current Foundation workload-auth path has three caller-visible ambiguous cases:

| Scenario | Durable facts established by tests | Caller-visible result | D01 posture |
|---|---|---|---|
| Denial audit append rejected before commit | No denial event; no session; replay marker may already be committed depending on validation stage | Raw persistence exception instead of AccessDeniedError | UNKNOWN OUTCOME; hold exact auth attempt; do not retry |
| Denial audit committed, COMMIT acknowledgement lost | Denial event exists; replay marker committed; no session | Raw OperationalError instead of AccessDeniedError; no receipt/event ID returned | UNKNOWN OUTCOME until exact same-identity evidence is available |
| Session + success audit committed, COMMIT acknowledgement lost | Session and success audit exist; replay marker committed | Exception before trusted context/session ID is returned | UNKNOWN OUTCOME; do not infer caller authentication or recover by blind retry |

The tests cover synthetic PostgreSQL cases only. They do not establish a live credential provider, production TIA runtime composition, incident/alert delivery, or process-loss recovery.

### 14.2 Validation-stage distinctions

- Malformed/missing claims, verifier exception, issuer/audience mismatch, expiry, future timestamps, excessive lifetime and missing credential ID fail before replay consumption in the tested path.
- Duplicate replay retains its existing replay marker.
- Valid claims for an unmapped subject consume the replay marker before identity-binding resolution.
- Principal denial and assignment denial occur after replay consumption.
- Do not infer replay-marker state from the caller's exception alone; it depends on the validation stage.

### 14.3 First response

1. **Preserve** the original credential attempt and exact requested scope without recording bearer credentials or raw token material. Any credential-ID/claims linkage in an incident or audit record remains subject to D04/D05 review; no field is approved here.
2. **Classify UNKNOWN** at the authentication attempt boundary when the caller cannot distinguish append rejection from commit-then-lost-ack, or when session+success-audit may have committed without returning the context.
3. **Hold the affected attempt**. Do not retry the same operation blindly, mint a replacement credential identity, create a replacement session, or infer success from a session row found by broad subject search.
4. **Resolve only by exact same-identity evidence** under a source-specific D02 contract and fresh authorization. Current workload-auth does not expose a caller-known stable event/attempt ID, typed receipt or exact status/read-back handle, so this resolution step is not currently executable by the caller.
5. **Incident coordination** must use an approved trusted, exact-scope application boundary. The current source review does not establish a trusted incident-creation path for this workload-auth failure; do not write directly to low-level incident/inbox persistence or create a parallel queue.
6. **Escalate** through the approved service owner/on-call route. Named owner, queue, transport, severity, numeric SLA and escalation target remain NOT ESTABLISHED; do not invent them.
7. **Close** only after the same identity is resolved, any required denial/session state is confirmed, evidence is preserved, and an authorized reviewer accepts the residual risk. If no exact read-back exists, keep UNKNOWN/quarantined.

### 14.4 Open operational dependencies

- D02: stable attempt identity, source-to-target mapping, transaction owner, typed receipt and same-identity status/read-back contract.
- D04: metadata minimization and any credential/identity linkage; no bearer or raw claims payload in audit.
- D05: exact policy/action/actor/scope schedule for the three workload-auth denial actions; no wildcard or EC-07 inclusion inferred.
- Architecture/Security: trust boundary, transaction/failure-domain topology, exact read-back and threat/failure analysis.
- D01: named operational ownership, trusted incident/notification path, alert delivery, escalation, numeric service levels/retry limits and exercised restart/process-loss recovery.
- Owner: any reserved schema/API/permission/provider/retention/deployment/production decision.

**Non-authorization:** this draft does not implement or approve an UNKNOWN status API, durable quarantine/incident record, replay-store association, retry/recovery worker, schema, event-ID derivation, claims fingerprint, permission, provider, alert service, deployment or production activation. D01 and W1 remain OPEN.
