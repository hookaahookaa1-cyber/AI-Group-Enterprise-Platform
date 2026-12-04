# ARCHSEC-W1-EC05-EC11-001 — Bounded Architecture & Security Technical Review

**Date:** 2026-12-04  
**Reviewing function:** Architecture & Security  
**Authority:** DEC-AUTH-001 bounded technical-review authority and DEC-W1-001 responsibility allocation  
**Status:** REVIEWED-WITH-BLOCKERS — internal technical design review only

## 1. Scope and limitation

This review challenges the source and technical boundaries for D05 EC-05 through EC-11. It is an internal Architecture/Security review, not AD-040 independent assurance, not cross-department technical acceptance and not production security approval. EC-12 remains covered by ARCHSEC-W1-EC12-001. EC-01 through EC-04 Architecture/Security review remains open.

## 2. Cross-class architecture observations

- Foundation AuditEvent, Group Tool PreparedGroupToolAuditEvent, SecretAccessAuditEvent, TIA ToolBroker events, provider/model source outboxes, witness/anchor proof and recovery records remain distinct evidence families.
- No automatic Foundation-to-Group Tool witness bridge or Foundation/Secret recovery mapping is evidenced.
- Correlation identifiers are useful but do not make separate records one event, establish complete source coverage or prove exactly-once execution.
- SQLite transactions establish only the atomicity of operations sharing the same connection and transaction; they do not prove external provider effects or independent durability.
- Test fakes and in-memory adapters prove reference behavior only, not independent failure-domain, administrative, retention or restore controls.

## 3. Findings and blockers

### ARCHSEC-W1-EC05-001 — Evidence registration exact-scope authorization
**Severity:** HIGH  
The inspected `register_evidence_as` path establishes a trusted employee identity and target-resource existence, but the evidence registration service path does not itself establish permission authorization against the exact Group/Company/Business scope. Uploader-or-Owner checks on metadata/integrity access do not by themselves prove a complete governed scope model.

**Required closure:** D02 must define and prove the intended exact-scope authorization contract, with cross-scope negative tests for register, metadata read and integrity verification; include stale assignment and denial-append failure. No new permission is granted by this review.

### ARCHSEC-W1-EC05-002 — Content/metadata split commit and history completeness
**Severity:** HIGH  
Evidence content is written before metadata/audit transaction. Compensation is attempted on metadata failure; failed compensation can leave a scoped orphan. Existing audit-history filtering/sorting does not prove snapshot, high-water, expected count or terminal completeness.

**Required closure:** fault tests for write/metadata/audit failure, lost ack, compensation failure, concurrent orphan enumeration and read-after-access append failure; a complete snapshot-pinned history contract with explicit UNKNOWN state.

### ARCHSEC-W1-EC06-001 — Actor provenance and scope binding
**Severity:** MEDIUM  
The source emits registry.create with actor SYSTEM and a separate Owner-attributed registry.owner_write event. This is a valid source distinction but does not prove the initiator for direct/internal paths or all resource-family scopes. Assignment is deferred and may affect effective access.

**Required closure:** enumerate all call sites, prove scope/parent binding and preserve SYSTEM vs Owner. Extend atomic rollback and lost-ack tests across every included resource type; separately classify Assignment before including it.

### ARCHSEC-W1-EC07-001 — Task output sink not established
**Severity:** HIGH  
`TaskOutputAuditSink` is an injected Protocol; tests use a test sink. No concrete configured durable sink/stream is established in the bounded source review.

**Required closure:** identify the actual adapter and runtime composition, its transaction and acknowledgement semantics, durability boundary, actor/scope mapping and failure/restart tests. Until then output audit completeness is NOT_PROVABLE for production.

### ARCHSEC-W1-EC07-002 — Workflow vs execution boundary
**Severity:** MEDIUM  
Task binding proposal/review and Company Factory preparation/provisioning events are not task execution, workforce assignment, permission grant or launch. Cross-class correlation with EC-03/EC-06 must not collapse these records.

**Required closure:** exact source mapping and negative tests proving approval/provisioning preparation cannot trigger unapproved task execution or workforce access.

### ARCHSEC-W1-EC08-001 — TIA actor identity mismatch
**Severity:** HIGH  
TIA application events record authenticated employee ID, while TIA ToolBroker Foundation audit sink is populated from role ID. A role ID is not automatically a human principal or employee.

**Required closure:** prove trusted role/principal/employee/task/scope binding from Foundation context; reject payload-supplied actor fields; preserve source identity in audit metadata and tests.

### ARCHSEC-W1-EC08-002 — Read audit and external side-effect ambiguity
**Severity:** HIGH  
Some TIA read paths append audit after data access without a single encompassing transaction. Discovery/website adapters may perform external effects not covered by local transaction. RFQ `tia.rfq.dispatch` is an approval action, not an external dispatch producer.

**Required closure:** read-success/audit-failure tests; adapter effect and append-failure matrix; same-identity status resolution; explicit no-dispatch claim unless a real outbound producer/receipt is implemented and reviewed.

### ARCHSEC-W1-EC09-001 — Reconciliation audit sink and actor resolver
**Severity:** HIGH  
`ReconciliationAuditSink` is a Protocol; tests use a fake for pre/decision/inspect calls. Production actor resolver/configuration for role/worker mapping is not established.

**Required closure:** identify concrete configured sink/resolver; prove actor mapping, transaction/outbox boundary, append-or-confirm, source acknowledgement, failure isolation and process restart behavior.

### ARCHSEC-W1-EC09-002 — Outbox/relay correctness and common-mode risk
**Severity:** HIGH  
Provider reconciliation, provider usage and model usage have distinct source outboxes and Foundation relays. Append-before-ack retries and deterministic event identity are sound design requirements, but SQLite reference adapters do not establish independent failure domains or provider-side status guarantees.

**Required closure:** test state/outbox atomicity, lost append ack, source ack failure, conflicting event ID, incomplete Foundation read and committed provider effect with missing terminal evidence. Document common-mode host/DB/admin/backup risks.

### ARCHSEC-W1-EC10-001 — No production witness or anchor adapter
**Severity:** CRITICAL for production acceptance  
`AuditAppendWitnessStore` and `AuditAnchorStore` are protocols. In-memory witness/anchor stores and test SQLite adapters are not production implementations. The production witness contract explicitly requires independent storage and administration.

**Required closure:** independently administered witness and anchor adapters, separate credentials/admin/recovery domains, durable prepare/finalize semantics, authenticated receipts/trust roots, anti-rollback and conformance/restore evidence. No provider or trust root is selected.

### ARCHSEC-W1-EC10-002 — Complete history and receipt authenticity
**Severity:** HIGH  
The current witness port has point reads and unresolved-intent listing, not authenticated enumeration of all committed history or cryptographic receipt verification. `audit_witness_history.py` is reference validation and is not connected to the coordinator/provider.

**Required closure:** versioned provider-neutral complete-history and authenticated-receipt contract, integration with runtime coordinator and adversarial tests for deletion/truncation/reordering, stale backups and invalid/revoked keys.

### ARCHSEC-W1-EC11-001 — No independent recovery source
**Severity:** CRITICAL for production acceptance  
`AuditRecoverySource` is a Protocol; the test suite uses a deterministic fake. No concrete independently administered durable source was identified.

**Required closure:** concrete provider-neutral adapter, independent failure/admin/backup domain, authenticated read/write and manifest-pinned enumeration, durable receipts, retention/restore controls and operational drills. No provider selected.

### ARCHSEC-W1-EC11-002 — Recovery coverage incomplete across streams
**Severity:** HIGH  
The current recovery factory accepts Group Tool PreparedGroupToolAuditEvent only. Foundation AuditEvent and SecretAccessAuditEvent coverage remain UNKNOWN / NOT_PROVABLE.

**Required closure:** separate source mapping and complete enumeration contract for each stream; no inferred bridge, no absence-as-loss claim and no cross-stream completeness assertion.

### ARCHSEC-W1-EC11-003 — Restore assessment does not authorize append
**Severity:** HIGH  
The reference restore assessment correctly keeps append blocked even for VERIFIED_MATCH. No restore executor, authority or production integration is approved.

**Required closure:** preserve append block; define separate Owner-authorized recovery decision/evidence and isolated restore procedure before any future runtime gate can be considered.

## 4. Required cross-class security evidence

1. Complete call-site enumeration for each D05 action and alternate/pre-service denial path.
2. Authenticated actor/principal/employee/role/worker mapping and exact scope negative tests.
3. Fault injection at every local transaction, source outbox, provider effect, Foundation append, witness prepare/finalize, recovery write/receipt and source acknowledgement boundary.
4. Same-identity idempotency and conflict handling; no blind retries.
5. Field-level allowlist and redaction across audit, outbox, witness envelope, recovery record, logs/traces/errors and test fixtures.
6. Threat model for local DB, witness, anchor, recovery source, provider, credentials, keys, backup, administrators, monitoring and restore authorities.
7. Proof that production composition cannot select in-memory/test adapters or legacy unwitnessed paths.
8. Separate evidence for retention, backup, restore and admin privilege separation after policy approval.

## 5. Cross-department conditions

- D02: source mapping, contract, sink/adapter, transaction and fault-test closure.
- D01: UNKNOWN/quarantine/no-blind-retry operational workflow and incident handling.
- D04: provenance, minimization, historical access and records lifecycle advice.
- AD-040: independently appointed reviewer must challenge these findings and source evidence; this review is not AD-040.
- Owner/CEO: provider, credentials/key custody, permission, retention, restore, deployment and production decisions remain reserved.

## 6. Conclusion

Architecture/Security reviewed EC-05 through EC-11 with blockers. The most material production blockers are missing concrete TaskOutputAuditSink and ReconciliationAuditSink/resolver, TIA actor mismatch, exact-scope evidence authorization, and absent production witness/anchor/recovery adapters with complete authenticated history. This review does not accept a technical contract, authorize runtime implementation, or establish production readiness. EC-01–EC-04 review remains open; EC-12 is covered by ARCHSEC-W1-EC12-001.
