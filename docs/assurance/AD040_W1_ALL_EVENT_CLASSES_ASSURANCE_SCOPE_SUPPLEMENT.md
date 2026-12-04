# AD-040 W1 Full Event-Class Assurance Scope Supplement

**Supplement ID:** AD040-HANDOFF-W1-ALL-CLASSES-001  
**Prepared:** 2026-12-04  
**Baseline main SHA:** `d78c66264322b489795e790f89d0f154b2900edb`  
**Status:** PREPARED FOR INDEPENDENT REVIEW — reviewer not assigned; no assurance conclusion recorded  
**Related handoff:** `AD040_W1_EC12_INDEPENDENT_ASSURANCE_HANDOFF.md`  
**Issue:** #521

> This supplement expands the assurance evidence index to the full W1 audit/evidence event-class classification. It is not an assurance report, reviewer appointment, cross-department acceptance, certification or production approval.

## 1. Independence gate remains mandatory

DEC-W1-001 requires AD-040 reviewer personnel and reporting separation from D05 policy authors, D02 technical implementers and D01 operators. The assistant prepared the D02 EC-12 technical contract/revision, D01/D04 bounded reviews, Architecture/Security internal review and D05 policy-class decisions EC-01 through EC-12. The assistant is therefore not an eligible independent AD-040 reviewer for this work.

A reviewer must disclose identity, competence, reporting line, conflicts, previous participation and authority. A separate Copilot session or a passing automated test does not itself establish formal AD-040 independence. If personnel/reporting separation cannot be demonstrated, the gate remains NOT_ASSIGNED / UNKNOWN.

## 2. Review mandate

Independently challenge whether the complete W1 audit/evidence model:
- correctly distinguishes source streams and event/proof families;
- maps every included action to actual producer call sites and exact outcomes;
- preserves actor, principal, employee, role, worker, task, resource and scope provenance;
- handles denied, failed, not-found, unavailable, append-rejected, lost-acknowledgement and UNKNOWN states without fabrication;
- proves event/outbox transaction boundaries, idempotency and retry safety;
- distinguishes source event, relay copy, witness intent/receipt, chain anchor, recovery record, manifest, checkpoint and restore assessment;
- avoids claiming completeness where enumeration, high-water, terminal proof, trusted receipt or independent durability is absent;
- minimizes sensitive commercial, employee, provider, tool, evidence and secret metadata;
- reconciles policy decisions with technical contracts, operational procedures, records lifecycle and Architecture/Security controls;
- does not imply production readiness from documentation or CI.

The reviewer must inspect current source and tests, not merely accept decision prose.

## 3. D05 policy-class decision index

All entries below are **conditional policy-boundary dispositions only**. They do not constitute D02 technical contract acceptance, D01 operational acceptance, D04 records approval, Architecture/Security closure, AD-040 assurance or production authorization.

| Class | Decision record | Bounded scope / key challenge |
|---|---|---|
| EC-01 Identity, Authentication & Session | `W1_D05_EC01_IDENTITY_AUDIT_DECISION.md` — D05-W1-EC01-001 | Authentication, session, external identity binding/state and workforce identity lifecycle; verify exact producers, denial boundaries and secret minimization |
| EC-02 Access, Permission & Authority Changes | `W1_D05_EC02_ACCESS_PERMISSION_DECISION.md` — D05-W1-EC02-001 | Permission/role-permission grant/revoke, authority rules and authorization outcomes; test transaction and non-transaction paths, Owner-only controls and exact target scope |
| EC-03 Approval, Decision & Reserved Authority | `W1_D05_EC03_APPROVAL_DECISION_DECISION.md` — D05-W1-EC03-001; `W1_D05_EC03_CATALOG_APPROVAL_EXTENSION.md` — D05-W1-EC03-002 | Approval request/record, DecisionRecord, usage-overrun approval artifact, catalog approval workflow and Company Factory Owner-decision preparation; preserve separate evidence objects and reviewer/CEO/director/Owner boundaries |
| EC-04 Policy, Governance & Control Configuration | `W1_D05_EC04_POLICY_CONTROL_DECISION.md` — D05-W1-EC04-001 | PolicyRecord, permission catalogue and SoD policy version lifecycle; catalog approval cases were later assigned to EC-03 |
| EC-05 Evidence, Records & Audit-History Access | `W1_D05_EC05_EVIDENCE_RECORDS_AUDIT_HISTORY_DECISION.md` — D05-W1-EC05-001 | Evidence register/integrity and metadata/history access; challenge exact-scope authorization, content/metadata split commit, orphan compensation and incomplete history |
| EC-06 Registry Record Creation & Owner-Authorized Structural Writes | `W1_D05_EC06_REGISTRY_RECORD_CREATION_DECISION.md` — D05-W1-EC06-001 | Bounded registry create and Owner writes; distinguish SYSTEM actor from Owner event; principal_identity remains EC-01 and assignment is deferred |
| EC-07 Workflow, Task & Operational Output | `W1_D05_EC07_WORKFLOW_TASK_OUTPUT_DECISION.md` — D05-W1-EC07-001 | Task-package binding, task output submission/replay/review and Company Factory operational actions; concrete TaskOutputAuditSink is not established |
| EC-08 TIA Commercial Process & Tool Activity | `W1_D05_EC08_TIA_COMMERCIAL_PROCESS_TOOL_ACTIVITY_DECISION.md` — D05-W1-EC08-001 | TIA intake/discovery/evidence/RFQ/offer/analysis/risk/report and TIA tool invocation; challenge employee-ID vs role-ID actor mapping and RFQ approval vs actual dispatch |
| EC-09 Provider, Model & Usage Accounting | `W1_D05_EC09_PROVIDER_MODEL_USAGE_ACCOUNTING_DECISION.md` — D05-W1-EC09-001 | Provider reconciliation, provider usage and model usage outboxes; challenge actor resolver, append-before-ack and concrete ReconciliationAuditSink |
| EC-10 Group Tool Execution & Witness Proof | `W1_D05_EC10_GROUP_TOOL_EXECUTION_WITNESS_DECISION.md` — D05-W1-EC10-001 | PreparedGroupToolAuditEvent, per-event witness lifecycle, hash chain, chain anchor and witness history; no production witness/anchor adapter, authenticated complete history or receipt verification established |
| EC-11 Recovery, Reconciliation & Evidence-Completeness Proof | `W1_D05_EC11_RECOVERY_RECONCILIATION_COMPLETENESS_DECISION.md` — D05-W1-EC11-001 | Group Tool RecoveryRecord/manifest/receipt/checkpoint and append-blocked restore proof; Foundation and Secret recovery coverage remain UNKNOWN / NOT_PROVABLE |
| EC-12 Secret Access & Credential Material Lifecycle Audit | `W1_D05_EC12_SECRET_AUDIT_DECISION.md` — D05-W1-EC12-001 | Secret staging/write/activate/read/list/retire, denial boundaries, UNKNOWN and secret-material minimization; see original AD040 EC-12 handoff and A1–A10 challenge matrix |

### 3.1 Merge traceability for the current D05 decision series

- PR #884 — EC-01; merge commit `755a610be05992900cab85765df0794b0de960eb`.
- PR #885 — EC-02; merge commit `2ea10c2407d3035767e8891a3b1c97ad083f7bab`.
- PR #886 — EC-03; merge commit `7a909177fc02cb85b2e6aeae7cc408569fb3d10a`.
- PR #887 — EC-04; merge commit `1cce8ad020a816e88d59254d621c08759768b50b`.
- PR #888 — EC-05; merge commit `dbaea2da3891ad6322d907259dd2d9b28e58720b`.
- PR #889 — EC-06; merge commit `0c2effdff6379963bcf6a76c462a719c1ff3f829`.
- PR #890 — EC-03 supplemental decision and EC-07; merge commit `9b435e392484f18d47fa6ffc295fee1e1e47b507`.
- PR #891 — EC-08; merge commit `2c35f9c44a34354b56dbb18a57329f7a796b38b8`.
- PR #892 — EC-09; merge commit `50f0d4d60aab72a9b9dada87b1b1a3ff13b2fb1d`.
- PR #893 — EC-10; merge commit `99f54ec78833f67d6085cc6f37ca2cdfc99f042d`.
- PR #894 — EC-11; merge commit `f6faf43ac2c9a7474901edc961c141f1c5c409a3`.

The reviewer must independently confirm current main content and exact-head CI records. These documentation/regression checks do not constitute assurance or production fault testing.

## 4. Cross-stream architecture boundaries

The reviewer must preserve at least these distinct evidence families:

1. **Foundation AuditEvent** — Foundation registry/governance/access/evidence events and TIA application/relay events appended through Foundation repository interfaces.
2. **Group Tool PreparedGroupToolAuditEvent** — separate local SQLite hash-chain/outbox and append-witness lifecycle.
3. **SecretAccessAuditEvent** — separate SecretAccessService/SecretAuditPort stream; no automatic Foundation or Group Tool bridge.
4. **TIA ToolBroker `tia.tool.invoke`** — a Foundation AuditEvent producer with role-ID actor mapping; distinct from Group Tool witnessed events.
5. **Source outboxes and Foundation relay copies** — provider reconciliation, provider usage and model usage remain separate source evidence, not one merged event stream.
6. **Witness intent/receipt and chain anchor** — separate ordering/commit/checkpoint evidence, not full recovery metadata.
7. **RecoveryRecord/Manifest/WriteReceipt/Checkpoint** — separate Group Tool recovery evidence. Current reference factory does not map Foundation or Secret events.

Any bridge, common envelope, cross-stream reconciliation or completeness claim requires explicit source mapping, stable identity, sequence/high-water and terminal proof, plus a separately approved design. Correlation does not mean merging or double-counting.

## 5. High-priority independent challenge points

### 5.1 Cross-class authorization and actor identity
- EC-05 evidence registration does not itself establish exact Group/Company/Business permission authorization in the inspected path; uploader-or-Owner checks are not automatically a full scope model.
- EC-06 `registry.create.*` uses actor SYSTEM; Owner wrappers add separate Owner-attributed events. Verify non-Owner/internal producer provenance and no event conflation.
- EC-07 TaskOutputAuditSink is a Protocol; tests use a test sink. Concrete configured durable sink not established.
- EC-08 TIA application events use employee ID while ToolBroker audit events use role ID. Verify trusted principal/role/employee binding.
- EC-09 ReconciliationAuditSink is a Protocol for pre/decision/inspect calls; concrete configured implementation and production role/worker resolver are not established.
- EC-10 witness and anchor adapters are protocols; in-memory/test stores are not production independent.
- EC-11 AuditRecoverySource is a Protocol with deterministic test fake; no concrete independent durable recovery adapter identified.

### 5.2 Completeness, receipts and recovery
- Current AuditAppendWitnessStore lacks authenticated full committed-history enumeration and cryptographic receipt verification; witness history proof model is not connected to coordinator/provider.
- AuditRecoverySource reference supports Group Tool only; Foundation and Secret recovery remain UNKNOWN / NOT_PROVABLE.
- Signed DURABLE recovery receipt is a source assertion; it does not by itself prove physical durability or independent administration.
- Restore assessment always keeps append blocked, even VERIFIED_MATCH; separate governed restore decision required.
- Incomplete enumeration, missing pages, conflicting receipts, source outage, lost acknowledgements and ambiguous post-effect operations must remain UNKNOWN / NOT_PROVABLE or QUARANTINED as specified.

### 5.3 EC-12 A1–A10
The original handoff's A1–A10 challenge matrix remains mandatory. Do not mark any A1–A10 item closed from internal Architecture/Security prose or CI alone. Require exact source and fault-injection evidence.

## 6. Cross-department acceptance status

At this supplement baseline:
- D05 policy-class dispositions EC-01 through EC-12 are recorded with conditions. This closes only the policy-boundary classification work.
- D02 EC-12 contract revision 1.1 remains a review-reconciliation draft, not an accepted cross-department technical contract. D02 producer mapping, schema/adapter, actor binding, fault tests, outbox/witness/recovery integration and complete source coverage remain open.
- D01 bounded EC-12 operational review accepts only F-01/F-02 handling with conditions; it does not constitute operational acceptance for EC-01–EC-11.
- D04 bounded EC-12 records review does not approve retention values, legal hold, deletion or historical-read permissions; other class-specific records reviews remain outstanding.
- Architecture/Security EC-12 review is internal and REVIEWED-WITH-BLOCKERS; A1–A10 remain open. It is not AD-040.
- AD-040 remains NOT_ASSIGNED / NOT_STARTED; no assurance conclusion exists.

## 7. Production gates and reserved authority

The following mandatory production gates remain unmet:
1. Independent and durable recovery-record store.
2. Separation of administration privileges from the local DB admin boundary.
3. Approved retention, backup and restore policy with operational evidence.

No production provider, credentials, key custody, permission widening, retention duration, legal hold/deletion, restore authorization, deployment, cutover or launch is approved. Owner/CEO reserved authority remains reserved.

## 8. Required AD-040 report

The reviewer should issue one integrated report with:
1. independence declaration and conflict assessment;
2. exact main SHA, decision versions, PR/CI references and files/tests inspected;
3. scope and limitations;
4. EC-01–EC-12 policy/source mapping matrix;
5. EC-12 A1–A10 challenge matrix;
6. cross-stream and source completeness assessment;
7. findings with severity, exact file/line/test evidence, impact and closure criteria;
8. tests actually executed, exact commands and results;
9. D01/D02/D04/Architecture-Security reconciliation status;
10. three production gate assessment;
11. residual risks and Owner-reserved decisions;
12. conclusion limited to evidence actually examined.

Use UNKNOWN / NOT_PROVABLE where evidence is missing. Do not infer success from silence, merged documentation or green CI.

## 9. Current disposition

**AD-040: NOT_ASSIGNED / NOT_STARTED.** This supplement is an evidence index and challenge request only. It does not appoint a reviewer or constitute assurance. W1/#521 and Phase 6 remain open.


## 10. Additional bounded cross-department reviews recorded

The following current-main review records were added after the initial supplement baseline:
- `docs/implementation/D01_W1_EC05_EC11_OPERATIONAL_REVIEW.md` — D01-W1-EC05-EC11-001, ACCEPT-WITH-CONDITIONS for operational handling objectives only.
- `docs/implementation/D04_W1_EC05_EC11_RECORDS_REVIEW.md` — D04-W1-EC05-EC11-001, ACCEPT-WITH-CONDITIONS for records/provenance objectives only.
- `docs/architecture/ARCHSEC_W1_EC05_EC11_TECHNICAL_REVIEW.md` — ARCHSEC-W1-EC05-EC11-001, REVIEWED-WITH-BLOCKERS, internal technical review only.

These reviews cover EC-05–EC-11 only. EC-01–EC-04 D01/D04/Architecture-Security reviews remain open. None of these reviews is AD-040 or technical/operational production acceptance.


## 11. Additional bounded reviews for EC-01–EC-04

The following review records extend the internal cross-department coverage to EC-01–EC-04:
- `docs/implementation/D01_W1_EC01_EC04_OPERATIONAL_REVIEW.md` — D01-W1-EC01-EC04-001, ACCEPT-WITH-CONDITIONS for operational handling objectives only.
- `docs/implementation/D04_W1_EC01_EC04_RECORDS_REVIEW.md` — D04-W1-EC01-EC04-001, ACCEPT-WITH-CONDITIONS for records/provenance objectives only.
- `docs/architecture/ARCHSEC_W1_EC01_EC04_TECHNICAL_REVIEW.md` — ARCHSEC-W1-EC01-EC04-001, REVIEWED-WITH-BLOCKERS, internal technical review only.

Together with the EC-05–EC-11 reviews and the separate EC-12 reviews, internal bounded D01/D04/Architecture-Security review records now exist across EC-01–EC-12. They remain conditional and do not constitute AD-040, accepted D02 contract, operational acceptance or production readiness.
