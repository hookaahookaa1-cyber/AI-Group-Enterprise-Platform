# D05-W1-EC08-001 — TIA Commercial Process & Tool Activity

**Decision date:** 2026-12-04  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — bounded policy-class boundary only

## 1. Decision

Approve W1-EC-08 **TIA Commercial Process & Tool Activity** as a standalone policy event class for the following exact source-backed Foundation AuditEvent action values only.

### Trade request and counterparty
- `tia.request.create`
- `tia.request.read`
- `tia.counterparty.create`
- `tia.counterparty.read`

### Evidence, discovery, website inspection and verification
- `tia.evidence.add`
- `tia.evidence.add.website_inspection`
- `tia.discovery.run`
- `tia.website.inspect`
- `tia.verification.record`

### RFQ and supplier offer lifecycle
- `tia.rfq.create`
- `tia.rfq.read`
- `tia.rfq.submit_for_approval`
- `tia.offer.receive`
- `tia.offer.read`

### Analysis, risk and reporting
- `tia.analysis.run`
- `tia.risk.review`
- `tia.report.generate`

### TIA ToolBroker invocation
- `tia.tool.invoke`

This is a bounded action list, not approval of every TIA API, provider call, commercial communication, future workflow or read/write operation.

## 2. Explicit exclusions and cross-class boundaries

- `tia.rfq.dispatch` is the action identifier on a Foundation approval request used by RFQ submission-for-approval. It is EC-03 approval/authority evidence, not evidence that an RFQ was externally dispatched. The inspected TIA application does not establish an actual outbound RFQ dispatch event. Do not record or claim dispatch based on the approval request.
- `tia.rfq.submit_for_approval` is the TIA commercial-process transition and remains EC-08; its linked Foundation approval request and ApprovalRecord remain EC-03. Preserve the distinct records and correlate them.
- TIA ToolBroker `tia.tool.invoke` is a Foundation AuditEvent emitted through `FoundationRegistryToolAuditSink`. It is not the Group Tool `PreparedGroupToolAuditEvent` stream or its witness receipt; EC-10 remains separate.
- Provider reconciliation, provider usage accounting and model usage accounting remain EC-09.
- Task-package binding and task-output workflow remain EC-07.
- Evidence registry, records and audit-history access remain EC-05. EC-08 TIA evidence-add events are separate commercial-process references and do not replace EC-05 evidence registry events.
- SecretAccessAuditEvent and credential lifecycle remain EC-12.
- No general outbound communication, RFQ delivery, email, buyer/supplier contact, external commitment or contract event is included absent an observed producer and separate D05 disposition.
- No blanket `tia.*` event family is approved beyond the exact values enumerated above.

## 3. Source and event distinctions

1. `TIAApplication._audit` appends Foundation AuditEvent records with the action, resource type/ID, `actor_id` derived as the authenticated employee ID and `scope_key=business:{business_id}`. The application action records use outcome `completed`; they do not themselves enumerate every denied/failed/not-found outcome.
2. Authorization failures before a TIA application operation are handled at the Foundation access boundary. Keep those Foundation EC-02 authorization outcomes as their own events; do not fabricate a TIA commercial event for an operation that did not reach the TIA producer.
3. The TIA ToolBroker uses a separate Foundation adapter `FoundationRegistryToolAuditSink`. Its observed outcomes include `started`, `completed`, `idempotent_replay`, `not_executed_stale_lease`, `not_executed_before_provider` and `outcome_unknown`. Preserve these tool-invocation outcomes and their idempotency/correlation metadata.
4. In the inspected ToolBroker path, the audit `actor_id` is populated from `context.role.role_id`; the application helper instead records the authenticated employee ID. D02 must prove a trusted binding between role, principal and employee identities and preserve the original actor representation. Do not infer that a role ID is a human principal.
5. The tool audit sink records a digest and bounded metadata (task, tool, idempotency key, approval reference and optional attempt ID), not the raw tool payload. Preserve minimization and verify no secret or raw payload is introduced by future adapters.
6. TIA read methods append audit after retrieving the record and do not all wrap the read plus append in a single explicit Foundation transaction. A failed append may therefore occur after the data was accessed. Preserve the actual access/append outcome and do not claim complete read history where append acknowledgement is absent.
7. Several TIA application paths wrap local repository work and Foundation audit append in a Foundation transaction. Discovery and website inspection also invoke adapters; an external/provider-side effect is not made atomic merely because a local database transaction is open.
8. RFQ submission creates or reuses a Foundation approval request with action `tia.rfq.dispatch`, transitions the RFQ draft to `ready_for_approval`, and emits `tia.rfq.submit_for_approval`. This is not proof of external dispatch or delivery.

## 4. Control objective

Preserve attributable commercial-process history across trade request/counterparty intake, evidence attachment, discovery, website inspection, verification, RFQ drafting/submission for approval, offer intake, commercial analysis, risk review, report generation and TIA tool invocation. Retain stable resource IDs, exact Business scope, authenticated actor/principal linkage, outcome, correlation, idempotency and bounded digest/evidence references where supported. Do not duplicate evidence bytes, full RFQ/offer payloads, raw tool payloads, secret material or unnecessary personal/commercial content in audit metadata.

## 5. Source-grounded conditions and blockers

1. **D02 producer/outcome mapping:** enumerate every reachable TIA application and ToolBroker call site for the exact actions above. Map success, authorization denial, not-found, adapter/provider failure, append rejection, lost acknowledgement and UNKNOWN without fabricating TIA events for pre-service denials.
2. **Actor binding:** reconcile application employee actor IDs and ToolBroker role actor IDs to trusted principal, employee, role, task and scope. Prove the mapping is authenticated and cannot be supplied or spoofed through tool payload.
3. **RFQ approval versus dispatch:** retain the Foundation approval request/ApprovalRecord in EC-03 and the TIA `submit_for_approval` transition in EC-08. No `dispatch` or external delivery claim until a real outbound producer, recipient, provider receipt and terminal outcome are evidenced.
4. **Local transaction versus external effects:** verify the connection and transaction boundaries for each TIA repository and Foundation append. For discovery/website/provider adapters, determine whether external effects can occur before local audit append/acknowledgement; represent ambiguous outcomes as UNKNOWN and prohibit blind retry where duplicate external work is possible.
5. **Read-access append failures:** explicitly test read completed/data accessed then audit append rejected/lost-ack. Define whether the result is withheld, whether a separate operational alert is recorded, and how incomplete read history is reported.
6. **Tool invocation lifecycle:** test started-event append failure before adapter entry, stale lease denial, idempotent replay, provider-not-started, adapter entered/outcome unknown, terminal append rejection after provider result and lost acknowledgement. Preserve the invocation ledger state and prohibit unsafe replay.
7. **Minimization and scope:** validate exact Business scope, resource references, evidence counts/digests, idempotency and approval references. No raw RFQ/offer/tool/evidence payloads, secrets or unnecessary personal data in audit events.
8. **Cross-department review:** D02 technical mapping/adapter/fault tests; D01 operational handling for ambiguous external effects and audit failures; D04 records/provenance advice; Architecture/Security actor and tool trust-boundary review; AD-040 independent assurance by independently appointed reviewer.

## 6. Evidence inspected and limitations

Bounded current-main review on 2026-12-04:
- `src/tia/application.py`: TIA application authorization, `_audit`, request/counterparty/evidence/discovery/website/verification/RFQ/offer/analysis/risk/report actions.
- `src/tia/agents/audit_sink.py`: `FoundationRegistryToolAuditSink`, Foundation AuditEvent mapping, payload digest and metadata minimization.
- `src/tia/agents/tool_broker.py`: tool attempt lifecycle and observed audit outcomes.
- `tests/test_tia_phase5_application.py`, `tests/test_tia_phase5_end_to_end.py`, `tests/test_tia_request_to_report_acceptance.py`, `tests/test_tia_foundation_audit_sink.py`: request-to-report path, RFQ approval request linkage, tool audit metadata and SQLite persistence tests.
- Repository code search for `tia.rfq.dispatch` found the TIA application using it as the Foundation approval-request action; no production TIA outbound-dispatch audit producer was identified in the bounded search.

This is a bounded source review, not a complete repository census, technical acceptance or independent assurance. SQLite persistence tests do not establish independent audit-anchor durability. End-to-end happy-path tests do not prove append-failure handling across every TIA operation.

## 7. Not approved

No individual buyer/supplier outreach, external RFQ dispatch or delivery, offer acceptance, contract commitment, task dispatch, provider selection, usage settlement, permission grant, schema/API/event envelope, witness bridge, retention, legal hold/deletion, credentials/key custody, replay/restore, deployment, production activation or phase acceptance is approved. EC-09 through EC-11, W1/#521 and Phase 6 remain open. D01/D02/D04/Architecture-Security reviews and AD-040 independent assurance remain required.


## 8. Later D05 disposition status reconciliation — 2026-12-05

Any statement in this decision's original dated text that later event classes were still pending D05 disposition describes the status at the time this record was written. It is superseded by the later per-class D05 decision records and the reconciled summary in W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md. This note does not change this decision's own scope, conditions or non-authorization boundaries, and does not approve technical implementation or production operation.


## 9. Delegated exact-action amendment — TIA Intake payload mapping (2026-12-26)

Under D05 delegated decision-surrogate authority (DEC-AUTH-001/002, DEC-AUTH-004 and TIA-DEC-2026-12-20-02), approve one additional exact EC-08 business action only: **tia.intake.payload_mapping.create**, resource type **tia_intake_payload_mapping_set**, produced by the canonical TIAApplication after the terminal source-write outcome. The event records creation of one immutable, exact-Business-scoped Intake payload-mapping-set revision. It must not include raw payload values, source bytes, prompts, secrets or unrestricted free text. Authorization denials remain Foundation EC-02 outcomes; permission-definition lifecycle remains EC-04; the distinct permission capability is tia.intake.payload_mapping.write. This amendment does not approve any wildcard action, catalogue registration, activation, role mapping, grant, model processing, evidence transfer, provider invocation, task execution, external communication, production write or deployment. The detailed D02/D01/D04 and implementation conditions are in docs/implementation/TIA_INTAKE_MAPPING_DELEGATED_AUTHORITY_DECISIONS_2026-12-26.md.


## 10. Delegated exact-action amendment — TIA D03 project link (2026-12-29)

Under D05 delegated decision-surrogate authority, classify only the exact action `tia.research.project.link` on resource type `tia_d03_research_project_link` as EC-08 FOUNDATION_ONLY. The operation is an Owner-only internal TIA write binding the exact current TradeRequest version to one existing ACTIVE D03 project version in the same authoritative Business scope. It requires the existing D03 `research.read` authorization, rechecks request version before write, uses the same Foundation/TIA database transaction for immutable link plus Foundation audit, returns an exact existing binding idempotently, and rejects all conflicting/rebinding attempts. No D03 project/evidence mutation, target retrieval, supplier communication or external side effect is included. No new permission definition/grant or wildcard action is created. See `W1_D05_FND062_TIA_D03_PROJECT_LINK_ACTION_DISPOSITION_2026-12-29.md` for the exact row and conditions. D02/D01/D04 and W1/DB2-L/production gates remain open; this is not production acceptance.


## 11. Delegated exact-action amendment — TIA Search Disclosure and Offer Evidence Mapping (2027-01-02)

Under Owner-delegated D05 decision-surrogate authority, classify only the following five exact actions as EC-08 FOUNDATION_ONLY: `tia.research.search_disclosure.prepare` on `search_disclosure_approval`; `tia.offer.evidence.map` on `offer_fact_evidence_link`; `tia.offer.evidence_mappings.read` on `supplier_offer`; `tia.offer.evidence.coverage.read` on `supplier_offer`; and `tia.analysis.input.evidence.map` on `analysis_input_evidence_link`. Their canonical producers, existing authorization permissions and exact operation boundaries are specified in `W1_D05_FND062_TIA_SEARCH_DISCLOSURE_AND_OFFER_EVIDENCE_ACTION_DISPOSITION_2027-01-02.md`. No permission ID, role mapping, grant or wildcard is created. Search disclosure preparation is not provider invocation or external disclosure; the linked Foundation ApprovalRequest remains EC-03. Offer evidence mapping/read/coverage events are TIA commercial lineage, not EC-05 Evidence Registry actions. D02 append/transaction/UNKNOWN, D01 replay and D04 minimization conditions remain open. No provider activation, external communication, RFQ dispatch, offer acceptance, contract, spend or production deployment is approved.
