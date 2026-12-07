# W1 Cross-Department Review Crosswalk — GAP-06, GAP-07 and D05 Source Ports

**Date:** 2026-12-07  
**Review baseline:** `main` = `cf765cd3479bf30eaafc577067758344761cb1f1`  
**Parent work:** Issue #521; Draft PR #1067  
**Status:** BOUNDED INTERNAL SOURCE REVIEW — NOT A DEPARTMENTAL SIGN-OFF OR TECHNICAL ACCEPTANCE

## 1. Purpose and authority

This note consolidates the already-recorded D05 policy dispositions, D01 operating guidance, D04 records review and Architecture/Security technical findings against the current-main 11-port source inventory in `W1_D02_D05_CURRENT_MAIN_AUDIT_RECONCILIATION_2026-12-07.md`.

It records what the existing evidence supports and what remains undecided. It does not represent a new response from a department, create a new policy decision, or authorize implementation.

**Authority correction:** DEC-GROUP-003 (Owner decision, 2026-12-06) establishes that external independent assurance, a third-party reviewer or a separate assurance agent is not a prerequisite for this private Owner-operated project. Owner-led internal verification remains required, and no independent certification may be claimed. Earlier W1 drafts that list an AD-040 independent external reviewer as a delivery prerequisite must be read subject to DEC-GROUP-003. This does not waive technical controls, separation of failure domains, adversarial review, test evidence or reserved Owner approval.

## 2. Cross-department evidence disposition

| Function | Existing source reviewed | What it supports | What remains open |
|---|---|---|---|
| D05 — Legal & Governance | `W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md`; D05-W1-EC01-001 through D05-W1-EC12-001; supplemental EC-03-002; DEC-GROUP-003 and D05-W1-SOURCE-PORT-001 | All twelve existing EC-01–EC-12 class boundaries have recorded D05 dispositions with stated conditions. EC-07 is a bounded action list, not a wildcard. The source-port hold keeps newly discovered ports candidate/unclassified until exact producer/action/actor/scope/outcome/acknowledgement mapping is decided. | Exact mapping/disposition for WorkloadExchangeAuditSink; candidate task creation, task transition, handoff, Operations read and evaluation ports; and four workforce/talent profile/matching ports. No class expansion is inferred. |
| D01 — Operations & Organizational Management | `W1_FOUNDATION_AUDIT_IDENTITY_RECOVERY_OPERATIONS_RUNBOOK.md` | Draft provider-neutral procedures require UNKNOWN for ambiguous outcomes, affected-boundary quarantine, preservation of stable event/intent identity, fresh authorization, incident timeline and no blind retry/new intent. | It is explicitly a draft, not a production runbook or restore-drill evidence. Exact operator ownership, queue/alert delivery, escalation, retry limits and source-specific status-resolution workflow remain to be accepted. |
| D04 — Learning, Development & Knowledge Management | `D04_W1_EC05_EC11_RECORDS_REVIEW.md` (D04-W1-EC05-EC11-001) | ACCEPT-WITH-CONDITIONS for records/provenance objectives EC-05–EC-11: source identity/provenance, minimized metadata, immutable linked corrections, distinct evidence layers, and UNKNOWN/NOT_PROVABLE for incomplete proof. | No retention period, sensitivity tier, legal hold, deletion, archive provider, historical-read/export permission, storage topology or production activation is approved. D04 review of EC-01–EC-04 remains open in that record. |
| D02 — Technology & AI Systems | Current-main 11-port source/test inventory and existing W1 technical contracts | Existing source-specific interfaces, transaction differences and bounded test evidence are now traceable. The Foundation AuditEvent and Group Tool witness models remain distinct. | Concrete configured sinks, durable acknowledgements, full source mapping, Foundation-to-witness contract, authenticated complete-history enumeration and production failure-domain evidence remain unproven. |
| Architecture/Security | `W1_AUDIT_RELAY_WITNESS_CONFORMANCE_GAP_MATRIX.md`; `W1_AUDIT_EVENT_CLASSIFICATION_AND_RESPONSIBILITY_CONTRACT.md`; `W1_TIA_AUDIT_DELIVERY_WITNESS_BOUNDARY_REVIEW.md`; `W1_1A_RECOVERY_SOURCE_COVERAGE_MATRIX.md` | Existing technical review confirms the TIA relays append to Foundation audit; the Group Tool witnessed adapter handles its separate Group Tool stream. No Foundation AuditEvent-to-Group Tool witness bridge or complete Foundation history proof is established. | GAP-06 and GAP-07 remain review-required. Existing technical drafts are not an approved bridge, schema, universal sink, reconciler or production contract. |
| Owner decision path | DEC-GROUP-003; DEC-W1-001; DEC-AUTH-001; decision register | Internal responsibility allocation and Owner-led verification model are clear. | Any reserved material policy/security exception, provider/cost commitment, trust-root/key custody, retention/legal-hold or deployment/launch decision remains with the Owner. No such decision is requested or granted here. |

## 3. D05 source/action boundary — preserve exact scope

The current-main inventory identifies eleven injected Protocol ports; it does not create eleven new event classes.

1. **TaskOutputAuditSink:** only these five exact actions are already included in D05-W1-EC07-001: `output.submit`, `output.submit.replay`, `output.review_queue.read`, `output.review.accepted`, `output.review.rejected`. The current focused tests cover three audit-failure rollback/preservation cases, but use fake sinks. A concrete configured durable sink, stream, acknowledgement and lost-response behavior remain unproven.
2. **WorkloadExchangeAuditSink:** candidate EC-01 source only. The class-level EC-01 approval does not itself establish this exact port's complete source/action/actor/scope/outcome/acknowledgement mapping.
3. **TaskCreationAuditSink, TaskTransitionAuditSink, HandoffAuditSink, OperationsReadAuditSink and EvaluationRunAuditSink:** candidate EC-07 extensions only. They are not added by the existing exact EC-07 action list. D05 must disposition exact actions and exclusions; no `task.*`, `handoff.*`, `operations.*` or `evaluation.*` wildcard is approved.
4. **TalentProfileAuditSink, AgentCapabilityProfileAuditSink, TalentMatchAuditSink and AgentCapabilityMatchAuditSink:** remain UNCLASSIFIED under D05-W1-SOURCE-PORT-001. D05 must decide their purpose, action vocabulary, actor/target/scope, minimization and access boundary; D04 consultation is required. Do not infer that human talent and agent capability records share one class.
5. **Outside this 11-port denominator:** TIA ToolAuditSink (EC-08), ReconciliationAuditSink (EC-09), GroupToolAuditSink (EC-10), SecretAuditPort/SecretAccessAuditEvent (EC-12), Foundation AuditEvent and TIA source outboxes remain separate evidence paths. No guarantee transfers between them.

## 4. GAP-06 — Foundation event-class bridge

**Current evidence:** Foundation `AuditEvent` does not carry the Group Tool stream sequence/hash chain or an authenticated witness receipt. The Group Tool witness protocol accepts `PreparedGroupToolAuditEvent` and has its own event identity, scope, stream, sequence, hash and intent/receipt lifecycle. TIA relays inspected in the existing technical review append to Foundation audit; they do not call the Group Tool witness coordinator.

**Required bounded decisions before a technical contract can be frozen:**

- D05: exact Foundation producer/action pairs that are Foundation-only, witness-required or excluded; source-of-record and policy-class version. No blanket “all Foundation events are witnessed” assumption.
- D02 + Architecture/Security: stable source-local identity and explicit correlation references across each accepted boundary; canonicalization/version rules; exact scope and principal authorization; authenticated receipt verification; acknowledgement order and crash/lost-response semantics. Do not invent one common ID, sequence, cursor or stream where source models do not support it.
- D01: operator states and handling for PENDING, COMMITTED, REJECTED and UNKNOWN; quarantine, incident ownership, status resolution and same-identity retry rules.
- D04: provenance and payload minimization for any retained copies; lifecycle constraints remain subject to separate decisions.

**Disposition:** OPEN / REVIEW REQUIRED. No bridge, shared schema, universal sink, event transformation, new API or runtime behavior is approved.

## 5. GAP-07 — read-only complete-history enumeration

**Current evidence:** Foundation `list_audit_events` does not expose bounded cursor pagination, a stable snapshot token, a high-water mark or a completeness assertion. Group Tool witness manifests and TIA relay-health snapshots are separate views and do not prove complete Foundation history.

**Required bounded decisions before a technical contract can be frozen:**

- D05: confirm exact event classes and source families in scope; no wildcard producer inventory.
- D02 + Architecture/Security: per-source store identity, exact scope/class/schema, immutable event IDs/digests, snapshot/high-water token, stable ordering/cursor, restart-safe pagination, terminal-page/count proof, duplicate/conflict/gap semantics and authorization.
- D01: surface partial/unavailable/stale enumeration as UNKNOWN, quarantine follow-up and assign operational ownership; no silent “complete” report.
- D04: identify permissible historical range, provenance per page and expiry/deletion representation. Completeness cannot exceed the retained/authorized source range.

The first reconciliation consumer must remain read-only: no source acknowledgement, event mutation/repair, synthesized evidence, checkpoint advancement, append-block release or replay. A missing row is CONFIRMED_GAP only when both relevant enumerations are complete for the same declared scope and range; otherwise preserve UNKNOWN/NOT_PROVABLE.

**Disposition:** OPEN / REVIEW REQUIRED. No reconciler runtime, cursor API or completeness claim is approved.

## 6. Dependency-safe next sequence

1. Record bounded D05 source/action decisions for the candidate and unclassified ports in §3, without changing the existing EC-01–EC-12 boundaries except through explicit versioned decisions.
2. Complete Architecture/Security internal review of the exact GAP-06 and GAP-07 contract questions in §§4–5.
3. Have D01 translate only accepted source boundaries into operational UNKNOWN/quarantine/incident/retry procedures.
4. Have D04 review the resulting source-specific provenance and lifecycle implications; do not set retention/legal values by inference.
5. D02 may then prepare source-specific versioned contract proposals and tests. Implementation remains gated until the applicable contracts and Owner-reserved decisions are accepted.
6. Owner-led internal verification then checks source traceability, adversarial failure cases, exact-scope behavior and evidence. No third-party assurance prerequisite is imposed by DEC-GROUP-003.

## 7. Non-authorization and status

This crosswalk does not approve a new event class, class expansion, common event envelope, Foundation-to-witness bridge, universal sink, reconciler, API/schema/migration, permission, identity equivalence, credential, key custody, retention/legal hold/deletion/export rule, provider, paid service, replay/restore authority, deployment, production activation or phase acceptance.

**Status remains:** GAP-06 OPEN / REVIEW REQUIRED; GAP-07 OPEN / REVIEW REQUIRED; W1/#521 OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; TIA production integration remains after accepted W7; the three mandatory production gates remain NOT PROVEN.
