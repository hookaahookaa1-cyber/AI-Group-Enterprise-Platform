# D04-W1-EC05-EC11-001 — Bounded Records & Knowledge Review

**Date:** 2026-12-04  
**Department:** D04 Learning, Development & Knowledge Management  
**Authority:** DEC-AUTH-001 delegated D04 decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** ACCEPT-WITH-CONDITIONS — records/provenance objectives only

## 1. Scope

This review covers records, provenance, knowledge integrity and historical-evidence objectives for D05 EC-05 through EC-11. It does not approve retention periods, sensitivity tiers, legal hold, deletion, archival provider, historical-read permissions, export permissions, storage topology, runtime schema or production activation. EC-12 remains governed by D04-W1-EC12-001. EC-01 through EC-04 records review remains open.

## 2. Common records principles

1. Preserve source provenance and stable source event identity. Do not merge distinct event streams or treat a relay copy as a second logical event.
2. Preserve exact actor/resource/scope references and correlation where justified; do not infer missing actor identity or scope.
3. Minimize metadata. Audit/recovery evidence must not duplicate raw evidence bytes, document text, tool/provider payloads, secret material, credentials or unnecessary personal/commercial data.
4. Preserve immutable history through linked corrections/superseding records; no silent replacement or deletion is inferred.
5. Distinguish source record, audit event, relay copy, witness intent/receipt, anchor, recovery record, manifest, checkpoint and restore assessment.
6. Incomplete mapping, enumeration, receipt provenance or terminal proof remains UNKNOWN / NOT_PROVABLE.
7. Historical retrieval must be governed and attributable. This review does not grant read permission.

## 3. Class-specific records observations and conditions

### EC-05 — Evidence, Records & Audit-History Access
- Keep evidence content in its governed content store; audit metadata should retain evidence ID/reference, resource identity/scope, uploader, size/digest and status only as justified.
- Preserve content-store object metadata separately from Foundation EvidenceRecord and Foundation AuditEvent.
- Record the distinction between metadata access, integrity-verification access and the resulting integrity status.
- Orphaned content and failed compensation require preserved diagnostic evidence; no automatic deletion rule is approved.
- Audit-history queries that lack snapshot/high-water/count/terminal proof cannot be represented as complete history.

### EC-06 — Registry Record Creation & Owner-Authorized Structural Writes
- Preserve SYSTEM actor on registry.create and enrolled Owner actor on registry.owner_write as distinct provenance.
- Group, Company, Business and LegalEntity are separate platform records. A LegalEntity record does not prove legal incorporation or legal status.
- Employee, Role, Assignment, PrincipalIdentity and ReportingRelationship are distinct records; preserve the current D05 boundary (PrincipalIdentity EC-01; Assignment deferred).
- Do not infer beneficial ownership, ownership transfer or legal formation from registry record creation.

### EC-07 — Workflow, Task & Operational Output
- Preserve task binding proposal, independent review, task output submission, replay and accepted/rejected review as separate lifecycle evidence.
- Keep output payload bytes and attached evidence content outside audit metadata; use bounded digest/reference and exact task/output identity.
- TaskOutputAuditSink remains an unresolved concrete-source/records-provenance dependency; do not claim durable output history until the sink and its source stream are identified.
- Company Factory provision, workforce-fit assessment and draft workforce-preparation records are separate operational records; none proves employee/agent assignment, permission grant or launch.

### EC-08 — TIA Commercial Process & Tool Activity
- Treat trade requests, counterparties, evidence references, RFQs, offers, analysis, risk review and reports as commercial records with proportionate access and minimization.
- Preserve TIA application events separately from TIA ToolBroker invocation records and Group Tool witnessed events.
- ToolBroker role ID and application employee ID are distinct actor representations until a trusted mapping is evidenced.
- RFQ submit-for-approval and Foundation approval action do not establish external dispatch or delivery.
- Avoid storing raw website/provider/tool content or full offer/RFQ text in audit events.

### EC-09 — Provider, Model & Usage Accounting
- Keep provider reconciliation, provider usage and model usage source outboxes distinct, with stable event identity and explicit relay acknowledgement.
- Provider receipt references, actual units/cost/currency and service metadata are sensitive commercial/financial metadata; retain only justified fields and exact reservation/attempt linkage.
- Model usage count and provider usage/cost are different records; do not infer provider billing or payment from model usage.
- Provider usage-overrun approval artifact remains EC-03; settlement outcome is EC-09.
- ReconciliationAuditSink protocol-only calls and unconfigured actor resolvers do not establish a complete records stream.

### EC-10 — Group Tool Execution & Witness Proof
- Keep PreparedGroupToolAuditEvent, local hash-chain row, witness intent, committed receipt, chain anchor and history manifest/page as distinct evidence objects.
- Witness canonical envelope minimization must not remove required local actor/resource provenance from the local audit record.
- Current witness port lacks authenticated complete committed-history enumeration and cryptographic receipt verification; history-proof module is not integrated. Do not claim complete independently verifiable witness history.
- In-memory witness/anchor stores and test SQLite adapters are not durable records repositories for production.

### EC-11 — Recovery, Reconciliation & Evidence-Completeness Proof
- RecoveryRecord must preserve the complete permitted payload-free Group Tool event envelope and witness provenance; digest/receipt alone is not the event record.
- Signed RecoveryManifest, RecoveryWriteReceipt and RecoveryCheckpoint are distinct proof artifacts. A signed DURABLE assertion does not independently prove physical storage durability or administrative separation.
- Current recovery mapping is Group Tool only. Foundation AuditEvent and SecretAccessAuditEvent recovery coverage remains UNKNOWN / NOT_PROVABLE.
- Restore assessment is diagnostic; VERIFIED_MATCH still keeps append blocked until separate authorized recovery decision.
- No retention, legal hold, deletion, export or recovery-source administrator policy is approved here.

## 4. Records lifecycle and governance gaps

The following remain open and require separate D04/D05/Legal/Owner decisions where applicable:
- sensitivity classification and named record ownership;
- retention periods and retention enforcement;
- legal hold and preservation trigger;
- deletion, correction and archival rules;
- historical-read and export permissions;
- independent recovery-source administration and restore evidence;
- records access history and access review cadence.

No values, permissions or legal conclusions are inferred by this review.

## 5. Non-authorization

This review does not authorize retention duration, legal hold, deletion, export, historical-read permissions, storage/provider selection, recovery-source deployment, witness/anchor provider, credentials/key custody, schema/API changes, replay, restore execution, deployment or production activation.

## 6. Conclusion

D04 accepts the records/provenance and minimization objectives for EC-05–EC-11 with conditions only. Complete source mapping, access authorization, sink/provider durability, historical enumeration, retention/legal lifecycle and independent recovery remain open. This is not records-lifecycle approval, technical acceptance, production readiness or AD-040 assurance.
