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
