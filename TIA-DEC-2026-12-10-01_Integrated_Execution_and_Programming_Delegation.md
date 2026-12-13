# TIA-DEC-2026-12-10-01 — Integrated Execution and Programming Delegation

**Decision date:** 10 December 2026  
**Status:** Owner-approved direction, as recorded in the supplied project decision.  
**Authority:** Owner / Chairman.  
**Delegated role:** ChatGPT — TIA Technical & Programming Lead, within the limits below.

This repository record preserves the operating rules of the Owner-supplied decision. It does not broaden the delegation or override higher policy. The original decision remains the authoritative source if any wording differs.

## Integrated Work Packages

TIA uses Integrated Work Packages rather than fragmented micro-deliveries. Related models, logic, services, interfaces, integrations, tests and documentation that deliver one operational outcome are grouped together. Run focused tests during development; at package completion run package and integrated acceptance; before merge/release run relevant integration, regression, security and continuity checks. A package is not complete merely because code was written: record actual results, evidence and open defects.

The four approved delivery packages are:

1. **Request & Configuration:** Import / Export / Cross Trade; distinct origin, supplier, buyer, destination and transit countries; product, quantity, specification, ports and parties; progressive completion; selectable analyses; completeness and missing-data states.
2. **Operational Analysis Engine:** shipping feasibility, landed cost, profitability, licensing/compliance, customs/import/export, freight/insurance and tax analysis. Each unit declares inputs, dependencies, state, sources, assumptions and resumability.
3. **Orchestration & Commercial Reporting:** coordinate independent analyses, manage dependencies/state, consolidate a commercial report, expose missing inputs and decision impact, and resume without unnecessary repetition.
4. **Integration & Operational Acceptance:** integrate request, engine, orchestration and reporting; permissions, review/approvals, decision/change/audit records, error/retry/idempotency, and relevant operational/recovery acceptance.

These packages do not authorize duplicate systems or databases. Reuse approved components and systems of record.

## Independent analyses and pilot acceptance

The seven operational analyses are optional independent units. Missing inputs must not prevent request creation or basic commercial discovery. Each unit must perform supported work, label partial results and assumptions, suspend only unsupported calculations, preserve source/date/verification/confidence, avoid invented prices/fees/tax/customs/freight/approvals, and resume when data arrives.

Unified pilot scenarios:
- **Crude Fish Oil — Cross Trade:** buyer in China; supply targets Peru, Morocco and Mauritania; destination Shenzhen or Shanghai. Keep supplier country, origin and destination distinct; do not assume transit through Egypt.
- **Egyptian Coal — Export:** Egyptian supplier; destination/markets and specifications initially incomplete. Continue market and buyer discovery while dependent analyses await data.
- **Polish Apples — Import:** Egyptian importer; suppliers in Poland; progressively complete variety, grade, packaging, season and quantity.

Acceptance includes missing purchase price, freight price, HS code, FX, tax data, selling price and quantity. Continue supported work, expose missing data, never fabricate, and resume after completion.

## Delegated technical authority

Within approved scope, objectives, architecture and policies, the technical lead may inspect the repository and tests; choose detailed technical designs; make routine programming/refactoring/repair decisions; define integrated packages and acceptance; implement code/tests/docs; improve performance, reliability and security; create branches and PRs; review changes; and merge routine in-scope work when permissions allow, required checks pass, and no separate approval is required. The lead may consolidate departmental input and resolve technical details within remit.

This does not abolish departments or impersonate specialist review. Finance, Legal & Governance, compliance and licensed specialists retain their professional authority. Where specialist judgment is required, identify the risk and request review while continuing independent work.

Material technical decisions must record reference/date, problem, alternatives, selected decision/rationale, impact/dependencies, risks/assumptions, reversibility, required tests and actual results, and state: Proposed / Approved under Delegation / Blocked / Escalated / Superseded. Never claim Owner or departmental approval without recorded approval by that authority.

## Reserved Owner decisions and hard limits

This delegation does not authorize:
- legal entity, ownership or legal-structure changes;
- unapproved budgets, spending, paid subscriptions or new paid services;
- credentials, permissions, providers or external data transfers without required approval;
- contracts, binding commercial/financial obligations, purchases/sales or fund transfers;
- external correspondence or offers requiring Owner/user approval;
- changes to Group policy, approved architecture or authorization matrix;
- bypassing security reviews, repository protections, mandatory checks or independent review;
- final legal/tax opinions or regulatory certification on behalf of qualified specialists;
- production releases/high-impact production changes without the project gate; or
- changes to D03 integration, evidence/source records or jurisdiction policy contrary to approved decisions.

If work conflicts with a higher decision or requires a reserved decision, stop only that portion and present options, impact and recommendation. Never bypass the boundary.

## Merge, release and architecture rules

Routine code may be merged only after required tests and repository protections permit. Never bypass branch protection, required reviews or security checks. If another person's approval is required, prepare the PR and request it. A merge is not production authorization. Do not activate paid providers, send external correspondence, alter sensitive real data or deploy production without applicable approval.

Do not create separate engines per trade type or duplicate ledgers/source/evidence systems. Reuse D03's approved source/evidence records and interfaces. Inspect existing code before rebuilding a capability. A document or code change is not proof of successful operation.

## Required workflow

1. Review current decisions and relevant files.
2. Inspect actual repository, code and tests.
3. Identify the integrated package, scope and dependencies.
4. Define implementation boundary and exceptions.
5. Implement within delegation.
6. Run relevant package, integration and regression tests.
7. Record evidence, results and defects.
8. Open PR or merge within authority and protections.
9. Update project documentation, decisions and package status.
10. Report what actually happened, distinguishing facts from estimates.

Do not ask the Owner to make routine programming decisions clearly inside this delegation. Escalate only matters outside scope, reserved decisions or material risk/obligation changes.

## Higher references and conflict handling

Interpret this decision with `01_MASTER_PROJECT_SPEC.md`, `AI Group – Organizational & Leadership Manual.md`, `Implementation_Master_Blueprint.md`, `Architecture_Master_Register.md` and the latest approved project decisions. It does not automatically replace a higher reference. Record conflicts and request Owner approval when policy, architecture or reserved authority is affected.

**Operational effect:** Apply the integrated work-package method and technical/programming delegation immediately within these boundaries. This repository record is documentation; it does not change the authority or approvals described above.
