# TIA WP-5 Field-Level Classification Decision — WP-2 / WP-3 / WP-4 Pure Domain Fields

**Decision ID:** DEC-TIA-WP5-CLASSIFICATION-001  
**Date:** 2026-12-19  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM D05 DECISION-SURROGATE AUTHORITY — BOUNDED FIELD SET ONLY  
**Scope:** Fields in the current pure, non-persistent WP-2/WP-3/WP-4 domain types  
**Authority basis:** DEC-AUTH-004; DEC-TIA-MVP-OPERATING-001; DEC-TIA-DATA-002; DEC-TIA-WP2-WP3-CLASSIFICATION-001; DEC-TIA-WP4-SEMANTICS-001; DEC-TIA-WP4-RIGHTS-001; DEC-TIA-WP4-REMUNERATION-001; DEC-TIA-WP4-CONFLICT-ALLOCATION-001; W1/#521.

## 1. Authority and bounded scope

The assistant records this field-level classification decision from the D05 Legal & Governance perspective under the Owner's clarification of DEC-AUTH-004. It is an interim decision-surrogate record for the unstaffed D05 function, not a separate D05 human/Agent approval, legal opinion or independent assurance.

This decision applies only to the fields declared in:
- `src/tia/capabilities/models.py`
- `src/tia/intake/models.py`
- `src/tia/intake/lifecycle.py`
- `src/tia/commercial_context/models.py`

It does not establish a universal TIA taxonomy or reclassify existing TradeRequest, CounterpartyProfile, EvidenceItem, Offer, CommercialAnalysis, RFQ, D05, D06 or D07 records.

## 2. Field-level classification

**Assign BUSINESS_CONFIDENTIAL to every field in the WP-2 CounterpartyCapabilityAssertion, WP-3 TIAIntakeSignal and WP-4 TIACommercialContext aggregates and their nested value objects.**

This includes:
- identifiers, Group/Business scope, counterparty/participant references and D07 association references;
- capability family, transaction structure, commitment pattern, relationship type, participant function and TIARole activity;
- source wording, source/origin references, evidence IDs, claim keys, dimensions, raw quantities, units, periods, basis, locations, routes, prices and currencies as embedded in the internal commercial aggregate;
- assessment/workflow state, hypotheses, captured-by/time, version/supersession metadata;
- D05 ContractRecord and clause-evidence pointers (not the underlying D05 contract content);
- remuneration assumptions, proposed scenario values/formula descriptions, payer/payee references, conflict disclosures, participant allocations and review/restriction references.

Reason: these fields are joined to internal counterparty selection, commercial research, prioritization, relationship context, rights review, remuneration assumptions or conflict information. Even when an underlying source fragment is publicly accessible, the internal association and derived commercial context are not thereby public.

## 3. Source record distinction

This decision does not reclassify the authoritative source record:
- A genuinely public source EvidenceItem may retain PUBLIC only where source terms permit the intended collection, processing and transfer.
- Paid, licensed, subscription, private counterparty, quote, negotiation and relationship-derived source material remains BUSINESS_CONFIDENTIAL under DEC-TIA-MVP-OPERATING-001.
- The same source text copied or linked into the internal WP-2/WP-3/WP-4 commercial aggregate is BUSINESS_CONFIDENTIAL in that aggregate.
- Mixed, unknown, unassessed or source-rights-uncertain material fails closed as BUSINESS_CONFIDENTIAL until assessed.

A public URL, public company page or public registry entry does not make the internal signal, capability assessment, counterparty prioritization, commercial relationship, conflict note or remuneration scenario PUBLIC.

## 4. SoR and minimization constraints

- CounterpartyProfile remains the existing TIA counterparty identity SoR; no second identity master.
- EvidenceItem and ClaimAssessment remain the evidence/assessment SoRs; WP-2 assertions only reference their IDs.
- D07 remains the canonical Group opportunity SoR; TIA holds only the opaque association reference under the separately accepted link contract.
- D05 ContractRecord remains the legal contract/right SoR. TIA stores only a future-approved opaque reference; do not copy contract text, privileged/legal advice, signatory details or legal lifecycle.
- D06 remains the SoR for financial conventions and actual Finance records. TIA remuneration scenarios are non-binding assumptions, not invoices/payables/receivables/settlements/journals.
- Do not copy personal or sensitive personal details, privileged advice or unnecessary contact data into these aggregates. If encountered, park the affected item and use the appropriate D05/authorized source-of-record workflow.

## 5. Audience and permitted use

For this bounded field set:
- internal TIA/Group roles only, with a legitimate task, need-to-know and exact Group/Business scope;
- no default cross-Business or cross-Company visibility;
- any Group-wide analytical exception remains subject to DEC-GROUP-004's exact purpose and accepted W1 controls;
- no public publication, counterparty disclosure, onward sharing, provider/subprocessor transfer or external processing is authorized by this decision.

This is a classification/handling assignment, not a runtime access grant. D02 must implement approved access controls only after W1 is accepted.

## 6. Retention, legal hold and deletion

**No retention duration, archive period, legal-hold trigger, deletion trigger or destruction authority is selected.**

Until D05 and the record Data Owner approve a retention schedule and W1 controls:
- do not persist these new aggregates in a runtime store;
- do not create TTL or automatic deletion behavior;
- do not interpret workflow closure/rejection as permission to delete;
- preserve existing source-of-record retention and legal holds without copying their contents.

## 7. Implementation and acceptance boundary

No schema, migration, repository, codec, API, permission, provider route, external transfer, export, audit producer or production behavior is authorized. The current pure-domain code has no classification enforcement; the field labels in this decision are governance metadata only.

Future acceptance must prove classification is enforced at the service boundary, callers cannot self-downgrade fields, derived summaries inherit the most restrictive input, exact scope and purpose are enforced, provider lanes reject BUSINESS_CONFIDENTIAL/mixed content unless separately authorized, and audit/readback/recovery satisfy W1.

## 8. Decision

**DEC-TIA-WP5-CLASSIFICATION-001: APPROVED UNDER OWNER-DELEGATED INTERIM D05 DECISION-SURROGATE AUTHORITY — BOUNDED FIELD SET ONLY.**

This closes the D05-perspective classification decision for the listed new WP-2/WP-3/WP-4 pure-domain fields. It does not close the TIA-wide working matrix, classify existing record families, approve source rights, select retention, grant access, authorize provider transfer or open W1/production.


## 9. WP-5 provenance fields included — 2026-12-19

The same bounded BUSINESS_CONFIDENTIAL field assignment applies to the new pure WP-5 provenance objects:
- `OfferFactEvidenceLink`: Offer/field/evidence IDs, source locator, extraction method, mapping reviewer/state and ClaimAssessment reference.
- `AnalysisInputProvenance`: analysis/input identifiers, raw cost/FX value, unit/currency/base currency, source/evidence references, observed/collected/validity times, provider, assumption rationale and recording attribution.
- `DiscoveryIdentityLink`: candidate/profile IDs, match method/state, evidence, rationale, reviewer and supersession references.
- `ReportLineageLink`: report/section/source-record IDs, source version, evidence IDs, observed time, snapshot generation time and lineage-gap note.

The source EvidenceItem, Offer, Analysis, DiscoveryCandidate, CounterpartyProfile and TIAReport records retain their own SoR classification. The internal field-to-evidence/identity/lineage mapping is BUSINESS_CONFIDENTIAL because it exposes internal commercial analysis and entity-resolution context. This does not classify or copy the underlying source content differently in its SoR.
