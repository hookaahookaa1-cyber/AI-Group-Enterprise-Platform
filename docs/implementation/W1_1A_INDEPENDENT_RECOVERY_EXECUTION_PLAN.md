# W1 1A — Independent Recovery Store Execution Plan

**Document type:** Dependency-safe implementation sequence and acceptance checklist  
**Status:** Proposed execution plan — not a policy, provider, retention, permission or production approval  
**Baseline:** `main` at `36bdb4f0b96047ed6d9772a9f54e807764546e8b` (2026-12-04; refreshed successor baseline)  
**Related:** Issue [#521](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/521), Issue [#455](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/455), [Independent Audit Recovery-Source Contract](../architecture/INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md), [Backup/Restore Production-Acceptance Review](W1_1A_BACKUP_RESTORE_PRODUCTION_ACCEPTANCE_REVIEW.md), [Cross-Store Persistence Register](FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md)

> This plan sequences work that can proceed without an Owner decision and identifies the exact points where a reserved decision becomes necessary. It does not select a provider, create infrastructure, set retention/RPO/RTO values, grant permissions, or authorize production activation.

## 1. Executive disposition

The three pre-production requirements remain **open**:

1. An independent, durable recovery-record store.
2. Administrative and credential separation from the local application/database administration boundary.
3. An approved retention, backup and restore policy, supported by operational evidence.

The repository already contains meaningful provider-neutral reference work: a recovery-source port, immutable payload-minimized recovery records, signed manifests and receipts, checkpoint lineage/anti-rollback verification, manifest-pinned enumeration, recovery/witness reconciliation, and fail-closed restore-state assessment. It also contains local SQLite backup/verify/restore behavior and a bounded file-backed runtime round-trip test.

Those components are not a deployed recovery service. The recovery-source reference model currently consumes the separate `PreparedGroupToolAuditEvent` shape; it does not establish complete Foundation `AuditEvent` coverage. No independent durable adapter, separately administered production account, production credential/key custody, approved retention, cross-store restore, measured RPO/RTO, or production restore drill is established.

**Conclusion:** do not repeat already-covered reference tests or create a local SQLite implementation and call it independent. Continue with source-boundary and conformance preparation; defer provider/infrastructure and policy decisions until the technical package is ready to present.

## 2. Evidence baseline — what exists and what it proves

| Area | Existing evidence | Limit that remains |
|---|---|---|
| Recovery-source contract | Provider-neutral `AuditRecoverySource` port and required write/read/lookup/list/manifest/export semantics | Port declaration is not a durable service or provider adapter |
| Recovery records | Immutable payload-minimized records, scope/stream/epoch/sequence/event/hash binding | Current factory is based on Group Tool `PreparedGroupToolAuditEvent`, not Foundation `AuditEvent` |
| Integrity and completeness | Signed recovery manifests, ordered record roots, pinned enumeration, package verification and explicit completeness checks | Test/reference verification does not establish independent source administration or operational durability |
| Write acknowledgement | Signed durable-write receipt model and stable idempotency/unknown-outcome resolution | A signed source assertion is not proof of physical durability or administrative independence |
| Checkpoint continuity | Signed checkpoint lineage and monotonic epoch/sequence checks | Trusted checkpoint custody/CAS storage and anti-rollback administration are not production-established |
| Restore assessment | Fail-closed classifications for local/recovery/witness match, gaps, skew and conflicts | Assessment does not execute or authorize restore; append remains blocked pending governed decision |
| Local backup | SQLite backup API, integrity check, SHA-256, no-overwrite publication, verify and restore to a new local path | No encryption, remote retention, independent custody, cross-store consistency or production DR proof |
| Operations | Draft recovery/identity runbook and reference exercises | No accepted production schedule, external alert/on-call path, independent restore drill or approved numeric thresholds |

The detailed source-backed findings remain in the linked recovery contract, W1 reviews and Cross-Store Persistence Register. This table is a reconciliation summary, not a claim that those controls have been approved.

## 3. Execution sequence

### Work package A — Freeze the evidence boundary (can proceed now)

1. Keep the three audit/evidence models distinct:
   - Foundation `AuditEvent`;
   - Group Tool `PreparedGroupToolAuditEvent`;
   - `SecretAccessAuditEvent`.
2. Map each source model to the recovery contract and identify missing fields, producer coverage and authority boundaries. Do not silently coerce one model into another.
3. Define the authoritative recovery set and cross-store dependencies as an evidence map: local audit/outbox, witness history, recovery records/manifests/checkpoints, identity/replay state, evidence metadata/content references, and other stores only where source evidence shows they are in scope.
4. Preserve `UNKNOWN / NOT_PROVABLE` for missing or incomplete evidence; quarantine identity/content/scope conflicts. Do not infer loss, success, or safe retry.
5. Reuse the existing focused conformance evidence. Add tests only for a newly identified uncovered failure hypothesis; do not duplicate the existing 139-test W1 focused suite without a reason.

**Exit evidence:** reviewed source-to-recovery mapping, explicit unknowns, and a list of unimplemented adapter obligations. No provider or policy decision is required for this package.

### Work package B — Adapter-neutral conformance preparation (can proceed now)

Prepare the acceptance harness/specification for any future adapter, without creating a pretend production implementation. It must cover:

- exact immutable identity and idempotent same-record replay;
- hard conflict for changed content under an existing identity;
- durable acknowledgement semantics and lost-response resolution;
- ordered, manifest-pinned enumeration with explicit completeness;
- scope isolation and least-privilege read/write behavior;
- independent read-back and integrity verification;
- source outage, unavailable lookup, duplicate, retry, timeout and unknown outcome;
- checkpoint compare-and-set/monotonicity and rollback detection;
- export/import integrity and recovery-package verification;
- auditability of privileged operations and administrative changes.

A fake/in-memory test double may exercise interface behavior only. It must never be described as independent, durable, production-ready, or evidence of backup retention.

**Exit evidence:** adapter conformance checklist and tests tied to specific failure hypotheses. No live credentials or external service is needed.

### Work package C — Independent durable adapter (provider decision eventually required)

After the provider-neutral contract and source-model mapping are reviewed:

1. Present provider-neutral options and their failure-domain/admin-separation characteristics.
2. Obtain the applicable architecture/security review and the Owner decision on provider/infrastructure and any cost or external commitment before provisioning.
3. Implement the selected adapter behind the platform-owned port; do not expose provider SDK types to application/domain code.
4. Demonstrate separate administrative principals, credential issuance/rotation/revocation, scoped access, audited privileged operations, deletion protection and independent recovery authority.
5. Demonstrate that local database administrators cannot silently modify both the source records and their trusted verification/checkpoint material.
6. Prove durable acknowledgement, exact read-after-write, stable idempotency, immutable conflict behavior, manifest completeness and recovery under provider/account/region/identity-plane outage scenarios.

**Exit evidence:** deployed adapter in a non-production controlled environment, exact-head conformance evidence, independent administration evidence and a reviewed threat/failure-domain assessment.

### Work package D — Retention, backup and restore policy (policy decision deferred until needed)

Prepare the policy decision package only after the authoritative recovery set, data classification and candidate storage boundary are known.

Required policy topics:

- record classes and permitted metadata;
- retention schedule and deletion controls;
- legal hold and preservation exceptions;
- encryption in transit/at rest and key custody;
- backup frequency, independent copies, immutability/deletion protection and geographic/failure-domain separation;
- restore-point selection and verification;
- RPO/RTO targets supported by business-impact analysis and measured capability;
- restore authorization, executor/reviewer separation, Owner-reserved decisions and emergency access;
- evidence export, access logging, disposal and post-restore reconciliation.

D05 owns policy disposition; D04 advises on records lifecycle; D02 supplies technical feasibility and control evidence; D01 defines operational procedures. Legal/compliance constraints must be identified before numeric retention or deletion rules are proposed. Do not invent default retention, RPO or RTO values.

**Decision trigger:** request Owner/CEO decisions only when the options, impact, cost, risk and recommendation are concrete enough to decide. Until then, leave values explicitly TBD and continue provider-neutral preparation.

### Work package E — Restore and operational acceptance

After a real independent adapter and approved policy exist:

1. Test backup and restore for every store in the declared recovery set, including cross-store recovery-point skew.
2. Test clean-room restore when the primary account, region, identity plane or normal operator credentials are unavailable.
3. Validate application invariants after restore: audit sequence/high-water, witness lineage, outbox/inbox state, task leases/fencing, identity replay/revocation, evidence metadata/content references, migrations and duplicate-effect prevention.
4. Exercise corruption, truncation, tampering, missing manifests, unavailable source, stale backup, credential loss, partial restore and conflicting recovery points.
5. Measure actual recovery duration and data-loss window; compare results with approved RTO/RPO only after those values are approved.
6. Record exact versions, environment, actor roles, test/run IDs, evidence, results, residual risks and assistant-led assessment with Owner acceptance where reserved.
7. Keep append/replay/restore fail-closed until the separately governed restore decision and required authorization are present.

**Exit evidence:** reproducible restore-drill record, complete recovery evidence, operational runbook, assistant-led verification, accepted residual-risk disposition and Owner acceptance under the existing gates.

## 4. Responsibility and authority boundaries

| Function | Responsibility in this sequence |
|---|---|
| D05 Legal & Governance | Policy owner for retention/control objectives and legal/compliance disposition |
| D02 Technology & AI Systems | Technical custodian; contracts, adapter, conformance and security implementation |
| D01 Operations | Backup/restore operations, monitoring, incidents, quarantine and runbooks |
| D04 Learning & Knowledge | Records lifecycle consultation and information-management alignment |
| Architecture/Security | Review architecture, trust boundaries, threat model, key and admin separation |
| AD-040 | Independent assurance; must not be replaced by this implementation review |
| Owner/CEO | Reserved provider/cost, policy/risk, permission, restore and production decisions where applicable |

This is a work allocation, not a grant of permissions or a claim that the required reviews/approvals have occurred.

## 5. Owner-decision deferral rule

No Owner decision is requested by this plan. Escalate only when one of the following becomes a real blocker:

- a provider, account, region, paid service or external commitment must be selected;
- numeric retention, RPO/RTO, deletion or legal-hold policy must be approved;
- production administrator identities, key custody or privileged permissions must be authorized;
- a real restore, replay, append release or production cutover requires reserved authority;
- a material residual risk or exception requires acceptance.

When triggered, present one decision at a time with options, evidence, recommendation, cost, risk, reversibility and consequences of deferral. Continue all safe preparatory work while awaiting that decision.

## 6. Production gate — non-negotiable

The three original requirements are considered satisfied only when all of the following are evidenced:

- [ ] Independent durable recovery store exists and acknowledges immutable records before the governing protocol treats them as recoverable.
- [ ] Its administrators, credentials, recovery authority and backup/restore domain are demonstrably separate from the local application/database administration boundary.
- [ ] Approved retention, backup, encryption/key-custody and restore policy is implemented and operationally enforced.
- [ ] Complete cross-store recovery and fail-closed reconciliation are demonstrated.
- [ ] Restore drills are measured, evidence-verified and assessed against approved objectives; no separate independent human reviewer is required under DEC-AUTH-005.
- [ ] Runbooks, monitoring, escalation, access logs and separation of duties are operationally accepted.
- [ ] Issue #521, Issue #455, W1 1A/1B/1D and the applicable Group W7/Phase 6 gates are closed through their governed acceptance process.
- [ ] Owner/CEO gives the separate production/launch authorization where required.

Until then, SQLite remains reference/development/test-only; no production readiness or TIA production activation may be inferred.

## 7. Explicit non-authorization

This plan does not approve the proposed event taxonomy, select a provider/account/region, set retention/RPO/RTO values, authorize paid usage, create production credentials or keys, grant permissions, activate a scheduler/adapter, perform restore/replay, move confidential data, or change any production gate.
