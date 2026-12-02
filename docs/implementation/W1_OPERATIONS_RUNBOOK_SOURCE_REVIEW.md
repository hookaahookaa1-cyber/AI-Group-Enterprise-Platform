# W1 1D — Foundation Operations Runbook Source Review

**Status:** Assistant first-pass source review; findings for Architecture, Security and Operations review  
**Scope:** Bounded review of the W1 Foundation Audit, Outbox, Identity and Recovery Operations Runbook against current reference implementation and tests  
**Decision boundary:** This is not an independent operational/security audit, production runbook approval, provider selection, or production readiness certification. No runtime changes are made.

## 1. Sources reviewed

- `docs/implementation/W1_FOUNDATION_AUDIT_IDENTITY_RECOVERY_OPERATIONS_RUNBOOK.md`
- `docs/architecture/PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md`
- `docs/architecture/INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md`
- `docs/architecture/AUDIT_ANCHOR_OPERATIONS_MONITORING_RECOVERY_CONTRACT.md`
- `src/ai_group_platform/backup.py`
- `src/ai_group_platform/incidents.py`
- `src/ai_group_platform/incident_workflow.py`
- `src/ai_group_platform/probes.py`
- `src/ai_group_platform/health.py`
- `src/group_operating_systems/tools/audit_anchor.py`
- `tests/test_platform_backup.py`
- `tests/test_platform_incidents.py`
- `tests/test_foundation_incident_authorization.py`
- `tests/test_audit_anchor_health_probe.py`
- `tests/test_group_tool_audit_anchor.py`
- `tests/test_platform_outbox_crash_recovery.py`

This review is bounded to the listed paths and their described behavior; it does not claim exhaustive repository coverage.

## 2. Runbook alignment that is supported by current reference evidence

### 2.1 Local backup/restore is a reference capability

`SQLiteBackupManager` performs a local SQLite online backup, SHA-256 digest, SQLite `integrity_check`, restrictive local file mode, and no-overwrite publication. Tests cover backup/verify/restore round-trip, checksum mismatch, overwrite refusal, active source transaction rejection, and corrupt-file rejection.

This is useful local reference evidence only. The code explicitly does not provide encryption or remote retention. It does not prove independent backup custody, immutable remote retention, measured RTO/RPO, production backup schedules, or a disaster-recovery service.

### 2.2 Incident lifecycle and authorization have useful local coverage

The local incident registry supports Business-scoped reads, deduplicated active incidents, bounded reason codes, lifecycle transitions, and event history. `IncidentApplicationService` verifies trusted request context and re-authorizes the requested permission at exact Business scope for reads and transitions. Tests cover forged context rejection, cross-Business read denial, invalid transitions, history, health-to-incident deduplication, and same-database Foundation integration.

This does not prove a production incident-management service, notification delivery, on-call routing, or independent evidence custody.

### 2.3 Outbox and anchor reference tests cover selected crash/retry paths

The local outbox tests cover process restart, lease expiry, at-least-once delivery semantics, stable event identity, and transaction rollback/cancellation cases. The audit-anchor tests use an in-memory anchor store and cover stale local restore detection, process restart with pending events, compare-and-set conflict, and a simulated lost response after an anchor write that is resolved by rereading the same state.

These tests prove selected application/reference behavior, not independent production durability, production witness receipt authentication, or complete-history recovery.

### 2.4 Health probes fail closed for selected reference failures

`AuditAnchorHealthProbe` requires explicit caller-supplied warning/critical event-count thresholds and reports invalid/unavailable anchor verification as unhealthy. `SQLiteOutboxHealthProbe` reports local pending/in-flight/dead-letter counts and oldest pending age. `HealthRegistry` and `MetricRegistry` are in-process primitives.

This is not evidence of metrics export, persistent monitoring, alert delivery, paging, on-call acknowledgement, or operator handoff.

## 3. Concrete gaps between runbook procedures and current implementation

### 3.1 Separation of duties is described but not enforced by the incident workflow

The runbook requires distinct coordinator, executor, evidence custodian, independent reviewer, and Owner decision-maker, and prohibits the executor from independently approving their own remediation.

The reviewed `IncidentApplicationService` verifies identity and permission for each operation, but the reviewed interface does not model incident role assignments, bind an executor to a separate reviewer, or enforce that the same actor cannot approve their own remediation. The current incident registry records lifecycle actor IDs, not the full evidence/approval separation model.

**Implication:** Role separation remains an operational governance requirement and cannot be claimed as enforced by this local incident workflow.

### 3.2 No production notification, alert delivery or on-call path is present in the reviewed components

The incident registry docstring explicitly describes local incident recording without sending notifications. The health and metric registries are in-process. The anchor monitoring contract lists required signals and alert acceptance scenarios, but the reviewed implementation does not provide an external alert sink, delivery acknowledgement, escalation schedule, or on-call ownership.

**Implication:** Runbook alerting, escalation and operator handoff remain unexercised and blocked on an approved production monitoring/notification design and service.

### 3.3 Current anchor probe does not cover the full operational signal contract

The probe reports current sequence, anchor sequence, unanchored event count, probe latency and failure count. The broader operations contract additionally requires age/freshness, last successful read-back, backend reachability, receipt verification status, trusted high-water checkpoint, relay pending/unknown outcomes, and last complete local-plus-independent verification.

The reviewed coordinator/store contract exposes a sequence/hash anchor abstraction. It does not by itself establish cryptographically authenticated receipts, independently retained checkpoint history, complete committed-history proofs, or an independent recovery source.

**Implication:** The probe is a partial reference health check, not the production observability/verification surface required by the runbook and operations contract.

### 3.4 Restore procedure is not executable end-to-end with current production components

The local backup utility can verify a local file checksum and SQLite integrity. The reviewed anchor test double can detect a local database restored behind its latest in-memory checkpoint. The independent recovery-source contract requires complete payload-free event metadata, manifests, authenticated retrieval, completeness verification and separate trust/failure domains; no production recovery-source adapter is established by the reviewed sources.

**Implication:** The runbook's independent history retrieval, receipt/manifest verification, reviewer reproduction, and controlled production cutover steps remain design requirements, not currently executable production procedures.

### 3.5 Workload issuance unknown-outcome handling remains blocked

The runbook correctly states that the current issuer port lacks stable request/reconciliation operations and instructs operators not to mint a replacement credential blindly. The separate W1 1C review in PR #752 documents the code-level gap and questions for Architecture/Security.

**Implication:** The procedure is safe as a containment instruction, but successful operational reconciliation cannot be exercised until the issuance contract is reviewed, approved, and implemented.

### 3.6 Reference SQLite components are not a production persistence choice

The reviewed backup, incident and outbox paths use SQLite reference implementations. Incident registry schema initialization and local transaction behavior are tested, but these facts do not select a production database or establish cross-database atomicity, independent durability, remote retention, or production restore objectives.

**Implication:** No inference that Supabase, PostgreSQL, or another database has been selected or accepted should be made from this reference evidence.

## 4. Exercise classification

| Runbook exercise | Current evidence classification | Remaining blocker |
|---|---|---|
| Witness outage / lost prepare or finalize response | Partial reference/fake coverage | Approved production witness, authenticated history and operational evidence |
| Outbox lease expiry, retry and dead-letter | Local SQLite reference tests | Production destination idempotency, monitoring, alerting and reviewer workflow |
| Recovery-source omission/truncation/stale manifest | Contract scenarios only in reviewed sources | Concrete recovery-source adapter and deterministic conformance suite |
| Local rollback against independent checkpoint | In-memory anchor reference test | Independently durable checkpoint and production trust boundary |
| Workload replay/revocation/unknown issuance | Some local identity/replay behavior; issuance reconciliation gap documented in PR #752 | Approved issuer idempotency/reconciliation contract and production issuer/store |
| Backup restore and full-history verification | Local backup/restore tests only | Independent recovery records, verified receipts/checkpoints, isolated production restore drill |
| Alert delivery, escalation and handoff | Not evidenced by reviewed implementation | Production alert provider, on-call ownership, delivery tests and runbook exercise |
| Credential/key revocation and trust recovery | Contract/design requirements and reference authorization tests | Production signer/verifier, governed key custody, rotation/revocation and exercises |

## 5. Recommended follow-up before W1 1D acceptance

1. Architecture/Security/Operations review and approve the 1B witness history-proof/receipt-verification semantics before implementing runtime APIs.
2. Approve the 1C stable issuance identity, exact-claims binding, issuer idempotency, unknown-outcome state machine and reconciliation path before runtime changes.
3. Decide and document operator role assignment and separation enforcement: whether it belongs in Foundation authorization, an incident workflow service, or a governed external operations process.
4. Select an alert-delivery/on-call design only after reviewing quotas, security, retention, privacy, cost and operational ownership.
5. Implement and test the complete health/monitoring contract against approved policy values; do not invent numeric thresholds.
6. Establish an independent recovery-source and witness implementation with explicit failure-domain and administrative separation.
7. Conduct isolated restore, rollback, outage, lost-response, replay, revocation and alert-delivery exercises; preserve test IDs, evidence, observed recovery durations and independent reviewer outcomes.
8. Obtain explicit Owner acceptance of residual risks, providers, operational ownership, recovery objectives and production activation.

## 6. W1 1D status

The runbook is a useful provider-neutral draft and aligns with the documented non-production boundary. Selected local tests support parts of its reference procedures. It is **not** an operationally accepted production runbook.

W1 1D remains open because the reviewed repository evidence does not establish production alert delivery/on-call, independent witness and recovery-source services, authenticated complete history, production key custody, workload issuance reconciliation, or independent restore drills with Owner acceptance.

## 7. Explicit non-authorization

This review does not select or procure Supabase or any other database, monitoring, notification, witness, recovery, identity, KMS/HSM or hosting provider. It does not authorize paid services, production credentials, confidential-data transfer, production deployment, cutover, or launch. SQLite and in-memory components remain reference/test mechanisms unless separately accepted. W1 Phase 6 and issue #521 remain open.
