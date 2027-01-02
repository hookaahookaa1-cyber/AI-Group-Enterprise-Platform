# TIAApplication Audit D02 Callsite Reconciliation — 2 January 2027

## 1. Purpose and limits

This is a current-source D02 reconciliation for the 44 `self._audit(...)` call expressions inventoried in `docs/implementation/TIA_APPLICATION_AUDIT_CALLSITE_REGISTER_2027-01-02.md`.

It distinguishes four independent things:
1. the authorization permission checked before the operation;
2. the Foundation `AuditEvent.action` emitted after or around the operation;
3. the source business operation and its ordering relative to the append;
4. whether source state and Foundation audit are proven to share one physical connection/UoW.

An audit action is not an authorization permission. A Foundation `transaction()` wrapper is not proof that every injected TIA repository participates in that transaction. A successful append is not proof of atomicity with an external provider, web retrieval, or another database.

Source baseline: `main` at `ca379549fd1638f99e2de292c90ea00d6be70ddd`; `src/tia/application.py` blob `8ba6b7cf944eb76c8828bfbd02680922b8b12286` (4,122 lines).

## 2. Authorization permission vs audit action

| Method / callsite(s) | Audit action(s) | Authorization performed before the protected operation |
|---|---|---|
| `create_trade_request_as`, `create_trade_request_idempotently_as`, `_persist_trade_request` (lines 830, 845, 888, 893, 573) | `tia.request.create` | `tia.request.create` on canonicalized exact request scope. Both public wrappers use the protected-operation authorization path when the repository advertises staged atomic append; otherwise `_authorize`. |
| `list_trade_requests_as` (904) | `tia.request.list` | `tia.request.read` on authoritative Business scope. |
| `get_trade_request_as` (913) | `tia.request.read` | `tia.request.read` on authoritative Business scope. |
| `list_discovery_candidates_as` (933) | `tia.discovery.candidates.list` | `tia.request.read` on authoritative Business scope. |
| `transition_trade_request_as` (953) | `tia.request.transition` | `tia.request.transition` on authoritative Business scope. |
| `link_d03_project_as` (1164) | `tia.research.project.link` | Foundation Owner context via `_require_owner_context`; exact authoritative Business and request scope checks; no separate TIA permission-catalogue check appears in this method. |
| `create_counterparty_as` (1452) | `tia.counterparty.create` | `tia.counterparty.create` on exact item scope. |
| `get_counterparty_as` (1462) | `tia.counterparty.read` | `tia.counterparty.read` on authoritative Business scope. |
| `list_counterparty_evidence_as`, `list_counterparty_claim_assessments_as` (1480, 1503) | `tia.evidence.list` | `tia.counterparty.read` on authoritative Business scope; exact counterparty scope is then checked. |
| `list_counterparty_d03_receipt_bindings_as_owner` (1604) | `tia.evidence.d03_receipt_binding.list` | Owner context plus `tia.counterparty.read` on exact Business; returned actor IDs must match. |
| `assess_claim_as_owner` (1697) | `tia.evidence.assess` | Owner context via `_require_owner_context`; exact subject and evidence scope checks; no separate TIA permission-catalogue check appears in this method. |
| `add_evidence_as` (1727) | `tia.evidence.add` | `tia.evidence.add` on exact item scope; subject must be a registered counterparty or request in the same scope. |
| `run_discovery_as` (1738) | `tia.discovery.run` | `tia.discovery.run` on authoritative Business scope. |
| `plan_country_desk_search_as` (1775) | `tia.discovery.run` | `tia.discovery.run` on authoritative Business scope. |
| `_prepare_research_desk_search_disclosure_for_provider_as` (1958) | `tia.research.search_disclosure.prepare` | `tia.discovery.run` on authoritative Business scope; exact plan/query/task/authorization binding is validated separately. |
| `list_research_run_attempt_events_as`, `list_research_run_coverage_as` (2531, 2558) | `tia.request.read` | `tia.request.read` on authoritative Business scope; request identity and exact scope are checked against returned rows. |
| `_run_group_search_request_with_failover_as`, `_run_group_search_request_as` (2741, 2905) | `tia.discovery.run` | `tia.discovery.run` on authoritative Business scope; exact query authorization and provider runtime gates are separate controls. |
| `run_country_desk_search_as` (2971) | `tia.discovery.run` | `tia.discovery.run` on authoritative Business scope. |
| `decide_discovery_candidate_as` (3028, 3048, 3052) | `tia.discovery.run`, `tia.counterparty.create` | Candidate decision starts with `tia.discovery.run`; accepting and creating a Counterparty performs a second `tia.counterparty.create` authorization on candidate scope before the write. |
| `inspect_counterparty_website_as` (3128, 3129) | `tia.evidence.add.website_inspection`, `tia.website.inspect` | `tia.website.inspect` on authoritative Business scope; exact Counterparty scope is validated. |
| `record_verification_as` (3154) | `tia.verification.record` | `tia.verification.record` on authoritative Business scope. |
| `list_verification_checks_as` (3169) | `tia.verification.list` | `tia.counterparty.read` on authoritative Business scope. |
| `create_rfq_as` (3192) | `tia.rfq.create` | `tia.rfq.create` on exact RFQ scope; exact TradeRequest and Counterparty scope match is checked. |
| `get_rfq_as` (3209) | `tia.rfq.read` | `tia.rfq.read` on authoritative Business scope. |
| `submit_rfq_for_approval_as` (3267) | `tia.rfq.submit_for_approval` | `tia.rfq.submit` on authoritative Business scope. This records internal submission for approval, not external RFQ dispatch. |
| `receive_offer_as` (3279) | `tia.offer.receive` | `tia.offer.receive` on exact Offer scope. |
| `list_offers_as` (3300) | `tia.offer.read` | `tia.offer.read` on authoritative Business scope. |
| `record_offer_fact_evidence_link_as` (3340) | `tia.offer.evidence.map` | `tia.analysis.run` on exact link scope. This is a distinct permission/action pair; the audit action is not the permission checked. |
| `list_offer_evidence_mappings_as` (3383) | `tia.offer.evidence_mappings.read` | `tia.offer.read` on authoritative Business scope. |
| `validate_offer_evidence_coverage_as` (3411) | `tia.offer.evidence.coverage.read` | `tia.analysis.run` on authoritative Business scope. |
| `record_analysis_input_evidence_link_as` (3454) | `tia.analysis.input.evidence.map` | `tia.analysis.run` on exact link scope. |
| `analyze_offers_as` (3906), `analyze_offers_and_assess_as` (4008, 4012) | `tia.analysis.run`, plus `tia.operational_analysis.run` or `reuse` | `tia.analysis.run` on exact scenario scope; operational assessment is performed under this same permission and its own distinct audit action. |
| `read_analysis_as` (4042) | `tia.analysis.read` | `tia.analysis.read` on authoritative Business scope. |
| `record_offer_risk_review_as` (4076) | `tia.risk.review` | `tia.risk.review` on authoritative Business scope. |
| `run_operational_assessment_as` (4094) | `tia.operational_analysis.run` or `reuse` | `tia.analysis.run` on authoritative Business scope. |
| `generate_report_as` (4120) | `tia.report.generate` | `tia.report.generate` on authoritative Business scope. |

D05-W1-FND062-008 now classifies the five additional audit actions shown in the callsite register as exact EC-08 FOUNDATION_ONLY actions. Their authorization permissions remain the distinct existing checks shown above; this policy disposition does not create or grant those permissions.

## 3. Source operation ordering and transaction participation

| Operation family / callsites | Source operation order relative to audit | Foundation transaction / source participation evidence | D02 consequence |
|---|---|---|---|
| TradeRequest create (573) | Create TradeRequest, then append `tia.request.create`. | Both public wrappers call `_require_shared_uow(trade_requests)`; Foundation repository transaction encloses write+append. | Stronger same-connection guard exists. In staged-atomic mode, protected-operation authorization is also inside the transaction. Legacy path still uses Foundation transaction + source repository guard. |
| Request list/read, candidate list, transition (904, 913, 933, 953) | Read/filter then append; transition computes versioned state, saves, then appends. | Foundation transaction exists. `transition_trade_request_as` calls `_require_shared_uow(trade_requests)`; read/list paths do not explicitly call it. | Read results are released only after append returns, but same-connection participation for read repositories is not established by these methods. Transition has explicit connection identity guard. |
| D03 project link (1164) | Read request and current link; call D03 read port outside the first transaction; revalidate request/version; insert immutable link; append only if created. | Requires exposed Foundation connection and `_require_shared_uow(trade_requests, research_project_links)`; append occurs in second Foundation transaction. | TIA link write + audit have explicit same-connection guard. D03 read is a separate authorized read-port operation, not part of the TIA database transaction. Exact retry returns existing link without a second creation event. |
| Counterparty create/read and evidence list (1452–1503) | Create or read/list records; append afterward within method transaction. | Foundation transaction present; no explicit `_require_shared_uow` in these methods. | Do not infer atomic source+audit rollback from wrapper alone. Read return is withheld on append exception, but source repository connection participation is unproven here. |
| D03 receipt-binding history read (1604) | Read request, counterparty, evidence, receipt bindings and project links; validate/truncate/sort; append; return bounded history. | Requires shared connection across TradeRequest, Counterparty, Evidence, receipt binding and project-link repositories; Foundation transaction wraps reads+append. | Strong explicit read participation guard. Append failure prevents history result release. Completeness remains bounded by truncation indicators; this is not a complete-history proof. |
| Owner claim assessment (1697) | Validate exact subject/evidence, read existing idempotency result; create assessment; append only for a new assessment. | `_require_shared_uow(evidence)`; Foundation transaction wraps assessment+append. | Explicit evidence repository connection guard. Exact replay returns existing assessment without a new create event. Owner context is the actor authority. |
| Evidence create (1727) | Resolve subject and exact scope; persist evidence; append. | Foundation transaction present; no explicit shared-UoW guard in this method. | Append failure blocks return but source write rollback across separate connections is not proven. |
| Discovery adapter run (1738) | Load exact request; invoke discovery adapter; append after adapter returns. | Foundation transaction wraps request lookup, adapter invocation and append; no shared adapter/UoW guard. | Adapter side effects cannot be presumed atomic with Foundation audit. If adapter performed external reads/effects before append failure, caller failure does not mean the adapter did not run. |
| Country Desk plan / disclosure preparation (1775, 1958) | Validate plan/current request and disclosure case; append after plan/case preparation. | Foundation transaction around append (and local operations in the respective methods); no generic transaction bridge to external provider/disclosure service established. | Audit event is an application observation, not a durable proof of provider execution or external disclosure. |
| Research Run attempt/coverage history reads (2531, 2558) | Read exact request history/coverage; validate all row scopes/identity; append; then return. | Foundation transaction wraps reads+append. The constructor validates exact connection for Research Run Coverage when exposed; no corresponding universal proof for every injected attempt-event repository in these methods. | Result is withheld on append failure. Need explicit same-connection proof for each repository implementation/composition, not only the Foundation transaction. |
| Governed Group Search / failover / country desk search (2741, 2905, 2971) | Provider invocation and response/usage processing occur before final application audit append. | Provider runtimes and usage settlement have their own governed controls/outboxes. Final Foundation audit is a later transaction; no atomic transaction spans provider effect and Foundation append. | Provider outcome, usage settlement and application audit are separate state machines. Append failure after a provider response must not be represented as “provider not run”; D01 UNKNOWN/reconciliation and exact source identity are required. |
| Discovery candidate decision (3028, 3048, 3052) | Reject: transition candidate then append. Accept: authorize Counterparty create, create Counterparty, transition candidate, append Counterparty create and candidate decision events. | Foundation transactions wrap each branch. No explicit shared-UoW guard appears in the method for candidate/counterparty repositories. | Two-event acceptance requires ordering and rollback tests; do not assume both TIA writes roll back with Foundation audit without physical connection proof. |
| Website inspection (3128, 3129) | Website inspection/retrieval and evidence records are produced; append one evidence event per record, then one counterparty inspection event. | Foundation transaction wraps record persistence and audit appends; no explicit shared-UoW guard. External website retrieval necessarily precedes or occurs outside the local database transaction boundary. | External retrieval cannot be rolled back. Append failure must not imply no website request occurred. Per-evidence + overall event partial-append behavior needs explicit tests and stable event identities. |
| Verification record/list (3154, 3169) | Record or list checks, then append. | Foundation transaction present; no explicit shared-UoW guard in these methods. | Read return blocked on append failure; source/audit atomicity not established without repository connection proof. |
| RFQ create/read (3192, 3209) | Create or read RFQ; append afterward. | Foundation transaction present; no explicit shared-UoW guard in these methods. | No external dispatch is implied. Source connection participation and rollback on append failure need exact proof. |
| RFQ submit for approval (3267) | Within one outer Foundation transaction: read RFQ/request; create and submit the Foundation approval request when absent (or validate/reuse the exact existing approval); transition/save RFQ; append `tia.rfq.submit_for_approval`. | Source explicitly documents one caller-owned connection/UoW and nested Foundation workflow transactions as savepoints. PostgreSQL journey test proves successful submission and idle connection afterward; the inspected test does not inject an audit-append failure for this method. | This is stronger than a generic transaction wrapper, but append-failure rollback still needs a focused test. The approval action is `tia.rfq.dispatch` as an ApprovalRequest; it is not an outbound dispatch. |
| Offer receive/list (3279, 3300) | Offer intake receives/persists; list reads and scopes offers; append after. | Foundation transaction present; no explicit shared-UoW guard in these methods. | OfferIntakeService may own source repository behavior; transaction wrapper alone does not prove same-connection participation. |
| Offer fact mapping write (3340) | Read Offer and Evidence; set linker/reviewer attribution; validate; persist mapping; append. | Explicit `_require_shared_uow(offers, evidence, offer_fact_evidence_links)`; Foundation transaction wraps all. | Shared-connection guard is present; audit append failure should roll back mapping only if adapters truly use the exact checked connection. |
| Offer mapping read (3383) | Read exact Offer/request and both mapping sets; validate scope; append; return. | Explicit shared guard across Offer, Evidence and both mapping repositories; Foundation transaction wraps read+append. | Result withheld on append failure; source read/audit share a checked connection where adapters expose it. |
| Offer evidence coverage read (3411) | Read Offer, fact links and Evidence items; validate coverage; append; return links. | Explicit shared guard across Offer, Evidence and fact-link repositories; Foundation transaction wraps read+append. | Result withheld on append failure; no claim that this is independent evidence attestation. |
| Analysis-input evidence mapping write (3454) | Read Offer/Evidence; validate non-Offer input key; persist mapping; append. | Explicit shared guard across Offer, Evidence and input-link repository; Foundation transaction wraps all. | Shared-connection guard exists. This is a mapping-review event, not source-provider confirmation. |
| Commercial analysis (3906) | Bind evidence mappings/D03 receipts; run calculator; validate source-stated inputs; append. | Explicit shared guard over analysis, offers, evidence and applicable mapping/receipt/link repositories; Foundation transaction wraps operations. | Strongest bounded local same-connection composition in this set. Any D03 external read port remains outside the TIA transaction; exact external-read evidence is separate. |
| Combined commercial + operational analysis (4008, 4012) | Authorize first; load request; bind/validate evidence and D03 receipts; persist receipt bindings; run commercial analysis; run operational assessment; append two events. | Explicit shared guard across request, analysis, offer, operational assessment and optional provenance repositories; one Foundation transaction wraps writes+both appends. | Two append failures / second-append failure require atomic rollback tests. If audit store is not actually staged atomic, one event could be appended before the second fails; the generic `transaction()` name does not prove Foundation append staging. |
| Analysis read (4042) | Load exact request/analysis and validate scope; append; return. | Explicit `_require_shared_uow(repository)`; Foundation transaction wraps read+append. | Result withheld on append failure; repository participation is explicitly guarded. |
| Risk review / operational assessment / report (4076, 4094, 4120) | Compute or persist review/assessment/report; append after. | Foundation transaction present; no explicit shared-UoW guard in these methods. | Source repository connection participation and rollback on append failure are not established by these callsites alone. |

## 4. Current source-backed conclusions

1. `_audit` creates a fresh random `tia-audit:{uuid4}` event ID for every invocation. It does not accept a stable source-event identity, does not return a typed append receipt, and does not perform exact identity read-back or UNKNOWN reconciliation.
2. `_audit` always sets outcome to `completed`; the event does not encode separate business-operation, external-effect and audit-append outcomes.
3. `_audit` records the authenticated Foundation employee ID (or Owner employee ID) as actor, not a ToolBroker role ID. The action's actor provenance is therefore distinct from ToolBroker's separate producer.
4. `_require_shared_uow` checks exact Python connection object identity only for the repositories explicitly passed by the caller. A missing connection attribute falls back to `db`; if neither is exposed, the guard rejects. It does not prove deployed caller reachability or the semantics of Foundation's append transaction.
5. A number of methods have a Foundation transaction but no local `_require_shared_uow` call. Their source repository participation is **NOT PROVEN BY THIS CALLSITE**; this is not proof that runtime wiring is split, only that the method itself does not enforce it.
6. Read/list methods generally append before returning data. This preserves caller-visible failure when append raises, but the underlying read already happened. It is not a rollback of the read and not a complete-history proof.
7. External/provider operations precede the final application audit in discovery/search/website inspection flows. A later audit append failure cannot undo those remote operations and must not be described as “not executed”.
8. The D03 project-link path and receipt-binding history path have stronger explicit exact-connection checks than several older TIA helper paths. The offer-evidence mapping and commercial analysis paths also contain explicit shared-UoW guards.
9. The combined commercial/operational path appends two separate audit events inside one source transaction. The second append's failure behavior must be tested against the actual Foundation repository contract; a generic transaction context is not evidence of staged append atomicity.
10. D05-W1-FND062-008 now supplies exact EC-08 FOUNDATION_ONLY policy dispositions for the five previously unclassified helper actions. This D02 reconciliation does not change those policy decisions or grant permissions. Technical producer conformance remains OPEN: typed append receipt, stable source identity, exact read-back, lost-ack/UNKNOWN recovery, restart durability and source/append transaction proof are not established by the current helper.

## 5. D02 fault-injection priorities

Priority 1 — externally effected operations with later audit:
- `run_discovery_as`;
- `_run_group_search_request_as` and failover;
- `run_country_desk_search_as`;
- `inspect_counterparty_website_as`;
- `receive_offer_as` where OfferIntakeService may commit independently.

Required characterization per operation: append rejection before write, append exception after durable append, provider/source effect completed then append failure, exact replay, restart, and proof that retry does not duplicate a non-idempotent external effect. Preserve UNKNOWN where the effect cannot be ruled out.

Priority 2 — methods lacking a local shared-UoW guard (with RFQ submit separately documented as an explicit outer-UoW composition):
- Counterparty create/read/evidence lists;
- Evidence add;
- verification record/list;
- RFQ create/read/submit;
- Offer receive/list;
- risk review;
- operational assessment;
- report generation;
- candidate decision.

First inspect actual production composition and repository connection exposure. Add guards/tests only where composition can safely guarantee the same connection; do not blindly impose a new requirement that would break supported adapters.

Priority 3 — multi-event atomicity:
- website inspection: per-evidence append(s) plus overall inspection append;
- accepted discovery candidate: Counterparty create plus candidate decision;
- combined commercial + operational assessment: two sequential audit appends.

Inject failure at each append ordinal and assert exact source rollback/commit outcome and no false audit event.

Priority 4 — read-after-access:
- request/candidate/evidence/verification/offer/coverage/mapping/analysis/report reads;
- exact result release behavior on append rejection;
- append-then-error and lost acknowledgement;
- stable identity and exact read-back once Foundation contract supports it.

## 6. Decisions not made here

This source reconciliation does not:
- change D05 event-class assignment or permission catalogue/grants;
- infer that a missing method-level shared-UoW guard means deployed wiring is definitely split;
- define a generic Foundation staged-append protocol or bridge UoW transaction reference formats;
- migrate `TIAApplication._audit` callsites to a new typed interface;
- claim that any provider, web retrieval, supplier message, RFQ dispatch or production workflow was executed;
- approve new data classification, retention, legal hold, export or production deployment;
- close W0/W1/W2 or Architecture/Security/AD-040 requirements.

## 7. Evidence basis

- `src/tia/application.py` blob `8ba6b7cf944eb76c8828bfbd02680922b8b12286`.
- `docs/implementation/TIA_APPLICATION_AUDIT_CALLSITE_REGISTER_2027-01-02.md`.
- `docs/implementation/W1_D02_CROSS_CLASS_AUDIT_TECHNICAL_RECONCILIATION_CURRENT_MAIN_2026-12-08.md`.
- `docs/implementation/D04_W1_EC08_TIA_COMMERCIAL_APPLICATION_AUDIT_PROVENANCE_PROPOSAL_2026-12-09.md`.
- `docs/implementation/W1_D05_EC08_TIA_COMMERCIAL_PROCESS_TOOL_ACTIVITY_DECISION.md`.
- Existing focused TIA application, research integration, offer mapping and analysis risk tests.

Documentation/source reconciliation only. No runtime, tests, schema, migration, API, permissions, RLS, roles/grants, credentials, providers, worker scheduling, deployment or production behavior is changed.
