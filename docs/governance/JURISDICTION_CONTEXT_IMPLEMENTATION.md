# Jurisdiction Context Implementation Contract

The approved Group policy is implemented by `group_operating_systems.jurisdiction`.

## Runtime contract

- `ActivityJurisdictionContext.egypt_default()` yields `country_codes=("EG",)` when an activity has no explicit cross-border involvement.
- A foreign customer, supplier, currency or web source cannot silently change the default.
- Explicit cross-border context must include EG and at least one additional ISO alpha-2 country code, a connection type and evidence references.
- Cross-border context starts in `pending_review`. Any jurisdiction-sensitive legal/tax activation must call `require_determined()` and remain blocked until a qualified reviewer, determination reference and Owner approval evidence are present.
- A determined exception applies to that activity only. It does not alter the Group default.
- Currency, governing law, place of supply, entity registration, tax residency, tax rates and statutory obligations remain separate facts and are not inferred here.

## Boundary

This is a reusable domain primitive and test coverage. It is integrated into the jurisdiction-sensitive activity records and transitions listed below across D02–D09. It does not load official Egyptian tax rules or activate a legal entity. Remaining work is limited to any newly introduced jurisdiction-sensitive record and the eventual source-backed country rule catalog.


## D04 knowledge and learning coverage

Knowledge records, learning modules and learning paths now carry the shared activity jurisdiction context and default to EG. Publication of knowledge and learning modules/paths is blocked while an explicit cross-border context remains pending review. Country-specific learning content therefore remains associated with the jurisdictions it actually addresses.


## Full activity coverage added in the current implementation batch

- D02: TechnologyServiceRecord; service activation gate.
- D03: ResearchProject; project activation gate.
- D04: KnowledgeRecord, LearningModule, LearningAssessment and LearningPath; publication gates.
- D05: ContractRecord and ComplianceObligation; approval/activation gates.
- D06: TaxRuleEvidence; tax-rule activation gate.
- D07: OpportunityRecord; opportunity advancement gate.
- D08: CampaignPlan and MarketplaceListing; approval gates.
- D09: OnboardingRecord and OffboardingRecord; Owner approval gates.

D01 remains the orchestration layer; its generic task record is not forced to make a jurisdiction determination for every internal task. The domain-specific activity record carries the relevant context when a task creates country-specific legal, tax, employment, privacy, regulatory or contractual exposure. This avoids treating routine internal work as a legal event.


## Official Egyptian source register

The current source inventory is maintained in `docs/governance/EGYPT_LEGAL_TAX_SOURCE_REGISTER_2026-11-28.md`. It records the official ETA/GAFI/PDPC sources, including the 2026 amendments to income tax (Law 151/2026), VAT (Law 149/2026), unified tax procedures (Law 150/2026), and the official erratum. These sources remain Captured/Pending Legal Review; no tax parameters are active.


D06 invoice records also carry the context and default to EG; invoice tax calculation and Owner approval are gated on completed cross-border determination. The tax evidence and invoice record must agree on jurisdiction, entity and effective date.


## Durable persistence requirement

The shared context is stored as a versioned JSON-safe object in the SQLite reference repositories for each covered domain. Legacy records without the field are read as Egypt-default context. Repository deserialization restores the full country list, cross-border connection, evidence, review state and Owner approval references; pending status must not be lost on read/retry.
