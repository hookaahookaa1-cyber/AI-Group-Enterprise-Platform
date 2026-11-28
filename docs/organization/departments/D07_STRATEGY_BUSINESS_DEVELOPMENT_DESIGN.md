# D07 Strategy & Business Development — Reference Operating System Design

## Strategic objectives
- Store scoped objectives with accountable owner, measurement unit, baseline, target and time period.
- Objective creation is Draft; activation/approval requires separate Owner approval evidence.
- Progress reporting must use evidence-backed actuals and must not infer achievement from task completion alone.

## Opportunity portfolio
- Opportunity records preserve market, geography, buyer segment, customer problem, proposed solution, source/evidence and forecast value/currency.
- Stage gates are explicit: Discovered → Research → Qualified → Business Case → Owner Review → Approved → Active → Won/Lost; rejected opportunities retain a reason.
- Every stage transition requires evidence, actor and timestamp.
- Business-case stage requires reviewed market sizing and a linked business case.
- Opportunity approval requires an Owner-approved business case and separate Owner approval for the opportunity.
- Creating a new company, operating business, investment or binding partnership remains an Owner decision.

## Market sizing
- Store methodology, currency, TAM/SAM/SOM, assumptions and evidence.
- Validate TAM >= SAM >= SOM; calculations remain reproducible from source inputs.
- Market estimates are not facts unless source evidence and methodology support them.

## Business cases
- Store forecast revenue, startup/operating costs, assumptions and evidence separately.
- Require Finance, Legal and Operations review references from three distinct authorized reviewers.
- Owner approval is a separate final gate.
- Forecast values are not contracted, invoiced or collected revenue.

## Revenue-stage evidence
- Pipeline remains a forecast on the opportunity record, not a revenue event.
- Contracted, invoiced and collected values require verified source records and evidence.
- Duplicate source records are rejected; invoiced cannot exceed contracted and collected cannot exceed invoiced.
- Portfolio read model reports each stage separately and is exact-scope.

## Deferred integrations
Market and sector data providers, CRM/partnership systems, market-data licensing, commercial source collection, strategy dashboards and integration with Finance/Legal/Operations production adapters remain unconnected. No TIA execution is resumed by this work.

## Prepared final-batch acceptance
Objective Owner approval; market-sizing evidence/order; independent review; three distinct department business-case reviews; Owner approvals; opportunity stage gates; duplicate/inconsistent revenue evidence; stage reconciliation; exact Business isolation; and pipeline-versus-realized-revenue reporting. Tests are prepared but not run until the single final enterprise batch.


## Jurisdiction context
Commercial opportunity records carry the shared Group jurisdiction context and default to Egypt (EG). An explicit cross-border opportunity must record Egypt plus the other country/countries, connection type and evidence; advancement remains blocked until review and Owner approval evidence are present.
