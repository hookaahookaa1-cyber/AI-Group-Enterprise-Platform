# D06 Accounting, Budget and Tax Evidence Reference Design

## Purpose

Provide a provider-neutral management accounting foundation with Egypt (EG) as the Owner-approved default country context. The actual legal entity, accounting basis and tax registrations still require verification. This design is not a statutory accounting opinion or a claim of production operation.

## Chart of accounts

- Every account is scoped to Group/Company/Business and has a stable ID, unique code, name, account class, normal side, optional parent, active state and postable state.
- Parent accounts are non-postable and must share the child's exact scope.
- Contra accounts are explicitly identified; normal-side validation is class-aware.
- Account definitions are not silently inferred from department names or generic templates.

## Journals and ledger

- Journal lines use Decimal amounts only. Every line is either a debit or a credit; every journal has at least two lines and total debits equal total credits.
- Journals carry currency, entry date, memo, exact scope, evidence, idempotency key and correlation ID.
- Draft creation is distinct from posting. Posting requires exact-scope permission and separately verified Foundation approval.
- Posted journals are immutable. Corrections are new reversing journals; a reversal must negate the original lines, remain in the same scope/currency and not predate the original.
- Trial balance reads only posted journals and is filtered by exact scope, currency and period.

## Budgeting

- Budget plans are versioned, scoped by business, period and currency, and contain category/cost-center allocations.
- A preparer submits a draft; a different authorized reviewer approves only after Foundation approval evidence is verified.
- Approved/closed budgets are immutable; changes require a controlled new revision rather than editing approved history.
- Variance reports separate recorded actual costs, approved commitments and remaining forecast. Source records without dates or matching cost-center attribution are excluded rather than guessed.

## Tax evidence

- Egypt (EG) is the default country context for Group activities unless explicit cross-border involvement is recorded. This default does not establish a registered Egyptian legal entity or tax registration. No default tax rates are loaded.
- Cross-border transactions preserve Egypt as the Group default and add the other country as a transaction-specific jurisdiction for qualified review; a foreign counterparty alone does not silently replace the default.
- Currency, governing law, place of supply, customs, tax applicability and legal entity are separate determinations and must not be inferred from the default country.
- Each tax-rule record requires exact jurisdiction, verified legal entity and tax-registration references, activity, tax type, tax period, rule reference, structured extracted parameters, official source provenance, publication/retrieval dates and effective period.
- A qualified independent reviewer must review the evidence. Activation requires explicit Owner approval evidence.
- The register stores evidence and applicability context; it does not automatically decide tax applicability, calculate a tax liability, submit a return or make a payment.

## Deferred capabilities

AP/AR, invoice capture/OCR, vendor/customer subledgers, cash/bank feeds, reconciliation, period close, accrual/prepayment workflows, FX-rate source integration, payroll, statutory statements, tax calculation/calendar and external accounting/ERP integration remain separate implementation increments. They require approved accounting basis, legal-entity/jurisdiction scope and provider evaluation.

## Test preparation

The batch suite includes journal balance, Decimal-only amounts, exact-scope accounts, idempotency conflict, immutable posting, reversal validation, budget period/category/cost-center variance, tax evidence provenance, independent qualified review and Owner activation. Tests are deliberately deferred to the single final enterprise test run.


## Group jurisdiction default enforcement

TaxRuleEvidence uses the shared ActivityJurisdictionContext and defaults to Egypt (EG). A tax rule for another country is accepted only where that country is explicitly recorded in the activity's cross-border context. Activation is blocked while the cross-border determination remains pending. This does not seed rates, tax bands or statutory deadlines; current official Egyptian sources, verified entity/tax registration, qualified review and Owner approval remain mandatory.


## Egyptian tax source baseline

Use `docs/governance/EGYPT_LEGAL_TAX_SOURCE_REGISTER_2026-11-28.md` for the current ETA source set, including Laws 149/2026 (VAT), 150/2026 (unified tax procedures), 151/2026 (income tax), and the official correction notice. All source records remain pending qualified review and Owner approval; no rates, bands, exemptions or deadlines are active.


Invoices now carry the shared activity jurisdiction context and default to EG. Tax calculation and invoice approval are blocked while an explicit cross-border determination remains pending. A tax rule must still match the verified legal entity, tax registration, transaction date and jurisdiction.
