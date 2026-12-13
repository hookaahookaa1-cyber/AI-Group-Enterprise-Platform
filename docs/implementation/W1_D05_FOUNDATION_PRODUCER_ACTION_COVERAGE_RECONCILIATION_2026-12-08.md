# W1 D05 Foundation Producer/Action Coverage — Bounded Current-Main Reconciliation

**Date:** 2026-12-08  
**Review type:** D05 policy-boundary to D02 producer/action source reconciliation  
**Status:** BOUNDED SOURCE REVIEW COMPLETE; 77-ROW D05 POLICY DISPOSITION APPROVED WITH CONDITIONS; EXHAUSTIVE SOURCE COVERAGE / TECHNICAL MAPPING OPEN  
**Historical review baseline:** `cf765cd3479bf30eaafc577067758344761cb1f1`; **current-main revalidation:** `2d406c78032d767da5d4e6457fb3d0b23a384996` (2026-12-08)  
**Related:** `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md`; `W1_D05_FOUNDATION_PRODUCER_ACTION_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`; `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`; `W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md`; `W1_D05_FOUNDATION_PRODUCER_ACTION_COVERAGE_SCHEDULE_PROPOSAL_2026-12-07.md`; `W1_D02_CROSS_CLASS_AUDIT_TECHNICAL_RECONCILIATION_DRAFT.md`; D02 EC-01…EC-12 source mappings; A1–A10 closure records; Issue #521 / PR #1067

## 1. Purpose and boundary

This review asks a narrow question: do the existing D05 policy-class decisions and the bounded D02 source mappings establish an exact, exhaustive Foundation `AuditEvent` producer/action schedule suitable for technical mapping?

**Answer: no.** The repository contains a useful bounded producer inventory and class-by-class D02 mappings, but they do not yet amount to a complete repository-wide call-site census or a D05-approved row-by-row Foundation producer/action schedule. Several exact source boundaries are explicit; others remain dynamic, caller-supplied, split across different evidence models, only partially enumerated, or unresolved at the actor/scope/transaction/acknowledgement layer.

This review does not:
- approve any Foundation producer/action pair for a witness bridge or mandatory witness coverage;
- create a new EC class, expand an existing EC boundary, or silently reclassify a source;
- infer that every `AuditEvent` belongs to EC-01…EC-12, or that every action in an approved class must be witnessed;
- map Foundation events into the Group Tool `PreparedGroupToolAuditEvent` stream or the separate Secret stream;
- approve an API, schema, resolver, adapter, permission, provider, key, retention/export rule, replay/restore behavior, deployment or production change.

## 2. Governing distinctions

Keep these three determinations independent for every row:

1. **D05 class membership:** whether the exact action belongs to a policy class and under which approved decision/conditions.
2. **D02 source feasibility:** whether the exact producer/call site, actor, resource, opaque scope, event identity, transaction and outcome can be bound without inference.
3. **Witness/bridge eligibility:** whether a separate approved technical contract and control decision requires a witness, and whether the relevant source evidence can support it.

An approved EC boundary does not approve all producer strings that look like that class. A source mapping does not itself establish a witness requirement. A witness/completeness state is not an access-control rule.

The commercial-throughput guardrail remains controlling: authorized Group members and departments must be able to discover, read, reuse, compare, revalidate and analyze shared commercial information without per-record approvals or witness-dependent access. Controls must attach to the actual risk and consequential action, not to ordinary internal research or reading.

## 3. Evidence reviewed

The bounded source record and current D02 material establish:

- Foundation `AuditEvent` fields: `event_id`, `actor_id`, `action`, `resource_type`, `resource_id`, `scope_key`, `outcome`, `reason`, `occurred_at`, `correlation_id`. It has no explicit event-class ID, schema version, source-outbox identity, stream/epoch, sequence, witness intent or receipt.
- Foundation repository Protocol exposes `append_audit` and `list_audit_events(correlation_id, resource_type, resource_id)`; it does not establish event-ID lookup, exact scope filtering, bounded cursor, pinned snapshot, high-water mark, expected count or terminal completeness assertion.
- The existing producer inventory explicitly labels itself representative/bounded, not a full repository census. Dynamic templates include registry, evidence helper, catalog approval and task-output review actions.
- D05's EC-01…EC-12 class boundaries have recorded decision records with conditions. The disposition worksheet's former EC-01 “Proposed — pending” row contradicted the recorded D05-W1-EC01-001 decision. The accompanying documentation increment corrects that editorial inconsistency without changing the authoritative D05 decision or its conditions.
- The 2026-12-07 Foundation schedule proposal v0.1 explicitly says NOT APPROVED / NO WITNESS COVERAGE AUTHORIZED and requires correction against approved EC boundaries. It is not a controlling schedule.
- The D02 cross-class reconciliation draft requires exact action/call-site enumeration, actor/scope binding, transaction and append semantics, and source completeness. It remains a draft.
- The D05-W1-SOURCE-PORT-002 decision concerns the 11 injected audit-port Protocols and their bounded dispositions; it is not a universal Foundation `AuditEvent` catalogue and does not approve Foundation actions for witness mapping.

## 4. Bounded class-to-producer coverage map

The following is a reconciliation index, not a complete schedule. “Observed” means that a source path/action family is present in the inspected inventory/mapping; it does not mean every call site, outcome or scope has been proven.

| D05 class | Foundation producer/action families observed in current records | Coverage finding / unresolved boundary |
|---|---|---|
| **EC-01 Identity, Authentication & Session** | `identity.authentication.*`; `identity.workload.authentication.*`; `identity.workload.assignment.denied`; `identity_session.*`; `external_identity.bind/state`; `identity.lifecycle.transition` | D02 has a bounded identity/authentication/session map. Pre-service request-boundary failures, workload vs human actor binding, session variants, and all alternate entry points require exhaustive call-site/outcome reconciliation. `access.revoke.identity_lifecycle` is an EC-02 permission consequence, not silently EC-01. |
| **EC-02 Access, Permission & Authority Changes** | `access.grant/revoke`; `permission.grant/revoke`; `role_permission.grant/revoke`; `authority_rule.create/transition`; dynamic authorization action names from `require` and `require_scope`; identity-lifecycle permission revocation | Exact grant/revoke and authorization paths are mapped in part. Caller/catalogue-supplied permission strings are not a finite exact schedule. The specific scoped denial-append masking defect in `ScopedAccessMixin` / `AccessController` was fixed by PR #1073: the original `AccessDeniedError` / `RecordNotFoundError` remains caller-visible if audit append or the logging handler fails. The payload-free diagnostic is not an alert-delivery guarantee. Other denial producers, alternate call sites and full EC-02 producer/outcome coverage remain open. Role/permission scope, transaction and raw actor compatibility paths remain open. `permission_catalog.*` belongs to EC-04. |
| **EC-03 Approval, Decision & Reserved Authority** | `approval_request.*`; `approval.record`; `decision.create/transition`; provider-usage-overrun artifact create/approve/revoke; separate catalog approval case/event workflow; Company Factory Owner-decision preparation artifact | D02 distinguishes ApprovalRecord, DecisionRecord, catalog case/event stream and Owner-decision artifact. Exact producer, actor role, scope, version and transaction links are not interchangeable. Approval does not prove underlying action execution or external dispatch. |
| **EC-04 Policy, Governance & Control Configuration** | `policy.create/transition`; `permission_catalog.create/transition`; `foundation.sod_policy.create_draft/approve` | D02 maps bounded families, but direct compatibility APIs/raw actor IDs, version/supersedes semantics, Owner approval binding, SoD transition coverage and append failure/lost-ack coverage remain open. `role_permission.*` and authority rules remain EC-02. |
| **EC-05 Evidence, Records & Audit-History Access** | `evidence.register`; `evidence.integrity_check`; helper actions `metadata_read`, `integrity_verify`; `audit_history.read` | Exact action distinction is documented. Evidence resource-reference scope is not canonical Group/Company/Business scope; registration authorization and content/metadata split commit remain open. Audit-history read is not complete-history proof; no export/download producer is inferred. |
| **EC-06 Registry Record Creation & Owner-Authorized Structural Writes** | `registry.create.{resource_type}`; `registry.owner_write.{resource_type}` | D05 decision bounds the included resource set to Group, Company, Business, LegalEntity, Department, Employee, Role and ReportingRelationship. `principal_identity` remains EC-01; `assignment` deferred. Inventory also observes ten resource values in bounded helper callers, so the dynamic source inventory and approved EC-06 set must remain explicitly distinguished. Per-resource caller, scope/parent validation, SYSTEM vs Owner actor and transaction/fault matrix remain incomplete. |
| **EC-07 Workflow, Task & Operational Output** | `venture.task_binding.proposed/reviewed/read/list`; Company Factory provision/workforce-fit/workforce-preparation; exact five Task Output actions `output.submit`, `output.submit.replay`, `output.review_queue.read`, `output.review.accepted`, `output.review.rejected` | Exact five Task Output actions remain the existing EC-07 boundary. No expansion to task create/transition/handoff, Operations read/evaluation or other injected ports is approved. Concrete TaskOutputAuditSink configuration and transaction/acknowledgement proof remain open. Company Factory Owner-decision creation remains EC-03; registry events EC-06. |
| **EC-08 TIA Commercial Process & Tool Activity** | Fixed `tia.*` application actions including request/counterparty/evidence/website/discovery/verification/RFQ/offer/analysis/risk/report; `tia.tool.invoke` | Application audit and ToolBroker invocation are distinct paths and actor forms. `tia.rfq.dispatch` is an approval-basis action identifier, not proof of outbound send/delivery. Post-read append and external side-effect boundaries remain open. |
| **EC-09 Provider, Model & Usage Accounting** | `tia.provider_reconciliation.{action}`; `tia.provider_usage.*`; `tia.model_usage.*` via source outboxes/relays | Current bounded values exist, and TIA relays have deterministic identity/read-back behavior for their own outboxes. This does not create universal Foundation append semantics or Group Tool witness proof. Exact enum/action value census, source/outbox atomicity, actor resolver and provider UNKNOWN boundary remain open. |
| **EC-10 Group Tool Execution & Witness Proof** | `PreparedGroupToolAuditEvent`, witness intent/receipt, local outbox and anchor/history evidence | **Not Foundation AuditEvent producers.** Keep the Group Tool event model and its witness protocol separate. Foundation relays do not imply coverage by this stream. |
| **EC-11 Recovery, Reconciliation & Evidence-Completeness Proof** | Group Tool recovery records/manifests/pages/receipts/checkpoints and reconciliation | **Not a Foundation producer catalogue.** Existing D05 decision says Group Tool recovery only; Foundation and Secret recovery remain UNKNOWN / NOT_PROVABLE. No Foundation coverage is inferred. |
| **EC-12 Secret Access & Credential Material Lifecycle Audit** | Separate `SecretAccessAuditEvent` / `SecretAuditPort`, with secret operation and denial outcomes | **Not Foundation repository AuditEvent.** Preserve separate source/model. D05 class approval does not establish durable production anchoring, complete failure evidence or a Foundation bridge. |

## 5. Cross-cutting exactness gaps

### 5.1 Dynamic action/resource values and reachable call sites

The source inventory records dynamic templates and selected bounded values, but does not prove all reachable producers or all values in all execution configurations. Remaining census work must cover:

- every direct and indirect `append_audit(AuditEvent(...))` call site, including helper methods and wrappers;
- all callers of dynamic action helpers and every permitted action value from the authoritative catalogue/configuration;
- all resource-type values and all callers of dynamic registry templates, while preserving the narrower EC-06 decision boundary;
- pre-service denial paths, exception branches, early returns and compatibility/legacy APIs;
- source-outbox relays and their source records as separate producers from the relay-created Foundation copy;
- alternate application/service entry points and internal callers, not only the primary facade.

No wildcard string is a substitute for an exact finite action list.

### 5.2 Actor, resource and scope provenance

For every exact row, D02 still needs a source-backed mapping of the actual actor field (including SYSTEM, employee, Owner, role, workload identity and other principal forms), target/resource type and ID, opaque original `scope_key`, correlation linkage and the call-site validation that created them.

- `scope_key` is opaque. No parsing, prefix/fuzzy matching, inferred ancestry, stale fallback or scope widening.
- Evidence resource references and `governance:audit` are not automatically Group/Company/Business scopes.
- Employee/identity references do not prove organizational membership or scope.
- Caller-supplied scope strings are not trusted merely because they are passed to an audit helper.
- Preserve SYSTEM and Owner actor forms as distinct where the source does so.
- Do not automatically copy actor/resource/correlation fields into a future witness mapping; D05/D04 field-level justification and accepted D02 contract are required.

### 5.3 Outcomes, transactions and acknowledgements

A producer/action schedule must enumerate the exact outcome branches that actually emit records, and separately document branches that do not. It must identify mutation, source event, source outbox, Foundation append, relay acknowledgement and external side-effect boundaries.

The current Foundation Protocol does not provide typed COMMITTED / REJECTED / UNKNOWN append acknowledgements, explicit transaction-ownership results or generic exact same-event resolution. A lost response, unavailable read-back or incomplete enumeration remains UNKNOWN; empty filtered reads are not proof of non-commit. TIA relay-specific exact confirmation is not a universal Foundation guarantee.

### 5.4 Privacy and source equivalence

Raw `reason` and its digest remain excluded from witness envelopes, mapping fingerprints, manifests, cursors, receipts, recovery records and cross-source proofs by default. An allowlist metadata-linkage fingerprint is not a full source-record integrity digest. Foundation remains authoritative for its complete original event. No payload, credentials, tokens, secrets, documents, prompts, model outputs or provider response bodies may be copied into a witness envelope.

### 5.5 Completeness and historical enumeration

Current Foundation listing filters by correlation/resource type/resource ID and has no proven immutable pinned snapshot, stable cursor, high-water mark, declared count/pages/root or terminal completeness assertion. No exact producer schedule can claim full historical coverage or complete recovery from the existing filtered read API.

## 6. D05 decision and reconciliation items

1. **Resolved editorially in this increment:** the EC-01 matrix row now cites D05-W1-EC01-001 (2026-12-04), APPROVE-WITH-CONDITIONS, and summarizes its bounded policy scope and open downstream conditions. The authoritative decision record was inspected directly; no policy boundary was changed.
2. D05 must review the 2026-12-07 schedule proposal v0.1 against each approved EC boundary and issue an exact action/resource row disposition or explicitly defer it with accountable owner and evidence needed.
3. D05 must decide treatment of dynamic authorization action names, denied/allowed authorization outcomes, routine read/list observations, governance/registry helper families and any currently unclassified producer.
4. Preserve exact EC-06 exclusions/deferments for `principal_identity` and `assignment`; do not use the ten-value inventory as a wildcard approval.
5. Preserve exact EC-07 five-action Task Output boundary; any task/handoff/operations extension requires a separate D05 decision.
6. Keep SecretAccessAuditEvent, Group Tool witnessed events, catalog approval event streams and source outboxes as distinct evidence models unless a separately approved source-specific contract says otherwise.
7. Record class membership, source feasibility and witness eligibility in separate fields. Do not use one status to imply the others.

## 7. Required D02 follow-through before technical mapping can be called complete

- Produce a repository-wide, reproducible call-site census (AST/static inventory or equivalent reviewable method) and reconcile it to this bounded inventory.
- For each exact action, enumerate producer module/class/method/call site, reachable entry point, actor source, resource type/ID, exact opaque scope origin/validation, correlation/event identity, outcome branches, transaction connection(s), source/outbox boundaries and append/ack result.
- Record exact D05 decision ID and condition for every row; unresolved rows remain OPEN / UNKNOWN / NOT_PROVABLE.
- Identify missing event producers and non-audited outcomes explicitly; absence of a producer is not silently treated as coverage.
- Complete per-producer append rejection, lost-ack/UNKNOWN, caller-result preservation, rollback/no-side-effect and safe metadata fault evidence only after accepted contracts make the cases executable.
- Obtain bounded D05, D02, D01, D04 and Architecture/Security dispositions within their existing authorities. AD-040 status must not be represented as satisfied by this internal review.

## 8. Status and non-authorization

**Status:** BOUNDED SOURCE REVIEW COMPLETE; EC-01 matrix editorial inconsistency corrected; EXACT FOUNDATION PRODUCER/ACTION SCHEDULE NOT COMPLETE; D02 SOURCE/ACTOR/SCOPE/TRANSACTION/ACK/COMPLETENESS OPEN.

This is documentation/source reconciliation only. No application tests were run. No runtime, schema, API, resolver, permission, provider, credential, key, retention, export, replay, restore, notification, deployment or production change was made or authorized.

W0 remains ACTIVE / NOT CLOSED. W1 / Issue #521 remains OPEN / BLOCKING W2. W2–W7 remain NOT ACCEPTED. The three mandatory production gates remain NOT PROVEN. TIA production integration remains after accepted W7. PR #1067 remains Draft and unmerged. Routine authorized Group-wide commercial reads, research, comparison, verification, analysis and coordination remain low-friction.


## 9. Follow-up: EC-01 matrix disposition correction

The source decision record `W1_D05_EC01_IDENTITY_AUDIT_DECISION.md` was fetched and inspected at the PR head. It expressly records **D05-W1-EC01-001 — APPROVE-WITH-CONDITIONS — policy-class boundary only**, dated 2026-12-04. The class boundary is workforce/workload authentication outcomes, session lifecycle/inventory, external identity binding/state and workforce identity lifecycle. The linked `access.revoke.identity_lifecycle` permission-grant event remains EC-02, correlated but not merged or double-counted.

The matrix row's former “Proposed — pending” text was stale. The matrix has now been corrected to cite the exact decision and its conditions. A second stale sentence in the EC-12 explanatory section (“the other eleven candidate classes remain pending”) was also corrected to defer to the respective recorded decision records. No class scope, condition, technical mapping or authority was altered.

**Disposition:** EC-01 class-level D05 decision is confirmed; D02 producer/denial enumeration, audit-append fault tests, actor/scope mapping and credential/session-secret minimization remain open, as do D01, D04, Architecture/Security and AD-040 follow-through. This correction does not imply D05 schedule approval, D02 contract acceptance, witness eligibility, W1 closure or production readiness.


## 10. Current-main revalidation addendum — 2026-12-08

Current-main baseline: `2d406c78032d767da5d4e6457fb3d0b23a384996`. The bounded producer/action inventory and the D05 class-level decision records remain valid as policy/source references, but the exact repo-wide Foundation producer/action schedule is still incomplete. The D05 event-class matrix editorial inconsistency is corrected in the accompanying documentation increment; no policy boundary is changed.

EC-02 denial-append note updated after PR #1073: `ScopedAccessMixin` (including `require_scope`) routes denial evidence through a best-effort append helper that preserves the original `AccessDeniedError` or `RecordNotFoundError` if append or the logging handler fails. The helper emits only a fixed failure code and exception type and explicitly does not guarantee alert delivery. This closes only the identified masking defect on those paths; it does not prove all EC-02 producers, all failure paths, independent monitoring, or operational response.

**Disposition remains:** exact D05 producer/action coverage NOT COMPLETE; D02 actor/scope/identity/transaction/acknowledgement and complete-history contracts OPEN; no witness eligibility or runtime bridge is approved.

## 11. Current-main A10 reconciliation note — 2026-12-08

PR #1073 is merged on current main and fixes the bounded denial-append masking defect for `ScopedAccessMixin.require_scope` and `AccessController.require`. This updates the EC-02 fault finding in §4 but does not establish a complete EC-02 producer/action schedule, a separate operational alert channel, or end-to-end denial evidence. No broad class-level claim is made from the bounded fix.
## 12. Bounded direct-constructor census addendum — 2026-12-08

The accompanying `W1_D05_FOUNDATION_PRODUCER_ACTION_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md` captures 77 direct Foundation `AuditEvent(...)` constructor occurrences across 21 source files from a bounded GitHub code-search/source inspection pass. It improves traceability of observed event_id/actor/action/resource/scope/outcome expressions but does not satisfy the required exhaustive census: shared helper constructors are listed once, dynamic action/resource values and callers remain open, and the method is not an AST/static-analysis proof.

The callsite schedule's EC labels are candidate routing hints only. They do not create row-level D05 approval or witness eligibility. The separate TaskOutputAuditSink, SecretAccessAuditEvent, Group Tool witness model and other injected ports remain outside the Foundation constructor count.
## 13. EC-02 shared require_scope caller census addendum — 2026-12-08

The companion `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md` records 43 actual `require_scope` call expressions across 37 source files from 80 total code-search matches. Four calls directly delegate to Foundation access, one GroupToolBroker call is builder-bound to `FoundationGroupToolAuthorizer`, and 38 injected authorizer Protocol calls remain without proven Foundation binding.

This is a bounded caller inventory only. Exact permission IDs/map values, all `AccessController.require` callers, composition bindings, transaction/append/ack semantics and alternate denial branches remain open. PR #1073 preserves the caller-visible denial for the identified Foundation paths but does not provide the independent operational exception/alert channel required by the EC-02 policy.
## 14. AccessController.require caller census addendum — 2026-12-08

The EC-02 companion schedule now includes a bounded source pass of 10 `AccessController.require` calls across two files: four direct FoundationApplication-owned calls and six calls through an injected `access_controller` in `AuthorizedPlatformCommandService` whose concrete Foundation binding is not proven. Four permission constants in that service are exact (`platform.event.publish`, `platform.schedule.manage`, `platform.schedule.audit.read`, `platform.dead_letter.read`); FoundationApplication also accepts dynamic permission arguments and has one literal `incident:manage` call.

These are caller locations, not additional AuditEvent constructors. The 77-row constructor schedule already includes the shared AccessController producer. Remaining permission IDs, composition roots, transaction/append/ack semantics and exhaustive caller coverage remain open.
## 15. EC-02 composition-binding audit addendum — 2026-12-08

The companion composition audit `docs/architecture/W1_EC02_AUTHORIZER_COMPOSITION_BINDING_AUDIT_DRAFT_2026-12-08.md` records that targeted source search found no non-test production construction/caller for `OperationsToolServices`, `AuthorizedPlatformCommandService`, `build_operations_tool_adapters` or `build_foundation_group_tool_broker`. The Group Tool Foundation authorizer/builder exist in source, but the found builder invocation is test-only.

Therefore, the 38 injected `require_scope` authorizer Protocol calls and six injected `AccessController.require` calls remain unbound source candidates. Four direct FoundationApplication calls remain direct source paths, but the external application lifecycle is not established. No external runtime binding is inferred. The exact D05 producer schedule must distinguish source callsite existence from production composition reachability.
## 16. EC-02 permission-catalogue action semantics addendum — 2026-12-08

For proven Foundation-bound authorization calls, the `AuditEvent.action` is the exact permission ID passed by the caller and validated against an active Foundation `PermissionDefinition` in `permission_catalog`. Service-local permission-map keys are not the event action. The catalogue lifecycle is EC-04; current runtime catalogue contents were not inspected. Non-Foundation injected authorizers may not share this behavior.


## 17. D05-W1-ROW-001 row-level policy disposition addendum — 2026-12-08

The bounded 77-row direct AuditEvent constructor census now has a separate delegated D05 policy disposition in `W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md`. The 77 rows are classified as 35 WITNESS_REQUIRED, 12 FOUNDATION_ONLY, 8 EXCLUDED_WITH_REASON, 15 UNKNOWN/NOT_PROVABLE and 7 MIXED finite-value rows. The schedule resolves static action-to-EC assignments where source evidence supports it and lists exact finite-value sub-dispositions for the mixed helper rows.

This closes only the D05 policy-disposition gap for those 77 direct constructor rows. It does not convert the bounded source census into an exhaustive producer inventory, bind indirect/helper callers, prove production composition reachability, complete D02 actor/scope/transaction/append/ack mapping, or authorize any witness bridge. Every WITNESS_REQUIRED value remains blocked on the D05/D04/D02/Architecture-Security implementation gates. Unknown and unlisted dynamic values remain UNKNOWN.

Accordingly, “exact coverage schedule not complete” remains true for the repository-wide source and technical mapping, but no longer means that the bounded 77 direct rows lack a D05 policy disposition.


## 18. D05-W1-EC01-002 FND-033 row-count correction — 2026-12-09

The §17 disposition counts above are superseded by the current row-level schedule and supplemental decision. D05-W1-EC01-002 classifies FND-033 as EC-01 / `WITNESS_REQUIRED`, so it is no longer one of the UNKNOWN rows. Recounting all 77 rows in the row-level schedule gives **36 WITNESS_REQUIRED, 12 FOUNDATION_ONLY, 8 EXCLUDED_WITH_REASON, 14 UNKNOWN / NOT_PROVABLE and 7 MIXED**. The total remains 77. This is a count/status reconciliation only; it does not change any row beyond the already-recorded FND-033 supplemental disposition.

FND-033 is CLOSED for D05 row-level policy classification only. Its D02 technical closure remains OPEN (stable identity, same-event resolution, append rejection/lost acknowledgement, caller-denial preservation and transaction/adapter semantics). Repository-wide producer/action coverage remains non-exhaustive. No witness bridge or runtime implementation is authorized. See `W1_D05_FND033_ROW_DISPOSITION_AND_77_ROW_COUNT_RECONCILIATION_2026-12-09.md`.


## 19. Current row-level D05 count reconciliation — 2026-12-10

The §18 count sentence is stale. Directly recounting the 77 rows in the current-main `W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md` at blob `a6e356efcf2b5195009742e9f8be5cc5f120d975`, using the row-level disposition column (and not counting nested UNKNOWN sub-dispositions inside MIXED rows), yields **37 WITNESS_REQUIRED, 12 FOUNDATION_ONLY, 8 EXCLUDED_WITH_REASON, 11 UNKNOWN / NOT_PROVABLE and 9 MIXED**. Total: 77. The 11 pure UNKNOWN rows are FND-003–011 and FND-028–029. FND-061 remains a MIXED row with a nested UNKNOWN / NOT_PROVABLE role-only actor branch; it is not counted as a pure UNKNOWN row. This is a count reconciliation only; it does not alter any D05 policy decision, class boundary or row disposition.

The helper caller inventory has also been refreshed against current main: GovernanceService four callers; RegistryService ten callers; TIAApplication 25 `self._audit` callsites (the older §4 helper register said 17). See `W1_FOUNDATION_HELPER_FANIN_CURRENT_MAIN_REVALIDATION_2026-12-10.md`. This does not make the 77 direct-constructor schedule exhaustive and does not close D02 actor/scope/transaction/append/ack or W1.


### EC-05 supplemental source — D05-W1-EC05-002 (2026-12-13)

The exact D03 read action `research.source.coverage.read` / `research_source_coverage_collection` is now classified FOUNDATION_ONLY under existing `research.read`. It is a read of approved source-version-bound coverage metadata only; no assertion lifecycle write, evidence download/export, external transfer or new permission is included. See `D05_W1_EC05_TIA_RESEARCH_COVERAGE_READ_ACTION_DECISION_2026-12-13.md`.


### EC-02 supplemental system capability — 2026-12-13

D05-W1-EC02-002 classifies `foundation.authorization.denial_gap.record` / `authorization.denial_gap.record` as a system-only FOUNDATION_ONLY operational pointer record under EC-02. It does not emit a replacement AuditEvent, create a human permission, close FND-003–011/FND-028–029 rows, or authorize runtime. The D04/D02/Architecture logical contracts are recorded separately; Owner topology remains open.


### EC-02 supplemental system capability — 2026-12-13

D05-W1-EC02-002 classifies `foundation.authorization.denial_gap.record` / `authorization.denial_gap.record` as a system-only FOUNDATION_ONLY operational pointer record under EC-02. It does not emit a replacement AuditEvent, create a human permission, close FND-003–011/FND-028–029 rows, or authorize runtime. The D04/D02/Architecture logical contracts are recorded separately; Owner topology remains open.
