# W1 audit relay and witness conformance evidence-gap matrix

**Status:** Current-main W1 audit/witness gap inventory; PRs #814–#830 add reference proof/recovery conformance, while integration, independent durability and W1 acceptance remain open  
**Review date:** 2026-12-04  
**Documentation baseline:** `main` at `7d83490f60c6254cd77d3a10052688e392e4417a` (2026-12-04; refreshed live main head at catalogue review). **Latest relevant application-code baseline:** PR #830 merge `e07269f3210a96fb6fb7a2316c6f9a55422499eb`; reference recovery checkpoint/anti-rollback semantics only, not an independent production service.  
**Scope:** Existing Foundation/TIA relay and Group Tool witness paths, History-Proof and recovery-source reference implementations/tests through PR #830, cross-store contracts and operations evidence  
**Non-goals:** Runtime changes, new cryptographic profile, production adapter certification, provider selection, or W1 acceptance

## 1. Executive summary

The repository now contains materially expanded reference-path proof and recovery coverage through PR #830. This refresh distinguishes newly implemented reference semantics from the still-missing Foundation bridge, complete Foundation enumeration, independent storage/failure domains and operational acceptance.

Confirmed existing evidence includes:
- TIA reconciliation append-before-ack retry, cancellation propagation, bounded batch isolation, pending health, and rejection of a same-ID/different-content Foundation event.
- TIA model-usage Foundation commit followed by simulated lost response, exact read-back before source acknowledgement, file-backed persistence across reopen, and caller-owned source transaction preservation.
- Witness PREPARED/local-append/COMMITTED happy path; lost PREPARE and FINALIZE response resolution; restart/reconciliation of prepared intents; corrupt-local-chain rejection; stale-head and concurrent-prepare rejection; replay with changed envelope rejection.
- Adversarial witness tests for local database rollback against a retained witness high-water mark, scope mutation, truncated witness head, tampered prepared envelope, and witness outage.
- Anchor tests for stale local backup detection against a newer external anchor, compare-and-set conflict, restart/resume of unanchored events, and permission gating.

The remaining gaps are not a reason to rewrite the current tests. They concern cross-component evidence, adapter durability, stronger unknown-outcome/read-back semantics, and end-to-end completeness/receipt verification.

## 2. Existing test evidence (do not duplicate without a new failure hypothesis)

| Area | Existing test evidence | Boundary |
|---|---|---|
| Reconciliation relay | `tests/test_tia_reconciliation_outbox.py`: append then acknowledgement failure; retry without duplicate; cancellation; batch isolation; append-committed/response-lost exact read-back; read-back unavailable remains pending; duplicate same-ID read-back ambiguity rejected by PR #779 | Memory outbox and in-memory Foundation repository; not an independent Foundation/Witness service |
| Provider-usage relay | Same test module: settlement/outbox atomicity, append failure leaves pending, acknowledgement cancellation then retry, lifecycle event relay | SQLite reference usage guard plus in-memory Foundation |
| Model-usage relay | `tests/test_tia_model_usage_audit.py`: durable Foundation commit with simulated lost response; exact event confirmed before ack; incomplete read remains pending; duplicate same-ID read and conflicting immutable event rejected; Foundation database close/reopen; caller transaction rejection without rollback; retry no duplicate | Two SQLite reference stores; no independent witness acceptance |
| Witness protocol | `tests/test_group_tool_audit_witness.py`: in-memory lost prepare/finalize responses; test-only SQLite PREPARED/COMMITTED restart; durable SQLite lost-prepare/lost-finalize responses resolved after reopen; independent-connection prepare/finalize concurrency; distinct stream heads | Coordinator plus in-memory witness and test-only SQLite adapter; no production witness durability/anti-rollback evidence |
| Adversarial witness | `tests/test_group_tool_audit_witness_adversarial.py`: stale local backup vs witness high-water; scope mutation; witness head truncation; tampered prepared envelope; witness outage | In-memory witness state is deliberately retained outside local SQLite backup; not a real independent failure domain |
| Anchor | `tests/test_group_tool_audit_anchor.py`: anchor CAS conflict, stale local backup detection, matching restore, restart/resume and authorization | In-memory anchor store; no independently durable production anchor |

## 3. Evidence gaps and candidate conformance work

The following are candidate additions only. They should be implemented after review confirms the behavior is not already covered elsewhere and the exact port contract is approved.

| ID | Candidate scenario | Why existing evidence is insufficient | Acceptance assertion |
|---|---|---|---|
| GAP-01 — COVERED | Reconciliation relay: append throws after a durable Foundation commit; read-back returns the exact immutable event | `test_reconciliation_append_committed_then_response_lost_is_confirmed_before_ack` | One Foundation event; source acknowledged only after exact read-back; repeat relay creates no duplicate |
| GAP-02 — COVERED | Foundation read-back itself fails or returns incomplete/ambiguous data after an append exception | `test_reconciliation_append_and_readback_unknown_outcome_stays_pending` | Source row remains pending; uncertainty is preserved; retry resolves the exact existing event |
| GAP-03 — COVERED | Model-usage relay: same event ID exists but immutable fields differ or duplicate same-ID reads are returned | `test_conflicting_existing_foundation_event_id_is_not_acknowledged` and `test_ambiguous_duplicate_foundation_read_is_not_acknowledged` | No source acknowledgement; conflict/ambiguity fails closed |
| GAP-04 — COVERED by PR #779 | Reconciliation destination read returns duplicate same-ID entries or ambiguous resource-filter results | `test_duplicate_same_id_foundation_readback_is_ambiguous_and_not_acknowledged`; PR #779 changed `_append_or_confirm` to require exactly one exact match | Ambiguity fails closed; source outbox remains pending |
| GAP-05 — COVERED by PR #781 | Durable SQLite test-witness adapter: independent-connection concurrency, PREPARED/COMMITTED restart, and unknown response after durable commit | `test_prepare_response_lost_after_durable_commit_reopens_and_confirms_same_intent`; `test_finalize_response_lost_after_durable_commit_reopens_and_confirms_same_receipt`; existing separate-connection concurrency/restart tests | Same intent/receipt resolves after reopen; one stream head advance; explicitly test-only |
| GAP-06 | Foundation TIA relay event enters the Group Tool witness protocol and can be reconciled back to source outbox state | Current TIA relay appends to Foundation audit repository; Group Tool witness tests exercise a separate audit sink/coordinator path. No end-to-end bridge test was identified in the inspected files | For a defined event class, prove source event → Foundation record → witness intent/COMMITTED receipt → source terminal state, including each crash boundary |
| GAP-07 | Reconciliation inventory for missing or lagging events across source outboxes, Foundation audit and witness history | Relay health snapshots expose pending/delivered/oldest pending; anchor health exposes local chain vs anchor. Neither is a cross-store completeness proof | Detect missing, duplicate, conflicting, or unwitnessed event IDs and report a payload-free scoped gap |
| GAP-08 | Receipt authenticity and history pagination/omission | PRs #814–#817 and #815 implement reference canonicalization, signatures, manifest/page/receipt verification and key/epoch policy; the runtime append port remains separate and no production history source/trust service exists | Reference conformance is implemented; runtime inclusion, complete independent source history, trusted production key/checkpoint custody and operational evidence remain open |
| GAP-09 | Restore with local database newer than trusted witness/recovery checkpoint, and checkpoint-write response lost | PR #824 adds reference restore-state classification; #826 adds recovery-source write outcome resolution; #830 verifies signed monotonic recovery checkpoint lineage. No durable checkpoint CAS store or checkpoint-write lost-response recovery service exists | Reference classifications and signed checkpoint verification are implemented; durable independent checkpoint CAS, same-candidate checkpoint-write read-back, isolated restore and authorized cutover remain open |
| GAP-10 | Alert/incident lifecycle from relay/witness lag and proof gaps | Current relay snapshots and anchor health probe are caller-operated; repository map says no automatic TIA relay health wiring or scheduler/alert delivery is established | Exact Business-scoped health evidence, incident deduplication, recovery/closure semantics and independent operator escalation |

## 4. Priority and sequencing

Recommended order, subject to Architecture/Security review:

1. **GAP-01 through GAP-05 are covered on current main** by reconciliation/model-usage reference tests, PR #779 and PR #781. Do not duplicate these scenarios without a new failure hypothesis.
2. **GAP-06 and GAP-07:** bounded design reviews are documented in PR #787; both remain open pending approved event-class/bridge/reconciliation contracts and evidence. Do not silently assume every Foundation event is witnessed.
3. **GAP-08 and GAP-09:** bounded contract review is documented in PR #788; both remain open pending formal contract approval, trust/recovery boundaries and production/independent conformance evidence.
4. **GAP-10:** bounded operational design review is documented in Section 8; it remains open pending scoped health evidence, governed severity/escalation policy, lifecycle/idempotency, role ownership and approved operational evidence. No alerting runtime is authorized.

## 5. Non-authorization and status

This inventory does not assert that the listed gaps are exhaustive across the repository; it is bounded to the named files and source paths inspected. GAP-01 through GAP-05 are now covered by the named current-main tests/PRs #779 and #781. GAP-06 through GAP-10 have bounded design/contract reviews recorded in Sections 6–8, but remain open and are not claimed as implemented, operationally accepted, or run as production exercises.

No runtime, schema, provider, cryptographic algorithm, signer/verifier, key custody, production database, alerting provider, retention service, scheduler, credential, or deployment is selected or authorized. SQLite and in-memory components remain reference/development/test-only. W1/#521 and Phase 6 remain open. TIA production integration remains gated by the Group-first execution sequence.


## 6. Architecture/Security design review — GAP-06 and GAP-07 (2026-12-03)

**Review disposition:** design-only review by the project technical assistant; not independent assurance, formal Security sign-off, contract approval, W1 acceptance, or production authorization. The review is bounded to the current-main matrix, the cross-store persistence register, the existing production witness contract, the proposed history-proof contract, the recovery-source contract, and the anchor operations contract.

### 6.1 GAP-06 — Foundation-to-witness event-class bridge

**Finding:** the current architecture has two deliberately separate audit authorities. Foundation `audit_events` is append-only within the Foundation repository Unit-of-Work, while Group Tool audit has its own local hash chain, outbox, witness coordinator and anchor path. The persistence register explicitly says that the Group Tool hash chain does not make Foundation audit hash-chained, and the existing witness port's five operations do not prove complete committed-history enumeration or cryptographic receipt authenticity. A generic statement that “Foundation events are witnessed” would therefore be unsupported.

**Design recommendation (not an approved runtime contract):**

1. Maintain an explicit, versioned *event-class coverage policy* as the authority for which Foundation event classes require independent witnessing, which remain Foundation-audited only, and which are excluded. Each entry should identify the owning producer/domain, event schema/version, scope requirements, data-minimization classification, required terminal evidence, and policy version. Absence from the policy must not imply witnessed coverage.
2. Preserve the producer's stable source event ID as the end-to-end idempotency identity. Derive or persist one immutable bridge correlation record that binds, without changing the source event, the source store/outbox identity, Foundation event identity, canonical envelope digest, exact Group/Company/Business scope, stream/epoch, and witness intent/receipt identity. A retry must resolve these same identities; it must not mint a replacement event or intent to escape an unknown outcome.
3. Keep ownership boundaries explicit: the source outbox owns source acknowledgement; Foundation owns its audit record and its transaction; the witness adapter owns PREPARED/COMMITTED intent state; the history-proof/recovery boundary owns independent completeness and monotonic checkpoint evidence. Do not claim a single cross-store transaction. Use a durable, retryable state machine with explicit unknown states and exact read-back at every separately committed boundary.
4. For event classes marked witness-required, the source must not reach its terminal acknowledged state until the exact Foundation event and the exact committed witness evidence have both been confirmed under the approved receipt/history-verification contract. Foundation-only classes may retain the existing append-or-confirm acknowledgement rule. This is a candidate policy distinction, not a change to current relay behavior.
5. Treat witness outage, unavailable read-back, incomplete history, invalid receipt, scope mismatch, or conflicting immutable content as pending/quarantined and fail closed for the witness-required class. Never downgrade a required class to Foundation-only at runtime. Any exception must be an explicit, versioned, authorized policy decision with an auditable record.
6. Keep payloads out of the bridge and witness metadata. Correlation records should carry stable IDs, schema/policy versions, scope, digests, lifecycle state and bounded failure classification only.

**Required design decisions before implementation:** the authoritative event-class catalogue owner and change authority; the canonical envelope/correlation schema and versioning; the exact source-acknowledgement state machine and crash boundaries; the permitted mapping from Foundation event to witness stream/epoch; the receipt/history verifier boundary; and the operational owner for quarantine/replay. These decisions must be reconciled with the existing append-witness and recovery-source contracts, not introduced as a parallel audit or outbox system.

**Traceability:** Issue #521 shared audit/witness/outbox and workload-scope obligations; Issue #455 TIA-specific settlement/provider receipt obligations; `PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md`; `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md`; `INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md`; `AUDIT_ANCHOR_OPERATIONS_MONITORING_RECOVERY_CONTRACT.md`; and the separate-store/relay boundaries in `FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md`. The proposal is consistent with the Architecture Master Register's separation-of-duties and shared-services constraints (including AD-040 and AD-073); it does not create a new service or system of record.

### 6.2 GAP-07 — Cross-store completeness and reconciliation inventory

**Finding:** current relay health reports source-side pending/delivered state, while anchor health reports local-chain and anchor state. These are useful component signals, but neither is proof that all events expected from a source outbox exist exactly once in Foundation and, where required by event-class policy, in committed witness history. A successful relay health check cannot establish end-to-end completeness.

### 6.2.1 Current-main source enumeration and event-shape evidence

A focused source inspection on current `main` establishes an additional implementation boundary for GAP-07:

- **Foundation event envelope:** `src/group_foundation/repository.py` defines `AuditEvent` with `event_id`, `actor_id`, `action`, `resource_type`, `resource_id`, `scope_key`, `outcome`, `reason`, `occurred_at` and `correlation_id`. It has no explicit event-class ID, event-schema version, source-outbox identity, stream/epoch, sequence, witness-intent or receipt field. Event class is currently implicit in producer-defined `action` / `resource_type` values; `scope_key` is one string rather than separately typed Group/Company/Business identifiers.
- **Foundation read contract:** `RegistryRepository.list_audit_events` accepts only `correlation_id`, `resource_type` and `resource_id`. It has no event-ID or scope filter, bounded limit, cursor, snapshot token, high-water mark or completeness assertion. The in-memory implementation sorts by `occurred_at`; `SQLiteRegistryRepository` orders by `occurred_at, rowid`. Neither exposes a stable pagination boundary or proves a complete cross-store snapshot.
- **SQLite row shape:** `src/group_foundation/sqlite_repository.py` stores the Foundation audit row fields and enforces the event ID primary key, but the current row model does not carry the Group Tool stream sequence/hash chain or an independently verified witness receipt. The repository's filtered listing is a read convenience, not a complete-history proof interface.
- **Separate Group Tool witness model:** `PreparedGroupToolAuditEvent` in `src/group_operating_systems/tools/audit.py` carries its own scope, stream ID, sequence, previous hash and event hash. `FoundationWitnessedGroupToolAuditSink` in `src/group_operating_systems/tools/foundation_context.py` requires `SQLiteGroupToolAuditSink` plus `AuditAppendWitnessCoordinator`, then prepares and appends that Group Tool event. It does not wrap or witness Foundation `audit_events`.
- **TIA delivery boundary:** `ReconciliationOutboxRelay` and `SQLiteModelUsageAuditOutboxRelay` construct Foundation `AuditEvent` records and use append/confirm plus source acknowledgement. The inspected paths do not invoke `AuditAppendWitnessCoordinator`, obtain a witness intent/receipt, or prove inclusion in a complete witnessed-history manifest.

A bounded repository search also found Foundation audit producers across access/permission governance, authentication/request boundaries, workforce identity, approvals/SoD, evidence, registry lifecycle, Company Factory, catalog/venture workflows and TIA. This is an initial producer-path inventory, **not** an exhaustive event-class catalogue; dynamic action/resource values mean that string matching alone is not an approved classification policy.

### 6.2.2 Initial Foundation audit producer-family inventory — unclassified

The following source paths were identified in the bounded current-main `AuditEvent(` search. Representative actions are examples from the inspected call sites, not a complete event vocabulary. **Every family remains UNASSIGNED** until the versioned event-class policy owner and Architecture/Security approve `witness-required`, `Foundation-only` or `excluded` coverage.

| Producer family | Current source paths (repository-root-relative) | Representative action/resource examples and outcome notes | Classification |
|---|---|---|---|
| Foundation identity, authentication, access and workforce | `src/group_foundation/access_control.py`; `src/group_foundation/scoped_access.py`; `src/group_foundation/request_boundary.py`; `src/group_foundation/application.py`; `src/group_foundation/workforce_identity.py` | `identity.authentication.success/failure`; `identity.workload.authentication.success/failure/denied`; `identity.workload.assignment.denied`; `access.revoke`; `identity.lifecycle.transition`; `audit_history.read`; session revocation. Scoped-access `action` is the requested permission value; `outcome` records `allowed`/`denied`. | **UNASSIGNED** |
| Foundation permission, governance, approvals and SoD | `src/group_foundation/permission_governance.py`; `src/group_foundation/approval_workflow.py`; `src/group_foundation/governance.py`; `src/group_foundation/sod_policy_registry.py` | `permission_catalog.create`; `authority_rule.create`; `approval.record`; approval-request lifecycle; `foundation.sod_policy.approve` | **UNASSIGNED** |
| Foundation evidence and registry lifecycle | `src/group_foundation/evidence.py`; `src/group_foundation/registry_service.py` | `evidence.register`; `evidence.integrity_check`; dynamic `registry.create.{resource_type}` | **UNASSIGNED** |
| Group Operating Systems / Company Factory / venture workflows | `src/group_operating_systems/catalog/approval_application.py`; `src/group_operating_systems/strategy/venture_task_binding_application.py`; `src/group_operating_systems/strategy/company_provisioning.py`; `src/group_operating_systems/workforce/company_factory_fit_service.py`; `src/group_operating_systems/strategy/company_factory_owner_decision.py`; `src/group_operating_systems/strategy/company_factory_workforce_preparation.py` | catalog-approval event actions (including read access); `venture.task_binding.proposed`, `venture.task_binding.reviewed`, `venture.task_binding.read`, `venture.task_binding.list`; `company_factory.provision`; `company_factory.workforce_fit.assess`; `company_factory.owner_decision.create`; `company_factory.workforce_preparation.create` | **UNASSIGNED** |
| TIA application and commercial-control audit | `src/tia/application.py`; `src/tia/agents/audit_sink.py`; `src/tia/agents/reconciliation_outbox.py`; `src/tia/agents/model_usage_audit.py` | `tia.tool.invoke`; application-defined TIA actions; provider reconciliation; provider-usage and model-usage lifecycle | **UNASSIGNED** |
| Separate audit-like records that must not be silently conflated with Foundation `AuditEvent` | `src/group_operating_systems/tools/audit.py`; `src/group_operating_systems/tools/audit_witness.py`; `src/group_foundation/secrets.py` | `PreparedGroupToolAuditEvent` with its own stream/sequence/hash fields; `SecretAccessAuditEvent` | **SEPARATE MODEL — coverage relationship requires an explicit decision** |

**Decision questions for Architecture/Security:**

1. Which producer families, and which sub-events within each family, are witness-required versus Foundation-only or excluded? In particular, decide how security/authentication, privileged approvals, evidence changes, Company Factory lifecycle, TIA commercial events and read-only audit-history access are treated.
2. Does the Group Tool witness stream satisfy only its own prepared-event coverage, or is any explicit cross-reference required for selected Foundation events? Do not count a Group Tool receipt as proof of a Foundation `audit_events` record.
3. What is the explicit policy disposition for `SecretAccessAuditEvent`: included in Foundation audit coverage, governed as an independent stream, or explicitly excluded? Do not infer that Foundation retention, Foundation witness coverage, or Group Tool witness coverage applies to this separate model; source evidence alone does not decide its policy, retention, or witness relationship.
4. What stable, versioned event-class registry and owner mapping governs dynamic action/resource values and new producer call sites so coverage drift is detectable?

This inventory is intentionally **not** a proposed classification policy and does not assign event classes, change acknowledgement behavior, or authorize runtime work.

**GAP-07 consequence:** the existing Foundation listing API cannot currently serve as the completeness-guaranteeing source reader for a cross-store inventory. Absence from its filtered result cannot be promoted to `CONFIRMED_GAP` without a separately approved enumeration contract and source watermark/completeness evidence; otherwise the result is `UNKNOWN/NOT_PROVABLE`. This review does not add that API or authorize a runtime reader.

**Design recommendation (read-only evidence first):**

1. Define a bounded reconciliation scope: exact Group/Company/Business, source system/store, event class and schema version, stream/epoch where relevant, and a declared time or sequence interval with explicit high-water marks. Every report must state its scope and the completeness limitations of each source query.
2. Build an inventory by stable source event ID and immutable content digest, then correlate to the Foundation event ID and (only for witness-required classes) witness intent/receipt and authenticated manifest/page evidence. Compare exact scope and immutable fields, not just counts or timestamps.
3. Classify at least: source pending; source terminal but Foundation record absent; Foundation record present but source state pending/unknown; duplicate source identity; duplicate destination identity; same identity with conflicting content; Foundation event not witnessed despite policy requiring it; witness entry without a corresponding Foundation/source record; manifest/page gap or unverifiable range; scope/version mismatch; and query/permission/retention limitation that prevents a conclusion.
4. Distinguish **confirmed gap**, **confirmed match**, **conflict**, and **unknown/not provable**. A missing row from a non-complete listing, expired retention window, denied query, stale snapshot, or unavailable store must never be reported as a confirmed missing event or as healthy completeness.
5. Make the first implementation of reconciliation evidence read-only. It must not acknowledge source outboxes, synthesize events, rewrite Foundation records, advance witness heads, repair manifests, delete duplicates, or create a new epoch. Remediation should be a separately authorized operator workflow using the original stable identities and the existing retry/recovery contracts.
6. Require deterministic pagination and high-water capture per source. If sources cannot provide a consistent snapshot, record the observed read interval and watermark per source and report cross-store skew as uncertainty rather than pretending the inventory is atomic.
7. Emit payload-free evidence: scope, policy/schema versions, source watermarks, counts by classification, stable record references/digests, query completeness, verifier version, observation interval and report digest. Restrict access by exact scope and preserve the report in the existing governed evidence/audit path.

**Acceptance evidence for a future implementation:** fixtures for exact matches; delayed relay; source acknowledgement before/after destination commit; duplicate and conflicting IDs; missing Foundation records; missing required witness entries; incomplete/overlapping pages; stale or inconsistent watermarks; retention/query gaps; wrong-scope records; and recovery after an unknown append response. Tests must prove that incomplete source enumeration yields UNKNOWN, not a false pass, and that the reconciler is observational only.

### 6.3 Review outcome and gates

- GAP-06 and GAP-07 are now decomposed into explicit design questions and testable assertions; neither is closed.
- No new API, schema, event bridge, reconciler, scheduler, alert delivery, cryptographic profile, trust root, provider, key custody, retention value, RTO/RPO, or production service is approved by this review.
- The existing five-operation `AuditAppendWitnessStore` remains unchanged. The history-proof extension remains proposed and must be reviewed before any runtime port change.
- Contract review, formal Architecture/Security approval, operational ownership and any applicable Owner decisions remain prerequisites. Do not interpret this design review as independent assurance.
- W1/#521, Phase 6/#455, Group W7 acceptance and TIA production integration remain open/gated.



## 7. Architecture/Security contract review — GAP-08 and GAP-09 (2026-12-03)

**Review disposition:** bounded design/contract review by the project technical assistant; not independent assurance, formal Architecture/Security approval, cryptographic validation, production certification, W1/Phase 6 acceptance, or Owner authorization. Reviewed the current matrix against `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md`, `PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md`, `INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md`, and `AUDIT_ANCHOR_OPERATIONS_MONITORING_RECOVERY_CONTRACT.md`.

### 7.1 GAP-08 — Authenticated receipt and complete committed-history proof

**Finding:** PRs #814–#817 implement the selected reference profile and reference validators for canonicalization, signatures, manifests, pages, receipts, key delegation/revocation and epoch transitions; PRs #820/#822 add recovery package and signed write-receipt cross-checks; PR #830 adds signed monotonic checkpoint lineage. The production witness contract still keeps this extension separate from the existing five-operation `AuditAppendWitnessStore`. The reference implementation is not an approved runtime API or evidence of a production verifier/trust boundary.

**Contract-level recommendations before approval:**

1. Treat the History-Proof extension as a distinct versioned contract and explicitly map each conceptual operation and proof object to its owner: provider history retrieval, canonicalization, cryptographic verification, trust-policy resolution, recovery-source cross-check, and monotonic checkpoint custody. Do not let a provider adapter silently own or collapse all trust decisions.
2. Approve one canonicalization and immutable-envelope versioning rule, including how original canonical bytes remain verifiable across schema migrations. A receipt/manifest must bind the exact event/intent identity, scope, stream/epoch, sequence, previous hash, event hash, and applicable checkpoint/manifest identity.
3. Define trust-policy lifecycle outside the proof payload: bootstrap and independent distribution of trusted verification material, key activation/rotation/revocation, compromised-key and historical-verification treatment, algorithm allow-list/version migration, time assumptions, verifier outage, and separation between signing, verification and key administration. Receipt-supplied algorithm/key identifiers are selectors only within an approved trust policy, never authority to introduce an algorithm or trust root.
4. Make completeness an explicit verifier result, not a property inferred from reaching end-of-pagination. Require authenticated range/count/page-count/root, no gaps/overlaps/duplicates/reordering, exact terminal head, and a trusted starting checkpoint. Partial retention ranges must not be described as full-stream history.
5. Define the checkpoint custody failure domain and atomic compare-and-set semantics, including concurrent advances, same-sequence conflicting roots, unknown write responses and exact-candidate read-back. A local database/cache in the same rollback domain is not an independent monotonic authority.
6. Specify how recovery-source records are cross-checked without making the witness a substitute for complete event metadata. A verified witness digest alone cannot reconstruct the permitted audit envelope; conversely, recovery-source presence alone does not authenticate witness ordering or receipts.

**Acceptance evidence required:** deterministic adversarial conformance cases for invalid/unsigned/revoked receipts; altered canonical bytes; unknown or disallowed algorithms; wrong key/scope/epoch; missing, duplicate, reordered, overlapping and omitted pages; manifest count/range/root mismatch; broken previous-hash links; stale manifests and checkpoints; same-sequence conflicting roots; concurrent checkpoint advances; lost checkpoint-write responses; verifier/trust-service outage; and exact recovery-record cross-check. The evidence must state that reference test doubles prove protocol behavior only, not production cryptographic security, key custody, independent durability or restore capability.

**Disposition:** reference conformance is implemented and tested through PR #830, but GAP-08 remains open until the contracts are formally reviewed/approved, the proof verifier is integrated at an approved runtime boundary, the history source and checkpoint custody are independently durable, and operational/production conformance evidence exists. The selected algorithms apply only to reference conformance; no production provider, trust root custody, signer, retention or runtime port is authorized by this review.

### 7.2 GAP-09 — Restore/checkpoint skew and unknown checkpoint-write outcome

**Finding:** PR #820/#822 implement reference recovery-package verification and signed write-receipt cross-checks; PR #824 adds fail-closed restore-state classification; PR #826 adds FOUND/NOT_FOUND/UNAVAILABLE recovery-write resolution; PR #830 verifies signed monotonic checkpoint lineage. These are reference semantics only. They do not implement durable checkpoint compare-and-set, same-candidate read-back after an unknown checkpoint write, an independent recovery adapter, an end-to-end restore workflow or production cutover.

**Design recommendation — compare three independent evidence positions:**

1. For each exact Group/Company/Business + stream + epoch, record (a) local database sequence/hash, (b) authenticated witness committed-history high-water sequence/hash, and (c) independently retained recovery-source high-water sequence/hash and completeness status. Record source observation times/watermarks; do not assume these three reads form one atomic snapshot.
2. Classify at least: local behind witness; local ahead of witness; recovery source behind witness; recovery source ahead of witness; witness/recovery disagreement at the same sequence; local and recovery agree but witness is unavailable; all sources unavailable; and incomplete/partial retention range. Each classification must distinguish confirmed integrity conflict from unknown due to unavailable, stale or incomplete evidence.
3. Do not infer that the numerically highest sequence is automatically authoritative. A candidate recovery point is acceptable only when its history is authenticated, complete from a trusted checkpoint, scope/epoch-correct, hash-linked, and cross-consistent with the independently trusted monotonic checkpoint and recovery metadata. A higher unverified local sequence is not authority to advance trust.
4. Keep restored services isolated from append traffic until the complete recovery package and witness history are independently verified, the exact discrepancy is classified, and an authorized recovery decision is recorded. Preserve all source evidence and original IDs; never truncate/overwrite independent history, reuse sequence numbers, synthesize events from digests, or create an epoch automatically.
5. For a checkpoint advance with a lost response, persist and retry the same immutable candidate identity and expected prior checkpoint. Read back that same candidate; exact match means confirmed, no match with complete authoritative read means retry/resolve according to contract, and unavailable/ambiguous read remains UNKNOWN. Never issue a new candidate or lower checkpoint to escape ambiguity.
6. Define explicit cutover gates and role separation: recovery executor, evidence custodian, independent reviewer, incident coordinator and Owner decision-maker. A self-review cannot satisfy a required independent reviewer role. Record the evidence set, verifier/contract versions, source watermarks, recovery decision, approver and cutover result in the existing governed evidence path.
7. Keep numeric RTO/RPO, retention periods, freshness thresholds, provider/failure-domain choice, recovery credentials and any new permissions outside this review. The relevant contracts explicitly leave such values/decisions to risk-based policy and Owner approval.

**Acceptance evidence required:** production-adapter scenarios for (i) local database newer than trusted witness/recovery checkpoint, (ii) recovery source behind or inconsistent with witness, (iii) same sequence with different hash/root, (iv) incomplete or truncated recovery export, (v) stale backup restore, (vi) checkpoint compare-and-set conflict, (vii) checkpoint write committed but response lost and same-candidate read-back after restart, (viii) trust/recovery source unavailable, and (ix) successful isolated restore followed by authorized cutover. Tests must prove no automatic rollback, epoch reset, sequence reuse or append enablement while state is unknown.

**Disposition:** reference restore classification and checkpoint verification are implemented, but GAP-09 remains open pending an approved end-to-end authority model, durable independent checkpoint/recovery failure domains, checkpoint-write ambiguity recovery, production restore/cutover evidence, operational role assignment and applicable Owner acceptance under Issue #455. The runbook is not evidence that a restore drill has occurred.

### 7.3 Combined review outcome

- GAP-08 and GAP-09 have substantial reference conformance through PR #814–#830; neither is closed for runtime, independent durability or operational acceptance.
- The existing five-operation `AuditAppendWitnessStore` remains unchanged; the History-Proof extension remains a separate proposed runtime contract despite its selected reference profile and implemented verifier primitives.
- No production trust root/custody, KMS/HSM, provider, recovery store, checkpoint service, retention value, RTO/RPO, permission, deployment or production activation is approved.
- Issue #521/W1, Issue #455/Phase 6 and Group W7 acceptance remain open/gated. TIA production integration and outbound outreach remain prohibited until the required Group W7 acceptance.
- This review is not independent assurance. Formal Architecture/Security review, independent restore evidence where required, operational acceptance and reserved Owner decisions remain prerequisites.


## 8. Architecture/Security/Operations design review — GAP-10 (2026-12-03)

**Review disposition:** bounded operational/design review by the project technical assistant; not independent assurance, formal Architecture/Security/Operations approval, production certification, W1 acceptance, or Owner authorization. Reviewed this matrix, `AUDIT_ANCHOR_OPERATIONS_MONITORING_RECOVERY_CONTRACT.md`, the W1 draft runbook, the shared incident/health/workflow source and tests, and the TIA model-usage relay operations contract.

### 8.1 Existing reusable capabilities and their limits

**Finding:** the repository already has reusable shared building blocks; GAP-10 does not justify a second incident registry, alert table, notification API, or scheduler.

- `HealthRegistry` and `HealthSnapshot` retain the latest bounded health check per `service_id`, aggregate readiness, and turn stale checks into `UNKNOWN`. `MetricRegistry` accepts bounded low-cardinality labels.
- `PlatformRuntime.check_all_health()` currently composes the event-outbox, scheduler, and worker-heartbeat probes. `AuditAnchorHealthProbe` exists separately and requires a trusted context plus caller-supplied warning/critical thresholds; it is not included in that runtime aggregate.
- `PlatformRuntime.record_health_incidents(business_id)` is caller-invoked; runtime composition starts no monitoring loop or background worker. The method passes a caller-supplied Business ID to the bridge, while the health snapshot itself does not carry Group/Company/Business scope. `HealthRegistry` is keyed by service ID, so a shared registry cannot safely distinguish the same service across multiple Businesses without an explicit scope-binding rule.
- `HealthIncidentBridge` converts non-healthy checks into incidents in the existing `SQLiteIncidentRegistry`. Active incidents are deduplicated by Business + service + fingerprint; the current fingerprint is derived from service ID and reason code. Current severity mapping is implementation behavior (critical unhealthy → CRITICAL; other critical non-healthy → HIGH; non-critical non-healthy → MEDIUM), not an approved escalation policy.
- Healthy checks are skipped by `HealthIncidentBridge`; they do not resolve or close an existing incident. An existing active fingerprint is returned as-is, so a later higher severity or changed condition does not update that incident's severity or lifecycle.
- `SQLiteIncidentRegistry` already records OPENED/ACKNOWLEDGED/MITIGATING/RESOLVED/CLOSED transitions and actor/reason/time history. `IncidentApplicationService` enforces trusted identity and exact Business-scope permissions for reads and transitions. Its current transition interface has no explicit expected-version or idempotency-key argument, so ambiguous transition-response recovery is not yet specified.
- The shared internal notification inbox supports Business/Company/Group scope, employee or role-queue recipients, active Foundation role-membership checks, and idempotent acknowledgement/resolution. The inspected integrated producer is the D01 SLA-breach workflow; no health/anchor-to-notification path was identified.
- The audit-anchor health/recovery GitHub workflows inspected are pull-request test workflows, not production probes, scheduled monitoring, alert delivery, or on-call escalation. The TIA model-usage relay contract explicitly leaves scheduling and monitoring to its caller.

### 8.2 Contract-level gaps

1. **Scope binding:** every observation, incident fingerprint, notification, and action must be attributable to one exact Group/Company/Business plus service and, where relevant, stream/epoch. The current health registry's service-only key and `record_health_incidents(business_id)` call boundary do not prove this mapping for a multi-Business runtime.
2. **Detection versus incident lifecycle:** repeated health snapshots must not create alert floods; deduplication, correlation, condition recovery, recurrence, and incident generation boundaries need explicit rules. A HEALTHY observation is recovery evidence, not automatic permission to resolve or close an incident.
3. **Severity and escalation authority:** governed policy must own severity mapping, age/count thresholds, retry/backoff, escalation schedule, blocked operations, acknowledgement authority, and recovery authority. The contract deliberately supplies no numeric defaults. Missing, stale, malformed, or unavailable policy must fail closed where an operation requires a healthy anchor, while alerting remains active.
4. **Ownership and separation of duties:** incident acknowledgement, assignment/ownership, mitigation, resolution, and closure need explicit role/permission and handoff rules. The current incident record has no assignment/escalation fields; do not add a parallel staffing or assignment system. Reuse existing Foundation workforce/role assignment and canonical task ownership where appropriate. High-impact recovery still requires a different executor and independent reviewer, with reserved Owner decisions preserved.
5. **Unknown transition outcomes:** incident lifecycle writes need a stable retry/read-back contract. The current notification inbox has request idempotency/versioning, but the incident transition service does not expose equivalent caller-supplied idempotency/version controls. Do not infer that a timeout means the transition failed or blindly repeat a non-idempotent action.
6. **Evidence and audit linkage:** incident history currently records actor, action, reason code and time, but the reviewed path does not bind the source health observation, probe/check timestamp, policy version, source watermark, correlation reference, evidence package, or notification delivery outcome. Link bounded stable references through the existing governed evidence/audit path; never copy raw provider payloads, secrets, personal data, or commercial content.
7. **Notification boundary:** if operator notifications are required, use the existing internal notification inbox and event/outbox contracts after defining its health-incident producer and retry semantics. External email/SMS/chat delivery, provider choice, schedules, on-call rosters, and delivery guarantees remain separate approvals; do not add a parallel notification service.

### 8.3 Design recommendations before implementation

- Keep one flow: authoritative source probes → scoped health observation → existing health-to-incident bridge → shared Platform Incident Registry → optional existing role-queue inbox through the governed event/outbox path. Preserve separate health, incident, notification, and evidence responsibilities.
- Decide whether health registries are instantiated per Business or become explicitly scope-keyed. In either case, prove exact scope binding at the observation source; do not trust an arbitrary Business ID supplied only when persisting the incident.
- Define a stable incident fingerprint/correlation policy that distinguishes one continuing condition from a genuinely new recurrence. Preserve repeated observations as bounded evidence/last-seen state without opening duplicate active incidents.
- Define recovery semantics: record when the condition is observed healthy again, retain the incident until an authorized operator verifies remediation, then use the existing RESOLVED → CLOSED lifecycle. Unknown or unavailable probe results must never clear an incident.
- Define a versioned policy owner and change authority for severity, thresholds, retry/backoff, escalation, silence/maintenance, acknowledgement windows, and operation gates. No numeric values are proposed in this review.
- Specify idempotent incident transition/read-back semantics for lost responses, and role separation for assignment, mitigation, resolution, and closure. Reuse existing identity, permission, workforce, task, event, notification, and evidence contracts rather than adding duplicate records.
- Preserve payload-minimized evidence: exact scope, service, stream/epoch where relevant, probe and observation times, health state/reason code, policy version, source watermark, stable correlation/evidence references, incident/action IDs, actor, and result.

### 8.4 Acceptance evidence required

Before any operational acceptance, deterministic tests and then approved-environment exercises must cover:

1. Same condition repeated across snapshots creates one active Business-scoped incident; another Business remains isolated.
2. Same service/reason in two Businesses cannot overwrite or misattribute health state; scope mismatch fails closed.
3. Severity escalation and reason changes follow a versioned policy and produce an auditable lifecycle event without duplicate active incidents.
4. Healthy recovery observation is recorded but does not auto-resolve/close; UNKNOWN, stale, unavailable, or incomplete probes never clear an incident.
5. A new recurrence after authorized closure follows the defined generation/fingerprint rule.
6. Trusted actor, exact Business permission, role membership, assignment/ownership and executor/reviewer separation are enforced for each lifecycle action.
7. Lost acknowledgement/mitigation/resolution/closure responses are resolved by exact idempotent read-back; conflicting retries are rejected.
8. Internal role-queue notification creation, duplicate delivery/retry, acknowledgement, resolution, and recipient isolation are tested through the existing inbox/outbox path.
9. Alert delivery outage, retry/dead-letter, escalation handoff, silence/maintenance expiry, and evidence retention are exercised once an approved delivery design exists.
10. Policy version and every threshold/operation gate are traceable; no false-green status is emitted when probe, read-back, receipt verification, or policy is unavailable.

### 8.5 Disposition and non-authorization

- GAP-10 is now decomposed into scope, lifecycle, policy, ownership, idempotency, evidence, and notification decisions; it remains OPEN.
- No runtime/API/schema, new incident or notification store, scheduler, alert-delivery provider, on-call integration, threshold, retention period, permission, deployment, or production activation is approved.
- Existing `HealthRegistry`, `HealthIncidentBridge`, `SQLiteIncidentRegistry`, `IncidentApplicationService`, internal notification inbox, and audit-anchor operations contract remain the reuse path. Any extension must be reconciled with those existing contracts.
- Reference SQLite/in-memory components and PR-triggered tests do not establish production durability, monitoring, delivery, independent assurance, restore capability, or W1 acceptance.
- Issue #521/W1, Issue #455/Phase 6, Group W7 acceptance, and TIA production integration/outbound outreach remain open/gated. This review is not independent assurance or formal Architecture/Security/Operations approval.

## 9. W1 1B source-backed review references — 2026-12-03

- `W1_AUDIT_WITNESS_HISTORY_PROOF_FIRST_PASS_REVIEW.md` records Architecture/Security questions for the proposed complete-history proof extension: immutable manifest snapshot, trust bootstrap, checkpoint namespace/epoch, historical key revocation, canonicalization/domain separation, pagination non-omission, receipt/manifest binding, unknown checkpoint outcomes, failure-domain independence and proof-artifact privacy/retention.
- `W1_TIA_AUDIT_DELIVERY_WITNESS_BOUNDARY_REVIEW.md` confirms that TIA reconciliation/model-usage relays establish append-or-confirm to Foundation only; they do not establish independent witness acceptance, authenticated receipts, complete-history inclusion or recovery-source retention. It distinguishes the in-memory witness test double and in-memory anchor tests from production durability.
- These are source-backed review artifacts, not new GAP identifiers, implementation approvals or independent assurance. GAP-08/GAP-09 dispositions remain as recorded in §7; W1 1B and Issue #521 remain OPEN. No crypto algorithm, provider, trust root, KMS/HSM, key custody, runtime API or production service is selected.


## 10. Architecture/Security decision register for W1 1B — 2026-12-03

**Purpose and status:** this is a bounded decision inventory derived from the History-Proof, production witness, recovery-source and anchor-operations contracts. The provider-neutral reference cryptographic profile is selected in History-Proof contract §7.1 and summarized in §13 below. Remaining production trust-root custody, provider, independent recovery/checkpoint, operational and acceptance decisions remain OPEN. This is not production authorization or independent security assurance.

| Decision area | Decision/evidence required | Functional decision gate |
|---|---|---|
| Trust bootstrap and authority | **Selected for reference conformance:** pin the initial verifier trust root through an independently controlled deployment/release channel; root-signed delegations bind signing keys to exact scope, purpose and sequence range. Production root-key custody, deployment controls and root-compromise recovery remain open. | Reference profile selected; production custody/recovery requires Security + Operations and applicable Owner gate |
| Immutable manifest snapshot | **Selected for reference conformance:** signed manifest binds exact scope/epoch, trusted start checkpoint, sequence range, entry/page counts, ordered page-chain root and terminal sequence/hash. Production source-cut and retention guarantees remain open. | Reference profile selected; source snapshot guarantees remain open |
| Canonicalization and domain separation | **Selected:** RFC 8785 JCS over constrained I-JSON values, SHA-256 domain-separated digests and Ed25519 signatures. Distinct v1 domain labels are fixed in History-Proof contract §7.1; existing runtime JSON bytes remain unchanged. | Resolved for reference conformance; implementation/vector tests remain |
| Pagination and completeness | **Selected for reference conformance:** ordered SHA-256 page-digest chain committed by the signed manifest; exact page/count/range continuity and duplicate/omission/reorder rejection. Production source enumeration and independent completeness evidence remain open. | Reference profile selected; conformance implementation remains |
| Receipt binding and verification | **Selected for reference conformance:** Ed25519-signed final receipt binds exact intent/event, scope, stream/epoch, sequence, hashes, COMMITTED state, witness version, manifest/checkpoint and signer key ID. Missing/invalid/untrusted evidence fails closed. | Reference profile selected; conformance implementation remains |
| Checkpoint namespace and monotonicity | **Selected:** strict monotonic compare-and-set within Group + stream + epoch; same sequence/different digest is a hard conflict; unknown writes resolve by reading the same candidate; epoch transition binds the prior trusted checkpoint. | Resolved for reference semantics; independent production custody remains open |
| Historical key lifecycle | **Selected for reference conformance:** root-signed, scope- and sequence-bound Ed25519 key delegations; explicit sequence cutover for rotation; revocation uses an effective sequence/compromise boundary. Production root custody, signer operators, KMS/HSM and key recovery remain open. | Reference semantics selected; production custody/recovery requires Security + Operations and applicable Owner gate |
| Recovery-source independence | Define independent source authority and failure domain, required scope/epoch/high-water/digest evidence, cross-check classifications and how witness history is reconciled with recovery records without treating either as a substitute. | Architecture + Security + Operations; Issue #455/Phase 6 gate |
| Failure-domain and administrative separation | Demonstrate that source audit, witness, checkpoint, recovery evidence and their administrative credentials/storage do not share an unexamined common-mode failure or unilateral rewrite authority. | Security + Operations + Architecture |
| Proof privacy and retention | Define payload minimization, metadata exposure, access control, retention/deletion/legal-hold rules and confidentiality of manifests, receipts and proof artifacts. No numeric retention period is proposed. | Security + Operations; Owner gate if legal/contractual or cost commitments arise |
| Adversarial and operational acceptance | Specify evidence for tamper, replay, omission, reorder, truncation, duplicate conflict, unknown write response, checkpoint skew, isolated restore, trust-root compromise and independent reviewer verification. | Security + Operations + Architecture; Owner acceptance remains required for launch gates |

**Resolution rule:** record remaining decisions and evidence in the existing governing contract(s), with explicit scope and authority. The reference cryptographic profile is selected in History-Proof contract §7.1; do not create parallel contracts/APIs or implement production providers, live trust roots, checkpoint/recovery services or key custody while their separate gates remain open.

**Governance boundary:** W1 1B and Issue #521 remain OPEN. Issue #455/Phase 6 remains gated. Any provider selection, paid service, legal/contractual commitment, ownership transfer, material key-custody or critical-permission change remains subject to the applicable Owner approval. This inventory does not request or imply Owner approval.


## 11. Current-main reconciliation — PR #786, #800 and #801

- PR #786 is the refreshed successor to PR #761; PR #761 is closed as superseded. Do not treat #761 as an active review branch.
- PR #800 adds the decision inventory in §10; it remains a review inventory, not an approved contract or implementation authorization.
- PR #801 reuses the existing shared `SQLiteSchemaMigrationRunner` for TIA Counterparty SQLite reference persistence. Its exact-head Final Enterprise Batch run [47055894752](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47055894752) passed. This does not change the GAP-06/GAP-07 bridge/reconciliation status or satisfy W1 acceptance.
- Latest application-code baseline is `0e728569359279a1685e715b32d3441da48a9d3a`; live-main documentation baseline at branch creation is `1e5b7864354595699b4b5f5a3b29339a616b7750`.


## 12. PR #810 — Foundation enumeration source review closeout (2026-12-03)

- PR #810 merged as `e70145a644b4990dd8f9339e2ccc74c25dda2789`; exact tested head `2bfabefda6c273842cab4451bc055b2b74948b00`.
- Exact-head Final Enterprise Batch [47201648968](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47201648968): **976 passed, 0 failures, 0 errors, 0 skipped**; D01-D09 acceptance passed. PR Activity Ledger [47201648808](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47201648808) succeeded.
- Post-merge Activity Ledger [47201850171](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47201850171) succeeded on retry after transient HTTP 500.
- The source review establishes that current Foundation audit enumeration has no bounded pagination, cursor, snapshot token, high-water mark or completeness assertion. Absence from current filtered results is therefore not a confirmed gap; classify UNKNOWN/NOT_PROVABLE without separately approved complete-enumeration evidence.
- Group Tool witness remains a distinct event/sink/coordinator path; TIA relays append/confirm Foundation events only. No API, schema, runtime, bridge, reconciler, provider, cryptographic or permission change is approved.
- GAP-06/GAP-07 and W1/#521 remain open; Phase 6/#455 and Group W7 remain gated.


## 13. Selected History-Proof reference profile — 2026-12-04

The delegated project technical authority has selected the provider-neutral reference-conformance profile recorded in `docs/architecture/AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md` §7.1:

- RFC 8785 JCS over constrained I-JSON values for proof serialization; SHA-256 for domain-separated digests; Ed25519 for manifest and final-receipt signatures.
- Ordered SHA-256 page-digest chain committed by the signed manifest; strict page/count/range continuity checks.
- Initial verifier trust material is pinned through an independently controlled deployment/release channel. Root-signed, scope- and sequence-bound key delegation/rotation/revocation is the reference trust model.
- Checkpoints are monotonic within the Group + stream + epoch namespace; epoch changes require an authenticated transition from the prior trusted checkpoint.

This resolves the algorithm/canonicalization design choice for deterministic reference conformance. It does **not** select production root-key custody, KMS/HSM, signer provider, checkpoint/recovery provider, hosting, retention values or administrative operators. It does not change the existing append-witness runtime port or its Python JSON serialization. No production key, provider or deployment is authorized.

**Remaining W1 1B work after PR #814–#830:** formally review/approve the existing contracts; determine the Foundation event-class bridge boundary; integrate reference verification only after approval; establish independent recovery/checkpoint custody and source retention/completeness evidence; and complete restore/operations acceptance. W1/#521, Phase 6/#455 and Group W7 remain open/gated.


### 13.1 Reference primitive implementation checkpoint — PR #814

The first isolated reference implementation now exists in `src/group_operating_systems/tools/audit_witness_proof.py`: strict JSON parsing, RFC 8785 JCS canonicalization, fixed domain-separated SHA-256 digests, and Ed25519 sign/verify. The implementation is not connected to the current append-witness coordinator or TIA/Foundation relay. It uses an optional `audit-proof` dependency extra; no production key material or provider is involved.

Exact PR head `1b3b4220cfec6b7b7342e8ca6407bc1a463b0958` passed 58 focused Audit Witness Conformance tests and the 976-test Final Enterprise Batch Acceptance. The focused vectors cover RFC 8785 number and UTF-16 sorting behavior, RFC 8032 Ed25519, domain separation, invalid signatures and strict JSON rejection. This does not yet implement or prove manifest/page/receipt completeness, independent checkpoints, recovery-source independence or production trust/key custody. W1/#521 remains OPEN.


### 13.2 Manifest/page/receipt validation merged — PR #815

PR #815 merged as `3a47389f3bb3b6887ad23c04014adf04c596acc0`. The reference layer verifies the signed manifest against an explicitly resolved key ID and exact trusted checkpoint; validates page-chain digest, manifest binding, page numbering, cursor/end marker, count/range continuity, event uniqueness, sequence/previous-hash continuity, terminal hash and root; and verifies signed final receipts against exact event/intent/scope/sequence/hash/state/witness-version/manifest/checkpoint values.

Exact-head results: 72 focused conformance tests and 976 enterprise acceptance tests passed. This does not implement key delegation/revocation trust resolution, epoch transitions, independent checkpoint/recovery services, production adapters or operational acceptance. W1/#521 remains OPEN.


### 13.3 Key lifecycle and epoch-transition validation merged — PR #817

PR #817 merged as `9d90492b8467c9d07a275c4c06c633365d3cca83`. Reference verification now includes public-key-derived domain-separated Ed25519 key IDs; root-signed scope/epoch/purpose/sequence-bound delegations; root-signed revocations with known-boundary sequence cutover or fail-closed unknown-boundary semantics; and root-signed epoch transitions bound to the exact prior checkpoint, advancing one epoch and creating an explicit sequence-zero checkpoint that carries the prior terminal hash.

Exact-head CI: 87 focused witness conformance tests and 976 Final Enterprise Batch tests passed. Root private-key custody, root-key rotation, production signer/provider, independent checkpoint/recovery, source retention/completeness and operational acceptance remain open. W1/#521 remains OPEN.


## 14. Independent recovery package reference verifier — PR #820



## W1 recovery-source reference verification — PR #820 merged (2026-12-04)

PR #820 merged as `56b8d490516a28f97751ed5a44e975454fd5146a` from exact tested head `f3a15185f10b3a03f11ff94e1f4f4a31f33db993`. The new `audit_recovery_source.py` module defines the provider-neutral `AuditRecoverySource` port, immutable payload-free recovery records that preserve the existing Group Tool audit event serialization/hash format, manifest-pinned enumeration, and signed recovery package verification. A signed manifest binds the exact trusted starting checkpoint, source/scope/stream/epoch, complete sequence range/count, terminal event hash, ordered record root and signing key ID. The verifier fails closed on omissions, duplicates, reordering, scope/hash mismatch, altered/non-canonical envelopes, signature/key mismatch and checkpoint substitution.

Exact-head evidence: Audit Witness Conformance run `47271608635` — **99 passed**; Final Enterprise Batch run `47271608643` — **976 passed, 0 failures, 0 errors, 0 skipped**. Post-merge Project Activity Ledger run `47271751124` succeeded.

**Limits / next dependency:** this is a pure reference verifier and port declaration, not a durable recovery-source adapter. It does not prove independent administration/failure domain, durable acknowledgement, retention, anti-rollback storage, backup/restore, receipt authenticity, production restore authorization or provider operation. W1/#521 and Phase 6/#455 remain OPEN; Group W7 and TIA production integration remain gated. Next dependency-safe increment: provider-neutral recovery write receipt and restore-state reconciliation semantics with failure-window tests, still without a production provider or runtime cutover.


## 15. Recovery write receipt and witness reconciliation — PR #822


## W1 recovery acknowledgement and witness reconciliation — PR #822 merged (2026-12-04)

PR #822 merged as `771c3fb6788bd8230fe9468932ca9009908cfec4` from exact tested head `d422be6848fac5084abbc49d54a5ce19fe79ab34`. The recovery-source port now returns a signed, domain-separated write receipt binding the exact immutable record digest and source/scope/stream/epoch/sequence/event identity; verification checks the actual public key against the resolved key ID. A separate reconciliation helper cross-checks a verified recovery package against independently verified witness entries, including exact scope, sequence, event/intent IDs, previous/event hashes and single-manifest consistency. Package export is explicitly pinned to a manifest ID.

Exact-head evidence: Audit Witness Conformance run `47272639635` — **109 passed**; Final Enterprise Batch run `47272639535` — **976 passed, 0 failures, 0 errors, 0 skipped**. Post-merge Project Activity Ledger run `47272782086` succeeded.

**Limit:** signed `DURABLE` receipt authenticates a source assertion; it does not prove physical durability or independent administration. No durable adapter, independent failure/admin domain, retention, anti-rollback storage, backup/restore service, scheduler, provider or production restore integration exists. W1/#521 and Phase 6/#455 remain OPEN; Group W7 and TIA production integration remain gated.


## 16. Fail-closed restore-state assessment — PR #824


## Fail-closed restore-state assessment — PR #824 merged (2026-12-04)

PR #824 merged as `25d5384a7b89cfba46220d7ee05aaa20ab5c69fe` from exact tested head `3cbfb5ff89126a80317f74d51e556b980e9d7f60`. The recovery reference layer now classifies local restore candidates against independently verified recovery and witness histories: verified match, local backup behind/ahead of trusted high-water, local sequence gap/duplicate, local/recovery conflict, witness/recovery high-water mismatch, and recovery/witness conflict. **Every result retains `append_blocked=true`**, including VERIFIED_MATCH; the assessment cannot authorize restore or resume append.

Exact-head evidence: Audit Witness Conformance run `47273232452` — **117 passed**; Final Enterprise Batch run `47273232466` — **976 passed, 0 failures, 0 errors, 0 skipped**. Post-merge Project Activity Ledger run `47273369809` succeeded.

**Limits:** reference diagnostic policy only; no database restore mutation, append-gate integration, durable recovery adapter, independent admin/failure domain, retention, anti-rollback storage, backup/restore service, provider or production activation. W1/#521 and Phase 6/#455 remain OPEN; Group W7 and TIA production integration remain gated.


## 17. Recovery write crash-window resolver — PR #826


## Recovery write crash-window resolver — PR #826 merged (2026-12-04)

PR #826 merged as `e78aad8858da7c67ebeccfbd19f65b4c442c9c78` from exact tested head `d47c64688d525d5bc3a7c67595e11c2c450fab73`. The reference layer now derives deterministic idempotency keys from immutable recovery identity and record digest, then resolves uncertain writes with FOUND / NOT_FOUND / UNAVAILABLE semantics. Only authoritative NOT_FOUND permits retry using the same key and exact record; FOUND without a verified receipt requires receipt verification; conflicting/contradictory evidence is quarantined; unavailable outcomes remain unknown. A valid signed DURABLE receipt acknowledges the source assertion, but every result keeps `append_blocked=true`.

Exact-head evidence: Audit Witness Conformance run `47273846168` — **128 passed**; Final Enterprise Batch run `47273846053` — **976 passed, 0 failures, 0 errors, 0 skipped**. Post-merge Project Activity Ledger run `47273972792` succeeded.

**Limits:** reference state machine only; no retry scheduler, durable adapter, outbox transaction, provider idempotency, runtime append coordination, restore execution or production activation. W1/#521 and Phase 6/#455 remain OPEN; Group W7 and TIA production integration remain gated.


## 18. Recovery-source crash/snapshot fault injection — PR #828


## Recovery-source crash/snapshot fault-injection conformance — PR #828 merged (2026-12-04)

PR #828 merged as `e1fbc48ae849a5e05bac95f3fa59b0419be2662f` from exact tested head `9c8239f8163aaf528fc70f97a81759c2df826232`. A deterministic test-only fake now injects response loss after record/receipt creation, verifies recovery through stable event lookup and same-key retry, proves identical retry idempotency and conflicting stable-identity content rejection, and checks that pagination remains pinned to its original manifest after later appends. The fake is test-only and does not represent durable or independent storage.

Exact-head evidence: Audit Witness Conformance run `47274352046` — **132 passed**; Final Enterprise Batch run `47274351989` — **976 passed, 0 failures, 0 errors, 0 skipped**. Post-merge Project Activity Ledger run `47274492495` succeeded.

**Limits:** no production adapter/provider, durable storage, independent admin/failure domain, retention, anti-rollback, backup/restore service, retry scheduler, or runtime append/restore integration. W1/#521 and Phase 6/#455 remain OPEN; Group W7 and TIA production integration remain gated.


## 19. Monotonic recovery checkpoint / anti-rollback — PR #830


## Monotonic recovery checkpoint / anti-rollback reference — PR #830 merged (2026-12-04)

PR #830 merged as `e07269f3210a96fb6fb7a2316c6f9a55422499eb` from exact tested head `abb9f3f89dccaf7ced59dd7bb0b2befef7b94732`. Added a domain-separated source-signed checkpoint bound to the exact recovery manifest ID/root, terminal sequence/hash, source/scope and prior checkpoint lineage. Same-epoch advancement must strictly increase sequence from the exact prior checkpoint; a new epoch requires a separately verified root-authorized transition checkpoint, advances exactly one epoch and carries the prior terminal hash at sequence zero. Rollback, skipped epochs, checkpoint/manifest substitution and public-key/key-ID mismatch fail closed.

Exact-head evidence: Audit Witness Conformance run `47275105184` — **139 passed**; Final Enterprise Batch run `47275105132` — **976 passed, 0 failures, 0 errors, 0 skipped**. Post-merge Project Activity Ledger run `47275263238` succeeded.

**Limits:** reference anti-rollback semantics only; no independent checkpoint database, WORM/TPM/HSM, separate administrative domain, provider, durable service or production integration. W1/#521 and Phase 6/#455 remain OPEN; Group W7 and TIA production integration remain gated.


## 20. Monotonic recovery checkpoint / anti-rollback — PR #830


## Monotonic recovery checkpoint / anti-rollback reference — PR #830 merged (2026-12-04)

PR #830 merged as `e07269f3210a96fb6fb7a2316c6f9a55422499eb` from exact tested head `abb9f3f89dccaf7ced59dd7bb0b2befef7b94732`. Added a domain-separated source-signed checkpoint bound to the exact recovery manifest ID/root, terminal sequence/hash, source/scope and prior checkpoint lineage. Same-epoch advancement must strictly increase sequence from the exact prior checkpoint; a new epoch requires a separately verified root-authorized transition checkpoint, advances exactly one epoch and carries the prior terminal hash at sequence zero. Rollback, skipped epochs, checkpoint/manifest substitution and public-key/key-ID mismatch fail closed.

Exact-head evidence: Audit Witness Conformance run `47275105184` — **139 passed**; Final Enterprise Batch run `47275105132` — **976 passed, 0 failures, 0 errors, 0 skipped**. Post-merge Activity Ledger run `47275521070` succeeded; the PR Activity Ledger run `47275521386` succeeded on retry attempt 2 after transient GitHub API conflict/anti-abuse responses.

**Limits:** reference anti-rollback semantics only; no independent checkpoint database, WORM/TPM/HSM, separate administrative domain, provider, durable service or production integration. W1/#521 and Phase 6/#455 remain OPEN; Group W7 and TIA production integration remain gated.


---

## 21. Current-main technical reconciliation after PRs #814–#830 — 2026-12-04

**Review disposition:** source-backed engineering reconciliation by the project technical assistant. This is not independent assurance, formal Architecture/Security/Operations sign-off, approval of a runtime contract, W1 acceptance or production authorization.

### 21.1 Exact current implementation boundary

| Path / capability | Current verified behavior | Boundary that remains |
|---|---|---|
| `src/group_operating_systems/tools/audit_witness_proof.py` | Strict JSON/I-JSON validation, RFC 8785 JCS canonicalization, fixed domain-separated SHA-256 digests, Ed25519 sign/verify and key IDs | Reference primitive module; not wired into `AuditAppendWitnessCoordinator`, Foundation audit relay or production trust/key service |
| `src/group_operating_systems/tools/audit_witness.py` | Existing five-operation append protocol: read intent/head, prepare, finalize and list prepared intents; coordinator retains PREPARED → local append → COMMITTED semantics | No complete committed-history enumeration or authenticated production receipt/history interface; concrete store remains test-only |
| `src/group_operating_systems/tools/audit_recovery_source.py` | Provider-neutral `AuditRecoverySource` port; signed payload-free recovery records/manifests/write receipts/checkpoints; manifest-pinned enumeration, package verification, recovery/witness reconciliation, restore-state assessment and recovery-write outcome resolver | `create_recovery_record` accepts `PreparedGroupToolAuditEvent`; this reference recovery model currently covers the separate Group Tool audit event shape, not Foundation `AuditEvent` records. No independent durable adapter or checkpoint CAS store |
| `src/group_foundation/repository.py` / `sqlite_repository.py` | Foundation `AuditEvent` and append/list APIs remain the source-of-record boundary; fields include event ID, actor, action, resource, scope key, outcome, reason, timestamp and correlation ID | No event-class ID/schema version, source-outbox identity, witness stream/epoch/sequence, receipt binding, stable cursor/snapshot token or completeness/high-water assertion in the current list contract |
| `src/tia/agents/reconciliation_outbox.py` and `model_usage_audit.py` | TIA source outboxes relay payload-minimized events to Foundation audit with append-or-confirm and source-owned acknowledgement | No witness intent/receipt or complete-history proof is created by these relays |
| `src/group_operating_systems/tools/foundation_context.py` | `FoundationWitnessedGroupToolAuditSink` witnesses Group Tool audit through its own SQLite sink and coordinator | It is not a bridge over Foundation `audit_events`; do not infer all Foundation events are witnessed |

### 21.2 GAP-06 — Foundation event-class bridge remains a contract decision

PRs #814–#830 improve the verifier and recovery reference layer but do not change the two audit authorities or connect them. The recovery-source record factory currently consumes `PreparedGroupToolAuditEvent`, so it cannot be reused as a Foundation-event adapter without an explicitly approved event mapping and immutable envelope contract.

Before any runtime bridge, Architecture/Security must resolve in the existing contracts:

1. Event-class policy authority and change control: who owns the versioned classification of Foundation producer families as witness-required, Foundation-only or excluded. The current producer-family inventory is unclassified; dynamic `action`/`resource_type` values are not an adequate policy by themselves.
2. Canonical correlation envelope: stable source store/outbox ID and event ID, Foundation event ID, immutable digest/canonicalization version, exact Group/Company/Business scope, event class/schema/policy version, stream/epoch mapping and witness intent/receipt references. The source event itself remains immutable.
3. Source acknowledgement semantics: Foundation and source outbox keep their own transaction owners. For witness-required classes, source terminal acknowledgement must await exact Foundation event plus verified committed witness evidence; unknown/unavailable outcomes remain pending/quarantined. No cross-store atomicity claim.
4. Stream/epoch mapping and authorization: one stable mapping for each governed event class and exact scope; no implicit global stream or automatic epoch creation.
5. Quarantine/replay authority and reviewer separation: reuse existing governed incident/evidence/workflow controls; no parallel audit/outbox or self-approved replay.

No policy classification or runtime bridge is approved by this review.

### 21.3 GAP-07 — Foundation read API cannot prove complete inventory

The current `RegistryRepository.list_audit_events` filters by correlation/resource fields and has no bounded cursor, snapshot token, stable ordering boundary or source high-water/completeness proof. `SQLiteRegistryRepository` ordering by `occurred_at, rowid` is not a durable cross-store cursor. The current TIA source relay snapshots are bounded operational health, not full source enumeration. The Group Tool witness manifest is a separate stream and cannot prove Foundation event completeness.

The first reconciler contract must therefore remain read-only and require each source adapter to return:

- exact scope, source/store identity, event class/schema version and declared sequence/time range;
- stable immutable event/source IDs and canonical digests (never raw payloads);
- a source-issued snapshot/high-water token and explicit completeness status;
- deterministic cursor pagination pinned to the same snapshot;
- observation time and any retention/query/permission limitation.

Cross-store reads are not assumed atomic. The result vocabulary remains **CONFIRMED_MATCH**, **CONFIRMED_GAP**, **CONFLICT** and **UNKNOWN/NOT_PROVABLE**. A missing row is a confirmed gap only when both sides' relevant enumerations are complete for the same declared scope/range; partial pages, stale or inconsistent watermarks, permission denial, retention expiry or unavailable sources force UNKNOWN. The reconciler must never acknowledge, mutate, repair, synthesize, delete, advance a checkpoint or release append.

### 21.4 GAP-08/GAP-09 — reclassify reference progress, preserve production gates

- **GAP-08:** reference canonicalization/signature primitives, manifest/page/receipt verification and key delegation/epoch validation are implemented by #814–#817; recovery package, signed write receipts and cross-checks by #820/#822; signed checkpoint lineage by #830. These remain disconnected from the existing append-witness runtime and Foundation/TIA relay. The five-operation append port is unchanged.
- **GAP-09:** restore-state assessment (#824), recovery-write outcome resolution (#826), test-only crash/snapshot injection (#828) and monotonic signed checkpoint verification (#830) now exist. There is still no independent durable checkpoint compare-and-set service, no tested checkpoint-write committed/lost-response read-back after restart, no independent recovery adapter, and no authorized restore execution/cutover.
- A signed `DURABLE` recovery receipt authenticates the source assertion; it does not independently prove physical durability, retention completeness or administrative independence.
- The selected RFC 8785 / SHA-256 domain-separated / Ed25519 profile is for reference conformance only. Production trust-root custody, signer/provider, KMS/HSM, checkpoint/recovery provider, retention and operators remain unselected.

### 21.5 Next dependency-safe work

1. D05 completes the exact Foundation producer/action/control-objective schedule under the recorded EC-01–EC-12 class boundaries and resolves the immutable fingerprint preimage / `reason` treatment with D04.
2. D02 refines the exact-scope resolver, source-specific stream/epoch contract, and snapshot-pinned GAP-07 enumeration semantics, including adversarial cursor/completeness cases.
3. D01 defines operational UNKNOWN/quarantine/incident ownership and same-identity resolution; D04 completes provenance/minimization review.
4. Architecture/Security reviews the concrete source-specific contracts after those inputs. The bounded internal guardrail review is complete with conditions for continued drafting only.
3. Reconcile the GAP-08/09 reference code with the History-Proof and Recovery-Source contracts; add only missing reference tests if a specific uncovered failure hypothesis is identified. Do not repeat the 139 existing focused tests without such a hypothesis.
4. Operations review of independent source/checkpoint administration, retention evidence, restore decision roles and actual drill requirements under #455/Phase 6.
5. Keep W1/#521 open and W2/VS-01 blocked until the complete W1 gate is accepted. TIA production integration remains after Group W7.



### 21.6 Owner-approved responsibility allocation — DEC-W1-001 (2026-12-04)

The Owner approved the functional responsibility allocation. This approval resolves the ownership question only; it does not approve the detailed event taxonomy, technical contracts, runtime changes or operational/production acceptance.

| Concern | Approved responsibility | Boundary |
|---|---|---|
| Event-class catalogue and control policy | **D05 Legal & Governance** — policy steward | D05 authors and maintains the catalogue/control objectives and legal/compliance mapping. The detailed taxonomy and material policy changes remain subject to applicable Architecture/Security review and reserved Owner approval. |
| Technical envelope, schema, source adapters, witness verifier and reconciliation | **D02 Technology & AI Systems** — technical custodian | D02 designs versioned provider-neutral contracts and implements only approved technical controls. This does not authorize a Foundation-to-witness bridge, schema/API change, provider, credential or deployment. |
| Operational acknowledgement, exception/quarantine/replay coordination, incidents and runbooks | **D01 Operations & Organizational Management** — operational workflow owner | D01 defines and operates approved workflows; it does not grant permissions or independently authorize replay/restore. |
| Records lifecycle | **D04 Learning, Development & Knowledge Management** — consulted | D04 advises on records lifecycle; D05 defines legal/compliance constraints; D02 implements approved technical retention controls. No retention period, deletion rule or legal hold is selected here. |
| Independent control assurance | **AD-040** — independent assurance function | Reviewer personnel and reporting must be separated from policy authors, implementers and operators. D05 must not assure its own policy work. |
| Shared service delivery | **AD-073** — reuse Group shared services | No duplicate per-department or per-business audit/witness platform is created. |

**Approved RACI by gap:**

- **GAP-06:** D05 owns policy stewardship for event classes/control objectives; D02 owns technical bridge/contract design; D01 owns acknowledgement and operational exception workflow; D04 is consulted on records lifecycle; AD-040 independently assures the design/evidence; Owner retains reserved policy/risk approval.
- **GAP-07:** D05 owns evidence/completeness control criteria; D02 owns source-enumeration contracts and read-only reconciler design; D01 owns exception/incident workflow; D04 is consulted on records/retention; AD-040 independently tests/assures; Owner retains reserved acceptance where required.
- **GAP-08/GAP-09:** D02 owns technical integration design; D05 owns governance/risk/retention policy; D01 owns operational restore/incident workflow; D04 is consulted on records lifecycle; AD-040 independently assesses evidence; Owner retains reserved production/trust/retention/restore decisions.
- **GAP-10:** D05 owns policy/control objectives; D02 owns technical health/evidence integration design; D01 owns incident and escalation workflow; AD-040 independently assesses control evidence; Owner retains reserved risk/production decisions.

**Execution order:** D05 drafts the event-class catalogue; D02 drafts the versioned technical envelope/correlation contract; D01 drafts acknowledgement/quarantine/replay operational states; D04 reviews records lifecycle; D05 supplies legal/compliance constraints; D02 maps approved retention requirements to technical controls. Architecture/Security review the combined contracts and AD-040 provides independent assurance before any separately approved implementation increment.

The detailed boundary is maintained in `docs/implementation/W1_AUDIT_EVENT_CLASSIFICATION_AND_RESPONSIBILITY_CONTRACT.md` and DEC-W1-001 in the Decision Register. This decision does not approve an event taxonomy, schema, runtime bridge/reconciler, permission, replay authority, retention value, production provider/key custody, restore execution or phase acceptance.

### 21.7 Remaining contract gates after DEC-W1-001

1. D05 to draft the event-class catalogue from the actual source event producers and approved governance/legal requirements; do not invent classes or treat code event names as policy.
2. D02 to map Foundation `AuditEvent` and Group Tool `PreparedGroupToolAuditEvent` without assuming a bridge, and propose immutable correlation/identity fields and versioning.
3. D01 to define source acknowledgement states and the UNKNOWN/quarantine/replay/incident lifecycle; replay and restore authorization remain separately controlled.
4. D04/D05/D02 to complete records-lifecycle, legal-retention and technical-control review without selecting a retention period.
5. Architecture/Security review the combined GAP-06/GAP-07 contracts; AD-040 independently assesses evidence and separation of duties.
6. Keep GAP-06/GAP-07, W1/#521, Phase 6/#455 and Group W7 open/gated until their full exit criteria are evidenced and accepted.


### 21.8 Source-backed producer inventory for D05 — 2026-12-04

A bounded current-main source inventory is recorded in `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md`. It groups representative Foundation audit producers and their observed `action` values/templates, TIA audit/outbox relay families, and the separate Group Tool `PreparedGroupToolAuditEvent` model. The inventory is descriptive source evidence only.

- Foundation `AuditEvent.action` is currently producer-defined; the inspected model has no explicit policy-class ID or schema-version field.
- TIA reconciliation/provider-usage/model-usage relays append Foundation `AuditEvent` records; this does not make those events witnessed by the separate Group Tool coordinator.
- Group Tool witnessed events use a distinct immutable envelope with stream/sequence/hash fields and payload-free tool metadata; this is not the Foundation `AuditEvent` schema.
- Dynamic action templates and implementation-specific names must not be promoted automatically to policy classes.
- D05 must derive policy classes from approved control objectives and source specifications; this inventory does not select taxonomy values or event coverage requirements.

**Boundary:** the inventory is bounded to the listed inspected source paths and current-main revisions; it is not asserted to be a complete repository-wide census. No runtime/API/schema, bridge, reconciler, retention value, permission, provider or production change is authorized. GAP-06/GAP-07 and W1/#521 remain open.


### 21.9 D05 proposed event-class catalogue — 2026-12-04

A review-only candidate catalogue is recorded in `W1_D05_PROPOSED_AUDIT_EVENT_CLASS_CATALOGUE.md`. It proposes policy-class groupings over the bounded producer/action inventory, with draft control objectives and explicit source/evidence-path distinctions.

- The candidate taxonomy is **Proposed**, not approved. D05 must review class boundaries and control objectives against source requirements and applicable legal/compliance constraints.
- D02 validates producer/action mapping and drafts technical schema only after D05 disposition; D01 reviews operational states; D04 reviews records lifecycle; AD-040 independently assures the control design.
- No severity/sensitivity levels, mandatory witness coverage, retention/deletion/legal-hold rules, exceptions or production controls are assigned.
- Dynamic action templates and the bounded producer list remain incomplete pending repository-wide call-site enumeration.
- GAP-06/GAP-07 and W1/#521 remain open; all Phase 6, Group W7 and TIA-after-W7 gates remain unchanged.


### 21.10 Dynamic audit action values — bounded call-site enumeration

The D05 catalogue now lists observed concrete values for selected dynamic producer templates, based on current-main call-site inspection:
- Registry creation and Owner-attributed registry writes: `group`, `company`, `business`, `legal_entity`, `department`, `employee`, `role`, `assignment`, `principal_identity`, `reporting_relationship`.
- Evidence actions: `register`, `integrity_check`, `metadata_read`, `integrity_verify`.
- Catalog approval: `case.created`, `case.read`, `events.read`, `submitted`, `reviewed`, `ceo_decision`, `director_decision`, `withdrawn`.
- Task output review: `accepted`, `rejected`; related fixed actions include `output.submit`, `output.submit.replay`, `output.review_queue.read`.
- TIA provider reconciliation: `settle_confirmed_result`, `release_confirmed_not_executed`.
- TIA provider usage: `settled`, `reservation_recorded`, `released_before_invocation`.
- TIA model usage: `reservation_created`, `released_before_invocation`, `invocation_counted`, `invocation_outcome_uncertain`.

This is a bounded current-call-site enumeration, including the ten current Owner-write resource types routed through `_audit_owner_registry_write()`. It is not a repository-wide census. It does not assign policy class, risk/severity, sensitivity, witness coverage or retention. Dynamic action families outside the inspected producers remain open. D05 disposition and D02 source validation are still required.


### 21.11 Separate secret-access audit model

Current-main source review identified `SecretAccessAuditEvent` in `src/group_foundation/secrets.py` as a third distinct audit-like model alongside Foundation `AuditEvent` and Group Tool `PreparedGroupToolAuditEvent`. It records secret reference, scope, actor, action, outcome, optional version and time. Its actions include `secret.write`, `secret.activate`, `secret.read`, `secret.list_versions`, and `secret.retire`; its included in-memory audit store is test/development only. D05 must decide its policy-class relationship; no durable evidence bridge or production secret service is inferred.


### 21.12 TIA commercial application actions

The current `src/tia/application.py` call sites emit Foundation audit actions for request, counterparty, evidence, discovery, website inspection, verification, RFQ creation/read/submission/dispatch, offer receive/read, analysis, risk review and report generation. The exact action list is recorded in §3.3 of `W1_D05_PROPOSED_AUDIT_EVENT_CLASS_CATALOGUE.md` and §3.1 of `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md`.

D05 should review lifecycle boundaries and whether read actions are control-significant. A recorded `tia.rfq.dispatch` application action is not by itself proof of successful external delivery; delivery evidence must be separately established. No outbound automation or external dispatch authority is changed by this inventory.

## 22. Current-main GAP-06 / GAP-07 design disposition — 2026-12-08

**Review baseline:** `main` = `2d406c78032d767da5d4e6457fb3d0b23a384996`.

The Owner-delegated internal Architecture/Security review of the D02 source-specific proposal is **ACCEPT WITH CONDITIONS for continued contract drafting only**. This is an internal Owner-led disposition under DEC-AUTH-001, DEC-W1-001 and DEC-GROUP-003; no independent certification is claimed, and an external independent assessor is not an internal delivery prerequisite for this private project.

D05 policy-class boundaries EC-01–EC-12 are recorded with conditions; the EC-01 matrix row has been corrected to cite D05-W1-EC01-001. This is not an exhaustive Foundation producer/action schedule. The bounded D05 source reconciliation explicitly leaves exact call-site/action/outcome/scope coverage incomplete.

Current-main source facts revalidated: Foundation `AuditEvent` remains separate from Group Tool witness, TIA source outboxes and SecretAccessAuditEvent; `RegistryRepository.list_audit_events` still lacks event-ID/scope filters, bounded cursor, pinned snapshot, high-water and completeness assertion; SQLite ordering remains `occurred_at, rowid`; the Group Tool witness port remains a distinct five-operation protocol. PR #1073's denial-preservation correction fixes the selected scoped-denial append-masking path but its diagnostic is not an alert-delivery guarantee. PR #1075's backup snapshot correction does not establish Foundation history enumeration.

**Conditions still open:**
- D05 exact producer/action/control-objective schedule and D05/D04-approved fingerprint preimage / `reason` treatment;
- D02 authoritative exact-scope resolver for Foundation `scope_key`, source-specific stream namespace/partition/epoch, and trust-boundary design;
- GAP-07 immutable snapshot-bound enumeration with deterministic ordering, stable cursor, declared counts, terminal proof and ordered integrity root;
- adversarial tests for same-identity changed content, cursor/snapshot substitution, concurrent appends, incomplete enumeration and UNKNOWN/conflict handling;
- trust bootstrap, key lifecycle, independent checkpoint authority and common-mode failure-domain analysis;
- D01 operational UNKNOWN/quarantine/incident workflow and D04 provenance/minimization review.

**Non-authorization:** no runtime API/schema/migration, Foundation-to-witness bridge, reconciler, permission, provider, trust root, key custody, retention/export, replay/restore, deployment or production activation is approved. GAP-06/GAP-07 and W1/#521 remain OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.
## 23. D05 bounded Foundation producer/action call-site schedule — 2026-12-08

The bounded draft `W1_D05_FOUNDATION_PRODUCER_ACTION_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md` records **77 direct Foundation `AuditEvent(...)` constructor occurrences across 21 source files** from GitHub code search and direct source inspection. It captures the observed event ID, actor, action, resource, scope and outcome expressions where present.

This is not an exhaustive repository census or an AST/static-analysis proof. Shared helper constructors are listed once; helper callers, dynamic `permission` values, governance/TIA action helpers, registry resource templates, outbox action values, model-usage event types, alternate entry points and non-audited outcome branches remain to be enumerated. Candidate EC labels are not D05 row-level approvals and do not create witness eligibility.

`TaskOutputAuditSink` in `src/group_operating_systems/tasks/outputs.py` is a separate injected Protocol with no direct Foundation `AuditEvent` constructor in that file and no concrete durable sink established by the bounded review. `SecretAccessAuditEvent`, Group Tool witness and other injected ports remain separate source models.

**Next dependency-safe action:** produce a reproducible exhaustive AST/static census or equivalent reviewable enumeration, expand helper callers and dynamic value sets, then complete D05 row-level producer/action dispositions and D02 actor/resource/scope/transaction/acknowledgement mapping. No runtime bridge, reconciler or completeness claim is authorized by this bounded schedule.
## 24. EC-02 shared require_scope caller census — 2026-12-08

The bounded draft `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md` captures 43 actual `require_scope` call expressions across 37 source files from 80 total search matches. Four are direct Foundation access delegations, one GroupToolBroker call is builder-bound to `FoundationGroupToolAuthorizer`, and 38 injected authorizer Protocol calls remain without proven Foundation binding.

The shared producer emits the evaluated permission ID as the action and derives resource/scope fields from the passed Scope. Exact permission IDs, permission-map values, composition-root bindings, all `AccessController.require` callers and alternate denial paths remain open. The schedule is bounded, not exhaustive, and creates no row-level D05 approval or witness eligibility.

PR #1073 preserves the caller-visible denial for the identified `require_scope` / `AccessController.require` paths. Its payload-free diagnostic is not the independent operational exception channel required by EC-02; monitoring/alert delivery remains unproven.

**Next:** prove injected authorizer bindings, enumerate exact permission ID values, inventory `AccessController.require` callers, and complete D05 row-level source/action/outcome dispositions. No runtime bridge or reconciler is authorized.
## 25. EC-02 AccessController.require caller census — 2026-12-08

A bounded source pass records 10 `AccessController.require` calls across two files: four direct FoundationApplication-owned calls and six calls through an injected `access_controller` in `AuthorizedPlatformCommandService` whose concrete Foundation binding is not proven. Four exact permission constants are present in that service; FoundationApplication also accepts dynamic permission arguments and uses one literal `incident:manage`.

These are caller references, not additional event constructors. The shared AccessController producer is already represented in the 77-row direct-constructor schedule. Remaining permission values, composition bindings and transaction/append/ack semantics remain open.
## 26. EC-02 injected authorizer composition-binding gap — 2026-12-08

Targeted source search found no non-test production construction/caller for `OperationsToolServices`, `AuthorizedPlatformCommandService`, `build_operations_tool_adapters` or `build_foundation_group_tool_broker`. The Group Tool Foundation authorizer/builder exist in source, but the builder invocation found is test-only. `AuthorizedPlatformCommandService` is instantiated only in tests in the bounded search.

Thus 38 injected `require_scope` authorizer calls and six injected `AccessController.require` calls remain unbound source candidates, not proven production Foundation event producers. Four direct FoundationApplication calls remain direct source paths; external application lifecycle is not established. See `W1_EC02_AUTHORIZER_COMPOSITION_BINDING_AUDIT_DRAFT_2026-12-08.md`.

**Next:** identify the authoritative production composition root or preserve these as unbound candidates. Do not create new runtime composition as a D05 shortcut.
## 27. EC-02 permission-catalogue action semantics — 2026-12-08

For proven Foundation-bound `require_scope` / `AccessController.require` calls, the event action is the exact permission ID passed by the caller and validated against an active `PermissionDefinition` in `permission_catalog`. Service-local map keys are not the event action. The permission catalogue lifecycle is governed separately under EC-04.

The current runtime permission-catalogue contents were not inspected. Static source scanning can identify caller keys and constants but cannot assert current active catalogue values. For injected authorizer Protocols without proven Foundation binding, Foundation catalogue validation must not be assumed.

## 2026-12-26 model-usage action boundary update

Both the SQLite reference relay and the opt-in PostgreSQL typed relay now refuse to deliver D05 WITNESS_REQUIRED model-usage outcomes through Foundation-only append. `invocation_counted` and `invocation_outcome_uncertain` remain pending and visible in a minimal witness-required inventory. This closes the action-class bypass risk only; it does not implement an EC-10 Foundation-event witness bridge, witnessed-history manifest, independent anchor provider, production recovery or AD-040 assurance. The SQLite relay remains list/append reference-only; the PostgreSQL relay's typed append/read-back contract is bounded to FOUNDATION_ONLY outcomes.
