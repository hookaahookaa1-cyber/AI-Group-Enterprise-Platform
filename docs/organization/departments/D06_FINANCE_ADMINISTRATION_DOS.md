# Department Operating Specification — D06 Finance & Administration

**Specification status:** Draft for enterprise capability audit  
**Department:** Finance & Administration  
**Current assignment:** EMP-003 كريم منصور holds a temporary combined Finance, Administration, Legal & Governance assignment; this DOS keeps the departments functionally distinct.  
**Reports to:** AI Group CEO  
**Source baseline:** Organizational & Leadership Manual §§9.1–9.5; Blueprint §§3.1, 6, 10–12, 14–17; Architecture Master Register AD-029, AD-050, AD-059, AD-060 as applicable.

## 1. Mandate and boundary

Manage financial planning and administration for AI Group; prepare budgets and forecasts, monitor approved budgets and costs, maintain financial/administrative records, analyze resource use and provide reliable financial information to management and operating businesses.

This department must grow into a professional finance operating system. The current organizational description does not itself establish a statutory accounting system, licensed tax practice or authority to make payments.

## 2. Service catalogue

| ID | Service | Output |
|---|---|---|
| FIN-SVC-001 | Financial planning and budgeting | Budget proposal, assumptions and scenarios |
| FIN-SVC-002 | Budget monitoring and variance | Actual/committed/forecast variance report |
| FIN-SVC-003 | Expense and invoice processing | Coded, evidence-linked expense/invoice record |
| FIN-SVC-004 | Accounting and reconciliation | Journal/ledger/reconciliation evidence where entity and records exist |
| FIN-SVC-005 | Cash-flow and treasury visibility | Cash forecast, receivables/payables and liquidity report |
| FIN-SVC-006 | Cost accounting and unit economics | Cost allocation and product/project/deal economics |
| FIN-SVC-007 | Tax intelligence and calendar | Jurisdiction/entity/transaction tax profile and obligations |
| FIN-SVC-008 | Financial reporting | Management reports and, where appropriate, financial statements |
| FIN-SVC-009 | Procurement/subscription controls | Vendor, renewal, cost, approval and commitment register |
| FIN-SVC-010 | Asset and administration register | Asset/service records and utilization report |
| FIN-SVC-011 | Business/transaction financial support | Feasibility, landed-cost, margin and sensitivity analysis |
| FIN-SVC-012 | Financial control and audit support | Reconciliation exceptions, control evidence and audit pack |

## 3. Required capability families

### FIN-CAP-01 — Accounting foundation
- Accounting basis and policy, subject to entity/jurisdiction and qualified accountant review.
- Chart of accounts and account mapping.
- General ledger and journal lifecycle.
- Accounts payable/receivable and invoice/credit-note records.
- Bank/cash accounts and reconciliation.
- Period close, accruals, prepayments and adjustment controls.
- Trial balance and financial statements when legally/accounting appropriate.
- Audit trail, supporting evidence and separation of preparation/review/approval.

### FIN-CAP-02 — Budgeting and financial planning
- Annual/quarterly/initiative budgets.
- Department and business-unit budget allocation.
- Revenue, expense, cash-flow and working-capital forecasts.
- Scenario/sensitivity analysis and assumptions register.
- Budget request, review, approval and revision lifecycle.
- Actual vs committed vs forecast vs budget reporting.

### FIN-CAP-03 — Cost accounting and profitability
- Direct/indirect cost taxonomy and allocation policy.
- Product, project, customer, channel, provider and deal cost models.
- Unit economics, contribution margin and break-even analysis.
- Landed cost, freight, insurance, duty/tax and other transaction cost inputs where supported.
- Currency conversion source/time and FX sensitivity.
- Cost-to-serve, technology cost ratio and provider ROI.
- Reconciliation to actual invoices and realized outcomes.

### FIN-CAP-04 — Tax intelligence by jurisdiction
For each relevant country and tax period:
- Country, subnational jurisdiction and tax authority.
- Legal entity and tax registration status (verified; never assumed).
- Activity, industry, product/service, customer/supplier and transaction type.
- Tax type (e.g. income/profit, VAT/GST/sales, withholding, payroll, customs/excise where relevant).
- Rates, bands/brackets, thresholds, exemptions, deductions and taxable base.
- Registration, invoicing, recordkeeping, filing and payment deadlines.
- Treaty/withholding/cross-border considerations where applicable.
- Official source, provision, publication/effective date, retrieval date and last-verified date.
- Applicability assumptions, exceptions, unresolved issues and professional-review requirement.

Tax rates and brackets are not universal constants. A profile is valid only for the relevant jurisdiction, entity, transaction and effective period. A change in law triggers revalidation and versioning.

### FIN-CAP-05 — Cash, payables, receivables and procurement
- Cash position and cash forecast.
- Invoice capture, matching and approval.
- Supplier/customer balances and aging.
- Purchase request, vendor onboarding and commitment controls.
- Subscription inventory, renewal alerts and cost/usage review.
- Payment preparation and reconciliation, not autonomous payment execution.

### FIN-CAP-06 — Financial controls and reporting
- Evidence-backed transaction entry.
- Duplicate invoice/payment detection.
- Reconciliation and exception handling.
- Approval matrix and segregation of duties.
- Financial close checklist and period locks.
- Management reporting and audit support.
- Distinguish actual, forecast, estimate, commitment and proposed spend.

## 4. Standard financial task contracts

Required transaction inputs:
- Exact Group/Company/Business and legal entity scope (if applicable).
- Transaction date, currency, amount, tax treatment and counterparty.
- Document/invoice/receipt/contract references.
- Account/category, cost center/project/deal and purpose.
- Approval/commitment reference and preparer/reviewer identities.
- Source of FX rate and tax treatment, where relevant.
- Status: proposed, approved, recorded, reconciled, paid/settled only when evidenced.

Required analysis outputs:
- Period and entity scope.
- Source data and completeness.
- Actuals vs estimates/forecasts/commitments.
- Accounting/tax assumptions and method.
- Currency, rate source and conversion date.
- Calculations and formula traceability.
- Variance, sensitivity and uncertainty.
- Reconciliation status and exceptions.
- Reviewer/approver and next action.

## 5. Tax research and update workflow

1. Confirm jurisdiction, legal entity, tax registration, activity, transaction and period.
2. Identify applicable tax types and competent authority.
3. Retrieve current official legislation, regulator guidance, forms and tax authority instructions.
4. Extract rates/bands/thresholds and effective dates with exact source references.
5. Determine which facts are required to assess applicability; request missing facts.
6. Compare current and prior versions and record changes.
7. Prepare a tax obligation matrix and calendar with source and confidence.
8. Flag interpretation questions, cross-border issues and high-risk filings for qualified tax professional review.
9. Obtain human/Owner approval for any filing/payment or binding tax position.
10. Revalidate before each relevant filing period or material transaction.

Never infer that a tax bracket applies to the Group absent a verified legal/tax entity and taxpayer classification. Never submit returns or pay taxes autonomously.

## 6. Financial authority and segregation of duties

- Finance may prepare budgets, forecasts, cost analyses and commitment requests.
- Finance may record evidence-backed historical costs and reconcile source records within approved controls.
- A proposal or recorded commitment is not a payment.
- Payments, transfers, bank-account changes, tax filings, new paid subscriptions and commitments require explicit authority and applicable Owner approval.
- Preparer, reviewer, approver, payment executor and reconciler must be separated where risk/control policy requires.
- The Agent cannot approve its own prepared request.
- Financial reports must not present proposed revenue, pipeline value or discovered opportunities as contracted, invoiced or collected revenue.

## 7. Tools and integrations

| Tool category | Purpose | Current baseline |
|---|---|---|
| Finance controls ledger | Budget/commitment/cost evidence and approval lifecycle | Reference finance-control records exist |
| Accounting/ERP | General ledger, AP/AR, reconciliation, close and statutory reporting | No full accounting/ERP system evidenced |
| Budgeting/FP&A | Budgets, forecasts and scenarios | Requires specification and implementation |
| Invoice/expense capture | Evidence extraction and coding | Requires secure intake and review workflow |
| Tax/legal source registry | Country tax profiles and official updates | No jurisdiction-specific tax catalogue evidenced |
| FX/rates source | Dated currency conversion | Source/provider not selected |
| BI/reporting | Financial statements and management dashboards | Finance read models and report lineage need specification |
| Procurement/subscription registry | Vendor/renewal/usage controls | Partial shared commitment controls; full procurement lifecycle not evidenced |

## 8. Agent prompt/toolkit

**Role profile:** Finance Planning & Control Analyst.

Task modules:
- Budget creation/revision.
- Expense and invoice classification.
- Reconciliation exception detection.
- Forecast and scenario analysis.
- Cost allocation/unit economics.
- Tax jurisdiction scoping and source extraction.
- Tax obligation/calendar preparation.
- Financial report generation.
- Commercial landed-cost/margin review.

Mandatory boundaries:
- Never invent transactions, balances, invoices, tax rates, FX rates or approval evidence.
- Label actual, estimate, forecast, commitment and proposed values separately.
- Preserve calculation formulas and source data.
- Require exact jurisdiction/entity/period for tax outputs.
- Cite official tax sources and effective dates.
- Escalate statutory accounting/tax interpretation to qualified professionals.
- Do not execute payments, transfers, filings or new subscriptions.
- Respect business scope and confidential financial records.

## 9. Repository evidence review — 2026-11-28

Inspected:
- `src/group_operating_systems/finance/models.py`
- `src/group_operating_systems/finance/lifecycle.py`
- `src/group_operating_systems/finance/sqlite_repository.py`
- `tests/test_group_finance_controls.py`
- Cross-module composition in `tests/test_group_operating_systems_integration.py`.

The existing Finance module is explicitly a finance-control reference lifecycle, not a full accounting system. The tests demonstrate commitment requests requiring governed approval references, historical cost records requiring evidence, Decimal amounts and scoped/versioned persistence. Tests also assert that the finance control policy has no payment-execution or settlement method.

**Strengths:** scoped financial control records, evidence-linked cost records and governed commitment approval references exist as reference components.

**Gaps:** no inspected General Ledger, chart of accounts, double-entry journals, AP/AR, bank reconciliation, invoice workflow, period close, statutory financial statements, budget/forecast engine, cost allocation engine, tax-country profiles, tax brackets/rates source registry, tax calendar, FX data integration, payroll or procurement lifecycle. Production accounting and tax operation are not evidenced.

## 9.1 Reference implementation increment — double-entry, budgets and tax evidence

A new D06 implementation increment is being prepared on branch `feature/d06-accounting-double-entry-core`. It adds the following provider-neutral reference components:

- **Configurable chart of accounts:** scoped account records, account classes and normal sides, contra-account support, non-postable parent accounts, and exact-scope validation.
- **Double-entry journal ledger:** Decimal-only balanced journal lines, evidence references, idempotent draft creation, explicit approval-gated posting, immutable posted journals, and separately recorded exact reversals.
- **Trial-balance read model:** scoped, currency-specific period totals derived only from posted journal entries.
- **Budget planning:** versioned budget plans, cost-center/category lines, preparer submission, independent approval with Foundation approval evidence, and variance output that separates actual, approved commitments and remaining forecast.
- **Tax-rule evidence register:** jurisdiction, verified legal-entity/tax-registration references, activity, tax type, period, source provenance, publication/retrieval dates and effective dates. Draft evidence requires an independent qualified reviewer; activation requires explicit Owner approval.
- **Finance cost-center attribution:** optional cost-center reference is now preserved in finance-control record persistence to support budget variance mapping.

**Prepared but not executed:** batch acceptance cases are being added for ledger balancing, exact-scope account access, journal idempotency, immutable posting, reversal integrity, budget lifecycle/variance, and tax-source/reviewer/Owner-approval controls. In accordance with the Owner's batch-testing instruction, no tests are run during the department build programme.

**Important limits:** these are reference application and SQLite components, not a deployed statutory accounting system. No chart of accounts, accounting basis, legal entity, country tax rates, tax bands or tax obligations have been seeded. No tax calculation, filing, payment, bank connection, AP/AR, invoice OCR, payroll or bank reconciliation is claimed. Country-specific tax configuration remains blocked until the Owner confirms the relevant legal entity and jurisdiction and qualified accounting/tax review is available. No financial transaction, payment or filing is executed by these components.

## 9.2 Reference implementation increment — AP/AR invoice and settlement evidence

A jurisdiction-gated AP/AR invoice lifecycle is being prepared on branch feature/d06-finance-invoice-receivables-payables, complementing the existing double-entry ledger, budget planning and official tax-rule evidence registry:

- **Invoice capture:** structured lines, legal entity, jurisdiction, counterparty, invoice number/type, dates, currency and source document. Duplicate invoice numbers are rejected within the exact entity/counterparty/type/scope.
- **Tax calculation:** invoice approval is blocked until an active official tax rule applies to the verified legal entity, jurisdiction and issue date. The tax adapter must return a reproducible calculation reference; no tax rate is assumed or seeded.
- **Segregation of duties:** independent Finance review and separate Owner approval precede posting.
- **Ledger posting:** invoice may be marked Posted only after a verifier confirms a matching posted double-entry journal.
- **Settlement evidence:** AP/AR settlement records are accepted only after external bank/receipt evidence verification; partial and full balances are reconciled to invoice outstanding amount.
- **No payment execution:** the service records evidence of settlements after an authorized external action. It does not initiate transfers, debit cards, bank instructions or tax filings.

**Prepared but not executed:** final-batch tests cover legal entity/jurisdiction gate, active tax rule, invoice duplicate detection, review/Owner approval, posted journal linkage and partial/final settlement reconciliation. No tests are run during the build programme.

**Limits:** legal entity, tax rule and counterparty verifiers, tax calculator, ledger journal verifier and bank/receipt evidence are ports/test fixtures. No jurisdiction-specific tax rules, bank connection, accounting ERP or payment provider is activated. Statutory tax treatment remains blocked until the Owner confirms the first legal entity/jurisdiction and a qualified accountant validates the chart/basis/rules.

## 9.3 Funding & Capital Access Intelligence — shared Group capability

D06 is a financial-analysis and control participant in the Group-wide Funding & Capital Access Intelligence capability; it is not the sole owner of funding discovery. D07 coordinates funding opportunity intelligence and portfolio fit, D03 researches and validates source material, D06 assesses funding economics, cash flow, affordability, co-financing, accounting and financial obligations, D05 reviews legal eligibility and agreement obligations, and the relevant subsidiary/Business owns applicant facts and execution.

D06 must distinguish grants, technical assistance, concessional loans, credit lines, guarantees, trade finance, venture debt, equity and procurement opportunities. For a finance-sector subsidiary, it must separately assess funding for the Company itself versus facilities/guarantees intended for onward lending to customers. A facility for onward lending is not unrestricted operating cash.

Finance outputs must distinguish discovered opportunity, preliminary match, validated eligibility, application, award, executed agreement and evidenced disbursement. Pipeline or awarded amounts are not cash, revenue or available liquidity. D06 may prepare financial analysis, budgets and funding schedules, but application submission, borrowing, guarantee/security, equity issuance, contract execution, bank instructions and payments remain subject to applicable legal authority and action-specific approvals.

Canonical capability specification: `docs/architecture/FUNDING_AND_CAPITAL_ACCESS_INTELLIGENCE.md` (DEC-GROUP-013). This DOS addition is a responsibility/traceability definition only; it does not claim a live funding database, application integration, accounting capability or production operation.

## 9.4 Group-wide enterprise budget and resource control — DEC-GROUP-017

D06 Finance & Administration is the functional owner of Group-wide financial policy, enterprise and departmental budget envelopes, Business/project allocations, cost attribution, financial usage monitoring, settlement reconciliation and profitability/value analysis. This extends the existing D06 mandate; it does not create a separate department.

The reusable technical execution layer is a shared Group/Foundation capability implemented by D02 under D06 policy. It provides task-cost estimation, policy evaluation, concurrency-safe reservations, consumption metering, settlement, release, recovery and bounded resource optimization. Agents/orchestrators may execute routine work autonomously within valid approved envelopes; D06 is not a per-task approval queue.

Finance policy must support Production First: use authorized free resources and existing allocations, do not suppress useful discovery solely because profitability is not yet known, and constrain only the affected additional spend/work when limits are reached. Reprioritize, stage, optimize or use an already-approved alternative before escalating. A valid higher-level envelope may cover work without a task-specific budget. No valid authority/ceiling means no additional spend, but unrelated safe work continues.

D06 owns enterprise financial policy and consolidated economics. TIA retains trade-specific commercial semantics and deal analysis; it does not create a parallel enterprise budget engine. Internal reservations/settlements do not authorize payments, subscriptions or external commitments. Owner-reserved paid-service, billing, ceiling-increase, payment, financing and material commitment gates remain unchanged.

This is a target responsibility and integration direction, not a claim of complete implementation. Reuse existing D06 finance-control/budget components and Group usage/quota/reservation/settlement/cost-basis mechanisms. See `docs/governance/DEC-GROUP-017_FINANCE_OWNED_AUTONOMOUS_ENTERPRISE_RESOURCE_CONTROL.md`.

## 10. Quality and evaluation

Measures:
- Transaction evidence completeness.
- Reconciliation exception and unresolved balance rate.
- Budget forecast accuracy and variance detection.
- Cost allocation coverage and unit economics accuracy.
- Tax source freshness and jurisdiction applicability correctness.
- Invoice duplicate detection.
- Close timeliness and audit trail completeness.
- Unauthorized payment/filing/commitment attempts denied.
- Cost per completed financial task and financial report correction rate.

Minimum tests:
1. No journal entry without valid account, entity, date, amount and source evidence.
2. Debits and credits balance under the approved accounting model.
3. Duplicate source invoice is detected.
4. Cross-Business financial data access is denied.
5. Proposed commitment cannot be represented as paid/settled.
6. Tax lookup requires jurisdiction, entity, transaction and period.
7. Historical rate is not used for a current period without explicit applicability.
8. Tax source change triggers revalidation.
9. FX conversion preserves source, timestamp and currency pair.
10. Agent cannot execute payment, transfer or tax filing.
11. Preparer cannot self-approve where SoD applies.
12. Financial report reconciles to ledger/source records and distinguishes actuals from forecasts.

## 11. Implementation backlog

| ID | Work item | Priority |
|---|---|---|
| FIN-IMP-001 | Map existing finance control records and Foundation approval integration | P0 |
| FIN-IMP-002 | Decide accounting entity/jurisdiction assumptions before statutory design | P0 |
| FIN-IMP-003 | Specify chart of accounts, accounting basis and double-entry ledger | P1 |
| FIN-IMP-004 | Specify AP/AR, invoice capture, bank reconciliation and close | P1 |
| FIN-IMP-005 | Specify budget, forecast, cost center and variance engine | P1 |
| FIN-IMP-006 | Define tax country profiles, official source registry and effective-date model | P1 |
| FIN-IMP-007 | Define FX source, landed-cost and unit economics calculation contracts | P1 |
| FIN-IMP-008 | Define financial reporting, audit and SoD controls | P1 |
| FIN-IMP-009 | Evaluate accounting/ERP and tax tools after requirements and jurisdiction are known | P2 |\n| FIN-IMP-010 | Integrate D06 budget policy/envelopes with shared Group resource reservation, usage and settlement controls under DEC-GROUP-017 | P1 |

## 12. Completion gate

D06 is complete when the accounting scope and legal entity/jurisdiction assumptions are explicit; finance-control lifecycle is mapped and integrated; accounting/ledger and planning requirements are specified; tax profiles preserve official source/effective date/applicability; financial calculations are reproducible; segregation-of-duties and Owner approvals are enforced; and representative financial workflows pass acceptance.

## 13. Open questions

- Which legal entity and accounting jurisdiction will be used first? The project currently does not assume a registered legal entity.
- Which accounting basis and chart of accounts will be approved by a qualified accountant?
- Which currency/currencies and tax periods are relevant to the initial operating scope?
- Will a third-party accounting system be the statutory system of record, with AI Group providing analysis/control integration?
- Which tax and FX sources are authoritative and may be accessed under their terms?


## 14. Venture financial scenario model — reference increment (2026-11-29)

PR #385 adds `src/group_operating_systems/finance/venture_financial_model.py`, a deterministic D06 calculation engine that consumes explicit, user-supplied Decimal inputs and produces conservative/base/upside projections.

- Period inputs: units sold, price/unit, variable cost/unit, fixed operating cost, acquisition cost, capex and working-capital change.
- Outputs: revenue, variable cost, contribution, contribution margin, contribution/unit, acquisition cost/unit, operating cash flow and cumulative cash flow.
- Decision metrics: operating break-even units, maximum cumulative funding need, payback period and undiscounted project ROI ratio.
- Sensitivity: user-specified price, volume, variable-cost and fixed-cost shocks against the base scenario.
- Traceability: explicit assumptions and evidence references are preserved; missing evidence is flagged instead of silently assumed.

**Acceptance:** GitHub Actions run [46209952335](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46209952335) passed 417 tests, 0 failures/errors/skips, across 68 D01–D09/shared modules, including `tests/test_venture_financial_model.py`.

**Limits:** this is a pure reference calculator, not a persisted or authorized Finance workflow. It does not fetch market data, infer FX, calculate tax/VAT/customs, financing, interest, inflation or discount rates, or execute payments. It is not yet linked to D07 BusinessCase approval/review, and its ROI is not an investment recommendation. Legal entity/jurisdiction and professional review remain required before statutory use.
