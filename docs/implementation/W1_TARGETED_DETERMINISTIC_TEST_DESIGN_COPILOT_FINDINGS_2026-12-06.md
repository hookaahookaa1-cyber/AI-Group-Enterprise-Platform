# W1 Targeted Deterministic Test Design — Copilot Findings

**Prepared:** 2026-12-06  
**Baseline:** `main` at `0168afe8e053dbb10fd62f40314ec4b8bf28bcd2`  
**Parent verification register:** `W1_COPILOT_FINDINGS_CURRENT_MAIN_VERIFICATION_2026-12-06.md`  
**Status:** test-design proposal only; not executed; not a D02 acceptance or runtime change.

## 1. Purpose and boundaries

Translate the current-main source observations for F-01–F-08 into deterministic, fault-injected test cases and bounded composition evidence requests. This document does not define or approve new permission names, audit event classes, production providers, retention rules, or deployment behavior.

Tests must run against the exact candidate commit and report the full command, environment, test IDs, result, and commit SHA. A test passing on a different head is not evidence for the candidate head.

## 2. Cross-cutting test rules

- Use isolated repositories, stores, audit sinks, and deterministic clocks/IDs where practical.
- Inject failures at the exact boundary being tested; do not rely on timing races.
- Assert both the externally visible exception/result and every relevant side effect.
- Assert that audit records contain metadata only, never evidence bytes, secret bytes, RFQ payloads, or provider response bodies.
- Distinguish **DENIED**, **NOT_EXECUTED**, **COMMITTED**, and **UNKNOWN**. Do not convert missing acknowledgement into success or safe retry.
- For any post-effect audit failure, assert that the operation is not blindly replayed and that reconciliation evidence remains available.
- Do not turn an in-memory fixture into a claim of durable or production behavior.

## 3. Finding-specific test matrix

### F-01 / EC-05 — exact-scope authorization before evidence publication

Relevant current path: `FoundationApplication.register_evidence_as` → `EvidenceRegistryService.register` → `EvidenceContentStore.put_scoped` → metadata/Foundation-audit transaction.

| ID | Fault / scenario | Required assertion |
|---|---|---|
| EVID-01 | Trusted employee has no authorization for the exact target Group/Company/Business scope | Registration is denied before `put_scoped`; no metadata row and no registration audit event are created. |
| EVID-02 | Employee is authorized for a parent Group but not the requested Company or Business | Exact target scope is denied; parent-scope authority is not silently widened. |
| EVID-03 | Employee identity is valid but inactive, assignment is inactive, or grant does not cover target scope | Denial occurs before any content-store effect. |
| EVID-04 | Content store rejects the write | No metadata row or success audit event; the original store failure remains distinguishable. |
| EVID-05 | Store returns mismatched size or digest receipt | Object cleanup is attempted; no metadata row or success audit event. Cleanup failure is surfaced as an explicit unresolved condition. |
| EVID-06 | Metadata transaction fails after content write | Compensation is attempted; assert object/metadata/audit state and preserve the primary failure. Do not describe this as cross-store atomicity. |
| EVID-07 | Compensation itself fails | The registration remains failed/uncertain; orphan discovery can identify the object; no automatic claim that cleanup succeeded. |

**Acceptance boundary:** the exact permission identifier and the trusted authorization call shape must come from an accepted D02/permission contract. These tests must not invent or activate a permission.

### F-02 / EC-02 — denial must survive audit append failure

Relevant current path: `ScopedAccessControl.require_scope` → `_audit_scope_denial` → repository `append_audit`.

| ID | Fault / scenario | Required assertion |
|---|---|---|
| SCOPE-01 | Each denial branch with a functioning audit sink | The correct denial type and reason are returned; one metadata-only denial event is appended. |
| SCOPE-02 | Audit append raises during each denial branch | The caller still receives the authorization denial, not the audit exception as a replacement. |
| SCOPE-03 | Scope does not exist or is inconsistent | No permission is granted; the result remains not-found/denied according to the existing contract even if denial logging fails. |
| SCOPE-04 | Audit sink is unavailable during an otherwise authorized check | The operation must fail closed if the allowed audit is required; no protected operation proceeds without the required evidence. |

**Acceptance boundary:** specify the separate operational alert/telemetry path for failed denial logging in the accepted contract; do not add an unapproved event class here.

### F-03 / EC-12 — SecretAccess denial failure semantics

Relevant current path: `SecretAccessService._authorize` writes a denied `SecretAccessAuditEvent` before raising `AccessDeniedError`.

| ID | Fault / scenario | Required assertion |
|---|---|---|
| SECRET-01 | Wrong principal, scope mismatch, or absent action grant | Access is denied and the denial record contains metadata only. |
| SECRET-02 | Denial audit sink raises | Caller still receives `AccessDeniedError`; audit-delivery failure is independently observable. |
| SECRET-03 | Same denial across read/write/activate/retire | No store method is invoked for any denied action. |
| SECRET-04 | Audit sink attempts to serialize event | Secret material and submitted secret bytes are absent from all event fields and representations. |

### F-04 / EC-12 — secret mutation and audit ordering / acknowledgement

Relevant current paths: `put_version`, `activate_version`, `retire_version`; current service mutates the store before recording the outcome.

| ID | Fault / scenario | Required assertion |
|---|---|---|
| SECRET-05 | Audit/intent append fails before a proposed mutation | The store is not mutated. |
| SECRET-06 | Store rejects a mutation after a durable intent | The operation has a known non-commit outcome; terminal evidence records the failure without exposing secret bytes. |
| SECRET-07 | Store mutation succeeds but terminal audit append fails | Outcome is **UNKNOWN** to the caller/recovery protocol unless authoritative confirmation exists; no blind retry or duplicate version/activation/retirement. |
| SECRET-08 | Audit append acknowledgement is lost or ambiguous | Preserve operation identity and reconcile by status; do not infer commit or rejection from timeout alone. |
| SECRET-09 | Activation switches active version, then terminal audit fails | Assert active-version state and unresolved audit state independently; never retry activation blindly. |
| SECRET-10 | Retirement succeeds, then terminal audit fails | Assert retirement state and unresolved audit state independently; never repeat without reconciliation. |

**Acceptance boundary:** typed acknowledgement, operation identity, intent/terminal protocol and UNKNOWN resolution must be reconciled with D02, D01, D04 and the applicable Architecture/Security review before runtime implementation.

### F-05 / EC-07 — TaskOutputAuditSink composition

| ID | Evidence / test | Required assertion |
|---|---|---|
| TASK-01 | Enumerate all reachable application composition roots and constructors | Identify each concrete `TaskOutputAuditSink` binding; a Protocol declaration or test fake is not a production/reference composition. |
| TASK-02 | Construct the deterministic reference runtime | Composition either provides an explicit sink or fails closed; no silent no-op sink. |
| TASK-03 | Submit output with successful audit append | Output identity, task binding, version and digest are preserved; payload bytes are excluded from audit. |
| TASK-04 | Audit append fails before output persistence | No output is committed if audit is a required precondition. |
| TASK-05 | Output persistence succeeds but terminal audit acknowledgement is ambiguous | Return/record UNKNOWN and prevent blind replay. |
| TASK-06 | Replay same task/output/idempotency identity | Deterministic replay behavior; no duplicate output or audit identity collision. |

**Evidence boundary:** document the exact files and composition roots inspected. Do not claim global absence from bounded text search alone.

### F-06 / EC-08 — principal / employee / worker / role attribution

| ID | Scenario | Required assertion |
|---|---|---|
| ACTOR-01 | Valid trusted principal, employee, worker, role and task assignment | Audit attribution is traceable to the trusted identity binding while preserving role and worker as distinct metadata. |
| ACTOR-02 | Caller supplies a role ID where employee/principal identity is required | It is not accepted as proof of human identity or authorization. |
| ACTOR-03 | Worker is not the assigned worker or lease attempt is stale | Invocation is rejected before adapter entry. |
| ACTOR-04 | Employee-to-role or employee-to-worker binding is missing, inactive or mismatched | Fail closed; no fallback that silently treats role ID as employee ID. |
| ACTOR-05 | Adapter receives role metadata | Role metadata remains explicitly typed; it is not represented as an authenticated employee principal. |

**Classification note:** role metadata passed to an adapter is not, by itself, proof of an authorization bypass. The tests must establish the trusted binding and authorization boundary before classifying a security defect.

### F-07 / EC-09 — reconciliation composition and transaction semantics

| ID | Evidence / test | Required assertion |
|---|---|---|
| RECON-01 | Enumerate reachable reconciliation composition roots | Identify concrete authorization, audit, evidence-verification and transaction adapters; record unresolved Protocol-only bindings. |
| RECON-02 | Submit/review with distinct actors | Submitter cannot satisfy reviewer separation-of-duties requirement. |
| RECON-03 | Transaction/store mismatch | Reject before mutation; no partial state. |
| RECON-04 | Audit append fails before transaction commit | No commit when required audit evidence is unavailable. |
| RECON-05 | Commit succeeds but receipt/acknowledgement is ambiguous | Mark UNKNOWN and reconcile; no blind retry. |
| RECON-06 | Duplicate idempotency key with changed payload or scope | Reject conflict; never reuse the prior result for a different payload/scope. |

### F-08 / EC-10/11 — reference proof versus production gates

| ID | Scope | Required assertion |
|---|---|---|
| REC-01 | Reference witness/recovery contract | Deterministic tests prove the declared reference behavior and reject malformed/incomplete records. |
| REC-02 | Missing page, sequence gap, cursor mismatch or incomplete history | Completeness is UNKNOWN / NOT PROVEN; never report a complete history. |
| REC-03 | Recovery proof with in-memory fixtures | Report explicitly labels it reference/test evidence only. |
| REC-04 | Independent durable store, separate administration, retention/backup/restore | Keep as production gates; no in-memory test may mark them satisfied. |

## 4. Execution order and dependencies

1. Finalize the cross-department D02 contract and reconcile it with D01, D04, D05 and Architecture/Security review.
2. Confirm approved permission identifiers and event-class ownership; do not infer either from this test plan.
3. Implement the tests as isolated characterization tests first, on a fresh branch from current `main`.
4. Run the narrow tests, then the relevant package suite; record exact commit SHA and command output.
5. Keep intentionally failing characterization tests clearly labeled as probes until the contract and implementation are ready. Do not merge a knowingly red suite as conformance.
6. Only after the documented review gates are satisfied, prepare a separate runtime remediation branch with one bounded change per finding and regression tests.

## 5. Non-acceptance statements

This plan is not a test execution report, D02 approval, AD-040 assurance, W1 exit acceptance, W2 authorization, W7 acceptance, production readiness, or launch approval. W1 remains OPEN / BLOCKING W2; AD-040 remains NOT ASSIGNED / NOT STARTED; W7 remains NOT ACCEPTED; Day-One launch remains NOT AUTHORIZED / NOT STARTED.
