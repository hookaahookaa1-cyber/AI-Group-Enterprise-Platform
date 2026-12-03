# W1 1B / 1D Audit-Witness and Operations Evidence Review

**Status:** Source-backed engineering review; architecture/security/operations decisions remain open  
**Date:** 2026-12-03
**Revalidation snapshot:** `main` at `f9188895c76d9c325cac1c886a192f4d0d53ecbf`  
**Related:** Issue #521; PRs #753–#756; PR #789 GAP-10 review; `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md`; `PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md`; `INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md`; `AUDIT_ANCHOR_OPERATIONS_MONITORING_RECOVERY_CONTRACT.md`; W1 operations runbook  
**Scope:** Bounded review of the current anchor coordinator, health probes, in-process health/metrics primitives, and documented backup/incident boundaries.

## 1. Executive assessment

The repository contains useful reference controls: local audit-chain verification, a provider-neutral independent-anchor port, compare-and-set anchor advancement, payload-free health probes, local backup/restore utilities, and scoped incident workflows.

The inspected code does not establish a production independent witness, complete committed-history proof, cryptographic receipt verification, independent anti-rollback authority, external monitoring/alert delivery, on-call response, production restore capability, or operational separation-of-duties enforcement. It does include a local Business-scoped internal notification inbox with role-queue/personal recipients, acknowledgement/resolution and idempotent action records; this is a reference inbox, not external alert delivery or on-call service.

This is an evidence-gap review, not a production security certification. It does not select providers, algorithms, numeric SLO/RTO/RPO/retention values, or authorize production operations.

## 2. W1 1B — source observations and evidence boundary

### 2.1 Current anchor coordinator

Reviewed `src/group_operating_systems/tools/audit_anchor.py`.

The current `AuditAnchorStore` protocol exposes:
- `read_latest_anchor()`;
- `compare_and_set_anchor(expected_sequence, anchor)`.

`AuditChainAnchor` carries sequence, SHA-256 event hash, timezone-aware timestamp and an `anchor_ref`. `AuditChainAnchorCoordinator.anchor_current()`:
1. revalidates Foundation trusted context and exact Group-scope permission;
2. verifies the local audit chain;
3. reads the local head;
4. checks the previous independent anchor against the local chain and rejects local rollback behind it;
5. creates a new anchor reference and compare-and-sets by expected prior sequence.

The `verify()` path checks local chain integrity, reads the independent anchor, rejects an anchor ahead of the local head or a hash mismatch, and reports the number of local events beyond the anchor.

**What this supports:** a useful local-chain-to-anchor consistency check and a CAS-shaped adapter boundary.

**What this does not support:** the coordinator does not enumerate the complete committed witness history, verify a signed manifest or cryptographic receipt, establish trust-root authenticity, prove the independent store is separately administered/durable, or prove that the anchor survives rollback of its own provider's administrative/recovery domain. Those are explicit requirements in the proposed history-proof and production-witness contracts, not demonstrated properties of this coordinator.

### 2.2 Anchor compare-and-set and ambiguous outcomes

The current anchor CAS accepts only `expected_sequence` and an anchor record; the visible protocol does not specify a stable candidate identity lookup or a dedicated status/reconciliation operation.

The coordinator generates `anchor_ref` locally. If a CAS response is lost after the store commits, the caller needs a reliable read-after-unknown strategy. A later `anchor_current()` call may observe the advanced anchor and return it when the local head is unchanged, but the port contract does not explicitly define durability/read consistency, exact candidate matching, or how to distinguish the same candidate from another writer's conflicting anchor at the same sequence.

**Review requirement:** the production adapter contract should state the authoritative resolution semantics for a lost CAS response, including stable candidate identity/fingerprint, exact sequence/hash matching, read consistency and retention. Do not infer those guarantees from the reference Protocol or a fake adapter.

### 2.3 History proof remains a separate missing layer

The current anchor stores one sequence/hash checkpoint. It is not a committed-history manifest. A matching terminal hash does not, by itself, prove that all intermediate committed records are retained, enumerable, ordered and authenticated.

The proposed `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md` correctly separates:
- authenticated manifest and declared range/count/root;
- stable page/cursor semantics and non-omission;
- entry-to-manifest binding and previous-hash continuity;
- authenticated final receipt;
- independently trusted monotonic checkpoint and epoch transition.

The proposal remains unapproved. Before runtime work, Architecture/Security must resolve manifest snapshot linearization under concurrent appends, genesis/trust bootstrap, Group/stream/epoch/scope binding, historical key-revocation semantics, canonical bytes/domain separation, pagination completeness, receipt coverage and common-mode failure domains.

### 2.4 Recovery source and anchor are not interchangeable

The production witness contract states that a witness protects ordering/divergence but does not necessarily retain enough complete payload-free metadata to reconstruct the local audit chain. A separately governed recovery source is therefore required.

A digest, anchor or receipt cannot recreate missing event metadata. The recovery source needs its own completeness, integrity, retention, independent custody, restore and access-control evidence. Its rollback domain must not collapse into the local audit database's backup domain or the witness authority.

## 3. W1 1D — source observations and evidence boundary

### 3.1 Health and metrics are in-process primitives

Reviewed `src/ai_group_platform/health.py` and `src/ai_group_platform/probes.py`.

`HealthRegistry` stores latest service state in process memory under a lock. `MetricRegistry` is likewise an in-process registry. The probes report bounded aggregate values without event payloads, which is a sound minimization boundary for the reference implementation.

`SQLiteOutboxHealthProbe` reads local SQLite counts for PENDING, IN_FLIGHT and DEAD_LETTER, plus oldest pending age and query latency. It reports threshold-based HEALTHY/DEGRADED/UNHEALTHY state using caller-supplied thresholds.

`AuditAnchorHealthProbe` calls the coordinator's local-chain/anchor verification and reports current sequence, anchor sequence and unanchored event count. Its thresholds are also caller-supplied. The probe maps coordinator exceptions to a bounded failure code.

**What this supports:** local, payload-free health snapshots and metric observations for selected outbox/anchor conditions.

**What this does not support:** persistent metric history, cross-process aggregation, external metrics export, alert routing, external notification delivery, paging, escalation, on-call ownership or proof that an operator acted. The in-process registries are not an alerting service. Separately, the local internal notification inbox can hold Business-scoped role-queue/personal items and record acknowledge/resolve actions; it does not prove that an external channel delivered an alert or that an on-call responder was paged.

### 3.2 Coverage gaps in the reviewed probes

The reviewed probes do not expose a complete operational picture for all acceptance signals in the wider contracts/runbook. In particular, no end-to-end external probe/alert path is evidenced for:
- witness/recovery-source availability and independent read-back;
- age/freshness of the trusted checkpoint and history manifest;
- cryptographic receipt/manifest verification status;
- unknown anchor-write outcomes awaiting reconciliation;
- recovery-source lag, retention or restore readiness;
- credential issuer/verifier/key lifecycle health and unresolved issuance outcomes;
- alert delivery failure, paging acknowledgement, escalation age and incident ownership.

This is a bounded observation about the inspected probes, not a claim that no other monitoring code exists anywhere in the repository.

### 3.3 Backup and restore evidence

The local SQLite backup utility and tests provide reference evidence for file backup, checksum/integrity checks, restore/reopen and selected rejection cases. Such evidence is useful for the SQLite adapter boundary.

It does not establish encryption, remote/independent custody, immutable retention, cross-region recovery, production RTO/RPO, independent witness/recovery-source restoration, anti-rollback verification after restore, or a production cutover drill. The runbook correctly treats the local procedure as preparation rather than authorization to restore production.

### 3.4 Incident workflow, internal inbox and separation of duties

`HealthIncidentBridge` converts non-healthy aggregate health checks into deduplicated Business incident records. `IncidentApplicationService` applies trusted-context and exact-Business permission checks to incident reads and lifecycle transitions. A separate `SQLiteInternalNotificationInbox` stores Business-scoped role-queue/personal notifications; `InternalNotificationService` requires trusted identity, scoped read/acknowledge/resolve permissions and active Foundation role-queue membership. Notification actions use expected versions, idempotency keys and request digests. The current tests cover atomic incident-plus-notification creation, rollback/replay after notification persistence failure, acknowledgement/resolution idempotency, personal/role queue isolation and Group/Company/Business scope isolation.

This is a meaningful local operator-inbox capability, but it remains a SQLite reference path. It does not send to an external alert provider, page an on-call person, prove delivery acknowledgement by an external channel, define escalation schedules or assign on-call ownership. The incident and notification services also do not enforce a distinct-actor rule between executor, evidence reviewer and Owner decision-maker; role membership and per-action permissions are not a complete separation-of-duties model. The runbook's distinct roles remain governance requirements, not fully enforced service invariants.

**Review requirement:** Operations/Security should map each reserved action to a technical authorization boundary and prove that executor/reviewer/Owner separation is enforced at the service/API layer, not only described in a runbook or assigned procedurally.

## 4. Cross-cutting acceptance gaps

| Area | Existing evidence | Remaining proof |
|---|---|---|
| Anchor integrity | Local chain verification, previous-anchor comparison, CAS interface | Production independent durability, stable unknown-outcome reconciliation, independent admin/recovery boundary |
| Complete history | Proposed manifest/page/receipt contract | Approved semantics, authenticated implementation, complete enumeration and conformance evidence |
| Anti-rollback | Local coordinator rejects a chain behind its latest anchor | Independently trusted checkpoint custody, restore rollback tests, epoch transition controls |
| Recovery source | Provider-neutral contract and runbook requirements | Independent durable adapter, full metadata retention, export/restore and completeness proof |
| Monitoring and notifications | In-process aggregate health/metrics plus a Business-scoped SQLite internal inbox with role queues and idempotent acknowledge/resolve | External telemetry export, alert transport, paging/delivery receipt, escalation, on-call ownership, durable production incident service and enforced executor/reviewer/Owner separation |
| Backup/restore | Local SQLite file-backed tests | Approved production retention/encryption/custody, RTO/RPO, independent restore and cutover drills |
| Separation of duties | Runbook roles and scoped incident authorization boundary | Technical enforcement across executor/reviewer/Owner roles and negative tests for self-approval |
| Operational acceptance | Draft runbook and reference exercises | Named service ownership, approved thresholds, rehearsed exercises, evidence review and Owner acceptance |

## 5. Required decisions before implementation or operational claims

### Architecture/Security
1. Define the witness and recovery-source failure domains, administrators, identity plane, region, backups and privileged recovery authorities; document residual common-mode risks.
2. Approve genesis/trust bootstrap, canonicalization, signature/hash profiles, domain separation, trust-material distribution, historical verification and key rotation/revocation policy.
3. Specify stable checkpoint candidate identity and authoritative reconciliation after unknown CAS outcomes.
4. Approve complete-history manifest linearization, page/cursor non-omission and authenticated receipt semantics.
5. Define independent monotonic checkpoint custody and authenticated epoch transitions.

### Operations
1. Define the required health signals and service ownership.
2. Approve numeric freshness/backlog/verification/alert thresholds, retention, RTO and RPO; do not infer values from code defaults.
3. Define external telemetry/alert delivery, paging acknowledgement, escalation and on-call response evidence.
4. Specify role mappings and technical executor/reviewer/Owner separation for each privileged operation.
5. Conduct independently reviewed backup/restore, witness outage, unknown outcome, history mismatch, key revocation and recovery-source outage exercises.

### Owner
- Approve provider procurement/activation and any paid service separately.
- Decide reserved trust-root, key-compromise, restore cutover, retention/destructive action and production reactivation matters.
- Accept the Group Foundation gate only after conformance, operational exercises and independent evidence review.

## 6. Minimum future conformance and operational scenarios

- Two concurrent anchor writers using the same expected checkpoint: exactly one CAS succeeds; the loser rereads and resolves the exact candidate.
- Anchor write commits but response is lost: the same stable candidate is found and verified without creating a conflicting checkpoint.
- Same sequence with a different hash/root: hard integrity conflict.
- Restore an older local backup after a newer independent checkpoint: fail closed; no checkpoint rollback or implicit epoch reset.
- Omit, duplicate, reorder or alter a committed-history page/entry: independent verifier rejects the manifest as incomplete/invalid.
- Rotate/revoke a signing key and verify both current authorization and historical evidence according to the approved policy.
- Disable witness or recovery source: health/alert path fires, operator acknowledges, incident is recorded and writes follow approved fail-closed policy.
- Simulate alert-delivery failure and missing acknowledgement: escalation is visible and auditable.
- Executor attempts to approve their own remediation: service/API rejects it; a distinct authorized reviewer and Owner decision are required where policy reserves the action.
- Restore drill from independent recovery evidence: reviewer reproduces completeness, anti-rollback and chain-continuity checks before Owner-authorized cutover.

## 7. Conclusion

W1 1B and 1D have useful provider-neutral contracts, reference implementations, a local incident workflow, and a Business-scoped internal notification inbox. The inspected evidence is still not enough to claim independent production audit durability, complete authenticated history, anti-rollback protection, external alert delivery/on-call, production restore readiness or enforced operational separation of duties.

This review is documentation-only. It adds no runtime API, cryptographic implementation, provider, threshold, production adapter or deployment. Keep PR #753/#754 and the related contracts in review status until Architecture/Security/Operations decisions are recorded. W1/#521 and Phase 6 remain open; TIA production integration remains behind the Group engine acceptance gate.


## 8. Current-main operations and notification revalidation — 2026-12-03

Re-read the current runbook, anchor operations contract, health/incident/inbox source and focused tests. This section consolidates the runbook source review previously carried by PR #753 and updates the earlier PR #756 evidence boundary:

- `HealthRegistry` and `MetricRegistry` remain in-process primitives. `HealthIncidentBridge.record_snapshot(...)` creates/deduplicates Business incident records for non-healthy checks; it does not itself provide external notification delivery.
- `IncidentApplicationService` requires trusted context and exact Business-scoped permission for reads and lifecycle transitions. It records lifecycle actors, but does not assign an executor/reviewer/Owner tuple or prohibit the same actor from performing multiple governed roles.
- `SQLiteInternalNotificationInbox` is a real local reference capability: `NEW`, `ACKNOWLEDGED`, `RESOLVED`; Business-scoped personal/role-queue recipients; explicit Foundation role-queue mapping; active assignment checks; idempotent action ledger; expected-version and request-digest validation. The notification creation path can participate in the same SQLite transaction as incident opening.
- `InternalNotificationService` does not call an external mail, SMS, pager, webhook or chat delivery provider. A local acknowledgement/resolution record is not proof of external delivery or on-call response. No external delivery receipt, escalation timer, on-call rota, or distinct executor/reviewer/Owner enforcement was identified in the reviewed implementation.
- `tests/test_internal_notification_inbox_and_incident_workflow.py` covers atomic incident-plus-inbox creation, acknowledgement/resolution/idempotency, role queue and personal inbox isolation, exact active Foundation role assignment, cross-scope isolation, failure rollback/replay and action-ledger migration. `tests/test_audit_anchor_health_probe.py` covers selected local probe thresholds and fail-closed behavior.
- The runbook remains Draft. Its backup, outbox, witness, incident and alert exercises are preparation/design procedures; no completed independent restore drill, production paging exercise, external notification delivery test or independently reviewed operational exercise is evidenced.
- `AUDIT_ANCHOR_OPERATIONS_MONITORING_RECOVERY_CONTRACT.md` remains Proposed and deliberately leaves numeric thresholds, retention, RTO/RPO, provider and operational ownership to governed decisions.

### 8.1 Runbook exercise classification

| Exercise | Current evidence | Remaining proof |
|---|---|---|
| Witness outage / lost PREPARE or FINALIZE response | In-memory and test-only SQLite reference tests | Approved production witness, authenticated history/receipt and operational evidence |
| Outbox lease expiry, retry and dead-letter | Local SQLite/reference tests | Production destination idempotency, monitoring and independent reviewer workflow |
| Recovery-source omission/truncation/stale manifest | Contract scenarios and design review | Concrete independent recovery-source adapter and deterministic conformance suite |
| Local rollback against independent checkpoint | In-memory anchor reference test | Independently durable checkpoint and production trust boundary |
| Workload issuance replay/revocation/unknown outcome | Local replay/authorization tests; W1 1C deep review documents unknown issuance gap | Approved issuer idempotency/reconciliation contract and production issuer/store |
| Backup restore and full-history verification | Local SQLite backup/restore tests | Independent recovery records, verified receipts/checkpoints and isolated restore drill |
| Internal incident notification | Business-scoped SQLite inbox with role queues and idempotent acknowledge/resolve tests | External alert transport, delivery receipts, paging, escalation, on-call ownership and SoD |
| Credential/key revocation and trust recovery | Contract/design requirements and reference authorization/key lifecycle tests | Production signer/verifier, governed key custody, rotation/revocation and exercises |

**Disposition:** W1 1D remains open. The internal inbox closes part of the local incident-notification lifecycle gap, but does not satisfy external alerting/on-call or independent operational acceptance. The consolidated review is source-backed engineering analysis, not independent assurance or formal Architecture/Security/Operations/Owner approval. No runtime, alert provider, scheduler, numeric threshold, retention, production database or deployment change is authorized.
