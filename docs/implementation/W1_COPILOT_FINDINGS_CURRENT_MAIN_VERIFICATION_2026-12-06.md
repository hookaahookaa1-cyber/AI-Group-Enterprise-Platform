# W1 Copilot Findings — Current-Main Verification Register

**Prepared:** 2026-12-06  
**Branch base / inspected main tip:** `0168afe8e053dbb10fd62f40314ec4b8bf28bcd2`  
**Prior report SHA:** `63f5e7f23bf2f3ab76fd3819ce544dc9a68c4159`  
**Comparison:** current main is two commits ahead of the report SHA; both commits modify only `docs/implementation/AUTOMATED_ACTIVITY_LOG.md` (16 additions, 0 deletions). The application source baseline is therefore unchanged by those two commits.  
**Status:** verification register and execution handoff only; no runtime, schema, API, permission, provider, credential, retention, deployment or production change.

## 1. Purpose and evidence boundary

This register rechecks the uploaded **AD-040 Phase-Aware Findings Reclassification Report** against the current repository default branch. It is not AD-040, independent assurance, contract acceptance, or production certification.

Source files were fetched from the current default branch, and the current-main commit was compared with the report's reclassification SHA. No local checkout or test execution was available in this pass. Statements below distinguish direct source observations from unverified composition and test evidence.

## 2. Current-main source verification

| Finding | Current source observation | Current disposition |
|---|---|---|
| F-01 / EC-05 | `FoundationApplication.register_evidence_as` derives a trusted employee and calls `EvidenceRegistryService.register`; the facade path does not call `require_scope`. The service publishes content through `put_scoped` before the metadata/Foundation-audit transaction, then attempts compensation on failure. | **CONFIRMED CURRENT-PHASE GAP.** Exact target-scope authorization before content publication remains absent in the inspected call path. Compensation does not provide cross-store atomicity. |
| F-02 / EC-02 | `ScopedAccessControl.require_scope` invokes `_audit_scope_denial` before raising the denial for its rejection branches. `_audit_scope_denial` directly calls `repository.append_audit`. | **CONFIRMED FAILURE-SEMANTICS GAP.** An append exception can replace the intended denial. |
| F-03 / EC-12 | `SecretAccessService._authorize` records a denied event before raising `AccessDeniedError`. | **CONFIRMED FAILURE-SEMANTICS GAP.** A sink exception can replace the intended denial. |
| F-04 / EC-12 | `put_version`, `activate_version` and `retire_version` mutate the store before calling `_record`; the current audit port has no typed acknowledgement in the inspected implementation. | **CONFIRMED CURRENT-PHASE GAP.** Intent/terminal ordering, stable operation identity, typed acknowledgement and UNKNOWN resolution need a reviewed contract and deterministic reference behavior. |
| F-05 / EC-07 | `TaskOutputAuditSink` is an injected Protocol in `TaskOutputApplicationService`. The bounded code search did not establish a concrete configured runtime composition. | **NOT PROVEN — COMPOSITION GAP.** Do not claim global absence from a bounded search. Identify a concrete deterministic reference sink/composition and transaction/failure tests. |
| F-06 / EC-08 | ToolBroker audit metadata currently chooses `worker_id` or `role_id`; adapter calls pass `role_id` as `actor_id`. Existing repository history for PR #606 explicitly describes this adapter field as immutable task-role metadata, not an authenticated employee identity or authorization credential; Foundation authorization remains ToolBroker's responsibility. | **REFINE THE REPORT'S CLASSIFICATION.** This is an attribution/contract-binding gap requiring proof that principal, employee, worker, role, assignment and exact scope remain separately bound. The inspected evidence does not by itself prove an authorization bypass merely because the adapter's `actor_id` is a role ID. |
| F-07 / EC-09 | Reconciliation defines Protocols for authorization, audit, evidence verification and transaction handling. The bounded inventory reports no established concrete configured sink/actor resolver. | **NOT PROVEN — CONTRACT/COMPOSITION GAP.** Preserve SoD, distinct submitter/reviewer, transaction mismatch rejection and no-retry-after-ambiguous-audit semantics; prove the exact reference composition. |
| F-08 / EC-10/11 | Reference witness/recovery interfaces and test implementations exist, but they do not prove independent production custody, complete authenticated history, separate administration or approved retention/backup/restore operations. | **PHASE-SPLIT.** Reference conformance contracts/tests are current W1 work; independent durable production infrastructure and operational evidence remain later mandatory gates. |

## 3. Evidence and test status

The current repository documentation corroborates the EC-05 call-path gap and explicitly states that existing evidence tests do not establish exact-scope authorization in the Foundation facade. The current EC-12 Architecture/Security review likewise records mutation-before-audit, denial-append replacement, missing stable identities/typed acknowledgement, and incomplete TIA-local denial evidence.

This verification pass did **not** execute tests. The source review therefore does not claim that any current test passes or fails on the inspected head. Existing intentionally red characterization probes must not be treated as conformance acceptance.

The current bounded source review also does not establish a complete AST/call-site census or global runtime-composition absence for F-05/F-07.

## 4. Required next work — dependency-safe

1. **D02 contract reconciliation first:** reconcile F-01–F-04 and F-06 attribution semantics with D05 policy, D01 operational UNKNOWN/exception handling, D04 records lifecycle, and Architecture/Security review. D02 v1.1 remains a draft; no permission names or new audit classes are approved by this register.
2. **Prepare deterministic tests, without changing runtime behavior:** denial-audit append failure; exact-scope evidence denial before content-store effects; content/metadata/audit/compensation ambiguity; SecretAccess intent/effect/terminal-ack ambiguity; and role/principal/employee/worker/assignment mismatch cases.
3. **Resolve F-05/F-07 composition evidence:** enumerate reachable composition roots, identify concrete deterministic reference sinks/resolvers or explicitly record the missing composition, and test submit/replay/review or reconciliation outcomes with transaction and audit faults.
4. **Keep F-08 split correctly:** specify and test isolated reference witness/recovery behavior now; do not claim independent production recovery, administration, retention, backup or restore evidence.
5. **Obtain required contract reviews and formal AD-040:** the current internal technical reviews are not independent assurance. AD-040 remains NOT ASSIGNED / NOT STARTED in the latest recorded project baseline. This assistant must not represent its own work as independent AD-040.
6. **Only after the repository's stated contract/review gates are satisfied** consider runtime implementation. Keep every change narrow, source-backed, on a fresh-main branch, and validated on its exact head.

## 5. Current project gates

- W1 / Issue #521: **OPEN / BLOCKING W2**.
- W2: **BLOCKED** pending W1 exit evidence acceptance.
- W7: **NOT ACCEPTED**.
- TIA production integration: **DEFERRED behind W7**.
- Day-One launch: **NOT AUTHORIZED / NOT STARTED**.
- AD-040: **NOT ASSIGNED / NOT STARTED**.
- Mandatory production gates remain **NOT PROVEN**: independent durable recovery-record store; administrative privilege separation from the local DB administrator boundary; Owner-approved retention, backup and restore policy with operational evidence.

## 6. Change boundary

This document is a source-verification and planning artifact only. It does not accept D02, create/grant permissions, add audit classes, select a provider, authorize credentials or spending, alter retention/deletion, enable production integrations, or authorize deployment, external outreach, or launch.
