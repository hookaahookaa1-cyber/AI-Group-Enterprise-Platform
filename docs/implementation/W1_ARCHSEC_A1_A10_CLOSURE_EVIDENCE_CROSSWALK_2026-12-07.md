# W1 Architecture/Security A1–A10 Closure Evidence Crosswalk

**Date:** 2026-12-07  
**Status:** Owner-led internal evidence crosswalk — DRAFT / NOT ACCEPTANCE  
**Source of conditions:** `docs/implementation/SECRET_ACCESS_AUDIT_D02_TECHNICAL_CONTRACT.md` §§10.1–10.10  
**Review disposition:** `docs/architecture/W1_GAP06_GAP07_ARCHSEC_INTERNAL_REVIEW_DISPOSITION_2026-12-07.md`  
**Related:** D02 cross-class contract draft v0.2; EC-01–EC-12 source maps; D01/D04 operational records review.

## 1. Purpose and interpretation

This crosswalk converts the ten review findings into evidence-based closure work. It distinguishes:
- **Documented:** a source map or contract describes the boundary.
- **Partially evidenced:** source/test artifacts establish part of the condition, but not all required behavior or acceptance evidence.
- **Open:** a material contract, test, operational channel, trust decision or architecture artifact is missing.
- **Owner-reserved:** the decision changes material system scope, trust boundary, production topology, keys/trust roots, legal/retention/export policy or another expressly reserved area.

No condition is marked CLOSED solely because a draft describes the desired behavior. A test requirement is not a test result. Historical CI evidence is not current-head execution evidence.

## 2. A1–A10 status crosswalk

| ID | Condition | Evidence already present | Remaining closure evidence | Current disposition |
|---|---|---|---|---|
| A1 | TIA-local denial source classification | EC-08/EC-12 source maps plus tests/test_tia_ec12_broker_gateway_integration_probes.py provide seven integrated characterization probes using real ToolBroker, gateway and SecretAccessService with a fake Foundation authorizer. They cover first/second Foundation denial, Secret policy denial, success, adapter failure, start-append failure and terminal-ack loss. | Complete classification of every ToolBroker pre-start local branch; gateway-local branch fault coverage; concrete FoundationAgentCapabilityAuthorizer with fault-injectable Foundation audit source; exact TIA/ Foundation producer/action/scope/actor evidence; distinguish known pre-Service denial from generic outcome_unknown; append-failure and acknowledgement behavior. | PARTIALLY EVIDENCED / OPEN |
| A2 | Trusted actor and exact scope | EC-01, EC-02, EC-07, EC-08 and EC-12 maps distinguish employee, principal, worker, role, Owner and SYSTEM identities and opaque/native scope forms. EC-12 map identifies gateway role-ID actor behavior and exact Business scope. Cross-class identity/scope matrix exists. | A versioned trusted binding contract proving how authenticated workload, worker, role/assignment and Secret actor references relate at each callsite; exact current-assignment revalidation; positive/negative exact-scope evidence; explicit UNKNOWN when a relationship is not provable. | PARTIALLY DOCUMENTED / OPEN |
| A3 | Durable intent, idempotency and terminal evidence | Dedicated W1_A3_TIA_INVOCATION_IDEMPOTENCY_AND_UNKNOWN_OUTCOME_RECONCILIATION_2026-12-07.md inspects ToolBroker, ToolInvocationLedger, Foundation audit sink, provider adapters, local discovery destination and existing tests. The ledger binds task/tool-contract/key/scope/payload digest; read-only replay is bounded; ambiguous adapter entry is non-replayable. | Critical start-audit ambiguity: any append exception releases/deletes the started claim although commit may have occurred and acknowledgement may be lost. Terminal audit follows ledger completion and has no receipt/same-event resolution API. Need commit-vs-ack contract, safe non-replayable start handling, stable identity across retry/attempt, provider-specific idempotency/status/fencing evidence, crash/restart/concurrency/lost-ack tests, production persistence/failure-domain proof and caller/ledger/audit/provider state matrix. | PARTIALLY EVIDENCED / OPEN |
| A4 | Secret denial preservation and separate exception | Dedicated W1_A4_SECRET_DENIAL_PRESERVATION_AND_EXCEPTION_CHANNEL_RECONCILIATION_2026-12-07.md confirms `SecretAccessService._authorize` calls `SecretAuditPort.record(denied)` before raising; current sink exception replaces AccessDeniedError. Existing test explicitly expects the RuntimeError and proves no SecretStore read; it is defect characterization, not a fix. D01 requires denial preservation and separate bounded exception handling. | Passing exact-head regression for definite append rejection and committed-but-lost-ack; exception-channel success/rejection/lost-ack and common-mode tests; trusted exact-scope creation/ack boundary and actual failure-domain evidence; redaction and no-side-effect proof. Existing low-level incident/inbox persistence is not a trusted creation API; no parallel queue. | DEFECT CONFIRMED / FIX AND EXCEPTION CHANNEL OPEN |
| A5 | Provider failures and UNKNOWN semantics | Existing D02 v0.2/EC-12 contract direction distinguishes denial, provider failure and UNKNOWN. Dedicated W1_A5_TIA_PROVIDER_FAILURE_AND_UNKNOWN_OUTCOME_RECONCILIATION_2026-12-07.md inspects GovernedProviderExecutor, usage reservations, Discovery/Website adapters, ToolBroker and tests. Async provider reservation/non-replay, typed receipt validation, settlement/outbox and overrun reconciliation are evidenced at source/test level. | TIA ProviderOperationFailed still combines all exceptions/cancellation after provider entry; no provider-specific definitive-rejection/no-effect classifier or common status lookup contract is proven. Website HTTP fetch precedes parser usage reservation and is separately unfenced/unaccounted. Need provider-specific idempotency/status/receipt semantics, exact pre-entry vs after-entry caller/ledger/usage/provider state matrix, lost-response/settlement-ack/restart/concurrency tests and production durability proof. | PARTIALLY EVIDENCED / OPEN |
| A6 | Caller-facing wrapper preserves internal result | EC-12 source map and integrated probes establish current ToolBroker, gateway and Secret wrapper paths. Known gateway/Secret denials can be persisted as generic outcome_unknown; terminal audit acknowledgement loss can leave ledger completed and permit cached read-only replay. | Caller-visible vs persisted-state conformance for every source condition; concrete Foundation denial/append-failure tests; gateway known-denial classification; terminal-ack same-identity resolution; error/trace/log redaction; preserve source facts without inventing a common result enum. | PARTIALLY EVIDENCED / OPEN |
| A7 | Historical read and access-history evidence | EC-05 map and GAP-07 proposal cover audit-history access, exact source enumeration, snapshot/cursor/completeness requirements; dedicated W1_A7_HISTORICAL_AUDIT_READ_AND_ACCESS_HISTORY_RECONCILIATION_2026-12-07.md inspects Owner-gated facade, direct query helper, repository/SQLite listing and tests. Current facade records audit_history.read before query. | Current access event omits purpose and full filter/snapshot/page/result/export identity; fixed governance:audit is not exact Group/Company/Business scope. Repository has no bounded cursor/snapshot/high-water/count/terminal proof; occurred_at/rowid is not stable pagination. Direct helper reachability requires call-site census. No general export API observed; policy/permission not inferred. Denial can be replaced by audit append exception. Need least-privilege purpose/scope policy, denial preservation, immutable history proof and separate export/records decisions. | DESIGN BASELINE PRESENT / POLICY AND PROOF OPEN |
| A8 | Threat and common-mode failure-domain model | Added bounded source-backed inventory `W1_A8_THREAT_MODEL_AND_FAILURE_DOMAIN_INDEPENDENCE_RECONCILIATION_2026-12-08.md`; confirms distinct Secret/Foundation/Group Tool/witness/anchor/recovery abstractions and identifies in-memory/SQLite reference limits, D01 inbox boundary and current recovery coverage. | Actual deployed/target topology and administrator/control-plane inventory across Secret audit, D01 exception, Foundation audit, Group Tool witness, recovery source and checkpoint; evidence-backed provider/region/account/process/database/identity/key/backup/restore/monitoring relationships; common-mode scenarios; Owner disposition for material trust/topology changes. | SOURCE INVENTORY COMPLETED; INDEPENDENCE NOT PROVEN / OPEN |
| A9 | Metadata minimization and redaction | Added bounded source-backed inventory `W1_A9_METADATA_MINIMIZATION_AND_REDACTION_RECONCILIATION_2026-12-08.md`; confirms SecretMaterial repr/str redaction, metadata-only SecretAccessAuditEvent shape and a narrow TIA sentinel assertion over two in-memory event collections on selected success/adapter-failure paths. | Approved source-specific allowlists and safe error mapping; exhaustive producer/sink inventory; exact-head sentinel/output-capture tests across events, receipts, exceptions, logs, traces, metrics, incident metadata, witness, recovery, pages/manifests/exports/reconciliation and test artifacts; success/denial/append failure/provider failure/UNKNOWN/read-list/wrapper/exception-channel scenarios. | LOCAL PROTECTIONS PARTIALLY EVIDENCED; END-TO-END REDACTION NOT PROVEN / OPEN |
| A10 | Foundation denial preservation | Added `W1_A10_FOUNDATION_DENIAL_PRESERVATION_RECONCILIATION_2026-12-08.md`; exact source confirms `ScopedAccessMixin._audit_scope_denial` and legacy `AccessController.require` append inline before raising. Existing scoped fault test explicitly observes RuntimeError replacing AccessDeniedError and is defect characterization, not a passing regression. | Exact-head fault tests for scoped and legacy denial/not-found branches under definite append rejection and lost acknowledgement; preserve original AccessDeniedError/RecordNotFoundError; assert no protected work/no false allow; distinguish allowed-path evidence failure; establish separately governed exception evidence and acknowledgement without parallel queue/low-level bypass. | SOURCE MAPPED; SCOPED DEFECT CHARACTERIZED; LEGACY FAULT COVERAGE NOT PROVEN; FIX / TESTS / EXCEPTION EVIDENCE OPEN |

## 3. Closure sequence and ownership

### 3.1 Internal work that can proceed under delegated authority

1. Complete finite source/callsite inventory for A1 and A6 from current source, including TIA gateway rejection points and wrapper transitions.
2. Build the source-specific actor-binding matrix for A2 without equating role, worker, employee or principal identifiers.
3. Expand the A4/A10 fault-test specification and exact test fixtures; do not change runtime behavior until the applicable contract and implementation boundary are accepted.
4. Build the per-operation provider ambiguity matrix for A3/A5 using only provider capabilities actually present in source/contracts.
5. Expand A7 source-specific read/evidence requirements while leaving permission, retention and export policy unselected.
6. Prepare A8 common-mode inventory template and populate only verified current topology facts; unknowns remain UNKNOWN.
7. Turn A9 allowlist into a test matrix; do not claim end-to-end coverage until tests actually run.
8. Reconcile results into D02 v0.3 only after the source-specific evidence is collected.

### 3.2 Owner-reserved or authority-dependent decisions

Do not decide unilaterally:
- material changes to Group/Company/Business trust boundaries or stream namespace/partition architecture;
- production provider, topology, identity plane, independent failure-domain or trust-root/key custody choices;
- retention, legal hold, deletion/disposal, historical audit access/export or external disclosure policy;
- deployment, production activation, credentials, keys or production permissions;
- legal/financial commitments or launch decisions.

Internal drafting, code/test inspection, source inventory and non-production test design do not require repeated Owner approval when within the existing delegation.

### 3.3 External independent assurance

Under DEC-GROUP-003, external independent reviewer appointment is not an internal W1 delivery or D02 acceptance prerequisite. Owner-led internal verification remains mandatory. No independent certification is claimed. Any later external assurance is a separate Owner decision.

## 4. Operational and commercial-throughput guardrails

- A1/A4/A10 exception handling must not replace a denial, create an allow, or fabricate a source event.
- Do not invent a parallel queue or bypass D01 governance with direct low-level incident/inbox persistence.
- UNKNOWN is not permission to block ordinary authorized Group-wide commercial knowledge reads. Witness eligibility, history completeness and audit mapping are not access-control rules.
- Historical audit retrieval/export remains separately governed; ordinary authorized commercial research, verification, comparison and coordination remain low-friction under DEC-GROUP-004 and DEC-TIA-DATA-001.
- Keep source records, outboxes, relays, witness receipts, recovery records, incidents, notifications and delivery acknowledgements distinct.

## 5. Acceptance checklist

A condition may move to CLOSED only when its exact required evidence is attached and reviewed:
- [ ] Source/callsite inventory and exact revision reference
- [ ] Actor/scope/identity provenance, where applicable
- [ ] Contract decision and unresolved assumptions
- [ ] Fault/conformance test specification
- [ ] Actual test execution on the exact proposed head, with command/environment/run ID/outcome
- [ ] Operational exception and acknowledgement evidence, where applicable
- [ ] Architecture/Security bounded disposition
- [ ] D01/D04/D05 disposition within each function's remit
- [ ] Owner decision for reserved material changes, where required

## 6. Current gate status

- A1–A10: all remain OPEN; several have partial documentary/source/test-characterization evidence as stated above.
- D02 v0.2: DRAFT / NOT ACCEPTED.
- GAP-06 / GAP-07: OPEN.
- W0: ACTIVE / NOT CLOSED.
- W1 / #521: OPEN / BLOCKING W2.
- W2–W7: NOT ACCEPTED.
- Three mandatory production gates: NOT PROVEN.
- TIA production integration: after accepted W7.

This document is a documentation-only internal work product. No tests were run for this crosswalk. No runtime/API/schema/provider/permission/credential/key/retention/history-export/bridge/replay/restore/deployment/production change is authorized.


### A1 / A6 source reconciliation addendum — 2026-12-07

The dedicated source reconciliation W1_A1_A6_TIA_PRE_SERVICE_DENIAL_AND_CALLER_OUTCOME_RECONCILIATION_2026-12-07.md corrects and expands the evidence record. The current branch contains seven integrated ToolBroker → gateway → SecretAccessService characterization tests using a fake Foundation authorizer. This is stronger than direct gateway-only evidence, but it does not prove concrete Foundation event emission, every pre-start local branch, or production behavior. The probes reveal that a known second Foundation/gateway denial after TIA start is persisted as generic outcome_unknown even though the adapter and Secret service were not entered. A Secret policy denial is recorded by SecretAccessService and also leaves the TIA invocation as generic outcome_unknown. Terminal TIA append acknowledgement loss after adapter completion leaves the invocation ledger completed and allows cached read-only replay. A1 and A6 remain PARTIALLY EVIDENCED / OPEN. No tests were executed and no runtime changes were made.


### A2 actor/scope source reconciliation addendum — 2026-12-07

See W1_A2_TRUSTED_ACTOR_AND_EXACT_SCOPE_BINDING_RECONCILIATION_2026-12-07.md. The concrete policy-bound authorizer checks a worker-specific credential's authenticated Foundation employee_id against the exact task-store worker_id. This is not the same as role_id or Foundation principal_id. For role-only tasks, ToolBroker actor_id and SecretAccessContext principal_id remain role_id metadata. Secret scope is exact Business key only; Group/Company are not carried in that Secret context. A2 remains PARTIALLY EVIDENCED / OPEN; no tests run and no runtime changes.
