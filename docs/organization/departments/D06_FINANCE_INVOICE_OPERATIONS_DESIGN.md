# D06 Finance & Administration — AP/AR Invoice Reference Design

## Existing foundations
The Finance department already has provider-neutral double-entry journal records and trial balance, budget plan/variance controls, and official tax-rule evidence records with jurisdiction, legal entity, activity, tax period, source publication/retrieval dates, effective period, independent review and Owner activation.

## AP/AR invoices
- Capture receivable/payable invoice with legal entity, jurisdiction, counterparty, invoice number/type, dates, currency, structured line items and source document reference.
- Reject duplicate invoice number for the same Group/Company/Business scope, legal entity, counterparty and invoice type.
- Require active verified legal entity/counterparty.
- Calculate tax only through a verified active official tax rule applicable to legal entity, jurisdiction and invoice date. No default rate or country is assumed.
- Independent Finance review and Owner approval precede posting.
- Link invoice to a journal only after a verifier confirms the matching posted double-entry ledger journal.

## Settlement evidence
- Record settlement only after external bank/receipt evidence is supplied and verified.
- Prevent settlement above the invoice outstanding balance.
- Track partial and fully settled balances.
- No transfer, payment, bank instruction or collection action is executed by this service.

## Reporting and controls
- Invoice records expose subtotal, tax, total, settled and outstanding amounts.
- Source evidence, reviewer, Owner approval, journal reference, settlement reference and audit events are retained.
- Financial reports must continue to distinguish forecast, approved budget, commitment, invoice, posted journal and verified settlement.

## Deferred decisions/integrations
No legal entity or accounting jurisdiction has been selected. No statutory chart of accounts, accounting basis or country tax rule is seeded. Bank feeds, ERP/accounting provider, e-invoicing, payroll and payment gateways remain unconnected. Country-specific tax setup requires explicit Owner selection and qualified accountant review.

## Prepared final-batch acceptance
Entity/counterparty verification; invoice duplicate prevention; jurisdiction/tax rule gating; tax calculation evidence; independent Finance review; Owner approval; posted journal linkage; partial/full settlement evidence; over-settlement prevention; and audited scope-limited reads. Tests are prepared but not run until the single final enterprise batch.
