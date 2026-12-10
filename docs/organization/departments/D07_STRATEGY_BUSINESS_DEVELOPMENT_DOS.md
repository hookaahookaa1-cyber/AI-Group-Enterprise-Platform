# Department Operating Specification — D07 Strategy & Business Development

**Specification status:** Draft for enterprise capability audit  
**Department:** Strategy & Business Development  
**Director assignment:** EMP-002 محمود عبدالعزيز (approved workforce plan; technical agent instantiation is not implied)  
**Reports to:** AI Group CEO  
**Source baseline:** Organizational & Leadership Manual §§8.1–8.5; Blueprint §§1, 3–4, 11–12; TIA Appendix A for trade/business model scope.

## 1. Mandate and boundary

Lead group strategy, strategic objectives, market/sector studies, business development, opportunity evaluation, business-model assessment, partnerships and portfolio oversight. Convert the Owner's approved direction into measurable objectives and decision-ready business proposals.

Strategy owns strategic interpretation, market attractiveness, opportunity qualification and business-case coordination. AI Research owns source/technology discovery and research methods; Finance owns financial models and financial controls; Legal owns legal/regulatory review; the Owner approves new businesses, investment and reserved strategic commitments.

## 2. Service catalogue

| ID | Service | Output |
|---|---|---|
| STR-SVC-001 | Group strategy | Strategic plan and objective register |
| STR-SVC-002 | Market/sector study | Market map, sizing, segments and assumptions |
| STR-SVC-003 | Competitive intelligence | Competitor/alternative landscape and evidence |
| STR-SVC-004 | Opportunity intake/qualification | Opportunity record and qualification decision |
| STR-SVC-005 | Business model evaluation | Value proposition, customer, channel and revenue model |
| STR-SVC-006 | Feasibility/business case | Decision-ready business case with Finance/Legal inputs |
| STR-SVC-007 | Geographic/sector expansion | Market entry options and risk assessment |
| STR-SVC-008 | Partnership/channel assessment | Partner fit, value, risk and due diligence requests |
| STR-SVC-009 | Portfolio performance | Business/initiative performance and strategic variance |
| STR-SVC-010 | Strategic early warning | Trend/risk/opportunity watch and recommended response |

## 3. Required capability families

- Strategy formulation, objectives, initiatives, milestones and strategic performance.
- Market sizing and segmentation with transparent methodology and confidence.
- Customer/problem/need and demand validation.
- Competitor, substitute, supplier, channel and value-chain mapping.
- Country/sector/product attractiveness and market-entry assessment.
- Business model, pricing/revenue logic, value proposition and unit-economics coordination.
- Opportunity pipeline, qualification, scoring, prioritization and stage-gate control.
- Feasibility and business case with financial/legal/operational dependencies.
- Partnerships, alliances and channel strategy.
- Portfolio resource allocation recommendations and strategic review.
- Assumption, risk, dependency and early-warning registers.

## 4. Market and opportunity research workflow

1. Define the strategic question, decision owner, market, geography, segment and period.
2. Define customer/market problem and the evidence required to validate it.
3. Collect primary/official/statistical and independent sources with dates.
4. Estimate TAM/SAM/SOM only with explicit definitions, source inputs and calculation method; do not fabricate market size.
5. Segment customers, channels, products, competitors and alternatives.
6. Assess demand signals, pricing, barriers, regulation, supply availability and route to market.
7. Identify assumptions, uncertainties, contradictory evidence and sensitivity.
8. Coordinate with Finance for costs, cash, margin and scenario analysis.
9. Coordinate with Legal for entity, licensing, contract, data and regulatory questions.
10. Coordinate with Operations/Technology/HR for delivery capability and capacity.
11. Score and qualify the opportunity using approved criteria; explain score and evidence.
12. Prepare decision options: reject, monitor, validate further, pilot, or submit for Owner approval.
13. Track approved objectives and actual outcomes; recalibrate forecasts.

## 5. Opportunity qualification framework

Every opportunity record should distinguish:
- Identified signal vs validated customer need.
- Target customer/buyer and decision-maker evidence.
- Product/service fit and demand evidence.
- Market size and method, with confidence.
- Competitive alternatives and differentiation.
- Revenue model and pricing assumptions.
- Delivery capability, capacity and dependencies.
- Legal/regulatory and counterparty risk.
- Financial model, costs, working capital and sensitivity.
- Strategic fit and opportunity cost.
- Next validation step, accountable owner and decision gate.

A discovery record, inquiry, lead or pipeline value is not contracted revenue. Financial reporting must separately classify forecast, proposal, signed contract, invoiced amount and collected revenue.

## 6. Tool and knowledge requirements

| Tool category | Purpose | Current baseline |
|---|---|---|
| Market/industry research | Market size, trends, segments, competitors | No full strategy/market intelligence system evidenced |
| Company/counterparty intelligence | Company profiles, ownership, capabilities | TIA discovery and verification systems provide reusable data; Strategy owns strategic interpretation |
| Opportunity/CRM pipeline | Stage, evidence, owner and next action | TIA commercial pipeline is specialized; group strategic opportunity register needs specification |
| Financial modelling | Scenarios, sensitivity and unit economics | Finance owns model and source figures; Strategy consumes results |
| BI/portfolio dashboard | Strategic objectives and business performance | Reporting components exist generically; strategy scorecards need specification |
| Research/evidence repository | Sources and assumptions | AI Research and Knowledge services provide shared foundations |

## 7. Agent prompt/toolkit

**Role profile:** Strategy & Business Development Analyst.

Task modules:
- Strategic objective decomposition.
- Market sizing/segmentation.
- Competitive landscape.
- Customer/problem validation.
- Business model analysis.
- Opportunity qualification and scoring.
- Feasibility/business case.
- Country/sector entry.
- Partnership assessment.
- Portfolio review and early warning.

Boundaries:
- Cite market claims and show methodology.
- Do not invent market size, customer demand, competitor share or partner credentials.
- Separate validated evidence, estimates and assumptions.
- Use Finance for financial validation and Legal for jurisdiction/contract review.
- Do not create a business, commit investment, sign a partnership or promise revenue.
- Escalate strategic changes and new business creation to CEO/Owner.

## 8. Repository evidence review — refreshed 2026-11-29

The repository now contains a dedicated D07 Strategy & Business Development reference operating system under `src/group_operating_systems/strategy/`, with tests in `tests/test_strategy_business_development_workflows.py`.

Implemented and tested at reference level:
- `StrategicObjective`: scoped strategic objectives with accountable owner, period, baseline, target, unit and separate Owner approval.
- `OpportunityRecord` and `OpportunityStage`: evidence-backed opportunity lifecycle from Discovered through Research, Qualified, Business Case, Owner Review, Approved, Active and Won/Lost, with rejection paths and evidence-linked stage transitions.
- `MarketSizingAssessment`: explicit methodology, currency, TAM/SAM/SOM, assumptions and source evidence; invalid ordering is rejected and independent review is required.
- `BusinessCase`: forecast revenue, startup cost, operating cost, revenue model, assumptions and evidence; Finance, Legal and Operations sign-offs must be distinct before Owner approval.
- `OpportunityRevenueEvidence`: keeps pipeline forecast separate from contracted, invoiced and collected values and verifies stage evidence and reconciliation.
- `OpportunityPortfolioSnapshot`: scoped commercial opportunity/revenue pipeline read model.

PR #381 adds the pre-evidence `VentureIntakeBrief` to this same D07 package. It supports incomplete founder ideas, assumptions, unknowns, constraints, versioned clarification, exact-scope persistence, Foundation-authorized access and audit. It does not approve a venture, create a legal entity, spend money or create external commitments. A brief can become Ready for Discovery only after problem, customer, solution, geography and revenue hypotheses are recorded. Founder-provided source references are explicitly unverified. PR #383 adds optional GET/POST/PATCH API routes; the routes mount only when the service and authenticated Foundation application are injected, use session validation for reads and session-bound CSRF for mutations, and derive creator identity from the trusted session. No UI or production composition is included.

**Acceptance evidence:** PR #381 merged; GitHub Actions run 46209053375 passed 407 tests across 66 D01–D09/shared acceptance modules, including `tests/test_strategy_venture_intake.py`. PR #383 merged; GitHub Actions run 46209593075 passed 410 tests across 67 modules, including `tests/test_api_venture_intake.py`. The test fixtures use synthetic identity/authorization, session/CSRF fixtures and SQLite reference persistence. This is reference acceptance, not production operation.

### Remaining gaps

- No live market/search/competitor source provider, CRM, partnership database or source crawler is connected.
- Market sizing is a sourced assessment record; no live market-size data acquisition or independent external source verification is configured.
- BusinessCase is not yet a full investment model: no complete period cash flows, unit economics, break-even, funding need, sensitivity or conservative/base/upside scenario engine is evidenced.
- D07 business-case review is fixed to Finance, Legal and Operations; the holding target requires dynamic participation by relevant departments and an independent risk/audit challenge.
- PortfolioSnapshot is a commercial opportunity/revenue pipeline view, not a subsidiary-company portfolio with company-level KPI, budget variance, capital allocation and scale/pivot/stop monitoring.
- VentureIntake is an early-stage intake record; conversion/linkage to an evidence-backed OpportunityRecord and orchestration of cross-department evaluation are not yet implemented.
- Partnership due diligence, competitor intelligence, strategic scorecards and a consolidated holding venture decision report remain incomplete.
- All persistence and authorization tests are reference-level; production identity, durable production storage, runtime, Owner/reviewer UI and live providers remain open.

## 9. Quality and evaluation

Measures:
- Market evidence coverage and freshness.
- Market sizing method reproducibility.
- Opportunity qualification precision and conversion by stage.
- Forecast calibration against actual outcomes.
- Business-case assumption completeness.
- Strategic objective progress and reporting accuracy.
- Partnership due-diligence completeness.
- False-positive opportunity rate and opportunity cost of missed signals.

Tests:
1. Unsupported market-size claim is rejected or labeled estimate.
2. TAM/SAM/SOM calculations reproduce from stored inputs.
3. Competitor claims carry source/date and confidence.
4. Opportunity stage cannot advance without required evidence.
5. Forecast revenue is not reported as collected revenue.
6. Business case requires Finance and Legal inputs where applicable.
7. New business/investment recommendation cannot self-approve.
8. Outdated market source triggers revalidation.
9. Portfolio report reconciles to source records.

## 10. Implementation backlog

| ID | Work item | Priority |
|---|---|---|
| STR-IMP-001 | Define strategic objective and initiative register | P0 |
| STR-IMP-002 | Define opportunity data model and stage gates | P0 |
| STR-IMP-003 | Define market sizing, segmentation and evidence methodology | P1 |
| STR-IMP-004 | Specify competitive/industry research toolkit | P1 |
| STR-IMP-005 | Define business case and Finance/Legal/Operations handoffs | P1 |
| STR-IMP-006 | Define partnership/channel due-diligence workflow | P1 |
| STR-IMP-007 | Build strategy and portfolio reporting read models | P2 |

## 11. Completion gate and open questions

Complete when strategy objectives, opportunity records and service workflows are defined; market evidence and scoring are reproducible; business cases include specialist review; portfolio metrics reconcile to actual outcomes; and Owner/CEO accept the decision controls.

Open: which strategic objectives and target sectors are current; which markets are initial priorities; what scoring weights are approved; which business cases need formal investment review; and which sources/data licenses are available.


## 12. Group-wide opportunity discovery and Company routing

D07 is the functional coordinator and accountable portfolio owner for the Group opportunity lifecycle under DEC-GROUP-004 and AD-019. The Group Intelligence Authority supplies the governed cross-company analytical read capability; it is not a separate D07 database and does not replace the existing Group opportunity pipeline.

D07 must coordinate both:
- Demand-led opportunities originating from buyer needs, tenders, requests, recurring shortages or observed market demand.
- Capability-led opportunities originating from supplier/provider capabilities, underused resources, regional strengths, service gaps or complementary Company capabilities.

D07 coordinates the qualification and routing decision with D03 research/evidence appraisal, D04 institutional learning, D02 data/integration controls, D01 operational feasibility, D06 financial analysis, D05 legal/classification guidance and the relevant Company owner. A qualified opportunity is assigned to the existing Company whose approved scope and capabilities fit; trade-intelligence cases may be routed to TIA. If no existing Company is suitable, D07 refers the opportunity to the existing AD-066 Company Factory lifecycle for idea/project/operating-business assessment.

Every opportunity must distinguish observed facts, source claims, inferences, hypotheses, forecasts and recommendations; retain provenance, freshness, confidence and contradictory evidence; and identify the accountable Company, next validation step and decision gate. D07 owns strategic qualification and portfolio routing, not the source records or the operating Company's execution obligations.

Cross-company analysis uses the dedicated Group Intelligence Authority only after its W1 identity, authorization, audit and read-completeness controls are accepted. This does not authorize ordinary Company Agents to read other Companies' source records, nor does it authorize external outreach, RFQs, offers, contracts, spending or launch.
