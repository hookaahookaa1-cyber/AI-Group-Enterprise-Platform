# W1 D02 EC-08 TIA Commercial Process & Tool Activity — Exact Source / Outcome / Actor / Scope Mapping
**Date:** 2026-12-07  
**Status:** D02 source mapping / current-main reconciliation only; not an accepted technical contract  
**Policy source:** D05-W1-EC08-001  
**Technical sources inspected:** `src/tia/application.py`, `src/tia/agents/audit_sink.py`, `src/tia/agents/tool_broker.py`, Foundation `AuditEvent` and repository adapters  
**Tests inspected (not executed):** `tests/test_tia_foundation_audit_sink.py`, `tests/test_tia_phase5_application.py`, `tests/test_tia_phase5_end_to_end.py`, `tests/test_tia_request_to_report_acceptance.py`

## 1. Exact D05 policy boundary

D05-W1-EC08-001 approves only these exact source-backed action values:

- Request/counterparty: `tia.request.create`, `tia.request.read`, `tia.counterparty.create`, `tia.counterparty.read`.
- Evidence/discovery/website/verification: `tia.evidence.add`, `tia.evidence.add.website_inspection`, `tia.discovery.run`, `tia.website.inspect`, `tia.verification.record`.
- RFQ/offer: `tia.rfq.create`, `tia.rfq.read`, `tia.rfq.submit_for_approval`, `tia.offer.receive`, `tia.offer.read`.
- Analysis/risk/report: `tia.analysis.run`, `tia.risk.review`, `tia.report.generate`.
- ToolBroker: `tia.tool.invoke`.

No blanket `tia.*` family is approved. `tia.rfq.dispatch` is the Foundation approval-request action and belongs to EC-03, not EC-08 external dispatch. No actual outbound RFQ producer/receipt was identified in the bounded source search.

## 2. TIAApplication source/action matrix

All fixed application actions are emitted by the shared `TIAApplication._audit` helper into Foundation `AuditEvent`. The helper:
- creates `event_id=f"tia-audit:{uuid4().hex}"` at audit time;
- uses the authenticated `context.principal.employee_id` returned by `_authorize` as `actor_id`;
- stores `action`, `resource_type`, `resource_id`, `scope_key="business:{business_id}"`, and `outcome="completed"`;
- does not explicitly pass `occurred_at` or `correlation_id`; Foundation model defaults populate occurrence time and ambient `current_correlation_id`;
- has no explicit stable `operation_id`, attempt identity or caller-supplied idempotency linkage in the event.

| D05 action | Application method / producer | Resource attribution | Ordering / transaction | Outcome coverage |
|---|---|---|---|---|
| `tia.request.create` | `create_trade_request_as` | `trade_request / request_id` | TIA repository create then Foundation audit inside `foundation.repository.transaction()` | completed only |
| `tia.request.read` | `get_trade_request_as` | `trade_request / request_id` | Business-scoped read completes before audit; no explicit shared transaction | completed only; missing record raises before TIA event |
| `tia.counterparty.create` | `create_counterparty_as` | `counterparty / counterparty_id` | Repository create then audit inside Foundation transaction context | completed only |
| `tia.counterparty.read` | `get_counterparty_as` | `counterparty / counterparty_id` | Read before audit; no explicit shared transaction | completed only; missing record raises before TIA event |
| `tia.evidence.add` | `add_evidence_as` | `evidence / evidence_id` | Validates subject through counterparty/request repository, then evidence add + audit in Foundation transaction context | completed only; invalid subject/missing parent raises before TIA event |
| `tia.discovery.run` | `run_discovery_as` | `trade_request / request_id` | Request read; discovery adapter/ingestion runs inside Foundation transaction context; audit after adapter returns | completed only; adapter effects may occur before audit; error/timeout paths have no terminal TIA application event |
| `tia.evidence.add.website_inspection` | `inspect_counterparty_website_as` | one `evidence / evidence_id` event per returned evidence record | Website inspection adapter returns records; per-record audit occurs after inspection inside Foundation transaction context | completed only per returned record |
| `tia.website.inspect` | `inspect_counterparty_website_as` | `counterparty / counterparty_id` | After inspection and per-record evidence audit | completed only; an inspection returning zero records still reaches this action if method completes |
| `tia.verification.record` | `record_verification_as` | `verification_check / check_id` | Verification record then audit in Foundation transaction context | completed only |
| `tia.rfq.create` | `create_rfq_as` | `rfq_draft / rfq_id` | Validates request/counterparty; RFQ create then audit in Foundation transaction context | completed only |
| `tia.rfq.read` | `get_rfq_as` | `rfq_draft / rfq_id` | Read before audit; no explicit shared transaction | completed only; missing record raises before TIA event |
| `tia.rfq.submit_for_approval` | `submit_rfq_for_approval_as` | `rfq_draft / rfq_id` | Creates/submits or reuses Foundation approval request `action=tia.rfq.dispatch` first; then RFQ transition save + EC-08 audit in Foundation transaction context | completed only when transition/audit path runs; already-ready idempotent return emits no new EC-08 event |
| `tia.offer.receive` | `receive_offer_as` | `supplier_offer / offer_id` | Offer intake then audit in Foundation transaction context | completed only |
| `tia.offer.read` | `list_offers_as` | `trade_request / request_id` (not individual offer IDs) | Offer list is returned before audit; no explicit shared transaction | completed only; audit is a list-read record |
| `tia.analysis.run` | `analyze_offers_as` | `commercial_analysis / analysis_id` | Analysis record then audit in Foundation transaction context | completed only |
| `tia.risk.review` | `record_offer_risk_review_as` | `offer_risk_review / review_id` | Risk review record then audit in Foundation transaction context | completed only |
| `tia.report.generate` | `generate_report_as` | `tia_report / report_id` | Report generation then audit in Foundation transaction context | completed only |

**Transaction caveat:** the code opens `foundation.repository.transaction()`, but the TIA repositories are separately injected. The inspected end-to-end test composition uses an in-memory Foundation repository (whose transaction context is immediate/no-op) alongside TIA SQLite repositories on a different connection. Therefore these tests do not prove that TIA record mutation and Foundation AuditEvent append share one atomic database transaction. Production composition and common-connection behavior remain unproven. Do not claim rollback/atomicity from the context-manager syntax alone.

## 3. TIA ToolBroker / FoundationRegistryToolAuditSink matrix

### 3.1 Sink record shape

`FoundationRegistryToolAuditSink.record_attempt` appends Foundation `AuditEvent`:
- new random `event_id=f"tia-audit:{uuid4()}"`;
- action `tia.tool.invoke`;
- resource type `tia_tool_invocation`, resource ID `task_id`;
- actor supplied by ToolBroker as `context.worker_id or context.role.role_id`;
- correlation from `context.task.correlation_id`;
- scope is reduced to one `scope_key`: Business if present, else Company, else Group. This discards other structured ancestry IDs in the serialized event; the `Scope` argument is validated as a typed Scope, but only one level is persisted.
- `reason` contains task ID, tool ID, idempotency key, payload digest, approval ref and optional attempt ID; raw payload and secret material are excluded.
- event outcome is passed through as a source-specific string.

The current `AgentExecutionContext` carries optional `worker_id`, `attempt_id` and `worker_identity_verified`. For policy-bound tasks the execution path requires an eligible worker/attempt and worker-specific Foundation authorization; for unbound tasks the worker fields are absent. The sink's actor field therefore may be worker ID or role ID, not necessarily employee ID. Adapter invocation currently receives the role ID as its actor argument. Preserve these distinct actor semantics; do not normalize worker, role and employee into one ID.

### 3.2 Observed ToolBroker outcome and source-order matrix

| Outcome / branch | Current behavior and audit boundary |
|---|---|
| Local pre-entry rejection | Stale task lease, unknown tool, missing task capability, disallowed effect class, invalid idempotency key/payload, missing/invalid external approval, unexpected approval ref or missing adapter reject before Foundation call-time authorization/ledger claim/ `tia.tool.invoke` append. No ToolBroker event is emitted for these branches in inspected code. |
| Foundation call-time denial | Foundation authorizer is called before ledger claim and before `started`; exception becomes ToolAccessDenied. This is Foundation EC-02 source territory; no `tia.tool.invoke` event is appended by this branch. |
| `not_executed_destination_fence_unavailable` | Policy-bound effectful adapter lacks destination-side atomic idempotency/fencing; ToolBroker attempts an audit event before rejecting. |
| `not_executed_fence_unavailable` | Policy-bound invocation ledger lacks fenced claim; ToolBroker attempts an audit event before rejecting. |
| `not_executed_stale_lease` | Fenced ledger claim rejects stale lease; ToolBroker attempts an audit event before raising. |
| `idempotent_replay` | Cached read result exists; replay audit is appended before returning cached result. |
| `started` | Ledger claim succeeds; start audit is appended before Secret gateway retrieval or adapter entry. If append raises, ledger releases unstarted claim. A lost acknowledgement after append may still be ambiguous because the sink has no same-event identity lookup. |
| `not_executed_before_provider` | Adapter raises explicit ProviderInvocationNotStarted; ledger marks not-executed then terminal audit is attempted. |
| `outcome_unknown` | After adapter entry, an exception/ambiguous result marks ledger non-replayable UNKNOWN; optional trusted reconciliation-case hook may run; terminal audit is attempted. |
| `completed` | Adapter result validated and invocation ledger marked completed before terminal audit append. If terminal append fails/lost-ack, caller receives ToolBrokerError although ledger remains completed; current tests elsewhere characterize cached read replay, but no general same-identity audit receipt resolution exists. |

The ToolBroker may also attempt audit records for destination/ledger fence failures before invocation. It does not emit a universal event for all local pre-start rejections. No new generic event or queue is proposed by this mapping.

## 4. Source/action exclusions and cross-class relationships

- Foundation authorization denial is EC-02, not a fabricated EC-08 TIA operation event.
- `tia.rfq.submit_for_approval` is EC-08. The linked Foundation `ApprovalRequest` with action `tia.rfq.dispatch` and its ApprovalRecord remain EC-03. Neither means an RFQ was sent.
- `tia.evidence.add` and website-inspection evidence actions are EC-08 commercial-process references; Foundation EvidenceRecord/content registration, integrity and history access remain EC-05.
- Provider reconciliation/provider usage/model usage remain EC-09.
- Task binding/output remain EC-07.
- Group Tool PreparedGroupToolAuditEvent and witness remain EC-10.
- SecretAccessAuditEvent remains EC-12.
- No actual external RFQ dispatch, email/buyer/supplier contact, outbound delivery receipt or offer acceptance producer was identified in the bounded source search.

## 5. Actor, scope, transaction and metadata gaps

1. **Application actor:** authenticated employee ID is recorded, but event lacks explicit principal ID, role/assignment ID, task ID and source-provided operation ID. The Foundation context is trusted; the event itself does not preserve the complete identity binding.
2. **ToolBroker actor:** `worker_id or role_id` is recorded; the adapter receives role ID. D02 needs trusted worker/role/employee/principal binding and explicit actor-kind provenance.
3. **Scope:** application events persist `business:{business_id}`; tool sink reduces structured Scope to Business/Company/Group single key. Exact parent ancestry and resolver version are not carried. Do not infer it from the opaque string.
4. **Event identity:** UUID event IDs are generated at audit append time, not a stable logical operation identity. The application does not explicitly pass correlation ID; Foundation default uses ambient correlation context. ToolBroker passes task correlation, idempotency and optional attempt references in bounded metadata.
5. **Outcome vocabulary:** application events only record `completed`; failed/not-found/denied/unknown branches are not enumerated as TIA application outcomes. ToolBroker has richer but separate outcome labels.
6. **Transaction atomicity:** Foundation transaction context does not prove that separately injected TIA repository connections share the same transaction. ToolBroker invocation ledger and Foundation audit sink are also distinct stores/ports.
7. **External side effects:** discovery and website inspection invoke adapters before their terminal TIA audit event. Local transaction does not make remote/provider effects atomic. After possible adapter effect, error/timeout plus missing terminal audit is UNKNOWN; no blind retry without adapter idempotency/status proof.
8. **Read history:** request/counterparty/RFQ/offer reads occur before audit append. A list of offers is represented by one trade-request resource event. If append fails after data access, the caller may receive an exception despite access already occurring; do not claim complete read history.
9. **RFQ idempotent return:** already-ready RFQ with approval reference returns without a new `tia.rfq.submit_for_approval` event. Preserve the distinction between original transition and subsequent idempotent read/return.
10. **Sink acknowledgement:** `record_attempt` returns `None` after append, has no typed receipt or same-identity query; each retry can create a new UUID event. Append rejection/lost-ack ambiguity is unresolved.
11. **Minimization:** current ToolBroker sink excludes raw payload/secret bytes but stores payload digest, tool/task/idempotency/approval/attempt metadata in `reason`. Digest preimage and allowed metadata must remain D05/D04 controlled; do not add raw error text or provider response bodies.

## 6. Test evidence inspected (not run)

| Test | What it supports | What it does not prove |
|---|---|---|
| `test_appends_payload_free_event_to_foundation_repository` | Tool sink emits Foundation `tia.tool.invoke`, actor, Business scope, outcome and payload-free reason | Production durability, actor binding or lost-ack resolution |
| `test_records_policy_bound_attempt_identity_without_payload` | Optional attempt ID and digest are retained without raw payload | Stable event/operation identity or deduplication |
| `test_sqlite_foundation_repository_persists_audit_event_across_reopen` | Reference SQLite Foundation event survives repository close/reopen | Independent failure domain, backup/restore or production adapter |
| `test_requires_a_foundation_scope_and_metadata` | Typed Scope and required metadata validation | Full scope ancestry persistence or exact Business authorization |
| `test_rfq_submission_creates_and_links_foundation_approval_request` | EC-08 submission transition links EC-03 approval request | External RFQ dispatch or cross-store atomicity |
| `test_rfq_submission_fails_closed_without_owner_authority_rule` | Missing Owner authority rule prevents RFQ approval submission; RFQ remains draft in test | Full audit of every pre-service rejection |
| `test_offer_received_via_trusted_app_uses_authenticated_actor` | Offer actor is sourced from authenticated application context | Cross-domain actor identity completeness |
| `test_rfqdraft_approval_offer_analysis_and_risk_review_flow` | Happy-path RFQ/offer/analysis/risk records and expected action set | Failure/lost-ack handling or every exact action branch |
| `test_request_discovery_verification_rfq_offer_analysis_risk_and_report` | End-to-end request-to-report action coverage, scope and provenance fields | Durable audit independence, append failure, external delivery or complete negative-path coverage |

The tests use in-memory Foundation and/or SQLite reference repositories/fake adapters. They were inspected, not executed. No application test success is claimed in this mapping.

## 7. Closure requirements

- Enumerate each exact application and ToolBroker branch, including all pre-service rejections and which authoritative source (if any) records it. Keep uncovered local pre-entry branches UNKNOWN / NOT_PROVABLE; do not fabricate EC-08 records.
- Prove trusted actor-kind mapping for employee, role and policy-bound worker; preserve source identity and assignment/attempt provenance.
- Define exact Business scope source and versioned binding; preserve parent ancestry where required; no generic parser.
- Define stable event and operation/attempt identity before side effects, typed append acknowledgement, same-identity read-back and conflict/quarantine semantics.
- Prove which TIA and Foundation repositories share the same transaction connection in each supported composition; otherwise document split commits and compensate/reconcile safely.
- Fault-inject read-success/append-failure, discovery/website effect followed by audit failure, adapter timeout after effect, started append rejection/lost ack, terminal append rejection/lost ack, and replay/conflict paths.
- Preserve EC-03 approval, EC-05 evidence, EC-07 task/output, EC-09 usage, EC-10 witness and EC-12 secret streams as separate evidence families.
- Keep payload minimization; no raw tool payload, secret material, website/document content, full RFQ/offer bodies or unbounded error strings in audit metadata.
- Reconcile D01 UNKNOWN/incident/notification handling and D04 provenance/history/lifecycle requirements. Architecture/Security internal review remains bounded and conditional.

## 8. DEC-GROUP-003, throughput guardrail and non-authorization

AD-040 external reviewer appointment is not an internal W1 delivery prerequisite under Owner-approved DEC-GROUP-003. Internal verification and Owner-led acceptance remain required; no independent certification is claimed.

DEC-GROUP-004 / DEC-TIA-DATA-001 permit authorized Group Agents to reuse permitted commercial knowledge without routine per-record approval. EC-08 audit coverage must not obstruct ordinary research, reading, verification, analysis or coordination. Audit-log history/export and secret-material access remain separate controlled capabilities. Nothing in this map authorizes external RFQ dispatch, buyer/supplier outreach, offer issuance/acceptance, contract, spending, provider selection, credentials, schema/API/runtime change, replay, deployment or production activation.

**Disposition:** EC-08 exact source mapping recorded. EC-09 exact source mapping is now recorded separately. D02 cross-class contract remains draft/unaccepted; W1/#521 remains OPEN / BLOCKING W2; no runtime or production change is authorized.
