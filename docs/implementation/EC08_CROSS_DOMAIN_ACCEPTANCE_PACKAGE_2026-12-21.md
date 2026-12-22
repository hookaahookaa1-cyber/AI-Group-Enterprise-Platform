# EC-08 Cross-Domain Acceptance Package — 21 December 2026

**Purpose:** source-grounded handoff for D01, D04, D05, Foundation and Architecture/Security after Owner selection of EC-08 D02 and merge of the ToolBroker source map.  
**Scope:** exact Foundation producer action `tia.tool.invoke`; eight Owner-selected immutable semantic rows.  
**Status:** ENGINEERING ACCEPTANCE PACKAGE / NOT A DECISION / NOT A RUNTIME AUTHORIZATION.

## 1. Baseline

- Owner decision `TIA-DEC-2026-12-21-05` merged in PR #1829 (merge `0360a1d1763a00e9c4a990e1cb6190b217c47d5f`).
- Source map/dependency ledger merged in PR #1830 (merge `baffda7fe0cf97af8aaaea8055ffbc88fd541aec`).
- Included rows: `not_executed_destination_fence_unavailable`, `not_executed_fence_unavailable`, `not_executed_stale_lease`, `idempotent_replay` (cached READ_ONLY observation), `started`, `not_executed_before_provider`, `outcome_unknown`, `completed`.
- Deferred: generic pre-entry validation denials and invocation claim-conflict/reconciliation branches.
- The current `FoundationRegistryToolAuditSink` used by ToolBroker remains non-conformant: it calls legacy `append_audit -> None`, creates an event ID per call, has no typed receipt/exact lookup, and projects structured metadata into free-form `reason`.
- PR #1942 implements `FoundationAuditAppendPort` on the existing PostgreSQL `audit_events` table; PR #1944 adds a separate TIA source outbox and typed Foundation relay. PRs #1945–#1946 align exact D02 outcome values and the fixed producer action.
- These components are **not yet wired** into `PostgreSQLTIAToolInvocationLedger` or ToolBroker. The source transition and outbox intent are not yet committed atomically, and the current ToolBroker still uses its legacy sink. The PostgreSQL typed port/outbox code is not a production activation.

## 2. Existing D04/D05 dispositions — carry forward, do not reopen

### 2.1 D04 records/provenance

`D04_W1_EC08_TIA_TOOL_AUDIT_SOURCE_RECORD_MINIMIZATION_DISPOSITION_2026-12-09.md` is **ACCEPT-WITH-CONDITIONS** for records/provenance only.

- Keep `task_id` once as typed `resource_id`; remove duplicate from `reason`.
- Retain canonical registered `tool_id`.
- Retain `idempotency_key` and `payload_digest` only if D02 proves their distinct reconciliation/approval need; digest requires explicit canonicalization/version binding.
- `approval_ref` only when present and successfully verified against authoritative EC-03 context; `attempt_id` only from governed worker lease/claim.
- Preserve actor source fact without claiming role ID is a person; preserve exact opaque scope without reconstructing ancestry; preserve source-native outcome/time/correlation without promoting them to event identity or append acknowledgement.
- Exclude raw payload, serialized task, provider response, exception/stack, credentials/secrets/aliases, approval-evidence content and unrestricted free text.
- No new numeric bounds or identifier grammars were approved. Closed syntax, UTF-8 bounds, control-character rules, aggregate bound and digest/canonicalization version still require source-derived specification and tests.
- Retention, legal hold, deletion, historical read/export, named stewardship and final access lifecycle remain separate conditions.

This conditional disposition is not a final schema/allowlist approval. D04 must identify which conditions the selected D02 mapping satisfies and which D04-owned conditions remain open.

### 2.2 D05 actor/effect

`W1_D05_FND061_TOOLBROKER_ACTOR_EFFECT_DISPOSITION_2026-12-09.md` is **APPROVE-WITH-CONDITIONS** for exact actor/effect row policy.

- Policy-bound worker + READ_ONLY: FOUNDATION_ONLY.
- Policy-bound worker + INTERNAL_WRITE: WITNESS_REQUIRED.
- Policy-bound worker + EXTERNAL_SIDE_EFFECT: WITNESS_REQUIRED with exact human approval and destination idempotency/fencing; no external send is authorized.
- Role-only execution for any effect: UNKNOWN / NOT_PROVABLE, not accepted for attributable-actor closure. Role ID is not a human, employee or authenticated principal.
- Worker ID, role ID, principal ID and employee ID remain distinct typed identities; never infer actor kind from string shape.
- Role-only runtime branch is not disabled by this disposition. Any future role-only injected effectful adapter must fail closed or have an accepted broker guard before production composition.

No live witness bridge, actor schema, role-only closure, external adapter or production effectful composition is approved.

## 3. D01 operational acceptance remains open

`TIA_D01_UNKNOWN_OPERATIONS_CURRENT_MAIN_CLOSURE_MATRIX_2026-12-18.md` is source reconciliation, not D01 acceptance. Bounded ToolBroker sequencing exists; operational ownership, durable hook result, typed audit receipt/read-back and restart recovery remain open.

D01 must explicitly disposition:
1. State owner and authorized case/queue owner for each UNKNOWN dimension: business effect, invocation ledger, reconciliation-case creation, Foundation audit delivery and usage/settlement.
2. Severity, escalation channel, response target/SLA, aging, outage and incident-declaration criteria. No numeric defaults are inferred.
3. Least-privilege read-only inspection, exact-scope access, evidence custody and reviewer separation.
4. Per-dimension resolution evidence: same-identity case/event read-back, full immutable equality, authoritative completeness, transaction outcome and source completeness.
5. Permitted terminal operator actions and approval boundaries. Inspection alone cannot authorize re-invocation, reservation release, settlement, permission change or approval override.
6. Restart/recovery owner and periodic reconciliation of stranded invocation/case/outbox state.
7. Caller-visible error precedence and safe bounded diagnostics when ledger, hook and audit fail in combination.
8. D04-aligned classification, access/history, retention, legal hold, deletion and export; D05/Architecture-Security-aligned actor/scope/witness handling.
9. Explicit treatment of cached READ_ONLY replay while an earlier terminal append remains UNKNOWN. Replay observation is distinct and never resolves the earlier append.

Interim safe state: UNKNOWN remains open; no blind replay, replacement event ID, automatic release/settlement or resolution from exception text, local cache, filtered absence or void return.

## 4. Foundation + Architecture/Security acceptance checklist

Target: one implementation of `FoundationAuditAppendPort` against the authoritative Foundation audit system of record; no parallel Foundation journal/table. PR #1942 implements the typed port in code on the existing `audit_events` table; PR #1944–#1946 implement the TIA source outbox/relay contract in code. Formal cross-domain acceptance remains open.

### 4.1 Identity and immutable envelope
- Review/accept the implemented deterministic source identity: domain-separated, length-framed transition-key SHA-256 mapped through UUIDv5 to `tia.tool.invoke:v1:<intent_uuid>`. The raw transition key is not persisted.
- Keep Foundation `producer_event_name="tia.tool.invoke"` fixed; the selected semantic transition is carried in `outcome`.
- Accept complete immutable field projection/equality. No structured metadata in `reason`; no inferred actor, scope ancestry, event order or causation.
- Finalize actor kind, exact task/resource, tool/action, policy class, scope provenance, outcome, occurrence time, correlation and approved provenance references.
- Accept D04 bounds, optional-field absence, canonicalization/digest version, malformed/oversized/control-character rejection and no truncation.

### 4.2 Transaction and receipt
- PR #1942 tests exact psycopg connection/UoW binding; caller-owned transactions are not silently committed; standalone commit-ack recovery and STAGED/resolve are implemented.
- Foundation must formally accept the exact connection identity, transaction owner, typed receipt and final disposition semantics.
- Prove COMMITTED, REJECTED, CONFLICT and UNKNOWN for commit, rollback, append-before-commit failure, append-then-error and lost commit acknowledgement at the integrated TIA producer boundary.
- Assume no cross-store atomicity among invocation ledger, source outbox, Foundation audit store, reconciliation case, provider effect or usage settlement.

### 4.3 Exact lookup and completeness
- Primary authoritative lookup by source namespace + event identity.
- FOUND_MATCH requires full immutable-content equality; FOUND_CONFLICT preserves same-ID/different-content conflict.
- NOT_FOUND_COMPLETE requires authoritative complete-absence proof, not filtered listing, replica lag, cache miss, partial pagination or unavailable DB.
- UNKNOWN for incomplete lookup, timeout, replica uncertainty, unavailable store or unprovable completeness.
- Restart recovery retains the same source identity and distinguishes same-attempt consumption, other-attempt consumption, authoritative non-consumption, conflict and UNKNOWN.

### 4.4 Security, failure domain and restore
- Threat model namespace collision, spoofing, enumeration, authorization, cross-scope access, immutable-field mutation and transaction-reference forgery.
- Prove primary/replica consistency, backup/restore, failover and recovery; restore must not erase the only evidence for unresolved attempts.
- Analyze common-mode failure: separate interfaces do not prove independent failure domains.
- Integrated PostgreSQL tests must cover source transition + outbox atomicity, lost COMMIT acknowledgement, exact Foundation read-back, conflict, complete absence, incomplete history, concurrent append and process restart.
- Architecture/Security acceptance and AD-040 independent assurance remain separate gates.

## 5. Dependency-ordered exit criteria

1. D04 confirms the final conditional field/provenance decisions for the eight rows and closes or names remaining lifecycle/bounds conditions.
2. D05 confirms actor/effect/scope/witness mapping for those rows, retaining role-only UNKNOWN.
3. Carry the Owner-accepted interim Owner-only operating model and cached READ_ONLY Option A into the formal D01 operational package; close remaining runbook/resolution evidence without inventing staffing, SLA or alert transport.
4. Foundation + Architecture/Security accept the implemented PostgreSQL API/receipt, identity/projection, transaction ownership, exact read-back/completeness and recovery/failure domains.
5. Then wire the TIA source outbox atomically into `PostgreSQLTIAToolInvocationLedger` and ToolBroker; add end-to-end PostgreSQL conformance/failure tests. No parallel Foundation audit table.
6. Re-evaluate #521, #1358 and #455 against their own exit criteria; no automatic issue closure or production acceptance.

## 6. Explicit non-authorization

This package makes no new D01/D04/D05/Foundation/Architecture-Security decision. PRs #1942 and #1944–#1946 implement code-level Foundation typed append and TIA source-outbox components, but no production database migration, ToolBroker runtime activation, live external delivery, witness bridge, provider call, credential change, deployment or production release is authorized or claimed.

**Current state:** D02 selected; source map merged; D04/D05 conditional dispositions exist; D01 interim Owner disposition is accepted but independent operational acceptance remains open; Foundation/Architecture-Security acceptance remains open. The generic typed Foundation port and TIA source outbox/relay exist in code, but there is no end-to-end typed PostgreSQL ToolBroker audit path because the outbox is not yet atomically wired to the invocation ledger/ToolBroker.

## 7. Owner operational decision brief — 22 December 2026

PR #1934 merged as `037a54427b2093e15c28279ecdff21736d522531` and added `D01_EC08_OWNER_OPERATIONAL_DECISION_BRIEF_2026-12-22.md`.

The brief recommended a temporary Owner-only fail-closed operating model because no staffed D01 queue, on-call route or external alert transport is established. The Owner accepted that model and cached READ_ONLY replay Option A in the project conversation on 22 December 2026; the accepted disposition is recorded in Section 8 below and the decision brief. This is an interim Owner operating disposition, not independent D01 or cross-domain acceptance. UNKNOWN remains open until authoritative same-identity resolution, runtime behavior remains unchanged, and Foundation/Architecture-Security PostgreSQL API/receipt/read-back/completeness/transaction/failure-domain gates remain blocking. PR #1932's PostgreSQL incident-projection worker-loop proof is a separate internal recovery boundary and does not close EC-08 typed audit.



## 8. Owner interim operational disposition accepted — 22 December 2026

The Owner accepted the two interim choices recorded in `D01_EC08_OWNER_OPERATIONAL_DECISION_BRIEF_2026-12-22.md`:

1. Owner-only fail-closed operations: the Owner is the sole human case owner; no staffed queue, external alert transport, numeric SLA or on-call coverage is assumed or created.
2. Cached READ_ONLY replay Option A: require fresh exact actor/scope authorization; return only the already-cached completed READ_ONLY result; do not re-enter the adapter or repeat the provider effect; record a distinct replay observation with its own stable identity; leave the earlier terminal append UNKNOWN until authoritative same-identity resolution.

This is an interim Owner disposition, not D01 independent acceptance and not Foundation or Architecture/Security acceptance. No runtime behavior changes are authorized by this selection. The final typed-audit contract, receipt/read-back/completeness, transaction ownership, failure-domain and witness gates remain blocking; #521, #1358 and #455 remain open/gated.



## 9. D02 durable source-transition identity design — 22 December 2026

The internal technical design direction is recorded in `D02_EC08_TIA_SOURCE_TRANSITION_IDENTITY_DESIGN_2026-12-22.md`:

- Use a durable source-transition intent UUID generated once per selected semantic event and persisted with the exact immutable envelope and occurrence time before Foundation append.
- Namespace it as `source_system="tia.tool_broker"` and `source_event_id="tia.tool.invoke:v1:<intent_uuid>"`.
- Reuse the exact identity/content across append retry, exact read-back and process restart. Same ID/different content is CONFLICT; no replacement ID.
- Every cached READ_ONLY replay observation gets a distinct durable intent identity; the logical invocation key is not an observation ID.
- A TIA source outbox is only a delivery-intent/recovery mechanism. Foundation remains the single authoritative audit store; no parallel Foundation audit table is proposed.

This is an internal design direction, not a D02 cross-domain acceptance or implementation authorization. D04 final fields/bounds/lifecycle, D05 actor/effect/scope/witness, Foundation same-store API/schema/receipt/primary-read/completeness/UoW/failure-domain, and Architecture/Security acceptance remain open. The next package must finalize the immutable envelope and same-store compatibility/migration contract before code changes.



## 10. Candidate immutable envelope projection — 22 December 2026

The source-grounded candidate is recorded in `D02_EC08_TIA_IMMUTABLE_ENVELOPE_PROJECTION_2026-12-22.md`. It maps the eight selected ToolBroker rows to the provider-neutral `FoundationAuditEnvelopeV1` while preserving D04/D05 limits:

- Fixed `source_system="tia.tool_broker"`, durable versioned intent ID, and fixed producer action `tia.tool.invoke`.
- Preserve task ID once as `resource_id`; preserve the exact opaque source scope as `scope_ref` without reconstructing ancestry; preserve source-native outcome, frozen source occurrence time and correlation-only semantics.
- Use a trusted actor/effect policy reference. Policy-bound worker identity requires a separately typed Foundation principal/employee provenance receipt that the current `AgentExecutionContext` does not yet carry. Role-only actor remains UNKNOWN / NOT_PROVABLE.
- Candidate references: canonical `tool_id`, exact contract-qualified `tool_ref` where needed for ledger reconciliation, `idempotency_key`, governed `attempt_id`, and verified `approval_ref` only. Recommend omit duplicate `payload_digest` by default because the invocation ledger/verified approval record already binds it; any separate need must be proven and accepted by D04.
- Keep Foundation's existing `audit_events` as the single authoritative system of record. A backward-compatible additive migration and full canonical immutable content column are the preferred direction only if Foundation/Architecture-Security accept compatibility and uniqueness proof. No parallel Foundation audit table.

This is an internal candidate, not D04/D05/ Foundation/Architecture-Security acceptance. No code/schema/runtime changes. Remaining: actor provenance, exact scope proof, reference grammar/bounds/lifecycle, same-store migration/API, transaction ownership, exact primary lookup and completeness/failure-domain acceptance.



## 11. Foundation same-table typed migration compatibility — 22 December 2026

The Foundation migration analysis is recorded in `D02_EC08_FOUNDATION_AUDIT_EVENTS_COMPATIBILITY_MIGRATION_DESIGN_2026-12-22.md`.

The current `group_foundation.audit_events` v1 migration verifies an exact ten-column schema. The shared PostgreSQL migration runner re-verifies every applied migration on later `apply()`/`verify()`, and the recorded v1 checksum cannot be changed. Therefore, adding typed columns under the old migration component would break future verification; rewriting v1 would break migration history.

Preferred internal direction:
- retain the existing authoritative `audit_events` table and legacy columns;
- add typed columns through a **new migration-component identity**, leaving the old v1 history/checksum untouched;
- store source namespace, source event ID, schema version and full canonical immutable bytes on the same audit row;
- retain legacy rows unchanged without fabricated backfill;
- keep the legacy global `event_id` as a stable compatibility key, with the source pair and full immutable content authoritative;
- do not create a parallel Foundation audit event table.

This is not Foundation/Architecture-Security acceptance or schema authorization. The legacy consumer/export census (especially `reason`), exact identity uniqueness, transaction ownership, primary read-back/completeness, restore/failover, D04/D05 fields and production gates remain open. No code/schema/runtime changes.



## 12. Policy-bound actor provenance implementation — PR #1940 — 22 December 2026

PR #1940 merged as `38c82f7f1cc97bf63873e6a90ab5c7510891eb1d`.

- The policy-bound Foundation authorizer now returns a typed `AgentActorProvenance` containing distinct principal ID, principal type, employee ID, worker ID, role ID, exact task Scope and Foundation authentication timestamp.
- The execution service checks exact worker/employee, role and scope equality before propagating the proof to `AgentExecutionContext`.
- If the Foundation port omits typed principal/authentication facts, authorization may still succeed under existing worker checks, but no actor proof is fabricated or exposed; the temporary Foundation session is still revoked. Role-only actor remains UNKNOWN / NOT_PROVABLE.
- Exact-head TIA Runtime (287 tests), Final Enterprise Batch Acceptance including D01-D09, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger all succeeded.
- The typed Foundation port and TIA source outbox exist in code, but the ToolBroker event builder/ledger integration is not yet wired. D04 reference grammar and D05 cross-domain acceptance remain open. No production schema migration or runtime activation.



## 13. PostgreSQL Foundation typed audit port implementation — PR #1942 — 22 December 2026

PR #1942 merged as `76d015021540a5a7f82fe676cc0202c9cdda6cc8`.

- Implemented the generic typed append/read/resolve port on the existing Foundation `audit_events` table.
- Introduced migration component `group_foundation.audit_events.typed_contract` with nullable `source_system`, `source_event_id`, `schema_version` and full canonical `immutable_content BYTEA`; old v1 history/checksum remains untouched; no parallel audit table.
- Source-pair uniqueness, all-or-none typed columns, domain-separated length-framed compatibility `event_id`, full-content comparison, primary-only advisory-locked exact reads, commit-ack recovery and caller-owned transaction resolution are implemented.
- Legacy methods/readers remain; typed legacy projection uses empty `reason`. The complete export/reader census and final D04 acceptance remain open.
- The original PR #1942 exact-head PostgreSQL conformance passed **675 existing tests**. Its workflow did not yet include the newly added ToolBroker outbox test module; PR #1945 fixes that coverage gap. TIA Runtime, Final Enterprise Batch Acceptance including D01-D09, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger all succeeded.
- No production DB migration or TIA ToolBroker/source-outbox integration occurred. No external delivery, witness activation, deployment or production release. D04/D05 and Foundation/Architecture-Security cross-domain acceptance, restore/failover and independent assurance remain open.



## 14. TIA source outbox and Foundation relay — PR #1944 — 22 December 2026

PR #1944 merged as `8c204f56ccc6d774459b42c0a9f9699f1ae33cf2`.

- Added one PostgreSQL `tia_tool_audit_outbox` for the eight selected ToolBroker semantic rows, storing the exact canonical envelope bytes as an immutable source preimage.
- The source event identity is derived from a domain-separated, length-framed transition-key SHA-256 digest mapped through UUIDv5 to `tia.tool.invoke:v1:<intent_uuid>`; the raw transition key is not stored.
- Delivery state is separate from business-effect state: PENDING → DELIVERED or QUARANTINED. The database guards source immutability, monotonic attempt metadata, terminal delivery state and delete prohibition.
- The Foundation relay uses a session-level advisory lock, does not hold a TIA transaction across Foundation I/O, and acknowledges only an exact typed `COMMITTED` receipt. Conflict, rejection and UNKNOWN are quarantined using bounded codes.
- The first PR #1944 PostgreSQL run passed 675 tests but did not include the new outbox module because the workflow had an explicit test list that omitted it. Do not count that run as outbox-specific conformance; see PR #1945.
- The outbox is not yet integrated atomically with invocation-ledger transitions or ToolBroker. No production migration or runtime activation.

## 15. Exact D02 outcome selection and PostgreSQL workflow coverage — PR #1945 — 22 December 2026

PR #1945 merged as `659257eac8f6f2cd1ab4219626ab7b30a0ee5c30`.

- Aligns the source outbox's allowed `outcome` values to exactly the eight Owner-selected rows: `not_executed_destination_fence_unavailable`, `not_executed_fence_unavailable`, `not_executed_stale_lease`, `idempotent_replay`, `started`, `not_executed_before_provider`, `outcome_unknown`, and `completed`.
- Generic pre-entry validation denials and invocation claim-conflict/reconciliation branches remain deferred exactly as D02 selected.
- Adds the new outbox test module and source adapter paths to the PostgreSQL conformance workflow's explicit path filters and test command.
- Exact-head PostgreSQL Conformance passed **687 tests**, including the outbox tests. TIA Runtime, Final Enterprise Batch Acceptance including D01-D09, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger succeeded.

## 16. Fixed EC-08 producer action / outcome separation — PR #1946 — 22 December 2026

PR #1946 merged as `bb884f6a72a85b87111dd6e1015848a6786d839a`.

- The Foundation envelope keeps `producer_event_name="tia.tool.invoke"` fixed to the accepted producer action.
- The selected semantic transition row is carried in `outcome`; no per-outcome producer action names are invented.
- Tests reject an invented producer action and outcomes outside the exact eight-row allowlist.
- Exact-head PostgreSQL Conformance again passed **687 tests**; TIA Runtime, Final Enterprise Batch Acceptance including D01-D09, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger succeeded.
- The typed Foundation port and source outbox remain unconnected to `PostgreSQLTIAToolInvocationLedger` and ToolBroker. Source-transition atomicity, final D04/D05 mapping, Foundation/Architecture-Security acceptance, restore/failover and witness boundaries remain open. No production migration, external delivery, deployment or runtime activation occurred.




## 12. TIA typed ToolBroker relay exact-readback implementation evidence — 22 December 2026

- PR #1955 merged as `20f084d64375b3814098d2b925f80b78eaf7847d`.
- TIA's optional typed ToolBroker relay now requires exact Foundation read-back, resolves append acknowledgement loss by matching the same immutable event identity, leaves unresolved lookup PENDING, and quarantines exact content conflict.
- Disposable PostgreSQL integration evidence covers the complete ToolBroker/Discovery journey with a deterministic Foundation port, plus UNKNOWN lookup blocking adapter entry.
- This does not close Foundation/Architecture-Security acceptance: production authoritative primary lookup, complete absence, transaction ownership, independent witness durability and restore/failover evidence remain outstanding. No live Foundation endpoint or production runtime was activated.



## 13. Real Foundation PostgreSQL store integration evidence — 22 December 2026

- PR #1958 merged as `57a70944804e02af7205fd2d916d95f1c24acfc8`.
- TIA ToolBroker source outbox now has a disposable PostgreSQL end-to-end test against the actual `PostgreSQLFoundationAuditStore` typed append/read-back implementation, using a separate isolated schema. Start and completed events both return exact-match read-back and the Discovery Candidate destination completes.
- This strengthens adapter/contract integration evidence only. It does not prove independent failure-domain durability, a separately deployed Foundation service, witness durability, production backup/restore/failover or cross-domain EC-08 acceptance.



## 14. D05 effect-class reference and witness gate evidence — 22 December 2026

- PR #1959 merged as `b17c94224add2ad1ebcb7b1edfaf4859ffaedae2`.
- TIA typed audit now records exact D05 FND061 effect disposition in a finite immutable policy reference derived from trusted ToolSpec and verified worker provenance.
- READ_ONLY can be acknowledged after Foundation exact append/read-back. INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT remain PENDING and ToolBroker blocks adapter entry until an independent witness receipt path is available. Role-only remains UNKNOWN / NOT_PROVABLE and is not counted as attributable-actor closure.
- This is fail-closed policy enforcement, not witness implementation or cross-domain acceptance. Durable witness, authenticated receipt, complete-history proof, independent checkpoint custody, restore/failover and production operations remain open.


## 15. TIA-specific independent witness contract implementation — 22 December 2026

- Owner accepted Option B; PR #1962 merged as `0aea4ba49c5543fab04640beedb57212798bffe3`.
- TIA EC-08 now owns its typed `TIAAuditWitnessIntent`, `TIAAuditWitnessReceipt`, `TIAAuditWitnessStore` and `TIAAuditWitnessCoordinator`. Group Tool EC-10 witness models, stream, identities and stores remain separate.
- The required ordering is PREPARED witness intent → exact Foundation append/read-back → COMMITTED witness receipt → source outbox DELIVERED. Same-identity resolution covers lost prepare, append and finalize acknowledgements. Missing/unavailable provider remains PENDING and blocks adapter entry; witness conflict is quarantined under migration 0021.
- Exact-head validation passed: 297 TIA Agent Runtime unit tests, TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- This is TIA contract and reference-coordinator implementation, not production witness acceptance. The only concrete store is test-only in-memory. Durable independent custody, authenticated receipt and complete-history proof, trusted checkpoint, anti-rollback, restore/failover, production provider and operational evidence remain open. D04/D05 and cross-domain acceptance remain open; full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 16. Exact D05 coordinator policy enforcement — 22 December 2026

- PR #1964 merged as `86a7caf35c3b8643d1a62bc41b730da8ee6a90ac`.
- TIA witness coordinator now independently enforces the two exact D05 WITNESS_REQUIRED references, fixed TIA producer namespace/action, eight D02 outcomes and worker actor kind. Role-only actor and malformed references are rejected.
- Exact-head TIA Agent Runtime suite passed 305 tests; Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger passed.
- This does not close D05 or EC-08 cross-domain acceptance; production witness durability, receipt authenticity, full-history proof and failure-domain evidence remain open.


## 17. TIA full-history integrity verifier — 22 December 2026

- PR #1966 merged as `6a6e8bd4e3c32ee6859327a38fc7d9068a86ea27`.
- TIA store contract now exposes complete intent enumeration; `TIAAuditWitnessHistoryVerifier` validates canonical event framing, exact D05 source policy, stable identities, contiguous sequence/hash chain, optional PREPARED tail, and exact adapter-reported head agreement.
- Negative tests cover missing records, altered envelope/hash and rollback-shaped head mismatch. PREPARED tail remains unresolved and is not counted as committed.
- Exact-head validation passed 310 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- This is local integrity verification only. Authenticated completeness, independently retained checkpoint, anti-rollback, durable independent custody and restore/failover remain open. EC-08 cross-domain acceptance remains open.


## 18. TIA signed witness history manifests and receipts — 22 December 2026

- PR #1968 merged as `c1481c10b65bc09106d0f812e01256b5af57ef7d`: TIA-specific RFC 8785 JCS / SHA-256 domain-separated / Ed25519 proof primitives and fixed TIA EC-08 domains.
- PR #1969 merged as `fc493b6265569b2bb635374658360a9085dceb4e`: TIA signed history manifest/page/entry/final-receipt models and verifier.
- The verifier validates manifest signature against a caller-resolved public key, exact trusted starting checkpoint, signed page count/ranges/cursor chain, page digest root, exact scope/stream/epoch, contiguous event chain and signed final receipt binding.
- Exact-head validation for PR #1969 passed 329 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- Authentication/completeness claims are relative to the caller-supplied key/checkpoint and signed manifest. Trusted root delegation/revocation, independent checkpoint storage/CAS, anti-rollback, provider snapshot truth/durability, independent custody and restore/failover remain open. Full PostgreSQL Agent Runtime remains NON_ACTIVATABLE.


## 19. TIA root trust policy and monotonic checkpoint CAS — 22 December 2026

- PR #1971 merged as `8f7e86a9dbea6fc68a8dc888400b4e3d4d5336d0`: TIA root-signed key delegation/revocation and epoch-transition verification. Exact scope, stream, epoch, purpose and sequence range; exact key ID; ambiguous overlap reject; known/unknown compromise boundary behavior.
- PR #1972 merged as `f69d40490944c913019e3a2da130166803bb04fc`: signed TIA checkpoint attestation, provider-neutral monotonic CAS port/coordinator and test-only in-memory adapter. Checkpoint advancement requires authenticated complete verified history, exact prior checkpoint, TIA checkpoint-signing key delegation, exact manifest digest and terminal head. Lost CAS response resolves by same candidate identity.
- Exact-head CI: PR #1971 passed 338 TIA Agent Runtime tests, Final Enterprise Batch Acceptance and Project Activity Ledger. PR #1972 passed 347 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- Production root bootstrap/key custody, durable revocation source, independent checkpoint provider/admin domain, atomic production CAS, epoch-transition checkpoint persistence, anti-rollback durability, provider retention/restore and operations remain open. In-memory checkpoint store is test-only; production remains NON_ACTIVATABLE.


## 20. Checkpoint advancement now verifies signed history internally — 22 December 2026

- PR #1974 merged as `9f9eb1c6fdd6953edec60306a4baaab3cd030236`.
- The checkpoint coordinator no longer trusts a caller-constructible `VerifiedTIAWitnessHistory` object. It receives the signed manifest/pages, resolves the TIA history-signing key through the exact root-signed delegation and verifies the complete proof itself against the exact expected checkpoint before verifying the separately delegated checkpoint-signing candidate.
- Added tests for tampered/missing history, exact signing purpose, stale CAS, rollback and same-sequence fork. Exact-head CI passed 347 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- This closes a reference API trust gap only. Production root custody and independent durable checkpoint store remain open.


## 21. Checkpoint identity/read-back hardening — 22 December 2026

- PR #1976 merged as `447ac590e96dcc29b3790ba987c50c430b0b0904`.
- Enforces equality between attested checkpoint `signing_key_id` and the identifier derived from the exact delegated verification key.
- Post-CAS read-back outage is surfaced as typed checkpoint UNKNOWN/unavailable, not as a generic exception.
- Exact-head CI passed 349 TIA Agent Runtime tests, TIA DB2-L AST Census, W1 D05 AST Census, Final Enterprise Batch Acceptance and Project Activity Ledger.
- This does not supply a production checkpoint provider or independent anti-rollback custody.


## 22. Epoch transition persistence composed with trusted checkpoint CAS — 22 December 2026

- PR #1978 merged as `a0dd9e1f7ea60171067032b465f53c44eb4b3384`.
- Root-signed epoch transition is now verified against the exact trusted prior checkpoint and persisted through the checkpoint store's atomic epoch CAS.
- The new epoch head is exactly prior epoch + 1, sequence zero, with the prior terminal hash carried forward. Transition ID/content are immutable; same-transition replay is idempotent; lost acknowledgement resolves against the same identity.
- Exact-head CI passed 354 TIA Agent Runtime tests, TIA DB2-L AST Census, W1 D05 AST Census, Final Enterprise Batch Acceptance and Project Activity Ledger.
- This is a reference conformance implementation only. Durable independent checkpoint provider, root custody, restore/failover and anti-rollback evidence remain open.
