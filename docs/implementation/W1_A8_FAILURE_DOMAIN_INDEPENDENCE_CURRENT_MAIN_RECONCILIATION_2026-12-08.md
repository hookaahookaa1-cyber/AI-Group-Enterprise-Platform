# W1 A8 — Failure-Domain Independence Current-Main Reconciliation

**Status:** BOUNDED SOURCE INVENTORY COMPLETE; INDEPENDENCE NOT PROVEN; A8 OPEN  
**Inspected main:** 4eb732b993f93b88ce801b5246f2e26d0b918cf4  
**Related:** W1_A8_THREAT_MODEL_AND_FAILURE_DOMAIN_INDEPENDENCE_RECONCILIATION_2026-12-08.md (draft on PR #1067); W1_AUDIT_RELAY_WITNESS_CONFORMANCE_GAP_MATRIX.md; AD-040; D01/D02/D04/D05 controls

## 1. Executive disposition

The repository defines distinct logical event models, stores, ports and reference protocols. It does not establish a production topology or independent physical, administrative, identity, key, backup, restore, monitoring or provider planes.

A separate class, Protocol, SQLite table/file, process abstraction or test double is not evidence of separate physical, administrative, credential, key, backup, restore, monitoring or provider failure domains. UNKNOWN means unknown, not independent and not necessarily shared.

## 2. Plane inventory

| Plane | Source-backed implementation | Established | Unknown / not proven |
|---|---|---|---|
| Secret material/audit | SecretStorePort, SecretAuditPort, InMemorySecretStore, InMemorySecretAuditStore, SecretAccessService | JIT access facade, metadata-only SecretAccessAuditEvent shape, explicit principal/scope policy port | Production vault, durable Secret audit, independent custody, persistence, key management, backup/restore, administrator and credential separation |
| D01 incident/exception | HealthIncidentBridge, SQLiteIncidentRegistry, IncidentApplicationService, SQLiteInternalNotificationInbox, InternalNotificationService | Local Business-scoped incident and role/personal inbox capabilities | Independent exception sink, trusted generic incident-open path for Secret audit exceptions, external delivery provider/receipt, paging/escalation/on-call response, separate account/credentials/backups |
| Foundation audit | AuditEvent, RegistryRepository, SQLiteRegistryRepository | Foundation event model and SQLite audit_events persistence | Production DB choice, independently administered audit custody, complete pinned history, Foundation recovery adapter, independent backup/restore and monitoring |
| Group Tool local audit | PreparedGroupToolAuditEvent, SQLiteGroupToolAuditSink | Separate event/outbox model and local chain semantics | Production persistence, separate operator/admin boundary, account/credential/backup/restore proof |
| Group Tool witness | AuditAppendWitnessStore, AuditAppendWitnessCoordinator, InMemoryAuditAppendWitnessStore; test-only SQLite adapter | PREPARED/local append/COMMITTED reference protocol and test conformance | Selected production witness adapter, independent durable custody, provider/region/account, admin/credential separation, authenticated complete-history enumeration |
| Chain anchor | AuditAnchorStore, AuditChainAnchorCoordinator | Protocol says production implementation must be outside audit DB; coordinator checks local chain against prior anchor | Concrete provider, actual separate custody, read-after-unknown semantics, independent administrators/credentials, trusted root and anti-rollback durability |
| Recovery | AuditRecoverySource, RecoveryRecord/Manifest/WriteReceipt/Checkpoint reference models | Provider-neutral contracts and reference verification; current factory input is Group Tool event shape | Foundation/Secret coverage, independent durable source, trusted checkpoint/key distribution, production read-back, independent retention/backup/restore |
| Identity/authorization | Foundation trusted-context verifier and scoped authorizers | Some service paths revalidate trusted context and scope | Whether identity provider, directory, signing keys, privileged roles, break-glass identities and administrators are independent across planes |
| Backup/restore | Local SQLite backup/restore utilities and reference recovery assessments | Local utilities and append-blocked diagnostic restore model | Production backup service, account/region separation, immutable/offline copy, separate restore credentials/operators, cross-plane restore tests and anti-rollback |
| Monitoring/notification | In-process HealthRegistry/MetricRegistry, health probes, internal inbox | Aggregate local health snapshots and local inbox state | External telemetry export, alert transport, independent monitoring credentials, delivery receipt, paging/escalation, on-call staffing and operator action proof |

## 3. Common-mode threat register

| Threat | Potential impact | Current disposition |
|---|---|---|
| Shared process/host failure | Multiple logical stores/registries unavailable together | Production process/host topology UNKNOWN |
| Shared database/file/account failure | Audit, incident, inbox, witness or recovery data share rollback/deletion domain | Separate tables and shared-connection patterns exist; actual placement UNKNOWN |
| Shared privileged administrator/break-glass identity | One administrator could alter source, witness, checkpoint, recovery and logs | No complete cross-plane privileged-role/account inventory |
| Shared identity provider/signing credentials | Identity outage/compromise affects authorization and evidence administration | Provider and credential topology UNKNOWN |
| Shared key custody/trust bootstrap | Key compromise/unavailability undermines witness, anchor and recovery evidence | Reference key IDs/signatures exist; production custody/rotation/revocation unproven |
| Shared backup/restore operator or snapshot | Rollback erases source evidence and supposed independent witness/checkpoint | Test separation is not a real independent failure domain |
| Shared monitoring/notification path | Common outage suppresses detection across planes | Health/metrics in-process; inbox local; no external delivery proof |
| Exception-channel dependency on failed audit path | Denial evidence failure also prevents exception reporting | Independent D01 exception path not established; keep exception outcome UNKNOWN |
| Recovery-source/witness conflation | Absence in one source misread as complete history/loss in another | Group Tool recovery does not cover Foundation/Secret |
| Privileged/scope widening | Compromised resolver exposes or reconciles unrelated Business data | Exact-scope controls exist in some paths; universal cross-plane administrative matrix absent |

## 4. Evidence-backed boundaries

- SecretAccessService uses SecretAuditPort; the inspected concrete audit store is in-memory. PR #1086 preserves denial when append fails, PR #1091 classifies known pre-provider denial, and PR #1094 suppresses raw causes in formatted gateway tracebacks. None creates a durable independent exception channel or independent Secret audit custody.
- Foundation AuditEvent is separate from Group Tool PreparedGroupToolAuditEvent. TIA reconciliation/model-usage relays append/confirm Foundation events and acknowledge their source outboxes; they do not obtain Group Tool witness receipts by doing so.
- FoundationWitnessedGroupToolAuditSink witnesses Group Tool PreparedGroupToolAuditEvent through its local sink/coordinator. It is not a witness bridge for Foundation audit_events.
- The anchor Protocol describes an outside-audit-database implementation, but no concrete production provider or independent administration evidence is identified.
- Recovery factory consumes Group Tool events only. Foundation and Secret recovery remain UNKNOWN / NOT_PROVABLE. The read-only loader depends on caller-supplied trusted checkpoint/public key; it does not bootstrap their trust.
- HealthIncidentBridge projects local health into Business incidents. Internal inbox acknowledgement/resolution is not external delivery or on-call response proof.
- Local SQLite backup/restore utilities do not establish independent backup accounts, regions, operators, credentials or restore authority.

## 5. Permitted and unsupported claims

Permitted:
- The code defines distinct Secret, Foundation, Group Tool witness, anchor and recovery abstractions.
- Some reference implementations use in-memory or SQLite storage.
- The anchor contract requires a future production implementation outside the audit database.
- Current Group Tool recovery reference semantics do not cover Foundation or Secret events.
- Production topology and cross-plane independence have not been established by inspected sources.

Unsupported:
- Witness is independently hosted or anchor separately administered.
- Exception channel survives Foundation/Secret audit failure.
- Recovery is independent of source database or administrators.
- Monitoring is independent and will alert an operator.
- All three audit streams are durably backed up.
- A separate table, Protocol, Python class or test fixture proves independent custody.

## 6. Required A8 close evidence

Architecture/Security with D01 and relevant system owners must produce a versioned target-vs-deployed topology identifying for each plane:
1. Deployment boundary: process/service, host/cluster, cloud/provider, region, account/subscription/project; intended target versus deployed reality.
2. Data plane: database/object store, file/volume, transaction boundary, replication, durability and authoritative source.
3. Identity plane: identity provider, service principals, human privileged roles, break-glass access and authorization administration.
4. Key plane: signing/encryption key owners, KMS/HSM or other custody (if any), rotation/revocation, trust bootstrap, offline recovery and key-access audit.
5. Backup/restore plane: destination/account/region, immutability/offline controls, restore credentials/operators, retention owner and restore test evidence.
6. Monitoring/exception plane: telemetry collector, alert transport, notification receipt, escalation/on-call ownership, and failure path when source audit and exception channel fail together.
7. Common-mode scenarios: provider/region outage, shared administrator compromise, identity/key compromise, account suspension, backup deletion, restore rollback, monitoring outage and network partition.
8. Evidence for each claimed separation: deployment records, access inventory, provider contract/verified state, independent read-back, restore exercises and operational ownership.

Each relationship must be labeled SHARED, SEPARATE WITH EVIDENCE, or UNKNOWN / NOT PROVEN, cite its evidence and identify the owner of unresolved decisions. Do not populate unknown values by inference.

## 7. Guardrails and authority

- Preserve existing incident, outbox and internal-notification systems; no parallel exception queue, duplicate incident store, second effect journal or direct low-level persistence workaround.
- Preserve caller-facing authorization: denial remains denial if evidence/exception recording fails; exception-channel failure remains UNKNOWN, never allow.
- Keep SecretAccessAuditEvent, Foundation AuditEvent, Group Tool witness evidence and recovery records distinct unless an explicit reviewed mapping is approved.
- Do not add per-record approval/witness gates to routine authorized Group-wide commercial reads, research, comparison, verification, analysis or coordination. A8 is a control-plane resilience review, not a commercial data-access restriction.
- Production topology, external service providers, operational supplies, paid services, credentials/key custody, backup/restore provider, retention, deployment and launch remain Owner-reserved.
- This inventory is not production topology approval or independent assurance.

## 8. Status

A8 source inventory is complete for this bounded review; failure-domain independence remains NOT PROVEN. A8 remains OPEN. No code, tests, provider, credential, key, retention, backup, restore, external notification, deployment or production changes were made. The latest exact-head Final Enterprise Batch on PR #1094 passed 1,007 tests (run 48070347892); this is prior CI baseline evidence only.

W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 unaccepted; TIA production integration remains after accepted W7.
