# W1 Delegated Internal Decisions — GAP-06, GAP-07 and Source-Port Disposition

**Decision date:** 2026-12-07  
**Decision authority:** Owner-confirmed interim departmental decision-surrogate delegation under DEC-AUTH-001; functional allocation under DEC-W1-001; current private-project operating model under DEC-GROUP-003  
**Baseline:** `main` = `cf765cd3479bf30eaafc577067758344761cb1f1`  
**Related:** Issue #521; Draft PR #1067; current-main 11-port reconciliation; cross-department crosswalk  
**Status:** APPROVED INTERNAL DESIGN GUARDRAILS / BOUNDED POLICY DISPOSITION — NOT W1 ACCEPTANCE OR PRODUCTION AUTHORIZATION

## 1. Authority and decision method

The Owner's recorded interim delegation authorizes the assistant to act as a decision surrogate within existing D01–D09 departmental mandates. These determinations are limited to the smallest reversible, evidence-supported decisions needed to unblock internal design and documentation. They do not appoint a legal officer, employee, director, counsel or production agent, and do not create permissions, budget, credentials or external authority.

The delegation does not override reserved Owner authority. In particular, no material architecture or scope change, provider/cost commitment, trust-root or key-custody choice, production permission, retention/legal-hold/deletion decision, restore execution, deployment, cutover or launch is made here.

## 2. D05 decision — exact disposition of the current 11 injected audit ports

**Decision ID:** D05-W1-SOURCE-PORT-002  
**Department:** D05 Legal & Governance  
**Disposition:** APPROVED — bounded current-inventory interpretation; conservative hold retained  
**Decision:** Apply the following exact policy boundary to the 11 Protocol ports inspected against current main. This decision clarifies the application of D05-W1-SOURCE-PORT-001 and does not amend or expand EC-01–EC-12.

| Port / source family | Decision | Exact boundary |
|---|---|---|
| TaskOutputAuditSink | INCLUDED only for existing EC-07 actions | `output.submit`, `output.submit.replay`, `output.review_queue.read`, `output.review.accepted`, `output.review.rejected`. No additional action is included. |
| WorkloadExchangeAuditSink | DEFERRED — candidate EC-01 only | No inclusion is granted by EC-01 class approval alone. Exact producer/action/actor/principal/scope/outcome/acknowledgement mapping and concrete sink evidence are required. |
| TaskCreationAuditSink | NOT INCLUDED in EC-07 at this decision | Candidate extension only; no task-creation wildcard or inferred action list. |
| TaskTransitionAuditSink | NOT INCLUDED in EC-07 at this decision | Candidate extension only; transitions remain outside the approved exact action list. |
| HandoffAuditSink | NOT INCLUDED in EC-07 at this decision | Candidate extension only; no handoff action or receiver-acceptance event is inferred. |
| OperationsReadAuditSink | NOT INCLUDED in EC-07 at this decision | Candidate extension only; no operational read/list access is included by implication. |
| EvaluationRunAuditSink | NOT INCLUDED in EC-07 at this decision | Candidate extension only; evaluation execution/results are not included by implication. |
| TalentProfileAuditSink | UNCLASSIFIED | No EC assignment. Preserve purpose, actor/subject/scope and personal-data minimization questions for a later explicit D05 disposition with D04 consultation. |
| AgentCapabilityProfileAuditSink | UNCLASSIFIED | No EC assignment. Do not equate agent capability records with human talent records. |
| TalentMatchAuditSink | UNCLASSIFIED | No EC assignment. No matching outcome or ranking event is classified here. |
| AgentCapabilityMatchAuditSink | UNCLASSIFIED | No EC assignment. Do not merge with TalentMatchAuditSink or infer EC-07. |

**Rationale:** The inspected inventory proves that these Protocol boundaries exist, not that all ports have configured durable sinks or that the events are already governed by an existing class. The current Task Output tests prove selected rollback/preservation behavior with fake sinks; they do not prove production durability, external acknowledgement or lost-response recovery.

**Conditions for any future inclusion:** a versioned source/action schedule must identify producer and concrete call sites; actor and target semantics; exact Group/Company/Business scope; success/denial/failure/replay/unknown outcomes; source-of-record; immutable identity/correlation; append/ack boundary and lost-response resolution; payload minimization; access restrictions; tests; and D01/D02/D04/Architecture-Security review. No wildcard is accepted.

**Effect:** D05-W1-SOURCE-PORT-001 remains in force. No new class, class expansion, permission, schema, sink, provider, retention rule or production action is approved.

## 3. Architecture decision — GAP-06 Foundation-to-witness boundary

**Decision ID:** DEC-W1-GAP06-001  
**Function:** Architecture (bounded delegated design determination)  
**Disposition:** APPROVED AS DESIGN GUARDRAIL; implementation contract remains gated

1. Foundation `AuditEvent`, Group Tool `PreparedGroupToolAuditEvent` / witness records, TIA source outboxes, and Secret `SecretAccessAuditEvent` remain distinct evidence models and failure domains.
2. There is no universal “all Foundation events are witnessed” rule. Witness coverage must be explicitly enumerated by approved event class and producer/action pair.
3. No shared envelope, identity equivalence, common sequence/cursor, implicit stream mapping or Foundation-to-Group-Tool bridge may be inferred.
4. Any future bridge proposal must be source-specific and preserve source-local immutable identity, correlation, scope, actor/target, outcome, canonicalization version and explicit references to any witness intent/receipt. It must not overwrite or replace the source record.
5. Until the source/action schedule and trust-boundary contract are accepted, Foundation append, Group Tool witness PREPARED/COMMITTED, source-outbox delivery and recovery retention must be reported as separate states. An acknowledgement at one boundary is not acknowledgement at another.

**Rationale:** Current source review establishes different event shapes and persistence/transaction owners. Existing TIA relays append to Foundation and do not establish a Group Tool witness receipt. A reference/test witness does not prove an independent production witness.

**Non-decision:** This does not select a bridge topology, common schema, cryptographic profile, provider, database, trust root, key custody, receipt format, or production failure-domain arrangement. Those remain subject to detailed D02/Architecture/Security contract review and Owner approval if materially architectural or trust-sensitive.

## 4. Security decision — GAP-06 authorization and failure handling

**Decision ID:** DEC-W1-SEC06-001  
**Function:** Security (bounded delegated design determination)  
**Disposition:** APPROVED AS SECURITY GUARDRAIL

1. Authorization is revalidated at each source boundary using the exact principal, action and Group/Company/Business scope. A source's permission does not transitively authorize another store or witness service.
2. A receipt or event from another scope, stream, identity, schema version or immutable content is not accepted as equivalent evidence.
3. A timeout, lost response, unavailable read-back, incomplete receipt or unresolved state is UNKNOWN. Do not mint a replacement identity or blindly retry with a new intent.
4. Conflicting event ID/content, scope mismatch, invalid receipt, stale head or integrity failure is quarantined and treated as an integrity/security incident; it is not silently repaired.
5. Secrets and confidential payloads are excluded from audit/witness envelopes; only explicitly approved metadata may be carried.

**Rationale:** This preserves least privilege, source isolation and fail-closed behavior already required by the project baseline without selecting a new security mechanism.

## 5. Architecture decision — GAP-07 read-only complete-history enumeration

**Decision ID:** DEC-W1-GAP07-001  
**Function:** Architecture (bounded delegated design determination)  
**Disposition:** APPROVED AS DESIGN GUARDRAIL; contract and implementation remain gated

1. Completeness is asserted per named source, event class, exact scope and declared retained time/sequence range. There is no global completeness claim across heterogeneous stores.
2. A future read-only enumeration contract must pin a stable snapshot or equivalent high-water boundary, define deterministic ordering, stable cursor/page progression, terminal-range proof and count/root reconciliation appropriate to that source.
3. Concurrent appends after the pinned boundary are outside that snapshot and must be visible in a later enumeration; they must not silently alter the meaning of an in-progress scan.
4. A source that cannot provide a stable snapshot/high-water boundary or prove terminal completion returns PARTIAL / UNKNOWN / NOT_PROVABLE, never COMPLETE.
5. The first consumer remains strictly read-only: no source acknowledgement, event mutation/repair, synthesized evidence, checkpoint advancement, append-block release or replay.
6. A missing event is CONFIRMED_GAP only when both compared enumerations are independently complete for the same declared scope and range. Otherwise preserve UNKNOWN / NOT_PROVABLE.

**Rationale:** Current Foundation listing has no bounded cursor, snapshot token, high-water mark or completeness assertion. Group Tool witness manifests and TIA relay-health snapshots are separate views and cannot substitute for complete Foundation enumeration.

**Non-decision:** No cursor API, global reconciler, schema, storage topology, retention period, historical export permission or production read permission is approved. D02 may prepare source-specific proposals against these guardrails; no runtime implementation is authorized by this record.

## 6. D01 operational determination — UNKNOWN and quarantine

**Decision ID:** D01-W1-GAP06-GAP07-001  
**Department:** D01 Operations & Organizational Management  
**Disposition:** APPROVED — internal operational handling rule; runbook remains draft until operational acceptance

- PENDING, COMMITTED, REJECTED and UNKNOWN must remain distinct states; do not collapse them into a generic delivered/success label.
- On ambiguous acknowledgement, unavailable read-back, incomplete enumeration or conflicting evidence, preserve UNKNOWN, quarantine the affected source/scope boundary, retain the same stable event/intent identity and open an incident record.
- No blind retry, new identity, replay, restore or append-block release is allowed. A retry/resolution requires exact same-identity evidence and fresh authorization under the applicable source contract.
- Operational ownership, alert transport, escalation targets, retry limits and real restore-drill evidence are not established by this decision. The existing D01 runbook remains draft/reference-only until those operational elements are proven.

## 7. D04 records determination — provenance without lifecycle invention

**Decision ID:** D04-W1-GAP06-GAP07-001  
**Department:** D04 Learning, Development & Knowledge Management  
**Disposition:** ACCEPT-WITH-CONDITIONS — records/provenance objectives only

- Preserve source identity, provenance, immutable linked corrections, distinct evidence layers and explicit UNKNOWN / NOT_PROVABLE where enumeration or proof is incomplete.
- Preserve minimum metadata necessary to establish source, scope, identity, action, outcome, correlation and evidence linkage; exclude secrets and unnecessary payload.
- Completeness is limited to the source's authorized and retained range.
- No retention period, sensitivity tier, legal hold, deletion, archive provider, historical-read/export permission or production activation is set by this determination. Those matters remain subject to the applicable D05/legal and Owner-reserved process.

## 8. Dependency-ordered execution orders

1. D05 source/action schedule is now bounded as in §2; any proposed extension requires a new versioned decision and exact evidence.
2. D02 prepares source-specific GAP-06 mapping and GAP-07 enumeration contract proposals against §§3–5. No common schema or runtime bridge is to be implemented.
3. Architecture/Security review those concrete proposals for identity, scope, canonicalization, receipt verification, failure domains, threat cases and exact read-only completeness semantics. This review is internal and Owner-led; DEC-GROUP-003 means no external assessor is a prerequisite.
4. D01 converts only accepted contracts into source-specific operational procedures and then supplies operational evidence.
5. D04 reviews source-specific provenance/minimization/lifecycle impacts; no retention or legal-hold values are inferred.
6. Owner approval remains mandatory for material architecture/scope changes, trust roots/key custody, provider/cost, production permissions, retention/legal-hold/deletion, restore/cutover, deployment and launch.
7. Owner-led internal verification tests positive, negative, concurrent, restart, lost-response, partial-history, duplicate/conflict and scope-isolation cases before any relevant acceptance gate can close.

## 9. Status and non-authorization

These are internal delegated determinations, not external legal advice, certification, production acceptance or proof that controls are implemented.

- GAP-06: OPEN for source-specific contract and evidence; bounded architecture/security guardrails are decided.
- GAP-07: OPEN for source-specific enumeration contract and evidence; bounded completeness/read-only guardrails are decided.
- W1 / Issue #521: OPEN / BLOCKING W2.
- W0: ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.
- TIA production integration remains after accepted W7; the three mandatory production gates remain NOT PROVEN.

No runtime, schema, API, migration, permission, credential, provider, paid service, retention/legal-hold/deletion rule, replay/restore authority, deployment, production activation, external communication or binding commitment is changed or approved.


## 10. Current status reaffirmation — 2026-12-08

The Owner reaffirmed the interim DEC-AUTH-001 authority in the current project conversation: the assistant may represent D01–D09 and make routine internal decisions within their existing mandates, while preserving reserved Owner powers and all production/financial/external-commitment gates. The source-port and GAP-06/GAP-07 decisions in this record remain internal design guardrails only.

Current main is `2d406c78032d767da5d4e6457fb3d0b23a384996`. PR #1073's denial-preservation fix and PR #1075's local SQLite restore correction do not change the source-port classifications or authorize a cross-source bridge. Under DEC-GROUP-003, external independent assurance is not an internal delivery prerequisite; no independent certification is claimed. GAP-06/GAP-07 and W1 remain OPEN.
