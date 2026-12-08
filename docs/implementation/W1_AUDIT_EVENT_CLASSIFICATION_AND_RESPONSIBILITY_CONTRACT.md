# W1 Audit Event Classification & Responsibility Contract

**Document type:** Controlled provider-neutral governance/technical boundary contract  
**Status:** Responsibility allocation approved; D05 policy-class boundaries EC-01–EC-12 recorded with conditions; exact producer/action schedule and D02/D01 technical/operational contracts remain DRAFT / NOT ACCEPTED  
**Date:** 2026-12-04  
**Scope:** Shared AI Group audit event classification, Foundation-to-witness design boundary, cross-store reconciliation ownership and operational handoffs  
**Related work:** Issue #521; W1 GAP-06 through GAP-10; DEC-W1-001; `W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md`; `W1_D05_FOUNDATION_PRODUCER_ACTION_COVERAGE_RECONCILIATION_2026-12-08.md`; `W1_D05_FOUNDATION_PRODUCER_ACTION_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`; `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`; `W1_EC02_AUTHORIZER_COMPOSITION_BINDING_AUDIT_DRAFT_2026-12-08.md`; `W1_GAP06_GAP07_D02_SOURCE_SPECIFIC_CONTRACT_PROPOSAL_2026-12-07.md`; `W1_GAP06_GAP07_ARCHSEC_INTERNAL_REVIEW_DISPOSITION_2026-12-07.md`; `W1_AUDIT_RELAY_WITNESS_CONFORMANCE_GAP_MATRIX.md`; `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md`; `PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md`; `INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md`

> This document records the approved functional responsibility allocation and current D05 class-level policy dispositions. It does not approve the exhaustive producer/action schedule, runtime APIs/schemas, Foundation-to-witness bridge, reconciler, permissions, replay/restore authority, retention values, production services, key custody, deployment or phase acceptance.

## 1. Owner decision and scope

DEC-W1-001 approves the following allocation:

- **D05 Legal & Governance:** policy steward for the event-class catalogue, control objectives and legal/compliance constraints.
- **D02 Technology & AI Systems:** technical custodian for versioned event contracts/envelopes, schemas, source adapters, verifier integration and read-only reconciliation.
- **D01 Operations & Organizational Management:** operational workflow owner for acknowledgement, exception/quarantine/replay coordination, incident handling and runbooks.
- **D04 Learning, Development & Knowledge Management:** consulted on records lifecycle and knowledge/records practices.
- **AD-040:** independent assurance, with reviewer personnel and reporting separated from policy authors, implementers and operators.
- **AD-073:** reuse shared Group services; do not duplicate audit/witness platforms per department or operating business.

For retention-related work, D05 defines legal/compliance constraints, D04 advises on records lifecycle, and D02 implements only the technical controls required by separately approved policy.

This decision allocates responsibility. It does not transfer reserved authority from the Owner/CEO or create new departments, employees, services, systems of record or permissions.

## 2. Responsibility and separation-of-duties matrix

| Work product / activity | Accountable function | Responsible / consulted functions | Required separation |
|---|---|---|---|
| Event-class catalogue and control objectives | D05 | D05 authors; D02 and D01 consulted; D04 consulted for records implications | D05 policy work is not independently assured by its own authors |
| Versioned event envelope/schema and correlation contract | D02 | D05 supplies policy requirements; D01 supplies operational requirements; D04 consulted where records semantics are affected | D02 cannot approve its own policy, permissions or production deployment |
| Foundation/source adapters and witness verifier integration design | D02 | D05 policy; D01 operational handoffs; AD-040 assurance | Existing Foundation and Group Tool paths remain distinct until a reviewed bridge contract exists |
| Acknowledgement, exception, quarantine, replay and incident workflow | D01 | D02 technical implementation; D05 policy; AD-040 assurance | Replay/restore authority is not implied by workflow ownership |
| Records lifecycle advice | D04 | D05 legal/compliance constraints; D02 technical controls | No retention duration, deletion or legal-hold rule is inferred |
| Independent control assurance | AD-040 | Independent reviewer(s); D05/D02/D01 provide evidence | Reviewer personnel/reporting must be independent of policy authors, implementers and operators |
| Shared service delivery | AD-073 | Existing Group shared-service capabilities | No per-business duplicate witness/audit platform |

Owner/CEO retains reserved approval authority for material policy/risk decisions and all applicable production, trust, retention, restore and launch decisions.

## 3. Event-class policy boundaries — D05 decisions recorded; exact producer/action schedule remains open

D05 decision records D05-W1-EC01-001 through D05-W1-EC12-001, plus supplemental D05-W1-EC03-002, record class-level policy boundaries with conditions. This is not an exhaustive Foundation producer/action schedule and does not imply that every event in a class is mapped or witness-eligible. The authoritative matrix is `W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md`; the bounded source reconciliation is `W1_D05_FOUNDATION_PRODUCER_ACTION_COVERAGE_RECONCILIATION_2026-12-08.md`. The bounded 77-callsite draft schedule remains NOT APPROVED and is not exhaustive; the v0.1 producer/action schedule proposal also remains NOT APPROVED.

D05 shall complete the exact source-backed producer/action schedule under the recorded EC-01–EC-12 policy-class boundaries, using actual source call sites, governing source specifications and applicable control objectives. Any new class or change to an approved class boundary requires a separate D05 decision. The schedule must distinguish:

1. **Policy class** — the governed reason an event is audit-relevant and its control treatment.
2. **Producer event name** — the source-specific event/action identifier emitted by code or workflow.
3. **Technical schema version** — the immutable envelope representation and its compatibility rules.
4. **Evidence/assurance requirement** — whether the event requires Foundation persistence, witness proof, reconciliation, retention treatment or another control, with the rationale and scope.

The catalogue must identify the accountable policy owner, approval/change path, applicable scope, minimum evidence objective, sensitivity/payload restrictions and downstream control expectations for each proposed class.

Do not assume that every Foundation event must be witnessed. Do not equate an implementation event name with an approved policy class. Do not invent the catalogue values in the technical layer. D05 must derive and propose the classes; Architecture/Security review and reserved Owner approval apply as required.

## 4. Technical contract — D02 deliverable (draft requirements)

D02 shall prepare a versioned, provider-neutral technical proposal that:

- maps the existing Foundation `AuditEvent` model and Group Tool `PreparedGroupToolAuditEvent` / witness path without asserting that they are already bridged;
- specifies immutable event identity, exact Group/Company/Business scope, source and correlation identity, producer event name, approved policy-class reference, schema version, event time semantics and integrity/proof references where required;
- defines stable identity across retries, duplicate handling, conflict handling and unknown append outcomes;
- specifies explicit source-to-Foundation and Foundation-to-witness correlation without changing existing event serialization silently;
- identifies the exact boundary between source acknowledgement, Foundation append/confirmation and witness acknowledgement;
- specifies version evolution and preservation of original verifiable evidence;
- remains provider-neutral and does not select a database, witness, KMS/HSM, key custody, retention service or deployment target.

These are design requirements for D02's proposal, not a statement that all fields or interfaces are approved. The current Foundation listing limitations remain: no stable snapshot/cursor/high-water/completeness contract has been established. Absence from incomplete enumeration must not be called a confirmed gap.

## 5. Operational contract — D01 deliverable (draft requirements)

D01 shall propose explicit operational states and handoffs for:

- source event created / pending relay;
- Foundation append outcome confirmed, rejected or unknown;
- witness intent/receipt pending, committed, rejected or unknown where the event class requires witnessing;
- source acknowledgement only after the exact required terminal evidence is confirmed;
- quarantine for immutable identity/content conflicts, scope mismatch, proof failure or contradictory evidence;
- retry/replay request, authorization, execution and outcome recording;
- incident opening, escalation, mitigation and closure;
- operator handoff, evidence capture and runbook steps.

The proposal must preserve fail-closed behavior. UNKNOWN/NOT_PROVABLE is not equivalent to healthy, missing, failed or safely retryable. D01 owns the workflow, not the grant of new permissions. Replay/restore authorization, dual control and any final Owner decision must be specified separately.

## 6. Records lifecycle and retention

- D04 is consulted for records lifecycle, knowledge management and evidence usability.
- D05 identifies applicable legal, compliance, governance and risk constraints.
- D02 translates approved retention/immutability/access/deletion requirements into technical controls.
- No retention period, deletion schedule, legal-hold rule, data residency, storage provider or production records service is selected by this contract.
- A cryptographically valid receipt or manifest does not by itself prove physical durability, retention completeness or independent administration.

## 7. Read-only reconciliation boundary — GAP-07

The first reconciliation capability, if later approved, must be observational only. It may compare source outbox, Foundation audit and witness evidence only within an approved scope and only where source enumeration has an authenticated completeness boundary.

It must not acknowledge, mutate, repair, synthesize, delete, advance a checkpoint, replay or release append. It must report at least the evidence state as one of:

- **CONFIRMED_GAP:** only where complete, snapshot-pinned enumeration and trusted high-water evidence prove the absence.
- **UNKNOWN / NOT_PROVABLE:** incomplete pagination, missing snapshot/high-water, retention/query gaps, unavailable source, stale or inconsistent watermark, permission denial, ambiguous identity or contradictory evidence.
- **CONFLICT / QUARANTINE:** immutable identity/content or scope conflict that cannot be safely reconciled automatically.
- **CONSISTENT:** only where the complete applicable evidence set has been verified.

These labels are proposed contract semantics and require Architecture/Security review before implementation. The current Foundation filtered listing API is not sufficient to prove complete enumeration.

## 8. Independent assurance — AD-040

AD-040 independently assesses whether:

- policy classes and control objectives have traceable source/approval;
- the technical envelope faithfully implements the approved policy without owning it;
- operational acknowledgements/replay are fail-closed and auditable;
- reconciliation distinguishes proven gaps from incomplete evidence;
- recovery/checkpoint evidence is independent where required;
- test evidence and operational evidence support the claimed acceptance level;
- separation of duties is effective in practice.

The policy authors, technical implementers and operational operators must not represent their own work as independent assurance. Under DEC-GROUP-003, an external independent assessor is not an internal delivery prerequisite for this private project; owner-led internal Architecture/Security review may support continued internal drafting. This does not claim independent certification, appoint a named external reviewer or certify any current control.

## 9. Dependency-ordered deliverables

1. **D05:** exact source-backed producer/action schedule and control-objective mapping; class-level policy boundaries are already recorded with conditions.
2. **D02:** event-producer inventory and versioned envelope/correlation contract mapped to the actual Foundation and Group Tool models.
3. **D01:** acknowledgement/quarantine/replay/incident state model and runbook outline.
4. **D04 + D05 + D02:** records lifecycle, legal/compliance and technical retention-control review.
5. **Architecture/Security:** owner-led internal review of GAP-06/GAP-07 design guardrails is recorded as ACCEPT-WITH-CONDITIONS for continued drafting; concrete source-specific contracts still require review.
6. **AD-040:** independent assurance scope and evidence criteria remain distinct; external assessor appointment is not an internal delivery prerequisite under DEC-GROUP-003. No independent certification is claimed.
7. **Owner:** reserved approvals where policy/risk/production/trust/retention/restore decisions require Owner authority.
8. Only then may a separately scoped implementation proposal be prepared, tested and reviewed.

## 10. Acceptance and non-authorization

The responsibility allocation is approved. The following remain open and are not authorized by DEC-W1-001:

- exhaustive producer/action schedule, source-to-class mapping and event-level evidence obligations;
- versioned runtime API/schema or source adapter changes;
- Foundation-to-witness bridge or read-only reconciler implementation;
- permission grants, replay/restore execution or append release;
- retention periods, deletion/legal-hold policy or production records storage;
- production witness/recovery/checkpoint provider, KMS/HSM, key custody or credentials;
- scheduler, alert delivery, external notifications or deployment;
- W1/#521, Phase 6/#455 or Group W7 acceptance;
- TIA production integration or launch.

GAP-06/GAP-07 remain open pending approved contracts and complete evidence. GAP-08/GAP-09 remain open for runtime integration, independent durability and operational acceptance despite substantial reference conformance. GAP-10 remains operationally gated. The Group-first W0-W7 sequence remains unchanged.

## 11. Current GAP-06 / GAP-07 internal design disposition — 2026-12-08

The Owner-confirmed interim DEC-AUTH-001 delegation permits the assistant to act as a departmental decision surrogate within D01–D09 mandates. Under that authority, the bounded D05, D02, D01, D04 and Architecture/Security guardrails recorded in `W1_DELEGATED_DECISIONS_GAP06_GAP07_SOURCE_PORTS_2026-12-07.md` and the internal review disposition `W1_GAP06_GAP07_ARCHSEC_INTERNAL_REVIEW_DISPOSITION_2026-12-07.md` are adopted as the working baseline for continued contract drafting.

Architecture/Security disposition: ACCEPT WITH CONDITIONS for continued drafting only. The approved guardrails keep Foundation AuditEvent, Group Tool witness events, TIA source outboxes and SecretAccessAuditEvent distinct; require source-specific D05 producer/action eligibility; preserve exact source identity and scope; require immutable snapshot-bound complete enumeration for GAP-07; preserve UNKNOWN/PARTIAL and fail-closed conflict handling; and prohibit inference of witness coverage or completeness from a different source.

Conditions still open: (1) exhaustive D05 producer/action/control-objective schedule; (2) D05/D04 approval of the immutable fingerprint preimage and `reason` treatment; (3) authoritative exact-scope resolver for Foundation `scope_key`; (4) source-specific stream namespace/partition/epoch and trust-boundary design; (5) adversarial snapshot/cursor/completeness contract and tests; (6) trust bootstrap, key lifecycle and common-mode failure-domain analysis; (7) D01 operational UNKNOWN/quarantine/incident procedures; and (8) D04 provenance/minimization review.

No runtime API, schema, migration, stream ID, bridge, reconciler, permission, provider, trust root, key custody, retention, export, replay/restore, deployment or production activation is approved. GAP-06/GAP-07 and W1/#521 remain OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED.
## 12. Bounded D05 source-census status — 2026-12-08

A bounded source-search schedule now captures 77 direct Foundation `AuditEvent(...)` constructor occurrences across 21 source files. This improves traceability but does not satisfy the required exhaustive producer/action schedule: helper callers and dynamic action/resource values remain open, and the scan is not an AST/static-analysis proof. The schedule's candidate EC labels are not row-level D05 approval or witness eligibility. D05 must complete the exact schedule under the recorded class boundaries; D02 must prove actor/resource/scope/transaction/acknowledgement semantics for every approved row.
## 13. EC-02 shared authorization caller status — 2026-12-08

A bounded `require_scope` caller schedule now records 43 actual call expressions across 37 source files. Only four are direct Foundation access delegations; one GroupToolBroker call is builder-bound to `FoundationGroupToolAuthorizer`; 38 injected authorizer Protocol calls still lack proven concrete Foundation binding. The separate `AccessController.require` caller inventory and exact permission-ID/value expansion remain open.

PR #1073 preserves the intended denial result for the identified Foundation paths when denial-audit append/diagnostic handling fails. The payload-free diagnostic is not an independent operational exception channel or alert-delivery guarantee; the EC-02 operational signal requirement remains open. No class-wide producer coverage or runtime acceptance is inferred.
## 14. AccessController.require caller status — 2026-12-08

The bounded EC-02 source schedule records 10 `AccessController.require` call expressions across two files: four direct FoundationApplication-owned calls and six calls in `AuthorizedPlatformCommandService` through an injected access controller whose concrete Foundation binding is not proven. The service defines four exact permission constants; FoundationApplication also accepts dynamic permission values. These are caller references, not additional constructors; the shared producer is already included in the 77-row constructor schedule. Exact permission maps and composition bindings remain open.
## 15. EC-02 production composition status — 2026-12-08

The bounded source audit found no non-test production construction/caller for the service bundles and builders reviewed. The Group Tool Foundation authorizer/builder exist, but the builder invocation found is test-only; AuthorizedPlatformCommandService and OperationsToolServices are also test-instantiated only. Therefore 38 injected `require_scope` authorizer calls and six injected `AccessController.require` calls remain unbound source candidates, not proven production Foundation producers. Four direct FoundationApplication calls are direct code paths, but the external application lifecycle is not established. No external runtime binding is inferred.
## 16. EC-02 permission action source — 2026-12-08

On a proven Foundation-bound path, the event action is the exact permission ID passed by the caller and validated against an active Foundation `PermissionDefinition` in `permission_catalog`. Service-local permission-map keys are not event actions; the permission catalogue lifecycle is EC-04. Runtime catalogue contents were not inspected, and this Foundation behavior must not be assumed for unbound injected authorizers.