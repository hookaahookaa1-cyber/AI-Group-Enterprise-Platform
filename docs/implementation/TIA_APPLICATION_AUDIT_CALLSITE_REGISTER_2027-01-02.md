# TIAApplication Audit Callsite Register — 2 January 2027

## Purpose and boundary

This register revalidates every textual `self._audit(...)` call in `src/tia/application.py` on the post-PR-2378 `main` baseline. It is a source inventory and policy-coverage reconciliation, not a declaration that the producer is durable, transactionally atomic, deployed, or W1-conformant.

Source inspected: `src/tia/application.py`, blob SHA `8ba6b7cf944eb76c8828bfbd02680922b8b12286`, 4,122 lines.

Static inventory:
- 44 `self._audit(...)` call expressions.
- 33 distinct exact action values emitted by those call expressions (the two operational-analysis alternatives count as two values).
- The current exact D05 action set supported by the reviewed EC-08 decision register comprises 28 of those 33 values.
- Five current helper action values have no exact D05 disposition located in the reviewed decision register. They remain POLICY_UNKNOWN; no wildcard or neighboring-action inference is used.

The older 25-callsite / 22-action count in the 10 December supplemental decision is a historical source snapshot. It is not a current-main inventory and is not silently treated as a complete description of today's callsites. The five actions approved by that decision remain exact and bounded.

## Current callsite inventory

Line numbers refer to the inspected `src/tia/application.py` blob above. The resource column records the literal resource type passed to `_audit`; resource IDs are dynamic unless otherwise stated.

| Line | Method | Exact action value(s) | Resource type |
|---:|---|---|---|
| 573 | `_persist_trade_request` | `tia.request.create` | `trade_request` |
| 904 | `list_trade_requests_as` | `tia.request.list` | `trade_request_collection` |
| 913 | `get_trade_request_as` | `tia.request.read` | `trade_request` |
| 933 | `list_discovery_candidates_as` | `tia.discovery.candidates.list` | `discovery_candidate_collection` |
| 953 | `transition_trade_request_as` | `tia.request.transition` | `trade_request` |
| 1164 | `link_d03_project_as` | `tia.research.project.link` | `tia_d03_research_project_link` |
| 1452 | `create_counterparty_as` | `tia.counterparty.create` | `counterparty` |
| 1462 | `get_counterparty_as` | `tia.counterparty.read` | `counterparty` |
| 1480 | `list_counterparty_evidence_as` | `tia.evidence.list` | `evidence_collection` |
| 1503 | `list_counterparty_claim_assessments_as` | `tia.evidence.list` | `evidence_collection` |
| 1604 | `list_counterparty_d03_receipt_bindings_as_owner` | `tia.evidence.d03_receipt_binding.list` | `tia_d03_receipt_binding_collection` |
| 1697 | `assess_claim_as_owner` | `tia.evidence.assess` | `claim_assessment` |
| 1727 | `add_evidence_as` | `tia.evidence.add` | `evidence` |
| 1738 | `run_discovery_as` | `tia.discovery.run` | `trade_request` |
| 1775 | `plan_country_desk_search_as` | `tia.discovery.run` | `country_desk_research_plan` |
| 1958 | `_prepare_research_desk_search_disclosure_for_provider_as` | `tia.research.search_disclosure.prepare` | `search_disclosure_approval` |
| 2531 | `list_research_run_attempt_events_as` | `tia.request.read` | `research_run_attempt_events` |
| 2558 | `list_research_run_coverage_as` | `tia.request.read` | `research_run_coverage` |
| 2741 | `_run_group_search_request_with_failover_as` | `tia.discovery.run` | dynamic `audit_resource_type` |
| 2905 | `_run_group_search_request_as` | `tia.discovery.run` | dynamic `audit_resource_type` |
| 2971 | `run_country_desk_search_as` | `tia.discovery.run` | `country_desk_search` |
| 3028 | `decide_discovery_candidate_as` | `tia.discovery.run` | `discovery_candidate` |
| 3048 | `decide_discovery_candidate_as` | `tia.counterparty.create` | `counterparty` |
| 3052 | `decide_discovery_candidate_as` | `tia.discovery.run` | `discovery_candidate` |
| 3128 | `inspect_counterparty_website_as` | `tia.evidence.add.website_inspection` | `evidence` |
| 3129 | `inspect_counterparty_website_as` | `tia.website.inspect` | `counterparty` |
| 3154 | `record_verification_as` | `tia.verification.record` | `verification_check` |
| 3169 | `list_verification_checks_as` | `tia.verification.list` | `verification_check_collection` |
| 3192 | `create_rfq_as` | `tia.rfq.create` | `rfq_draft` |
| 3209 | `get_rfq_as` | `tia.rfq.read` | `rfq_draft` |
| 3267 | `submit_rfq_for_approval_as` | `tia.rfq.submit_for_approval` | `rfq_draft` |
| 3279 | `receive_offer_as` | `tia.offer.receive` | `supplier_offer` |
| 3300 | `list_offers_as` | `tia.offer.read` | `trade_request` |
| 3340 | `record_offer_fact_evidence_link_as` | `tia.offer.evidence.map` | `offer_fact_evidence_link` |
| 3383 | `list_offer_evidence_mappings_as` | `tia.offer.evidence_mappings.read` | `supplier_offer` |
| 3411 | `validate_offer_evidence_coverage_as` | `tia.offer.evidence.coverage.read` | `supplier_offer` |
| 3454 | `record_analysis_input_evidence_link_as` | `tia.analysis.input.evidence.map` | `analysis_input_evidence_link` |
| 3906 | `analyze_offers_as` | `tia.analysis.run` | `commercial_analysis` |
| 4008 | `analyze_offers_and_assess_as` | `tia.analysis.run` | `commercial_analysis` |
| 4012 | `analyze_offers_and_assess_as` | `tia.operational_analysis.reuse` OR `tia.operational_analysis.run` | `operational_assessment` |
| 4042 | `read_analysis_as` | `tia.analysis.read` | `commercial_analysis` |
| 4076 | `record_offer_risk_review_as` | `tia.risk.review` | `offer_risk_review` |
| 4094 | `run_operational_assessment_as` | `tia.operational_analysis.reuse` OR `tia.operational_analysis.run` | `operational_assessment` |
| 4120 | `generate_report_as` | `tia.report.generate` | `tia_report` |

## Exact D05 action reconciliation

### Exact actions supported by the reviewed decisions

The following 28 distinct action values are explicitly covered by the finite EC-08 decision set in `docs/governance/DECISION_REGISTER.md` and its cited exact-action decisions:

- EC-08-001 base: `tia.request.create`, `tia.request.read`, `tia.counterparty.create`, `tia.counterparty.read`, `tia.evidence.add`, `tia.evidence.add.website_inspection`, `tia.discovery.run`, `tia.website.inspect`, `tia.verification.record`, `tia.rfq.create`, `tia.rfq.read`, `tia.rfq.submit_for_approval`, `tia.offer.receive`, `tia.offer.read`, `tia.analysis.run`, `tia.risk.review`, `tia.report.generate`.
- FND062-001 supplemental: `tia.request.list`, `tia.discovery.candidates.list`, `tia.request.transition`, `tia.evidence.list`, `tia.verification.list`.
- FND062-002: `tia.operational_analysis.run`, `tia.operational_analysis.reuse`.
- FND062-004: `tia.analysis.read`.
- FND062-005: `tia.research.project.link`.
- FND062-006: `tia.evidence.assess`.
- FND062-007: `tia.evidence.d03_receipt_binding.list`.

`tia.tool.invoke` appears in EC-08-001 but is not emitted by `TIAApplication._audit`; it belongs to the distinct ToolBroker producer and is therefore excluded from the 33-value helper count.

### Five helper actions with no exact D05 disposition located

These exact values occur in current source but are not listed in the reviewed EC-08/FND062 decision rows:

1. `tia.research.search_disclosure.prepare` — `search_disclosure_approval`.
2. `tia.offer.evidence.map` — `offer_fact_evidence_link`.
3. `tia.offer.evidence_mappings.read` — `supplier_offer`.
4. `tia.offer.evidence.coverage.read` — `supplier_offer`.
5. `tia.analysis.input.evidence.map` — `analysis_input_evidence_link`.

Disposition: **POLICY_UNKNOWN** pending exact producer/action/resource classification. Do not infer EC-05 merely because the resource names mention evidence, do not infer EC-08 merely because the call is inside TIAApplication, and do not treat a nearby action's decision as a wildcard. Existing runtime emission is not itself evidence of policy approval. No new policy decision is made by this inventory.

## Important exact-action / resource observations

1. `tia.request.read` now records not only the original TradeRequest read but also Research Run attempt-event and coverage-history reads (resources `research_run_attempt_events` and `research_run_coverage`). The action value is already in the base EC-08 set; the additional resource use is a current-source expansion that must be retained in D02/D04 producer review rather than assumed to have identical read semantics.
2. `tia.discovery.run` is reused for request discovery, country-desk plan/search, internal candidate decisions and two internal search execution helpers. The dynamic resource value in the two search helpers is passed through `audit_resource_type`; the inspected caller currently supplies exactly `country_desk_search` and `exploratory_country_desk_search`. Preserve this as a closed allowlist and test rejection of any other value.
3. `tia.evidence.list` is used for both counterparty evidence and claim-assessment history, with the same `evidence_collection` resource type. D05's action-level disposition does not replace the exact Business/counterparty/claim subject checks or D02 read-after-access failure semantics.
4. The two website-inspection events are separate records: each evidence item gets `tia.evidence.add.website_inspection`; the overall counterparty inspection gets `tia.website.inspect`.
5. The operational-analysis action is selected dynamically between exact values `tia.operational_analysis.reuse` and `tia.operational_analysis.run`; both are separately classified by FND062-002.

## Existing fault-injection evidence found in the bounded test scan

The following tests explicitly exercise audit-append failure for selected paths:

- `tests/test_tia_analysis_risk_application.py:561-585`: `read_analysis_as` raises on audit append failure and does not return the record.
- `tests/test_tia_research_application_integration.py:831-849`: D03 receipt-binding history read is withheld when audit append fails.
- `tests/test_tia_research_application_integration.py:381-400`: Owner claim-assessment creation rolls back on audit failure.
- `tests/test_tia_research_application_integration.py:861-869`: D03 project-link creation rolls back on audit failure.

These are bounded path tests, not proof that all 44 callsites have append rejection, append-then-error, lost-commit-ack, exact read-back, restart recovery or no-blind-retry coverage. The broader EC-08 coverage document also identifies missing event-delta/order/uniqueness, stable identity, durable reopen and append ambiguity evidence.

## Next implementation sequence

1. Close the five POLICY_UNKNOWN exact actions with source-backed D05 classification decisions (or explicitly assign another exact event class where justified); do not change runtime action strings to fit a policy row.
2. Expand the D02 callsite register with exact source operation ordering, transaction owner/connection, authorization permission (distinct from audit action), actor, scope, resource ID, result-release behavior and test references for all 44 calls.
3. Add focused fault-injection tests for the highest-risk read-after-access paths and dynamic `audit_resource_type` allowlist before changing the helper interface.
4. Specify the Foundation-owned typed append/receipt/read-back contract and D01 UNKNOWN reconciliation separately; do not bulk-replace `append_audit`.
5. Preserve existing exact D05 limits: no external RFQ dispatch, supplier/buyer outreach, offer acceptance, contracting, spend, provider activation or production deployment is approved by this register.

## Evidence basis

- `src/tia/application.py` at blob SHA `8ba6b7cf944eb76c8828bfbd02680922b8b12286`.
- `docs/governance/DECISION_REGISTER.md`, rows D05-W1-EC08-001 and D05-W1-FND062-001 through -007.
- `docs/implementation/W1_D05_EC08_TIA_COMMERCIAL_PROCESS_TOOL_ACTIVITY_DECISION.md`.
- `docs/implementation/W1_D05_FND062_TIA_APPLICATION_HELPER_ACTION_DISPOSITION_2026-12-10.md`.
- `docs/implementation/W1_D05_FND062_OPERATIONAL_ANALYSIS_ACTION_DISPOSITION_2026-12-13.md`.
- `docs/implementation/W1_D05_FND062_TIA_ANALYSIS_READ_ACTION_DISPOSITION_2026-12-21.md`.
- `docs/implementation/W1_D05_FND062_TIA_D03_PROJECT_LINK_ACTION_DISPOSITION_2026-12-29.md`.
- `docs/implementation/W1_D05_FND062_TIA_CLAIM_ASSESSMENT_ACTION_DISPOSITION_2026-12-29.md`.
- `docs/implementation/W1_D05_FND062_TIA_D03_RECEIPT_BINDING_HISTORY_ACTION_DISPOSITION_2026-12-29.md`.
- `tests/test_tia_analysis_risk_application.py`.
- `tests/test_tia_research_application_integration.py`.

No runtime, test, schema, migration, API, permission, RLS, role/grant, credential, provider, worker scheduling, deployment or production behavior is changed by this register.
