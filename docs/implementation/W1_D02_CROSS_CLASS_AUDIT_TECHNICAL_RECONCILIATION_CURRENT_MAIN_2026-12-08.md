# W1 D02 Cross-Class Audit Technical Reconciliation — Current-Main Review

**Status:** CURRENT-MAIN SOURCE RECONCILIATION COMPLETE FOR THIS BOUNDED REVIEW; D02 TECHNICAL CONTRACT DRAFT / NOT ACCEPTED  
**Inspected main:** 10075014c2b98e34e21ce503d033698a813509ca  
**Related draft:** W1_D02_CROSS_CLASS_AUDIT_TECHNICAL_RECONCILIATION_DRAFT.md on PR #1067  
**Policy basis:** D05-W1-EC01-001 through D05-W1-EC12-001, supplemental EC03-002, and D05-W1-ROW-001  
**Issue:** #521

## 1. Purpose and acceptance boundary

This review consolidates current-main source evidence for EC-01 through EC-12 after the bounded code and policy updates merged on 8 December 2026.

It is not an accepted cross-department technical contract, exhaustive repository-wide producer inventory, production-readiness claim or W1 acceptance. It does not approve a universal event schema, API, provider, storage topology, witness bridge, recovery source, permission, retention rule, key custody, deployment or production operation.

D02 remains responsible for exact source/action enumeration, actor/scope binding, transaction and append acknowledgement semantics, technical contracts, verifier integration and read-only reconciliation. D05 policy decisions do not substitute for D02 technical acceptance.

## 2. Required mapping record

Every exact action value and reachable producer/call site must record:
1. D05 class and exact action value (no wildcard assumption).
2. Producer module/class/method/call site and reachable entry point.
3. Source-owned evidence stream, event ID and schema/version.
4. Actor provenance: principal, employee, role, worker or SYSTEM; authentication and trust boundary.
5. Exact resource and Group/Company/Business scope binding.
6. Enumerated outcomes and whether the event represents a decision, source append, relay, provider effect or read.
7. Operation/event/attempt/task/reservation/case IDs and idempotency lifecycle.
8. Transaction connection(s), mutation/source-event/outbox atomicity and compensation.
9. Append request, typed acknowledgement, commit evidence, lost-ack resolution, exact same-event read-back and source acknowledgement.
10. Before-effect/after-effect/partial/UNKNOWN behavior and retry/replay restrictions.
11. History completeness: snapshot, high-water, count, cursor, gap/duplicate detection and terminal proof.
12. D04 metadata allowlist, redaction, retention/records controls and test evidence.
13. Bounded D01/D04/Architecture-Security review and closure status.

The 77-row D05-W1-ROW-001 schedule is a bounded policy disposition for direct Foundation AuditEvent constructor expressions only. It is not a full producer inventory or a technical mapping record for all classes.

## 3. Current-main cross-class source/status map

| Class | Current source/evidence | Current-main disposition | Remaining D02 technical gap |
|---|---|---|---|
| EC-01 Identity, Authentication & Session | Foundation trusted identity, request boundary, workforce identity, sessions and external identity; concrete FoundationAgentCapabilityAuthorizer and FoundationModelUsageActorResolver | PARTIAL / OPEN. Concrete Foundation identity tests exist. worker_identity_verified is consumed by ModelProviderAdapterRegistry but is a contextual gate, not independent proof. | Full real Foundation→AgentExecutionService→ToolBroker→Gateway→audit integration; request-boundary denial append failure; exact actor/principal/employee/worker mapping; session and identity transition transaction/ack |
| EC-02 Access, Permission & Authority | AccessController, ScopedAccessMixin, permission/role/authority services and Foundation AuditEvent | PARTIAL / OPEN. Static access grant/revoke and authority/role mapping rows have D05 dispositions; dynamic permission values remain UNKNOWN. Current AccessController.require and ScopedAccessMixin.require_scope denial paths use _append_denial_audit, which preserves AccessDeniedError/RecordNotFoundError if audit append or diagnostic logging fails; tests/test_scoped_access_control.py covers these faults. This is best-effort local logging, not a durable independent exception channel. | Exact active permission catalogue and reachable callers; direct Owner-only mutation-precondition denials outside require/require_scope; allowed-path append failure; target/scope/Owner provenance; transaction and ack tests |
| EC-03 Approval, Decision & Reserved Authority | ApprovalRequest/ApprovalRecord, provider usage-overrun artifacts, catalog approval cases/events, Company Factory Owner-decision preparation | PARTIAL / OPEN. D05 row schedule distinguishes preparation from final decisions. | Exact package/case/version/scope, preparer/reviewer/CEO/director/Owner separation, shared transaction and append-failure behavior; no activation inference |
| EC-04 Policy, Governance & Control Configuration | Permission catalogue, shared governance helper, Foundation SoD policy registry | PARTIAL / OPEN. permission_catalog and SoD approval static actions mapped; shared governance helper remains UNKNOWN. | Exact decision/policy caller values, state transitions, Owner activation/retirement, scope/version and evidence-integrity binding |
| EC-05 Evidence, Records & Audit-History Access | Foundation AuditEvent, EvidenceContentStore/metadata repository, audit_history_as_owner and list_audit_events | PARTIAL / OPEN. Owner-only history facade exists; evidence rows excluded from organizational-scope witness schedule. | Exact-scope evidence registration, content-first/metadata/audit split commit, orphan/compensation, read-after-access failure, history snapshot/cursor/high-water/completeness and retention |
| EC-06 Registry Create & Owner Structural Writes | registry.create.* with SYSTEM actor; registry.owner_write.* through Owner wrapper | PARTIAL / OPEN. Eight structural resources have bounded dispositions; assignment deferred; principal_identity remains EC-01. | Exact finite resource set, SYSTEM vs enrolled Owner actor, parent/child scope binding, per-resource transaction/append/lost-ack and composition reachability |
| EC-07 Workflow, Task & Operational Output | TaskBinding proposal/review/read/list, TaskOutputAuditSink Protocol, Company Factory provision/workforce-fit/preparation | PARTIAL / OPEN. TaskBinding and preparation actions have bounded Foundation-only/excluded dispositions. | Concrete configured TaskOutputAuditSink not identified; task binding transaction; output idempotency/replay/reviewer separation; Company Factory provision remains UNKNOWN and is not a formation/launch proof |
| EC-08 TIA Commercial Process & Tool Activity | TIA application Foundation AuditEvent and FoundationRegistryToolAuditSink for tia.tool.invoke | PARTIAL / OPEN. Internal workflow actions remain low-friction; tia.tool.invoke and RFQ dispatch/unlisted actions remain UNKNOWN. | Employee/worker/role actor binding; exact Business scope; post-read append semantics; adapter side-effect/retry matrix; no inference of external dispatch |
| EC-09 Provider, Model & Usage Accounting | GovernedProviderExecutor, provider reconciliation/provider usage/model usage source outboxes and Foundation relays | PARTIAL / OPEN. Reservation-before-call, typed local receipt checks and local settlement/outbox transaction exist. Post-entry exceptions/cancellation remain UNKNOWN. | Provider-side idempotency scope/retention, request/receipt/status lookup, definitive rejection proof, exact provider commit/lost-response tests, restart and remote read-back; no paid provider use is authorized |
| EC-10 Group Tool Execution & Witness Proof | Separate PreparedGroupToolAuditEvent, local SQLite audit/hash/outbox, witness/anchor Protocols | PARTIAL / OPEN. Distinct logical stream and local/test adapters exist. | No production witness/anchor adapter; no independent failure domain, authenticated full committed-history enumeration or verified receipt; legacy unwitnessed append path prohibited |
| EC-11 Recovery, Reconciliation & Completeness | AuditRecoverySource Protocol and Group Tool recovery records/manifests/pages/receipts/checkpoints | PARTIAL / OPEN. Reference verifiers/readers exist for Group Tool event shape. | No independent durable recovery source; Foundation/Secret recovery UNKNOWN; trusted checkpoint/key bootstrap, production read-back, anti-rollback and restore drills absent |
| EC-12 Secret Access & Credential Material Audit | SecretAccessService, SecretAccessAuditEvent/SecretAuditPort, TIAFoundationSecretGateway and Foundation authorizer | PARTIAL / OPEN. PR #1086 preserves denial on Secret audit failure; PR #1091 classifies trusted gateway failures as not_executed_before_provider; PR #1094 suppresses raw causes in formatted gateway traceback. | In-memory Secret audit store; no typed durable append receipt/read-back, independent exception channel, complete denial/UNKNOWN matrix, source-specific historical read or independent failure domain; D02 EC-12 r1.1 A1–A10 remain open |

## 4. Cross-stream boundaries — mandatory

These remain distinct logical evidence streams:
- **Foundation AuditEvent:** identity, access, approval, governance, evidence, registry, TIA application and relay events. A Foundation append does not prove Group Tool witness or independent recovery acknowledgement.
- **Group Tool PreparedGroupToolAuditEvent:** separate payload-minimized local hash-chain/outbox stream with its own witness/anchor lifecycle. It is not a Foundation AuditEvent or TIA tool invocation.
- **SecretAccessAuditEvent:** separate SecretAccessService stream. A pre-service Foundation/TIA denial is not a SecretAccessAuditEvent.
- **Source outboxes:** provider reconciliation, provider usage and model usage retain separate source IDs, state and relay acknowledgements. A Foundation relay copy is correlated transport evidence, not a second logical event or independent store.
- **Witness/anchor/recovery objects:** witness intent/receipt, chain anchor, history manifest, recovery record/manifest/write receipt/checkpoint are distinct proof objects. A digest or receipt does not prove complete history or physical durability without its verified contract.

## 5. Current-main bounded fixes and exact limits

### A3 — start-audit acknowledgement
PR #1088 retains the same ToolInvocationLedger claim when the start-audit sink raises. Same-key replay is blocked by ToolReconciliationRequired. The sink has no typed COMMITTED/REJECTED/UNKNOWN receipt and no exact same-event read-back; the retained started state is safe but unresolved. Provider operation status and remote idempotency are not proven.

### A4 — Secret denial preservation
PR #1086 preserves caller-visible AccessDeniedError when SecretAccessService denial-audit append or diagnostic logging fails. This does not create an independent exception channel or durable Secret audit receipt.

### A1/A6 — TIA pre-provider denial and caller result
PR #1091 introduces the trusted ToolAdapterNotStarted signal; TIASecretAccessDenied derives from it. ToolBroker records the existing not_executed_before_provider outcome and preserves the caller denial across ledger/audit bookkeeping faults. Provider/adapter failures after actual entry remain outcome_unknown. The first Foundation authorization denial still occurs before TIA start and relies on the Foundation source; the integrated Broker→Gateway tests use a fake sequenced authorizer.

### A5 — provider UNKNOWN
Post-entry provider exceptions/cancellation remain ProviderOperationFailed / UNKNOWN with reservations retained. Typed local usage receipt validation and SQLite settlement/outbox atomicity exist; no remote provider deduplication, status lookup or definitive no-effect proof exists.

### A9 — redaction
PR #1094 suppresses Foundation/Secret exception causes in standard formatted TIA gateway tracebacks. Python retains the underlying exception in __context__; other wrappers, telemetry, logs, traces, metrics, incidents, exports and CI artifacts are not globally sanitized.

### A2/A7/A8 — identity, history and failure domains
A2 keeps role_id, principal_id, employee_id, worker_id and attempt_id distinct; worker_identity_verified is a consumed contextual gate, not independent proof. A7 has an Owner-only history facade but no cursor/snapshot/high-water/completeness or cross-stream history. A8 has distinct logical components but no proven independent production failure domains.

## 6. Technical invariants still required

1. **Identity:** source-specific actor IDs remain distinct; authenticated binding must be explicit and testable.
2. **Scope:** exact Group/Company/Business scope; scope_key remains opaque; no parsing, prefix matching, normalization or inferred hierarchy.
3. **Stable identity:** stable event/operation/attempt/idempotency identity before relevant side effects.
4. **Append acknowledgement:** source-specific COMMITTED/REJECTED/UNKNOWN or equivalent, bound to exact event ID/stream/sequence/version; lost ack requires same-event resolution.
5. **No blind retry:** an operation that may have produced an effect cannot be repeated under the same or a replacement key without exact reconciliation.
6. **Denial preservation:** evidence failure never converts denial to allow; caller-visible denial and exception delivery are distinct outcomes.
7. **Completeness:** missing page, cursor gap, duplicate, stale snapshot, missing terminal proof or unverified receipt is UNKNOWN / NOT_PROVABLE.
8. **No cross-stream equivalence:** correlation does not merge streams or prove one witnesses/recoveries another.
9. **Minimization:** no secret bytes, credentials, raw provider payload, raw reason/reason digest or unnecessary personal/commercial content in witness metadata by default.
10. **Reference vs production:** test doubles, in-memory stores, SQLite reference adapters and green CI do not prove independent durability or production readiness.

## 7. D02 closure sequence

- **Gate A — inventory:** enumerate every exact action value, direct and indirect producer, dynamic helper caller and reachable composition root. The 77-row D05 schedule is bounded, not exhaustive.
- **Gate B — identity/scope:** prove actor and exact scope for each producer; preserve source provenance and stable event/operation identity.
- **Gate C — transaction/append:** document source mutation, event, outbox, append, acknowledgement, relay and source-ack transaction boundaries; fault-inject rejection, lost ack, commit ambiguity, restart and duplicates.
- **Gate D — completeness:** define snapshot, high-water, count, cursor, gaps/duplicates, terminal proof and source-specific history read-back.
- **Gate E — operations/minimization:** D01 UNKNOWN/incident behavior, D04 allowlist/redaction/records controls, Architecture/Security common-mode, key and administrator review.
- **Gate F — internal verification/acceptance:** execute adversarial and fault tests, reconcile evidence and record every condition. Owner retains final approval and reserved powers; no independent certification is claimed.

## 8. Open blockers

| ID | Class | Remaining minimum evidence |
|---|---|---|
| D02-X-01 | EC-01/02 | Full producer/outcome and pre-service denial mapping; direct Owner-only mutation-precondition denial inventory; allowed-path append/mutation transaction tests; dynamic permission catalogue and exact actor/scope matrix |
| D02-X-02 | EC-03/04 | Cross-record approval/authority/policy version, exact transaction and append failure/rollback |
| D02-X-03 | EC-05 | Exact-scope evidence registration, content/metadata/audit split-commit, compensation/orphan and complete history proof |
| D02-X-04 | EC-06 | All approved resource families, SYSTEM/Owner actor, parent scope and transaction/ack |
| D02-X-05 | EC-07 | Concrete configured TaskOutputAuditSink, durable stream contract, idempotency/replay/reviewer separation |
| D02-X-06 | EC-08 | Worker/role actor binding, exact Business scope, read append failure and provider/tool side-effect matrix |
| D02-X-07 | EC-09 | Provider-specific idempotency/status/receipt, definitive rejection evidence, remote commit/lost-response and production resolver |
| D02-X-08 | EC-10 | Independent witness/anchor provider, verified receipt and complete committed-history enumeration |
| D02-X-09 | EC-11 | Independent durable recovery source, Foundation/Secret coverage, trusted checkpoint/key bootstrap and restore tests |
| D02-X-10 | EC-12 | Exact source/action/outcome/actor/scope/transaction/append/ack map; A1–A10 fault and history evidence; independent exception/failure domain |
| D02-X-11 | Cross-stream | Versioned mapping contract and source-specific completeness evidence; no stream merge by correlation alone |

## 9. Reviews and acceptance

- **D01:** operational UNKNOWN/quarantine/incident/notification/recovery handling; no invented thresholds or parallel exception queue.
- **D04:** provenance, minimization, records lifecycle, historical access, export, retention/legal hold/deletion advice; no unapproved duration or deletion rule.
- **D05:** exact policy-class and row-level witness eligibility; no runtime inclusion inferred from policy eligibility.
- **Architecture/Security:** actor/scope trust boundaries, independent failure domains, provider/admin/key controls, witness/anchor/recovery integration and redaction.
- **Owner:** final phase acceptance and all reserved decisions; external provider, spend, credentials/key custody, retention, legal hold/deletion, restore/cutover and production launch remain reserved.

DEC-GROUP-003 means AD-040 external reviewer appointment is not an internal W1 delivery prerequisite; no independent certification is claimed. Owner-led internal verification and the formal phase gates remain.

## 10. Explicit non-authorization and current status

This reconciliation authorizes no runtime schema/API/event-envelope change, provider/database/object-store/witness/anchor/recovery source selection, credential/key custody, permission, retention, external outreach/RFQ dispatch, procurement/spend, replay/restore execution, append unblocking, deployment, cutover or production launch.

D02 remains DRAFT / NOT ACCEPTED. D05-W1-ROW-001 approves policy dispositions for 77 direct Foundation constructor rows only; it does not close technical mapping. EC-01..EC-12 and D02-X-01..D02-X-11 remain open to the extent listed above. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 unaccepted; TIA production integration remains after accepted W7.


## 11. EC-08 TIA ToolBroker / Foundation sink detailed current-main delta — 2026-12-08

**Evidence baseline:** `main` after PR #1128 merge, `ac2ca89b58d82f403d9636209129e24a88b50ab1`. This section narrows the EC-08 row in §3 using the FND-061 source characterizations and current `ToolBroker`, invocation-ledger, audit-sink and focused-test sources. It does not replace the broader EC-08 producer/action inventory.

### 11.1 Source-native identities must remain separate

| Identity | Current source behavior | D02 disposition |
|---|---|---|
| Invocation ledger key | SQLite reference key `(task_id, tool_ref, idempotency_key)`; row binds scope and payload digest | Stable local logical invocation key in this reference adapter; production store/durability not established |
| Worker attempt | Optional attempt ID and worker identity are carried in policy-bound execution context and audit metadata | Attempt is not the logical invocation ID; preserve worker and attempt as separate provenance |
| Foundation source event | `FoundationRegistryToolAuditSink.record_attempt` creates a fresh `tia-audit:{uuid4()}` ID on each call | No deterministic same-transition event ID or sink-level idempotency is established |
| Foundation resource/correlation | Resource ID is task ID; correlation ID is copied from task context | Neither field alone uniquely identifies a lifecycle transition |
| Idempotency reference in reason | The key is concatenated into free-form `reason` metadata | It is not a typed uniqueness constraint or exact-event lookup key |

The invocation ledger's uniqueness guard can block a second adapter call on ordinary same-key retry paths. It does not make the separate Foundation append idempotent, prove that an event exists exactly once, or resolve append-committed/lost-ack ambiguity.

### 11.2 Source ordering and state transition requirements

Current ToolBroker ordering is:
1. validate task, lease, capability, tool/effect, idempotency, payload, approval and adapter;
2. claim the invocation ledger row as `started` (with atomic lease fencing for the policy-bound reference path);
3. append Foundation `started` audit;
4. enter the adapter only after the start append returns;
5. on successful adapter return, persist the completed result in the invocation ledger;
6. append Foundation `completed` audit;
7. on entered-adapter exception, mark the ledger `outcome_unknown`, optionally invoke the adapter reconciliation hook, then append Foundation `outcome_unknown`.

The focused tests cover selected read-only replay, no blind write replay, retained claims after start-audit lost acknowledgement/rejection, adapter timeout UNKNOWN and final-audit failure. They do not prove a production Foundation sink acknowledgement, same-event read-back, destination-side effect status or full crash/restart recovery.

The reference SQLite ledger's `mark_unknown` updates only a row still in `started` and does not assert that exactly one row changed. `complete` and `mark_not_executed` do assert one affected row. D02 must decide whether missing/conflicting transition state is an explicit error/quarantine outcome and test it; do not silently infer a successful UNKNOWN transition from a no-op update.

### 11.3 Exact FND-061 contract decisions still required

For the exact `tia.tool.invoke` source action, D02 must decide and test:

1. **Operation/attempt/event identity:** retain a canonical logical invocation identity and distinct attempt identity; define a deterministic, versioned identity for each source lifecycle transition (started/completed/unknown/replay) or explicitly justify another source-native identity strategy.
2. **Append acknowledgement:** return a typed source-specific `COMMITTED`, `REJECTED` or `UNKNOWN` result bound to the exact Foundation event ID and immutable event content. A Python `None` return is not a commit receipt.
3. **Lost-ack resolution:** exact-event read-back by stable event identity and immutable content; duplicate-same-content resolves to the same record, while same identity/different content is CONFLICT / QUARANTINE. Absence is conclusive only under a complete, bounded source query contract.
4. **Crash/restart recovery:** define reconciliation after claim-before-start-append, append-before-adapter, adapter-effect-before-ledger-completion, ledger-completion-before-terminal-append and hook-failure-before-unknown-append.
5. **Effectful destination:** require destination-side idempotency/status lookup and fencing where supported. The local ledger cannot prove remote non-execution or exactly-once effect.
6. **Ledger transition integrity:** require exact affected-row/state checks for `mark_unknown`; missing or conflicting state remains unresolved and non-replayable pending authorized reconciliation.
7. **Production composition:** identify the actual runtime ToolBroker, ledger, Foundation repository, connection/transaction boundaries, worker lifecycle, durability, retention and failure domains. Reference SQLite and fake audit tests are not production evidence.
8. **D04/D01 integration:** constrain the source `reason` field separately from witness-side reason exclusion; define UNKNOWN/quarantine/incident ownership without creating a parallel exception queue or granting replay authority.

### 11.4 EC-08 disposition

**Bounded source finding:** local invocation deduplication and no-blind-replay controls exist in the inspected reference implementation. Foundation source-event idempotency, typed append acknowledgement, exact-event read-back, complete recovery and production durability remain OPEN / NOT PROVEN. The broader EC-08 inventory also remains open for employee/worker/role actor binding, exact Business scope, pre-service denial coverage, RFQ dispatch and other unlisted actions.

### 11.5 Current-main actor/test evidence refinement — PR #1146

The current-main FND-061 note §11 now reconciles the separate evidence surfaces:
- Foundation authorizer fixture tests worker-to-authenticated-employee equality, exact role/scope authorization and temporary-session closure.
- ToolBroker tests prove policy-bound `worker_id` + `attempt_id` audit field selection and role-only `role_id` fallback, but use directly constructed contexts with fake authorizer/audit objects.
- Runtime composition proves the worker and ToolBroker share the same `FoundationAgentCapabilityAuthorizer`; its credential provider deliberately refuses credential retrieval during composition, so it does not execute a task.
- Foundation sink tests prove event mapping and normal reference-SQLite reopen persistence, but do not authenticate the supplied actor or test append ambiguity.

**Correction to shorthand in earlier queue text:** ToolBroker actor is not universally a role ID. It is `worker_id` on the policy-bound path and `role_id` on the role-only path. Neither string alone is a universal principal identity. Preserve principal ID, employee ID, worker ID, role ID and attempt ID as distinct provenance.

No current test proves same-invocation continuity from authenticated Foundation employee and claimed worker through role/attempt/exact Scope to the persisted Foundation AuditEvent. This integrated test remains a post-D02/D05 acceptance requirement; no identity schema or runtime bridge is approved by this refinement.

This is a D02 source reconciliation update only. It does not accept the versioned envelope draft, authorize a schema/API change, select a production repository, permit provider use or external dispatch, or close EC-08/W1.

No application source, tests, schema, API, permissions, provider, credentials, keys, telemetry, retention/export, deployment or production settings changed. D02 remains DRAFT / NOT ACCEPTED; W1/#521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.


## 12. EC-08 TIA application audit ordering and RFQ approval boundary — 2026-12-08

**Evidence baseline:** current `main` after PR #1129 merge, `03cea8e74ffded1892ab72a0f4ddf0c93e7f7f32`. This section revalidates the 17 bounded TIA application helper actions against `src/tia/application.py`, the shared helper register, Foundation application approval wrappers and the RFQ public interface. It is not an exhaustive TIA call graph or proof of external delivery.

### 12.1 Actor and append shape

- `TIAApplication._authorize` calls Foundation `check_scope_access_as` with the requested permission and scope, then returns `context.principal.employee_id`.
- `TIAApplication._audit` constructs a fresh `tia-audit:{uuid4().hex}` Foundation event with that employee ID, exact action/resource values, `business:{business_id}`, outcome `completed`; it does not pass a correlation ID or a typed append acknowledgement to the caller.
- The helper uses the injected Foundation application's repository. This source does not itself establish which repository adapter is selected in production.
- This employee actor is distinct from the ToolBroker sink's `context.worker_id or context.role.role_id` actor selection. Preserve employee, worker and role as separate source provenance.

### 12.2 Post-read versus transaction-wrapped paths

The inspected TIA application has two materially different append patterns:

| Path family | Source ordering | Failure implication |
|---|---|---|
| Read paths: `tia.request.read`, `tia.counterparty.read`, `tia.rfq.read`, `tia.offer.read` | Authorize → fetch/list from TIA repository → append Foundation audit | The business read may already have returned data from its repository before the audit append raises; there is no encompassing read+audit transaction shown. D02/D01 must preserve the access result and separately classify missing/ambiguous audit evidence; do not claim a complete read history. |
| Transaction-wrapped create/update/analysis paths | Enter `foundation.repository.transaction()`, perform TIA repository/service work, then append Foundation audit before leaving the context | Source code establishes a local transaction context around these operations. It does not by itself prove that every injected TIA repository shares the same connection/transaction or that external adapter effects roll back with Foundation. |
| Discovery / website inspection | Adapter/service call occurs inside the Foundation repository transaction context; audit append follows returned result(s) | An external adapter effect may occur outside the Foundation database's atomic failure domain. A rollback cannot be assumed to undo a remote request, website fetch or other external effect. Preserve UNKNOWN where an external effect may have occurred. |

For `run_discovery_as`, the application retrieves the request before the transaction, then calls the injected DiscoveryIngestionService/adapter inside the transaction and appends `tia.discovery.run` after it returns. For website inspection, it retrieves the counterparty before the transaction, invokes the injected inspection adapter inside it, appends one evidence event per returned record and then `tia.website.inspect`. These orderings require adapter-specific effect and audit-failure tests; the surrounding context manager alone is not remote atomicity evidence.

### 12.3 RFQ approval is not dispatch

The bounded source path is:
1. `submit_rfq_for_approval_as` checks the RFQ repository is configured and authorizes `tia.rfq.submit` for the Business.
2. It loads the RFQ draft and returns early if already `ready_for_approval` with an approval reference.
3. Otherwise it derives `APR-RFQ-{rfq_id}`; if absent, it asks Foundation to create and submit an approval request with action `tia.rfq.dispatch`. If present, it validates action, exact Business scope, requester and preparer, then may submit a DRAFT request or reject a rejected/withdrawn request.
4. It transitions the local RFQ draft to `ready_for_approval`, saves with expected version inside a Foundation repository transaction and appends `tia.rfq.submit_for_approval`.

The Foundation application wrapper derives requester/preparer from the trusted employee context and rejects the Owner as requester/preparer for this independent-approval workflow. The action `tia.rfq.dispatch` is an approval-request action identifier; the distinct TIA audit action is `tia.rfq.submit_for_approval`. Neither event proves an outbound message was sent, accepted by a transport, or delivered to a buyer/supplier.

The public `src/tia/outreach/__init__.py` module explicitly describes the package as RFQ drafting and states that no outbound dispatch adapter is included. In the inspected source set, no external RFQ dispatch producer or delivery receipt was established. The separate approval creation/submission calls precede the later RFQ save/audit transaction in `TIAApplication`; do not assume one encompassing transaction across those steps without proving the underlying Foundation approval workflow transaction boundaries and injected repository composition. This is a source-ordering observation, not a claim that a partial approval record was observed in production.

### 12.4 D02 closure evidence

For the bounded 17 actions and RFQ path, D02 still requires:
- fault injection for post-read audit append rejection/lost acknowledgement and a caller-visible safe outcome;
- proof of shared connection/transaction membership for each TIA repository and the Foundation repository, or explicit split-commit/reconciliation rules;
- adapter-specific before-effect/after-effect/UNKNOWN and retry tests for discovery and website inspection;
- exact same-event identity/read-back and bounded history completeness, not just a successful helper call;
- end-to-end RFQ approval-to-transport mapping only if an actual outbound producer is later introduced and separately authorized; until then, do not claim dispatch/delivery;
- D04 treatment of the source event metadata and D01 ownership of read-with-unknown-audit / external-effect UNKNOWN states.

**Disposition:** the 17 helper actions and their employee actor path are bounded source evidence, not exhaustive EC-08 coverage. Post-read append ambiguity, split transaction boundaries, external adapter effects, stable event/ack/read-back and production composition remain OPEN / NOT PROVEN. RFQ approval remains distinct from external dispatch, for which no outbound adapter was identified in the inspected source set.

Documentation/source reconciliation only. No application source, tests, schema, API, permission, provider, credentials, keys, telemetry, retention/export, deployment or production settings changed. No external dispatch or outreach authorized. D02 remains DRAFT / NOT ACCEPTED; W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.


## 13. EC-09 TIA outbox relay comparison — reconciliation, provider usage and model usage — 2026-12-08

**Evidence baseline:** current `main` after PR #1130 merge, `cf247a4511d45d52b03b7bde95ad82273e26f160`. This section compares the bounded relay implementations in `src/tia/agents/reconciliation_outbox.py` and `src/tia/agents/model_usage_audit.py`. It is source characterization, not proof that a production scheduler or repository composition is active.

### 13.1 Three distinct source-outbox identities and actor rules

| Relay | Foundation event identity | Actor provenance | Source row |
|---|---|---|---|
| Provider reconciliation | `tia-reconciliation-outbox:{event_id}` | `actor_role_id` copied as Foundation `actor_id` | Reconciliation audit outbox row keyed by its event ID |
| Provider usage | `tia-provider-usage-outbox:{event_id}` | `actor_id` copied from usage outbox | Provider usage audit outbox row |
| Model usage | `outbox_id` itself | Persisted `foundation_actor_id`, resolved from role/scope or worker+role+scope; worker path requires task attempt ID | Model usage audit outbox row |

These event IDs are deterministic relative to their source outbox rows, unlike the fresh UUID generated for each direct ToolBroker sink call. They are not interchangeable with the logical invocation idempotency key, provider reservation ID, task ID or worker attempt ID.

Model usage has a stronger actor freeze in this source path: if no Foundation actor is already persisted, the relay resolves the trusted actor and writes `foundation_actor_id` into the source outbox before the Foundation append. A later retry uses that frozen actor. For worker-bound rows, the resolver must expose `resolve_actor_id_for_worker` and a task attempt ID must be present. Reconciliation and provider-usage relay code instead copies role/actor identifiers from its outbox row; the inspected relay methods do not perform that same employee-resolution step.

### 13.2 Append-or-confirm and source acknowledgement

**Reconciliation and provider-usage relay (`ReconciliationOutboxRelay`):**
- Derives a deterministic Foundation event from the immutable outbox row.
- Calls Foundation `append_audit`.
- If append raises, queries `list_audit_events(resource_type, resource_id)`, filters by exact event ID and requires exactly one full dataclass-equal event before treating the append as delivered.
- Only after append/confirmation does it acknowledge the source outbox row.
- Batch variants isolate per-row exceptions, return failed source event IDs and health counters, and leave failed rows pending. Non-batch variants stop at the first error.
- Provider-usage outbox content is required to include reservation, scope, actor, task/correlation, provider/service/tool, idempotency key, payload digest, provider request/receipt references, units/cost/currency, outcome and creation time. Its action is selected from a closed outcome map.

**Model-usage relay (`SQLiteModelUsageAuditOutboxRelay`):**
- Builds an expected event using the deterministic outbox ID, frozen Foundation actor, fixed `tia.model_usage.{event_type}` action, exact Business scope, minimized reason and correlation ID.
- Performs exact-event lookup before append. Existing same-ID/different-content or duplicate-ID records raise a relay error; no match triggers append.
- Where the Foundation repository exposes an idle SQLite connection and transaction method, the relay lets the repository own the append transaction. Otherwise it preserves shared-connection behavior and commits an open transaction after append.
- If append/commit raises, it rolls back an open Foundation transaction, refreshes the repository read model where supported, and performs exact-event confirmation. It acknowledges the source row only after append/confirmation.
- Source acknowledgement is a SQLite compare-and-set from PENDING to DELIVERED, requires one affected row or proves the row is already DELIVERED with the same Foundation event ID, then commits. Failure rolls back the source transaction.
- Batch mode suppresses exception details and returns failed outbox IDs plus pending/oldest-pending health.

### 13.3 What this source evidence improves — and what it does not prove

**Bounded positive evidence:** unlike the direct ToolBroker sink, these relays have deterministic event identity tied to a durable source-outbox identity, append-or-confirm logic and source acknowledgement after Foundation confirmation. Model usage additionally freezes actor identity and performs a compare-and-set acknowledgement. These are materially stronger reference patterns for D02 to evaluate.

**Still not proven / open:**
1. The Foundation repository protocol's `list_audit_events` has only optional correlation/resource filters; it has no typed exact-event lookup, cursor, snapshot/high-water mark or explicit completeness result. Relay-side filtering by event ID is not itself a proof that a negative lookup is complete under every repository adapter or failure mode.
2. Reconciliation/provider-usage source acknowledgement methods are injected ports. The relay code calls them after confirmation, but their concrete durable transaction, compare-and-set and exact-row-count behavior must be proven per production store. Do not infer the model-usage CAS guarantee applies to these stores.
3. Reconciliation relay actor is copied from `actor_role_id`; model usage resolves/fixes an employee/principal actor when the row does not already contain one. The intended policy for role-vs-employee actor attribution must remain source-specific and D05/D02-reviewed.
4. Deterministic source-outbox event IDs do not prove that outbox creation was atomic with the originating business/provider state transition. The provider-usage module documents a shared SQLite transaction with SETTLED state; production connection identity and transaction composition still need evidence.
5. No production scheduler, worker lifecycle, selected Foundation repository, durable database, backup/restore, retention or failure-domain binding is established by these relay classes alone.
6. A relay's exact-match retry does not supply a complete historical stream, independent witness receipt, or a general typed COMMITTED/REJECTED/UNKNOWN API for all Foundation producers.
7. The model-usage relay's reason allowlist excludes detailed JSON, prompts, tokens, costs and outputs; provider-usage relay intentionally records provider receipt/metering references in its reason. D04 must decide the source-specific minimization/retention treatment rather than copying one relay's policy to another.

### 13.4 D02 disposition and next evidence

D02 should use these relays as candidate reference patterns, not silently generalize them to FND-061, TIA application helpers or all Foundation producers. Closure requires:
- source-store implementation and transaction/acknowledgement tests for reconciliation and provider usage;
- append-then-raise, lost acknowledgement, exact duplicate, same-ID/different-content and lookup failure tests for each relay/repository adapter;
- exact event lookup with bounded completeness semantics or an explicit UNKNOWN result for negative lookup;
- proof that each source outbox is committed atomically with its originating state transition and that the actual runtime invokes the relay;
- actor-resolution policy and immutable provenance for role, employee, worker and task attempt;
- D04 review of each reason-field allowlist and records lifecycle;
- separate D01 disposition for pending, failed, quarantined and operationally escalated outbox rows.

**Disposition:** reference outbox patterns demonstrate deterministic event identity and append-or-confirm behavior in selected TIA relay paths. They do not close Foundation-wide event acknowledgement/read-back, D02, D04, D01, production composition or W1.

Documentation/source reconciliation only. No application source, tests, schema, API, permissions, providers, credentials, keys, telemetry, retention/export, deployment or production settings changed. D02 remains DRAFT / NOT ACCEPTED; W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.


## 14. EC-10 SQLite source-outbox acknowledgement row-count semantics — 2026-12-08

**Evidence baseline:** `main` after PR #1131 merge. Bounded implementations inspected:
- `src/tia/agents/sqlite_reconciliation.py::acknowledge_audit_outbox`
- `src/ai_group_platform/usage.py::acknowledge_provider_usage_audit_outbox`
- relay caller: `src/tia/agents/reconciliation_outbox.py`
- focused coverage: `tests/test_tia_reconciliation_outbox.py`, `tests/test_tia_sqlite_reconciliation.py`, `tests/test_platform_usage.py`.

### 14.1 Shared acknowledgement implementation

Both SQLite source stores:
1. Reject acknowledgement when their connection is already in a transaction.
2. Start `BEGIN IMMEDIATE`.
3. Update the matching source outbox row only when `event_id=? AND delivered_at IS NULL`.
4. Accept `cursor.rowcount` values **0 or 1**; only values outside that range are rejected.
5. Commit the transaction; roll back on an exception.

The provider-usage source outbox is inserted in the same local transaction as reservation/settlement state when the corresponding audit metadata is supplied. The reconciliation design review records the reconciliation result and its pending audit-outbox row as one local commit. These facts establish a local source-state/outbox boundary for the inspected SQLite reference paths, not a transaction with Foundation.

### 14.2 The zero-row ambiguity

A row count of zero can mean either:
- the exact event row already exists but is no longer pending (an idempotent repeated acknowledgement); or
- no matching event row exists (for example, deletion, wrong event ID, or source-store inconsistency).

The current acknowledgement methods do not distinguish those cases with a follow-up read, exact state comparison or explicit acknowledgement result. Consequently, the caller can receive a successful return and the relay can increment its delivered count even though the requested source row was absent. This is a bounded source-store contract gap; it does not negate the positive append-or-confirm behavior at the Foundation side.

The current API returns `None`, not a typed outcome such as `ACKNOWLEDGED`, `ALREADY_ACKNOWLEDGED`, `NOT_FOUND` or `UNKNOWN`. It also does not expose a durable receipt tying the source acknowledgement to the exact Foundation event fingerprint.

### 14.3 Existing tests and uncovered cases

The focused tests cover useful failure windows:
- Foundation append succeeds, source acknowledgement fails, event remains pending, and retry confirms the same Foundation event rather than creating a duplicate.
- Cancellation during acknowledgement propagates and leaves the source event pending.
- The SQLite acknowledgement methods reject invocation inside an already active transaction and commit their own acknowledgement transaction otherwise.
- Relay batch tests isolate ordinary per-event failures and expose pending/oldest-pending health.

The inspected tests do not establish the missing-row versus already-delivered distinction for a zero-row update, nor do they prove a typed acknowledgement receipt, exact row identity readback, concurrent duplicate acknowledgement semantics across independent connections, or production database durability.

### 14.4 D02 closure proposal — not an implementation authorization

For both source stores, the contract should distinguish:
- exactly one pending row changed to delivered;
- exact event already delivered, with immutable row identity/content confirmed;
- event row not found;
- source state ambiguous because readback/commit failed.

At minimum, a zero-row update must perform an exact event-ID readback and confirm the row is already delivered with the expected immutable event identity; otherwise it must fail closed or return an explicit UNKNOWN. Tests should inject missing IDs, already-delivered rows, wrong IDs, commit/ack lost responses, duplicate concurrent acknowledgements, and readback failure.

The relay should increment delivered count only for a confirmed ACKNOWLEDGED or ALREADY_ACKNOWLEDGED result. D01 should define how NOT_FOUND and UNKNOWN are retained, quarantined and escalated; D04 should govern the acknowledgement receipt fields and retention.

**Disposition:** source outbox creation and Foundation append-or-confirm are useful bounded reference patterns. The SQLite acknowledgement methods' accepted zero-row result leaves an unresolved missing-row ambiguity. This does not close D02, D01, D04, production composition or W1.

Documentation/source reconciliation only. No application source, tests, schema, API, permissions, providers, credentials, keys, telemetry, retention/export, deployment or production settings changed. D02 remains DRAFT / NOT ACCEPTED; W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.


## 15. EC-11 relay construction versus execution/scheduling boundary — 2026-12-08

**Evidence baseline:** current `main` after PR #1132 merge. Inspected:
- `src/tia/agents/runtime.py::build_tia_agent_runtime`
- `src/tia/agents/reconciliation_outbox.py`
- `src/tia/agents/model_usage_audit.py`
- `docs/operations/TIA_MODEL_USAGE_RELAY_OPERATIONS_CONTRACT.md`
- bounded GitHub source search for relay constructors and invocation methods.

### 15.1 Three distinct lifecycle states

| Relay path | Construction/composition evidence | Execution/scheduling evidence in inspected source |
|---|---|---|
| Reconciliation audit outbox | `ReconciliationOutboxRelay` accepts injected outbox store and Foundation repository | Class exposes bounded relay methods; inspected source references are implementation and tests. No non-test scheduler/worker invocation was found in the bounded search. |
| Provider-usage audit outbox | Reuses `ReconciliationOutboxRelay` with an injected usage outbox store | Same relay class exposes `relay_provider_usage_pending` and batch method; no non-test scheduled caller was found in the bounded search. |
| Model-usage audit outbox | `build_tia_agent_runtime` constructs `SQLiteModelUsageAuditOutboxRelay` for a `RoutedLLMRoleExecutor`, injecting its model usage guard connection, Foundation repository and Foundation actor resolver | Runtime exposes `model_usage_audit_relay`; builder does not invoke `relay_pending`, start a background worker, own a scheduler, or set cadence/overlap policy. Operations contract explicitly assigns scheduling and lifecycle to the embedding host. |

### 15.2 Consequence for evidence claims

Construction is not execution. The model-usage path has a concrete runtime composition seam, but delivery occurs only if the embedding host explicitly schedules the exposed relay. For reconciliation and provider usage, the inspected source establishes relay classes and reference stores/tests, not a non-test host composition or scheduled invocation.

The operations contract gives the model-usage host a bounded operational pattern: configured batch limit, one scheduler owner for the reference SQLite deployment, no overlapping ticks, explicit lifecycle, restart against the same stores, UTC age metrics, and host-owned alerting. It also states there is no packaged scheduler, approved cadence, numeric threshold, SLO, RTO or RPO in this reference contract. These are requirements for a future host, not evidence that one is deployed.

### 15.3 D02 / D01 closure evidence

Before claiming relay delivery is operational:
1. Identify the actual host process, owner, scheduler identity, startup/shutdown path and invocation cadence for each relay separately.
2. Prove the exact source and Foundation repositories/connections selected by that host, including durable storage, restart and backup/restore behavior.
3. Demonstrate no overlapping ticks or define a tested lease/coordination contract; the SQLite reference store is not a distributed scheduler lease.
4. Export and alert on pending count, oldest pending age, last successful tick, batch failures and durable delivery evidence without logging payloads or raw exception details.
5. Define retry, quarantine, operator escalation and recovery ownership for permanently failing or ambiguous records; do not clear or manually mark pending rows delivered.
6. Keep the independent Foundation witness gap separate: the inspected cross-store register states the Group Tool witness path is not a Foundation-event-to-witness bridge. Do not infer that relaying an event into Foundation `audit_events` means it has been independently witnessed.

**Disposition:** model-usage relay construction is present in the reference runtime, while scheduling is caller-owned and not started by the builder. Reconciliation/provider-usage relays have bounded reference implementations but no non-test scheduled caller identified in the inspected search. No production scheduler, durable production repository, independent Foundation-event witness, operational alert owner or production acceptance is established. D02, D01, D04 and W1 remain open.

Documentation/source reconciliation only. No runtime, tests, schema, API, permissions, providers, credentials, keys, telemetry, retention/export, deployment or production settings changed. D02 remains DRAFT / NOT ACCEPTED; W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.


## 16. EC-12 Foundation-to-witness bridge and complete-history boundary — 2026-12-08

**Evidence baseline:** current `main` after PR #1133 merge. Cross-checked:
- `docs/implementation/W1_AUDIT_RELAY_WITNESS_CONFORMANCE_GAP_MATRIX.md`, GAP-06/GAP-07 and its producer-family inventory;
- `docs/implementation/W1_TIA_AUDIT_DELIVERY_WITNESS_BOUNDARY_REVIEW.md`;
- `src/group_operating_systems/tools/audit_witness.py`;
- `src/group_operating_systems/tools/foundation_context.py`;
- `src/group_foundation/repository.py` and `src/group_foundation/sqlite_repository.py`;
- `docs/implementation/W1_1A_RECOVERY_SOURCE_COVERAGE_MATRIX.md`.

### 16.1 The two audit authorities remain separate

**Foundation `AuditEvent`:** the source model carries event ID, actor, action, resource type/ID, opaque scope key, outcome, reason, occurrence time and correlation ID. Its repository boundary is append plus filtered listing. The model does not carry Group Tool stream/epoch/sequence/hash, witness intent/receipt, or a versioned event-class identifier.

**Group Tool `PreparedGroupToolAuditEvent`:** this is a distinct immutable event model with its own Group/Company/Business scope, stream ID, sequence, previous hash and event hash. `AuditAppendWitnessCoordinator` is explicitly constructed around `SQLiteGroupToolAuditSink`, a witness-store port and a Foundation-bound authorizer. The coordinator prepares and witnesses Group Tool events; it is not a Foundation `AuditEvent` adapter.

The class name `FoundationWitnessedGroupToolAuditSink` therefore means Foundation authorization is used for Group Tool event witnessing. It does not mean rows already written to Foundation `audit_events` have been independently witnessed.

### 16.2 No current Foundation-to-witness or recovery bridge found

The TIA reconciliation, provider-usage and model-usage relays append/confirm Foundation `AuditEvent` and acknowledge their source outboxes. The inspected relay paths do not create a Group Tool witness intent, obtain a COMMITTED witness receipt, or cross-check an authenticated complete-history manifest before source acknowledgement.

The current recovery factory consumes `PreparedGroupToolAuditEvent`-shaped records. The recovery-source matrix identifies no Foundation `AuditEvent` adapter and no SecretAccess audit adapter. Consequently:
- Foundation-to-Group-Tool witness bridge: **NOT FOUND / NOT PROVEN**;
- Foundation-to-recovery-source mapping: **NOT FOUND / NOT PROVEN**;
- SecretAccess-to-recovery mapping: **NOT FOUND / NOT PROVEN**.

This is a bounded source-search result, not a claim that no external integration exists.

### 16.3 Event-class eligibility is not yet assigned

The GAP-06/GAP-07 matrix identifies producer families across Foundation identity/access/workforce, permission/governance/approvals, evidence/registry, Company Factory/venture workflows and TIA. It marks each family **UNASSIGNED** pending an authoritative versioned event-class coverage policy.

No source review here assigns any producer family to witness-required, Foundation-only or excluded. In particular, the TIA commercial actions, privileged approvals, evidence changes, authentication/access denials and audit-history reads must not inherit witness eligibility by analogy or by the presence of a Group Tool witness service. `SecretAccessAuditEvent` remains a separate event model whose coverage relationship requires an explicit policy decision.

### 16.4 Foundation history API cannot prove absence or completeness

`RegistryRepository.list_audit_events` accepts correlation ID, resource type and resource ID filters. The inspected contract has no event-ID filter, scope filter, stable cursor, snapshot token, high-water mark, expected count/page count, or terminal completeness assertion. The SQLite adapter orders filtered results by `occurred_at, rowid`; `rowid` is local storage ordering, not an approved stream sequence. A negative filtered read or reaching the end of this API cannot establish complete history or prove that an event is absent.

The existing TIA relay's exact-match read-back is a bounded append-recovery mechanism for its known event identity. It is not a complete-history enumeration protocol and cannot be generalized to every Foundation producer.

### 16.5 Required contract decisions before any bridge implementation

1. D05/authorized policy owner must assign each exact producer sub-event to witness-required, Foundation-only or excluded, with versioned owner/change authority. Unlisted or unknown classes must not silently become witnessed.
2. D02 must define a source-preserving bridge record binding original source event/outbox identity, Foundation event identity, canonical minimized envelope version, exact scope, witness stream/epoch, intent and receipt identities, and retry/conflict behavior. It must not overwrite or synthesize the source event.
3. Define separate durable state transitions and COMMITTED/REJECTED/UNKNOWN semantics for source append, Foundation append, witness prepare/finalize and source acknowledgement. A witness-required source row cannot become terminally acknowledged until the exact Foundation event and exact committed witness receipt are confirmed.
4. Architecture/Security must approve the Foundation history enumeration contract: pinned snapshot, stable bounded cursor, trusted high-water, expected count/range and terminal completeness proof. Incomplete/unavailable reads remain UNKNOWN / NOT_PROVABLE; only complete trusted enumerations can support CONFIRMED_GAP.
5. Keep recovery-source mapping separate from witness acceptance. The recovery adapter must preserve original event metadata and prove completeness; a digest or witness receipt alone cannot reconstruct the Foundation record.
6. AD-040 must independently assess the eventual contract and implementation. No self-review or reference test double substitutes for independent assurance.

**Disposition:** the inspected code supports a separate Group Tool witness protocol and TIA-to-Foundation append/confirm relays. It does not establish a Foundation-to-witness bridge, Foundation recovery adapter, event-class eligibility policy or complete Foundation history. GAP-06/GAP-07 remain OPEN; D02 remains DRAFT / NOT ACCEPTED; Architecture/Security remains REVIEWED-WITH-BLOCKERS; AD-040 remains NOT ASSIGNED / NOT STARTED; W1/#521 remains OPEN / BLOCKING W2.

Documentation/source reconciliation only. No runtime, tests, schema, API, permissions, providers, credentials, keys, telemetry, retention/export, deployment or production settings changed. W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.


## 17. EC-12 SecretAccessService current-main fault and composition delta — 2026-12-08

**Evidence baseline:** current `main` after PR #1134 merge. Revalidated against:
- `src/group_foundation/secrets.py`;
- `tests/test_secret_provider.py`;
- `tests/test_tia_ec12_broker_gateway_integration_probes.py`;
- `docs/implementation/W1_A4_SECRET_DENIAL_PRESERVATION_IMPLEMENTATION_RECONCILIATION_2026-12-08.md`;
- `docs/implementation/W1_EXECUTED_AUDIT_FAILURE_CHARACTERIZATION_RESULTS_2026-12-06.md`;
- `docs/implementation/SECRET_ACCESS_AUDIT_D02_TECHNICAL_CONTRACT.md` r1.1;
- `docs/implementation/D01_W1_EC12_OPERATIONAL_REVIEW.md`;
- `docs/implementation/W1_EC12_TIA_PRE_SERVICE_DENIAL_SOURCE_MAP.md`.

### 17.1 A4 is implemented narrowly; the independent exception obligation is not

Current `SecretAccessService._record_denial` attempts the metadata-only `denied` event. If `SecretAuditPort.record` raises, it emits a best-effort local logger diagnostic with fixed `failure_code=secret_denial_audit_append_failed` and exception type name only. It excludes actor, scope, secret ID, exception message and secret material. A failing logging handler is swallowed; control then raises the original `AccessDeniedError`. The shared authorization gate therefore continues to block the protected store operation.

The PR #1086 evidence record and focused tests establish this bounded caller-visible result, including logger-handler failure and zero protected reads. This supersedes the older F-02 source observation that the Secret audit exception replaced the denial.

**Not established:** the logger is not a durable operational exception record, independent alert channel, delivery receipt or operator acknowledgement. D01 explicitly requires a separately governed exception/alert path and says that its own unavailable/unknown state must remain visible. A4 is therefore **CALLER DENIAL PRESERVATION: PROVEN WITHIN THE TESTED SECRET SERVICE PATH; INDEPENDENT EXCEPTION CHANNEL: NOT PROVEN**.

### 17.2 Post-operation append ordering remains an actual ambiguity

Current service ordering is:
- `put_version`: provider write returns, then `_record(secret.write, staged)`;
- `activate_version`: provider activation returns, then `_record(secret.activate, active)`;
- `retire_version`: provider retirement returns, then `_record(secret.retire, retired)`;
- `retrieve_jit`: provider read returns, then `_record(secret.read, allowed)`; secret material is not returned when that append raises, but the read has already occurred;
- `list_versions`: provider listing returns, then `_record(secret.list_versions, allowed)`.

The executed characterization record for PR #961 identifies passing tests for write, activation and retirement where the reference provider mutation persists although the caller receives the audit append exception. The A4 implementation record states the allowed-read append-failure test remains and the read may already have occurred. These tests characterize ordering and ambiguity; they do not prove production provider behavior, rollback, durable intent, stable operation identity, idempotency or authoritative status lookup.

The current `SecretAuditPort.record` returns `None`; it has no typed COMMITTED/REJECTED/UNKNOWN acknowledgement. The source event has no stable event ID, operation ID, stream ID, sequence or schema version. No same-identity status/read-back contract exists.

### 17.3 Outcome coverage remains below the approved D05 taxonomy

D05-W1-EC12-001 includes provider/storage failure and audit-evidence failure/uncertain outcome as in-scope outcomes, and requires operation outcome to remain distinct from audit-recording outcome.

Current service code explicitly records `secret.read / not_found` for `RecordNotFoundError`, but does not normalize provider exceptions for read, write, activate, list or retire into `provider_failure` events. A generic audit append exception after a successful provider action is not itself a durable Secret stream event; the separate exception path is still absent. No raw exception or secret payload may be copied as a workaround.

### 17.4 Reference sink and production composition are not evidenced

`InMemorySecretAuditStore` is an in-memory list and the module labels the included adapters as test/development references, not production secret management. A bounded exact search for `SecretAccessService(` found constructor wiring in the focused test modules; no non-test source composition was identified in that search. This is a bounded repository search, not proof that no external composition exists.

No configured durable Secret audit repository, typed receipt/read-back, independently administered audit anchor, production SecretAccessService composition, or independent exception delivery was established by this review.

### 17.5 TIA pre-service attribution must be reconciled to the later ToolBroker fix

The 2026-12-05 pre-service source map correctly distinguishes TIA-local checks, Foundation authorization, and SecretAccessService events, and prohibits fabricating Secret events for requests that never reach the service. Its earlier statement that post-start gateway rejection is generically recorded as `outcome_unknown` must be read with the later PR #1091 change: the current ToolBroker recognizes `ToolAdapterNotStarted` / `TIASecretAccessDenied`, attempts the existing `not_executed_before_provider` terminal transition/audit, and preserves the caller denial if bookkeeping fails. The focused integrated probe `test_second_foundation_denial_after_started_is_known_not_executed_before_provider` exercises one second-Foundation-denial path.

That later fix does not by itself establish exhaustive classification for every local gateway branch, a dedicated gateway audit sink, complete first-Foundation-denial call-site evidence, or a trusted cross-source correlation identity. The first Foundation authorization still occurs before ToolBroker's `started` event and relies on the Foundation source. Do not treat the Secret stream as a complete attempt ledger.

### 17.6 Required closure evidence

1. Reconcile D02 r1.1 F-01/F-03 and A1–A10 against the current source and exact tests; distinguish already implemented A4 denial preservation from the still-missing independent exception channel.
2. Define durable intent-before-effect, stable operation/event identity, typed append acknowledgement and exact same-identity status resolution before any sensitive mutation can be considered production-eligible.
3. Define normalized provider-failure outcomes for each operation without raw exception or secret material; preserve UNKNOWN when provider effect cannot be ruled out.
4. Complete branch-by-branch TIA pre-service mapping against the later `ToolAdapterNotStarted` behavior, including first vs second Foundation authorization, local capability/role/Business/alias failures, and the authoritative source for each.
5. Establish the actual SecretAccessService/audit composition, durable custody, read-only historical access, pinned complete enumeration, and a separate exception channel with independently reviewed failure domains and acknowledgement.
6. Obtain D04 lifecycle advice, Architecture/Security closure, and AD-040 independent assurance; preserve all Owner-reserved decisions.

**Disposition:** A4 caller-visible denial preservation is a bounded implemented control. Post-operation audit ambiguity, provider-failure coverage, stable identity/typed acknowledgement, durable Secret audit custody, complete TIA pre-service attribution, historical enumeration and the independent exception channel remain OPEN / NOT PROVEN. D02 r1.1 remains REVIEW-RECONCILIATION DRAFT / NOT ACCEPTED; A1–A10 remain open; AD-040 remains NOT ASSIGNED / NOT STARTED; W1/#521 remains OPEN / BLOCKING W2.

Documentation/source reconciliation only. No runtime, tests, schema, API, permissions, providers, credentials, keys, telemetry, retention/export, deployment or production settings changed. W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.


## 18. EC-12 D01 exception-channel composition boundary — 2026-12-08

**Evidence baseline:** current `main` after PR #1135 merge. Revalidated against:
- `src/ai_group_platform/incidents.py`;
- `src/ai_group_platform/incident_workflow.py`;
- `src/ai_group_platform/internal_notifications.py`;
- `src/group_operating_systems/tasks/sla_incident_linkage.py`;
- `docs/implementation/D01_W1_EC12_OPERATIONAL_REVIEW.md`;
- `docs/implementation/D01_W1_EC12_OPERATIONAL_REVIEW.md`'s referenced incident/notification and D01 operational boundaries;
- `docs/implementation/W1_AUDIT_WITNESS_AND_OPERATIONS_EVIDENCE_REVIEW.md`;
- `docs/implementation/D02_EC05_EC12_REVIEW_RECONCILIATION_AND_TEST_PLAN.md`.

### 18.1 D01's reuse direction is valid, but no generic trusted create path is present

D01 directs reuse of the existing Platform Incident Registry and internal notification/work-assignment capability rather than creating a parallel exception queue. The inspected current source supports bounded pieces of that direction, but not a generic trusted EC-12 exception-open flow:

- `SQLiteIncidentRegistry.open_or_get` is a low-level Business-keyed persistence primitive. It accepts a caller-supplied `business_id`, creates an OPENED event with actor `SYSTEM`, and does not itself verify trusted request context, exact Group/Company/Business ancestry or an action-specific permission.
- `IncidentApplicationService` exposes trusted exact-Business `get`, `list_active` and `transition`. It has no trusted incident-open/create method.
- `SQLiteInternalNotificationInbox.create_incident_notification` is a low-level write that accepts supplied source event, Business, Group, Company and incident IDs. It does not validate trusted actor, canonical scope ancestry or authorization itself; its notification type is fixed to `SLA_INCIDENT_OPENED`.
- `InternalNotificationService` exposes trusted exact-Business inbox reads and acknowledge/resolve transitions. It has no trusted notification-creation method.
- `SLABreachIncidentEventHandler` is a bounded worker-event handler for the exact `operations.sla.breach.confirmed` contract. It validates the event payload's Business against its envelope and atomically writes incident, SLA inbox marker and optional notification on one SQLite connection. It is not a generic EC-12 exception handler and does not establish the missing trusted user/service create boundary.

### 18.2 Local persistence and inbox acknowledgement do not establish alert delivery

The inspected incident and notification components are SQLite/local reference capabilities. The internal notification service does not invoke an external mail, SMS, pager, webhook or chat delivery provider. A local notification row, acknowledgement or resolution is not an external delivery receipt, on-call response or independent durability proof.

The bounded operations evidence review also reports no production delivery receipt, escalation timer, on-call rota, distinct executor/reviewer/Owner enforcement, or completed independent restore/paging exercise. No production incident/exception channel composition or its failure-domain independence from the Secret audit sink was established.

### 18.3 Required closure before treating the D01 path as available

1. D01/D02 must define a source-specific EC-12 exception envelope that preserves the denial/operation result separately from audit append failure; only minimized trusted source, actor, exact scope, action, event/operation identity when available, timestamp and normalized failure code may cross the boundary.
2. Architecture/Security must identify the actual authorized producer and trusted service/user identity boundary, exact Business ancestry validation, write acknowledgement, durable store and independent failure domain. Do not call low-level `open_or_get` or inbox writes directly from an untrusted gateway as a substitute.
3. Any future creation path must preserve distinct source event, incident record, notification record and delivery/outbox identity. Reuse the existing systems of record; do not introduce a parallel exception queue or reinterpret SLA-only event handling as generic secret exception support.
4. Define how a failure/UNKNOWN response from incident creation, notification persistence or external delivery is surfaced and escalated without changing the original denial or inventing a delivered state.
5. D01 must establish named accountable operational ownership, executor/reviewer separation and the actual exercised runbook. D04 must advise on record lifecycle/access. Architecture/Security and AD-040 must independently assess the channel and its failure domain.
6. Preserve reserved Owner decisions for production activation, provider/cost, permissions, credentials, retention, export, legal hold and deployment.

**Disposition:** existing incident, notification and SLA linkage components are reusable bounded reference capabilities, but they do not constitute a generic trusted EC-12 exception/alert creation path. D01's operational objectives remain ACCEPT-WITH-CONDITIONS only; independent exception channel, external delivery, production composition and failure-domain independence remain NOT PROVEN. D02 r1.1 remains REVIEW-RECONCILIATION DRAFT / NOT ACCEPTED; A1–A10 remain open; AD-040 remains NOT ASSIGNED / NOT STARTED; W1/#521 remains OPEN / BLOCKING W2.

Documentation/source reconciliation only. No runtime, tests, schema, API, permissions, providers, credentials, keys, telemetry, retention/export, deployment or production settings changed. W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.
