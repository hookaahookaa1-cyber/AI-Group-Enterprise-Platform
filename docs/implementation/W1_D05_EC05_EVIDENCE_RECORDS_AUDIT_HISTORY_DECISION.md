# D05-W1-EC05-001 — Evidence, Records & Audit-History Access

**Decision date:** 2026-12-04  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — policy-class boundary only

## 1. Decision

Approve W1-EC-05 **Evidence, Records & Audit-History Access** as a standalone policy event class, distinct from EC-03 approval/decision evidence, EC-04 policy/control configuration, EC-10 Group Tool witness proof, EC-11 recovery/completeness operations, and EC-12 Secret Access & Credential Material Lifecycle Audit.

The bounded included Foundation action families are:

- Evidence registration: `evidence.register`.
- Evidence integrity-check result: `evidence.integrity_check`.
- Evidence metadata access attempts through the trusted application facade: `evidence.metadata_read`, including allowed and denied/not-found outcomes.
- Evidence integrity-verification access attempts through the trusted application facade: `evidence.integrity_verify`, including allowed and denied/not-found outcomes and the separate verification result.
- Audit-history access attempts: `audit_history.read`, including allowed and denied outcomes.

These are policy event families, not a claim that every internal storage operation, read, export, or download is currently exposed or audited.

## 2. Boundary and source distinctions

- Approval request/ApprovalRecord and DecisionRecord remain EC-03. Evidence attached to an approval remains evidence content/metadata in EC-05, while the approval decision and its reference remain EC-03. Preserve distinct identities and provenance; correlate without merging or double-counting.
- PolicyRecord, permission catalogue and SoD policy lifecycle remain EC-04.
- Group Tool PreparedGroupToolAuditEvent, witness intents/receipts and recovery proofs remain their separate source streams; EC-05 does not imply Foundation events are witnessed.
- SecretAccessAuditEvent remains EC-12, not EC-05.
- Evidence registration/integrity events are Foundation AuditEvent records in the inspected service path. Metadata-read and integrity-verify access events are appended by the Foundation application facade. The resulting byte-integrity outcome is separately appended by EvidenceRegistryService as `evidence.integrity_check`.
- The current inspected application facade exposes metadata retrieval and integrity verification, not a general-purpose evidence-content download/export API. Do not invent or classify an unobserved download producer.
- Internal adapter/service methods such as raw content-store get/list, read-only check_integrity, orphan discovery and audit-history query helpers are not automatically user access events. D02 must enumerate actual externally reachable call sites before classifying additional actions.
- `audit_history.read` is a request/access event, not proof that the returned history is complete, independently durable or fully enumerated. Partial/unavailable history remains UNKNOWN / NOT_PROVABLE.

## 3. Control objective

Preserve attributable evidence-registration and integrity activity, plus access attempts to evidence metadata, integrity verification and audit history. Retain stable evidence/resource identity, actor, exact resource scope where established, action, outcome, occurrence time and correlation where available. Preserve the distinction between access authorization outcome and integrity-verification outcome. Minimize metadata and never duplicate evidence content bytes or unnecessary commercial, employee or confidential payloads into audit records.

## 4. Source-grounded conditions and blockers

1. **D02 producer and outcome mapping:** enumerate every reachable producer/call site for the five bounded action families, including missing-record, unauthenticated, unauthorized, storage failure, audit append rejection/lost acknowledgement and post-write ambiguity. Distinguish the facade's access event from the service's integrity result. Dynamic/alternate paths not inspected remain OPEN.
2. **Authorization and exact-scope blocker:** current `register_evidence_as` derives a trusted employee identity and calls `EvidenceRegistryService.register`, whose inspected checks establish employee registration and target-resource existence but do not themselves establish a permission check against the target's exact Group/Company/Business scope. Current `get_evidence_as` and `verify_evidence_integrity_as` permit the uploader or enrolled Owner; this is not by itself proof of a governed exact-scope authorization model. D02 and Architecture/Security must determine the intended authorization contract, prove actor/resource/scope binding, and supply negative cross-scope tests before any runtime/production acceptance. This decision grants no access.
3. **Audit append failure and operation semantics:** registration writes content to the content store before metadata/audit transaction and compensates on metadata/audit failure; failed compensation can leave a scoped orphan requiring read-only discovery and operator review. Validate failure before/after metadata write, audit rejection, lost acknowledgement, compensation failure and process interruption. Preserve UNKNOWN where content or metadata/audit effect cannot be established; no blind retry or automatic orphan deletion.
4. **Integrity verification:** distinguish missing/unsafe content, digest/size mismatch, successful verification, and failure to persist verification metadata/audit. A caller-facing error must not falsely imply that no state change occurred when commit status is ambiguous.
5. **Audit-history completeness:** current history queries filter and chronologically sort available Foundation events. This does not establish snapshot pinning, high-water mark, expected count, gap/duplicate detection, terminal completeness, or independent anchor durability. Any incomplete enumeration must remain UNKNOWN / NOT_PROVABLE.
6. **Records provenance and minimization:** preserve source stream and stable IDs; audit metadata must not include evidence bytes, document text, full commercial terms, personal data beyond justified actor/resource references, or raw exception payloads. D04 must review provenance and records lifecycle constraints.
7. **Cross-department review:** D02 technical contract and fault tests; D01 operational handling for UNKNOWN/orphan/quarantine and no-blind-retry; D04 records/provenance/historical access advice; Architecture/Security authorization and trust-boundary review; AD-040 independent assurance by independently appointed reviewer.

## 5. Evidence inspected and limitations

Bounded current-main review on 2026-12-04:
- `src/group_foundation/evidence.py`: content-first registration, metadata/audit transaction, compensation on BaseException, read-only orphan discovery, digest/size check and verification status/audit.
- `src/group_foundation/application.py`: `register_evidence_as`, `get_evidence_as`, `verify_evidence_integrity_as`, `_audit_evidence_access`, and Owner-gated `audit_history.read`.
- `src/group_foundation/repository.py`: evidence identity/content metadata immutability and Foundation AuditEvent append/list contract.
- `src/group_foundation/filesystem_evidence_store.py`: scoped POSIX descriptor-relative storage adapter; its declared capabilities are durable=true, encryption_at_rest=false and retention_enforced=false. Its own module states that it is not a production object-storage decision.
- `tests/test_evidence_registry.py`, `tests/test_filesystem_evidence_store.py`, `tests/test_audit_history.py`: scope isolation, compensation/orphan discovery, metadata immutability, restart persistence, digest mismatch/missing-content handling, symlink/path protections and filtered audit-history queries.

This is a bounded source review, not a complete repository census, legal opinion, technical acceptance or independent assurance. Passing reference tests does not establish production authorization, exact-scope user authorization, complete history enumeration, independent durability, retention compliance or production readiness.

## 6. Not approved

No individual evidence access, download/export permission, new role/permission, historical-read permission, schema/API/event envelope, witness requirement or bridge, provider/topology, storage/trust anchor, credential/key custody, retention period, legal hold, deletion rule, replay/restore, deployment, production activation or phase acceptance is approved. EC-06 through EC-11 remain pending D05 disposition. W1/#521 and Phase 6 remain open.


## 8. Later D05 disposition status reconciliation — 2026-12-05

Any statement in this decision's original dated text that later event classes were still pending D05 disposition describes the status at the time this record was written. It is superseded by the later per-class D05 decision records and the reconciled summary in W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md. This note does not change this decision's own scope, conditions or non-authorization boundaries, and does not approve technical implementation or production operation.


## 5. Supplemental exact action — D05-W1-EC05-002 (2026-12-13)

Approve the bounded read-only action `research.source.coverage.read` on `research_source_coverage_collection` as EC-05 FOUNDATION_ONLY. It uses the existing `research.read` permission and a verified TrustedRequestContext employee actor. The service validates exact Group/Company/Business Scope, approved source/version and approved assertion/evidence links. The AuditEvent resource ID is a 64-character query fingerprint over the sorted source ID/version set, scope, approved filter and page size; the event stores only the canonical most-specific `business:{business_id}` scope key. Outcomes are `complete`, `incomplete`, `denied`, `not_found`, `unknown`. No witness is required for this read-only metadata action. Free-text purpose, claim text, evidence IDs, raw source IDs/versions, URLs and payloads are excluded from the AuditEvent. No assertion create/review/approve action, taxonomy authority, freshness SLA, export/download, external transfer, permission change or production implementation is approved. Canonical supplemental decision: `D05_W1_EC05_TIA_RESEARCH_COVERAGE_READ_ACTION_DECISION_2026-12-13.md`.
