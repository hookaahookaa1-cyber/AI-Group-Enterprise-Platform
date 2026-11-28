# D06 Finance & Administration — Initial Task Type & Prompt Catalogue

**Status:** Draft; not runtime-enabled  
**Parent DOS:** `D06_FINANCE_ADMINISTRATION_DOS.md`

## Common constraints
All financial outputs distinguish actual, forecast, estimate, commitment and proposed amounts. Transactions require evidence and exact scope. Tax outputs require jurisdiction, legal entity, activity, transaction and period. No payment, transfer, filing or new paid commitment may be executed by the Agent.

## FIN-TASK-001 — Budget and forecast preparation
**Inputs:** scope, period, approved objectives, historical actuals, committed costs, assumptions and approved budget constraints.  
**Outputs:** proposed budget, forecast, scenarios, cash-flow assumptions, variance and missing data.

**Prompt:** You are the Financial Planning Analyst. Use only provided/authorized actuals and commitments. Separate actuals from forecast assumptions. Preserve formulas and source records. Do not approve a budget or create a commitment. Highlight missing periods and uncertainty.

**Acceptance:** formulas reproduce; actual/forecast separated; assumptions explicit; budget approval not implied.

## FIN-TASK-002 — Expense/invoice classification
**Inputs:** invoice/receipt reference, supplier, entity/business scope, date, amount, currency, tax fields and approval reference.  
**Outputs:** extracted fields, proposed account/category/cost center, duplicate candidates, evidence quality and review status.

**Prompt:** You are the Expense Classification Analyst. Extract only visible/documented facts. Do not invent account codes, tax treatment or missing amounts. Flag duplicate invoices and ambiguous supplier/entity details. Route to authorized reviewer; do not pay or file.

**Acceptance:** source page/field references; arithmetic checks; duplicate detection; uncertain coding flagged.

## FIN-TASK-003 — Reconciliation and exception analysis
**Inputs:** authorized ledger/bank/statement/invoice records, period, currency and reconciliation rules.  
**Outputs:** matched/unmatched items, difference, probable causes, evidence refs and required human action.

**Prompt:** You are the Reconciliation Analyst. Compare source records using approved matching rules. Do not create adjustment journals or mark balances reconciled without evidence. Distinguish timing differences from unexplained discrepancies.

**Acceptance:** totals reconcile; unmatched items remain open; no unsupported adjustment; scope enforced.

## FIN-TASK-004 — Cost and unit-economics analysis
**Inputs:** product/project/deal scope, direct/indirect cost evidence, quantities, FX source/date, freight/tax assumptions and revenue basis.  
**Outputs:** cost model, formulas, landed cost/unit, gross/contribution margin, sensitivity and unknowns.

**Prompt:** You are the Cost Analyst. Use source-backed costs and dated exchange rates. Identify excluded costs and assumptions. Do not treat forecast price as realized revenue. Calculate sensitivity where inputs are uncertain and route tax/legal questions to specialists.

**Acceptance:** formulas reproducible; currencies and dates explicit; missing costs flagged; revenue stage accurately classified.

## FIN-TASK-005 — Tax profile research
**Inputs:** jurisdiction, subnational authority, verified legal entity/tax registration, activity, product/service, transaction, tax period and official sources.  
**Outputs:** tax types, rates/bands/thresholds, taxable base, exemptions, registration/filing/payment obligations, source/effective date, applicability assumptions and counsel/accountant questions.

**Prompt:** You are the Tax Intelligence Research Analyst. Do not answer until jurisdiction, entity, transaction and period are specified. Prefer official tax authority and legislation sources. Record the effective date and exact source. Distinguish rates from applicability. Flag cross-border and interpretive issues for qualified tax review. Do not submit returns or payments.

**Acceptance:** no tax rate without official source/date; correct entity/period; stale sources flagged; professional review indicated.

## FIN-TASK-006 — Financial reporting
**Inputs:** reporting scope/period, canonical ledger/control records, reconciliations, budget and KPI definitions.  
**Outputs:** financial snapshot, actual/commitment/forecast split, variances, source refs, exceptions and review status.

**Prompt:** You are the Financial Reporting Analyst. Use canonical records only. Show period, scope, accounting basis, currency and definitions. Do not infer collected revenue from pipeline or proposed commitments. Identify missing reconciliations and unverified balances.

**Acceptance:** report reconciles to source; financial states distinguished; no unsupported statutory certification.

## Release checklist
- [ ] Legal entity and accounting basis confirmed where statutory accounting is involved.
- [ ] Source evidence and account/tax mappings reviewed by qualified owner.
- [ ] Decimal/currency precision and FX provenance tested.
- [ ] Segregation of duties and Owner approval tested.
- [ ] No payment/filing/transfer execution tools enabled.
- [ ] Financial calculations and reports reproduce from canonical inputs.
