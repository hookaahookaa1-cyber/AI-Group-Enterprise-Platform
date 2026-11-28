# AI Group — Default Country and Jurisdiction Policy

**Policy owner:** AI Group Owner  
**Decision recorded:** 28 November 2026  
**Default country:** Arab Republic of Egypt  
**Default country code:** `EG`

## 1. Owner decision

Egypt is the default country for the operation and legal/tax jurisdictional starting point of all AI Group activities. This default applies across Group departments, companies, businesses, internal processes and commercial workflows unless an activity explicitly records cross-border involvement between Egypt and another country.

This is a Group-wide defaulting rule. It is not a declaration that a particular company has been incorporated or registered in Egypt, does not identify a legal form or registered office, and does not itself establish a tax registration, licence, permanent establishment, tax residency or statutory filing obligation.

## 2. Default application

- If an activity has no explicitly recorded cross-border involvement, its default country context is Egypt (`EG`).
- The default must be visible in the activity's jurisdiction context; it must not be silently inferred from the employee, server, customer, supplier or currency.
- A foreign customer, supplier, website, payment currency or data source does not by itself silently replace the Group default. The activity must be assessed for actual cross-border involvement and the relevant facts recorded.
- Currency, governing law, place of supply, tax treatment, customs treatment, data location and contracting entity are separate attributes. None may be inferred solely from the Egypt default.

## 3. Explicit cross-border exception

When the activity explicitly involves Egypt and another country, the record must identify:
- Egypt and each other country involved (ISO 3166-1 alpha-2 country codes);
- the nature of the cross-border connection (for example: contracting party, place of performance, goods movement, service delivery, import/export, payment flow, personnel, data processing or establishment);
- the relevant legal entity or entities and registration/tax references, where applicable;
- transaction/activity dates, contract or source evidence and affected business scope;
- the legal/tax reviewer and the determination of which jurisdictions and rules apply.

The system must not assume that the other country replaces Egypt. It must preserve Egypt as the Group default and record the other jurisdiction as an additional, activity-specific jurisdiction for review. The actual legal/tax outcome is determined for that transaction by appropriately qualified reviewers using current official sources.

## 4. Legal and tax controls

- Egypt is the default jurisdictional context, but no Egyptian tax rate, tax band, statutory deadline, licence, legal obligation or accounting treatment may be invented or activated from this policy alone.
- Country-specific rules require current official-source evidence, effective dates, activity and tax-type applicability, an independent appropriately qualified reviewer, and explicit Owner approval before activation.
- The legal-entity register must still verify the actual registered entity, legal form, registration number, tax registration and exact Group/Company/Business scope.
- If the registered entity or actual facts differ from the default assumptions, the activity must be flagged for review; the system must not falsify or overwrite legal facts to match the default.
- If cross-border involvement is unclear, pause jurisdiction-sensitive legal/tax determination and escalate for review rather than guessing.

## 5. Scope and precedence

This policy applies Group-wide to all nine departments and TIA when TIA is explicitly resumed. A transaction-specific, Owner-approved and evidence-backed jurisdiction determination takes precedence for that transaction only; it does not change the default for unrelated activities.

No production activation, filing, payment, contract execution, external communication or TIA resumption is authorized by this policy.

## 6. Required implementation behavior

New legal, finance, procurement, sales, marketing, HR, technology, research and operations records should carry:
- `default_country_code = EG` when no explicit cross-border context is recorded;
- an explicit cross-border indicator and country list when cross-border involvement is recorded;
- separate fields for legal entity, tax registration, currency, governing law and transaction jurisdiction(s);
- source evidence, reviewer, decision and approval references for any country-specific legal/tax determination.

The implementation must reject an unreviewed attempt to activate country-specific tax rules or legal obligations without verified entity/registration and official evidence.


## Official source register

The Egyptian legal, tax and incorporation source inventory is maintained in `docs/governance/EGYPT_LEGAL_TAX_SOURCE_REGISTER_2026-11-28.md`. All entries remain pending qualified legal/tax review and Owner approval; no tax rules are activated by this policy.
