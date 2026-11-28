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

## 8. Repository evidence review — 2026-11-28

The current repository tree was reviewed for dedicated strategy/market/opportunity operating modules. The tree includes TIA opportunity/request/commercial systems and general platform research/evaluation components, but no dedicated Strategy department system or strategy-specific test suite was identified in the inspected paths.

**Gaps:** strategic objective register, market sizing/competitive research workflow, opportunity qualification framework, business-case assembly, partnership assessment and portfolio dashboard are not evidenced as a dedicated operational department system. Reusable TIA records do not automatically provide a complete group-level strategy system.

## 8.1 Reference implementation increment — objectives, market sizing and opportunity portfolio

A D07 provider-neutral reference operating system is being prepared on branch feature/d07-strategy-business-development-os:

- **Strategic objective register:** scoped objectives with accountable owner, period, baseline, target, unit and separate Owner approval.
- **Opportunity register and stage gates:** Discovered → Research → Qualified → Business Case → Owner Review → Approved → Active → Won/Lost, with rejection paths, exact-scope evidence and accountable transition metadata.
- **Reproducible market sizing:** explicit methodology, currency, TAM/SAM/SOM, assumptions and source evidence; invalid TAM/SAM/SOM ordering is rejected.
- **Business case review:** Finance, Legal and Operations each provide a distinct review reference from three distinct authorized reviewers before the case is marked Reviewed; Owner approval is separate.
- **Revenue-stage evidence:** pipeline forecast is kept separate from contracted, invoiced and collected values. Contract/invoice/collection source evidence is verified; duplicate source records and invoices/collections above the prior stage are denied.
- **Portfolio snapshot:** reports open pipeline forecast, contracted value, invoiced value and collected value separately, without treating forecasts as realized revenue.

**Prepared but not executed:** final-batch tests cover objective approval, source-backed sizing, three-department separation of duties, business-case approval, stage-gate enforcement, exact-scope isolation and revenue-stage reconciliation. No tests are run during the build programme.

**Limits:** this is a local SQLite/reference application system. No market-data subscription, CRM, partnership database, source crawler or live commercial provider is connected. The evidence-verification and departmental-review adapters are ports/test fixtures. It does not create a company, approve an investment or commit the Group to a partnership; those decisions remain Owner-reserved. TIA remains paused.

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
