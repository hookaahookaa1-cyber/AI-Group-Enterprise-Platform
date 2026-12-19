# W1 D02 — GAP-06 / GAP-07 cross-domain contract proof review

**Review date:** 2026-12-19  
**Baseline:** `main` at `2b32c719f2967dbb8f1e43b1a8dbb3a1e518e74e`  
**Status:** INTERNAL D02 SYNTHESIS / REVIEW PACKET — DRAFT; NOT AN ACCEPTED TECHNICAL CONTRACT  
**Related:** #521; #1358; DEC-W1-001; D05-W1-SOURCE-PORT-001/002; DEC-W1-GAP06-001; DEC-W1-GAP07-001; D01-W1-GAP06-GAP07-001; D04-W1-GAP06-GAP07-001  
**Evidence inputs:** current-main D05 AST census (schema v5); `W1_D02_D05_CURRENT_MAIN_AUDIT_RECONCILIATION_2026-12-17.md`; `W1_AUDIT_PORT_AND_NONFOUNDATION_PRODUCER_INVENTORY_SUPPLEMENT.md`; `W1_DELEGATED_DECISIONS_GAP06_GAP07_SOURCE_PORTS_2026-12-07.md`; `W1_GAP06_GAP07_ARCHSEC_INTERNAL_REVIEW_DISPOSITION_2026-12-07.md`; `W1_D01_DENIAL_AUDIT_TYPED_RECEIPT_OUTCOME_MATRIX_2026-12-17.md`; `W1_D02_R8_AUTHORIZED_PLATFORM_CALLER_RECONCILIATION_2026-12-17.md`.

> This document consolidates the current evidence into source-specific proof requirements. It records no new D05 policy class or disposition, does not claim a fresh D01/D04/Architecture-Security review, and authorizes no runtime/API/schema/permission/provider/retention/credential/deployment/production change.

## 1. Executive result

The next safe engineering unit is a **source-specific contract and evidence matrix**, not a bridge, universal audit envelope, reconciler implementation or runtime factory.

The current evidence is sufficient to state the following bounded conclusions:

1. The D05 AST census on current main scanned 427 source Python files and 356 test/reference files with zero parse errors. It found 85 Foundation `AuditEvent` constructor expressions, 69 containing callables, 99 caller candidates, 663 audit-like calls, 67 audit/witness type declarations, 25 audit-like port declarations, and 44 `require_scope` calls across 37 files / 38 target classes.
2. Five `require_scope` calls are direct Foundation access-controller calls, one is the GroupToolBroker adapter call, and 38 are injected authorizer-port calls. The census does not bind those 38 injected ports to concrete runtime implementations. The only source factory candidate remains `build_foundation_group_tool_broker`, with zero source callers.
3. The 11-port D05 decision remains controlling: only the five exact Task Output actions are included; WorkloadExchange is deferred as a candidate EC-01 source; TaskCreation, TaskTransition, Handoff, OperationsRead and EvaluationRun are not included in EC-07 by that decision; TalentProfile, AgentCapabilityProfile, TalentMatch and AgentCapabilityMatch remain unclassified. No wildcard is implied.
4. A successful append in one evidence layer is not proof of another layer. Foundation `AuditEvent`, Group Tool witnessed events, TIA source outboxes, WorkloadExchange outcomes and SecretAccessAuditEvent remain distinct models and acknowledgement/failure boundaries.
5. Foundation history enumeration remains insufficient for GAP-07: the current filtered listing does not expose a stable snapshot token, bounded cursor, high-water mark or completeness assertion.

**Gate status:** GAP-06 OPEN; GAP-07 OPEN; W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 OPEN. These findings do not change any phase gate.

## 2. Source/port disposition and transaction semantics

The following is a technical reconciliation of the existing 11-port inventory and D05-W1-SOURCE-PORT-002. It does not alter the policy decision.

| Source/port | Existing D05 boundary | Source-level transaction / acknowledgement observation | Required proof before any inclusion or acceptance |
|---|---|---|---|
| WorkloadExchangeAuditSink | DEFERRED; candidate EC-01 only | Issuer side effect is outside the pre-issuer denial path. Issuer exception, malformed result or post-issue audit failure can leave issuance outcome UNKNOWN. The test-only idempotency fake is not wired into the exchange. | Stable caller-held intent ID bound to immutable claims/principal/registration; authoritative status lookup; issuer-native same-intent recovery; no blind reissue; exact actor/scope and terminal receipt/read-back. |
| TaskCreationAuditSink | NOT INCLUDED in EC-07 | Task, contract and audit participate in a supplied transaction context; tests use fake sink and local shared-connection semantics. | D05 exact action disposition; concrete sink; transaction identity proof; typed append receipt; rollback and commit-then-lost-ack recovery. |
| TaskTransitionAuditSink | NOT INCLUDED in EC-07 | Lifecycle/contract repositories and exposed verifier connection are checked for shared local transaction participation; fake sink only. | Exact transition vocabulary and policy scope; concrete sink; exact commit/rollback/read-back and restart evidence. |
| HandoffAuditSink | NOT INCLUDED in EC-07 | Handoff/task/contract operations use supplied local transaction; tests include audit-failure rollback and a bounded safe retry assertion. | D05 exact action list; concrete sink; same-identity retry proof; conflicting immutable content quarantine. |
| TaskOutputAuditSink | INCLUDED only for five exact EC-07 actions | Submission, replay and review writes call the sink within supplied transaction context. Tests cover submit rollback, replay audit failure preserving existing output, and review rollback; sink remains fake. | Concrete authoritative sink and typed receipt; exact committed read-back; lost-ack/restart proof; only the five approved actions. |
| OperationsReadAuditSink | NOT INCLUDED in EC-07 | Audit is called after query-result assembly; focused tests do not establish behavior when audit append fails. | D05 exact read action/purpose/minimization decision; define whether response is withheld on unconfirmed audit; prove denial and append-failure semantics. |
| EvaluationRunAuditSink | NOT INCLUDED in EC-07 | Start audit precedes execution; run persistence occurs before completion audit; service has no shared transaction-context contract for this sequence. | D05 exact lifecycle actions; stable run/event identity; partial-run and missing-completion UNKNOWN semantics; recovery without duplicate execution. |
| TalentProfileAuditSink | UNCLASSIFIED | Profile service uses supplied transaction context with profile repository; fake sink only. Metadata includes actor/target employee, Group, version and purpose. | D05 classification; D04 purpose, subject-access and field-minimization review; exact scope and concrete sink evidence. |
| AgentCapabilityProfileAuditSink | UNCLASSIFIED | Capability-profile service uses supplied transaction context; fake sink only. | Separate D05 decision from human talent records; D04 minimization of capability/tool/version data; concrete sink and exact scope proof. |
| TalentMatchAuditSink | UNCLASSIFIED | Matcher has no transaction-context parameter; audit surrounds capacity reservation and caller composition controls atomicity. | D05 decision; D01 handling for reservation-with-audit-failure; caller-owned transaction or explicit UNKNOWN/reconciliation contract; minimize competencies/gaps/capacity. |
| AgentCapabilityMatchAuditSink | UNCLASSIFIED | Audit surrounds concurrency reservation; transaction coupling depends on caller composition. | Separate D05 decision; D01 reservation/slot recovery semantics; exact agent identity/scope and minimization; no assumption of atomicity. |

### 2.1 Separate evidence sources — no implicit mapping

- Foundation `AuditEvent` append/read-back is not Group Tool witness PREPARED/COMMITTED evidence.
- Group Tool witness receipt/history manifest is not proof that all Foundation events are represented.
- TIA source-outbox DELIVERED is not a Foundation witness receipt.
- SecretAccessAuditEvent is not a Foundation `AuditEvent` or Group Tool witnessed event.
- A local transaction shared by test repositories does not prove independent durability, separate administration, production retention or external acknowledgement.

Each future mapping must name the source-of-record and its own identity, scope, outcome, transaction owner and terminal evidence. No identifier, sequence, stream, epoch or receipt may be reused across models without an explicit reviewed mapping.

## 3. GAP-06 — minimum source-specific mapping contract

For every D05-approved producer/action row, the D02 mapping record must contain:

1. **Source identity:** stable source-system/store identifier and source-local immutable event/outbox ID. Preserve the source record ID; any mapping intent or receipt is a linked identity, never a replacement.
2. **Policy eligibility:** exact D05 decision ID, event class, producer, action, included outcomes and exclusions. Unmapped/dynamic values remain UNKNOWN / NOT_PROVABLE.
3. **Actor and target:** typed principal/employee/workload/role/agent subject distinctions; trusted origin and authentication context; no string-based identity equivalence.
4. **Scope:** exact Group/Company/Business tuple and authoritative resolver from any opaque source scope key. If scope cannot be proven, fail closed.
5. **Transaction owner:** exact caller-owned UoW/connection and every participating repository; state whether the source side effect is inside or outside that transaction.
6. **Correlation and immutable content:** source-local correlation, canonicalization version, approved fingerprint preimage, immutable content fields and minimization rationale. The unresolved `reason` preimage hold remains: no claim of full source equivalence while that field's treatment is undecided.
7. **Append protocol:** exact target store, stable event identity, idempotency key, typed receipt schema/version, result code, exact event ID and content fingerprint.
8. **Acknowledgement order:** identify the source terminal acknowledgement and prove it occurs only after the exact required target append is COMMITTED and read back. If another layer (e.g. witness) is required, its acknowledgement remains a separate subsequent condition.
9. **Ambiguous outcomes:** distinguish COMMITTED, REJECTED, CONFLICT and UNKNOWN. Commit-then-lost-response resolves only by authoritative same-identity exact-content read-back. Lookup unavailable or incomplete is UNKNOWN; never mint a replacement ID or blind retry.
10. **Recovery:** restart-safe status lookup, same-identity retry rules, conflict quarantine, operator/evidence ownership and fresh authorization.
11. **Coverage:** producer/action callsite list, tests, exclusions, source versions and evidence links. A source census is inventory, not proof of runtime reachability or completeness.

**GAP-06 exit evidence:** every included row has a reviewed source-to-target mapping, exact scope/actor proof, stable identity, append/ack/read-back semantics, policy eligibility and required witness/recovery evidence. A policy class approval alone is insufficient.

## 4. GAP-07 — minimum complete-enumeration proof contract

Completeness is source-specific and scoped. For each source and comparison interval, a future read-only enumeration must declare:

| Proof element | Required semantics |
|---|---|
| Source and scope | Authenticated source/store identity; exact Group/Company/Business scope; approved event class/action filter; caller authorization. |
| Retained interval | Explicit lower/upper time or sequence boundary and the source's retained-history boundary; do not imply coverage before retention begins. |
| Snapshot/high-water | Immutable snapshot token plus source-issued high-water/terminal boundary pinning one enumeration view. No caller wall-clock or inferred max-ID substitute. |
| Ordering | Deterministic, unique ordering key with documented tie-breaker; concurrent later appends do not mutate the pinned view. |
| Cursor/page | Opaque, tamper-evident, source/snapshot/filter/scope/caller-bound cursor; retry returns the same logical page; page continuity is verifiable. |
| Counts and integrity | Expected total count where supported; per-page count/digest; ordered manifest/root over the complete declared interval with versioned canonicalization. |
| Terminal proof | Explicit terminal marker tied to the same snapshot/high-water and verified final count/root; end-of-list alone is insufficient. |
| Restart/expiry | Snapshot expiry or connection loss invalidates continuation unless the source proves the exact same immutable view; expired/unavailable state is PARTIAL/UNKNOWN. |
| Authorization | Revalidate exact read permission and scope on every page and read-after-unknown; cursor reuse across callers/scopes/sources is rejected. |
| Result state | COMPLETE only after every proof element validates; otherwise PARTIAL/UNKNOWN. CONFLICT is separate from absence. |

### 4.1 Reconciliation result rules

- **CONFIRMED_MATCH:** both complete enumerations contain the same source-mapped immutable identity/content under the approved mapping.
- **CONFIRMED_GAP:** both relevant source enumerations are COMPLETE for the same exact scope and declared interval, and the mapped identity is absent on one side.
- **CONFLICT / QUARANTINE:** same immutable identity with different approved immutable content, scope, digest, ordering root or contradictory trusted receipts.
- **UNKNOWN / NOT_PROVABLE:** missing snapshot/high-water, incomplete page chain, expired retention, unavailable source, denied page, stale watermark, unresolved identity, cursor mismatch or any unproven completeness element.

The first reconciler remains strictly read-only: no acknowledgement, mutation, repair, synthetic event, deletion, checkpoint advancement, append release, replay or restore.

**Current limitation:** Foundation `list_audit_events` is filtered and ordered but does not provide the snapshot/cursor/high-water/completeness contract. Therefore current absence from that listing can never be promoted to CONFIRMED_GAP.

## 5. D01 and D04 operational/records constraints

### D01 — operational outcome handling

- Preserve the primary business/authorization outcome when an audit diagnostic/append fails; do not mislabel a possibly committed side effect as denied or not executed.
- Keep PENDING, COMMITTED, REJECTED, UNKNOWN and CONFLICT distinct at the relevant source boundary.
- UNKNOWN or contradictory evidence enters a bounded quarantine/incident workflow; it is not a healthy terminal state and is not automatically retryable.
- No blind retry, new event ID, replay, restore or append-block release. Any permitted same-identity resolution requires authoritative status evidence and fresh authorization.
- The 17 December denial receipt matrix is test-only characterization: it proves logical outcome handling in the reference test, not durable denied-event visibility, quarantine, restart, alerting or operational recovery.

### D04 — records/provenance constraints

- Preserve source provenance, stable source-local identity, exact scope, actor/target references, purpose, action/outcome, correlation and links between original records and immutable corrections.
- Minimize payload and metadata; do not copy secrets, raw confidential content, or unnecessary employee/competency/capacity detail into a common envelope.
- Completeness is limited to the authorized and retained source interval. Expiry/deletion/retention gaps must be explicit, not silently interpreted as absence.
- No retention period, sensitivity tier, legal hold, deletion schedule, archive provider or historical export permission is selected by this review.

These statements restate existing responsibility boundaries; they do not claim a new D01 or D04 review or replace their existing accepted-with-conditions records.

## 6. Cross-domain dependency and review register

| Item | Accountable function | Required decision/evidence | Current disposition |
|---|---|---|---|
| Exact source/action eligibility for 11 injected ports | D05 | Preserve SOURCE-PORT-002; any extension requires a new exact versioned decision | Existing bounded decision remains controlling; no new inclusion |
| Foundation-to-witness eligibility and identity mapping | D05 + D02; Architecture/Security review | Exact row schedule, source identity, scope, canonicalization and witness obligation | OPEN |
| Fingerprint preimage and `reason` treatment | D05, D04 consultation | Field-level minimization and immutable-equivalence decision | OPEN |
| Opaque Foundation `scope_key` resolver | D02; Security review | Authoritative exact-scope resolver and negative cross-scope tests | OPEN |
| Source-specific stream/epoch/partition and trust boundary | D02 + Architecture/Security | Threat model, source namespace and trust separation; Owner if material architecture/trust boundary changes | OPEN |
| GAP-07 snapshot/cursor/count/root/terminal proof | D02 + Architecture/Security | Adapter contract and adversarial pagination/restart tests per source | OPEN |
| UNKNOWN/quarantine/incident/retry operations | D01 | Source-specific operator states, evidence requirements, fresh authorization and runbook | OPEN for operational evidence |
| Records purpose/provenance/minimization/lifecycle | D04 with D05 | Source-specific review; no retention values inferred | OPEN for source-specific review |
| Independent internal verification | Owner-led under DEC-GROUP-003 | Evidence review distinct from authoring; no independent certification claim | NOT YET PERFORMED for this increment |

## 7. Test hypotheses required before implementation proposal

At minimum, a future implementation proposal must include adversarial cases for:

1. Same source event ID with changed immutable content or unresolved `reason` field.
2. Same event ID mapped to a different exact Group/Company/Business scope.
3. Commit succeeds but acknowledgement is lost; exact read-back succeeds, unavailable, conflicts or returns absence.
4. Source acknowledgement attempted before target COMMITTED/read-back.
5. Duplicate delivery with same ID/content and same ID/different content.
6. Concurrent append after snapshot issuance, including older event timestamps.
7. Duplicate, missing, reordered, replayed and skipped cursor pages.
8. Snapshot expiry, process restart and connection loss mid-enumeration.
9. Cross-caller, cross-source, cross-filter and cross-scope cursor substitution.
10. Retention boundary excludes earlier records; result must not imply full-history completeness.
11. Valid witness receipt but incomplete history manifest; valid manifest but missing independent recovery proof.
12. D01 denial-audit append failure preserves the primary denial while durable exception visibility remains separately unresolved.

These are required future test hypotheses, not existing test results.

## 8. Next dependency-safe action

Prepare a source-row appendix for the already approved Task Output five-action boundary and the deferred/unclassified ports, then obtain the bounded D05/D04/Architecture-Security decisions needed for any extension. In parallel, D02 can define the per-source GAP-07 contract shape without choosing an implementation API or provider. Do not implement a bridge or reconciler until the open source-specific identity, policy, scope, fingerprint and completeness decisions are resolved.

**Non-authorization:** no runtime, schema, API, migration, permission, credential, provider, paid service, retention/legal-hold/deletion rule, external transfer, replay/restore authority, deployment, production activation or formal gate acceptance is changed or approved.
