# W1 Architecture & Security — Cross-Department Envelope and Operational Reconciliation

**Review ID:** ARCHSEC-W1-CROSS-CLASS-ENVELOPE-001  
**Date:** 2026-12-05  
**Status:** REVIEWED-WITH-BLOCKERS — bounded internal technical challenge only  
**Reviewing function:** Architecture & Security  
**Responsibility basis:** DEC-W1-001 and DEC-AUTH-001  
**Inputs:** D02 W1 versioned envelope/source-correlation draft and EC-12 source-coverage correction; D01 acknowledgement/quarantine/incident state model; D04 cross-class records lifecycle reconciliation; existing ARCHSEC-W1-EC01-EC04-001, ARCHSEC-W1-EC05-EC11-001 and ARCHSEC-W1-EC12-001  
**Source baseline:** current main at a8971436d5ef015d097b6c9a447f69b861b9a833

> **Independence limitation:** the project assistant prepared the D02, D01 and D04 reconciliation drafts being challenged here. This is a bounded internal self-challenge to expose technical gaps; it is not independent assurance, AD-040, external security certification, formal cross-department acceptance or Owner risk acceptance. AD-040 remains NOT ASSIGNED / NOT STARTED.

## 1. Executive disposition

The D02 source-preserving direction, D01 independent operational dimensions and D04 provenance/minimization constraints are mutually consistent at the design-principle level. They correctly avoid merging Foundation AuditEvent, Group Tool PreparedGroupToolAuditEvent, SecretAccessAuditEvent, witness receipts, recovery proof, incidents and notifications into one synthetic record.

**Disposition: REVIEWED-WITH-BLOCKERS.** The drafts are not yet an accepted cross-department contract. They identify the right separations and failure states but do not close source coverage, exact actor/scope binding, typed durable acknowledgement, complete enumeration, incident creation, independent failure domains or operational evidence. No runtime/schema/API implementation is authorized by this review.

## 2. Reconciled source and responsibility boundary

| Concern | Current owner | Review finding |
|---|---|---|
| Policy-class scope and control objectives | D05 | D05 dispositions EC-01–EC-12 are recorded with bounded conditions; no policy class alone approves technical implementation |
| Source envelope, identities, adapters and read-only reconciliation | D02 | D02 draft preserves source separation, but source identities/operation IDs and scope bindings are not implemented consistently |
| Acknowledgement, UNKNOWN, quarantine and incident workflow | D01 | D01 draft separates operational postures and source acknowledgements; trusted incident/notification creation and external delivery remain unproven |
| Records provenance, minimization and lifecycle advice | D04 | D04 confirms provenance/minimization objectives; sensitivity taxonomy, named data ownership, retention, legal hold, deletion and historical-read permissions remain OPEN |
| Technical challenge and failure-domain review | Architecture/Security | Internal review has blockers; this document does not self-certify closure |
| Independent control assurance | AD-040 | NOT ASSIGNED / NOT STARTED; must be independent of D05 authors, D02 implementers and D01 operators |
| Reserved risk, trust, retention, restore and production decisions | Owner/CEO | Remain reserved |

## 3. Cross-class blockers

### ARCHSEC-CROSS-001 — source identity and operation correlation are not consistently available
**Severity:** HIGH

Foundation AuditEvent has a source event ID and correlation ID but no policy-class ID, schema version, stream sequence or complete-history cursor in the inspected model. Group Tool events have event/stream/sequence/hash fields. SecretAccessAuditEvent has no event ID, operation ID, correlation ID, stream, sequence or schema version. A logical operation may cross several sources, but stable operation identity is not established consistently.

**Required closure:**
- D02 must define source-owned immutable identity and stable operation identity before append, including same-identity retry/conflict semantics.
- Do not synthesize identities during historical reads or backfill unknown history.
- Preserve separate source event IDs and use typed links; correlation is not a substitute for source identity or causation.
- Add same-ID/same-content, same-ID/conflicting-content and multi-source operation tests.

### ARCHSEC-CROSS-002 — trusted actor and exact scope binding remain incomplete
**Severity:** HIGH

Foundation and SecretAccess use source-native scope_key strings; Group Tool carries structured Group/Company/Business IDs. TIA application events use employee identity while ToolBroker paths can use role identity. A role ID is not automatically a human principal or employee. The D02 envelope draft correctly says not to trust caller-supplied scope, but it does not yet prove a canonical resolver or the actor/role/employee/worker binding.

**Required closure:**
- D02 must specify the trusted source context for each producer and the exact Group → Company → Business resolution contract.
- Preserve SYSTEM, unknown actor, workload principal, role, employee and Owner as distinct attribution states.
- Add cross-scope, stale-assignment, wrong-role/employee and payload-supplied-actor negative tests.
- Do not infer missing Company/Business IDs or parse scope_key into authorization.

### ARCHSEC-CROSS-003 — pre-Service and denial audit coverage has known gaps
**Severity:** CRITICAL for audit completeness

The EC-12 correction now accurately records that TIA secret_gateway.py raises TIASecretAccessDenied for local rejection branches but does not itself append TIA application-audit events. TIA-local denial coverage is therefore UNKNOWN / NOT_PROVABLE until every branch is mapped to an authoritative source.

The inspected Foundation scoped-access denial path can append its denial event before raising; if append fails, the append exception may replace the intended denial. SecretAccessService has the analogous denial-append failure. The existing tests characterize these gaps; they do not fix them.

**Required closure:**
- D02 must map every TIA local rejection branch to an existing authoritative source or preserve an explicit uncovered-source gap.
- Fault-test Foundation and SecretAccess denial append failures; preserve the original denial independently of evidence append.
- A separate operational exception channel must not turn denial into allow or replace the denial classification.
- Never fabricate SecretAccessAuditEvent for a request that did not reach SecretAccessService.

### ARCHSEC-CROSS-004 — operation mutation and audit terminal append are not one proven durable protocol
**Severity:** CRITICAL for production use of secret mutations

SecretAccess write/activate/retire paths may mutate the store before terminal audit append. SecretAuditPort has no typed append receipt in the current model, and the included sink is in-memory. A failure after a possible effect must remain UNKNOWN; no blind retry is safe without provider idempotency/status guarantees.

**Required closure:**
- D02 must define durable intent acknowledgement before mutation, stable event_id/operation_id, terminal append receipt and same-identity status resolution.
- Define COMMITTED / REJECTED / UNKNOWN independently for source append, Foundation relay, witness, recovery and incident/notification persistence.
- Prove provider effect idempotency/status for each mutating operation; do not infer no-effect from exception/timeout.
- Add crash/lost-ack/append-then-raise tests. No runtime implementation until the versioned contract is reviewed and accepted.

### ARCHSEC-CROSS-005 — complete source enumeration and history proof remain unproven
**Severity:** CRITICAL for W1 GAP-07

Foundation list_audit_events is filtered listing, not snapshot-pinned complete enumeration with high-water, bounded cursor, expected count and terminal proof. Group Tool list_prepared is not complete committed-history enumeration. History-Proof reference models are not integrated into the witness coordinator/provider. Recovery reference records cover Group Tool PreparedGroupToolAuditEvent only; Foundation and SecretAccess recovery coverage remain UNKNOWN / NOT_PROVABLE.

**Required closure:**
- D02 must define source-specific snapshot/high-water/count/cursor/terminal completeness contracts.
- Architecture/Security must review read-only reconciliation semantics: CONFIRMED_GAP only from complete trusted enumerations; incomplete evidence remains UNKNOWN / NOT_PROVABLE.
- Keep Foundation, Group Tool and Secret recovery mappings separate; no inferred bridge.
- No reconciliation mutation, acknowledgement, replay, checkpoint advance or append release.

### ARCHSEC-CROSS-006 — trusted incident/notification creation and external delivery are not established
**Severity:** HIGH

Current incident registry and internal inbox low-level creation paths do not themselves establish trusted actor/exact-scope authorization; trusted application services provide read/transition or read/acknowledge/resolve, not generic trusted creation. The SLA breach handler is event-contract-specific and cannot be repurposed for SecretAccess exceptions. Local inbox persistence is not external delivery, paging or staffed on-call evidence.

**Required closure:**
- D01/D02 must design a trusted source-neutral creation boundary, exact Business scope, stable incident/notification identity, deduplication, transaction/partial-failure and COMMITTED/REJECTED/UNKNOWN outcomes.
- Keep local notification creation distinct from external delivery attempt/receipt.
- Define role-queue ownership and no-assignee behavior without inventing staffing or response-time commitments.
- Architecture/Security must establish the real failure-domain separation; no parallel exception queue or direct low-level write workaround.

### ARCHSEC-CROSS-007 — records lifecycle remains intentionally unresolved
**Severity:** HIGH for production records use

D04's cross-class reconciliation preserves provenance and minimization but leaves sensitivity labels, named Data Owner/Steward/Custodian, retention, legal hold, deletion, historical-read/export permissions and data residency unresolved.

**Required closure:**
- D05/Legal supplies policy/legal constraints; D04 advises records lifecycle; D02 maps approved rules to technical controls.
- No duration, label, deletion schedule, access permission or provider is inferred.
- Owner approval remains required for reserved retention/restore/material risk matters.

### ARCHSEC-CROSS-008 — production trust and failure-domain evidence remains absent
**Severity:** CRITICAL for production acceptance

Reference SQLite/in-memory stores, signed source assertions and test adapters do not prove independent physical durability, separate administration, trust-root/key custody, anti-rollback storage, backup/restore or production alert delivery.

**Required closure:**
- Document provider/account/region, administrator, identity, key, backup, restore and monitoring common-mode risks without selecting a provider.
- Preserve the three mandatory production gates: independent durable recovery-record store; separation of administrative privileges from local DB administrator boundary; Owner-approved retention/backup/restore policy with operational evidence.
- Require actual adapter conformance, restore/rollback drills, monitoring/alert delivery and explicit Owner acceptance.

## 4. Review of current D02 / D01 / D04 drafts

| Draft | Technical assessment | Disposition |
|---|---|---|
| D02 versioned envelope/source correlation | Correctly preserves source families and separate acknowledgements; still conceptual, incomplete source coverage, no implemented IDs/schema/complete enumeration | REVIEWED-WITH-BLOCKERS |
| D02 EC-12 source correction | Correctly marks TIA-local denial coverage UNKNOWN and records Foundation/Secret denial append gaps and incident-creation limitations | REVIEWED-WITH-BLOCKERS; source mapping/fault tests remain |
| D01 acknowledgement/quarantine/incident state model | Correctly separates operational dimensions and prohibits blind retry; no trusted incident/notification create path or external delivery evidence | REVIEWED-WITH-BLOCKERS |
| D04 cross-class records lifecycle reconciliation | Correctly preserves provenance/minimization and leaves policy values open | ACCEPT-WITH-CONDITIONS within D04 remit; not full lifecycle approval |

## 5. Required sequence before runtime work

1. D02 complete producer/call-site and denial-path mapping for all twelve classes, including alternate/pre-Service branches and concrete sink/resolver configuration.
2. D02 revise the technical envelope contract with stable source/operation identity, exact actor/scope binding, typed per-boundary acknowledgements and complete-enumeration ports.
3. D01 finalize the trusted incident/notification creation contract and operational ownership/escalation state model; no permission or provider selected.
4. D04/D05 complete records classification, ownership and legal/lifecycle constraints; leave reserved numeric values to Owner approval.
5. Architecture/Security review the revised contract, trust boundaries, common-mode failure domains and exact tests. Any author conflict must be disclosed; this internal review does not satisfy AD-040.
6. AD-040 independent reviewer appointment and independent assurance work remain a separate mandatory gate.
7. Only after cross-department contract disposition and required independent assurance may a separately scoped runtime implementation proposal be prepared.

## 6. Explicit non-authorization and status

This review does not:
- accept the D02 contract or D01 operational model;
- authorize runtime/API/schema/migration/permission changes;
- authorize incident/notification creation APIs or external alert providers;
- select providers, databases, witness/recovery services, KMS/HSM or key custody;
- set retention, legal hold, deletion, sensitivity or historical-read policy;
- authorize replay, restore, append unblocking, deployment, production cutover or launch;
- satisfy AD-040 or close W1/#521, Phase 6/#455 or Group W7.

**Conclusion:** Architecture/Security review remains REVIEWED-WITH-BLOCKERS. W1/#521 remains OPEN; W2 remains BLOCKED pending W1 acceptance; Phase 6 remains IN PROGRESS; W7 remains NOT ACCEPTED; TIA production integration remains deferred behind W7.



## 9. Owner-decision supersession and throughput clarification — 2026-12-07

This bounded Architecture/Security review remains REVIEWED-WITH-BLOCKERS. Its earlier references to AD-040 reviewer appointment/independent assurance as a mandatory internal delivery gate are superseded by Owner-approved DEC-GROUP-003 in the current Decision Register. Internal development, W0–W7 progress, technical acceptance and operational learning must not depend on an external company, third-party assessor, independent human reviewer or separate assurance agent. The assistant performs documented source review, adversarial analysis, test design/execution, integration checks and evidence preparation; the Owner retains final approval and reserved authority. No independent-assurance certification is claimed. External independent assessment is deferred until the Owner separately decides to explore commercialization.

This does not waive internal verification, evidence, testing, security, failure-domain separation, exact-scope authorization, durable recovery, Owner approvals or production gates. AD-040 remains a documented scope/reference, not an internal W1 prerequisite. Conflicting statements in §§1, 6, 7 and 8 must be read subject to DEC-GROUP-003.

The review also confirms that audit-witness eligibility and historical proof completeness are not access-control rules. DEC-GROUP-004 and DEC-TIA-DATA-001 require permitted Group commercial knowledge to be reusable by authorized Agents without routine per-record approval. Security controls must target actual protected data, secret material, source mutation and external commitments; they must not obstruct ordinary internal research, reads, comparison, analysis or coordination. Historical audit-log read/export is a separate capability and may retain justified controls.

No runtime/schema/API/provider/permission/retention/deployment/production change is approved by this clarification.