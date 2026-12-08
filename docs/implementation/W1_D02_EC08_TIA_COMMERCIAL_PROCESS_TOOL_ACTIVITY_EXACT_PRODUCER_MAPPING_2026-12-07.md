# W1 D02 EC-08 — TIA Commercial Process & Tool Activity: Exact Producer Mapping

**Date:** 2026-12-07  
**Status:** CURRENT-SOURCE MAPPING / TECHNICAL BLOCKERS — NOT ACCEPTED CONTRACT  
**Source baseline:** current main `cf765cd3479bf30eaafc577067758344761cb1f1`; PR #1067 remains documentation branch  
**Policy authority:** D05-W1-EC08-001 — APPROVE-WITH-CONDITIONS, bounded policy-class boundary only

> This mapping distinguishes application-level commercial actions, Foundation approval records, TIA ToolBroker invocation events and external effects. It does not approve external outreach, RFQ delivery, offer acceptance, contracts, provider selection, production operation or a universal audit bridge.

## 1. Exact approved EC-08 actions

D05-W1-EC08-001 approves these exact values only:

| Family | Exact EC-08 action values |
|---|---|
| Trade request | `tia.request.create`, `tia.request.read` |
| Counterparty | `tia.counterparty.create`, `tia.counterparty.read` |
| Commercial evidence / discovery / inspection / verification | `tia.evidence.add`, `tia.evidence.add.website_inspection`, `tia.discovery.run`, `tia.website.inspect`, `tia.verification.record` |
| RFQ | `tia.rfq.create`, `tia.rfq.read`, `tia.rfq.submit_for_approval` |
| Offer | `tia.offer.receive`, `tia.offer.read` |
| Analysis / risk / reporting | `tia.analysis.run`, `tia.risk.review`, `tia.report.generate` |
| TIA ToolBroker | `tia.tool.invoke` |

No blanket `tia.*` coverage is approved.

**Explicit boundary:** `tia.rfq.dispatch` is not an EC-08 event. It is the action identifier on the Foundation approval request and belongs to EC-03. The inspected TIA application transitions the RFQ to `ready_for_approval`; no outbound dispatch/delivery producer was found in the bounded source inspection. The RFQ's EC-08 `submit_for_approval` event and its linked EC-03 ApprovalRequest/ApprovalRecord remain separate records.

Other boundaries: EC-05 Foundation evidence registry; EC-07 task/output; EC-09 provider/model usage and reconciliation; EC-10 Group Tool witness; EC-12 SecretAccessAuditEvent. TIA evidence-add and website-inspection records do not replace EC-05 evidence registry events.

## 2. TIAApplication — Foundation AuditEvent producer

**Source:** `src/tia/application.py`.

### 2.1 Common event shape

- Each protected method calls Foundation `check_scope_access_as` through `_authorize` or `_authorize_business`; actor is derived from `TrustedRequestContext.principal.employee_id`, not caller-supplied record fields.
- `_audit` appends a Foundation `AuditEvent` with random `tia-audit:{uuid}` event ID, authenticated employee actor, exact action, resource type/ID, `scope_key=business:{business_id}`, outcome `completed`.
- Application events do not set correlation ID, reason, a stable operation/idempotency key, or explicit failure outcome.
- `_authorize_business` resolves Business to Group/Company/Business and rechecks exact Scope. Missing Business routes through Foundation access check and fails closed.
- `TIAApplication.__init__` does not enforce that its TIA repositories share the Foundation repository's transaction connection. A surrounding `foundation.repository.transaction()` therefore does not by itself prove atomicity with TIA data stores.

### 2.2 Exact action / source matrix

| Action | Method and source record | Event resource / outcome | Persistence and notable behavior |
|---|---|---|---|
| `tia.request.create` | `create_trade_request_as`; `TradeRequest` | `trade_request` / request ID / completed | TIA request create + Foundation append inside Foundation transaction. Actor overwrites caller's `created_by`. |
| `tia.request.read` | `get_trade_request_as` | `trade_request` / request ID / completed | Read occurs before audit append; no enclosing transaction around both. |
| `tia.counterparty.create` | `create_counterparty_as`; `CounterpartyProfile` | `counterparty` / counterparty ID / completed | Create + append inside Foundation transaction; no constructor-level shared-connection proof. |
| `tia.counterparty.read` | `get_counterparty_as` | `counterparty` / counterparty ID / completed | Read occurs before audit append; no enclosing transaction around both. |
| `tia.evidence.add` | `add_evidence_as`; `EvidenceItem` | `evidence` / evidence ID / completed | Confirms referenced counterparty/request belongs to Business, then evidence add + append in Foundation transaction; TIA evidence store vs Foundation connection atomicity not enforced. |
| `tia.discovery.run` | `run_discovery_as`; request and `DiscoveryRunResult` | `trade_request` / request ID / completed | Discovery adapter runs inside Foundation transaction block; adapter/external effects are not made atomic with local database transaction. |
| `tia.evidence.add.website_inspection` | `inspect_counterparty_website_as`; one event per returned evidence record | `evidence` / each evidence ID / completed | Website inspection and evidence creation run inside Foundation transaction block; records are emitted before final `tia.website.inspect` event. Adapter side effects and Foundation/TIA store connection identity unresolved. |
| `tia.website.inspect` | Same method | `counterparty` / counterparty ID / completed | Final event after per-evidence events. No explicit provider receipt or external-fetch terminal outcome in Foundation event. |
| `tia.verification.record` | `record_verification_as`; `VerificationCheck` | `verification_check` / check ID / completed | Verification record + append inside Foundation transaction block; rationale is stored in verification source record, not copied to Foundation event. |
| `tia.rfq.create` | `create_rfq_as`; `RFQDraft` | `rfq_draft` / RFQ ID / completed | Validates request and counterparty exact Business scope; create + append in Foundation transaction block. |
| `tia.rfq.read` | `get_rfq_as` | `rfq_draft` / RFQ ID / completed | Read occurs before audit append; no enclosing transaction around both. |
| `tia.rfq.submit_for_approval` | `submit_rfq_for_approval_as`; `RFQDraft` transition | `rfq_draft` / RFQ ID / completed | Creates/reuses Foundation ApprovalRequest with action `tia.rfq.dispatch`, submits it, then transitions RFQ to `ready_for_approval`; RFQ save + EC-08 append in transaction block. Approval request/ApprovalRecord remain EC-03. Not dispatch. |
| `tia.offer.receive` | `receive_offer_as`; `Offer` | `supplier_offer` / offer ID / completed | Offer intake + append inside Foundation transaction block; caller's `created_by` overwritten by authenticated employee. |
| `tia.offer.read` | `list_offers_as` | `trade_request` / request ID / completed | Offer list is retrieved before audit append; no enclosing transaction around both. |
| `tia.analysis.run` | `analyze_offers_as`; `CommercialAnalysisRecord` | `commercial_analysis` / analysis ID / completed | Requires nonempty scenarios and identical Scope; analysis + append inside Foundation transaction block. |
| `tia.risk.review` | `record_offer_risk_review_as`; `RiskReview` | `offer_risk_review` / review ID / completed | Review record + append inside Foundation transaction block. |
| `tia.report.generate` | `generate_report_as`; `TIAReport` | `tia_report` / report ID / completed | Report generation + append inside Foundation transaction block. |

### 2.3 Application-level findings

1. **Success-only producer:** the common helper writes `outcome=completed`. Foundation authorization denials that happen before the application method remain EC-02 and must not be fabricated as EC-08 events. Service validation errors and repository failures generally do not emit a dedicated EC-08 terminal event.
2. **Read-after-access gap:** request, counterparty, RFQ and offer reads retrieve data before appending audit. If append fails or acknowledgement is lost, the caller may have accessed data while the recorded history is absent/ambiguous. This must be surfaced as incomplete/UNKNOWN, not retroactively described as “not read”.
3. **Transaction composition gap:** `TIAApplication` accepts arbitrary repositories and does not verify a shared connection. Existing phase-5/request-to-report tests instantiate Foundation with `InMemoryRegistryRepository` and TIA stores on a separate SQLite connection. The Foundation transaction in those tests cannot make the TIA write + Foundation event one atomic database transaction. Per-method transaction syntax is not atomicity proof.
4. **Adapter ambiguity:** discovery and website inspection invoke adapters within a local transaction scope. A provider/network effect may happen before later local persistence/audit failure; the local rollback cannot undo an external request or prove whether it happened.
5. **Correlation/idempotency:** application audit events have random event IDs but no correlation ID or stable source operation identity in the common helper. Do not infer replay-safe identity from event UUID.
6. **Event semantics:** `tia.evidence.add.website_inspection` may produce multiple evidence events per one website inspection; preserve this one-to-many relation. `tia.website.inspect` is an application operation record, not independent proof of page truth or successful third-party delivery.

## 3. RFQ lifecycle and authority separation

Observed source sequence:
1. `tia.rfq.create`: draft created and audited.
2. `submit_rfq_for_approval_as`: validates Business scope and creates/reuses Foundation ApprovalRequest `APR-RFQ-{rfq_id}` with action `tia.rfq.dispatch`.
3. Foundation request is submitted through the EC-03 approval workflow.
4. RFQ transitions to `ready_for_approval`; EC-08 event `tia.rfq.submit_for_approval` is appended.
5. Final Owner approval is a distinct EC-03 ApprovalRecord/decision event. It is not an external send receipt.
6. No outbound email/API/portal dispatch adapter or delivery receipt is established by this inspected TIA application source.

Therefore never label a RFQ “sent/dispatched” based on `ready_for_approval`, the approval action name, or approval completion. A future dispatch capability requires a distinct approved producer and proof of recipient, immutable outbound message identity, provider acceptance/receipt, terminal delivery outcome and ambiguous-ack reconciliation. No such action is added here.

## 4. TIA ToolBroker — separate `tia.tool.invoke` producer

**Sources:** `src/tia/agents/tool_broker.py`, `src/tia/agents/audit_sink.py`, `src/tia/agents/invocation_ledger.py`, `src/tia/agents/runtime.py`.

### 4.1 Concrete adapter and event mapping

Unlike EC-07 TaskOutputAuditSink, TIA has a concrete `FoundationRegistryToolAuditSink` adapter. It appends Foundation AuditEvent:
- action `tia.tool.invoke`;
- resource type `tia_tool_invocation`, resource ID = task ID;
- actor ID supplied by ToolBroker (`context.worker_id or context.role.role_id`);
- scope key selected as Business if present, otherwise Company, otherwise Group;
- outcome supplied by ToolBroker;
- reason contains task ID, tool ID, idempotency key, payload digest, optional approval ref and attempt ID;
- correlation ID preserved.
- Raw tool payload and secret material are excluded; the adapter stores a one-way payload digest and bounded metadata.

The adapter's constructor accepts any Foundation repository with `append_audit`. It does not choose a production persistence provider or prove durability. Its module docstring explicitly treats in-memory and SQLite repositories as reference adapters, not production audit anchors. A focused test proves SQLite event persistence across close/reopen; that proves the SQLite reference adapter's local persistence only.

### 4.2 ToolBroker outcome schedule

| Outcome | Source branch / meaning |
|---|---|
| `not_executed_destination_fence_unavailable` | Policy-bound effectful tool lacks destination atomic idempotency/fencing contract; adapter not entered. |
| `not_executed_fence_unavailable` | Policy-bound invocation ledger lacks atomic lease claim; adapter not entered. |
| `not_executed_stale_lease` | Task lease/attempt fence rejected before adapter entry, including post-secret lease recheck. |
| `idempotent_replay` | Cached completed read-only result returned; audit emitted before returning. |
| `started` | Invocation claim created and start event appended before adapter entry. |
| `not_executed_before_provider` | Adapter reports provider invocation did not begin; ledger marked not-executed. |
| `outcome_unknown` | Adapter was entered and then failed/returned ambiguous result; ledger marked non-replayable UNKNOWN and optional trusted reconciliation hook attempted. |
| `completed` | Adapter result validated and invocation ledger completion committed; final audit appended afterward. |

ToolBroker checks task capability, immutable effect class, live Foundation authorization, exact Scope, approval for external side effects, idempotency key, payload digest and lease/fencing rules before adapter entry. Tool payload cannot set actor/scope/approval identity; those are sourced from trusted execution context/ToolSpec/approval verifier.

### 4.3 Actor identity discrepancy

The ToolBroker's audit event uses `context.worker_id or context.role.role_id`, while adapter invocation receives `context.role.role_id`. The Foundation sink preserves the supplied string without resolving it to a principal or employee. This differs from TIAApplication's authenticated employee ID and can also be a worker instance ID rather than role ID. D02 must establish an authoritative, versioned worker/role/principal/employee binding and retain original actor form. Do not assume these IDs are interchangeable or expose worker identifiers as human identity.

### 4.4 ToolBroker failure/recovery blockers

1. **Started audit ambiguous acknowledgement:** if `record_attempt(outcome="started")` raises, ToolBroker calls `release_unstarted`, deleting the local started claim. If the Foundation append actually committed but its acknowledgement was lost, the next same-key call may claim a new attempt and invoke the adapter again. No same-identity Foundation readback or outbox receipt is performed in this branch. This is a potential duplicate-effect window and requires explicit failure injection/reconciliation before acceptance.
2. **Cross-store atomicity:** the tool invocation ledger and Foundation sink are separate injected dependencies. Runtime factory validates required presence, but does not universally enforce that Foundation repository, task store, invocation ledger and sink share one connection. Strict workforce mode checks Foundation/task/profile/ledger connection identity, but is optional; the audit sink itself is not explicitly connection-checked.
3. **Terminal audit ambiguity:** after adapter result, ledger completion is committed before `completed` event append. If final append fails, the caller receives reconciliation-required error while result is already committed. The event append is not backed by a durable source outbox in the inspected ToolBroker path.
4. **UNKNOWN branch:** after adapter entry, ledger is marked `outcome_unknown` before optional reconciliation hook and audit append. If hook or audit fails, operator review is required; no blind replay is permitted. The local invocation ledger and Foundation event may disagree until reconciled.
5. **Idempotent replay audit failure:** cached read result exists but audit append can fail; caller receives error despite existing result. Preserve this as result-exists/audit-unknown, not “no execution”.
6. **Pre-invocation denial audit failure:** some known non-execution branches replace the intended fence error with ToolBrokerError when their audit append fails. Verify the protected adapter remains unentered and preserve a distinct operational/audit failure state.
7. **No universal provider guarantee:** destination-side atomic idempotency/fencing is a declared adapter contract checked for policy-bound effectful tools, but actual provider adapter compliance and production destinations are not selected or proven by this mapping.

## 5. Tests inspected (not executed)

- `tests/test_tia_application.py`: trusted context, actor derived from employee identity, forged context rejected before write, cross-Business read denied. Test fixture uses Foundation in-memory repository plus separate TIA SQLite connection; no read-append failure injection or shared-connection atomicity proof.
- `tests/test_tia_phase5_application.py`: RFQ approval request created with `tia.rfq.dispatch`, RFQ state becomes READY_FOR_APPROVAL, repeated submission returns existing record, Owner authority absence fails closed, offer receive uses authenticated employee actor.
- `tests/test_tia_phase5_end_to_end.py`: RFQ/offer/analysis/risk happy path and approval request linkage; Foundation in-memory repo separate from TIA SQLite database.
- `tests/test_tia_request_to_report_acceptance.py`: request-to-report flow with fake discovery/website adapters, evidence/verification/RFQ/offer/analysis/risk/report. Does not prove external dispatch or provider truth; Foundation and TIA DBs are separate.
- `tests/test_tia_foundation_audit_sink.py`: payload-free sink metadata, optional attempt ID, Scope validation and SQLite Foundation event persistence across reopen. No production provider/durability claim.
- `tests/test_tia_runtime_composition.py`: runtime wires the Foundation capability authorizer and injected audit sink; verifies some shared-connection strict workforce composition and opt-in adapter injection. Does not prove selected production audit store or sink connection identity in all modes.
- `tests/test_tia_tool_broker.py` and related broker tests: inspect separately for every failure branch, especially start-append lost acknowledgement, terminal append failure, adapter-entered UNKNOWN and replay. Existing test presence is not a substitute for executing or proving production recovery.

No tests were run in this review.

## 6. D01 / D04 / Architecture-Security closure requirements

1. **D01:** define read-access append-failure reporting, ambiguous adapter effect handling, started/terminal audit acknowledgement states, quarantine, same-identity reconciliation and no-blind-retry.
2. **D04:** preserve full commercial source records in their authoritative repositories; keep raw request/RFQ/offer/website/tool payloads, evidence bytes, secret material and unnecessary personal data out of audit metadata. Preserve bounded digest and source references where policy permits. No event digest is a full-record integrity proof.
3. **Architecture/Security:** decide the transaction/outbox/receipt topology for TIA application and ToolBroker; prove connection identity, append-or-confirm, actor mapping, scope exactness, event identity and production persistence; challenge tool destination idempotency/fencing and failure-domain independence.
4. **EC-03:** retain approval request/ApprovalRecord separately from RFQ state and any future dispatch evidence.
5. **EC-10 / EC-12:** no Group Tool witness or SecretAccessAuditEvent is inferred from EC-08 Foundation AuditEvent.

## 7. Commercial throughput and collaboration

This mapping does not add per-record approvals or witness lookups to routine authorized internal research, buyer/supplier discovery, company verification, reading, comparison, analysis or coordination. Existing Business-scoped permissions govern the specific TIA operations. Group-wide commercial knowledge sharing remains available under the approved group collaboration decisions. Reserve approvals for genuinely consequential external actions and commitments; do not turn audit classification into a second access-control layer.

## 8. Non-authorization and status

No external buyer/supplier outreach, RFQ dispatch/delivery, offer acceptance, contract commitment, paid provider/model selection, spending, new event class, event envelope, schema/API, audit provider, outbox, witness bridge, identity resolver, permission grant, key/credential custody, retention/legal hold/deletion, export, replay/restore, deployment or production action is approved.

EC-08 D02 mapping remains **REVIEW REQUIRED / TECHNICALLY BLOCKED** by application store-connection/transaction proof, read append-failure semantics, external adapter ambiguity, ToolBroker start/terminal append acknowledgement recovery, actor identity binding and production persistence selection. D01/D04/Architecture-Security and AD-040 remain open. W1/#521 OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; three production gates NOT PROVEN; TIA production integration remains after accepted W7.
