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


## 9. TaskOutputAuditSink — exact five-action source-row appendix

**Source baseline:** `main` at `2b32c719f2967dbb8f1e43b1a8dbb3a1e518e74e`; source `src/group_operating_systems/tasks/outputs.py`; focused tests `tests/test_task_output_application_service.py` and `tests/test_d01_integrated_task_cycle.py`.  
**Policy authority:** D05-W1-EC07-001, APPROVE-WITH-CONDITIONS. The five rows below are already included; this appendix does not create a new D05 decision.

### 9.1 Exact action rows

| Exact action | Trigger and source-side identity | Actor / target / scope / correlation | Payload-free audit metadata passed to sink | Transaction and current proof boundary |
|---|---|---|---|---|
| `output.submit` | First output creation, or a new output version only after the previous output is REJECTED. Source record is the task's current output row; version starts at 1 or increments from the rejected version. | Trusted verified principal ID + employee ID; task ID; exact Foundation Scope (Group/Company/Business); caller-supplied correlation ID. | output version; action; canonical payload SHA-256 digest; evidence-reference count. Raw payload and evidence bytes are not passed. | Output row write and sink call occur inside supplied `transaction_context`. Task, contract and output repositories are checked for the same SQLite connection. Sink connection/transaction enlistment is not checked. Fake-sink failure rollback is covered; no durable configured sink or typed receipt is established. |
| `output.submit.replay` | Existing output is found with the same idempotency key. Replay is allowed only when digest and ordered evidence references exactly match; changed content/references raise conflict. It returns the existing record and does not create a new version. | Same trusted principal/employee, task ID, exact task scope and current request correlation ID. | Existing output version; replay action; digest; evidence-reference count. | Sink call is inside the supplied transaction context. Existing output remains unchanged if the fake sink raises; this is test/reference behavior, not proof of a durable sink's commit or lost-ack recovery. |
| `output.review_queue.read` | Authorized reviewer requests pending review items for one exact scope. The source query filters submitted outputs and tasks awaiting review, then applies the approved reviewer reference. | Trusted reviewer principal/employee; exact requested Scope; correlation ID. Target is the synthetic label `review-queue`, not a task ID. | `output_version=0`; empty digest; aggregate evidence-reference count over returned pending items. No per-output identity list is passed to the sink. | Query and sink call are inside supplied transaction context. The service does not establish durable read-event acknowledgement. The empty digest and synthetic target are source semantics to preserve, not a complete manifest of the returned set. |
| `output.review.accepted` | Review decision ACCEPTED after task is PENDING_REVIEW, task/output versions match, reviewer is not submitter, configured reviewer matches, and evidence references re-verify. | Trusted reviewer principal/employee; task ID; exact task Scope; correlation ID. | Incremented output version; accepted action; prior content digest; evidence-reference count. | Output status/version update and sink call are inside supplied transaction context. Fake-sink failure rolls back the decision; no durable sink binding/typed acknowledgement/read-back is proven. |
| `output.review.rejected` | Review decision REJECTED under the same task/output/reviewer/version checks; non-empty rejection reason is required and stored in the output record. | Trusted reviewer principal/employee; task ID; exact task Scope; correlation ID. | Incremented output version; rejected action; prior content digest; evidence-reference count. The rejection reason itself is not passed to the sink. | Output status/version update and sink call are inside supplied transaction context. Fake-sink failure rolls back the decision. D04 must still decide source-record purpose/lifecycle for the stored review reason; no reason text is added to the shared audit envelope by this service. |

### 9.2 Source-level invariants and limitations

1. The finite action set is derived from the `TaskOutputStatus` enum and literal callsites: submit, submit replay, review queue read, and `output.review.{accepted|rejected}`. No other `output.*` action is emitted by this service in the inspected source.
2. The sink contract is `record_task_output_event(**event) -> None`. It exposes no source-stable event ID, idempotency key, typed `STAGED/COMMITTED/REJECTED/UNKNOWN` receipt, exact read-back, or durable stream identifier.
3. The service constructor requires a non-null injected sink but does not select or verify its concrete type, backing store, connection, durability, transaction participation, or production composition.
4. Shared-connection validation covers only task, execution-contract and output repositories. It does not include the audit sink.
5. The source event has no explicit source-event ID. Task ID plus output version may be a candidate source transition identity for submit/review rows, but is not accepted here as a stable immutable audit identity. Review-queue reads need a distinct per-read source identity; correlation ID alone is not proven unique or immutable.
6. Replay preserves the existing output idempotency key and rejects changed digest/evidence references. That business idempotency key is not automatically the audit event identity.
7. The service passes no raw payload, evidence bytes or rejection reason to the sink. The digest and count still require D04 purpose/minimization approval and exact canonicalization/version treatment before shared-envelope mapping.
8. A sink exception inside the supplied UoW can roll back domain writes only if the actual sink participates in the same transaction or its failure is synchronously raised before outer commit. The service itself does not prove either condition for an arbitrary injected implementation.
9. Existing focused tests cover fake-sink submission rollback, replay audit failure preserving the existing output, and review rollback. They do not prove durable external append, exact committed read-back, commit-then-lost-ack recovery, process restart, independent failure domain, production wiring or witness completion.

### 9.3 D02 evidence required for each row before technical acceptance

- Identify the actual composition/factory/launcher that constructs `TaskOutputApplicationService`; trace every reachable caller and production/test configuration separately.
- Identify the concrete sink and authoritative source-of-record; prove the sink's connection/transaction participation or document an explicit outbox/independent-commit protocol.
- Define a durable source-local event identity per action. Do not reuse the output idempotency key or correlation ID without a reviewed uniqueness/lifecycle contract.
- Bind each event to exact principal/employee actor, Group/Company/Business scope, target, action, output version and approved immutable metadata.
- Specify typed receipt and exact lookup outcomes. On commit-then-lost-ack, resolve only by same-identity exact-content read-back; unavailable/incomplete lookup remains UNKNOWN.
- Prove acknowledgement ordering and restart-safe recovery. No blind retry, new event ID, replay or repair is implied.
- For queue reads, decide whether the source event is one query observation or a versioned result manifest; preserve the current sentinel/aggregate semantics until D05/D04 approve any change.
- D04 must approve digest/count/reason treatment and retention/lifecycle constraints; D01 must define UNKNOWN/quarantine/incident ownership; Architecture/Security must review source trust and adapter transaction boundaries. AD-040 independent assurance remains separate.

**Disposition:** all five exact actions remain D05-included at the policy-class boundary. All five remain technically NOT_PROVABLE for production sink durability/acknowledgement/composition until the above evidence is supplied. This appendix is source analysis only; no runtime implementation, event identity, schema, API, permission, D05 extension, retention rule, provider, deployment or production activation is authorized.


### 9.4 Follow-up source trace — composition, correlation and fingerprint details

**Inspection baseline:** current `main` at `2b32c719f2967dbb8f1e43b1a8dbb3a1e518e74e`; bounded code searches for `TaskOutputApplicationService(`, `TaskOutputAuditSink`, `record_task_output_event(` and `correlation_id`; source reads of `outputs.py`, `ai_group_api/middleware.py` and `group_foundation/correlation.py`.

1. **Composition search:** exact constructor search returns the focused service test and the integrated D01 task-cycle test as constructor callsites. Production source references found in `tasks/review_workflow.py` and `operations/tool_adapters.py` are imports/type annotations or injected fields, not a constructor/factory invocation. No production constructor or configured concrete `TaskOutputAuditSink` was found by this bounded source search. This is a source-search result, not proof against dynamic/reflection-based composition outside the indexed source.
2. **Sink implementation search:** the `TaskOutputAuditSink` declaration is the Protocol in `outputs.py`; the `record_task_output_event(` callsites are the two service call paths in that file and fake/failing test implementations. No concrete implementation or durable stream binding was returned by the bounded current-main search.
3. **Payload fingerprint algorithm:** `_canonical_payload` converts the mapping to a plain dict and serializes JSON with `sort_keys=True`, separators `(",", ":")`, `ensure_ascii=False`, and `allow_nan=False`; it rejects serialized UTF-8 payloads over 1,000,000 bytes; the digest is lowercase hexadecimal SHA-256 over those exact UTF-8 serialized bytes. No explicit canonicalization-version field is stored or passed to the sink. This describes current source behavior only; it does not approve this as the cross-domain fingerprint preimage.
4. **Evidence-reference comparison:** replay compares the stored evidence-reference tuple directly with the supplied tuple. The comparison is order-sensitive; it does not sort or canonicalize the references before comparison. The audit sink receives only the evidence-reference count, not the references themselves.
5. **Correlation semantics:** `TaskOutputApplicationService` accepts a caller-supplied `correlation_id` and passes it through; this service does not generate it, validate its format, persist an audit identity from it, or enforce uniqueness. The HTTP correlation middleware accepts a syntactically valid caller-supplied `x-correlation-id` (bounded by its regex) or generates a UUID when absent/invalid. The Foundation correlation context can also generate a UUID when no explicit context is bound. Neither mechanism establishes a uniqueness/lifecycle contract for a Task Output audit event, and caller-supplied correlation IDs may be reused; therefore correlation remains contextual metadata, not a source event ID.
6. **Review-workflow distinction:** `TaskOutputReviewWorkflowService` has a separate workflow ID factory and idempotency ledger for the multi-step reviewer workflow, but that workflow identity is not passed as the Task Output sink event ID by the inspected `review_output` call. Do not silently equate workflow ID, workflow idempotency key, task/output version, business output idempotency key or correlation ID.
7. **Test-run refresh for PR #1718 exact head:** Project Activity Ledger run `50417138943` completed SUCCESS. Final Enterprise Batch Acceptance Tests run `50417116784` completed SKIPPED (job `enterprise-batch-tests` also SKIPPED). Thus the exact head has a successful activity-ledger run but no Final Enterprise Batch/application-test pass from that run. No test pass is claimed.

**Disposition unchanged:** no stable source event ID or concrete production sink is established; no canonicalization version or correlation uniqueness contract is approved; all five exact D05 actions remain technically NOT_PROVABLE for production sink durability/acknowledgement/composition.


## 10. Existing departmental decision register — reconciled against controlling records

**Purpose:** distinguish already-decided design/policy guardrails from the source-specific implementation evidence that remains open. This section records a cross-reference/reconciliation of existing decisions; it does not represent a new departmental review, fresh approval, or change in authority.

| Function / record | Existing disposition | What is already decided | What remains open (not inferred as accepted) |
|---|---|---|---|
| D05 — `D05-W1-SOURCE-PORT-002` in `W1_DELEGATED_DECISIONS_GAP06_GAP07_SOURCE_PORTS_2026-12-07.md`; EC-07 decision `D05-W1-EC07-001` | APPROVED bounded policy boundary / APPROVE-WITH-CONDITIONS | TaskOutputAuditSink inclusion is limited to the five exact actions in §9.1. No wildcard or additional output action. Other ten ports retain their exact deferred/not-included/unclassified states. | This policy inclusion does not prove production composition, durable sink, stable source-event identity, typed receipt, exact read-back, lost-ack recovery or W1 acceptance. Any expansion requires a new exact D05 decision. |
| D04 — `D04-W1-GAP06-GAP07-001` in `W1_DELEGATED_DECISIONS_GAP06_GAP07_SOURCE_PORTS_2026-12-07.md`; reaffirmed in `W1_D05_D04_FOUNDATION_WITNESS_METADATA_AND_SCOPE_DECISIONS_2026-12-07.md` | ACCEPT-WITH-CONDITIONS for records/provenance objectives; bounded metadata guardrails reaffirmed 2026-12-08 | Preserve source identity/provenance, linked immutable corrections, distinct evidence layers, exact retained/authorized range and UNKNOWN/NOT_PROVABLE. Exclude secrets/unnecessary payload. For the specific Foundation-to-witness metadata mapping, raw `reason` and its digest are excluded by default; an approved allowlist digest is a **metadata-linkage fingerprint**, not a full source-record digest. | This does not approve Task Output's payload digest/count for a cross-domain envelope, a new preimage, retention period, sensitivity tier, legal hold, deletion, archive, export or production read permission. Source-specific purpose/access/lifecycle evidence remains required. |
| Architecture/Security — `W1_GAP06_GAP07_ARCHSEC_INTERNAL_REVIEW_DISPOSITION_2026-12-07.md` | ACCEPT WITH CONDITIONS for continued contract drafting only | Keep Foundation AuditEvent, Group Tool witness events, TIA outboxes and SecretAccessAuditEvent separate; preserve Foundation source event identity; require exact D05 producer/action/scope schedule; opaque exact scope resolution; source-specific trust boundary; pinned snapshot, deterministic order, bound cursors, count/root/terminal proof; read-only reconciliation; UNKNOWN/conflict quarantine. | No runtime API/schema/stream format/provider/trust bootstrap is approved. Exact Foundation producer schedule, concrete scope resolver, source adapter, trust/administrator topology and conformance evidence remain open; Owner approval applies if a material architecture/scope/trust-boundary decision is reached. |
| D01 — `D01-W1-GAP06-GAP07-001` in the 2026-12-07 source-port decision record | APPROVED internal operational handling rule; runbook remains draft until operational acceptance | Preserve PENDING/COMMITTED/REJECTED/UNKNOWN; ambiguous outcomes are quarantined; no blind retry/new identity/replay/restore/append release; same-identity resolution requires evidence and fresh authorization. | Operational ownership, alert transport, escalation targets, retry limits and restore-drill evidence are not established. The 2026-12-17 denial receipt matrix is explicitly test-only and does not prove durable denied-event visibility, quarantine, restart, alerting or recovery. |
| D02 — source-specific proposal and current PR #1718 packet | Draft/review synthesis only | May define per-source evidence requirements and contract shapes against the approved guardrails. | No accepted runtime API, common schema, bridge, reconciler, source mapping implementation or phase acceptance. |

### 10.1 Important fingerprint and reason distinction

The open Task Output source observation in §9.4 describes the **existing Task Output payload digest** used by that service for replay comparison: SHA-256 over its canonical JSON payload. It is not the Foundation-to-witness metadata-linkage fingerprint discussed by the D04/D05 metadata decision.

The existing D04/D05 metadata decision resolves the default Foundation witness treatment of `reason`: raw `reason` and its digest are excluded from the witness envelope and linkage fingerprint; the allowed digest, if used within that separately approved mapping, proves only the allowlisted metadata linkage. It expressly does not prove immutability of excluded fields. Do not carry the Task Output payload digest into that witness mapping or call either digest a full-record fingerprint without a separate approved preimage decision.

For Task Output itself, whether its current digest and evidence-reference count may be used in any future shared/cross-domain mapping remains subject to the exact source/action contract and source-specific D04 purpose/minimization review. This is distinct from the already-decided Foundation witness `reason` exclusion.

### 10.2 Corrected open/closed wording

Where earlier sections describe “fingerprint preimage and `reason` treatment” as wholly OPEN, read that as referring only to any **new source-specific or cross-domain preimage** not already covered by the D04/D05 metadata guardrail. The bounded Foundation witness rule is already decided: `reason` and its digest are excluded by default. Similarly, GAP-07's design requirements (pinned snapshot, stable cursor, deterministic order, count/root/terminal proof and read-only use) are already approved as guardrails; the per-source adapter/API and conformance evidence remain open.

**Net status unchanged:** GAP-06 and GAP-07 remain OPEN because source-specific mappings, exact scope authority, production compositions/adapters and required evidence are not complete. W1/#521 and DB2-L/#1358 remain OPEN. No fresh review, implementation acceptance, production authorization or phase-gate closure is claimed.


## 11. GAP-07 Foundation history versus exact-event confirmation — current-main source trace

**Inspection baseline:** `main` at `2b32c719f2967dbb8f1e43b1a8dbb3a1e518e74e`. Inspected `src/group_foundation/repository.py`, `src/group_foundation/sqlite_repository.py`, `src/group_foundation/postgres_audit_store.py`, `src/group_foundation/application.py`, `src/tia/agents/reconciliation_outbox.py` and `src/tia/agents/model_usage_audit.py`.

### 11.1 Two different read contracts — do not conflate

| Read path | Current source behavior | What it proves | What it does not prove |
|---|---|---|---|
| `lookup_audit_event(expected)` — SQLite | Requires a valid event ID and an idle connection; reads by exact event ID; returns FOUND_EXACT, FOUND_CONFLICT, NOT_FOUND_COMPLETE or UNKNOWN_INCOMPLETE. | Exact event identity/content comparison; NOT_FOUND_COMPLETE is based on the unique event-ID lookup when the local query succeeds. | Full-history enumeration, a retained interval, snapshot token, cursor or complete stream manifest. |
| `lookup_audit_event(expected)` — PostgreSQL | Reads by exact event ID on the primary; rejects read-replica use; returns UNKNOWN_INCOMPLETE for active caller transaction or lookup failure; returns exact/conflict/not-found statuses. | Authoritative primary exact-event confirmation, including explicit UNKNOWN when lookup is not authoritative/available. | Full-history enumeration or proof that all source producers/events are covered. |
| `list_audit_events(filters)` — SQLite | Applies optional correlation/resource filters and returns every matching row ordered by occurred_at and rowid. No page/cursor/snapshot/completeness result. | A filtered query result at the time of that query. | Stable snapshot across pages/restarts, high-water bound, count/root/terminal proof, or a machine-verifiable completeness assertion. |
| `list_audit_events(filters)` — PostgreSQL | Applies optional correlation/resource filters and returns every matching row ordered by occurred_at plus deterministic tie-break fields. No page/cursor/snapshot/completeness result. | Chronologically ordered filtered rows from that query. | Stable snapshot across pages/restarts, high-water bound, count/root/terminal proof, or a machine-verifiable completeness assertion. |

**Finding:** exact-event confirmation and complete-history enumeration are separate capabilities. The former now has a typed status contract in the SQLite/PostgreSQL adapters; the latter remains insufficient for GAP-07. A successful exact lookup must not be presented as complete stream coverage, and an unbounded list result must not be promoted to a pinned complete snapshot.

### 11.2 TIA relay call-site alignment

1. `ReconciliationOutboxRelay` constructs a deterministic Foundation event ID from its source outbox ID. On append exception it calls `list_audit_events(resource_type, resource_id)`, filters the result by event ID and exact dataclass equality, and acknowledges the source only after that match. Failure leaves the source pending. This is conservative with respect to acknowledgement, but it does not use the Foundation exact-event lookup contract.
2. `SQLiteModelUsageAuditOutboxRelay` similarly calls `list_audit_events(resource_type, resource_id)` in `_confirm_existing`, filters by event ID and compares all immutable event fields. A missing list result returns false; the relay then attempts append or leaves the source pending after failure. This does not establish a complete history read.
3. Both relays therefore have a candidate source-stable outbox identity and exact expected event content, but their current confirmation path is list-based. The presence of `lookup_audit_event` in the Foundation repository protocol is not evidence that these relays use it.
4. The model-usage relay's actor resolver and frozen `foundation_actor_id` are source-level identity safeguards. They do not replace source event identity, source scope proof, a typed append receipt or GAP-07 enumeration evidence.
5. No runtime code is changed by this review. Any future relay alignment must be a separately reviewed implementation slice with adapter compatibility, caller transaction/idle-connection behavior, conflict/UNKNOWN handling, restart tests and source acknowledgement ordering.

### 11.3 Scope-key mapping boundary

- Foundation's access-control helper `scope_key(business_id)` constructs only `business:<id>`; the registry's authorization snapshot independently derives Business, Company or Group keys from a typed `Scope`.
- The TIA reconciliation and model-usage relays construct `business:<business_id>` from their own source rows. That is a direct source-field mapping for those bounded Business-scoped rows, not a general resolver for arbitrary opaque Foundation `scope_key` values.
- The inspected source does not establish an authoritative, bidirectional resolver for every historical `scope_key` into a validated Group/Company/Business tuple. String prefix parsing or trusting a caller-supplied scope string would not establish that authority.
- For each future cross-domain row, retain the typed source scope tuple and prove its relation to the Foundation target scope using an authoritative registry lookup in the same reviewed authorization boundary. If the source has only an opaque key and no authoritative resolver, classify scope as UNKNOWN / NOT_PROVABLE and fail closed.

### 11.4 Required GAP-07 / GAP-06 evidence updates

- GAP-07 must keep two explicit evidence tracks: (A) exact-event lookup for append/ack recovery; (B) complete bounded enumeration for producer/history coverage. Neither substitutes for the other.
- For complete enumeration, the future source contract still needs a pinned snapshot/high-water, deterministic total order, authenticated bound cursor, stable retained interval, page count, total count, ordered digest/root, terminal proof, expiry/restart behavior and explicit COMPLETE/PARTIAL/UNKNOWN result.
- For exact-event recovery, require the expected source event ID and immutable content; accept only FOUND_EXACT; classify FOUND_CONFLICT as quarantine; classify UNKNOWN_INCOMPLETE as UNKNOWN; treat NOT_FOUND_COMPLETE only as evidence to retry the same identity under the approved source protocol, never as permission to mint a replacement ID.
- Existing relays' list-based confirmation is a source-level implementation gap to assess in a later code work package. This document does not approve or implement that change.
- No new D05 policy inclusion, D04 fingerprint preimage, shared event schema, source scope authority, retention rule, adapter API, runtime composition or production behavior is approved here.

**Disposition:** GAP-07 remains OPEN. Foundation has a bounded exact-event lookup contract, but no complete-history enumeration contract. The TIA relay callsites inspected do not yet consume the exact-event lookup method. GAP-06 scope mapping remains source-specific; the Business-key construction in these two relays does not resolve arbitrary opaque Foundation scope keys. W1/#521 and DB2-L/#1358 remain OPEN.


## 12. Additional source-specific traces — OperationsRead, EvaluationRun and workforce matching

**Inspection baseline:** `main` at `2b32c719f2967dbb8f1e43b1a8dbb3a1e518e74e`. Inspected:
- `src/group_operating_systems/operations/query_service.py`
- `src/group_operating_systems/evaluation/runner.py`
- `src/group_operating_systems/hr/matching.py`
- `src/group_operating_systems/workforce/agent_matching.py`

These are source-contract findings only. They do not change the controlling D05 port dispositions: OperationsRead and EvaluationRun remain NOT INCLUDED in EC-07; TalentMatch and AgentCapabilityMatch remain UNCLASSIFIED.

### 12.1 OperationsReadAuditSink — read success is gated by audit call, but receipt is untyped

- Exact source operation literals observed: `task.read`, `task.list`, `handoff.read`, `handoff.list`, `service_catalog.read`, `operations.workload_report`. The first four and report reads query task/handoff repositories; catalog read assembles approved service/task catalogue entries.
- Every inspected successful path invokes `record_operations_read` inside the supplied `transaction_context` before returning the read result. Therefore, a sink exception propagates and the service does not return the assembled result through that call. This is a useful fail-closed response boundary; it is not proof that the audit append is durable.
- Constructor verifies the task, execution-contract and handoff repositories share a connection. It does **not** verify that the injected audit sink shares that connection or participates in the transaction.
- The sink receives principal ID, employee ID, operation, resource reference, typed Scope, caller correlation ID and result count. It receives no stable per-read audit event ID, exact result manifest/digest, typed append receipt or exact read-back contract. `resource_ref="scope"` is an aggregate scope-level reference for list/report operations; count alone is not a deterministic manifest of returned records.
- The source declares six operation values, but D05 inclusion remains absent. Do not treat the fact that a read is audited or that its response is withheld on sink exception as policy approval or durable acknowledgement.

**GAP-06 disposition:** fail-closed response behavior is source-visible; sink transaction participation, durable identity/receipt/read-back, complete result binding and production composition are NOT_PROVABLE. D05 decision remains required before any EC-07 inclusion.

### 12.2 EvaluationRunAuditSink — three lifecycle calls span a non-atomic execution/persistence sequence

- Exact action literals observed: `evaluation.replay`, `evaluation.started`, `evaluation.completed`.
- Replay path: an existing idempotency-key record is checked against suite ID/version; on a match the sink receives the existing run ID, suite ref, status and case counts, then the stored record is returned. A mismatched suite raises conflict.
- New-run path: a generated run ID is audited as `evaluation.started` **before** case execution. The runner executes isolated injected fixtures, computes results, creates an immutable run record through the repository, then calls `evaluation.completed`.
- The runner constructor accepts repository and sink independently. The inspected runner does not accept a transaction context and does not verify shared connection/atomic participation. The completion audit follows `repository.create(record)`; a completion-sink exception can therefore occur after the run record has been created. A subsequent same-key invocation takes the replay branch, not a dedicated completion-recovery branch.
- The start event uses run ID and suite reference plus status/case counts; completion and replay use the same run ID. This provides a candidate run-level correlation identity for the lifecycle, but the sink contract has no typed receipt, exact event lookup or per-action immutable event ID. Run ID must not be silently treated as three distinct event IDs.
- `EvaluationRunRecord` stores full case-level checks, evidence refs, output digests, failure reasons and warnings. The audit sink receives only run-level suite/status/count metadata, which is a meaningful minimization boundary; the D04 purpose and lifecycle of the underlying run record remain separate from the audit envelope.

**GAP-06 disposition:** source-local run identity and action vocabulary are visible; start/execute/persist/complete are not one proven atomic unit. Commit-then-lost-ack, completion audit failure, restart and replay behavior need explicit D01/D02 evidence. D05 remains NOT INCLUDED in EC-07; no inclusion inferred.

### 12.3 TalentMatchAuditSink — capacity reservation precedes eligible-decision audit

- The human matching verifier resolves principal to employee, verifies active in-scope assignment, authorizes matching access, loads the profile, computes eligibility and attempts a capacity reservation.
- For ineligible decisions, the sink is called before raising `AssigneeIneligible`. If capacity reservation fails, a failure audit is attempted before raising. For eligible decisions, capacity is reserved first and the audit sink is called afterward.
- The verifier exposes the profile repository connection but has no transaction-context argument and does not itself wrap reservation plus audit in an explicit UoW. Caller-level composition may exist, but is not proven by this bounded source trace.
- The sink receives task/employee/scope, eligibility, reason codes, matched competencies/gaps and effort/remaining-capacity values. It does not receive a stable match-decision ID, qualification/experience/conflict references or a typed receipt/read-back contract.
- A sink exception after successful reservation may leave capacity reserved unless a caller-owned transaction or separately proven compensation path covers it. Do not claim rollback/compensation from this source alone.

**GAP-06/D04 disposition:** source identity is task + employee + scope only; no immutable decision ID. The metadata is more limited than a full HR profile but still contains competency/capacity information requiring purpose/minimization and access review. D05 classification remains UNCLASSIFIED.

### 12.4 AgentCapabilityMatchAuditSink — separate AI capability evidence and reservation boundary

- The agent verifier independently resolves principal to employee, checks active assignment, requires profile access at Group scope, binds profile principal reference, loads active task count and evaluates capability/tool/competency eligibility.
- Ineligible decisions and reservation failures are audited before raising. For eligible decisions, `reserve_task_slot` is called before the success audit. The verifier exposes the profile repository connection but has no transaction-context argument or explicit local UoW around slot reservation plus audit.
- The sink receives task/employee/scope, eligible flag, reason codes, missing capabilities, missing tool versions, competency gaps, active task count and maximum concurrency. It does not receive a stable match-decision ID or typed receipt/read-back.
- A sink exception after a successful slot reservation may leave the reservation in place unless a caller-owned transaction or separately proven compensation path covers it. This is a recovery question, not evidence that the reservation is rolled back.
- Keep this AI capability matching evidence separate from human TalentMatch and from AgentCapabilityProfile records. Similar method shape does not make their data, policy class or access boundary interchangeable.

**GAP-06/D04 disposition:** no stable decision identity, explicit transaction owner or typed durable acknowledgement is established. Capability/tool-version/concurrency metadata needs its own purpose/minimization review. D05 remains UNCLASSIFIED.

### 12.5 Cross-source matrix update

| Source | Source identity currently visible | Transaction / side-effect ordering | Audit acknowledgement | Current D05 status |
|---|---|---|---|---|
| OperationsRead | Caller correlation + operation/resource; no per-read event ID | Read assembly and audit call inside supplied transaction context; sink connection not checked | `None`; no typed receipt/read-back | NOT INCLUDED in EC-07 |
| EvaluationRun | Run ID + suite + action; one run ID spans lifecycle actions | Start audit → execute → repository create → completion audit; no shared UoW proven | `None`; no typed receipt/read-back | NOT INCLUDED in EC-07 |
| TalentMatch | Task + employee + Scope; no decision ID | Capacity reservation precedes eligible audit; no local UoW shown | `None`; no typed receipt/read-back | UNCLASSIFIED |
| AgentCapabilityMatch | Task + employee + Scope; no decision ID | Task-slot reservation precedes eligible audit; no local UoW shown | `None`; no typed receipt/read-back | UNCLASSIFIED |

**Implementation priority:** do not solve these four sources with one generic bridge. First obtain exact D05 disposition for the currently excluded/unclassified sources; then, only for any explicitly included action, define source-local identity, transaction owner, durable append receipt, exact read-back, UNKNOWN/quarantine and restart/compensation behavior. Any human/AI workforce metadata mapping also requires source-specific D04 review.

**Disposition:** these traces strengthen the source-specific matrix but do not close any GAP. OperationsRead/EvaluationRun remain excluded; TalentMatch/AgentCapabilityMatch remain unclassified; all four lack source-level proof of a durable typed sink acknowledgement. GAP-06/GAP-07, W1/#521 and DB2-L/#1358 remain OPEN.

## 13. Task Creation, Task Transition and Handoff — bounded current-main source trace

**Inspection baseline:** `main` at `2b32c719f2967dbb8f1e43b1a8dbb3a1e518e74e`; source files and focused tests inspected on 19 December 2026. This section records source behavior only and does not change D05 dispositions.

### 13.1 TaskCreationAuditSink

- Exact port: `TaskCreationAuditSink.record_task_created(...)->None` in `src/group_operating_systems/tasks/application.py`.
- The event carries trusted principal ID, employee ID, task ID, exact `Scope`, envelope correlation ID, task type and task type version. No explicit immutable audit-event ID, typed append receipt, exact read-back, or durable stream identifier is part of the port.
- The service validates trusted request context, requester/principal and creator/employee binding, task/envelope ID and scope equality, Draft/version-1/unassigned state, approved package binding and Foundation scope authorization before entering the supplied transaction context.
- Inside that context it creates the task, attaches the execution contract, then calls the sink. Constructor validation proves the task and contract repositories share a connection; it does not inspect or prove that the injected audit sink shares that connection or participates in the same commit.
- Focused tests use an in-memory fake sink and show sink failure rolls back task/contract writes under the test transaction. This is local fake-sink rollback evidence, not production sink durability, commit-then-lost-ack recovery, restart/read-back or configured composition.
- Candidate source identity `task_id` is not established as a unique immutable audit-event identity by the sink contract; a future source-local decision must define whether creation is one event per task and how retries/read-back are bound.
- D05 disposition remains **NOT INCLUDED in EC-07**. No task-creation action or wildcard is inferred.

### 13.2 TaskTransitionAuditSink

- Exact port: `TaskTransitionAuditSink.record_task_transition(...)->None` in `src/group_operating_systems/tasks/lifecycle_application.py`.
- The event carries principal/employee, task ID, exact scope, correlation ID, from/to status, resulting task version, reason and optional approval request reference. It has no separate event ID, typed receipt, exact read-back or durable stream identifier.
- The service resolves scope and authorizes before the transaction. Inside the supplied transaction it reloads the task, checks scope and expected version, loads/binds the execution contract, verifies output/approval prerequisites, performs assignee capacity reservation/release as applicable, saves the task, and then invokes the audit sink.
- Constructor checks task and contract repository connection identity and, when exposed, the assignee verifier connection. It does not check the sink connection. The ordering means the state transition and capacity operations are only atomic with audit if the injected sink actually participates in the same transaction; that is not established by the port or constructor.
- The focused test demonstrates fake-sink failure rolls back the lifecycle transition. It does not prove durable append, production wiring, transaction participation by a concrete sink, exact committed read-back or lost-ack recovery.
- `task_id + resulting version` is a plausible transition discriminator from source semantics, but the current sink contract does not declare it as immutable audit identity or define action-specific identity/recovery rules. Correlation remains contextual metadata.
- D05 disposition remains **NOT INCLUDED in EC-07**. No generic `task.*` action set is inferred.

### 13.3 HandoffAuditSink

- Exact port: `HandoffAuditSink.record_handoff_event(...)->None` in `src/group_operating_systems/tasks/handoffs.py`.
- The event carries principal/employee, handoff ID, exact scope, correlation ID, prior/target status, resulting version and reason. No explicit per-event ID, typed receipt, exact read-back or durable stream identifier is defined.
- Source status vocabulary is `proposed`, `accepted`, `rejected`, `cancelled`, and `escalated`. Creation emits proposed with no prior status; respond handles accepted/rejected; cancel and escalate have separate entrypoints. This is an observed finite source vocabulary, not a D05-approved action list.
- Creation writes the handoff then calls the sink inside the supplied transaction. Transition reloads/checks version and scope, validates relevant recipient/target conditions, saves the updated handoff, then calls the sink in the supplied transaction. The handoff, task and contract repositories are checked for shared connection; the audit sink connection is not checked.
- The SQLite handoff repository uses handoff ID as its primary key and a unique business idempotency key. Those identify the business record/request, not a separately declared immutable audit event for each lifecycle transition. The correlation ID is stored as record metadata and is not proven unique.
- Focused tests demonstrate fake-sink rollback for creation and acceptance. The acceptance test retries after a definite local rollback and asserts a single successful transition; it does not cover ambiguous commit-then-lost-ack, process restart, durable sink confirmation or same-identity recovery against a concrete sink.
- The record retains transition history with actor, time and reason, but that business-record history is not equivalent to a separately acknowledged audit stream or a complete cross-domain enumeration contract.
- D05 disposition remains **NOT INCLUDED in EC-07**. No blanket handoff/workflow action inclusion is inferred.

### 13.4 Cross-source GAP-06/GAP-07 disposition

| Source | Transaction observation | Identity/acknowledgement gap | Current D05 boundary |
|---|---|---|---|
| TaskCreation | Task + contract writes + sink call occur inside supplied UoW; only task/contract connection identity is checked. | No declared immutable audit event ID, typed receipt, exact read-back, concrete sink binding or lost-ack recovery. | NOT INCLUDED |
| TaskTransition | Task/capacity mutations + sink call occur inside supplied UoW; task/contract and exposed assignee connection checked, sink not checked. | No declared transition event ID, typed receipt, exact read-back, concrete sink binding or ambiguous-outcome recovery. | NOT INCLUDED |
| Handoff | Handoff state + sink call occur inside supplied UoW; handoff/task/contract connections checked, sink not checked. | Business handoff ID/idempotency key/correlation do not define per-transition audit identity; no typed receipt/read-back or ambiguous-outcome recovery. | NOT INCLUDED |

For all three sources, current code/tests provide bounded local transaction/fake-sink evidence only. They do not establish production composition, durable append, exact committed acknowledgement, source restart recovery, or GAP-07 complete-history enumeration. No source may be bridged into EC-07 without a separate exact D05 disposition. GAP-06 and GAP-07 remain OPEN.

## 14. WorkloadExchange / EC-01 candidate — issuer uncertainty and audit boundary

**Inspection baseline:** `main` at `2b32c719f2967dbb8f1e43b1a8dbb3a1e518e74e`; source blob `92ed9de35325c77d465102eb2a10577815f050ec`, focused test blob `416b6878577e18ea3fe50755d38eb03b5e9782e2`. This is a bounded source/test trace, not a new D05 decision.

### 14.1 Production reference exchange boundary

- `CloudRunWorkloadCredentialExchange.exchange()` verifies bootstrap claims, requires a credential replay identifier, consumes the replay marker, resolves an Owner-provisioned registration, and validates active state plus exact external/internal issuer and subject binding before calling the internal issuer.
- Pre-issuer failures attempt a `denied` audit record. If that append fails, the primary exchange error is preserved with a bounded diagnostic note.
- Issuer invocation is deliberately outside the denial-catching block. An issuer exception, malformed/empty result, or post-issue `issued` audit failure is not relabeled `denied`; issuance may already have committed and the outcome must remain uncertain.
- The production `InternalWorkloadCredentialIssuer.issue(...)` contract accepts issuer, subject, audience and lifetime only. The production `WorkloadExchangeAuditSink.record(...)` accepts outcome, internal subject and reason code only. Neither contract carries a stable issuance request ID, immutable claims fingerprint, issuer receipt, typed audit acknowledgement or status/read-back handle.
- The SQLite registration store is an identity-binding/status store, not an issuance ledger. The replay marker is consumed before issuer invocation and is not atomically linked to an issuance intent or issuer side effect. It therefore cannot prove whether an issuer committed when the response was lost.
- The exchange constructor checks that required collaborators are non-null, but does not prove a concrete durable audit sink, transaction participation, independent failure domain or production composition.

### 14.2 Focused tests and test-only choreography

The production-reference focused tests cover normal issuance, bootstrap replay rejection, inactive/unknown registration, issuer exception, malformed issuer result, post-issue audit failure and denial-audit failure preserving the primary error. They use fake collaborators and do not prove production durability.

The same test module defines an explicitly test-only idempotent issuer/coordinator with:
- stable request ID + immutable claims fingerprint;
- same-ID/different-fingerprint conflict;
- concurrent same-ID single creation;
- status values NOT_FOUND_AUTHORITATIVE, PENDING, ISSUED, OUTCOME_UNKNOWN and terminal states;
- commit-then-lost-response reconciliation using the same request;
- no create/retry while status is PENDING or OUTCOME_UNKNOWN, and no re-delivery for terminal states.

These tests demonstrate a useful *desired contract shape* only. The fake issuer, status operation, coordinator and request model are not imported by `src/`, are not wired to `CloudRunWorkloadCredentialExchange`, and do not establish production idempotency, issuer status authority, safe bearer recovery, audit acknowledgement or restart recovery at a real composition boundary.

### 14.3 GAP-06 / GAP-07 and D05 disposition

- GAP-06 remains unproven for this source: no production issuance-intent identity, immutable claim binding, issuer receipt/status lookup, durable audit sink, typed append acknowledgement, exact committed read-back or real lost-ack recovery.
- D01 UNKNOWN handling remains applicable: issuer timeout, malformed response after possible side effect, unavailable status and post-issue audit failure are not authoritative non-issuance. No blind fresh issuance or replacement identity is permitted; retain UNKNOWN/quarantine pending approved same-identity evidence and authorization.
- GAP-07: no complete-history enumeration contract for this source's exchange/audit outcomes was found in the inspected production boundary. The fake issuer's point status lookup is not a complete-history snapshot/cursor/high-water/count/root/terminal proof.
- D05 remains controlling: **WorkloadExchangeAuditSink is DEFERRED — candidate EC-01 only**. EC-01 class approval does not include this exact source/action automatically. Exact producer/action/actor/principal/scope/outcome/acknowledgement mapping and concrete sink evidence remain prerequisites. No inclusion or exclusion decision is made here.
- D04 minimization and D05 source mapping must be reviewed before defining any new claims fingerprint or additional audit metadata. Do not infer that a claims fingerprint or credential bearer belongs in the audit stream.

**Disposition:** candidate EC-01 remains deferred; GAP-06/GAP-07 remain OPEN. No issuer API, idempotency store, status endpoint, sink, event schema, credential/bearer storage, permission, provider, retry, replay, restore or production change is authorized.

## 15. Human Talent Profile vs Agent Capability Profile — separate unclassified sources

**Inspection baseline:** `main` at `2b32c719f2967dbb8f1e43b1a8dbb3a1e518e74e`; source blobs `826d8015e238a22014f975dfd3c834bb3babfc3b` (`hr/service.py`) and `9855622383a8646723cc5b56a3fe67db87760f4c` (`workforce/agent_service.py`), with focused tests `7c972529df1d7bbc6e8214a193c76c4f440ea908` and `48fc25bc60bd526b6a0245dac1103bc8ddb69046`. These are two distinct source families; neither is assigned an event class here.

### 15.1 Human Talent Profile

- Exact actions observed in the inspected service callsites: `profile_created`, `profile_updated`, `profile_read`, `profile_version_read`.
- The sink metadata includes actor principal/employee, target employee, Group ID, profile version and caller-supplied purpose. The profile contents are not passed to the sink in these callsites; focused read test explicitly asserts competencies are absent from audit metadata.
- Create/update authorize the trusted actor and verify target employee existence before entering the supplied transaction context. Inside it, repository create/save precedes the sink call. Read/version-read resolve scope and authorize before entering the context; repository retrieval precedes the sink call.
- The service requires a callable transaction-context factory and permission references, but does not validate that the injected sink shares the repository connection or participates in the transaction.
- Tests use an in-memory fake sink and SQLite connection. They cover successful create/update/read/version-read action sequence and authorization denial; the inspected focused tests do not prove sink-failure rollback, typed receipt, exact committed read-back, lost-ack recovery or configured durable composition.
- Profile version is a business revision, not a separately declared immutable audit event ID. Purpose is supplied by the caller and must be governed/validated at the owning policy boundary.

### 15.2 Agent Capability Profile

- Exact actions observed: `agent_capability_profile_created`, `agent_capability_profile_updated`, `agent_capability_profile_read`.
- The sink metadata includes actor principal/employee, target employee, Group ID, profile version and purpose. This is an AI workforce capability-profile source, not the human HR talent-profile source.
- Create/update verify the agent employee/principal binding and authorize before entering the supplied transaction context; repository create/save precedes the sink call. Read resolves scope and authorizes before context; repository retrieval precedes the sink call.
- The service requires a transaction-context factory and read/write permission references, but does not validate sink connection identity or transaction participation.
- Focused tests use a fake sink and SQLite connection; they cover successful create/update/read and authorization denial, not durable sink behavior, append receipts, exact read-back or ambiguous-outcome recovery.
- Profile version is not declared as a unique immutable audit-event identity; purpose is caller-supplied.

### 15.3 Cross-source comparison and policy boundary

| Dimension | Human Talent Profile | Agent Capability Profile |
|---|---|---|
| Source subject | Human employee talent record | Agent/AI workforce capability record |
| Exact observed actions | created, updated, read, version-read | created, updated, read |
| Actor/target metadata | Principal, employee actor, target employee, Group | Principal, employee actor, target employee, Group |
| Additional metadata | Version, purpose | Version, purpose |
| Local write/read ordering | Repository operation then sink inside supplied UoW | Repository operation then sink inside supplied UoW |
| Sink transaction proof | Not established by constructor | Not established by constructor |
| Stable audit event ID / typed receipt / exact read-back | Not present in inspected sink contract | Not present in inspected sink contract |
| D05 | UNCLASSIFIED | UNCLASSIFIED |

The sources must not be collapsed into one workforce event family. Their purpose, data subject, sensitivity, access rules and minimization requirements differ. Human talent records require explicit D04 consultation on personal-data purpose/access/lifecycle; AI capability records require a separate purpose and minimization review. The bounded tests' omission of profile contents from sink metadata is a useful minimization observation, not a complete D04 approval.

**Disposition:** both sources remain UNCLASSIFIED / D05 DECISION REQUIRED. No EC assignment, wildcard, witness mapping or cross-domain bridge is inferred. GAP-06 remains open for production sink composition, stable event identity, typed acknowledgement and UNKNOWN recovery; GAP-07 complete-history enumeration remains unproven. No code, schema, permission, retention or production change is authorized.


## 16. ReconciliationAuditSink — EC-09 service-level path versus terminal outbox

**Inspection baseline:** `main` at `2b32c719f2967dbb8f1e43b1a8dbb3a1e518e74e`; source blob `608bded9ccb50b0d9b3ea78f7d2d1f3483431232` (`src/tia/agents/reconciliation.py`), focused test blob `e6e0c09e9ed377e6355e2cd7e60a25867db8425b` (`tests/test_tia_reconciliation.py`). Existing D05 authority: `D05-W1-EC09-001`; this section makes no new policy decision.

### 16.1 Service-level producer and exact call boundaries

- `ReconciliationAuditSink` is an injected Protocol with `record(...)->None`. Its fields are actor role ID, optional reviewer role ID, exact `Scope`, case ID, action, outcome, correlation ID and optional evidence digest. The signature defines no immutable per-call event ID, typed append receipt, target event ID, exact read-back operation or durable stream identity.
- `inspect` validates exact Group/Company/Business scope, performs fresh inspect authorization, reads open cases, then requests `action="inspect"`, `outcome="completed"`. The case list is returned only after that sink call succeeds.
- `resolve` validates exact scope, actor and correlation, performs fresh resolve authorization, loads the case, enforces executor/reviewer and evidence-submitter separation, verifies typed provider evidence, and requests `outcome="decision_authorized"` before invoking the transaction port.
- If the transaction port raises, the service requests `transaction_failed_or_ambiguous` and then raises `ReconciliationPartialFailure`. If the transaction-port exception and this secondary sink append both fail, the current implementation allows the sink exception to escape rather than preserving the intended partial-failure wrapper.
- If the transaction port returns a partial/mismatched coordinated state, the service requests `partial_or_mismatched_state` before raising `ReconciliationPartialFailure`. If that secondary append fails, the sink exception likewise escapes.
- After a consistent coordinated result, the service requests the final `RESOLVED_SETTLED` or `RESOLVED_NOT_EXECUTED` outcome. Failure of this final append is wrapped as `ReconciliationPartialFailure` with an explicit inspect-before-retry message; the transaction may already have committed.
- Existing focused tests characterize these exception paths with in-memory fakes. They do not prove a production sink, append durability, independent failure domain, exact committed read-back or restart recovery.

### 16.2 Composition and actor/scope evidence

- A bounded current-main exact search for `TIAReconciliationService(` found test constructions in `tests/test_tia_reconciliation.py` and `tests/test_tia_sqlite_reconciliation.py`, plus documentation references; no production constructor/factory call was found in that search. The earlier bounded composition census likewise found no concrete production `ReconciliationAuditSink` implementation. This is a bounded evidence gap, not proof that no indirect or unsearched composition exists.
- The service passes role identifiers to the sink. A role ID is not, by itself, a verified Foundation principal or human employee identity. No production role-to-principal/worker resolver or configured trust binding was established by this inspection.
- The service supplies an exact typed Group/Company/Business `Scope`; that does not by itself prove that a concrete target adapter preserves the same scope or binds it to the trusted actor.
- The `None` return type cannot distinguish COMMITTED, REJECTED, CONFLICT or UNKNOWN, and does not let the service reconcile commit-then-lost-ack by immutable identity/content.

### 16.3 Keep the terminal outbox separate

- `SQLiteTIAReconciliationStore` writes the terminal reconciliation outbox row with the coordinated case/invocation/provider-usage transition. `ReconciliationOutboxRelay` maps that source outbox to the exact D05-approved terminal EC-09 action and acknowledges the source only after append or exact identity/content confirmation.
- That outbox/relay covers the terminal coordinated transition. It does not automatically carry the separate service-level `inspect`, `decision_authorized`, `transaction_failed_or_ambiguous` or `partial_or_mismatched_state` calls.
- Do not infer that a terminal outbox event makes the earlier service-level decision or failure records durable, nor that a Foundation terminal action allowlist includes those service-level action/outcome strings.

### 16.4 D05, GAP-06 and GAP-07 disposition

- D05-W1-EC09-001 §2 explicitly excludes injected `ReconciliationAuditSink` calls unless a concrete producer/adapter is identified and its exact mapping is verified. The approved EC-09 action list remains limited to the exact terminal provider-reconciliation, provider-usage and model-usage values already enumerated in that decision. No wildcard or service-level action inclusion is inferred.
- GAP-06 remains OPEN: no production composition, trusted actor resolver, approved service-level event mapping, stable source event identity, typed receipt, exact read-back, append-before-ack contract or same-identity UNKNOWN recovery is proven for this Protocol path.
- GAP-07 remains OPEN: no complete service-level reconciliation audit history enumeration with pinned snapshot/high-water, deterministic ordering, bound cursor, count/root and terminal completeness proof was found. The terminal outbox relay's point confirmation is not a full-history enumeration contract.
- D01 failure visibility and quarantine for secondary audit failure remain operationally unproven. The historical F-07 test design's primary-failure-preservation and separate-alert-channel requirements remain proposals pending the required D02 contract decision; this section does not silently turn them into accepted runtime policy.
- D04 minimization and source provenance requirements remain applicable. Do not add raw provider payloads, credentials or unapproved commercial fields to a future service-level event mapping.

**Disposition:** ReconciliationAuditSink remains an EC-09 service-level evidence gap, not an approved new event family. Keep the terminal outbox/relay and direct service Protocol as distinct paths. No runtime, sink, actor resolver, event schema, API, permission, provider, retention, retry/replay, deployment or production change is authorized. GAP-06/GAP-07, W1/#521 and DB2-L/#1358 remain OPEN.


## 17. TIAProviderUsageOverrunService — EC-09 approval-verification audit path

**Inspection baseline:** `main` at `2b32c719f2967dbb8f1e43b1a8dbb3a1e518e74e`; source blobs `ffbb23402ceeb6262575c8f842db86f955b1e46a` (`usage_overrun.py`), `38b875e4d14a734725ca5a4d079140af7bec61ab` (`runtime.py`), and `sqlite_usage_overrun.py`; focused tests `tests/test_tia_usage_overrun.py`. This is the separate Owner-approved usage-overrun workflow, not `TIAReconciliationService`.

### 17.1 Service calls and runtime factory boundary

- `TIAProviderUsageOverrunService.resolve` performs exact Group/Company/Business scope validation, capability authorization, case lookup, original-executor separation, live Owner approval verification and exact-case/amount/expiry binding checks before requesting the service-level audit call.
- Before settlement it calls the injected `audit_sink.record(...)` with `action="OWNER_APPROVED_USAGE_OVERRUN"`, `outcome="approval_verified"`, actor role, exact scope, case ID, correlation and approval evidence digest.
- If the transaction port raises, it attempts a second service-level call with `outcome="transaction_failed_or_ambiguous"`, then raises `UsageOverrunConflict`. If that secondary audit call fails, its exception can escape instead of the intended conflict wrapper. The source contains no typed append receipt or per-call immutable audit event ID.
- Unlike `TIAReconciliationService`, there is a named factory: `build_sqlite_tia_usage_overrun_service` constructs `TIAProviderUsageOverrunService`. It creates the Foundation Owner approval verifier/adapter, Foundation-backed overrun authorizer and `SQLiteTIAReconciliationStore`, then passes the caller-supplied `audit_sink` through unchanged. The factory does not create or validate a concrete service-level Foundation audit sink.
- Bounded exact search found the factory definition and its test callsites in `tests/test_tia_usage_overrun.py`; no separate production callsite was found by that search. The factory test passes an in-memory `Audit()` fake. A callable reference factory is not proof of an activated or deployed production composition.

### 17.2 Terminal settlement event is a separate durable source-outbox path

- `SQLiteTIAUsageOverrunStore.settle_overrun` revalidates the exact live Foundation Owner approval inside the settlement transaction, validates the original invocation and usage reservation, applies compare-and-set updates to usage, invocation and overrun case, and inserts a terminal reconciliation outbox row before commit.
- The terminal outbox row uses a deterministic event ID derived from case ID, terminal action and approval evidence digest; it is committed in the same SQLite transaction as the coordinated state changes.
- The existing reconciliation relay maps the terminal `OWNER_APPROVED_USAGE_OVERRUN / RESOLVED_SETTLED` source row to the exact Foundation action `tia.provider_reconciliation.owner_approved_usage_overrun` and acknowledges the source row only after append or exact event confirmation.
- This terminal outbox does not contain the preceding service-level `approval_verified` call or a possible `transaction_failed_or_ambiguous` diagnostic. Do not infer that the terminal record covers those calls.
- The reference factory requires the Foundation repository, TIA invocation ledger, usage guard and reconciliation store to use the same SQLite connection for the tested path. That proves a bounded local transaction relationship in the reference composition, not independent durability or separate administrative/failure domains.

### 17.3 Test evidence and limits

- Focused tests cover successful Owner-approved settlement, exact approval/expiry and executor-denial cases, same-approval settlement idempotency, Foundation verifier/adapter binding, same-connection runtime factory composition, rejection of a separate Foundation database, approval revocation before settlement and rollback on a simulated BaseException.
- The success test observes one `approval_verified` call on an in-memory fake and two pending terminal outbox records; it does not exercise a concrete service-level audit adapter.
- The bounded focused test search did not identify a dedicated service-level audit-sink failure matrix for `approval_verified` failure or the combined transaction-failure + secondary-audit-failure case. This absence is limited to the inspected test file/search, not a claim about every test in the repository.
- No test evidence here proves production sink wiring, trusted actor resolution for the service-level audit call, durable append receipt, exact read-back, commit-then-lost-ack recovery or complete audit history.

### 17.4 D05 and GAP-06/GAP-07 disposition

- D05-W1-EC09-001 §2 explicitly excludes the injected `TIAProviderUsageOverrunService.audit_sink` calls unless a concrete producer/adapter and exact mapping are identified and verified. The Owner approval artifact and its approval/revocation lifecycle remain EC-03; the terminal settlement outcome remains the exact EC-09 action. Do not classify `approval_verified` or `transaction_failed_or_ambiguous` as additional Foundation actions.
- GAP-06 remains OPEN for the direct service path: caller-supplied sink only, no proven production adapter, no immutable per-call identity, typed acknowledgement, exact read-back or same-identity UNKNOWN recovery.
- GAP-07 remains OPEN: terminal outbox point delivery/confirmation is not a complete enumeration contract for the service-level approval/failure audit calls.
- D01 handling of audit-sink failure after possible settlement remains UNKNOWN/NOT_PROVABLE without an accepted service-level append contract and operational recovery path. D04 minimization and exact Owner approval provenance remain separate constraints.

**Disposition:** the usage-overrun runtime factory is a bounded reference composition for the Owner approval verifier and SQLite settlement store, but its service-level audit sink remains caller-injected and unproven. Keep EC-03 approval artifacts, direct service-level audit calls and terminal EC-09 settlement outbox events distinct. No audit adapter, policy extension, runtime behavior, schema, API, permission, credential, provider, spending, retention, deployment or production activation is authorized. GAP-06/GAP-07, W1/#521 and DB2-L/#1358 remain OPEN.


## 18. Consolidated 11-port GAP-06/GAP-07 disposition matrix

**Purpose:** consolidate the bounded source traces in §§3–10 and §§13–17 into a single review index. This matrix does not replace the source-specific evidence, amend D05, or claim complete repository-wide composition discovery. The controlling policy boundary remains D05-W1-SOURCE-PORT-002.

| Injected port / source | D05 disposition | GAP-06 source-to-target proof status | GAP-07 history status | Primary unresolved proof / next gate |
|---|---|---|---|---|
| TaskOutputAuditSink | INCLUDED only for five exact EC-07 actions | NOT_PROVABLE for production sink composition, immutable event identity, typed receipt, exact read-back and lost-ack recovery; fake-sink rollback evidence only | No complete per-action audit history contract; aggregate review-queue read has no deterministic result manifest | D02 exact producer mapping and production composition; D04 review of rejection reason and digest linkage; Architecture/Security transaction and sink-boundary review |
| WorkloadExchangeAuditSink | DEFERRED — candidate EC-01 only | OPEN: production issuer intent/receipt/status and audit append are not atomically bound; pre-issuer replay consumption differs from possible post-issuer side effect; no production same-identity recovery | OPEN: point status lookup/fake coordinator does not provide snapshot, high-water, cursor, count/root or terminal proof | D05 exact candidate decision; D02 issuer/audit identity contract; D01 UNKNOWN quarantine and same-ID resolution; D04 fingerprint/minimization review |
| TaskCreationAuditSink | NOT INCLUDED in EC-07 | OPEN: sink connection not checked against task/contract UoW; no immutable audit event ID, typed receipt or exact read-back; tests use fake sink | OPEN: no complete task-creation audit enumeration contract | Explicit D05 extension decision before any witness schedule; D02 transaction and source identity proof |
| TaskTransitionAuditSink | NOT INCLUDED in EC-07 | OPEN: task/capacity UoW does not prove sink participation; task/version is only a candidate discriminator, not a declared event ID; no typed receipt/read-back | OPEN: no complete transition history enumeration contract | Explicit D05 action schedule; D02 per-transition identity and append semantics |
| HandoffAuditSink | NOT INCLUDED in EC-07 | OPEN: sink connection not checked; business handoff ID/idempotency/correlation is not per-transition audit identity; fake-sink rollback is limited | OPEN: business handoff state/history is not a complete independently enumerable audit stream | Explicit D05 action schedule; D02 transition identity and retry/lost-ack evidence |
| OperationsReadAuditSink | NOT INCLUDED in EC-07 | OPEN: sink is called before successful response in supplied transaction, but sink transaction/connection is unverified; no per-read event ID, typed receipt or deterministic result manifest | OPEN: aggregate resource/count is not a complete read-history enumeration | Explicit D05 read-action decision; D02 stable per-read identity and manifest/completeness |
| EvaluationRunAuditSink | NOT INCLUDED in EC-07 | OPEN: no shared UoW; start/completion calls straddle execution and repository persistence; run ID spans lifecycle actions but is not a per-action event ID; no typed receipt/read-back | OPEN: no complete lifecycle event enumeration contract | Explicit D05 decision; D02 start/completion/partial-failure transaction and recovery model |
| TalentProfileAuditSink | UNCLASSIFIED | OPEN: repository and sink shared transaction/connection is not proven; fake tests do not prove durable append, receipt/read-back or lost-ack | OPEN: no complete human-profile audit history contract | Explicit D05 class/action decision with D04 human personal-data purpose, minimization and lifecycle review |
| AgentCapabilityProfileAuditSink | UNCLASSIFIED | OPEN: repository and sink shared transaction/connection is not proven; profile version is not declared immutable event identity | OPEN: no complete agent-capability profile audit history contract | Explicit D05 class/action decision; separate D04 purpose/minimization review; do not merge with human talent |
| TalentMatchAuditSink | UNCLASSIFIED | OPEN: successful capacity reservation precedes sink call; no local UoW/typed receipt/read-back; sink failure may leave reservation unless caller transaction/compensation is proven | OPEN: no complete match-decision enumeration contract | Explicit D05 decision and D04 review of matching/competency metadata; D02 reservation+audit atomicity and decision identity |
| AgentCapabilityMatchAuditSink | UNCLASSIFIED | OPEN: successful slot reservation precedes sink call; no local UoW/typed receipt/read-back; sink failure may leave reserved slot | OPEN: no complete capability-match enumeration contract | Explicit D05 decision; D04 minimization of capability/tool/competency data; D02 slot+audit atomicity and decision identity |

### 18.1 Cross-cutting evidence rules

1. **Policy inclusion is not technical conformance.** The five Task Output actions are the only included row within this 11-port decision; their production sink and durability remain NOT_PROVABLE. Workload Exchange remains deferred; five other operational ports remain not included; four workforce/talent ports remain unclassified. No wildcard is implied.
2. **An injected Protocol is not a configured producer.** A callsite, fake sink, factory definition or test composition alone does not establish deployed wiring, trusted actor binding, exact scope preservation, independent durability or operational ownership.
3. **A local transaction is not automatically an audit transaction.** Shared connection checks among business repositories do not prove the injected sink participates in the same UoW. Where a source has a transactional outbox, preserve that source outbox as a distinct evidence object; do not infer it covers adjacent direct service-level calls.
4. **An exact-event lookup is not complete enumeration.** FOUND_EXACT / FOUND_CONFLICT / NOT_FOUND_COMPLETE / UNKNOWN_INCOMPLETE are point-recovery outcomes. GAP-07 additionally requires a pinned retained-range snapshot/high-water, deterministic total order, authenticated scope-bound cursor, page/total counts, ordered digest/root, terminal completeness proof, and expiry/restart behavior.
5. **UNKNOWN is not absence.** Missing rows, empty filtered reads, skipped workflows, unconfigured composition and unavailable read-back cannot be promoted to CONFIRMED_GAP or NOT_FOUND_COMPLETE. Preserve UNKNOWN / PARTIAL / NOT_PROVABLE and quarantine under D01 where applicable.
6. **No common envelope or cross-store witness bridge is assumed.** Foundation AuditEvent, Group Tool witness, TIA source outboxes, WorkloadExchange and SecretAccessAuditEvent remain separate evidence models and failure domains. Exact D05 producer/action eligibility must precede any source-to-witness mapping.

### 18.2 Separate EC-09 paths — do not fold into the 11-port matrix

- The three EC-09 terminal source outboxes (provider reconciliation/overrun, provider usage and model usage) are separate from the 11 injected Protocol ports. Their bounded source/relay behaviors and D05 exact action schedule remain governed by D05-W1-EC09-001 and applicable source-specific addenda. Relay point confirmation does not establish full-history enumeration or independent production durability.
- Direct `ReconciliationAuditSink` and `TIAProviderUsageOverrunService.audit_sink` calls are service-level Protocol paths explicitly excluded by D05-W1-EC09-001 §2 unless a concrete producer/adapter and exact mapping are separately identified and verified. The terminal EC-09 outbox does not cover `inspect`, `decision_authorized`, `approval_verified`, or secondary failure diagnostics.
- The PostgreSQL model-usage relay's source-row mapping reuses the exact EC-09 class/action decision under D05-W1-ROW-002. FND-079 has bounded source-specific decisions D04-W1-EC09-003, D02-W1-EC09-004 and D01-W1-EC09-003, plus internal Architecture/Security challenges ARCHSEC-W1-EC09-003/004; its bounded runtime implementation is merged via PR #1424 and later exact-head PostgreSQL transport/recovery evidence is recorded in the DB2-L reconciliation. These decisions do not close global D02 R1/R2/R3/R5, do not provide independent failure-domain/backup/restore proof, and do not authorize a quarantine release/reconciliation capability or production activation. See §19.

### 18.3 Consolidated disposition and dependency order

- **D05 first:** retain the existing exact 11-port classifications. Any unclassified or excluded source requires an explicit versioned producer/action decision before witness eligibility or Foundation mapping. No current source trace changes D05.
- **D02 next:** turn each eligible source into a source-specific contract with stable event identity, trusted actor/target, exact scope, transaction owner, immutable content/canonicalization, typed append receipt, exact read-back, acknowledgement ordering and UNKNOWN recovery. For GAP-07 define source-specific complete enumeration with retained range, snapshot/high-water, cursor, deterministic ordering, counts/root and terminal proof.
- **Architecture/Security:** review actual composition, trust boundaries, transaction/failure domains, receipt validation, conflict handling, and read-only enumeration semantics.
- **D01:** only after the contract is accepted, define operational ownership, monitoring, quarantine, escalation and same-identity recovery; existing operational rule remains draft where alerting/ownership/restore evidence is absent.
- **D04:** review each source's provenance, minimization, sensitivity and lifecycle separately. No retention, legal hold, deletion, archive or export values are inferred.
- **Owner gate:** material architecture/scope, credentials, providers/spend, permission widening, retention/legal hold/deletion, restore, deployment and production activation remain reserved.

**Overall status:** the 11-port source inventory is now consolidated for review, but GAP-06 and GAP-07 remain OPEN. D02 remains a proposal, W1/#521 remains OPEN/BLOCKING, DB2-L/#1358 remains OPEN, and no runtime, schema, API, permission, provider, credential, retention, deployment or production change is authorized.


## 19. FND-079 decision/runtime reconciliation — correct source-specific status

This section supersedes the stale statement in §18.2 that FND-079 source-specific D01/D02/D04/Architecture-Security review remains open. The distinction is between **bounded source-specific decisions and reference/runtime evidence already accepted**, versus **global W1/DB2-L, independent durability and quarantine-resolution gates still open**.

### 19.1 Accepted source-specific decisions and exact boundary

- **D05-W1-ROW-002:** FND-079 is the PostgreSQL model-usage producer row under the existing EC-09 finite action/outcome schedule. The exact mapped pairs are:
  - `reservation_created` → `tia.model_usage.reservation_created` / `RESERVED`;
  - `released_before_invocation` → `tia.model_usage.released_before_invocation` / `RELEASED`;
  - `invocation_counted` → `tia.model_usage.invocation_counted` / `COUNTED`;
  - `invocation_outcome_uncertain` → `tia.model_usage.invocation_outcome_uncertain` / `OUTCOME_UNCERTAIN`.
  D05 classifies `invocation_counted` and `invocation_outcome_uncertain` as WITNESS_REQUIRED; `reservation_created` and `released_before_invocation` as FOUNDATION_ONLY; all other values remain UNKNOWN. This is a finite source-row mapping, not a wildcard.
- **D04-W1-EC09-003 — ACCEPT-WITH-BOUNDS:** canonical compact JSON reason schema `tia.model_usage.audit.v1` and the existing reference-only field allowlist. Prompts, model inputs/outputs, token counts, costs, provider payloads, raw exceptions, secrets, `details_json` and unrestricted free text remain prohibited. No new source fields, hashing policy, retention/export/deletion values or historical rewrite were approved.
- **D02-W1-EC09-004 — ACCEPT-WITH-BOUNDS:** source-specific PostgreSQL append/read-back/recovery contract: transaction-owner append-once; typed COMMITTED/REJECTED/UNKNOWN/CONFLICT receipt; canonical immutable-event fingerprint; authoritative exact unique-index event-ID lookup; frozen actor and immutable source preimage; source ACK only after COMMITTED; same-ID recovery after destination commit/source ACK loss. Active caller-owned Foundation transaction returns UNKNOWN/NOT_OWNED without mutation. This does not close global D02 R1/R2/R3/R5.
- **D01-W1-EC09-003 — ACCEPT-WITH-BOUNDS:** exact source-row UNKNOWN/conflict/deterministic-rejection hold/quarantine; preserve original identity/actor/scope/preimage; exclude held rows from ordinary scheduling; no blind retry, replay, overwrite or automatic release; no incident/notification API or operator staffing claim.
- **ARCHSEC-W1-EC09-003/004 — REVIEWED-WITH-CONDITIONS:** bounded internal source-level/design challenges. These are internal decision-surrogate reviews, not third-party certification or independent assurance.

### 19.2 Runtime implementation already merged

PR #1424 merged as `a9996be7dc1efc215774ee992ee12eb854081961`, with exact tested head `dd864affe2d4d603a9b58baffcf5682d8fd406bf`. Its bounded implementation includes:
- Foundation `AuditAppendReceipt` / `AuditAppendStatus` and typed exact-event lookup;
- PostgreSQL append-once ownership of the outer transaction, refusing active caller-owned transaction without mutation;
- exact immutable event comparison and same-ID conflict detection;
- FND-079 source migration adding terminal `QUARANTINED`, closed hold codes and `held_at`;
- immutable source preimage, one-time frozen actor, append-only source outbox and terminal-state guards;
- source ACK only after exact COMMITTED/FOUND_EXACT confirmation;
- UNKNOWN, incomplete lookup, conflict and deterministic pre-write rejection durably quarantined;
- ordinary pending selection excludes held rows; direct relay against a held ID fails closed;
- read-only quarantine listing/counts; no release/replay/repair/incident/notification path.

The exact tested head's documented checks included Foundation Audit Contract, TIA Agent Runtime, PostgreSQL Persistence Conformance, Final Enterprise Batch, D05 AST Census and Project Activity Ledger. This historical exact-head result is not a fresh run on the current PR #1718 head.

### 19.3 Later DB2-L transport/recovery evidence

The current-main DB2-L reconciliation records further bounded evidence:
- PR #1539: PostgreSQL conformance with the real `PostgreSQLModelUsageAuditOutboxRelay` and `PostgreSQLFoundationAuditStore` on separate psycopg connections and an isolated Foundation schema. Both connections were still in the same disposable PostgreSQL database; no independent failure-domain claim.
- PR #1544: deterministic post-commit acknowledgement fault followed by exact-primary confirmation.
- PR #1555: real TCP loss of the Foundation COMMIT acknowledgement; the original client returns UNKNOWN and source becomes quarantined; a fresh primary connection confirms the exact Foundation event. The held row is not silently released by later confirmation.
- PR #1542 and #1552: source ACK failure/reconstructed relay and hard process exit after Foundation COMMIT but before source ACK, recovering with the same event ID.
- PR #1557: real TCP loss after source-ACK COMMIT; fresh connections confirm DELIVERED and one exact Foundation event, with no duplicate append.
- The DB2-L reconciliation records PostgreSQL 17 conformance at 501 passed for PR #1555 and 502 passed for PR #1557, plus successful Final Enterprise Batch on those exact heads. These are historical bounded tests, not current PR #1718 checks or production operation.

### 19.4 Still open — do not overstate the bounded implementation

1. **Quarantine resolution:** held rows have no approved release/reconciliation endpoint. They remain terminal/read-only. A future capability requires a separate reviewed authority, authoritative-primary exact ID/content lookup, exact outcome classification, preserved original hold evidence, exact-scope operator authorization, durable resolution record, idempotent compare-and-set, race/repeat/unavailable tests and no general-purpose bypass. Do not manually update held rows.
2. **Independent durability:** separate psycopg connections and schemas in one disposable database do not prove independent administration/failure domains, external witness, replication, backup/restore, server crash or power-loss durability.
3. **Global D02:** R1/R2/R3/R5 remain open for other producer classes/ports. FND-079's source-specific contract does not establish a platform-wide transaction owner, typed append receipt or complete enumeration API for every producer.
4. **GAP-07:** exact-event lookup is point confirmation, not complete history enumeration. No source-history snapshot/high-water/cursor/count/root/terminal completeness contract follows from this relay.
5. **DB2-L:** PostgreSQL adapters exist, but #1358 acceptance still requires complete Agent/Runtime direct-consumer and indirect composition inventory, migration disposition for each store, cross-store participant matrix and exact failure/recovery conformance. PR #1539/1542/1552/1555/1557 prove bounded model-usage cases only. Agent/Runtime migration remains excluded from the W1 business migration plan; no runtime production composition/cutover.
6. **Operations:** no operator staffing, incident/notification integration, SLA/severity, RTO/RPO, restore authority or production activation is inferred.

**Corrected disposition:** FND-079's exact source-specific D01/D02/D04/D05 and internal Architecture/Security bounded decisions are recorded and its PostgreSQL relay/hold implementation is merged and tested. Its quarantine release remains intentionally absent; independent durability and complete history remain unproven; global W1/#521, DB2-L/#1358 and production gates remain OPEN. No new implementation or policy change is authorized by this reconciliation.


## 20. PostgreSQL Foundation workload-authentication boundary — corrected DB2-L source status

This section supersedes the narrower statements in §7.8 of `TIA_DB2L_CURRENT_MAIN_RECONCILIATION_2026-12-15.md` that the PostgreSQL Foundation workload-authentication/session application boundary was wholly unimplemented. Current `main` contains a bounded FoundationApplication path and PostgreSQL integration coverage for this lifecycle. This correction does **not** establish production TIA Agent/Runtime composition or close #1358.

### 20.1 Current source composition

- `PostgreSQLFoundationWorkforceRepository` constructs `PostgreSQLIdentityBindingStore` and `PostgreSQLIdentitySessionStore` over its caller-managed psycopg connection. It deliberately leaves `workload_replay_store = None`.
- `FoundationApplication` recognizes a non-SQLite psycopg repository connection. If no replay store was injected or exposed by the repository, it constructs `PostgreSQLWorkloadCredentialReplayStore` over that same connection. It requires the connection to be idle before this composition and commits the replay table's one-time initialization boundary.
- With workload verifier, issuer and audience configured, `FoundationApplication` builds the existing `WorkloadIdentityBoundary` over those PostgreSQL identity-binding and replay participants. Its public operations include `authenticate_virtual_agent`, `check_scope_access_as` and `revoke_current_session_as`, satisfying the structural methods expected by `FoundationWorkloadAuthorizationPort`.
- This is a bounded Foundation application/service path, not a production TIA runtime composition root. The tested path does not construct `FoundationAgentCapabilityAuthorizer`, bind a live credential provider, or demonstrate an activated worker/API host.

### 20.2 Existing PostgreSQL test evidence

The current-main `tests/test_postgres_foundation_workforce_repository.py` contains:
- `test_foundation_application_composes_postgres_identity_and_replay_participants`: checks PostgreSQL binding/session/replay adapter selection and identity/session store reuse from the repository.
- `test_foundation_application_authenticates_authorizes_and_revokes_on_postgres`: uses a synthetic verifier and seeded identity/binding/assignment/permission. It authenticates the exact virtual agent and scope, checks standalone scoped authorization, revokes the temporary session, verifies the session is inactive and the expected authentication/permission/revocation actions exist, then verifies the revoked session cannot be resumed.
- `test_foundation_application_rejects_postgres_composition_inside_caller_transaction`: rejects composition while the psycopg connection is already in a caller-owned transaction.

The separate `tests/test_foundation_postgres_workload_replay.py` covers six replay-store cases: exact identity consumed once; expiry cleanup; refusal inside caller-owned transaction; schema initialization joining caller transaction; cleanup failure rollback; and concurrent same-credential consumption exactly once. These are disposable PostgreSQL tests, not live identity-provider or production credential evidence.

### 20.3 Newly identified transaction-ownership defect and bounded correction

The original integration test explicitly called `self.connection.commit()` after `authenticate_virtual_agent()` to close the authentication transaction. Source tracing identifies why: `AuthenticationBoundary.authenticate()` resolves the external binding through `PostgreSQLIdentityBindingStore.get()`; its plain psycopg SELECT opened an implicit transaction before `FoundationApplication` entered the session+audit transaction. The latter therefore nested under the already-active transaction, leaving the final commit to the caller.

PR #1719 addresses this narrow defect:
- standalone `PostgreSQLIdentityBindingStore.get()` now opens/closes its own read transaction when the connection is idle;
- when a caller transaction is already active, the read participates without committing or rolling it back;
- the PostgreSQL auth integration test now requires the connection to be idle on return and uses a fresh connection to verify the session and success audit are already visible without caller-side commit;
- a second regression verifies that the binding read preserves a caller-owned transaction.

PR #1719 was merged as `71a39e555bb3cc55113163a187eaf6976ca6d067`. Exact-head validation on `f98b0f590b3d0451ef84b26e091371504629e6eb` completed:
- TIA PostgreSQL Persistence Conformance run `50425915429`: SUCCESS — **538 passed in 16.27s**.
- TIA DB2-L AST Census run `50425915458`: SUCCESS.
- W1 D05 AST Audit Producer Census run `50425915452`: SUCCESS.
- Push Activity Ledger `50425910062` and pull-request Activity Ledger `50425915413` / `50425926056`: SUCCESS.
- Final Enterprise Batch Acceptance Tests run `50425915387`: SKIPPED; no enterprise batch pass is claimed.

The exact PostgreSQL run includes both new regressions and the broader persistence suite. These results are bounded exact-head CI evidence; PR #1719 is merged; this does not establish W1/DB2-L acceptance or production composition.

### 20.4 Remaining DB2-L and W1 limits

1. The replay table is initialized through the shared checksummed PostgreSQL migration runner under component `group_foundation.workload_credential_replays`, version 1. PR #1720 merged this bounded migration implementation and exact schema verification (four columns, composite primary key, row invariants and no non-internal triggers); exact-head PostgreSQL conformance passed 542 tests. The runner owns the apply transaction; FoundationApplication no longer adds a redundant commit. No production schema migration/cutover was run.
2. Replay consumption is a deliberately separate adapter-owned committed transaction before binding/assignment validation and before session+audit creation. Preserve this ordering; do not imply one atomic transaction spans credential replay, identity resolution, session/audit, permission checks and revocation.
3. The integrated authentication test uses a synthetic verifier. It does not establish a production issuer, credential provider/custody, key rotation, attestation, live credential issuance or external secret integration.
4. PR #1723 merged as `aa641fc7fed446a3f6c39ca001d9af4f2994a4f5` adds disposable PostgreSQL integration tests for unmapped subjects, inactive bindings, role/assignment mismatch, human-workforce bindings presented as virtual agents, and success-audit append failure. Exact-head PostgreSQL conformance passed 547 tests in 16.49s. PR #1726 merged as `c0aef8a1e1fa64aa0d31c11c5a47e554573e05cb` adds a commit-ack-loss characterization: session+success-audit commit, caller receives an error before context/session ID return, replay marker remains consumed and blind retry is denied. Its exact-head PostgreSQL conformance passed 548 tests in 17.68s, and Final Enterprise Batch/D01-D09 passed. These are bounded denial/atomicity/UNKNOWN characterization tests, not recovery. They do not establish every invalid issuer/audience/identity/assignment case, denial-audit append-failure handling, typed UNKNOWN, same-identity status/read-back resolution or process-loss recovery.
5. The test manually invokes FoundationApplication methods. It does not instantiate or prove production wiring of `FoundationAgentCapabilityAuthorizer`, the TIA model-usage actor resolver, provider-usage-overrun authorizer, all 38 injected authorizer ports, TIA worker/API factories, or a PostgreSQL Agent/Runtime root.
6. This Foundation auth/session path does not supply GAP-07 complete audit history enumeration, independent witness durability, cross-database atomicity, independent Foundation/TIA failure domains, backup/restore proof, or W1/#521 acceptance.

**Corrected disposition:** PostgreSQL Foundation identity binding, session, workload replay and a bounded FoundationApplication authenticate/check/revoke path exist, with disposable PostgreSQL integration tests. PR #1720 resolved replay schema migration ownership through the shared checksummed runner. PR #1723 added a bounded PostgreSQL denial/rollback matrix; PR #1726 characterized the commit-ack-loss UNKNOWN case and confirmed that blind retry is denied. The old statement that the application boundary is wholly absent is stale. Remaining gaps are explicit typed UNKNOWN and same-identity recovery/status lookup (including process loss), TIA authorizer/runtime production composition and all remaining #1358 cross-store/operational acceptance. W1/#521, DB2-L/#1358 and production/#455 remain OPEN/GATED. No production activation, credential, permission, schema deployment or cutover is authorized.


## 21. Workload-auth denial-audit append failure — D01 evidence update (19 December 2026)

PR #1730 merged as `c3f258be1adf196cbd7d599a49f00f155504483b` adds a disposable PostgreSQL test that injects failure into the denial audit for an unmapped workload subject.

Observed exact path:
1. Synthetic credential verification succeeds and the PostgreSQL replay marker commits in its separate replay-store transaction.
2. Foundation workforce lookup rejects the unmapped subject.
3. `authenticate_virtual_agent()` attempts to append `identity.workload.authentication.failure` through `_append_audit_in_transaction`.
4. A PostgreSQL trigger rejects the audit insert. The database exception escapes instead of the intended `AccessDeniedError`.
5. The denial-audit transaction rolls back; no denial audit and no session exist. The earlier replay marker remains committed and the connection returns idle.

Exact-head PostgreSQL Persistence Conformance passed **549 tests in 26.88s** (run `50430750776`); TIA DB2-L AST Census (`50430750773`) and Project Activity Ledger (`50430750802`) passed. Final Enterprise Batch (`50430750840`) was skipped.

This is test-only characterization, not a production fix. The test covers only the unmapped-subject authentication-failure branch. Principal-denied and assignment-denied branches also call the same helper but are not separately failure-injected here. The finding does not define a new normative audit policy or authorize changing exception mapping.

**D01 disposition:** denial-audit failure can suppress the intended domain denial and leave the caller with a raw sink error while replay remains consumed. No session is created, so the path remains fail-closed for access; however, denial evidence is absent and caller outcome is not typed/recoverable. Explicit UNKNOWN/status resolution, same-identity recovery, process-loss handling, and operational quarantine/escalation remain open. No blind retry or replacement identity.

No production code/schema/API/permission/credential/provider/runtime/retention/deployment change. D01, GAP-06/GAP-07, W1/#521 and DB2-L/#1358 remain OPEN/GATED.


## 22. Complete observed workload-auth denial-audit failure injection matrix — 19 December 2026

PR #1732 merged as `39d3913303385656d257305cb3203491ce725318`, extending PR #1730's PostgreSQL failure characterization. Test-only injection now covers each of the three denial-audit branches in `FoundationApplication.authenticate_virtual_agent()`:

| Branch | Action | Characterized result |
|---|---|---|
| Credential verification/replay rejection or unmapped subject | `identity.workload.authentication.failure` | PR #1730: raw database sink exception escapes; replay remains consumed; no denial audit/session. |
| Invalid/inactive/non-virtual principal | `identity.workload.authentication.denied` | PR #1732: raw database sink exception escapes; replay remains consumed; no denial audit/session. |
| Missing active role/scope assignment | `identity.workload.assignment.denied` | PR #1732: raw database sink exception escapes; replay remains consumed; no denial audit/session. |

Exact-head PostgreSQL conformance on PR #1732: **550 passed in 27.14s** (run `50431139805`); TIA DB2-L AST (`50431139796`) and Project Activity Ledger (`50431139777`) succeeded. Final Enterprise Batch (`50431139791`) was skipped for this PR. Separately, PR #1731's exact-head Final Enterprise Batch passed 1,055 D01-D09/shared enterprise tests; that result is not a substitute for the PostgreSQL persistence run.

**Disposition:** all three observed denial audit append paths have bounded failure-injection tests, but production exception mapping and recovery are unchanged. The failure remains fail-closed for session issuance, while denial evidence is missing and the caller sees a persistence exception. No typed UNKNOWN, status/read-back recovery, process-loss recovery, quarantine workflow, or safe retry/reconciliation mechanism has been implemented. D01 is not closed; no production changes or new authorization are implied.


**Cause-coverage precision:** PR #1730 exercises the application-level `AuthenticationError` catch using a valid synthetic credential with an unmapped subject. It does not individually failure-inject verifier exceptions, malformed claims, issuer/audience mismatch, expiry/not-before/lifetime rejection, duplicate replay, or missing credential. The source routes these through the same application catch block, but the distinct validation causes are not individually covered by this failure-injection test.


## 23. Expanded workload-credential validation failure injection — D01 update (19 December 2026)

PR #1734 (`6981ddace696db68e3495be43fe65c5a08c99fad`) and PR #1735 (`a11ab03adade0d5a5fea3ba175ca06d133d827f2`) extend the PostgreSQL denial-audit failure test for the application-level `AuthenticationError` path.

The combined test matrix now injects failure of `identity.workload.authentication.failure` for:
- Verifier exception and malformed claims.
- Issuer mismatch and audience mismatch.
- Expired credential, future `issued_at`, future `not_before`, and excessive lifetime.
- Missing credential ID and missing credential.
- Duplicate replay.
- Valid synthetic claims for an unmapped subject (PR #1730).

For each scenario, the audit trigger forces the sink exception to escape. No denial event or session is persisted. Replay-state assertions distinguish the causes: invalid/missing claims do not create a marker; duplicate replay leaves its pre-existing marker exactly once; unmapped-subject resolution happens after marker consumption, so that marker remains.

Exact-head results:
- PR #1734: PostgreSQL persistence conformance 551 passed in 16.39s; D01-D09/shared-enterprise batch passed 1,055 tests.
- PR #1735: PostgreSQL persistence conformance 551 passed in 25.75s; DB2-L AST and Activity Ledger succeeded; enterprise batch skipped.

Together with PR #1732, this also covers the separate principal-denied and assignment-denied audit actions. The matrix is bounded to the observed FoundationApplication paths and synthetic verifier; it does not prove a live credential provider or production TIA runtime composition.

**D01 remains open:** no production exception mapping change, typed UNKNOWN, durable quarantine/incident record, same-identity status/read-back recovery, process-loss recovery or approved retry/reconciliation capability was added. No blind replay or replacement credential identity is allowed. No production code/schema/API/permission/credential/provider/runtime/retention/deployment change.


## 24. Foundation workload-auth denial producers — source identity, typed receipt and recovery gap

Current-main source inspection of `FoundationApplication.authenticate_virtual_agent()` identifies three denial producers: credential-verification/replay/binding failure (`identity.workload.authentication.failure`), invalid/non-virtual principal (`identity.workload.authentication.denied`), and missing active role/scope assignment (`identity.workload.assignment.denied`).

Each branch creates a new random UUID event ID at append time. The first uses the constant target `workload_credential / credential_attempt`; the other two target the principal ID. Scope keys are respectively `identity:workload`, `employee:{employee_id}`, and `business:{business_id}`. None is durably bound to the replay credential identity or to a recoverable authentication-attempt record before append. The method calls `_append_audit_in_transaction` and does not expose a typed append receipt, exact read-back handle, or durable status to the caller.

The replay marker is committed in a separate adapter-owned transaction before binding/workforce/assignment resolution. The session+success-audit transaction occurs later. The failure-injection PRs #1730/#1732/#1734/#1735 establish that a failed denial-audit append rolls back the denial event, creates no session, preserves any replay marker already consumed, and leaks the raw persistence exception instead of the intended AccessDeniedError. PR #1726 separately proves the success transaction can commit while the caller loses the acknowledgement before receiving the context/session ID.

**GAP-06:** without a stable source identity bound to the attempt and immutable content, exact-event read-back cannot safely reconcile a lost denial-audit acknowledgement. A random event ID generated only inside the call and the generic target `credential_attempt` are not a durable attempt identity.

**GAP-07:** current Foundation exact-event lookup is not a complete-history enumeration contract; no pinned snapshot/high-water, deterministic cursor/page, counts/root or terminal completeness proof is established.

**D01/D02/D04/D05 dependency:** D01 requires UNKNOWN/quarantine/same identity/no blind retry/fresh authorization; D02 must propose a source-specific identity/receipt/recovery contract; D04 must review any credential linkage/minimization; D05 must confirm the exact policy/action boundary before witness mapping. Architecture/Security review follows the concrete proposal. This is a source analysis and dependency ordering only, not a decision or authorization.

No bearer credential or raw token material should enter audit. No new event ID derivation, claims fingerprint, schema, API, replay association, recovery endpoint, permission, provider, retention, deployment or production behavior is approved. D01, GAP-06/GAP-07, W1/#521, DB2-L/#1358 and production/#455 remain OPEN/GATED.


## 25. Workload-auth denial audit — commit-then-lost-acknowledgement characterization

PR #1738 merged as `1f013d6f33889f9653dcc65243a1a2404f1e6e11` adds a PostgreSQL test that commits `identity.workload.authentication.failure` and then injects a lost COMMIT acknowledgement.

Observed result:
- The replay marker was already committed in its separate transaction.
- The denial audit event commits durably.
- The application caller receives `psycopg.OperationalError` before the intended `AccessDeniedError`.
- No session is created and the connection returns idle.
- The event has a random internal event ID and generic `workload_credential / credential_attempt` target; the caller receives no typed receipt, event ID or read-back handle.

Exact-head PostgreSQL conformance passed **552 tests in 21.13s** (run `50432240063`); DB2-L AST (`50432239916`) and Activity Ledger (`50432240132`) succeeded; Final Enterprise Batch (`50432239914`) was skipped.

This is distinct from PRs #1730/#1732/#1734/#1735, which inject audit append failure before commit and confirm that no denial event persists. Both classes leave no session and preserve the replay marker, but one has a durable denial event and the other does not. The thrown exception alone cannot distinguish them.

**D01 disposition:** caller-visible outcome remains ambiguous; no typed UNKNOWN, stable caller-known event identity, exact read-back/status endpoint, durable quarantine/incident state, same-identity reconciliation or process-loss recovery exists. No blind retry or replacement identity. No production change or new D01/D02/D04/D05 decision is implied.


## 26. Typed denial-receipt reference pattern and workload-auth design questions

An existing Foundation source pattern is available for comparison, but is not automatically reusable as a workload-auth contract:

- `ScopedAccessMixin._append_authorization_audit(event)` uses `append_audit_once` and validates `tia.foundation.audit-append.v1`, exact event ID, content SHA-256, typed status/result code and transaction-reference constraints.
- Its denial wrapper preserves the primary `AccessDeniedError` / `RecordNotFoundError` and emits a fixed payload-free diagnostic when the receipt is unconfirmed.
- It does not create a durable denial-gap/quarantine/incident record, prove alert delivery, or implement process-loss recovery.
- The workload-auth producer is a different class and currently uses `_append_audit_in_transaction` + `append_audit`, with no typed receipt. Its tests show that raw append/commit errors escape instead of the intended domain denial.

D02 should assess, without assuming reuse, a workload-auth-specific receipt/identity contract covering:
1. Stable attempt/event identity known before append and durably associated with replay state.
2. Minimal immutable content and canonical fingerprint (D04 review required).
3. Explicit transaction owner across replay consumption, denial audit and session+success audit.
4. Typed COMMITTED / REJECTED / UNKNOWN semantics and exact receipt validation.
5. Same-identity status/read-back that does not depend on complete history listing.
6. Durable UNKNOWN quarantine/incident handling, alert ownership, escalation, restart and retry limits under D01.
7. Exact D05 action/actor/scope mapping for each denial branch; no wildcard.

No event-ID derivation, claims fingerprint, credential linkage, transaction topology, API/schema, D05 inclusion, retry policy or runtime implementation is selected here. The existing typed helper is a design reference only; it is not evidence that workload-auth conforms. D01/GAP-06/GAP-07 remain OPEN.
