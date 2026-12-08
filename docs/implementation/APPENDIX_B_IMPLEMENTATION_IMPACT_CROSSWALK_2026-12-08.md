# Appendix B — Current-Main Implementation Impact & Crosswalk

**Assessment date:** 8 December 2026  
**Repository:** `hookaahookaa1-cyber/AI-Group-Enterprise-Platform`  
**Assessed branch:** `main`  
**Assessed commit:** `de4854b05d941a0812ca351fca0e47256a5af0ac`  
**Related proposal:** PR #1080 — `docs/vision/APPENDIX_B_GROUP_INTELLIGENCE_AND_OPPORTUNITY_CREATION.md`  
**Related existing work:** W0 source register; W1 Issue #521; TIA commercial Issue #1053  
**Status:** Internal implementation assessment; no architecture, permission, phase-gate or production approval is created by this document.

---

## 1. Executive disposition

Appendix B describes a strategic capability already substantially represented in approved architecture. It is not a reason to create another engine, department, register, master-data store or implementation phase.

The current repository has meaningful reusable foundations:

- DEC-GROUP-004 is approved and assigns the central Group Intelligence Authority and Group-wide Opportunity Intelligence & Synergy capability.
- D07 already owns a typed Group opportunity lifecycle, a scoped repository, evidence-gated transitions, business-case and market-sizing records, and revenue-stage evidence.
- D03 Research, D04 Knowledge, D05 Legal/Governance, D06 Finance and D02 Technology have existing domain responsibilities and reference operating systems.
- TIA already has demand-led request, discovery, counterparty, evidence, verification, offer and commercial-analysis foundations.
- The approved Group/TIA Vision Baseline already recognizes demand-led and capability-led commerce as complementary modes.

However, the most important end-to-end capability is **not implemented and accepted**: a dedicated Group Intelligence principal with purpose-bound, full-detail cross-company read access, complete-enumeration behavior, attributable audit and a governed feed into D07. W0 explicitly records that this path was not found. W1 remains OPEN / BLOCKING W2.

TIA capability-led intake and its product/service and counterparty-capability commercial structures are also not implemented in the inspected code; these gaps are already tracked by Issue #1053 and must remain sequenced after W7 for TIA production integration. Existing demand-led discovery is request-bound and its ingestion service explicitly does not search the web by itself.

No code change or runtime permission change is recommended before the relevant W1 contracts and gates are accepted. Documentation reconciliation, source-to-code mapping, test design and issue coordination can proceed now without blocking W0/W1.

## 2. Current repository and proposal status

- Current `main`: `de4854b05d941a0812ca351fca0e47256a5af0ac` (8 December 2026).
- W0: **ACTIVE / NOT CLOSED**.
- W1: **OPEN / BLOCKING W2**; Issue #521 is the shared Foundation workstream.
- W2–W7: not accepted; W2 blocked on W1.
- TIA production integration: remains after accepted W7.
- Issue #1053: open, Backlog; tracks Product/Service, counterparty capability, capability-led intake and commercial transaction/relationship/remuneration structure.
- PR #1080: open and unmerged; Appendix B is **proposed for Owner confirmation**, not an approved replacement for existing decisions. Its source snapshot cites main `8e09ac024dac8903de5510201366abc8631bd7c0`; current main has advanced to `de4854b05d941a0812ca351fca0e47256a5af0ac`. The branch is an ancestor of current main and the proposal remains a documentation-only PR. Do not treat its content as merged or approved.

The controlling phase status is recorded in `docs/implementation/PHASE_TRACKER.md`; the sequence and W0/W1 responsibilities are in `docs/implementation/MASTER_EXECUTION_PLAN.md`.

## 3. Status vocabulary

- **Approved design:** an approved decision or source specification defines the requirement.
- **Implemented and tested (reference):** executable code and named tests exist. This does not imply production integration or operational acceptance.
- **Implemented; test evidence not independently refreshed in this assessment:** code and test paths exist, but this assessment did not execute the tests.
- **Partial:** a reusable slice exists, but material workflow, source, integration, security or acceptance gaps remain.
- **Planned / documented only:** design or issue exists, but the required runtime capability was not found.
- **Not designed / unresolved:** no accepted contract or accountable policy was found; do not invent one.

No test suite was executed as part of this documentation-only assessment. Current CI evidence is cited only where the repository tracker records it.

## 4. Capability impact assessment

| Appendix B capability | Approved design / owner | Current implementation evidence | Status and material gap | Existing tests / evidence | Phase |
|---|---|---|---|---|---|
| Group Intelligence Authority and cross-company analytical read | DEC-GROUP-004; D02 technical enforcement; D07 business owner | W0 §3 states ordinary stores are Company/Business scoped and no dedicated cross-company full-detail authorization path was found. | **Approved design; not implemented/accepted.** No dedicated principal, purpose/task-bound cross-company read service or complete read path is evidenced. | W0 source register §§3–5; W1 Issue #521; EC-05/D02 source maps and tests. | W0 design/reconciliation; W1 implementation and acceptance. |
| Purpose, scope, classification and permitted-use controls | DEC-GROUP-004; DEC-TIA-DATA-001; D05/D02 | Exact-scope service patterns and classifications exist in several domains; no accepted Group Intelligence principal contract/runtime. | **Partial.** Existing ordinary scope controls must remain; the narrow exception is not active. Classification and permitted use for every Group Intelligence source domain remain to be completed. | `tests/test_scoped_access_control.py`, `tests/test_access_control_module_boundary.py`, `tests/test_evidence_registry.py`; W0 register. | W0/W1. |
| Provenance, evidence, claim verification and contradiction handling | DEC-TIA-DATA-001; AD-018/036/038; D03; TIA evidence | `src/tia/evidence/models.py` defines source-linked EvidenceItem and ClaimAssessment; `src/group_foundation/evidence.py` provides evidence registry/content-store boundaries; Research models source/evidence/finding/report records. | **Partial, implemented reference slices.** Evidence and claim classification exist, but a unified cross-domain lineage, version/supersession and source-specific freshness contract is not demonstrated end-to-end. | `tests/test_tia_evidence.py`, `tests/test_evidence_registry.py`, `tests/test_research_intelligence_workflows.py`, `tests/test_evidence_record_schema_migrations.py`. | Existing W0/W1 contracts; extend in W2/W3 only after shared gates. |
| Normalize, deduplicate and resolve companies/counterparties | DEC-GROUP-005; AD-021/022; TIA counterparty ownership | TIA company/counterparty model and SQLite repository; discovery candidate duplicate suppression. | **Partial.** TIA candidate deduplication and scoped counterparty identity exist; no cross-company relationship resolution/identity service is proven. No duplicate counterparty master may be added. | `tests/test_tia_counterparties.py`, `tests/test_tia_counterparty_repository_migrations.py`, `tests/test_tia_discovery.py`. | W0 source mapping; existing TIA slices after W7 where needed. |
| Relationship and capability intelligence | DEC-GROUP-004/005; D07; D03; D02; relevant business data owners | Counterparty roles, product requirements, supplier offers, research records and D07 opportunity fields exist. | **Partial / major gap.** No typed counterparty capability/service-coverage profile or evidence-backed cross-company relationship network was found. Existing logistics-provider role is not proof of fleet, warehouse, stock or capacity. | TIA counterparty/discovery tests; W0 §§6.1–6.3; Issue #1053. | Design now; TIA commercial implementation after W7. |
| Demand-led opportunity discovery | Group/TIA Vision Baseline; D07; TIA request/discovery workflow | `src/tia/discovery/ingestion.py` requires a `TradeRequest` in `IN_DISCOVERY`; `tests/test_tia_discovery.py` covers ingestion and deduplication. | **Implemented reference workflow, partial as a market capability.** It ingests provider results but explicitly does not search the web by itself; live source/provider coverage and production integration are not established. | `tests/test_tia_discovery.py`, `tests/test_tia_discovery_tool_adapter.py`; W0 source register. | TIA integration after W7. |
| D07 Group opportunity register and lifecycle | DEC-GROUP-004; AD-019; D07 | `src/group_operating_systems/strategy/models.py` defines `OpportunityRecord`; `service.py` enforces trusted context, permission and verified evidence; `repository.py` stores scoped records. | **Implemented and tested as a reference capability.** It is the canonical Group opportunity pipeline and must be reused. It is not currently fed by a proven Group Intelligence cross-company workflow. | `tests/test_strategy_business_development_workflows.py`; W0 source register §§1, 6. | D07 P0 in W3 after W2; cross-department feed in W5 after W4. |
| Capability-led opportunity intake (no buyer request required) | Group/TIA Vision Baseline; Appendix B; D07; Issue #1053 | No capability-led intake aggregate was found. TIA discovery requires a TradeRequest; D07 OpportunityRecord currently requires customer problem and target buyer segment fields. | **Planned / not implemented.** The existing opportunity record may need a bounded, backward-compatible origin/mode extension or intake contract after ownership and field semantics are approved; do not invent a buyer request. | Issue #1053; `tests/test_strategy_business_development_workflows.py`, `tests/test_tia_discovery.py` cover adjacent but not capability-led behavior. | Design in parallel; implement in TIA integration after W7. |
| Hybrid/multi-party opportunity combinations | DEC-GROUP-004; D07; D01/D05/D06; TIA | D07 case/opportunity and TIA request/offer structures exist separately. | **Planned / not demonstrated.** No end-to-end multi-party or multi-capability synthesis and routing to one qualified case was found. | No dedicated acceptance test found; future tests must reuse D07 and source records. | W5 scenario design; advanced implementation after W7 / later bounded increment. |
| Opportunity qualification and business case | D07; D06; D05; D01 | D07 has market-sizing, business-case, review and opportunity stage gates; stage transitions require evidence and actors/timestamps; approved/active/won require Owner approval evidence. | **Implemented reference workflow; partial for Appendix B.** Cross-company source aggregation, capability feasibility, total-cost coverage and legal/operational integration are not proven end-to-end. | `tests/test_strategy_business_development_workflows.py`; D07 design; W0 source register. | W3 D07 P0; W5 cross-department scenario. |
| Cost, revenue, margin, cash and realized benefit | D06; AD-050; D07 | D06 finance-control/budget/cost records and D07 business-case/revenue evidence exist. | **Partial.** Reference cost and case calculations exist, but full landed-cost coverage, production finance integration and end-to-end realized outcomes are not proven. Forecast/pipeline is not revenue. | Finance and strategy workflow tests; D06 DOS; W0 source register. | W3/W5; TIA commercial analysis after W7. |
| Legal, regulatory and operational feasibility | D05; D01; D07; TIA | D05 entity/contract/obligation reference workflows and D01 operational task/capacity-related records exist. | **Partial.** Legal workflow is evidence/approval metadata, not legal advice or registry integration. No automated legal/regulatory conclusion or verified Group asset availability is implied. | D05 and D01 workflow tests; `tests/test_tia_verification.py`; D05 design. | W3/W5; TIA product-specific workflows after W7. |
| Information freshness, quote validity and refresh | D03/D04/D05/D06 with D02 implementation; TIA offer owner | W0/README record timestamps and manually assigned OUTDATED states but no common freshness evaluator or offer-expiry enforcement. | **Planned / unresolved policy and implementation.** Must define field/source/decision-specific policy and ownership first; no universal TTL or confidence threshold. | W0 and README current gap statements; no complete evaluator test identified. | Policy/design in parallel; implementation in relevant W3/W5 or TIA increment after dependencies. |
| Learning from actual outcomes | D04; D03; D07; D06; TIA transaction owners | D07 revenue evidence and TIA offers/analysis records provide partial outcome inputs; D04 Knowledge stores curated records/lessons. | **Partial.** Full trace from quote → negotiation → price → fulfillment/quality/delay/claim → cost/revenue/commission → versioned learning and future recommendation is not demonstrated. | `tests/test_group_knowledge.py`, `tests/test_research_intelligence_workflows.py`, `tests/test_strategy_business_development_workflows.py`; no complete end-to-end learning test found. | Design in parallel; W5 scenarios; deeper learning after actual TIA operations. |
| CEO orchestration and Owner recommendation | DEC-GROUP-004; DEC-GROUP-007; D01/D07 | Task/workforce, department services and opportunity/business-case records exist as reference components. | **Partial / acceptance gap.** No CEO end-to-end scenario was found that retrieves authorized cross-company detail, synthesizes an opportunity, obtains missing checks and submits a qualified Owner recommendation while preserving each stage distinction. | Existing cross-department scenarios and D07 tests are adjacent; no Appendix B CEO acceptance test found. | W5 scenario design; W7 enterprise acceptance. |
| Controlled commercial execution | DEC-GROUP-004; D05/D06; TIA approvals | TIA workflows and Group approval/authority controls exist; Appendix B preserves action-specific approvals. | **Approved boundary; no blanket action authority.** Research does not authorize external contact, RFQ, offer, contract, procurement, payment or commitment. | Approval linkage and TIA workflow tests; Owner authority decisions. | Preserve throughout; TIA integration after W7. |

## 5. Requirement-to-code crosswalk and acceptance plan

### 5.1 W0 — current implementation work (non-blocking documentation and reconciliation)

| Requirement | Existing component / source | Bounded work now | Acceptance / test evidence |
|---|---|---|---|
| Source ownership and source-of-record mapping | `docs/implementation/W0_GROUP_INTELLIGENCE_DATA_DOMAIN_AND_SOURCE_REGISTER.md`; `docs/governance/TIA_DATA_DOMAIN_OWNERSHIP_REGISTER.md`; DEC-TIA-DATA-001 | Keep the register authoritative; reconcile all Group/TIA source domains, owner/steward/custodian, classification and read/list method. Do not invent assignments where the register says OPEN. | Every domain classified Present/Partial/Absent/Unknown with exact model, repository, service, source owner and tests. |
| Opportunity evidence lineage | D07 Strategy service/repository; TIA Evidence; Foundation Evidence; D03 Research | Complete source-to-record map from request/capability signal through evidence, candidate, opportunity, business case and outcome. | Every material field has source/evidence reference, scope and status; negative cases cover missing, conflicting, stale and wrong-scope evidence. |
| Current gate and dependency traceability | `MASTER_EXECUTION_PLAN.md`; `PHASE_TRACKER.md`; Issue #521; Issue #1053 | Keep W0/W1 active/open and TIA-after-W7; cross-reference Appendix B proposal without changing acceptance gates. | Tracker and issues agree; no phase marked accepted without its gate evidence. |
| Test coverage inventory | Existing tests listed in §4 | Map existing tests to requirements and label absent end-to-end coverage explicitly. | No claim of test pass without a current run ID and exact tested SHA. |

### 5.2 W1 — required before any Group Intelligence runtime access

| Requirement | Existing component / source | Required change | Dependencies | Acceptance tests |
|---|---|---|---|---|
| Dedicated Group Intelligence principal | DEC-GROUP-004; Foundation identity/workload contracts; Issue #521 | Define stable principal/role and purpose-bound task envelope; no ordinary Company Agent reuse or permission widening. | W1 identity and authorization contracts; D05/D02 exact policy mapping. | Valid principal accepted; ordinary Company Agent cross-company access denied; revoked/wrong-role/wrong-purpose principal denied. |
| Full-detail cross-company read | Existing TIA, Strategy, Research, Knowledge, Finance and Foundation source services | Add narrowly scoped read composition through existing service/repository boundaries; retrieve underlying records only for approved purpose and permitted classification. | Dedicated principal; source owners; classification; DEC-TIA-DATA-001 lifecycle; W1 audit and read completeness. | Read two or more company scopes; prove underlying detail, not only aggregates; wrong company/business, unrelated purpose and restricted records denied. |
| Complete enumeration and UNKNOWN semantics | D02 read/audit contract; Foundation source APIs; W1 GAP-06/GAP-07 | Prove bounded result completeness and explicit incomplete/unknown state; do not treat truncated lists as complete. | Source-specific pagination/snapshot contracts; D05 producer/action coverage; W1 audit design. | More-than-page-limit dataset; concurrent mutation; truncation; unavailable source; duplicate/conflicting page; deterministic complete result or explicit UNKNOWN. |
| Audit of search/read/evidence retrieval/derived opportunity | Foundation audit/outbox; DEC-GROUP-004; Issue #521 | Append attributable, payload-minimized event with principal, purpose/task, target scope, source refs, time, result/completeness and correlation. | Accepted D02 event-class contract, durable outbox/witness and failure semantics. | Success and denial audited; audit append failure fails safely/records UNKNOWN as contract requires; no raw confidential payload or secret in event. |
| No source mutation or external side effect | DEC-GROUP-004; existing authorization and tool-broker boundaries | Keep Group Intelligence role read/analysis only; do not add source-write or outreach permissions. | W1 exact role/action schedule. | Attempted write, external contact, RFQ, offer, spend, contract or payment is denied before side effect. |

### 5.3 W2–W5 — existing Group roadmap, not a new phase

| Requirement | Existing owner/component | Required change | Dependencies | Acceptance tests |
|---|---|---|---|---|
| Shared evidence and relationship retrieval contracts | D02 + D03/D04; Group Core; DEC-GROUP-005 | Compose reusable, versioned source/evidence/relationship reads; preserve source ownership and ambiguity. | W1 accepted; W2 shared services. | Duplicate identity, aliases, conflicting relationships, stale source, version supersession and exact-scope behavior. |
| D07 opportunity signal-to-case handoff | D07 Strategy `OpportunityRecord`/service/repository | Define a governed intake adapter into the existing D07 register; support origin mode (demand/capability/hybrid) only after field semantics are approved; preserve evidence gate and Owner stages. | W1 principal/read contract; W2 task/handoff; W3 D07 P0. | Demand-led and capability-led candidates create Discovered cases with verified source/evidence; no fake buyer request; duplicate and wrong-scope handoff denied. |
| Department analysis and business-case assembly | D03/D04/D05/D06/D01 + D07 | Use existing department services for source quality, learning, legal constraints, costs and operational feasibility. | W2 shared execution; W3 departmental P0. | One opportunity case receives independently attributable departmental reviews; assumptions and unknowns remain visible. |
| Cross-company CEO workflow | CEO/Group Orchestrator + D07 | Orchestrate research, verification, missing-data requests, comparison and Owner recommendation without a new CEO agent. | W3 capabilities; W4 Company Factory where applicable; W5 scenarios. | End-to-end scenario in §7 with audit and approval checks. |

### 5.4 TIA commercial completion after W7

Issue #1053 remains the existing work item. Do not duplicate it or implement these as W0/W1 runtime dependencies.

| Requirement | Existing TIA component / issue #1053 package | Required change | Acceptance tests |
|---|---|---|---|
| Canonical Product/Service reference capability | TIA TradeRequest/ProductRequirements and OfferQualitySpec; AD-023/024/056/057 | Stable identity, taxonomy/version, aliases, forms/grades/intended use, specification revisions and evidence links. Reuse existing ownership; do not duplicate company/product masters. | Multi-product, specification revision, alias, UOM, grade/intended-use, source lineage and migration tests. |
| Counterparty capability/service coverage | TIA CounterpartyProfile and CounterpartyRole | Typed capability/service profile, geographic coverage, operational limits, evidence state and field-specific freshness. | Role vs capability distinction; multiple capabilities per counterparty; stale/contradictory claims; exact scope; no availability inference. |
| Capability-led intake | TIA discovery + D07 opportunity pipeline | Intake from a capability, resource or market signal without a TradeRequest/buyer request; route into common D07 pipeline. | Capability-only start; no fabricated buyer; search for demand/partners; later convert to demand-led only when verified demand is obtained. |
| Hybrid multi-party proposition | D07 opportunity + TIA product/service, counterparty and offer records | Link several counterparties, capabilities and service legs to one opportunity case using references, not duplicated masters. | Multi-party and multi-product combinations, alternative options, dependency failures and provenance. |
| Commercial relationship/transaction/rights/remuneration | Issue #1053 package 4; D05 legal records; D06 finance records | Keep transaction type, relationship type, TIA role, contractual rights, payer, remuneration basis/trigger/timing/expenses/conflicts as separate evidence-backed records. | No inferred commission/agency right; no principal-trading activation; contractual source and approval gates verified. |
| Actual outcomes and learning | TIA offers/analysis/reporting + D06 + D04 + D07 revenue evidence | Link quotes, negotiations, final prices, fulfillment, delivery, quality, delays, claims, costs, revenue and commissions to immutable source records and curated learning. | Outcome source, context, observation count, contrary evidence, version and non-destructive history; no single-event universal rating. |

## 6. Roadmap integration decision

1. **Current W0:** finish source/domain/read-path, data owner and test traceability. The current W0 register already contains much of this work; extend it only where evidence is missing. No runtime access change.
2. **Current W1:** continue Issue #521 shared persistence, identity, audit/witness/outbox and recovery. Group Intelligence principal, exact purpose/scope, full-detail source reads, complete enumeration and audit are W1 dependencies. Do not start cross-company runtime access before the W1 contracts and acceptance.
3. **Parallel preparation:** complete field-level contracts, source maps, test plans and Issue #1053 package ordering. This work can proceed without runtime permissions, live providers or confidential data transfers.
4. **W2–W5:** consume accepted W1 controls; deliver shared services, D07/D03/D04/D05/D06 P0 capabilities, then cross-department/CEO acceptance through existing W5 scenarios.
5. **W6–W7:** prove operations, security, recovery and Group acceptance, including Group Intelligence acceptance criteria.
6. **After W7:** resume TIA integration and Issue #1053 commercial-domain implementation. TIA consumes Group Intelligence contracts; it must not build an independent Group opportunity engine.
7. **Later measured increments:** advanced multi-party synthesis, optimization and outcome-learning depth follow real source coverage and transaction outcomes. No new phase is created.

## 7. CEO end-to-end functional acceptance scenario

**Scenario:** A Group company has an evidenced logistics capability on a defined corridor; another Group company holds a separate, authorized record of a customer shipment need; an external logistics participant has a published service capability that may complete a missing leg. Supporting evidence is distributed across D01 Operations, D03 Research, D04 Knowledge, D06 Finance and the source companies' records.

This is a test fixture scenario only. It must use deterministic synthetic records and fake adapters; it does not assert that the Group currently owns a warehouse, vehicle, vessel, stock or available capacity.

### Setup and evidence

- Company A has a source-owned capability record describing a service corridor, permitted operating limits and a dated capacity observation. The source record identifies its owner, custodian, evidence, scope and verification status.
- Company B has a source-owned shipment/service need with geography, timing, quantity, handling requirements and a named business owner. Its access classification permits this exact Group Intelligence purpose.
- D03 has a public/approved market-source evidence item for a potential complementary provider; it is a claim until verified.
- D04 has a versioned lesson about prior service reliability, with sample size and time context.
- D06 has sourced cost inputs and currency basis; missing cost items remain unknown.
- D05 has a jurisdiction/contract review requirement, not an invented legal conclusion.
- D01 validates operational handoffs and actual dated availability with the responsible businesses.

### Expected CEO behavior

1. Receive the commercial objective and create a traceable Group task/opportunity-analysis context.
2. Assign research, operational, legal and financial work to the existing responsible departments.
3. Authenticate through the dedicated Group Intelligence principal and retrieve only the underlying records permitted for this purpose across the two Group companies.
4. Record source references, originating owners, timestamps, versions, classification, permitted use, verification status and audit correlation for every retrieved item.
5. Distinguish verified capability, observed need, unverified external provider claim, inference and hypothesis. Do not claim capacity or availability from location or movement alone.
6. Identify a possible multi-party service combination and explain why the parties/capabilities fit; retain alternative combinations.
7. Request missing verification from the relevant internal owner. Any external request is prepared only through the authorized TIA workflow and remains approval-gated.
8. Ask D06 for sourced total cost/revenue/margin scenarios; expose unknown inputs and sensitivity rather than fabricate values.
9. Ask D05/D01 for legal and operational review; retain unresolved issues as blockers or conditions.
10. Create a Discovered opportunity in the existing D07 register with evidence, origin mode, parties, capabilities, assumptions, risks, missing data, responsible owner and next action.
11. Advance only when stage evidence and independent reviews satisfy the existing D07 rules. Submit the qualified business case to the Owner.
12. Do not contact counterparties, issue an RFQ/offer, sign, order, spend or commit without the applicable approval.
13. If later pursued, capture actual quote, negotiation, delivery, quality, delay, claim, cost and revenue outcomes as source-linked records for D04 learning.

### Required stage distinction

The CEO must explicitly label each result as one of:

- **Discovered opportunity:** a sourced signal/candidate in D07, not yet validated.
- **Generated hypothesis:** a possible demand/capability combination with explicit assumptions and unknowns.
- **Validated opportunity:** evidence and required legal/operational/commercial checks satisfy qualification criteria.
- **Approved business case:** reviewed business case and separate Owner approval recorded.
- **Authorized commercial action:** the specific external action has its own valid authority/approval.
- **Completed transaction:** source-backed fulfillment and financial/quality outcomes recorded.

### Negative acceptance cases

- Ordinary Company Agent attempts to read the other Company's restricted source: denied and audited.
- Group Intelligence request has no valid purpose/task or classification: denied.
- Result enumeration is truncated or source unavailable: report incomplete/UNKNOWN, never “no records”.
- Capacity evidence is stale or only indicates location/movement: do not claim availability.
- Evidence conflicts or counterparty identity is ambiguous: retain conflict; request verification.
- Price, tax, duty, freight, capacity or legal eligibility is absent: leave unknown; no invented calculation/conclusion.
- CEO attempts external communication, RFQ, offer, contract, payment or commitment without approval: denied before side effect.
- A single completed transaction is used to generalize a universal provider rating: rejected.

## 8. Acceptance and test inventory

Existing relevant reference test modules:

- Group strategy/opportunity: `tests/test_strategy_business_development_workflows.py`.
- Research/source evidence: `tests/test_research_intelligence_workflows.py`, `tests/test_model_research_sources.py`.
- Knowledge: `tests/test_group_knowledge.py`, `tests/test_knowledge_learning_management.py`.
- Foundation evidence: `tests/test_evidence_registry.py`, `tests/test_filesystem_evidence_store.py`, `tests/test_evidence_record_schema_migrations.py`.
- TIA evidence/verification: `tests/test_tia_evidence.py`, `tests/test_tia_verification.py`.
- TIA counterparties/discovery: `tests/test_tia_counterparties.py`, `tests/test_tia_counterparty_repository_migrations.py`, `tests/test_tia_discovery.py`, `tests/test_tia_discovery_tool_adapter.py`.
- Access boundaries: `tests/test_scoped_access_control.py`, `tests/test_access_control_module_boundary.py`.

These tests prove only the behavior each module actually covers. They do not establish a Group Intelligence principal, cross-company read integration, capability-led intake, full multi-party synthesis or the CEO scenario. Add those acceptance tests in their owning phases after the dependencies are available.

## 9. Risks and unresolved items

1. **W1 remains the hard dependency.** Cross-company full-detail read cannot safely be enabled before dedicated identity, purpose binding, classification, complete enumeration and durable audit are accepted.
2. **Source classification and data ownership are not universally closed.** Use current registers and leave unresolved fields OPEN; do not invent classifications, retention periods, TTLs or individual permissions.
3. **D07 opportunity record has a demand-shaped schema.** Capability-led origin and optional buyer/need fields require a backward-compatible design under D07/TIA ownership; this is not permission to add a second pipeline.
4. **No common freshness policy was found.** D03/D04/D05/D06 and TIA business owner must define field/source/decision-specific rules before technical enforcement.
5. **Physical availability is evidence-sensitive.** Vehicle, vessel, warehouse, inventory and production-line availability require dated operational evidence from the responsible owner.
6. **TIA commercial rights and remuneration are not inferable.** Agency, brokerage, commission, principal trading and contractual rights require explicit source and approval.
7. **External source/provider operation is not proven by adapter code.** Provider selection, terms, privacy, data transfer, cost and live reliability remain governed and approval-gated.
8. **No current test execution was performed for this assessment.** Use exact-head CI evidence only; this document is not a test report or acceptance certificate.

## 10. Execution disposition

- Reuse DEC-GROUP-004, DEC-GROUP-005, DEC-TIA-DATA-001, D07 Strategy, D03 Research, D04 Knowledge, D02 access/audit, D05 governance and D06 finance.
- Keep the current W0/W1 work and Issue #521 moving.
- Keep Issue #1053 as the TIA commercial completion work item and sequence its runtime packages after W7.
- Keep PR #1080 open for its proposed Appendix B/Owner confirmation status; do not merge or treat it as approved by this assessment.
- Do not create a new architecture ID, department, standalone engine, parallel opportunity register or duplicate master.
- Do not change permissions, production behavior, provider activation, external communications or commercial authority through this documentation increment.

**Conclusion:** AI Group already has the approved authority, departmental ownership model, D07 opportunity lifecycle and several evidence-backed commercial/reference systems. What is missing is the governed cross-company intelligence runtime and the integrated capability-led/commercial outcome pathways. Complete the shared trust and data foundation first, then connect the existing Group opportunity pipeline and TIA workflows in the already approved order.
