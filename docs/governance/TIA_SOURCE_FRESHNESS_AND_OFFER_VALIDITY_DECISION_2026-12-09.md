# TIA Source Freshness and Offer Validity — Delegated Internal Decision

**Date:** 2026-12-09  
**Authority:** Delegated internal TIA commercial operating decision (EMP-001 scope) with D03 research-method and D06 financial-input dispositions; D05 legal/regulatory boundaries preserved  
**Baseline:** `main` at `0043846c1bb23e1a18e224abe69f4065e238d4d2`  
**Related:** DEC-TIA-DATA-001; `TIA_SOURCE_FRESHNESS_AND_OFFER_VALIDITY_WORKING_MATRIX.md`; `TIA_DATA_CLASSIFICATION_WORKING_MATRIX.md`; W0 §6.124; Issue #510; Issue #1053  
**Disposition:** INTERNAL POLICY BASELINE DECIDED FOR D05/D06/D02 REVIEW AND IMPLEMENTATION PLANNING  
**Runtime status:** NOT AUTHORIZED. No TTL, numeric age threshold, enum migration, evaluator, API, schema, permission, external contact or production behavior is approved.

## 1. Purpose and boundary

This decision advances the source-freshness and offer-validity gap without inventing universal age limits or changing the approved W0–W7 sequence. It converts the already-approved principle in DEC-TIA-DATA-001—freshness is field-, source- and decision-specific—into conservative decision-use rules for the existing TIA reference records.

It applies to TIA evidence, claim assessments, verification checks, supplier offers and commercial analysis. It does not create a new source of record, a second offer repository, a new verification authority, or an automatic supplier-contact workflow.

## 2. Source-backed current-state findings

The inspected current-main files establish:

- `EvidenceItem` distinguishes optional `source_published_at` from `collected_at`; `ClaimAssessment.assessed_at` records assessment time.
- `VerificationCheck.reviewed_at` records review time; `OUTDATED` is caller-supplied and is not an automatic source-age evaluation.
- `Offer` stores `quoted_at` and optional `valid_until`, plus record creation/update timestamps.
- `OfferIntakeService.receive` validates exact Business scope, request/counterparty links and source-evidence ownership, then persists the offer; it does not enforce expiry.
- `CommercialAnalysisService.analyze` checks that the supplied offer matches the stored offer snapshot and records `analyzed_at`; it does not evaluate `valid_until` or source freshness.
- The local evidence/offer repositories store reference data; they do not establish that a website, issuer, supplier or physical capability is still current.

These are bounded source observations, not production-system or live-source claims.

## 3. Delegated internal policy decisions

### 3.1 Keep all time dimensions separate

The following timestamps are semantically distinct and MUST NOT substitute for one another:

1. Source publication/issuance time.
2. Source observation or as-of time, when explicitly stated.
3. TIA collection time.
4. Claim assessment or verification review time.
5. Supplier quote time.
6. Supplier-stated offer validity end, if supplied.
7. Commercial analysis time.
8. Effective-from/effective-to dates supplied by an authoritative issuer or contract.

A recent collection, assessment or analysis does not refresh an older source, quote, FX rate, certificate, capacity statement or cost input. Missing, malformed or incomparable time evidence is UNKNOWN.

### 3.2 Decision-use states

Use the following as decision semantics, not as an approved runtime enum:

| State | Meaning | Permitted treatment |
|---|---|---|
| FRESH_FOR_DECISION | The relevant source/field rule is known, the evidence satisfies it, and no unresolved material conflict exists. | May support only the stated decision, scope and as-of period. |
| STALE | An approved source/field/decision rule or explicit issuer validity has been exceeded. | Preserve historically; do not rely on it as current for that decision. |
| UNKNOWN | Required source, timestamp, policy, comparability or verification evidence is absent or cannot be established. | Do not label current or verified; identify the missing evidence. |
| CONFLICTING | Material sources or validity assertions disagree. | Preserve each assertion and require an attributable resolution; do not select the favorable value automatically. |
| EXPIRED_OFFER | The supplier-stated validity end has elapsed under an approved time interpretation. | Not eligible for current offer selection or acceptance; retain as historical commercial evidence. |
| VALIDITY_UNSPECIFIED | No supplier-stated offer expiry is present. | Do not assume the offer is valid or expired; it may be shown only as an unconfirmed/historical or indicative input, never as a confirmed current offer for commitment. |
| RECHECK_REQUIRED | A material trigger requires new evidence or review before the decision. | Reuse existing evidence where possible; no automatic external contact. |

A single record may have a fresh source observation but an expired offer, or a non-expired offer supported by stale/conflicting product or supplier evidence. These dimensions must remain separate.

### 3.3 Supplier offer validity

1. An explicit `valid_until` is the supplier-stated validity boundary, not a TIA-generated freshness TTL.
2. Once that explicit boundary has elapsed, the offer is EXPIRED_OFFER for new current-decision selection. Preserve its original price, currency, quantity basis, Incoterm/version, delivery/payment terms, quote time and source history.
3. If `valid_until` is absent, classify validity as VALIDITY_UNSPECIFIED / UNKNOWN. Do not infer an expiry date and do not silently treat the offer as currently valid.
4. A quote with unspecified validity may remain visible for historical context or clearly labelled indicative comparison, but it cannot be treated as a confirmed current offer for acceptance, order, commitment or binding commercial decision.
5. No Agent may extend, amend or override a supplier validity period by changing local metadata. A new supplier statement/quote is required to establish a new validity assertion.
6. No supplier reconfirmation or quote-extension request is authorized by this decision. External contact remains subject to the existing explicit approval and outreach gates.
7. Date-only, timezone-naive, malformed and boundary-equality interpretation is deliberately not selected here. Until a D02 contract defines canonical timestamp parsing and boundary behavior, ambiguous values are UNKNOWN and cannot be used to assert current validity.

### 3.4 Source freshness by evidence family

| Evidence family | Source appraisal / minimum evidence | Decision rule |
|---|---|---|
| Legal identity, registration, licence and statutory status | Issuing authority/official registry; jurisdiction; record identifier; effective and expiry dates; retrieval time; activity/entity match; reviewer | D05 must determine legal source hierarchy and statutory applicability. TIA must not infer current legal standing from a website or old certificate. |
| Product identity, specification and quality | Manufacturer/issuer or competent test/certification source; exact product/grade/lot/specification; document version; issue/expiry/effective date; inspection/test date where relevant | D03 assesses provenance and evidence quality; D05 decides regulatory meaning. Product text or a company claim alone is not certification. |
| Counterparty identity and operating capability | Official company/registry source for identity; counterparty-owned source for declared capability; independent corroboration for material capability claims; observation date, scope and operating conditions | A profile role or website statement is not proof of capacity, current availability, facility control or legal eligibility. Capability is claim-specific, not a blanket company status. |
| Supplier offer and commercial terms | Direct supplier-originated quote/communication; quote time; explicit validity; product/specification; quantity/unit basis; price/currency; Incoterm/version; delivery/payment terms; exact request | Explicit expiry governs offer validity. Quote time and supporting evidence freshness remain separate. |
| Physical stock, production capacity and lead time | Source/custodian-owned dated operational observation; exact product/lot/site/quantity/UOM; owner/custodian distinction; observation/as-of time; evidence and limitations | A quote, website, historical shipment or capability assertion does not prove present stock or capacity. Apply the separate third-party inventory/capability contracts. |
| FX, freight, insurance, tax and other landed-cost inputs | Identified source/provider; rate or quote date; currency/unit/route/period basis; retrieval/observation time; applicable scope and assumptions | D06 defines acceptable financial input sources and materiality. Analysis time does not refresh any input. Missing/undated inputs remain UNKNOWN. |
| Buyer demand/request | Original buyer communication or authorized request record; requested product/specification, quantity, destination, delivery window and request status; received/updated time | A recent TIA update does not refresh the original buyer statement. Material demand changes require a new attributable version and review. |

This table establishes appraisal dimensions and source-role boundaries. It does not declare a particular external website, registry or vendor authoritative in every jurisdiction.

### 3.5 Recheck triggers

A recheck is required before relying on a claim for a new consequential decision when one or more of these triggers applies:

- An explicit issuer expiry/effective date has passed or is approaching the decision boundary.
- The source publishes a correction, revocation, suspension, replacement or material update.
- A material product, quantity, destination, route, operating condition, legal entity, counterparty role or commercial term changes.
- A source conflict, verification dispute, failed retrieval or authenticity concern is recorded.
- A new decision has materially different risk, jurisdiction, value, performance requirement or reliance context from the prior assessment.
- The relevant source/field-specific policy requires periodic reassessment; no interval is inferred until approved.
- An earlier approval depended on facts/terms that have since changed; the approval must be flagged for renewed review, not silently carried forward.

A recheck may reuse existing evidence and record a new assessment. It does not itself require supplier contact, does not refresh the underlying source timestamp, and does not erase the prior result.

## 4. Domain responsibilities and reserved decisions

- **EMP-001 / TIA commercial Data Owner:** decides whether a record is usable as an indicative commercial input or a confirmed current offer within approved authority; owns the business meaning of offer validity and commercial reliance.
- **D03 Research:** defines source appraisal, source hierarchy candidates, corroboration and evidence-quality methodology by source family; does not decide legal effect or commercial commitment.
- **D05 Legal & Governance:** determines jurisdiction-specific legal/regulatory source validity, statutory effective/expiry interpretation, legal reliance, privacy and records constraints. This decision is not legal advice and does not replace counsel or statutory verification.
- **D06 Finance & Administration:** determines acceptable FX/cost/financial source inputs, time basis and completeness for landed-cost/margin analysis; does not convert estimates into actuals or commitments.
- **D02 Architecture & Engineering:** may specify a provider-neutral evaluator only after the domain semantics, timestamp parsing, exact-scope authorization and W1 audit contract are accepted.
- **D04 Knowledge & Records:** advises on published derivatives and lifecycle/versioning; it does not own raw TIA commercial records.
- **Owner:** retains reserved authority over material commercial exceptions, binding commitments, legal decisions, external communications and any other reserved action under the existing governance.

This delegated internal baseline is not an Owner override, legal opinion, supplier confirmation or permission to transact.

## 5. Minimum implementation and test evidence

Before runtime implementation is proposed, D02 must provide a provider-neutral contract and tests for:

1. Missing, malformed, timezone-naive and date-only timestamps produce UNKNOWN where interpretation is not authoritative.
2. Source publication, observation, collection, assessment, quote and analysis times remain distinct.
3. Explicitly expired offers cannot enter a current-decision selection/acceptance path.
4. Offers without `valid_until` remain VALIDITY_UNSPECIFIED and cannot be presented as confirmed current offers.
5. An offer not expired may still be unusable due to stale/conflicting supporting evidence.
6. A new analysis timestamp does not refresh offer, FX, freight, tax, insurance or other cost inputs.
7. A source update, revocation, expiry or material context change triggers recheck without overwriting prior evidence.
8. Conflicting claims remain visible and cannot be resolved by favorable-value selection.
9. Historical reports preserve the original validity and evidence state used at analysis time.
10. Recheck does not call a supplier or external provider unless separately authorized.
11. Exact Business scope and audit acknowledgement/failure behavior are enforced at service boundaries.
12. Policy versions used for each decision are identifiable and historical decisions remain reproducible.

No current test pass is claimed by this decision record.

## 6. Open items deliberately not decided

- Numeric freshness thresholds, age bands, periodic recheck intervals and materiality limits.
- Jurisdiction-specific legal source hierarchy and statutory time interpretation.
- Timestamp parser grammar, UTC normalization, inclusive/exclusive expiry boundary and date-only semantics.
- Any automated stale/expired state transition, new enum or database migration.
- Exception/override authority and any commercial acceptance of expired or unspecified-validity offers.
- Specific FX, freight, insurance, tax or other financial-source allowlists.
- TIA-wide classification, retention, legal hold, disclosure/transfer and export permissions.
- Runtime evaluator/API/schema, permissions, provider access, supplier contact, quote extension, deployment or production enablement.

These require the named domain decisions and, where reserved, explicit Owner acceptance.

## 7. W0 disposition

This decision advances the policy baseline but does not close W0 freshness/offer-expiry exit evidence. Closure still requires D03 source appraisal, D05 legal/regulatory rules, D06 financial-input rules, EMP-001/Owner treatment of material commercial reliance, D02 contract and implementation, exact-head tests, and audit/governance acceptance.

**Phase status unchanged:** W0 ACTIVE / NOT CLOSED; W1 / Issue #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED. No TIA production integration, supplier contact, RFQ, paid service or external action is authorized.
