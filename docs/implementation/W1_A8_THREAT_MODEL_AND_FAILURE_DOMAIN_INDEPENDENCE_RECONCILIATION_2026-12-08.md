# W1 A8 — Threat Model and Failure-Domain Independence Reconciliation

**Date:** 2026-12-08  
**Status:** Bounded source-backed threat/failure-domain inventory; independence NOT PROVEN; A8 OPEN  
**Branch:** `docs/w1-d02-d05-current-main-reconciliation-20261207`  
**PR:** #1067 (Draft)  
**Review baseline:** PR head `e1ebe388abde050c8625f869104dd736718bd505`; application source baseline inherited from current main `cf765cd3479bf30eaafc577067758344761cb1f1`  
**Scope:** Secret audit/store, D01 exception and incident/notification path, Foundation AuditEvent, Group Tool witness, anchor/checkpoint and recovery-source interfaces, identity/authorization and local backup/restore/monitoring dependencies. Source inspection and documentation only.

> This document records what the inspected repository proves and what it does not prove. A separate class, Protocol, object, SQLite table, process abstraction or adapter interface is not evidence of separate physical, administrative, credential, key, backup, restore, monitoring or provider failure domains. Unknown means unknown, not independent and not necessarily shared.

## 1. Executive disposition

**A8 remains OPEN — common-mode failure-domain independence is NOT PROVEN.**

The source establishes distinct event models and several distinct local/reference paths, but it does not establish a production topology or an independently administered trust, storage, identity, key, backup, restore or monitoring plane across them.

Confirmed boundaries:

- `SecretAccessAuditEvent` is emitted through `SecretAuditPort`; the inspected implementation supplies `InMemorySecretAuditStore`. The module explicitly describes its adapters/policy as in-memory test/development references, not a production secret manager or durable audit store.
- Foundation `AuditEvent` is stored through `RegistryRepository`; the SQLite adapter stores it in `audit_events`. This is a local/reference persistence adapter, not a selected production database or independent audit authority.
- Group Tool `PreparedGroupToolAuditEvent`, its local SQLite audit/outbox path and `AuditAppendWitnessCoordinator` form a distinct evidence path. The concrete in-memory witness store is explicitly test-only and has no durability or anti-rollback guarantee. A test-only SQLite witness adapter is not production independent custody.
- The anchor Protocol requires an implementation outside the audit database, but the Protocol/coordinator do not identify or prove an actual deployed provider, administrator, credential plane, region or recovery boundary.
- `AuditRecoverySource` is a provider-neutral contract. The inspected recovery factory accepts Group Tool events; no Foundation or Secret recovery adapter is established. The reader requires caller-supplied trusted checkpoint and public key; it does not bootstrap their trust.
- D01's existing incident and internal-notification path reuses local SQLite/reference components. `HealthRegistry` and `MetricRegistry` are in-process. The inbox does not send external email/SMS/pager/webhook/chat, prove external delivery, or establish on-call response.

The review therefore records separate logical components but does **not** assert that any pair has independent failure domains.

## 2. Component and evidence inventory

| Plane | Source-backed implementation / contract | What is established | What remains unknown or unproven |
|---|---|---|---|
| Secret material | `src/group_foundation/secrets.py`: `SecretStorePort`, `SecretAuditPort`, `InMemorySecretStore`, `InMemorySecretAuditStore`, `SecretAccessService` | JIT access facade, explicit principal/scope policy port, metadata-only SecretAccess event shape; in-memory reference adapters | Production vault/provider, durable Secret audit sink, stable event/stream identity, independent custody, persistence, key management, backup/restore, administrator and credential separation |
| D01 exception / incident | `HealthIncidentBridge`, `SQLiteIncidentRegistry`, `IncidentApplicationService`, `SQLiteInternalNotificationInbox`, `InternalNotificationService` | Existing local Business incident and role/personal inbox capabilities; trusted exact-Business checks on incident reads/transitions and notification read/ack/resolve; caller-owned SQLite transaction composition in reviewed paths | A trusted generic incident-open path for Secret audit exceptions; independent exception sink; external delivery provider/receipt; paging, escalation, rota, response proof, durable production service, independent administrator/credential/backup plane |
| Foundation audit | `AuditEvent`, `RegistryRepository`, `SQLiteRegistryRepository` | Foundation event model and SQLite `audit_events` persistence; filtered read helper | Production database choice, independently administered audit custody, immutable pinned complete history, cross-source recovery adapter, independent backup/restore and monitoring |
| Group Tool local audit | `PreparedGroupToolAuditEvent`, `SQLiteGroupToolAuditSink` | Separate Group Tool event/outbox model and local chain semantics; source-specific stream/sequence/hash | Production persistence, production operator/admin boundary, separate account/credential/backup/restore proof |
| Group Tool witness | `AuditAppendWitnessStore`, `AuditAppendWitnessCoordinator`, `InMemoryAuditAppendWitnessStore`; test-only SQLite adapter referenced by conformance review | PREPARED/local append/COMMITTED protocol and test conformance for retries/lost responses; witness abstraction is separate from local audit interface | Selected production witness adapter, independent durable custody, provider/region/account, identity and admin separation, authenticated committed-history enumeration and cryptographic receipt verification in an accepted production path |
| Chain anchor | `AuditAnchorStore`, `AuditChainAnchorCoordinator` | Protocol explicitly says production implementation must be outside audit DB; coordinator checks local chain against a prior anchor and uses compare-and-set | Concrete provider, actual separate custody, candidate read-after-unknown semantics, independent administrators/credentials, trusted root and anti-rollback durability |
| Recovery | `AuditRecoverySource`, RecoveryRecord/Manifest/WriteReceipt/Checkpoint models, read-only recovery reader | Provider-neutral contracts and reference verification; Group Tool event shape is the current factory input; loader verifies against externally supplied checkpoint/key | Concrete independent durable source; Foundation/Secret coverage; trusted checkpoint/key distribution and custody; production read-back; independent retention, backup, restore and administrator controls |
| Identity / authorization | Foundation trusted-context verifier and scoped authorizers appear in anchor/incident services | Specific service paths revalidate trusted context and permission/scope | Whether identity provider, directory, signing keys, privileged roles, break-glass identities and administrators are independent across all planes |
| Backup / restore | Local SQLite backup/restore utilities and reference recovery assessments documented in W1 evidence review | Local utilities and append-blocked diagnostic restore model | Production backup service, account/region separation, immutable/offline copy, separate restore credentials, restore operators, tested cross-plane consistency and anti-rollback |
| Monitoring / notification | In-process HealthRegistry/MetricRegistry, health probes, internal inbox | Aggregate local health snapshots and local inbox state | External telemetry export, alert transport, independent monitoring credentials, delivery receipt, paging/escalation, on-call staffing and operator action proof |

## 3. Common-mode threat register

| Threat / failure mode | Impact across planes | Current evidence | A8 disposition |
|---|---|---|---|
| Shared process or host failure | Multiple logical stores/registries may disappear or become unavailable together | Some components are in-process or local SQLite references; production process/host topology is not specified | NOT PROVEN; do not infer isolation |
| Shared database/file/account failure | Audit, incident, inbox, witness or recovery data could share a rollback/deletion domain | Separate SQLite adapters/tables and shared-connection patterns exist in source; actual production placement is not specified | NOT PROVEN; table separation is not custody separation |
| Shared privileged administrator / break-glass identity | One administrator could alter source, witness, checkpoint, recovery and logs | No complete cross-plane privileged-role/account inventory or access review evidence inspected | NOT PROVEN |
| Shared identity provider / signing credentials | Identity outage or compromise could affect authorization and evidence administration across planes | Trusted-context interfaces and caller-supplied verification keys exist; provider and credential topology not established | NOT PROVEN |
| Shared key custody / trust bootstrap | Compromised or unavailable keys could undermine witness, anchor and recovery evidence together | Key IDs, signatures and externally supplied trust anchors are represented in reference models; production custody/rotation/revocation not established | NOT PROVEN |
| Shared backup / restore operator or snapshot | Rollback could erase both source evidence and the supposed independent witness/checkpoint | Adversarial tests retain in-memory witness state outside local SQLite backup; this is a test arrangement, not a real independent failure domain | NOT PROVEN |
| Shared monitoring / notification path | A common outage could suppress detection of failure in every evidence plane | Health/metrics are in-process; inbox is local; no external delivery proof | NOT PROVEN |
| Exception-channel dependency on failed audit path | Failure to record denial evidence could also prevent exception reporting | D01 design requires a distinct exception channel, but the actual independent path is not established; low-level persistence is not an authorized substitute | OPEN; preserve original denial and surface exception-channel UNKNOWN separately |
| Recovery-source/witness conflation | One source's absence could be misread as proof of completeness or loss in another | Recovery factory currently consumes Group Tool event shape; Foundation and Secret coverage are UNKNOWN / NOT_PROVABLE | Explicitly prohibit cross-source completeness inference |
| Privileged or accidental scope widening | A compromised operator or resolver could expose or reconcile unrelated Business/Company data | Exact-scope controls exist in some application paths; a universal source resolver and cross-plane administrative matrix are not established | Exact scope and separate authorization must be proved per source; no generic scope parsing |

## 4. Evidence-backed dependency observations

1. **Secret path:** `SecretAccessService._authorize` calls `SecretAuditPort.record` before raising `AccessDeniedError`. If that sink raises, the audit exception can replace the intended denial. This is the already recorded A4 defect; A8 does not propose a bypass, direct persistence write or parallel queue.
2. **D01 path:** `HealthIncidentBridge` projects non-healthy health snapshots into Business incidents. `IncidentApplicationService` exposes trusted-context, exact-Business-scoped read/list/transition paths; the inspected implementation does not establish a generic trusted incident-create operation for Secret audit exceptions. Low-level `SQLiteIncidentRegistry.open_or_get` and inbox creation primitives are not trusted application boundaries.
3. **Notification path:** local inbox acknowledgement/resolution is not proof of external delivery or on-call response. No external mail, SMS, pager, webhook or chat provider is established by the reviewed path.
4. **Foundation path:** Foundation audit events are persisted separately from Group Tool events. TIA reconciliation/model-usage relays append/confirm Foundation events and acknowledge their own source outboxes; they do not thereby obtain Group Tool witness receipts.
5. **Witness path:** `FoundationWitnessedGroupToolAuditSink` witnesses Group Tool `PreparedGroupToolAuditEvent` records through its local sink and witness coordinator. It is not a Foundation `audit_events` witness bridge.
6. **Anchor path:** the anchor Protocol describes an independent store boundary, but no concrete production store or independent administration evidence was identified. A Protocol name is not deployment evidence.
7. **Recovery path:** the recovery factory consumes Group Tool events only. Foundation and Secret recovery remain UNKNOWN / NOT_PROVABLE. The read-only loader depends on an externally trusted checkpoint and public key supplied by its caller.
8. **Checkpoint and trust:** a signed receipt is a source assertion under its signing assumptions; it does not by itself prove physical durability, independent administration or anti-rollback outside that source's control plane.

## 5. Independence claims: what may and may not be said

Permitted statements:
- The code defines distinct Secret, Foundation, Group Tool witness, anchor and recovery abstractions.
- Some reference implementations use in-memory or SQLite storage.
- The anchor contract requires a future production implementation outside the audit database.
- Current Group Tool recovery reference semantics do not cover Foundation or Secret events.
- Production topology and cross-plane failure-domain independence have not been established by the inspected sources.

Prohibited / unsupported statements:
- “The witness is independently hosted” or “the anchor is separately administered.”
- “The exception channel survives Foundation/Secret audit failure.”
- “Recovery is independent of the source database or its administrators.”
- “The monitoring plane is independent and will alert an operator.”
- “The three audit streams are all durably backed up.”
- “A separate table, Protocol, Python class, SQLite file in tests, or test double proves independent custody.”

## 6. Required evidence to close A8

Architecture/Security with D01 and the relevant system owners must produce a versioned, source-backed topology and control-plane inventory. It should identify, for each plane:

- Actual deployment boundary: process/service, host/cluster, cloud/provider, region and account/subscription/project; explicitly distinguish intended target from deployed reality.
- Data plane: database/object store, file/volume, transaction boundary, replication, durability contract and authoritative source of truth.
- Identity plane: identity provider, service principals, human privileged roles, break-glass access, authentication dependencies and authorization administration.
- Key plane: signing/encryption key owners, KMS/HSM or other custody (if any), rotation/revocation, trust bootstrap, offline recovery and key-access audit.
- Backup/restore plane: backup destination/account/region, immutability/offline controls, restore credentials/operators, retention policy owner, restore test evidence and rollback boundary.
- Monitoring/exception plane: telemetry collector, alert transport, notification receipt, escalation/on-call ownership, and the failure path when the source audit and exception channel fail together.
- Common-mode analysis: provider/region outage, shared administrator compromise, identity compromise, key compromise, account suspension, backup deletion, restore rollback, monitoring outage and network partition.
- Evidence for every claimed separation: configuration/deployment records, access-control inventory, provider contracts or verified service state, independent read-back, restore exercises and operational ownership. A design intention alone is insufficient.

The inventory must explicitly label each relationship as **SHARED**, **SEPARATE WITH EVIDENCE**, or **UNKNOWN / NOT PROVEN**, cite its evidence and identify the owner of unresolved decisions. Do not populate unknown values by inference.

## 7. Guardrails and authority

- Preserve the existing incident, outbox and internal-notification systems. No parallel exception queue, duplicate incident store, second effect journal or direct low-level persistence workaround.
- Preserve the caller-facing authorization result: a denial remains a denial even if evidence or exception recording fails. Record the exception-channel failure separately as UNKNOWN; never convert it to allow.
- Keep SecretAccessAuditEvent, Foundation AuditEvent, Group Tool witness evidence and recovery records as distinct source records unless an explicit reviewed mapping is approved.
- Do not add per-record approval or witness gates to routine authorized Group-wide commercial reads, research, comparison, verification, analysis or coordination. A8 is a control-plane resilience review, not a commercial data-access restriction.
- No runtime, schema, API, permission, provider, credential, key, retention, backup, restore, replay, notification, deployment or production changes are authorized by this document.
- Owner-reserved material topology, trust-root/key custody, provider, production and restore decisions remain reserved. This source inventory is not a production topology approval.
- DEC-GROUP-003 means external independent reviewer appointment is not an internal delivery prerequisite. Owner-led internal verification remains required; this document is not independent certification.

## 8. A8 close criteria

- [ ] Actual deployed and target topology are distinguished and documented for every listed plane.
- [ ] Shared/separate/unknown relationships are evidence-backed for provider, region, account, process, database, identity, administrator, key, backup, restore and monitoring.
- [ ] Common-mode scenarios and blast radius are reviewed with named operational ownership.
- [ ] D01 exception-channel failure behavior is demonstrated without changing denial semantics or creating a parallel queue.
- [ ] Recovery, witness and checkpoint independence is demonstrated by authenticated read-back and restore evidence, not Protocols or test doubles.
- [ ] Owner-reserved topology/trust/production decisions are obtained where triggered.
- [ ] Remaining UNKNOWN items are explicitly accepted as open risks or closed with evidence; no false independence claim is made.

**Conclusion:** A8 source inventory completed for this bounded review; failure-domain independence remains **NOT PROVEN**. A8 remains **OPEN**. W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; TIA production integration remains after accepted W7; the three mandatory production gates remain NOT PROVEN.
