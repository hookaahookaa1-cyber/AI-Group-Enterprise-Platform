# D06 Accounting, Budget and Tax Evidence Reference Design

## Purpose

Provide a provider-neutral management accounting foundation while the legal entity, accounting basis and initial tax jurisdiction remain undecided. This design is not a statutory accounting opinion or a claim of production operation.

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

- No jurisdiction or legal entity is assumed and no default tax rates are loaded.
- Each tax-rule record requires exact jurisdiction, verified legal entity and tax-registration references, activity, tax type, tax period, rule reference, structured extracted parameters, official source provenance, publication/retrieval dates and effective period.
- A qualified independent reviewer must review the evidence. Activation requires explicit Owner approval evidence.
- The register stores evidence and applicability context; it does not automatically decide tax applicability, calculate a tax liability, submit a return or make a payment.

## Deferred capabilities

AP/AR, invoice capture/OCR, vendor/customer subledgers, cash/bank feeds, reconciliation, period close, accrual/prepayment workflows, FX-rate source integration, payroll, statutory statements, tax calculation/calendar and external accounting/ERP integration remain separate implementation increments. They require approved accounting basis, legal-entity/jurisdiction scope and provider evaluation.

## Test preparation

The batch suite includes journal balance, Decimal-only amounts, exact-scope accounts, idempotency conflict, immutable posting, reversal validation, budget period/category/cost-center variance, tax evidence provenance, independent qualified review and Owner activation. Tests are deliberately deferred to the single final enterprise test run.
