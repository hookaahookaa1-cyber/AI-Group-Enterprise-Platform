# W1 D01/D04 Cross-Class Reconciliation & EC-01/EC-02 Denial Append-Failure Inventory

**Date:** 2026-12-07  
**Status:** Internal reconciliation / evidence inventory — NOT a D01, D04, D02, W1 or production acceptance  
**Branch:** `docs/w1-d02-d05-current-main-reconciliation-20261207`  
**Scope:** Reconcile current D01 operational and D04 records dispositions against EC-01–EC-12; inspect current-main EC-01/EC-02 denial paths and bounded test evidence.

## 1. Executive disposition

1. D01 already has bounded operational reviews covering EC-01–EC-04, EC-05–EC-11 and EC-12. The cross-class D01 state-model draft consolidates the operating vocabulary but remains a draft, not a runtime state machine or operational acceptance.
2. D04 already has bounded records/provenance reviews covering EC-01–EC-04, EC-05–EC-11 and EC-12. The cross-class lifecycle reconciliation is ACCEPT-WITH-CONDITIONS within the D04 remit only. Classification labels, named data owners, retention, legal hold, deletion, historical-read permission and export remain OPEN.
3. Incident creation, notification creation and external delivery are separate boundaries. Existing low-level incident/inbox persistence is not a trusted creation API for this exception workflow; do not call it directly or fabricate an SLA event. No parallel exception queue is approved.
4. The current EC-01/EC-02 denial paths append audit evidence before raising their intended denial/not-found exception. If append raises, it can replace the intended result. A bounded repository search did not find a dedicated append-failure fault test for these EC-01/EC-02 paths. This is a test-inventory finding, not proof that no such test exists anywhere.
5. No runtime, schema, API, permission, provider, credential, key, retention, replay, restore, deployment or production change is authorized by this document.

## 2. D01 operational coverage and conditions

The existing D01 bounded dispositions cover the full class set:
- EC-01–EC-04: `D01_W1_EC01_EC04_OPERATIONAL_REVIEW.md`, ACCEPT-WITH-CONDITIONS for operational handling objectives.
- EC-05–EC-11: `D01_W1_EC05_EC11_OPERATIONAL_REVIEW.md`, bounded operational handling only.
- EC-12: `D01_W1_EC12_OPERATIONAL_REVIEW.md`, ACCEPT-WITH-CONDITIONS for F-01/F-02 handling only.
- Consolidated proposal: `D01_W1_AUDIT_ACKNOWLEDGEMENT_QUARANTINE_INCIDENT_STATE_MODEL_DRAFT.md`, DRAFT / NOT OPERATIONALLY ACCEPTED.

The common operational invariants supported by these records are:
- Source operation, source append, Foundation relay, witness, recovery/history, incident coordination and notification/delivery remain independent evidence dimensions.
- COMMITTED / REJECTED / UNKNOWN are proposed per-boundary interpretations, not a global operation status or an accepted shared API.
- UNKNOWN is a hold/investigation posture; no blind mutation retry, new identity, replay, automatic repair or silent quarantine release.
- Quarantine is limited to the smallest evidence-supported operation/resource/stream boundary.
- Authorization denial remains denial when denial evidence append fails; NOT_FOUND remains distinct from DENIED.
- Incident existence, local inbox creation, external delivery and human acknowledgement are separate claims.
- Reuse trusted existing application boundaries where they support the exact use case; no direct low-level persistence workaround and no parallel exception queue.
- Owner-reserved restore, trust, retention, production and material-risk decisions remain reserved.

### D01 implementation gaps still visible

- Trusted exact-scope incident creation with stable idempotent incident identity is not established by the reviewed application boundary.
- Trusted internal-notification creation and cross-record acknowledgement are not established by the reviewed application boundary.
- External notification delivery receipt, on-call staffing and human acknowledgement are not established by local incident/inbox rows.
- A D01 runbook/state proposal does not create an API, assign staffing, authorize replay/restore or activate production alerting.

### Governance reconciliation

Older D01 draft text refers to AD-040 as an independent challenge before operational acceptance. Apply the later Owner governance decision DEC-GROUP-003: external independent reviewer appointment is not an internal delivery prerequisite. Owner-led internal verification and bounded internal review remain required. No external independent certification is claimed. AD-040 may be separately elected by the Owner later; it must not block internal drafting or internal acceptance merely because no external reviewer is appointed.

## 3. D04 records/provenance coverage and conditions

The existing D04 bounded dispositions cover the full class set:
- EC-01–EC-04: `D04_W1_EC01_EC04_RECORDS_REVIEW.md`.
- EC-05–EC-11: `D04_W1_EC05_EC11_RECORDS_REVIEW.md`.
- EC-12: `D04_W1_EC12_RECORDS_REVIEW.md`.
- Consolidated reconciliation: `D04_W1_CROSS_CLASS_RECORDS_LIFECYCLE_RECONCILIATION.md`, ACCEPT-WITH-CONDITIONS within D04 records/provenance remit.

D04's cross-class requirements are:
- Keep Foundation AuditEvent, Group Tool event, witness intent/receipt, recovery proof, SecretAccessAuditEvent, business records, source outbox and incident/notification records as distinct source-of-record objects.
- Preserve source-native IDs, versions, original occurrence time, actor provenance, exact scope and source identity where they actually exist; never synthesize absent historical identity.
- Correlation connects records without merging them or transferring source authority.
- Corrections and mappings are additive, attributable and versioned; no silent overwrite or destructive normalization.
- Minimize metadata; do not duplicate full commercial, provider, tool, evidence or secret payloads into audit metadata.
- Incomplete source mapping/history enumeration remains UNKNOWN / NOT_PROVABLE.
- Historical retrieval/export is distinct from routine commercial reads and requires its own approved purpose, trusted actor, exact scope and attributable access evidence.

Still OPEN: enterprise sensitivity taxonomy, named data owners/stewards/custodians, retention schedule, legal-hold trigger/duration, deletion/erasure/disposal authority, historical-read permission, export/external disclosure permission, access-history auditability and independent recovery-source lifecycle. No numeric retention, legal-hold, deletion, backup, RTO/RPO, paging or service threshold may be invented.

## 4. EC-01 exact denial/append failure inventory

### 4.1 FoundationApplication.authenticate

Current path in `src/group_foundation/application.py`:
- `AuthenticationBoundary.authenticate()` may raise `AuthenticationError`.
- The catch block calls `_append_audit_in_transaction(... identity.authentication.failure ...)` and then re-raises.
- If audit append raises, the append exception escapes instead of the original `AuthenticationError`.
- A separate post-authentication workforce/identity check records `identity.authentication.denied` before raising `AccessDeniedError`; append failure can similarly replace the intended denial.
- Session success audit is transactionally coupled to session creation on SQLite; the existing rollback test concerns this success path, not failed-authentication denial preservation.

### 4.2 Workload authentication

Current path in `FoundationApplication.authenticate_virtual_agent`:
- `WorkloadIdentityBoundary.authenticate()` may raise `AuthenticationError`.
- The catch block appends `identity.workload.authentication.failure`, then raises `AccessDeniedError` from the original error.
- If append fails, the append exception replaces the intended workload denial.
- Subsequent principal/workforce/assignment denials also append before raising. Workload replay-marker consumption is an earlier separate boundary and is not undone by preserving the denial.

### 4.3 RequestAuthenticationGuard

Current path in `src/group_foundation/request_boundary.py`:
- Missing/blank credential: `_audit_authentication_failure()` is called before `AccessDeniedError`.
- Immediate trusted-context validation failure and `require_context()` denial call `_audit_request_denial()` before re-raising.
- An append failure can replace the intended request-boundary denial.
- These request-boundary events are not automatically interchangeable with FoundationApplication's authentication-failure events.

### EC-01 test evidence inventory

- `tests/test_trusted_identity.py::test_authentication_success_and_failure_are_audited_without_credentials` checks ordinary failure audit behavior and credential minimization, but does not inject audit append failure.
- `tests/test_trusted_identity.py::TrustedAuthenticationAtomicityTests::test_failed_success_audit_rolls_back_new_sqlite_session` injects failure on the successful-authentication audit and checks SQLite session rollback. It does not exercise a denied-authentication audit failure.
- Bounded search for dedicated `append_audit` failure tests targeting FoundationApplication authentication, workload authentication or RequestAuthenticationGuard did not locate one. Coverage remains NOT FOUND IN BOUNDED SEARCH / NOT PROVEN, not a claim that no test exists.

## 5. EC-02 exact denial/append failure inventory

### 5.1 Legacy AccessController.require

Current path in `src/group_foundation/access_control.py`:
- Missing target Business: append a denied `AuditEvent`, then raise `RecordNotFoundError`.
- Missing/inactive permission definition, unknown employee, absent active assignment, absent role-permission mapping, inactive workforce identity, missing grant or missing Owner approval: append a denied event, then raise `AccessDeniedError`.
- If append fails at any of these branches, the append exception can replace the intended `AccessDeniedError` or `RecordNotFoundError`.
- Allowed-path append failure is a distinct question and is not conflated with denial preservation.

### 5.2 ScopedAccessMixin.require_scope

Current path in `src/group_foundation/scoped_access.py`:
- Invalid/inconsistent Group/Company/Business scope: `_audit_scope_denial()` runs before `RecordNotFoundError`.
- Missing/inactive permission, unknown employee, absent active assignment, absent role-permission mapping, absent scoped grant, inactive workforce identity or missing Owner approval: `_audit_scope_denial()` runs before `AccessDeniedError`.
- Since `_audit_scope_denial()` directly calls `repository.append_audit()`, an append exception can replace the intended denial/not-found result.
- The allowed path also appends an authorization event; its failure semantics remain a separate allowed-path availability issue.

### EC-02 test evidence inventory

- Existing authorization tests exercise allow/deny outcomes, but the bounded search did not locate a dedicated injected `append_audit` failure test for `AccessController.require` or `ScopedAccessMixin.require_scope`.
- Exact candidate coverage should be enumerated by test owner before claiming absence. Current status: DENIAL-APPEND-FAILURE FAULT COVERAGE NOT FOUND IN BOUNDED SEARCH / NOT PROVEN.
- No test was run as part of this review.

## 6. Cross-class D02 implications

The findings reinforce common invariants without authorizing a universal source model:
1. Preserve the original decision/result independently from its evidence append result.
2. Keep DENIED, NOT_FOUND, authentication failure and UNKNOWN distinct.
3. If an operation may have committed but terminal evidence is absent, use UNKNOWN and same-identity read-only investigation; do not infer no effect.
4. Exception/incident recording is a separate failure domain and must not be silently substituted for the failed audit source.
5. Source-specific identity, scope and transaction semantics remain distinct. No generic scope parser, synthetic event ID, shared event schema or blind retry is introduced here.
6. Routine authorized group-wide commercial reads/research/analysis/coordination remain governed by existing group-sharing decisions; witness eligibility and history completeness are not access-control gates. Historical audit retrieval/export remains separately governed under D04/D05.

## 7. Required next bounded work

- D02: finish source-specific EC-01/EC-02 actor/scope/identity/transaction/ack mapping and include denial-append fault coverage as an explicit contract test requirement.
- D01: reconcile the incident/notification creation gap with an existing trusted application boundary; do not create a parallel queue or direct persistence path.
- D04/D05: keep lifecycle/legal decisions OPEN until their proper policy authority decides; do not invent retention/export/deletion values.
- Architecture/Security: review denial-preservation semantics and independent exception-channel failure domains.
- Internal verification: inspect exact test inventory and run only the authorized, environment-appropriate test set; record SHA and actual results. No tests were run for this document.

## 8. Non-authorization and status

This document is documentary analysis only. It does not approve a common enum/API/schema, runtime change, permission, provider, key, credential, incident/notification API, queue, retention/legal-hold/deletion/export policy, replay, restore, deployment, production activation, W1 closure or TIA production integration.

W0 remains ACTIVE / NOT CLOSED. W1 / #521 remains OPEN / BLOCKING W2. W2–W7 remain unaccepted. The three mandatory production gates remain NOT PROVEN. TIA production integration remains after accepted W7.
