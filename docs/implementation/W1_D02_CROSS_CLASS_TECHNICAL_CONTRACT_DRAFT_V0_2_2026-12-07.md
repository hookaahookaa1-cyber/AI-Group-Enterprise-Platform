# W1 D02 Cross-Class Technical Contract — Draft v0.2

**Date:** 2026-12-07  
**Status:** DRAFT FOR OWNER-LED INTERNAL RECONCILIATION — NOT ACCEPTED  
**Issue:** #521  
**PR:** #1067 (Draft)  
**Baseline main:** `cf765cd3479bf30eaafc577067758344761cb1f1`  
**Purpose:** Consolidate the source-specific EC-01–EC-12 maps and cross-class findings into one reviewable contract draft without approving a common runtime schema, adapter, provider, permission, retention policy, witness bridge or production topology.

## 1. Authority and limits

This draft is subordinate to the approved D05 event-class boundaries, the current Owner decisions and the bounded D01, D04 and Architecture/Security dispositions. It is a technical reconciliation aid, not a replacement for those authorities.

The existence of a source map does not establish complete producer coverage, test acceptance, production composition, durability, independent failure domains, witness eligibility or historical completeness. EC-01–EC-12 have dedicated documentary source maps in PR #1067; each map remains bounded by its stated source inventory and evidence.

No runtime implementation is authorized by this draft. No common enum/API/schema, migration, source bridge, event adapter, provider, credential/key change, permission, retention/legal-hold/deletion/export rule, replay/restore action, deployment or production activation is approved.

## 2. Contract principles

### 2.1 Preserve source authority and native identity

1. Foundation `AuditEvent`, Group Tool `PreparedGroupToolAuditEvent`, and `SecretAccessAuditEvent` remain separate source models.
2. Provider/model/reconciliation source outboxes, Foundation relay copies, witness intents/receipts, anchors, recovery records, manifests, incidents and notifications remain separate evidence objects.
3. Preserve each source's native event, operation, attempt, task, reservation, case, stream, sequence and correlation identities where they actually exist.
4. Missing identity remains absent/UNKNOWN. Do not synthesize historical IDs, treat correlation as identity, or merge records because they share a business reference.
5. A mapping or witness record is additive evidence about a source record; it never replaces or rewrites the source of record.

### 2.2 Preserve actor provenance

Employee, principal, Owner, role, worker, SYSTEM and service identities are distinct. Every source-specific contract must state:
- the actor value actually persisted;
- its provenance and trusted binding boundary;
- whether it is authenticated, caller-supplied, resolved or system-generated;
- the relationship to upstream employee/worker/role/principal identities, if proven.

No role-to-employee, worker-to-principal or task-payload inference is permitted. Where binding is not proven, retain the source-native actor and mark cross-source attribution UNKNOWN / NOT_PROVABLE.

### 2.3 Preserve exact scope

Foundation and Secret `scope_key` values remain opaque. Structured Group/Company/Business `Scope`, single-level keys, composite keys and resource-reference scopes are not interchangeable.

No prefix parsing, fuzzy matching, resource-ID inference, current-registry ancestry inference, stale fallback, scope widening or generic parser is allowed. Any future cross-source resolution requires an authoritative, versioned, exact-match mapping with trusted provenance, parent/child validation where applicable, historical resolvability and fail-closed handling of missing, ambiguous, revoked or unavailable mappings.

### 2.4 Keep transaction and acknowledgement boundaries separate

A transaction claim is valid only for the exact participating repositories/connections and transactional effects proven to share that boundary. A local database transaction does not make an external provider, browser, tool adapter, notification service or independent store atomic.

The following are distinct and must not be collapsed into one success flag:
- source mutation;
- source event append;
- source outbox commit;
- Foundation relay append/confirmation;
- source outbox acknowledgement;
- Group Tool witness preparation/commit and receipt verification;
- recovery-source write and durable receipt;
- historical enumeration completeness;
- incident creation;
- internal notification creation;
- external delivery and human acknowledgement.

Each result must name its subject and boundary. A successful earlier boundary does not imply a later one.

### 2.5 Preserve uncertainty and same-identity resolution

Where a side effect may have occurred but its terminal evidence/acknowledgement is unavailable, classify that boundary UNKNOWN. Resolve only through read-only investigation using the same source identity/operation/attempt/intent and exact scope. Do not blind-retry mutations, mint a new identity to escape ambiguity, infer non-execution from a timeout, or release quarantine without evidence and authority.

Same identity with conflicting immutable content, scope, stream, epoch, receipt or proof is CONFLICT and requires bounded quarantine/integrity handling.

## 3. Result-preservation invariant for denials and authentication failures

When an authoritative source has already determined DENIED, NOT_FOUND or an authentication failure, failure to append evidence must not:
- turn the decision into allow;
- replace the original caller-visible decision with an unrelated sink exception;
- relabel NOT_FOUND as DENIED;
- imply that the protected operation proceeded.

The source decision and evidence-append result are separate dimensions. Preserve the original result and surface the append/operational failure through an already governed, bounded channel where one is proven. Do not fabricate a fallback audit event or claim an incident/notification was delivered.

This invariant is supported by the EC-01, EC-02 and EC-12 source findings and must be reviewed against other classes without assuming they share an implementation.

### 3.1 EC-01 source-specific application

The current maps identify append-before-raise paths in human authentication, workload authentication and request-boundary denial handling. The append failure can replace the original AuthenticationError or AccessDeniedError. Workload replay-marker consumption is an earlier independent commit and is not undone by preserving the denial.

Required fault cases:
- human credential-verification failure + append rejection;
- human post-verification workforce/identity denial + append rejection;
- workload credential/claim/replay/binding failure + append rejection;
- workload principal/identity denial + append rejection;
- workload assignment denial + append rejection;
- missing/blank request credential + append rejection;
- immediate trusted-context and require-context denial + append rejection.

Assertions must prove the original error/result is preserved, protected work does not continue, no credentials are recorded, and the evidence/operational failure is separately observable without claiming a nonexistent channel. These cases are test requirements, not test results. Bounded search did not locate dedicated EC-01 denial-append fault tests; coverage remains NOT FOUND IN BOUNDED SEARCH / NOT PROVEN.

### 3.2 EC-02 source-specific application

The current maps identify inline append-before-raise behavior in `AccessController.require` and `ScopedAccessMixin.require_scope`. The scoped denial append-failure test `tests/test_scoped_access_control.py::test_denial_audit_append_failure_replaces_scoped_access_denial` explicitly characterizes the known masking defect. Missing/inconsistent targets remain NOT_FOUND semantics even where the source event outcome is stored as denied; they must not be normalized to authorization denial.

Required fault cases:
- each bounded denial family in legacy Business authorization;
- each bounded denial family in Group/Company/Business scoped authorization;
- missing target/scope preserving RecordNotFoundError;
- ordinary denial preserving AccessDeniedError;
- allowed-path append failure tested separately and never labelled DENIED;
- exact scope and actor provenance asserted for every case.

The legacy `AccessController.require` path needs equivalent injected-append coverage. Existing tests were inspected, not executed in this increment.

### 3.3 EC-12 distinction

SecretAccessService denial append failure can replace AccessDeniedError. TIA pre-service local/Foundation denials and ToolBroker pre-start checks are not automatically SecretAccess events. Post-start gateway-local rejection and generic ToolBroker outcome_unknown do not prove provider invocation. Preserve these separate boundaries; do not fabricate Secret events for pre-service denials.

## 4. Source-specific contract schedule

| Class | Source family and binding that must remain explicit | Contract condition not closed by the map |
|---|---|---|
| EC-01 | Foundation identity/authentication/session and identity-lifecycle events; SYSTEM, employee and principal forms; workload replay boundary | Denial preservation, exact request correlation and actor binding; denial fault coverage |
| EC-02 | Foundation grant/revoke, role-permission, authority-rule and dynamic authorization-evaluation events; caller/Owner actor forms and producer-specific scopes | Denial preservation; scoped grant/revoke mutation-before-append; role-permission revoke emits Group scope even for narrower mappings; finite permission-action inventory |
| EC-03 | ApprovalRequest, ApprovalRecord, DecisionRecord, catalog approval case/event and Company Factory Owner-decision artifact | Keep artifacts and actors distinct; approval is not proof of downstream execution; exact scope and trusted actor binding |
| EC-04 | PolicyRecord, PermissionDefinition catalogue and SoD policy lifecycle | Raw actor-ID compatibility APIs, version/supersession gaps, exact Owner binding and complete append-failure/lost-ack coverage |
| EC-05 | Evidence content/metadata, metadata access, integrity access/result and audit-history access | Content vs metadata boundary; exact authorization; history enumeration/completeness and historical access governance |
| EC-06 | Bounded registry creation and Owner structural writes | Preserve SYSTEM vs Owner actor and heterogeneous scopes; no generic write/read/delete inference |
| EC-07 | Task binding, exact five Task Output actions, Company Factory provisioning/workforce preparation | Concrete configured TaskOutputAuditSink, actor context, durable append/ack and replay identity not established |
| EC-08 | TIAApplication Foundation events and separate ToolBroker invocation ledger | Employee vs worker/role actor binding; TIA repository transaction composition; read-after-access and adapter side-effect ambiguity; RFQ approval is not external delivery |
| EC-09 | Three distinct reconciliation, provider-usage and model-usage outboxes plus Foundation relays | Exact production resolver/composition; optional provider audit metadata; service-level ReconciliationAuditSink remains Protocol-only; no independent witness/recovery proof |
| EC-10 | Group Tool local event/hash/outbox, witness intent/receipt and anchor | Production witness/anchor, authenticated receipt and complete committed-history proof not established |
| EC-11 | Group Tool recovery records, signed manifests/pages, write receipt and checkpoint/epoch evidence | Concrete independent durable recovery source, key custody/anti-rollback and restore authority unresolved; Foundation/Secret recovery remains NOT_PROVABLE |
| EC-12 | SecretAccessAuditEvent, SecretAuditPort, provider effects and separate TIA/Foundation pre-service checks | A1–A10 open; no event/operation/stream identity, typed receipt, durable history, provider idempotency/status or proven production composition |

This table is a navigation schedule, not an assertion that each class has the same maturity or that all listed gaps are exhaustive.

## 5. GAP-06 witness and GAP-07 enumeration constraints

### 5.1 GAP-06

Foundation AuditEvent must not be coerced into Group Tool PreparedGroupToolAuditEvent. Any future Foundation witness mapping must be a separately versioned, source-specific mapping over exact D05-approved producer/action entries.

Still unresolved before API design:
- exact Foundation stream namespace/partition/epoch;
- authoritative exact resolver for opaque scope_key;
- exact immutable fingerprint preimage and D05/D04 field-level privacy decision, including reason treatment;
- authenticated receipt and committed-history enumeration;
- trust bootstrap, genesis, key custody/rotation/revocation and common-mode failure domains;
- source acknowledgement behavior when Foundation commit succeeds but witness/recovery remains unknown.

The existing default exclusion of raw reason and its digest remains controlling. An allowlisted metadata-linkage fingerprint is not a full source-record integrity digest.

### 5.2 GAP-07

Complete enumeration requires an immutable pinned source snapshot, deterministic unique ordering, snapshot-bound stable cursors, declared counts/pages, ordered root and terminal proof. Timestamp, SQLite rowid, EOF, a list response or a high-water value without a pinned snapshot do not prove completeness.

SQLite pinned-read-transaction and bytewise event-ID ordering remain reference-adapter candidates only, not production choices. Connection/snapshot loss invalidates the enumeration session. PARTIAL, UNKNOWN / NOT_PROVABLE and CONFLICT must remain distinct from COMPLETE.

Cross-source CONFIRMED_MATCH or CONFIRMED_GAP is allowed only when both relevant source enumerations are COMPLETE for the same declared scope/range and the exact immutable references support the result. Reconciliation is observational only; it does not mutate, acknowledge, repair, replay, restore or advance checkpoints.

## 6. D01 operational and D04 records constraints

D01 source/operational state, source append, relay, witness, recovery, incident, notification and delivery are separate dimensions. Incident creation, internal notification creation, external delivery and human acknowledgement are separate claims.

The reviewed application boundary does not establish a trusted exact-scope incident-creation API with stable idempotent identity, a trusted notification-creation/acknowledgement API, or external delivery/human acknowledgement. Existing low-level incident/inbox persistence is not an approved substitute. No parallel exception queue, direct low-level persistence workaround, invented SLA, staffing assumption or delivery claim is authorized.

D04 keeps source-native records and provenance distinct and requires additive, attributable, versioned mappings. Historical audit retrieval/export is separate from ordinary commercial knowledge reads. Sensitivity taxonomy, named data owners/stewards/custodians, retention, legal hold, deletion/disposal, historical-read permission and export/external-disclosure permission remain OPEN. No numeric retention or legal threshold is selected here.

## 7. Commercial collaboration invariant

DEC-GROUP-004 and DEC-TIA-DATA-001 remain controlling: authorized Agents may discover, read, reuse, compare, analyze and revalidate permitted Group commercial knowledge without routine per-record approval. Audit-witness eligibility, mapping status and history completeness are not access-control rules and must not block ordinary internal commercial research, verification, comparison, analysis or coordination.

Apply proportionate restrictions only to specifically protected/legal/contractual material, secrets/credentials, external unauthorized access and consequential external actions. Historical audit-log retrieval/export remains separately governed. This contract must enable permitted commercial throughput, not create internal silos or repeated approval loops.

## 8. Required internal review and acceptance evidence

Before this draft can be considered for technical acceptance:
1. Reconcile each of the twelve source maps against its current source revision and exact D05 boundary; record source/test hashes and any bounded inventory limitation.
2. Obtain Owner-led internal disposition of material Architecture/Security conditions A1–A10 and all source-specific actor/scope/identity/transaction/ack blockers. External independent reviewer appointment is not an internal prerequisite under DEC-GROUP-003; no independent certification is claimed.
3. Approve the exact Foundation producer/action coverage schedule and field-level metadata/fingerprint treatment under D05/D04; class membership alone is not witness eligibility.
4. Establish D01's governed incident/notification exception channel and acknowledgement evidence, or explicitly preserve UNKNOWN without inventing a replacement channel.
5. Resolve D04 lifecycle/access/export policy questions through the proper authority; do not infer values.
6. Define source-specific conformance tests for append rejection, lost acknowledgement, mutation-before-append, same-identity retry, conflicting identity, restart, exact scope, actor provenance and completeness.
7. Run the authorized test set against the exact proposed head and record actual command, environment, commit SHA, run IDs and outcomes. Inspected tests and historical CI runs are not current-head application test evidence.
8. Identify concrete production composition and independent failure-domain evidence before any production-readiness claim.

No single external review or documentation merge substitutes for these gates.

## 9. Current disposition

- D02 v0.2: DRAFT / NOT ACCEPTED.
- D01: bounded operational dispositions exist; trusted incident/notification composition and delivery acknowledgement remain open.
- D04: bounded records/provenance dispositions exist; lifecycle, historical access and export decisions remain open.
- D05: exact class boundaries remain controlling; producer/action schedule and witness eligibility are separate decisions.
- GAP-06 / GAP-07: OPEN / REVIEW REQUIRED.
- W0: ACTIVE / NOT CLOSED.
- W1 / #521: OPEN / BLOCKING W2.
- W2–W7: NOT ACCEPTED.
- Three mandatory production gates: NOT PROVEN.
- TIA production integration: after accepted W7.

No tests were run for this draft. It records source review and test requirements only.
