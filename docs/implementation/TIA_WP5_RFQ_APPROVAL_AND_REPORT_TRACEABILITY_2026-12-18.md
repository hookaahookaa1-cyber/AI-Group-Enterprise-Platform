# TIA WP-5 — RFQ Approval Handoff and Commercial Reporting Traceability
**Date:** 2026-12-18  
**Review basis:** repository `main` at `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`  
**Scope:** bounded source, lifecycle, persistence, Foundation approval, API route, report aggregation, PostgreSQL composition, governance-decision and reference-test inspection. Documentation only.

## 1. Executive result

The RFQ and reporting workflow has three distinct artifacts/stages:

1. **RFQDraft** — an immutable value object persisted as a versioned current record. Its lifecycle supports draft, ready-for-approval, rejected and cancelled.
2. **Foundation ApprovalRequest** — created/submitted when the TIA draft is handed to the Foundation approval workflow. It carries the action identifier `tia.rfq.dispatch`, but it is not proof that a buyer/supplier message was sent or delivered.
3. **TIAReport** — an immutable, stored request-to-report snapshot that aggregates request, discovery, counterparties, RFQ status/approval reference, offers, verification, commercial analysis, risk review and linked evidence, and explicitly lists open items and limitations.

The key boundary is unambiguous in both source and governance records: `tia.rfq.submit_for_approval` is the TIA process audit action; `tia.rfq.dispatch` is the Foundation approval action. Neither means external dispatch. The inspected TIA application/API contains no outbound RFQ delivery adapter, delivery receipt, dispatch-completion state, or supplier communication proof. No such event may be claimed or synthesized.

The report is an aggregation snapshot, not an approval, transaction, deal master, or live view. It preserves record IDs and selected evidence references but has linkage and freshness limits described below.

## 2. Source inventory and blob SHAs

| Area | Source | Blob SHA |
|---|---|---|
| RFQ draft model | `src/tia/outreach/models.py` | `a01271e70270fa6864e77756e5424351cbad7478` |
| RFQ lifecycle | `src/tia/outreach/lifecycle.py` | `d4e8eaf4e0857b32b2ade9e6a862de34c592710f` |
| RFQ repository contract | `src/tia/outreach/repository.py` | `54a4f5b3b43e0526f3bc698bb460b724c2b62ca6` |
| RFQ PostgreSQL adapter and inline migration | `src/tia/outreach/postgres_repository.py` | `f65df4d5454394a00d0fcfe7a5351e70b83631c6` |
| RFQ SQLite reference adapter | `src/tia/outreach/sqlite_repository.py` | `2fdf6477ab611fa5867b637e369014ce948767d0` |
| RFQ HTTP routes | `src/ai_group_api/tia_outreach.py` | `4d0e35f2e7cf557839deb54932efcae0626966d2` |
| TIA application facade | `src/tia/application.py` | `68d85c471f9ae22fd8ad919a4090c5cef13f9da0` |
| Report model | `src/tia/reporting/models.py` | `b25e97b0f1297846c2506d4afc7e63bb16e1b7cf` |
| Report aggregation service | `src/tia/reporting/service.py` | `2a5c467d5866817f70bc0bf1e0e0825b56493467` |
| Report repository contract | `src/tia/reporting/repository.py` | `76410eb8b2c1eab13add12227311cb8fb438e543` |
| Report PostgreSQL adapter and inline migration | `src/tia/reporting/postgres_repository.py` | `c6deed58679493862f4cc86ed479d99eb46e9ae0` |
| Reporting HTTP routes | `src/ai_group_api/tia_reporting.py` | `20a31b100865a2d8026d3ec2b4883f082cb229ec` |
| API factory / route registration | `src/ai_group_api/app.py` | `87a9c4745f31a88dee76e5039c49e6423226cc4c` |
| PostgreSQL TIA composition | `src/tia/postgres_runtime.py` | `378550b6be2b34b7dce108f144608afe503ed540` |
| Phase 5 RFQ/approval application tests | `tests/test_tia_phase5_application.py` | `a8266d0c49eb68da76953486c371794ab2a9521a` |
| Phase 5 RFQ/offer/risk end-to-end tests | `tests/test_tia_phase5_end_to_end.py` | `50cfd831494c4c4270a3c4d0def1ec8aa59a9fa7` |
| Request-to-report acceptance test | `tests/test_tia_request_to_report_acceptance.py` | `736f8cef14a12f67b167b519d8fc41cfb35f25f8` |
| Report service tests | `tests/test_tia_reporting.py` | `2b47f72d405ea9f23c78ea41da846f39a7c6d646` |
| D05 EC-08 commercial-process decision | `docs/implementation/W1_D05_EC08_TIA_COMMERCIAL_PROCESS_TOOL_ACTIVITY_DECISION.md` | `51c931e433091bc56a817553905e4a76d7a02548` |
| D02 RFQ authorization source delta | `docs/implementation/W1_D02_EC08_TIA_APPLICATION_RFQ_AUTHORIZATION_SOURCE_DELTA_2026-12-09.md` | `f88140433aac8972cb272b5d019fb6491c17af1e` |

## 3. RFQDraft field and lifecycle catalogue

### 3.1 Fields

`RFQDraft` has 17 top-level fields:

| Field | Meaning / observed constraints |
|---|---|
| `rfq_id` | Required draft identifier |
| `request_id` | Required TradeRequest reference |
| `counterparty_id` | Required supplier/counterparty reference |
| `scope` | Exact Group and Business scope; Company optional |
| `subject`, `body` | Required text; subject max 500, body max 30,000 characters |
| `requested_quantity_tonnes` | Positive finite Decimal |
| `requested_delivery_terms` | Required free text; not normalized to an approved Incoterm |
| `destination_port` | Required free text |
| `requested_documents` | Tuple of non-empty text |
| `open_questions` | Tuple of non-empty text |
| `created_by`, `created_at` | Required; application facade replaces creator with authenticated employee |
| `reply_by` | Optional unparsed string |
| `updated_at` | Optional unparsed string |
| `version` | Positive integer; starts at 1 |
| `status` | DRAFT, READY_FOR_APPROVAL, REJECTED, CANCELLED |
| `approval_request_id` | Optional Foundation ApprovalRequest reference |

No recipient email/address, channel, delivery provider, dispatch attempt ID, delivery receipt, supplier response, message threading ID, or external side-effect state is represented in RFQDraft.

### 3.2 State machine

Allowed transitions are:

- DRAFT → READY_FOR_APPROVAL or CANCELLED
- READY_FOR_APPROVAL → DRAFT, REJECTED or CANCELLED
- REJECTED → DRAFT or CANCELLED
- CANCELLED → no further transition

Entering READY_FOR_APPROVAL requires an ApprovalRequest reference. Other transitions must not carry that reference. Lifecycle transition increments version and sets updated_at; it does not itself create or send any external message.

### 3.3 Persistence

PostgreSQL `tia_rfq_drafts` has eight relational columns: `rfq_id`, `group_id`, `business_id`, `request_id`, `counterparty_id`, `status`, `version`, and `record_json`. It has Business/request and Business listing indexes. Full draft content is in JSON.

Repository save requires `item.version == expected_version + 1`, checks optimistic concurrency, and preserves scope, request, counterparty and creator. It stores the current version; the repository contract does not expose append-only revision history. RFQ IDs are immutable primary keys.

## 4. Foundation approval handoff — precise semantics

### 4.1 Application sequence

`TIAApplication.submit_rfq_for_approval_as`:

1. Requires configured RFQ repository and authorizes the actor using permission `tia.rfq.submit`.
2. Loads the RFQ within the requested Business.
3. If it is already READY_FOR_APPROVAL with an approval reference, returns early (idempotent replay); that early-return path emits no new TIA `tia.rfq.submit_for_approval` audit event.
4. Otherwise derives `APR-RFQ-{rfq_id}`.
5. Creates and submits, or validates/reuses, the Foundation ApprovalRequest with action `tia.rfq.dispatch`.
6. Transitions the RFQ to READY_FOR_APPROVAL, persists the next version, and emits the TIA action `tia.rfq.submit_for_approval`.

The code comment says RFQ state, Foundation approval creation/submission and TIA action audit are intended to share one Foundation repository transaction. PostgreSQL composition supplies the same exact caller-owned connection to Foundation and TIA repositories. This source shape does not establish W1's accepted shared-UoW, durable append/read-back, recovery or production behavior.

### 4.2 Authority boundary

The Phase 5 test fixture defines `tia.rfq.dispatch` as an Owner-reserved permission and installs an `OWNER_ONLY` authority rule. The D05 EC-08 decision explicitly places `tia.rfq.submit_for_approval` in EC-08 and the linked Foundation approval request / ApprovalRecord in EC-03.

Three identifiers must not be conflated:

| Identifier | Meaning |
|---|---|
| `tia.rfq.submit` | TIA permission checked before submitting the RFQ for approval |
| `tia.rfq.submit_for_approval` | TIA Foundation AuditEvent action for the handoff transition |
| `tia.rfq.dispatch` | Action identifier on the Foundation ApprovalRequest; Owner-reserved authority basis |

An ApprovalRequest in `submitted` status is pending/handed into the approval workflow; it is not evidence that the request was approved, dispatched externally, delivered, read or answered.

### 4.3 No outbound delivery producer found

The inspected RFQ HTTP module exposes:
- POST `/api/v1/tia/rfqs` — create draft;
- GET `/api/v1/tia/rfqs/{rfq_id}` — read draft;
- POST `/api/v1/tia/rfqs/{rfq_id}/submit-for-approval` — submit approval handoff;
- POST/GET `/api/v1/tia/offers` — receive/list supplier offers.

No RFQ send/dispatch route or outbound delivery adapter was found in the inspected TIA application, route module, model or repository. No delivery receipt or message-attempt record exists in RFQDraft. This is consistent with D05's explicit exclusion: `tia.rfq.dispatch` is approval/authority evidence, not an external dispatch event. Do not add a sent/delivered status or claim outreach from the existing approval state.

## 5. TIAReport model and persistence

### 5.1 Report record

`TIAReport` is a frozen report record with 18 top-level fields: report ID, request ID, exact scope, trusted generator and timestamp, title, structured sections, ID collections for counterparties/discovery candidates/RFQs/offers/verification checks/analyses/risk reviews/evidence, open items, limitations and rendered Markdown.

Each `ReportSection` has heading, body and optional evidence IDs. IDs within each report collection must be unique and non-empty. The report is generated from stored source records and is not recomputed after persistence.

### 5.2 Persistence

PostgreSQL `tia_reports` has six relational columns: report ID, Group ID, Business ID, request ID, generated_at and record_json, plus an index ordered by Business/request/generated_at. The repository exposes add/get/list; no update operation is defined. The application facade currently exposes report generation, while the inspected reporting HTTP module registers POST `/api/v1/tia/reports`; no report GET/list HTTP route was found in that module.

### 5.3 Aggregation inputs and exact scope

The report service loads request, discovery candidates, offers, analyses, operational assessments and RFQs for the same Business; it checks exact request scope equality for the resulting records. It then includes counterparties that either:
- are referenced by an offer; or
- match a discovery candidate by normalized legal name and country.

The second path is a heuristic match, not an immutable candidate-to-counterparty foreign-key/link. A same-name/same-country collision could make the association ambiguous; the report should not be treated as proving identity resolution from that match alone.

Verifications are collected for included counterparties; risk reviews for included offers. Evidence IDs are gathered from offer source evidence, verification evidence and risk flag evidence, then fetched and checked for exact report scope.

### 5.4 Report sections and open items

The report renders:
1. Trade Request;
2. Progressive Product Requirements;
3. Discovery Results;
4. Counterparties;
5. Verification Checks;
6. RFQ Drafts & Approval References;
7. Supplier Offers;
8. Commercial Analysis;
9. Operational Analysis Readiness & History;
10. Risk Review;
11. Source Evidence Register;
12. Open Items & Limitations.

Section numbering in the Markdown is source-defined; the report's final open-items heading is numbered 10 in the current renderer even though an operational-analysis subsection is also present.

Open items include request questions, caller-supplied additional items, product clarification questions, RFQ and offer questions, missing required cost components, UNVERIFIED checks, risk mitigations and incomplete/review-required operational modules. Duplicate open-item strings are removed while preserving first occurrence.

The report's fixed limitations explicitly state that it is not legal/regulatory certification, source statements do not independently prove legal identity/capability/export eligibility/market access, no offer is accepted and no purchase/sale/payment/binding commitment is authorized, and source freshness/provider coverage depend on evidence actually recorded.

### 5.5 Evidence and freshness limitations

- Report sections cite evidence IDs for verification, offers, risk reviews and source evidence register. Discovery candidates are rendered with source URL/name but not linked through EvidenceItem IDs in this report builder.
- Operational assessment inputs render source_reference and observed_at text, but the report's EvidenceItem collection is not expanded from operational assessment inputs.
- Commercial analysis is summarized by base currency, analyst, ranking completeness and result/missing-component outputs; source IDs for cost/FX inputs are not available in the current scenario model (see WP5 offer/analysis traceability packet).
- The report stores a generated snapshot. It does not automatically refresh when evidence, offers, RFQs, approvals or analysis records later change.
- The report generator does not itself prove source authenticity, independent corroboration, freshness, legal validity, cost completeness or supplier commitment.

## 6. HTTP and composition boundary

The API factory registers request, commercial, outreach, analysis and reporting route modules only when a non-null `tia_application` is injected and shares the exact FoundationApplication. The module-level `app = create_app()` is created without TIA injection and therefore does not register these TIA business routes.

The PostgreSQL TIA composition wires RFQ and report repositories to the caller-supplied connection and checks exact connection identity across TIA repositories and Foundation. It does not migrate schemas, own connection lifetime, start workers, activate providers or send outreach.

This is a source-level composition contract, not proof of a deployed API composition or production operation.

## 7. Governance and test evidence

D05 EC-08 approves only a bounded policy classification for exact TIA process actions. It explicitly excludes external dispatch/outreach and offer acceptance. The D02 RFQ source delta distinguishes permission `tia.rfq.submit`, TIA audit action `tia.rfq.submit_for_approval`, and Foundation approval action `tia.rfq.dispatch`; it also records that idempotent early return emits no new TIA audit action.

Reference tests identified:
- `tests/test_tia_phase5_application.py`: Foundation approval request handoff, Owner-reserved dispatch authority and offer intake;
- `tests/test_tia_phase5_end_to_end.py`: RFQ → offer → analysis → risk workflow;
- `tests/test_tia_request_to_report_acceptance.py`: end-to-end request-to-report with fake adapters and evidence/open-item assertions;
- `tests/test_tia_reporting.py`: report aggregation and persistence.

These are source inventories only; no test execution or CI success is claimed by this document.

## 8. Owner decisions / follow-up gaps

| ID | Open point | Boundary |
|---|---|---|
| RFQ-01 | Define a distinct outbound dispatch workflow, channel/provider, recipient authority, attempt ID, idempotency, retry and UNKNOWN/outcome reconciliation before any delivery producer is proposed. | Owner-reserved external communication and provider decisions; W1/D02/D05 |
| RFQ-02 | Define approval decision → eligible dispatch handoff semantics and how rejected/withdrawn/expired approval affects RFQ lifecycle. | Foundation/D05 owner authority |
| RFQ-03 | Decide whether RFQ content/revisions need immutable version history and approval-time content snapshot/hash, including what exactly the approver approved. | Product owner, W1/#521 and DB2-L |
| RFQ-04 | Define approved recipient/source, consent/legal basis, data minimization and retention for external communications. | D03/D05 owner-reserved |
| RPT-01 | Replace or qualify normalized-name/country candidate-to-counterparty heuristic with a reviewed, immutable link if authoritative identity linkage is required. | TIA product owner / D03 provenance |
| RPT-02 | Define report version/snapshot supersession and source freshness/rebuild triggers. | TIA product owner / D03 |
| RPT-03 | Decide how operational input source references become evidence-backed records and whether they should appear in report evidence register. | WP2/WP5 owners; D03 provenance |
| RPT-04 | Decide whether authenticated report read/list routes are required and define authorization/audit semantics before implementation. | D02/W1 |
| AUD-01 | Prove RFQ + ApprovalRequest + Foundation audit atomicity, append acknowledgement/read-back and retry behavior under W1. | W1/#521; DB2-L/#1358 |

No runtime, schema, API, permission, provider, outbound communication or production change is proposed or authorized by this packet.

## 9. Explicit non-claims

This document is not:
- evidence that any RFQ was sent, delivered, opened or answered;
- evidence that an approval request was approved or that an Owner approved a transaction;
- proof of supplier identity, consent, stock, capability, export eligibility or legal authority;
- proof that a report is current, complete, independently verified or suitable as legal/financial advice;
- proof that the default ASGI app is a production TIA deployment;
- acceptance of WP5, W1/#521, DB2-L/#1358, W2–W7 or production release.
