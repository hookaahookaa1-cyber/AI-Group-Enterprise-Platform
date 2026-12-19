# TIA WP-5 Evidence Lineage and Identity Link Decision

**Decision ID:** DEC-TIA-WP5-PROVENANCE-001  
**Date:** 2026-12-19  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — PURE PROVENANCE CONTRACT ONLY  
**Work:** Issue #1053; WP-5 Integrated Commercial Domain Traceability  
**Perspectives:** D03 Source & Evidence; D06 Finance; D01 Operations; EMP-001 TIA Data Owner  
**Authority basis:** DEC-AUTH-004; DEC-TIA-DATA-002; DEC-TIA-MVP-OPERATING-001; DEC-TIA-WP5-CLASSIFICATION-001; W1/#521.

## 1. Decision and authority

The assistant records these routine source-lineage and evidence semantics under the delegated D03/D06/D01 perspectives for currently unstaffed functions. This is not a separate departmental review or independent assurance.

The decision authorizes only pure non-persistent provenance value objects and deterministic validation tests. It does not authorize changes to existing persisted Offer, CommercialAnalysis, DiscoveryCandidate, TIAReport or EvidenceItem records.

## 2. Offer fact-to-evidence mapping

Every material supplier quotation fact must have its own explicit field-to-evidence mapping:
- price and currency;
- minimum/maximum quantity and unit;
- Incoterm code/version;
- delivery port;
- each quality/specification key/value/unit;
- quote time, validity, payment terms and lead time.

A mapping must identify the exact Offer field key, EvidenceItem ID, source locator (page/section/paragraph/table/cell or equivalent), extraction method and mapping reviewer/time. A general Offer source URL or membership in Offer.source_evidence_ids does not prove that every individual field is supported.

Field mapping review is separate from ClaimAssessment classification. A reviewed mapping does not mean a claim is confirmed, corroborated, legally valid or independently verified.

## 3. Cost and FX input provenance

Every source-stated CostComponent/FX/other landed-cost input must preserve:
- analysis ID and stable input key/kind;
- raw source value, unit and currency/base-currency basis;
- source reference and EvidenceItem IDs;
- source observed/as-of time, collection time and validity/expiry where stated;
- provider/issuer where applicable;
- recording actor/time.

An internal assumption must be explicitly typed ASSUMPTION with a rationale and recorded actor/time. It must not masquerade as a sourced fact. UNKNOWN and NOT_APPLICABLE are explicit states; no missing value becomes zero.

LandedCostStatus.COMPLETE means only that required numeric components were supplied to the calculator. It does not prove source provenance completeness, FX validity, tax/customs correctness or landed-cost commercial/legal completeness. Provenance completeness is a separate acceptance condition.

D06 owns financial interpretation and approved Finance conventions; D03 owns source fitness/provenance. No tax, duty, freight, insurance or FX rate is inferred by this decision.

## 4. Discovery candidate to counterparty identity

A DiscoveryCandidate and CounterpartyProfile remain distinct records until an explicit, evidence-backed identity link is reviewed.

- Normalized name/country equality is only a candidate-generation hint, never proof of identity.
- A reviewed match requires an explicit reviewer, review time, rationale and supporting evidence such as an authoritative registry identifier or independently attributable source reference.
- Ambiguous, conflicting, rejected and proposed states remain distinct.
- No automatic merge, destructive deduplication, profile creation, role promotion or status change occurs.
- Candidate and profile retain their own source history and lifecycle.

## 5. Report lineage and snapshot semantics

A report section must be traceable to its source record(s), source version where available, relevant EvidenceItem IDs and snapshot generation time. If a source input has no EvidenceItem or immutable source reference, the report lineage must explicitly state the gap rather than silently omit it.

Operational assessment inputs, discovery candidates and identity links must not be represented as independently evidenced when the report builder has only a source_reference/observed_at string. A report remains an immutable generated snapshot; no automatic refresh/currentness claim is implied.

## 6. ClaimAssessment and RFQ boundaries

- Existing ClaimAssessment remains the assessment record; no duplicate evidence or assessment repository is created.
- The previously identified lack of an authorized ClaimAssessment facade/API workflow remains OPEN and W1-gated. No API or permission is created here.
- RFQ approval handoff remains distinct from external dispatch and receipt. Dispatch/receipt remains Owner-reserved and NOT AUTHORIZED.
- No report, evidence link, identity link or analysis provenance record authorizes external communication, offer dispatch, negotiation, procurement, contract or payment.

## 7. Implementation boundary

The pure provenance value objects may be developed and tested in isolation. No DDL, migration, repository, codec, API, permission, audit producer, provider, external transfer, production behavior or change to existing persisted records is authorized. Exact-scope application authorization, evidence-reference integrity against stored records, idempotency, concurrency and durable audit remain W1/D02 requirements.

## 8. Decision

**DEC-TIA-WP5-PROVENANCE-001: APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — PURE PROVENANCE CONTRACT ONLY.**

This closes the routine D03/D06/D01 semantic decisions for the named evidence-lineage gaps. It does not accept WP-5, authorize existing model/schema changes, or waive W1/DB2-L/production gates.


## 9. In-memory reference validation follow-through — 2026-12-19

The pure provenance package includes deterministic validators over already supplied objects:
- Offer field links must match exact Offer ID/version, current field-value snapshot, source EvidenceItem ID and exact scope; the evidence must be in the Offer's source evidence references and belong to the Offer's counterparty.
- Analysis input provenance must match the exact CommercialAnalysisRecord and offer snapshot. Cost inputs are checked against the source amount/currency/base currency; FX inputs are checked against the explicit currency pair and snapshot rate. UNKNOWN cannot contradict a value already present in the snapshot.
- Discovery identity links must match exact DiscoveryCandidate and CounterpartyProfile IDs/scopes; all supplied evidence IDs must exist in the supplied set and match scope.
- Report lineage must match the exact report snapshot, section heading, source-record register and section/report evidence registers. Missing evidence/version/observation notes must be surfaced in report limitations or open items.

These checks validate references and snapshots only. They do not decide whether the source supports the fact, establish legal identity, classify claims, query repositories, authorize access or persist audit history. D03 claim assessment remains a separate review.


## 10. Validation test evidence — 2026-12-19

TIA Operational Acceptance run `50404692857` completed **SUCCESS — 120 passed, 1 warning** at code head `bf71e40aa96c7d39f375ab22c89b7c1d057ae2c3`. Project Activity Ledger run `50404692790` completed SUCCESS. This confirms pure model/reference-validator behavior only; no persisted lineage, API, permissions, ClaimAssessment facade or integrated WP5 acceptance is claimed.


## 11. Coverage validators and test evidence — 2026-12-19

The pure provenance package now also exposes:
- `validate_offer_evidence_coverage`: every material non-empty Offer fact (including each quality-spec key) must have a mapping reviewed by a named reviewer; source mapping review is still not claim confirmation.
- `validate_analysis_provenance_coverage`: every required/present cost component and every used offer/component/selling-price FX basis must have an explicit SOURCE_STATED, ASSUMPTION or UNKNOWN provenance record; no required input can be silently omitted or marked NOT_APPLICABLE.
- `validate_report_lineage_coverage`: every report section must have source lineage or a surfaced gap, and every evidence ID in a section must be covered by a lineage link.

TIA Operational Acceptance run `50405198870` completed **SUCCESS — 132 passed, 1 warning** at code head `c83f88385df7492408d621814a72023f43e94cb0`. Project Activity Ledger run `50405198854` completed SUCCESS. These are pure in-memory coverage tests only.


## 12. Report lineage fail-closed refinement — 2026-12-19

The merged WP-5 provenance implementation adds a fail-closed rule for `ReportLineageLink`: the current `TIAReport` has typed source-ID registers for request, discovery candidate, counterparty, offer, verification check, analysis and risk review, but no typed register for operational assessments, identity links or arbitrary source kinds.

For `OPERATIONAL_ASSESSMENT`, `IDENTITY_LINK` and `OTHER`, an EvidenceItem reference alone cannot establish source-record membership. The validator therefore requires an explicit lineage-gap note surfaced in report limitations or open items. No new report fields, repository lookup or persistence was added.

This refinement is covered by PR #1707's exact-head TIA Operational Acceptance (**116 passed, 1 warning**). It narrows the pure contract only; persisted lineage and integrated WP-5 acceptance remain open.
